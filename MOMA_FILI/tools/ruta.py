#!/usr/bin/env python3
"""Rutina completa del MoMa: ir a la mesa, buscar la pieza, agarrarla, llevarla y dejarla.

Lo llama ./ruta.sh (con ./start.sh ... map_name:=mapa_laboratorio corriendo en OTRA terminal):
  ./ruta.sh grabar NOMBRE   guarda donde esta AHORA el chasis en el mapa (x, y, giro) en estaciones.yaml
  ./ruta.sh ir NOMBRE       solo lleva el chasis a esa estacion (Nav2), para probar
  ./ruta.sh recoger         solo la parte del brazo, donde esta el robot: busqueda -> agarrar -> transporte
  ./ruta.sh dejar           solo la parte del brazo: pose dejar -> abrir -> transporte -> guardado
  ./ruta.sh lista           estaciones guardadas y como esta armada la rutina
  ./ruta.sh                 RUTINA COMPLETA (pide escribir SI)

Rutina completa (si un paso falla, se detiene ahi; Ctrl+C cancela la navegacion y para el brazo):
  1. brazo a guardado                 6. brazo a 'transporte' (pieza pegada al robot)
  2. chasis a la estacion 'recoger'   7. chasis a la estacion 'dejar'
  3. brazo a 'busqueda' y buscar      8. brazo a 'dejar', abrir gripper, brazo a 'transporte'
  4. abrir, pre-agarre, acercarse     9. brazo a guardado
     en linea recta, cerrar           10. chasis a la estacion 'final'
  5. levantar
Las poses del brazo (busqueda, transporte, dejar, guardado) estan en demo_poses.yaml (./demo.sh grabar ...).
Las distancias del agarre (PRE_AGARRE, PASO, FONDO, LEVANTAR) son las de tools/vision.py.
"""
import math
import os
import re
import sys
import threading
import time

import numpy as np
import yaml
import rclpy
from geometry_msgs.msg import PoseStamped
from moveit_msgs.action import MoveGroup
from moveit_msgs.msg import Constraints, JointConstraint, MoveItErrorCodes
from nav2_msgs.action import NavigateToPose
from rclpy.action import ActionClient
from rclpy.executors import MultiThreadedExecutor
from rclpy.signals import SignalHandlerOptions
from rclpy.time import Time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vision as V  # noqa: E402  (mismo agarre que ./vision.sh)

WS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ESTACIONES = os.path.join(WS, 'estaciones.yaml')
POSES = os.path.join(WS, 'demo_poses.yaml')
MAPA = 'map'
BASE = 'amr_base_link'          # el marco que Nav2 lleva a la meta
ARTICULACIONES = ('Joint_0', 'Joint_1', 'Joint_2', 'Joint_3')
NAV_MAX_S = 240.0
BRAZO_MAX_S = 90.0
INTENTOS_BUSQUEDA = 3

ok, mal, aviso = V.ok, V.mal, V.aviso


class Falla(Exception):
    pass


# ======================= archivos =======================
def leer_estaciones():
    if not os.path.isfile(ESTACIONES):
        raise Falla(f'No existe {ESTACIONES}')
    with open(ESTACIONES, encoding='utf-8') as f:
        d = yaml.safe_load(f) or {}
    d.setdefault('estaciones', {})
    d['estaciones'] = d['estaciones'] or {}
    d.setdefault('rutina', {})
    return d


def grabar_estacion(nombre, x, y, yaw_deg):
    """Reemplaza o agrega 'nombre: {x, y, yaw}' dentro de 'estaciones:' sin tocar comentarios."""
    lineas = open(ESTACIONES, encoding='utf-8').read().split('\n')
    nueva = f'  {nombre}: {{x: {x:.3f}, y: {y:.3f}, yaw: {yaw_deg:.1f}}}'
    try:
        ini = next(i for i, l in enumerate(lineas) if l.rstrip() == 'estaciones:' or l.startswith('estaciones:'))
    except StopIteration:
        raise Falla('estaciones.yaml no tiene la seccion "estaciones:"')
    if lineas[ini].strip() != 'estaciones:':
        lineas[ini] = 'estaciones:'          # quitaba un "{}" de seccion vacia
    fin = ini + 1
    while fin < len(lineas) and (lineas[fin].startswith(' ') or lineas[fin].strip() == ''):
        fin += 1
    for i in range(ini + 1, fin):
        if re.match(rf'\s+{re.escape(nombre)}\s*:', lineas[i]):
            lineas[i] = nueva
            break
    else:
        ultimo = ini
        for i in range(ini + 1, fin):
            if lineas[i].strip():
                ultimo = i
        lineas.insert(ultimo + 1, nueva)
    open(ESTACIONES, 'w', encoding='utf-8').write('\n'.join(lineas))
    return nueva.strip()


