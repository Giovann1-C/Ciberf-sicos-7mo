#!/usr/bin/env python3
"""Secuencia de la pieza por pasos (lo llama ./vision.sh, con ./start.sh corriendo en otra terminal).

Cada paso se escribe (una letra) y Enter; cada uno espera a que termine el anterior:
  b        brazo a la pose 'busqueda' de demo_poses.yaml (igual que ./demo.sh ir busqueda)
  Enter    BUSCAR: /part/locate (brazo quieto) -> punto de la pieza; vista previa en RViz (no mueve)
  p        PRE-AGARRE: abre el gripper y lo pone horizontal 'pre_agarre' m ANTES de la pieza
  a        AGARRE: avanza en LINEA RECTA hasta la pieza, en pasos de 'paso' m (no barre de lado)
  c        cerrar el gripper (hasta sentir la pieza)          o   abrir el gripper
  l        LEVANTAR 'levantar' m
  s        STOP del brazo (/cobot/stop; despues ./cobot.sh recover)
  q        salir
Protecciones:
  - p solo despues de una busqueda buena y alcanzable; a solo despues de p; l solo despues de a.
  - Ninguno mueve el brazo si el chasis se movio desde la busqueda (mas de 2 cm o 2 grados, segun /odom).
Los puntos van al nodo moma_horizontal (/moma/objetivo y /moma/ver), igual que tools/moma_ir.py; el resultado
(alcanzable, terminado, fallo) se lee de sus mensajes.
"""
import math
import os
import queue
import subprocess
import sys
import threading
import time

import numpy as np
import rclpy
from geometry_msgs.msg import Point
from nav_msgs.msg import Odometry
from rcl_interfaces.msg import Log
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from rclpy.time import Time
from std_srvs.srv import Trigger
from tf2_ros import Buffer, TransformListener

PRE_AGARRE = 0.05          # m: aproximacion, los DEDOS quedan este tanto antes de la pieza (2026-12-01: 0.02 pegaba con la plataforma -> 0.05)
PASO = 0.03                # m por tramo al acercarse: tramos cortos = casi linea recta
FONDO = 0.005              # 2026-12-02: los dedos entran 0.5 cm MAS ALLA del centro de la pieza (antes 0)
                           # m que la punta (Tool_0) entra MAS ALLA del centro de la pieza (+ = mas adentro,
                           # - = se queda antes). Ajustar si el gripper cierra muy en la orilla o empuja la pieza.
LEVANTAR = 0.05            # m
Z_FIJA = 0.565             # m: altura del centro de los dedos al agarrar (2026-12-01: 0.550 + ajuste_z 0.015 = 0.565, ya sin ajuste_z). None = usar la z de la camara
AJUSTE_X = 0.03            # m: se suma a la x de la camara (eje X del AMR, + = hacia el frente). 2026-12-01: quedaba 3 cm corto
MAX_DESPLAZAMIENTO = 0.02  # m de chasis desde la busqueda
MAX_GIRO = math.radians(2.0)
EJE_BRAZO = 'Link_1'       # su origen esta sobre el eje de Joint_0 (la base del brazo gira alrededor de el)
MARCO = 'amr_base_link'
WS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

VERDE, ROJO, AMARILLO, GRIS, X = '\033[32m', '\033[31m', '\033[33m', '\033[90m', '\033[0m'
if not sys.stdout.isatty():
    VERDE = ROJO = AMARILLO = GRIS = X = ''


def ok(t):
    print(f'{VERDE}✔ {t}{X}', flush=True)


def mal(t):
    print(f'{ROJO}✖ {t}{X}', flush=True)


def aviso(t):
    print(f'{AMARILLO}⚠ {t}{X}', flush=True)


def yaw(q):
    return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))


