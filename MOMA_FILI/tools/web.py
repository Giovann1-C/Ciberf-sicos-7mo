#!/usr/bin/env python3
"""Interfaz web del MoMa, estilo MiR: mapa, estaciones, misiones, brazo, gripper y STOP desde el navegador.

Lo llama ./web.sh (con ./start.sh corriendo en OTRA terminal). Escucha en:
  http://127.0.0.1:8090  en la misma NUC
  http://10.8.0.2:8090   por WireGuard (si wg0 esta arriba)
  http://100.x.y.z:8090  por Tailscale (si tailscale0 esta arriba; tambien con el nombre de la NUC en Tailscale)
Normalmente NO escucha en el WiFi ni en el cable de red: solo en la propia NUC y en los tuneles.
  ./web.sh demo          MODO DEMO: ademas escucha en la red WiFi actual (p. ej. el hotspot de un telefono), para
                         que quien se conecte a esa red abra la pagina sin instalar nada. Se niega si la red es
                         la del Tec. El firewall tambien debe abrirse: sudo ./remoto/modo_demo.sh on (y off al final).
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
import socket
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np
import rclpy
from geometry_msgs.msg import PoseWithCovarianceStamped, Twist
from nav_msgs.msg import OccupancyGrid
from rcl_interfaces.msg import Log
from rclpy.executors import MultiThreadedExecutor
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy, qos_profile_sensor_data
from rclpy.signals import SignalHandlerOptions
from rclpy.time import Time
from sensor_msgs.msg import Image, JointState, Joy
from std_msgs.msg import Bool, String
from std_srvs.srv import Empty, SetBool, Trigger

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cobot as C  # noqa: E402  (motores, guardado y causas de bloqueo de la NXP)
import demo as D   # noqa: E402  (poses y rutinas de demo_poses.yaml, igual que ./demo.sh)
import ruta as R   # noqa: E402  (mismo nodo y pasos que ./ruta.sh)

try:
    import cv2
except ImportError:          # sin OpenCV la pagina funciona igual, solo sin camara
    cv2 = None

TUNELES = ('wg0', 'tailscale0')       # interfaces por las que se puede entrar desde fuera
PUERTO = 8090
LATIDO_MAX_S = 5.0
CAMARA = '/camara/image_raw'
CAPTURA = '/camara/set_capture'        # usb_cam: false = deja de capturar (la C270 no transmite por USB)
VISTA_CAMARA_S = 4.0                   # sin pedidos de la pagina en este tiempo, la interfaz deja de recibir imagenes
EXPOSICION_S = 2.0                     # al prender la camara para buscar, esperar a que ajuste la exposicion
MANEJO_MAX_S = 0.35                   # sin orden de la pagina en este tiempo, las ruedas reciben cero
MANEJO_LIMITES = (0.3, 0.3, 1.0)      # vx, vy (m/s), giro (rad/s): los mismos topes del puente de ruedas
INICIO_BRAZO = (0.40, 0.0, 0.40)      # m: punto seguro al salir de GUARDADO (igual que RB del control)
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


def _twist(vx, vy, wz):
    t = Twist()
    t.linear.x, t.linear.y, t.angular.z = float(vx), float(vy), float(wz)
    return t


class MomaWeb(R.Ruta):
    """El nodo de ./ruta.sh + estado para la pagina (mapa, NXP, bateria, camara) + STOP que corta a media tarea."""

    def __init__(self):
        super().__init__()
        self.cli['recover'] = self.create_client(Trigger, '/cobot/nxp_recover')
        self.cli['pinza'] = self.create_client(Trigger, '/gripper/estado')
        self.cli_quieto = self.create_client(Empty, '/request_nomotion_update')
        self.pub_ubicar = self.create_publisher(PoseWithCovarianceStamped, '/initialpose', 10)
        self.q_brazo = None
        self.manejo = None          # (vx, vy, wz, instante) de la ultima orden de manejo
        self.manejo_activo = False
        self.modo_manual = False    # MANUAL = se maneja con el control de Xbox; la pagina no mueve el robot
        self.xbox = None            # estado que publica moma_xbox: AMR, COBOT o DESACTIVADO
        self.t_joy = 0.0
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
        # /odom lo suscribe vision.py y aqui no se usa: fuera (son decenas de mensajes por segundo)
        for s in list(self.subscriptions):
            if s.topic_name == '/odom':
                self.destroy_subscription(s)
        self.pub_modo = self.create_publisher(Bool, '/moma/control_manual', qos_mapa)
        self.create_subscription(String, '/moma/xbox', self._on_xbox, qos_mapa)
        self.create_subscription(Joy, '/joy', self._on_joy, 10)
        self.poner_modo(False)
        # Camara: la interfaz solo recibe imagenes mientras una pagina las esta viendo (cada imagen de 640x480 cuesta
        # CPU aunque nadie la mire). Apagarla con el boton detiene la captura en la propia camara.
        self.cli_captura = self.create_client(SetBool, CAPTURA)
        self.camara_on = True           # start.sh la arranca capturando
        self.sub_img = None
        self.t_vista = 0.0
        self.candado_img = threading.Lock()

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

    def _on_xbox(self, m):
        self.xbox = m.data

    def _on_joy(self, _):
        self.t_joy = time.monotonic()

    def poner_modo(self, manual):
        """AUTOMATICO (la pagina y Nav2 mueven el robot) o MANUAL (el control de Xbox; la pagina no mueve)."""
        self.modo_manual = manual
        self.manejo = None
        self.pub_modo.publish(Bool(data=manual))

    def control(self):
        return {'conectado': time.monotonic() - self.t_joy < 1.0, 'estado': self.xbox}

    def _on_js(self, m):
        if all(j in m.name for j in R.ARTICULACIONES):
            self.q_brazo = ([math.degrees(m.position[m.name.index(j)]) for j in R.ARTICULACIONES], time.time())

    def brazo_actual(self, espera_s=3.0):
        """Angulos del brazo en grados (como ./demo.sh grabar), o None si no llega /joint_states.
        Se suscribe solo mientras lo necesita: /joint_states llega a ~70 Hz."""
        self.q_brazo = None
        sub = self.create_subscription(JointState, '/joint_states', self._on_js, 20)
        fin = time.monotonic() + espera_s
        while self.q_brazo is None and time.monotonic() < fin:
            time.sleep(0.05)
        self.destroy_subscription(sub)
        return self.q_brazo[0] if self.q_brazo else None

    # ---------- manejar las ruedas desde la pagina (como ./teclado.sh o LB del control) ----------
    def manejar(self, vx, vy, wz):
        lx, ly, lw = MANEJO_LIMITES
        self.manejo = (max(-lx, min(lx, vx)), max(-ly, min(ly, vy)), max(-lw, min(lw, wz)), time.monotonic())

    def manejo_continuo(self):
        """20 Hz: publica /cmd_vel mientras la pagina siga mandando; si deja de mandar, un cero y nada mas
        (igual que el control: no estorba a Nav2 ni al teclado cuando no se usa)."""
        while True:
            time.sleep(0.05)
            m = self.manejo
            if m is not None and time.monotonic() - m[3] < MANEJO_MAX_S:
                self.pub_cmd.publish(_twist(*m[:3]))
                self.manejo_activo = True
            elif self.manejo_activo:
                self.pub_cmd.publish(Twist())
                self.manejo_activo = False

    def ubicar(self, x, y, yaw_deg):
        """Como 2D Pose Estimate de RViz: le dice a AMCL donde esta el robot."""
        m = PoseWithCovarianceStamped()
        m.header.frame_id = R.MAPA
        m.header.stamp = self.get_clock().now().to_msg()
        a = math.radians(yaw_deg)
        m.pose.pose.position.x, m.pose.pose.position.y = x, y
        m.pose.pose.orientation.z, m.pose.pose.orientation.w = math.sin(a / 2), math.cos(a / 2)
        m.pose.covariance[0] = m.pose.covariance[7] = 0.25
        m.pose.covariance[35] = 0.0685
        self.pub_ubicar.publish(m)

    def _on_imagen(self, m):
        self.imagen = (m, time.time())
        self.jpeg = None

    # ---------- camara: encender / apagar y recibir imagenes solo si alguien mira ----------
    def poner_camara(self, encender):
        """(exito, mensaje). Apagada = usb_cam deja de capturar: sin USB, sin imagenes, sin trabajo del detector."""
        if not self.cli_captura.wait_for_service(timeout_sec=2.0):
            return False, 'La cámara no responde (¿corre ./start.sh?)'
        fut = self.cli_captura.call_async(SetBool.Request(data=encender))
        r = self.esperar(fut, 5.0)
        # usb_cam 0.8.1 contesta success=false aunque si lo hace: el mensaje dice lo que hizo
        hecho = r is not None and (r.success or r.message == ('Start Capturing' if encender else 'Stop Capturing'))
        if not hecho:
            return False, 'La cámara no aceptó la orden' + (f': {r.message}' if r else '')
        self.camara_on = encender
        if not encender:
            self.dejar_de_ver()
        return True, 'Cámara encendida' if encender else 'Cámara apagada'

    def ver_camara(self):
        """La pagina pidio una imagen: recibirlas por unos segundos."""
        self.t_vista = time.monotonic()
        if cv2 is None or not self.camara_on:
            return
        with self.candado_img:
            if self.sub_img is None:
                self.sub_img = self.create_subscription(Image, CAMARA, self._on_imagen, qos_profile_sensor_data)

    def dejar_de_ver(self):
        with self.candado_img:
            if self.sub_img is not None:
                self.destroy_subscription(self.sub_img)
                self.sub_img = None
            self.imagen = None
            self.jpeg = None

    def revisar_vista(self):
        if self.sub_img is not None and time.monotonic() - self.t_vista > VISTA_CAMARA_S:
            self.dejar_de_ver()

    def llamar(self, nombre, espera_s):
        """Si la camara esta apagada y hay que buscar la pieza: prenderla, buscar y volver a apagarla."""
        if nombre != 'locate' or self.camara_on:
            return super().llamar(nombre, espera_s)
        print('▶ La cámara estaba apagada: encendiéndola para buscar la pieza...', flush=True)
        exito, m = self.poner_camara(True)
        if not exito:
            return False, m
        try:
            time.sleep(EXPOSICION_S)
            return super().llamar(nombre, espera_s)
        finally:
            self.poner_camara(False)
            print('  Cámara apagada otra vez', flush=True)

    def jpeg_camara(self):
        self.ver_camara()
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
        self.manejo = None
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


def leer_demo():
    """(posiciones, rutinas, pausa) de demo_poses.yaml; demo.py sale con sys.exit si el archivo esta mal."""
    try:
        return D.leer_archivo()
    except SystemExit as e:
        raise R.Falla(str(e))


def rutina_demo(n, nombre, vueltas):
    """Lo mismo que ./demo.sh NOMBRE VUELTAS."""
    _, rutinas, pausa = leer_demo()
    if nombre not in rutinas:
        raise R.Falla(f'No existe la rutina "{nombre}"')
    pasos = rutinas[nombre] or []
    for v in range(vueltas):
        for k, paso in enumerate(pasos, 1):
            n.revisar()
            print(f'▶ [{k}/{len(pasos)}] {paso}' + (f' (vuelta {v + 1}/{vueltas})' if vueltas > 1 else ''), flush=True)
            if paso in D.PASOS_GRIPPER:
                exito, m = n.llamar(paso, 20.0)
                if not exito and 'sin sentir' not in m:
                    raise R.Falla(f'Gripper ({paso}): {m}')
                (R.ok if exito else R.aviso)(f'Gripper ({paso}): {m}')
            else:
                n.pose_brazo(paso)
            time.sleep(pausa)


def buscar_pieza(n):
    """Como Enter en ./vision.sh: busca la pieza y revisa si se alcanza. No mueve nada."""
    exito, msg = n.llamar('locate', 60.0)
    if not exito:
        raise R.Falla(f'Sin pieza: {msg}')
    v = dict(kv.split('=') for kv in msg.split())
    p = np.array([float(v['x']), float(v['y']), float(v['z'])])
    R.ok(f'Pieza en x={p[0]:.3f} y={p[1]:.3f} z={p[2]:.3f} m')
    alcanzable, m = n.evaluar(p)
    (R.ok if alcanzable else R.aviso)(('Alcanzable: ' if alcanzable else 'No alcanzable: ') + m)


def punto_brazo(n, p, ejecutar):
    """Como tools/moma_ir.py X Y Z [--ver]: gripper horizontal a un punto del chasis."""
    alcanzable, m = n.evaluar(p)
    if not alcanzable:
        raise R.Falla(f'No alcanzable: {m}')
    R.ok(f'Alcanzable: {m}')
    if ejecutar:
        n.punto(p, f'Brazo a ({p[0]:.2f}, {p[1]:.2f}, {p[2]:.2f})')
        R.ok('Brazo en el punto')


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
            if mueve and self.nodo.manejo_activo:
                return False, 'Suelta los controles de manejo primero'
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
            self.nodo.revisar_vista()
            if self.ocupado() and self.mueve and time.monotonic() - self.ultimo_latido > LATIDO_MAX_S \
                    and not self.nodo.abortar:
                self.detener(f'sin conexion con la pagina por mas de {LATIDO_MAX_S:.0f} s')


def rutinas_demo():
    try:
        return list(leer_demo()[1])
    except Exception:  # noqa: BLE001
        return []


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
                    'camara': n.camara_on and n.cli_captura.service_is_ready()},
        'camara_on': n.camara_on,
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
        'rutinas_demo': rutinas_demo(),
        'manejando': n.manejo_activo,
        'modo_manual': n.modo_manual,
        'control': n.control(),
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

    if accion == 'ubicar':
        try:
            x, y, g = (float(d[k]) for k in ('x', 'y', 'yaw'))
        except (KeyError, TypeError, ValueError):
            return False, 'Punto inválido'
        n.ubicar(x, y, g)
        R.ok(f'Robot ubicado en el mapa: x={x:.2f} y={y:.2f} giro={g:.0f}° (revisa que el LiDAR caiga en las paredes)')
        return True, 'Ubicación enviada a AMCL'
    if accion == 'reubicar_quieto':
        if not n.cli_quieto.wait_for_service(timeout_sec=2.0):
            return False, 'AMCL no responde (¿start.sh con map_name:=?)'
        n.cli_quieto.call_async(Empty.Request())
        return True, 'AMCL se va a reacomodar con el robot quieto'
    if accion == 'pinza':
        exito, m = n.llamar('pinza', 12.0)
        if not exito:
            return False, f'Gripper: {m}'
        c = dict(C.CAMPO_TXT.findall(m))
        texto = (f'Gripper {c.get("EST", "?")} · {c.get("ANG", "?")}° · fuerza {c.get("F", "?")} '
                 f'(agarra en {c.get("U", "?")})')
        print(texto, flush=True)
        return True, texto
    if accion == 'grabar_pose':
        nombre = str(d.get('nombre', '')).strip()
        if not NOMBRE.fullmatch(nombre) or nombre in D.PASOS_GRIPPER:
            return False, 'Nombre: minúsculas, números y _ (no puede ser abrir ni cerrar)'
        q = n.brazo_actual()
        if q is None:
            return False, 'No llega /joint_states (¿corre ./start.sh?)'

        def grabar_pose():
            try:
                R.ok(f'Guardada en demo_poses.yaml:  {D.grabar_en_archivo(nombre, q)}')
            except SystemExit as e:
                raise R.Falla(str(e))
        return tareas.lanzar(f'Grabar pose "{nombre}"', grabar_pose, mueve=False)
    if accion == 'buscar':
        return tareas.lanzar('Buscar pieza (sin mover)', lambda: buscar_pieza(n), mueve=False)
    if accion == 'punto' and d.get('ejecutar') is not True:
        try:
            p = np.array([float(d[k]) for k in ('x', 'y', 'z')])
        except (KeyError, TypeError, ValueError):
            return False, 'Punto inválido'
        return tareas.lanzar(f'Vista previa ({p[0]:.2f}, {p[1]:.2f}, {p[2]:.2f})',
                             lambda: punto_brazo(n, p, False), mueve=False)

    if accion == 'camara':
        exito, m = n.poner_camara(d.get('encender') is True)
        if exito:
            R.ok(m + ('' if n.camara_on else ' (ahorro de energía; se enciende sola para buscar la pieza)'))
        return exito, m

    if accion == 'modo':
        manual = d.get('manual') is True
        if manual == n.modo_manual:
            return True, 'Ya estaba en ese modo'
        if manual:
            if d.get('supervisor') is not True:
                return False, 'Confirma que hay alguien junto al robot con el paro físico'
            if tareas.ocupado():
                return False, f'Primero termina o detén la tarea: {tareas.actual["nombre"]}'
            n.poner_modo(True)
            R.aviso('MODO MANUAL: el robot se maneja con el control de Xbox (LB + sticks). '
                    'La pagina no lo mueve hasta volver a Automatico')
            return True, 'Modo manual: usa el control de Xbox'
        n.poner_modo(False)
        R.ok('MODO AUTOMATICO: el control de Xbox queda desactivado (B = STOP sigue funcionando)')
        return True, 'Modo automático'

    # De aqui en adelante, todo mueve el robot
    if d.get('supervisor') is not True:
        return False, 'Confirma que hay alguien junto al robot con el paro físico'
    if n.modo_manual:
        return False, 'Estás en modo manual (control de Xbox): cambia a Automático para mover desde aquí'

    if accion == 'manejar':
        if tareas.ocupado():
            return False, f'Hay una tarea en curso: {tareas.actual["nombre"]}'
        try:
            vx, vy, wz = (float(d[k]) for k in ('vx', 'vy', 'wz'))
        except (KeyError, TypeError, ValueError):
            return False, 'Velocidad inválida'
        if not all(math.isfinite(v) for v in (vx, vy, wz)):
            return False, 'Velocidad inválida'
        n.manejar(vx, vy, wz)
        return True, ''
    if accion == 'punto':
        try:
            p = np.array([float(d[k]) for k in ('x', 'y', 'z')])
        except (KeyError, TypeError, ValueError):
            return False, 'Punto inválido'
        if not (np.all(np.isfinite(p)) and np.all(np.abs(p[:2]) <= 1.0) and -0.3 <= p[2] <= 1.2):
            return False, 'Punto fuera de rango (x, y entre -1 y 1 m; z entre -0.3 y 1.2 m)'
        return tareas.lanzar(f'Brazo a ({p[0]:.2f}, {p[1]:.2f}, {p[2]:.2f})', lambda: punto_brazo(n, p, True))
    if accion == 'inicializar':
        p = np.array(INICIO_BRAZO)
        return tareas.lanzar('Inicializar brazo', lambda: punto_brazo(n, p, True))
    if accion == 'rutina_demo':
        nombre = str(d.get('nombre', ''))
        try:
            vueltas = int(d.get('vueltas', 1))
        except (TypeError, ValueError):
            return False, 'Vueltas inválidas'
        if not 1 <= vueltas <= 20:
            return False, 'Vueltas: de 1 a 20'
        return tareas.lanzar(f'Rutina de demo "{nombre}" x{vueltas}', lambda: rutina_demo(n, nombre, vueltas))
    if accion == 'apagar':
        def preparar():
            n.gripper('abrir')
            n.pose_brazo('guardado')
            R.ok('Listo para apagar: Ctrl+C en start.sh, luego motores y placa de ruedas')
        return tareas.lanzar('Preparar para apagar', preparar)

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


REDES_PUBLICAS = ('Tec',)              # en estas redes WiFi no se permite el modo demo


def direccion_wifi():
    """(interfaz, IPv4, nombre de la red) de la conexion a internet actual; None si no hay."""
    r = subprocess.run(['ip', '-4', '-o', 'route', 'get', '1.1.1.1'], capture_output=True, text=True)
    m = re.search(r'dev (\S+) .*src (\d+\.\d+\.\d+\.\d+)', r.stdout)
    if not m or m.group(1) in TUNELES:
        return None
    r = subprocess.run(['nmcli', '-t', '-f', 'active,ssid', 'dev', 'wifi'], capture_output=True, text=True)
    red = next((l.split(':', 1)[1] for l in r.stdout.splitlines() if l.startswith('yes:')), '(cable)')
    return m.group(1), m.group(2), red


def direcciones_tuneles():
    """IPv4 de wg0 y tailscale0 que esten arriba ahora mismo."""
    ips = []
    for interfaz in TUNELES:
        r = subprocess.run(['ip', '-4', '-o', 'addr', 'show', 'dev', interfaz], capture_output=True, text=True)
        ips += re.findall(r'inet (\d+\.\d+\.\d+\.\d+)/', r.stdout)
    return ips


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
            host = self.headers.get('Host', '')
            nombre = host.rsplit(':', 1)[0].lower()
            if host in hosts or (host.endswith(f':{PUERTO}') and nombre.endswith('.ts.net')
                                 and nombre.split('.')[0] == socket.gethostname().lower()):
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
    ej = MultiThreadedExecutor(num_threads=2)
    ej.add_node(n)
    threading.Thread(target=ej.spin, daemon=True).start()
    tareas = Tareas(n)
    threading.Thread(target=tareas.vigilar, daemon=True).start()
    threading.Thread(target=n.manejo_continuo, daemon=True).start()

    servidores = []
    direcciones = ['127.0.0.1'] + direcciones_tuneles()
    if 'demo' in sys.argv[1:]:
        wifi = direccion_wifi()
        if wifi is None:
            R.mal('Modo demo: no encuentro la conexion WiFi de la NUC')
            return 1
        interfaz, ip, red = wifi
        if red in REDES_PUBLICAS:
            R.mal(f'Modo demo: la NUC esta en la red "{red}". Ahi cualquiera podria mover el robot: '
                  'conectala al hotspot de un telefono')
            return 1
        direcciones.append(ip)
        R.aviso(f'MODO DEMO en la red "{red}" ({interfaz}): quien este en esa red puede abrir la pagina y mover '
                f'el robot. Compartir esta direccion: http://{ip}:{PUERTO}')
        R.aviso('Firewall: sudo ./remoto/modo_demo.sh on   (al terminar: sudo ./remoto/modo_demo.sh off)')
    hosts = {f'localhost:{PUERTO}', f'{socket.gethostname().lower()}:{PUERTO}'} | \
        {f'{d}:{PUERTO}' for d in direcciones}
    for d in direcciones:
        try:
            servidores.append(servidor(n, tareas, bitacora, d, hosts))
            R.ok(f'Interfaz web en http://{d}:{PUERTO}')
        except OSError as e:
            R.aviso(f'No pude abrir {d}:{PUERTO} ({e})')
    if len(direcciones) == 1:
        R.aviso('Ni WireGuard (wg0) ni Tailscale (tailscale0) estan arriba: solo se abre en esta NUC')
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
        n.poner_modo(True)      # sin interfaz, el control de Xbox vuelve a funcionar como siempre
        if not n.camara_on:
            n.poner_camara(True)    # para vision.sh, ruta.sh y RViz, que esperan la camara encendida
        time.sleep(0.3)
        ej.shutdown()
        rclpy.try_shutdown()
    return 0


if __name__ == '__main__':
    sys.exit(main())
