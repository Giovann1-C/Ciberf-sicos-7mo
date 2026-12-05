#!/usr/bin/env python3
"""optix_rutina.py - Optix (MQTT) inicia la RUTINA REAL del MoMa y recibe aviso de pieza entregada.

Lo corre ./optix.sh (con ./start.sh ... map_name:=mapa_laboratorio corriendo en OTRA terminal).
Mismo broker, credenciales y formato que ~/amr1_puente/optix_bridge.py, pero la rutina NO es simulada:
corre ./ruta.sh --si (recoger -> dejar -> regresar a inicio).

Formato Optix: {"Timestamp": "...", "Records": [{"TagName": "...", "Value": ...}, ...]}

  amr1/comando           Optix -> AMR
      EmpezarRutina           empieza UNA rutina completa en el FLANCO false -> true. Si Optix sigue
                              mandando true, NO vuelve a arrancar: el host lo regresa a false y para la
                              siguiente pieza lo pone en true otra vez. Con una rutina en curso se ignora.
      DetenerRutina = true    detiene la rutina (cancela la navegacion y para el brazo). Sin rutina en curso
                              y con Rutina = FALLA: reconoce la falla y vuelve a aceptar EmpezarRutina.
      Si la rutina FALLA (no encontro la pieza, gripper vacio, Nav2...) queda Rutina = FALLA y se ignora
      EmpezarRutina hasta revisar el robot y mandar DetenerRutina = true.
      (Tambien acepta Comando = INICIAR / DETENER, como el puente viejo.)
  amr1/pieza_entregada   AMR -> Optix   PiezaEntregada = true al soltar la pieza en la mesa
                                        (vuelve a false cuando empieza la siguiente rutina).
  amr1/rutina            AMR -> Optix   cada 0.5 s: Rutina, Paso, Ciclos, Respuesta, PiezaEntregada
  amr1/estado            AMR -> Optix   Conectado (true; false si se cae el puente)

Seguridad: un EmpezarRutina que llega como mensaje RETENIDO (al reconectar) NO arranca nada.
Credenciales: ~/.config/tlaloc/optix.env (permisos 600), las mismas del puente viejo.
"""
import json
import os
import signal
import stat
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import paho.mqtt.client as mqtt

WS = Path(__file__).resolve().parent.parent
RUTA = WS / 'ruta.sh'
PERIODO_S = 0.5
MAX_PAYLOAD = 4096
VERDES = ('true', '1', 'si', 'yes', 'on')


def leer_credenciales():
    ruta = Path(os.environ.get('OPTIX_MQTT_CRED', str(Path.home() / '.config' / 'tlaloc' / 'optix.env')))
    if not ruta.is_file():
        sys.exit(f'No existe {ruta} (credenciales de Optix)')
    if stat.S_IMODE(ruta.stat().st_mode) & 0o077:
        sys.exit(f'{ruta} debe tener permisos 600: chmod 600 {ruta}')
    v = {}
    for linea in ruta.read_text(encoding='utf-8').splitlines():
        linea = linea.strip()
        if linea and not linea.startswith('#') and '=' in linea:
            k, x = linea.split('=', 1)
            v[k.strip()] = x.strip()
    faltan = [k for k in ('OPTIX_MQTT_HOST', 'OPTIX_MQTT_PORT', 'OPTIX_MQTT_USER', 'OPTIX_MQTT_PASS') if not v.get(k)]
    if faltan:
        sys.exit(f'Faltan en {ruta}: {", ".join(faltan)}')
    return v['OPTIX_MQTT_HOST'], int(v['OPTIX_MQTT_PORT']), v['OPTIX_MQTT_USER'], v['OPTIX_MQTT_PASS'], \
        v.get('AMR_ID', 'amr1')


def payload(tags):
    return json.dumps({'Timestamp': datetime.now(timezone.utc).astimezone().isoformat(),
                       'Records': [{'TagName': k, 'Value': x} for k, x in tags.items()]}, ensure_ascii=False)