class Vision(Node):
    def __init__(self):
        super().__init__('vision_secuencia')
        self.cli = {n: self.create_client(Trigger, s) for n, s in
                    (('locate', '/part/locate'), ('abrir', '/gripper/abrir'),
                     ('cerrar', '/gripper/cerrar'), ('stop', '/cobot/stop'))}
        self.pub_obj = self.create_publisher(Point, '/moma/objetivo', 10)
        self.pub_ver = self.create_publisher(Point, '/moma/ver', 10)
        self.create_subscription(Odometry, '/odom', self._on_odom, 10)
        self.create_subscription(Log, '/rosout', self._on_log, 100)
        self.logs = queue.Queue()
        self.odom = None
        self.tf = Buffer()
        TransformListener(self.tf, self)

    def _on_odom(self, m):
        p = m.pose.pose
        self.odom = (p.position.x, p.position.y, yaw(p.orientation))

    def _on_log(self, m):
        if m.name == 'moma_horizontal':
            self.logs.put(m.msg)

    # ---------------- utilidades ----------------
    def llamar(self, nombre, espera_s):
        cli = self.cli[nombre]
        if not cli.wait_for_service(timeout_sec=3.0):
            return False, f'el servicio {cli.srv_name} no responde (¿corre ./start.sh?)'
        fut = cli.call_async(Trigger.Request())
        t0 = time.monotonic()
        while not fut.done():
            if time.monotonic() - t0 > espera_s:
                return False, f'{cli.srv_name} no contesto en {espera_s:.0f} s'
            time.sleep(0.05)
        r = fut.result()
        return r.success, r.message

    def vaciar_logs(self):
        while not self.logs.empty():
            self.logs.get_nowait()

    def esperar_log(self, claves, espera_s):
        """Primer mensaje de moma_horizontal que contenga alguna de las claves; None si no llega."""
        t0 = time.monotonic()
        while time.monotonic() - t0 < espera_s:
            try:
                m = self.logs.get(timeout=0.2)
            except queue.Empty:
                continue
            if any(k in m for k in claves):
                return m
        return None

    def eje_brazo(self):
        tr = self.tf.lookup_transform(MARCO, EJE_BRAZO, Time())
        return np.array([tr.transform.translation.x, tr.transform.translation.y])

    def evaluar(self, p):
        """Vista previa en moma_horizontal: True si es alcanzable con el gripper horizontal."""
        self.vaciar_logs()
        self.pub_ver.publish(Point(x=float(p[0]), y=float(p[1]), z=float(p[2])))
        m = self.esperar_log((' OK -> ', 'NO valido', 'Aun no tengo'), 20.0)
        if m is None:
            return False, 'moma_horizontal no contesto (¿corre ./start.sh?)'
        return ' OK -> ' in m, m

    def mover(self, p):
        """Manda el punto a moma_horizontal y espera a que el brazo termine. (exito, mensaje)."""
        self.vaciar_logs()
        self.pub_obj.publish(Point(x=float(p[0]), y=float(p[1]), z=float(p[2])))
        m = self.esperar_log(('NO valido', 'EJECUTANDO', 'en curso', 'viejo', 'no esta disponible',
                              'Aun no tengo'), 20.0)
        if m is None:
            return False, 'moma_horizontal no contesto'
        if 'EJECUTANDO' not in m:
            return False, m
        print(f'{GRIS}  moviendo... (para detenerlo: ./cobot.sh stop en otra terminal, o el paro){X}', flush=True)
        m = self.esperar_log(('TERMINADO con exito', 'fallo', 'rechazo'), 90.0)
        if m is None:
            return False, 'el movimiento no termino en 90 s'
        return 'TERMINADO' in m, m


