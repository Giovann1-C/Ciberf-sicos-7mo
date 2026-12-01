#!/usr/bin/env python3
"""Interfaz web del MoMa, estilo MiR: mapa, estaciones, misiones, brazo, gripper y STOP desde el navegador.

Lo llama ./web.sh (con ./start.sh corriendo en OTRA terminal). Escucha en:
  http://10.8.0.2:8090   por WireGuard (si la NUC esta en el tunel)
  http://127.0.0.1:8090  en la misma NUC
Hace lo mismo que ./ruta.sh, ./demo.sh ir y ./cobot.sh: usa el nodo de tools/ruta.py (Nav2, MoveIt, moma_horizontal,
gripper, vision y STOP), asi que se comporta igual que los .sh.

Seguridad:
  - Solo una tarea a la vez. STOP siempre se acepta: cancela Nav2 y MoveIt, frena el chasis y manda /cobot/stop
    (la NXP queda bloqueada: boton "Desbloquear brazo" = ./cobot.sh recover).
  - Las ordenes que mueven el robot exigen que la pagina confirme que hay alguien junto al robot con el paro.
  - Si ninguna pagina abierta pregunta el estado en LATIDO_MAX_S (se cerro el navegador o se cayo la conexion)
    y hay una tarea corriendo, se manda STOP solo.
  - Solo acepta ordenes con el encabezado X-MoMa y un Host conocido (otra pagina web no puede mandar ordenes).
"""
import base64
import collections
import io
import json
import math
import os
import re
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import OccupancyGrid
from rcl_interfaces.msg import Log
from rclpy.executors import MultiThreadedExecutor
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy, qos_profile_sensor_data
from rclpy.signals import SignalHandlerOptions
from rclpy.time import Time
from sensor_msgs.msg import Image
from std_msgs.msg import String
from std_srvs.srv import Trigger

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cobot as C  # noqa: E402  (motores, guardado y causas de bloqueo de la NXP)
import ruta as R   # noqa: E402  (mismo nodo y pasos que ./ruta.sh)

try:
    import cv2
    import numpy as np
except ImportError:          # sin OpenCV la pagina funciona igual, solo sin camara
    cv2 = None

DIRECCIONES = ('10.8.0.2', '127.0.0.1')
PUERTO = 8090
LATIDO_MAX_S = 5.0
CAMARA = '/camara/image_raw'
HTML = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'web.html')
ANSI = re.compile(r'\x1b\[[0-9;]*m')
NOMBRE = re.compile(r'[a-z0-9_]{1,30}')


class Bitacora(io.TextIOBase):
    """Copia todo lo que se imprime (los mensajes de ruta.py / vision.py) a la terminal y a la pagina."""

    def __init__(self, original):
        self.original = original
        self.lineas = collections.deque(maxlen=200)
        self.n = 0
        self.resto = ''
        self.candado = threading.Lock()

    def write(self, texto):
        self.original.write(texto)
        with self.candado:
            self.resto += texto
            while '\n' in self.resto:
                linea, self.resto = self.resto.split('\n', 1)
                linea = ANSI.sub('', linea).rstrip()
                if linea.strip():
                    self.n += 1
                    self.lineas.append({'n': self.n, 't': time.time(), 'texto': linea})
        return len(texto)

    def flush(self):
        self.original.flush()

    def desde(self, n):
        with self.candado:
            return [l for l in self.lineas if l['n'] > n]


class Detenida(R.Falla):
    pass