def leer_optix(data):
    """{nombre_corto: valor} desde el formato Optix (texto plano -> Comando)."""
    texto = data.decode('utf-8', errors='replace').strip()
    try:
        d = json.loads(texto)
    except json.JSONDecodeError:
        return {'Comando': texto}
    tags = {}
    if isinstance(d, dict):
        for r in d.get('Records', []):
            if isinstance(r, dict) and 'TagName' in r:
                tags[str(r['TagName']).split('/')[-1]] = r.get('Value')
    elif isinstance(d, str):
        tags['Comando'] = d
    return tags


def es_verdadero(x):
    return x is True or (isinstance(x, (int, float)) and x == 1) or str(x).strip().lower() in VERDES


class Puente:
    def __init__(self):
        host, port, user, password, amr = leer_credenciales()
        self.t_cmd, self.t_estado = f'{amr}/comando', f'{amr}/estado'
        self.t_rutina, self.t_pieza = f'{amr}/rutina', f'{amr}/pieza_entregada'
        self.lock = threading.Lock()
        self.proc = None
        self.rutina, self.paso, self.ciclos = 'DETENIDA', 'NINGUNO', 0
        self.respuesta, self.pieza_entregada = 'NUC lista', False
        self.ultimo_error = ''
        self.empezar_previo = None        # ultimo valor de EmpezarRutina (para el flanco false -> true)

        try:
            self.mqtt = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1, client_id=f'MOMA_{amr.upper()}_RUTINA')
        except AttributeError:
            self.mqtt = mqtt.Client(client_id=f'MOMA_{amr.upper()}_RUTINA')
        self.mqtt.username_pw_set(user, password)
        self.mqtt.will_set(self.t_estado, payload({'Conectado': False}), qos=1, retain=True)
        self.mqtt.on_connect = self.on_connect
        self.mqtt.on_message = self.on_message
        self.mqtt.reconnect_delay_set(min_delay=1, max_delay=10)
        self.mqtt.connect_async(host, port, 30)
        self.mqtt.loop_start()
        print(f'optix_rutina: broker {host}:{port}, tópicos {amr}/... | rutina real: {RUTA} --si', flush=True)

    # ---------------- MQTT ----------------
    def on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            client.subscribe(self.t_cmd, qos=1)
            print('Conectado al broker de Optix', flush=True)
            self.publicar()
            self.publicar_pieza()
        else:
            print(f'Optix rechazo la conexion: rc={rc}', flush=True)

    def on_message(self, client, userdata, msg):
        if len(msg.payload) > MAX_PAYLOAD:
            return
        tags = leer_optix(bytes(msg.payload))
        comando = str(tags.get('Comando', '') or '').strip().upper()
        detener = 'DetenerRutina' in tags and es_verdadero(tags['DetenerRutina'])
        flanco = False
        if 'EmpezarRutina' in tags:
            valor = es_verdadero(tags['EmpezarRutina'])
            flanco = valor and self.empezar_previo is not True
            self.empezar_previo = valor
        if detener or comando == 'DETENER':
            self.detener()
        elif flanco or comando == 'INICIAR':
            if msg.retain:
                self.responder('EmpezarRutina ignorado: llego como mensaje retenido (al reconectar)')
            else:
                self.empezar()

    def publicar(self):
        with self.lock:
            tags = {'Rutina': self.rutina, 'Paso': self.paso, 'Ciclos': self.ciclos,
                    'Respuesta': self.respuesta, 'PiezaEntregada': self.pieza_entregada}
        self.mqtt.publish(self.t_rutina, payload(tags), qos=1, retain=True)
        self.mqtt.publish(self.t_estado, payload({'Conectado': True}), qos=1, retain=True)

    def publicar_pieza(self):
        with self.lock:
            valor = self.pieza_entregada
        self.mqtt.publish(self.t_pieza, payload({'PiezaEntregada': valor}), qos=1, retain=True)

    def responder(self, texto):
        with self.lock:
            self.respuesta = texto
        print(f'» {texto}', flush=True)
        self.publicar()

    # ---------------- rutina ----------------
    def empezar(self):
        with self.lock:
            if self.proc is not None and self.proc.poll() is None:
                ocupado = 'ya hay una rutina en curso'
            elif self.rutina == 'FALLA':
                ocupado = 'la rutina quedo en FALLA: revisar el robot y mandar DetenerRutina = true'
            else:
                ocupado = ''
                self.rutina, self.paso, self.pieza_entregada, self.ultimo_error = 'EJECUTANDO', 'ARRANCANDO', False, ''
        if ocupado:
            self.responder(f'EmpezarRutina ignorado: {ocupado}')
            return
        self.publicar_pieza()                      # PiezaEntregada = false al empezar
        self.responder('EmpezarRutina: OK, rutina en curso')
        env = dict(os.environ, PYTHONUNBUFFERED='1')
        proc = subprocess.Popen([str(RUTA), '--si'], cwd=str(WS), env=env, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
        with self.lock:
            self.proc = proc
        threading.Thread(target=self.leer_salida, args=(proc,), daemon=True).start()

    def leer_salida(self, proc):
        for linea in proc.stdout:
            linea = linea.rstrip('\n')
            print(f'  {linea}', flush=True)
            if linea.startswith('@@PASO '):
                with self.lock:
                    self.paso = linea[7:].strip()
                self.publicar()
            elif linea.startswith('@@PIEZA_ENTREGADA'):
                with self.lock:
                    self.pieza_entregada = True
                    self.ciclos += 1
                    n = self.ciclos
                self.publicar_pieza()
                self.responder(f'Pieza entregada (ciclo {n})')
            elif '✖' in linea:
                with self.lock:
                    self.ultimo_error = linea.replace('✖', '').strip()
        codigo = proc.wait()
        with self.lock:
            if self.proc is proc:
                self.proc = None
            if codigo == 0:
                self.rutina, self.paso = 'DETENIDA', 'EN_INICIO'
                texto = 'Rutina completa: en INICIO, esperando EmpezarRutina'
            elif self.paso == 'DETENIDA_POR_OPTIX':
                self.rutina = 'DETENIDA'
                texto = 'Rutina detenida por Optix (./cobot.sh recover y regresar el robot a inicio)'
            else:
                self.rutina = 'FALLA'
                texto = (f'FALLA en {self.paso}: {self.ultimo_error or f"codigo {codigo}"}. '
                         'Revisar el robot; DetenerRutina = true para rearmar')
        self.responder(texto)

    def detener(self):
        with self.lock:
            proc = self.proc
        if proc is None or proc.poll() is not None:
            with self.lock:
                en_falla = self.rutina == 'FALLA'
                if en_falla:
                    self.rutina, self.paso = 'DETENIDA', 'NINGUNO'
            self.responder('DetenerRutina: falla reconocida, se acepta EmpezarRutina otra vez' if en_falla
                           else 'DetenerRutina: no habia rutina en curso')
            return
        with self.lock:
            self.paso = 'DETENIDA_POR_OPTIX'
        proc.send_signal(signal.SIGINT)            # como Ctrl+C: cancela Nav2 y para el brazo
        self.responder('DetenerRutina: deteniendo (despues ./cobot.sh recover)')

    def cerrar(self):
        with self.lock:
            proc = self.proc
        if proc is not None and proc.poll() is None:
            proc.send_signal(signal.SIGINT)
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
        self.mqtt.publish(self.t_estado, payload({'Conectado': False}), qos=1, retain=True)
        time.sleep(0.3)
        self.mqtt.loop_stop()
        self.mqtt.disconnect()


def main():
    p = Puente()
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
    try:
        while True:
            time.sleep(PERIODO_S)
            p.publicar()
    except KeyboardInterrupt:
        print('\nCerrando optix_rutina (si habia rutina, se detiene)...', flush=True)
    finally:
        p.cerrar()


if __name__ == '__main__':
    main()