def main():
    rclpy.init()
    n = Vision()
    ej = MultiThreadedExecutor(num_threads=2)
    ej.add_node(n)
    hilo = threading.Thread(target=ej.spin, daemon=True)
    hilo.start()

    punto = None            # punto de la pieza (m, amr_base_link)
    direccion = None        # direccion de acercamiento (x, y) unitaria, del eje del brazo hacia la pieza
    odom_busqueda = None
    fase = 'nada'           # nada -> buscado -> pre -> agarre -> levantado

    def chasis_quieto():
        if odom_busqueda is None:
            mal('No llegaba /odom al buscar: no puedo asegurar que el chasis siga quieto. Busca otra vez (Enter)')
            return False
        if n.odom is None:
            mal('No llega /odom: no puedo revisar que el chasis siga quieto')
            return False
        dx, dy = n.odom[0] - odom_busqueda[0], n.odom[1] - odom_busqueda[1]
        dg = abs(math.atan2(math.sin(n.odom[2] - odom_busqueda[2]), math.cos(n.odom[2] - odom_busqueda[2])))
        if math.hypot(dx, dy) > MAX_DESPLAZAMIENTO or dg > MAX_GIRO:
            mal(f'El chasis se movio desde la busqueda ({math.hypot(dx, dy) * 100:.1f} cm, '
                f'{math.degrees(dg):.1f} grados): busca otra vez (Enter)')
            return False
        return True

    print(__doc__.split('Protecciones')[0])
    try:
        while True:
            try:
                orden = input(f'[{fase}] > ').strip().lower()
            except EOFError:
                break
            if orden == 'q':
                break
            elif orden == 'b':
                print('Brazo a la pose busqueda (MoveIt revisa choques)...', flush=True)
                r = subprocess.run([sys.executable, os.path.join(WS, 'tools', 'demo.py'), 'ir', 'busqueda'])
                (ok if r.returncode == 0 else mal)('Pose busqueda ' + ('lista' if r.returncode == 0 else
                                                                         f'fallo (codigo {r.returncode})'))
                punto, fase, odom_busqueda = None, 'nada', None
            elif orden == '':
                print('Buscando la pieza (brazo quieto)...', flush=True)
                exito, msg = n.llamar('locate', 60.0)
                if not exito:
                    mal(msg)
                    continue
                v = dict(kv.split('=') for kv in msg.split())
                punto = np.array([float(v['x']), float(v['y']), float(v['z'])])
                odom_busqueda = n.odom
                print(f'  Pieza: x={punto[0]:.3f} y={punto[1]:.3f} z={punto[2]:.3f} m '
                      f'(variacion {v["std_mm"]} mm)')
                if Z_FIJA is not None:
                    punto[2] = Z_FIJA
                    print(f'  z fija: {Z_FIJA:.3f} m (Z_FIJA en tools/vision.py)')
                if AJUSTE_X:
                    punto[0] += AJUSTE_X
                    print(f'  x corregida: {punto[0]:.3f} m ({AJUSTE_X * 100:+.1f} cm, AJUSTE_X en tools/vision.py)')
                alcanzable, m = n.evaluar(punto)
                if alcanzable:
                    fase = 'buscado'
                    ok('Alcanzable con el gripper horizontal (vista previa en RViz). Siguiente: p')
                else:
                    fase = 'nada'
                    mal(f'No alcanzable: {m}')
            elif orden == 'p':
                if fase not in ('buscado', 'pre'):
                    mal('Primero una busqueda buena y alcanzable (Enter)')
                    continue
                if not chasis_quieto():
                    continue
                try:
                    eje = n.eje_brazo()
                except Exception as e:  # noqa: BLE001
                    mal(f'No tengo la TF de la base del brazo: {e}')
                    continue
                u = punto[:2] - eje
                u = u / np.linalg.norm(u)
                direccion = u
                print('Abriendo el gripper...', flush=True)
                exito, m = n.llamar('abrir', 20.0)
                if not exito:
                    mal(f'No pude abrir el gripper: {m}')
                    continue
                pre = punto.copy()
                pre[:2] -= PRE_AGARRE * u
                print(f'Pre-agarre: x={pre[0]:.3f} y={pre[1]:.3f} z={pre[2]:.3f} m '
                      f'({PRE_AGARRE * 100:.0f} cm antes de la pieza)', flush=True)
                exito, m = n.mover(pre)
                (ok if exito else mal)('En pre-agarre. Siguiente: a' if exito else m)
                fase = 'pre' if exito else 'buscado'
            elif orden == 'a':
                if fase != 'pre':
                    mal('Primero el pre-agarre (p)')
                    continue
                if not chasis_quieto():
                    continue
                meta = punto.copy()
                meta[:2] += FONDO * direccion
                inicio = meta.copy()
                inicio[:2] -= PRE_AGARRE * direccion + FONDO * direccion
                distancia = PRE_AGARRE + FONDO
                tramos = max(1, math.ceil(distancia / PASO))
                exito, m = True, ''
                for i in range(1, tramos + 1):
                    p_i = inicio.copy()
                    p_i[:2] += (distancia * i / tramos) * direccion
                    print(f'  acercando {i}/{tramos}: faltan {distancia * (tramos - i) / tramos * 100:.0f} cm',
                          flush=True)
                    exito, m = n.mover(p_i)
                    if not exito:
                        break
                (ok if exito else mal)('En el agarre. Siguiente: c (cerrar) y l (levantar)' if exito else m)
                fase = 'agarre' if exito else 'pre'
                if exito:                     # para ./ruta.sh dejar (mismo archivo que escribe ./ruta.sh recoger)
                    with open(os.path.join(WS, 'ultimo_agarre.yaml'), 'w', encoding='utf-8') as fa:
                        fa.write('# Punto donde se agarro la pieza (marco del brazo, respecto al robot). '
                                 'Lo escriben ./ruta.sh recoger y ./vision.sh (a)' + chr(10))
                        fa.write(f'x: {meta[0]:.4f}' + chr(10) + f'y: {meta[1]:.4f}' + chr(10) + f'z: {meta[2]:.4f}' + chr(10))
            elif orden == 'l':
                if fase != 'agarre':
                    mal('Primero el agarre (a) y cerrar el gripper (c)')
                    continue
                if not chasis_quieto():
                    continue
                arriba = punto + np.array([0.0, 0.0, LEVANTAR])
                arriba[:2] += FONDO * direccion
                exito, m = n.mover(arriba)
                (ok if exito else mal)(f'Levantado {LEVANTAR * 100:.0f} cm' if exito else m)
                if exito:
                    fase = 'levantado'
            elif orden in ('c', 'o'):
                accion = 'cerrar' if orden == 'c' else 'abrir'
                exito, m = n.llamar(accion, 20.0)
                (ok if exito else mal)(f'Gripper ({accion}): {m}')
            elif orden == 's':
                exito, m = n.llamar('stop', 5.0)
                (ok if exito else mal)(f'STOP: {m}  (para seguir: ./cobot.sh recover)')
                punto, fase, odom_busqueda = None, 'nada', None
            else:
                aviso('Orden desconocida. b, Enter, p, a, c, o, l, s, q')
    except KeyboardInterrupt:
        pass
    finally:
        ej.shutdown()
        hilo.join(timeout=2.0)
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