class MomaWeb(R.Ruta):
    """El nodo de ./ruta.sh + estado para la pagina (mapa, NXP, bateria, camara) + STOP que corta a media tarea."""

    def __init__(self):
        super().__init__()
        self.cli['recover'] = self.create_client(Trigger, '/cobot/nxp_recover')
        self.abortar = False
        self.mapa = None
        self.mapa_json = None
        self.nxp = None
        self.nxp_frame = {}
        self.bateria = None
        self.banderas = None
        self.imagen = None
        self.jpeg = None
        self.pub_cmd = self.create_publisher(Twist, '/cmd_vel', 10)
        qos_mapa = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL,
                              reliability=ReliabilityPolicy.RELIABLE)
        self.create_subscription(OccupancyGrid, '/map', self._on_mapa, qos_mapa)
        self.create_subscription(String, '/nxp/status_raw', self._on_nxp, 50)
        self.create_subscription(Log, '/rosout', self._on_rosout, 100)
        if cv2 is not None:
            self.create_subscription(Image, CAMARA, self._on_imagen, qos_profile_sensor_data)

    # ---------- suscripciones ----------
    def _on_mapa(self, m):
        datos = bytes(255 if v < 0 else v for v in m.data)
        self.mapa = m
        self.mapa_json = {'id': f'{m.header.stamp.sec}.{m.header.stamp.nanosec}.{m.info.width}x{m.info.height}',
                          'ancho': m.info.width, 'alto': m.info.height, 'resolucion': m.info.resolution,
                          'origen': [m.info.origin.position.x, m.info.origin.position.y],
                          'datos': base64.b64encode(datos).decode()}

    def _on_nxp(self, msg):
        t = msg.data
        if t.startswith('STAT '):
            partes = t.split(maxsplit=2)
            if len(partes) == 3:
                self.nxp_frame[partes[1]] = {k: int(v) for k, v in C.CAMPO.findall(partes[2])}
        elif t.startswith('SYNC ') and all(m in self.nxp_frame for m in C.MOTORES):
            s = {k: int(v) for k, v in C.CAMPO.findall(t)}
            pos = [self.nxp_frame[m].get('POS100', 0) / 100.0 for m in C.MOTORES]
            if s.get('ESTOP'):
                estado, causa = 'paro', 'Paro físico presionado: soltarlo y desbloquear'
            elif s.get('RECOV') or s.get('BLOQ'):
                estado, causa = 'bloqueado', C.CAUSAS.get(s.get('WHY', 0), f'causa {s.get("WHY")}')
            else:
                estado, causa = 'listo', ''
            self.nxp = {'estado': estado, 'causa': causa, 'motores': pos, 't': time.time(),
                        'guardado': all(abs(p - C.GUARDADO[m]) <= 0.6 for p, m in zip(pos, C.MOTORES))}

    def _on_rosout(self, m):
        if m.name != 'wheel_bridge':
            return
        b = re.search(r'Bateria: ([\d.]+) V', m.msg)
        if b:
            self.bateria = (float(b.group(1)), time.time())
        elif m.msg.startswith('Banderas: '):
            self.banderas = m.msg[len('Banderas: '):]

    def _on_imagen(self, m):
        self.imagen = (m, time.time())
        self.jpeg = None

    def jpeg_camara(self):
        if self.imagen is None or time.time() - self.imagen[1] > 3.0:
            return None
        if self.jpeg is None:
            m = self.imagen[0]
            canales = {'rgb8': 3, 'bgr8': 3, 'mono8': 1}.get(m.encoding)
            if canales is None:
                return None
            img = np.frombuffer(bytes(m.data), np.uint8).reshape(m.height, m.step)[:, :m.width * canales]
            img = img.reshape(m.height, m.width, canales) if canales == 3 else img
            if m.encoding == 'rgb8':
                img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
            self.jpeg = cv2.imencode('.jpg', img, [cv2.IMWRITE_JPEG_QUALITY, 70])[1].tobytes()
        return self.jpeg

    def pose_actual(self):
        """(x, y, yaw_deg) en el mapa sin esperar; None si AMCL todavia no ubica al robot."""
        try:
            tr = self.tf.lookup_transform(R.MAPA, R.BASE, Time())
        except Exception:  # noqa: BLE001
            return None
        t = tr.transform.translation
        return {'x': t.x, 'y': t.y, 'yaw': math.degrees(R.V.yaw(tr.transform.rotation))}

    # ---------- cada paso revisa si se pidio STOP ----------
    def revisar(self):
        if self.abortar:
            raise Detenida('Detenida con STOP')

    def ir(self, *a):
        self.revisar()
        return super().ir(*a)

    def pose_brazo(self, *a):
        self.revisar()
        return super().pose_brazo(*a)

    def gripper(self, *a):
        self.revisar()
        return super().gripper(*a)

    def punto(self, *a):
        self.revisar()
        return super().punto(*a)

    def parar(self):
        """STOP: brazo (/cobot/stop) y chasis (cancelar Nav2 + /cmd_vel en cero) al mismo tiempo."""
        self.abortar = True
        brazo = threading.Thread(target=self.llamar, args=('stop', 5.0), daemon=True)
        brazo.start()
        for _ in range(5):
            self.pub_cmd.publish(Twist())
            time.sleep(0.02)
        self.cancelar_nav()
        if self.meta_brazo is not None:
            self.esperar(self.meta_brazo.cancel_goal_async(), 3.0)
        brazo.join(timeout=6.0)