def leer_poses():
    with open(POSES, encoding='utf-8') as f:
        return (yaml.safe_load(f) or {}).get('posiciones', {}) or {}


# ======================= nodo =======================
class Ruta(V.Vision):
    """El nodo de vision.py (buscar, moma_horizontal, gripper, stop) + Nav2 + poses del brazo con MoveIt."""

    def __init__(self):
        super().__init__()
        self.nav = ActionClient(self, NavigateToPose, '/navigate_to_pose')
        self.move = ActionClient(self, MoveGroup, '/move_action')
        self.meta_nav = None
        self.meta_brazo = None

    @staticmethod
    def esperar(fut, espera_s):
        fin = time.monotonic() + espera_s
        while not fut.done():
            if time.monotonic() > fin:
                return None
            time.sleep(0.05)
        return fut.result()

    # ---- chasis ----
    def pose_mapa(self):
        """(x, y, yaw_deg) del chasis en el mapa, o error si AMCL no esta."""
        error = None
        fin = time.monotonic() + 8.0          # al abrir, la TF tarda unos segundos en llegar completa
        while time.monotonic() < fin:
            try:
                tr = self.tf.lookup_transform(MAPA, BASE, Time())
                break
            except Exception as e:  # noqa: BLE001
                error = e
                time.sleep(0.2)
        else:
            raise Falla(f'No tengo la posicion en el mapa ({MAPA} -> {BASE}). '
                        f'¿Arrancaste con map_name:=... y AMCL esta listo? ({error})')
        t, q = tr.transform.translation, tr.transform.rotation
        return t.x, t.y, math.degrees(V.yaw(q))

    def ir(self, nombre, est):
        e = est['estaciones'].get(nombre)
        if e is None:
            raise Falla(f'No existe la estacion "{nombre}" (./ruta.sh grabar {nombre})')
        if not self.nav.wait_for_server(timeout_sec=5.0):
            raise Falla('Nav2 no responde (/navigate_to_pose). ¿Corre ./start.sh con map_name:=?')
        meta = NavigateToPose.Goal()
        p = PoseStamped()
        p.header.frame_id = MAPA
        p.pose.position.x, p.pose.position.y = float(e['x']), float(e['y'])
        a = math.radians(float(e['yaw']))
        p.pose.orientation.z, p.pose.orientation.w = math.sin(a / 2), math.cos(a / 2)
        meta.pose = p
        print(f'▶ Chasis a "{nombre}" (x={e["x"]:.2f} y={e["y"]:.2f} giro={e["yaw"]:.0f}°)...', flush=True)
        gh = self.esperar(self.nav.send_goal_async(meta), 10.0)
        if gh is None or not gh.accepted:
            raise Falla('Nav2 rechazo la meta')
        self.meta_nav = gh
        r = self.esperar(gh.get_result_async(), NAV_MAX_S)
        self.meta_nav = None
        if r is None:
            self.cancelar_nav()
            raise Falla(f'Nav2 no llego en {NAV_MAX_S:.0f} s')
        if r.status != 4:   # 4 = SUCCEEDED
            raise Falla(f'Nav2 no llego a "{nombre}" (estado {r.status})')
        x, y, g = self.pose_mapa()
        ok(f'En "{nombre}" (x={x:.2f} y={y:.2f} giro={g:.0f}°)')

    def cancelar_nav(self):
        if self.meta_nav is not None:
            self.esperar(self.meta_nav.cancel_goal_async(), 3.0)
            self.meta_nav = None

    # ---- brazo por poses de demo_poses.yaml ----
    def pose_brazo(self, nombre):
        poses = leer_poses()
        if nombre not in poses:
            raise Falla(f'No existe la pose "{nombre}" en demo_poses.yaml (./demo.sh grabar {nombre})')
        if not self.move.wait_for_server(timeout_sec=5.0):
            raise Falla('MoveIt no responde')
        print(f'▶ Brazo a "{nombre}"...', flush=True)
        goal = MoveGroup.Goal()
        r = goal.request
        r.group_name = 'brazo'
        r.num_planning_attempts = 5
        r.allowed_planning_time = 5.0
        r.max_velocity_scaling_factor = 1.0
        r.max_acceleration_scaling_factor = 1.0
        r.start_state.is_diff = True
        c = Constraints()
        for j, v in zip(ARTICULACIONES, poses[nombre]):
            c.joint_constraints.append(JointConstraint(joint_name=j, position=math.radians(float(v)),
                                                       tolerance_above=0.002, tolerance_below=0.002, weight=1.0))
        r.goal_constraints = [c]
        goal.planning_options.plan_only = False
        gh = self.esperar(self.move.send_goal_async(goal), 10.0)
        if gh is None or not gh.accepted:
            raise Falla('MoveIt rechazo la orden')
        self.meta_brazo = gh
        res = self.esperar(gh.get_result_async(), BRAZO_MAX_S)
        self.meta_brazo = None
        if res is None:
            raise Falla(f'el brazo no termino en {BRAZO_MAX_S:.0f} s')
        if res.result.error_code.val != MoveItErrorCodes.SUCCESS:
            raise Falla(f'MoveIt no pudo ir a "{nombre}" (codigo {res.result.error_code.val})')
        ok(f'Brazo en "{nombre}"')

    def gripper(self, accion):
        exito, m = self.llamar(accion, 20.0)
        if not exito:
            raise Falla(f'Gripper ({accion}): {m}')
        ok(f'Gripper ({accion}): {m}')

    def punto(self, p, que):
        exito, m = self.mover(p)
        if not exito:
            raise Falla(f'{que}: {m}')

    # ---- agarre (igual que ./vision.sh: Enter, p, a, c, l) ----
    def recoger(self):
        self.pose_brazo('busqueda')
        time.sleep(1.0)                           # que la imagen sea del brazo ya quieto
        punto = None
        for i in range(1, INTENTOS_BUSQUEDA + 1):
            print(f'▶ Buscando la pieza (intento {i}/{INTENTOS_BUSQUEDA})...', flush=True)
            exito, msg = self.llamar('locate', 60.0)
            if exito:
                v = dict(kv.split('=') for kv in msg.split())
                punto = np.array([float(v['x']), float(v['y']), float(v['z'])])
                ok(f'Pieza en x={punto[0]:.3f} y={punto[1]:.3f} z={punto[2]:.3f} m')
                break
            aviso(f'Sin pieza: {msg}')
            time.sleep(1.0)
        if punto is None:
            raise Falla('No encontre la pieza')
        alcanzable, m = self.evaluar(punto)
        if not alcanzable:
            raise Falla(f'La pieza no se alcanza con el gripper horizontal: {m}')
        u = punto[:2] - self.eje_brazo()
        u = u / np.linalg.norm(u)
        self.gripper('abrir')
        pre = punto.copy()
        pre[:2] -= V.PRE_AGARRE * u
        print(f'▶ Pre-agarre ({V.PRE_AGARRE * 100:.0f} cm antes)...', flush=True)
        self.punto(pre, 'Pre-agarre')
        distancia = V.PRE_AGARRE + V.FONDO
        tramos = max(1, math.ceil(distancia / V.PASO))
        for i in range(1, tramos + 1):
            p = pre.copy()
            p[:2] += (distancia * i / tramos) * u
            print(f'  acercando {i}/{tramos}', flush=True)
            self.punto(p, 'Acercamiento')
        self.gripper('cerrar')                    # falla si no siente la pieza
        meta = pre.copy()
        meta[:2] += distancia * u
        arriba = meta + np.array([0.0, 0.0, V.LEVANTAR])
        print(f'▶ Levantando {V.LEVANTAR * 100:.0f} cm...', flush=True)
        self.punto(arriba, 'Levantar')
        self.pose_brazo('transporte')

    def dejar(self):
        self.pose_brazo('dejar')
        self.gripper('abrir')
        self.pose_brazo('transporte')
        self.pose_brazo('guardado')

    def parar_todo(self):
        self.cancelar_nav()
        if self.meta_brazo is not None:
            self.esperar(self.meta_brazo.cancel_goal_async(), 3.0)
        self.llamar('stop', 5.0)