def rutina_completa(n):
    """Lo mismo que ./ruta.sh sin argumentos."""
    est = R.leer_estaciones()
    r = est['rutina']
    for clave in ('recoger', 'dejar', 'final'):
        if r.get(clave) not in est['estaciones']:
            raise R.Falla(f'rutina.{clave} = "{r.get(clave)}" no es una estacion grabada')
    faltan = [p for p in ('guardado', 'busqueda', 'transporte', 'dejar') if p not in R.leer_poses()]
    if faltan:
        raise R.Falla('Faltan poses del brazo: ' + ', '.join(faltan) + ' (./demo.sh grabar NOMBRE)')
    n.pose_mapa()
    t0 = time.monotonic()
    n.pose_brazo('guardado')
    n.ir(r['recoger'], est)
    n.recoger()
    n.ir(r['dejar'], est)
    n.dejar()
    n.ir(r['final'], est)
    R.ok(f'RUTINA COMPLETA en {time.monotonic() - t0:.0f} s')


def rutina_lista():
    try:
        est = R.leer_estaciones()
        poses = R.leer_poses()
    except Exception as e:  # noqa: BLE001
        return {'ok': False, 'faltan': [str(e)]}
    faltan = [f'estación "{est["rutina"].get(c)}" ({c})' for c in ('recoger', 'dejar', 'final')
              if est['rutina'].get(c) not in est['estaciones']]
    faltan += [f'pose "{p}"' for p in ('guardado', 'busqueda', 'transporte', 'dejar') if p not in poses]
    return {'ok': not faltan, 'faltan': faltan}


class Tareas:
    """Una sola tarea a la vez, en su propio hilo. STOP la corta."""

    def __init__(self, nodo):
        self.nodo = nodo
        self.actual = None
        self.hilo = None
        self.mueve = False
        self.candado = threading.Lock()
        self.ultimo_latido = time.monotonic()

    def ocupado(self):
        return self.hilo is not None and self.hilo.is_alive()

    def lanzar(self, nombre, funcion, mueve=True):
        with self.candado:
            if self.ocupado():
                return False, f'Ya hay una tarea en curso: {self.actual["nombre"]}'
            self.nodo.abortar = False
            self.mueve = mueve
            self.actual = {'nombre': nombre, 'estado': 'corriendo', 'inicio': time.time(), 'fin': None,
                           'mensaje': ''}
            self.hilo = threading.Thread(target=self._correr, args=(funcion,), daemon=True)
            self.hilo.start()
        return True, f'{nombre}: iniciada'

    def _correr(self, funcion):
        nombre = self.actual['nombre']
        print(f'━━ {nombre}', flush=True)
        try:
            funcion()
            estado, mensaje = 'ok', 'Terminada'
            R.ok(f'{nombre}: terminada')
        except Detenida as e:
            estado, mensaje = 'detenida', str(e)
            R.aviso(f'{nombre}: {mensaje}')
        except R.Falla as e:
            estado, mensaje = ('detenida', 'Detenida con STOP') if self.nodo.abortar else ('fallo', str(e))
            (R.aviso if self.nodo.abortar else R.mal)(f'{nombre}: {mensaje}')
        except Exception as e:  # noqa: BLE001
            estado, mensaje = 'fallo', f'Error inesperado: {e}'
            R.mal(f'{nombre}: {mensaje}')
        self.actual.update(estado=estado, mensaje=mensaje, fin=time.time())

    def detener(self, motivo):
        R.aviso(f'■ STOP ({motivo}): cancelando navegacion y parando el brazo')
        self.nodo.parar()
        if self.actual and self.actual['estado'] == 'corriendo':
            self.actual['mensaje'] = 'Deteniendo…'
        R.aviso('■ Detenido. Para mover el brazo otra vez: Desbloquear brazo (./cobot.sh recover)')

    def vigilar(self):
        """STOP solo si se cierra la pagina (o se cae la conexion) con el robot moviendose."""
        while True:
            time.sleep(1.0)
            if self.ocupado() and self.mueve and time.monotonic() - self.ultimo_latido > LATIDO_MAX_S \
                    and not self.nodo.abortar:
                self.detener(f'sin conexion con la pagina por mas de {LATIDO_MAX_S:.0f} s')


def estado(n, tareas, bitacora, desde):
    tareas.ultimo_latido = time.monotonic()
    try:
        est = R.leer_estaciones()
    except Exception:  # noqa: BLE001
        est = {'estaciones': {}, 'rutina': {}}
    try:
        poses = list(R.leer_poses())
    except Exception:  # noqa: BLE001
        poses = []
    nxp = n.nxp if n.nxp and time.time() - n.nxp['t'] < 5.0 else None
    bat = n.bateria[0] if n.bateria and time.time() - n.bateria[1] < 120 else None
    return {
        'sistema': {'nav2': n.nav.server_is_ready(), 'moveit': n.move.server_is_ready(),
                    'brazo': n.cli['stop'].service_is_ready(), 'gripper': n.cli['abrir'].service_is_ready(),
                    'vision': n.cli['locate'].service_is_ready(), 'mapa': n.mapa is not None,
                    'camara': n.imagen is not None and time.time() - n.imagen[1] < 3.0},
        'pose': n.pose_actual(),
        'brazo': nxp,
        'bateria_v': bat,
        'banderas': n.banderas,
        'tarea': tareas.actual,
        'ocupado': tareas.ocupado(),
        'mapa_id': n.mapa_json['id'] if n.mapa_json else None,
        'estaciones': est['estaciones'],
        'rutina': est['rutina'],
        'rutina_lista': rutina_lista(),
        'poses': poses,
        'bitacora': bitacora.desde(desde),
    }


def orden(n, tareas, d):
    """(exito, mensaje) de una orden de la pagina."""
    accion = d.get('accion')
    if accion == 'stop':
        threading.Thread(target=tareas.detener, args=('desde la pagina',), daemon=True).start()
        return True, 'STOP enviado'

    if accion == 'grabar':
        nombre = str(d.get('nombre', '')).strip()
        if not NOMBRE.fullmatch(nombre):
            return False, 'Nombre: minúsculas, números y _ (máx. 30)'

        def grabar():
            x, y, g = n.pose_mapa()
            R.ok(f'Guardada en estaciones.yaml:  {R.grabar_estacion(nombre, x, y, g)}')
        return tareas.lanzar(f'Guardar estación "{nombre}"', grabar, mueve=False)

    if accion == 'recover':
        def recover():
            exito, m = n.llamar('recover', 25.0)
            if not exito:
                raise R.Falla('Sigue bloqueada (¿brazo quieto y paro suelto?): ' + m[:200])
        return tareas.lanzar('Desbloquear brazo', recover, mueve=False)

    # De aqui en adelante, todo mueve el robot
    if d.get('supervisor') is not True:
        return False, 'Confirma que hay alguien junto al robot con el paro físico'

    if accion == 'ir':
        nombre = str(d.get('estacion', ''))
        return tareas.lanzar(f'Ir a "{nombre}"', lambda: n.ir(nombre, R.leer_estaciones()))
    if accion == 'ir_punto':
        try:
            x, y, g = (float(d[k]) for k in ('x', 'y', 'yaw'))
        except (KeyError, TypeError, ValueError):
            return False, 'Punto inválido'
        if not all(math.isfinite(v) for v in (x, y, g)):
            return False, 'Punto inválido'
        est = {'estaciones': {'punto del mapa': {'x': x, 'y': y, 'yaw': g}}}
        return tareas.lanzar(f'Ir a ({x:.2f}, {y:.2f})', lambda: n.ir('punto del mapa', est))
    if accion == 'brazo':
        pose = str(d.get('pose', ''))
        return tareas.lanzar(f'Brazo a "{pose}"', lambda: n.pose_brazo(pose))
    if accion == 'gripper' and d.get('modo') in ('abrir', 'cerrar'):
        modo = d['modo']
        return tareas.lanzar(f'{modo.capitalize()} gripper', lambda: n.gripper(modo))
    if accion == 'recoger':
        return tareas.lanzar('Recoger pieza aquí', n.recoger)
    if accion == 'dejar':
        return tareas.lanzar('Dejar pieza aquí', n.dejar)
    if accion == 'rutina':
        return tareas.lanzar('Rutina completa', lambda: rutina_completa(n))
    return False, f'Orden desconocida: {accion}'