# ======================= ordenes =======================
def lista():
    est = leer_estaciones()
    print('Estaciones (marco map: x, y en m; giro en grados):')
    for n, e in est['estaciones'].items():
        print(f'  {n:14s} x={e["x"]:7.3f}  y={e["y"]:7.3f}  giro={e["yaw"]:6.1f}')
    if not est['estaciones']:
        print('  (ninguna: ./ruta.sh grabar NOMBRE)')
    r = est['rutina']
    print(f'Rutina: recoger en "{r.get("recoger")}", dejar en "{r.get("dejar")}", terminar en "{r.get("final")}"')
    poses = leer_poses()
    faltan = [p for p in ('guardado', 'busqueda', 'transporte', 'dejar') if p not in poses]
    print('Poses del brazo: ' + ('todas listas' if not faltan else 'FALTAN ' + ', '.join(faltan) +
                                 ' (./demo.sh grabar NOMBRE)'))
    return 0


def confirmar():
    print('MODO REAL: el robot va a moverse SOLO (chasis y brazo). Camino libre, nadie cerca y el paro a la mano.')
    try:
        return input('Escribe SI para empezar: ').strip() == 'SI'
    except EOFError:
        return False


def main():
    args = sys.argv[1:]
    if args and args[0] in ('-h', '--help', 'ayuda'):
        print(__doc__)
        return 0
    if args and args[0] == 'lista':
        return lista()

    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    n = Ruta()
    ej = MultiThreadedExecutor(num_threads=4)
    ej.add_node(n)
    hilo = threading.Thread(target=ej.spin, daemon=True)
    hilo.start()
    t0 = time.monotonic()
    try:
        est = leer_estaciones()
        if args and args[0] == 'grabar':
            if len(args) != 2 or not re.fullmatch(r'[a-z0-9_]+', args[1]):
                print('Uso: ./ruta.sh grabar NOMBRE   (minusculas, numeros y _)')
                return 2
            time.sleep(1.0)                      # que llegue la TF
            x, y, g = n.pose_mapa()
            ok(f'Guardada en estaciones.yaml:  {grabar_estacion(args[1], x, y, g)}')
            return 0
        if args and args[0] == 'ir':
            if len(args) != 2:
                print('Uso: ./ruta.sh ir NOMBRE')
                return 2
            if not confirmar():
                return 1
            n.ir(args[1], est)
            return 0
        if args and args[0] in ('recoger', 'dejar'):
            if not confirmar():
                return 1
            n.recoger() if args[0] == 'recoger' else n.dejar()
            ok('Listo')
            return 0
        if args:
            print(__doc__)
            return 2

        r = est['rutina']
        for clave in ('recoger', 'dejar', 'final'):
            if r.get(clave) not in est['estaciones']:
                raise Falla(f'rutina.{clave} = "{r.get(clave)}" no es una estacion grabada (./ruta.sh lista)')
        faltan = [p for p in ('guardado', 'busqueda', 'transporte', 'dejar') if p not in leer_poses()]
        if faltan:
            raise Falla('Faltan poses del brazo: ' + ', '.join(faltan) + ' (./demo.sh grabar NOMBRE)')
        time.sleep(1.0)
        n.pose_mapa()                             # que AMCL ya este ubicando al robot
        if not confirmar():
            return 1
        t0 = time.monotonic()
        n.pose_brazo('guardado')
        n.ir(r['recoger'], est)
        n.recoger()
        n.ir(r['dejar'], est)
        n.dejar()
        n.ir(r['final'], est)
        ok(f'RUTINA COMPLETA en {time.monotonic() - t0:.0f} s')
        return 0
    except Falla as e:
        mal(str(e))
        if not args:
            mal('Rutina detenida en este paso. El robot se queda donde esta.')
        return 1
    except KeyboardInterrupt:
        print('\n■ Ctrl+C: cancelando navegacion y parando el brazo...', flush=True)
        n.parar_todo()
        print('  Detenido. Para seguir: ./cobot.sh recover')
        return 1
    finally:
        ej.shutdown()
        hilo.join(timeout=2.0)
        rclpy.try_shutdown()


if __name__ == '__main__':
    sys.exit(main())