def servidor(n, tareas, bitacora, direccion, hosts):
    pagina = open(HTML, 'rb').read()

    class Web(BaseHTTPRequestHandler):
        def do_GET(self):
            if not self.host_ok():
                return
            ruta = self.path.split('?')[0]
            if ruta in ('/', '/index.html'):
                self.responder(200, 'text/html; charset=utf-8', pagina)
            elif ruta == '/api/estado':
                m = re.search(r'desde=(\d+)', self.path)
                cuerpo = estado(n, tareas, bitacora, int(m.group(1)) if m else 0)
                self.responder(200, 'application/json', json.dumps(cuerpo).encode())
            elif ruta == '/api/mapa':
                if n.mapa_json is None:
                    self.responder(404, 'application/json', b'{}')
                else:
                    self.responder(200, 'application/json', json.dumps(n.mapa_json).encode())
            elif ruta == '/api/camara.jpg':
                jpg = n.jpeg_camara()
                self.responder(200, 'image/jpeg', jpg) if jpg else self.responder(404, 'text/plain', b'')
            else:
                self.responder(404, 'text/plain; charset=utf-8', b'No encontrado')

        def do_POST(self):
            if not self.host_ok():
                return
            if self.path != '/api/orden' or self.headers.get('X-MoMa') != '1' \
                    or not self.headers.get('Content-Type', '').startswith('application/json'):
                return self.responder(403, 'text/plain', b'')
            largo = int(self.headers.get('Content-Length', 0))
            if largo > 10_000:
                return self.responder(413, 'text/plain', b'')
            try:
                d = json.loads(self.rfile.read(largo) or b'{}')
                exito, mensaje = orden(n, tareas, d)
            except json.JSONDecodeError:
                exito, mensaje = False, 'JSON inválido'
            self.responder(200, 'application/json', json.dumps({'ok': exito, 'mensaje': mensaje}).encode())

        def host_ok(self):
            if self.headers.get('Host') in hosts:
                return True
            self.responder(403, 'text/plain', b'Host no permitido')
            return False

        def responder(self, codigo, tipo, cuerpo):
            self.send_response(codigo)
            self.send_header('Content-Type', tipo)
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Content-Length', str(len(cuerpo)))
            self.end_headers()
            self.wfile.write(cuerpo)

        def log_message(self, *_):
            pass

    return ThreadingHTTPServer((direccion, PUERTO), Web)


def main():
    bitacora = Bitacora(sys.stdout)
    sys.stdout = bitacora
    rclpy.init(args=['moma_web', '--ros-args', '-r', '__node:=moma_web'], signal_handler_options=SignalHandlerOptions.NO)
    n = MomaWeb()
    ej = MultiThreadedExecutor(num_threads=4)
    ej.add_node(n)
    threading.Thread(target=ej.spin, daemon=True).start()
    tareas = Tareas(n)
    threading.Thread(target=tareas.vigilar, daemon=True).start()

    servidores = []
    hosts = {f'localhost:{PUERTO}'} | {f'{d}:{PUERTO}' for d in DIRECCIONES}
    for d in DIRECCIONES:
        try:
            servidores.append(servidor(n, tareas, bitacora, d, hosts))
            R.ok(f'Interfaz web en http://{d}:{PUERTO}')
        except OSError:
            R.aviso(f'{d} no esta en esta computadora (¿WireGuard apagado?): sin acceso por esa direccion')
    if not servidores:
        R.mal('No pude abrir ninguna direccion')
        return 1
    for s in servidores[1:]:
        threading.Thread(target=s.serve_forever, daemon=True).start()
    print('Salir: Ctrl+C (si hay una tarea en curso, se detiene el robot)', flush=True)
    try:
        servidores[0].serve_forever()
    except KeyboardInterrupt:
        if tareas.ocupado():
            tareas.detener('se cerro ./web.sh')
    finally:
        ej.shutdown()
        rclpy.try_shutdown()
    return 0


if __name__ == '__main__':
    sys.exit(main())
