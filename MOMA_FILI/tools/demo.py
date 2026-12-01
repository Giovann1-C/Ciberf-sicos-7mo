#!/usr/bin/env python3
"""Rutina de demo del cobot: recorre posiciones guardadas en demo_poses.yaml.

Lo llama ./demo.sh (con ./start.sh corriendo en otra terminal):
  ./demo.sh                    corre la rutina "demo" una vez
  ./demo.sh NOMBRE [VUELTAS]   corre otra rutina del archivo, VUELTAS veces
  ./demo.sh ir POSICION        va a una sola posicion
  ./demo.sh grabar POSICION    guarda la posicion ACTUAL del brazo con ese nombre
  ./demo.sh lista              muestra posiciones y rutinas

En una rutina, los pasos "abrir" y "cerrar" mueven el gripper (cerrar espera a
sentir la pieza; si cierra sin pieza avisa y la rutina sigue).

Cada movimiento lo planea MoveIt (esquiva lo que este en la escena de RViz) y lo
ejecuta el puente V5, igual que Plan + Execute en RViz. Ctrl+C detiene el brazo
(STOP, la NXP queda bloqueada: ./cobot.sh recover).
"""
import math
import os
import re
import sys
import time

import yaml
import rclpy
from rclpy.action import ActionClient
from rclpy.node import Node
from rclpy.signals import SignalHandlerOptions
from rcl_interfaces.srv import GetParameters
from moveit_msgs.action import MoveGroup
from moveit_msgs.msg import Constraints, JointConstraint, MoveItErrorCodes
from sensor_msgs.msg import JointState
from std_srvs.srv import Trigger

CARPETA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCHIVO = os.path.join(CARPETA, 'demo_poses.yaml')
ARTICULACIONES = ('Joint_0', 'Joint_1', 'Joint_2', 'Joint_3')
GRUPO = 'brazo'
PUENTE = '/moma_moveit_bridge'
# Limites del URDF en grados (iguales a joint_limits.yaml)
LIM_LO = (-200.0, -107.41, -157.24, -126.565)
LIM_HI = (200.0, 105.65, 152.10, 125.0)
TIEMPO_MAX_S = 90.0      # por movimiento (planear + mover)
PASOS_GRIPPER = ('abrir', 'cerrar')   # nombres reservados: no pueden ser posiciones
GRIPPER_MAX_S = 15.0

ERRORES = {
    MoveItErrorCodes.PLANNING_FAILED: 'MoveIt no encontro un camino sin choques',
    MoveItErrorCodes.INVALID_MOTION_PLAN: 'plan invalido',
    MoveItErrorCodes.CONTROL_FAILED: 'el puente aborto el movimiento (mira la terminal de start.sh)',
    MoveItErrorCodes.TIMED_OUT: 'se acabo el tiempo',
    MoveItErrorCodes.PREEMPTED: 'cancelado',
    MoveItErrorCodes.START_STATE_IN_COLLISION: 'el brazo ya esta en choque con la escena',
    MoveItErrorCodes.START_STATE_INVALID: 'estado inicial invalido (fuera de limites?)',
    MoveItErrorCodes.GOAL_IN_COLLISION: 'esa posicion choca con el robot o la escena',
    MoveItErrorCodes.GOAL_STATE_INVALID: 'posicion objetivo invalida',
}


# ======================= Archivo de posiciones =======================
def leer_archivo():
    try:
        with open(ARCHIVO, encoding='utf-8') as f:
            datos = yaml.safe_load(f) or {}
    except FileNotFoundError:
        sys.exit(f'✖ No existe {ARCHIVO}')
    except yaml.YAMLError as e:
        sys.exit(f'✖ demo_poses.yaml tiene un error de formato:\n{e}')
    posiciones = datos.get('posiciones') or {}
    rutinas = datos.get('rutinas') or {}
    pausa = float(datos.get('pausa_s', 1.0))
    for nombre, q in posiciones.items():
        if nombre in PASOS_GRIPPER:
            sys.exit(f'✖ "{nombre}" es un paso del gripper: usa otro nombre para la posicion')
        if not isinstance(q, list) or len(q) != 4:
            sys.exit(f'✖ La posicion "{nombre}" debe tener 4 angulos [J0, J1, J2, J3]')
        for j, v in enumerate(q):
            if not LIM_LO[j] <= float(v) <= LIM_HI[j]:
                sys.exit(f'✖ "{nombre}": Joint_{j}={v} fuera de limites '
                         f'({LIM_LO[j]} .. {LIM_HI[j]})')
    for nombre, pasos in rutinas.items():
        for p in pasos or []:
            if p not in posiciones and p not in PASOS_GRIPPER:
                sys.exit(f'✖ La rutina "{nombre}" usa "{p}", que no esta en posiciones '
                         '(ni es abrir/cerrar)')
    return posiciones, rutinas, pausa


def grabar_en_archivo(nombre, q):
    """Agrega o reemplaza 'nombre: [...]' dentro de 'posiciones:' sin perder comentarios."""
    with open(ARCHIVO, encoding='utf-8') as f:
        lineas = f.read().splitlines()
    nueva = f'  {nombre}: [{", ".join(f"{v:.2f}" for v in q)}]'
    try:
        ini = next(i for i, l in enumerate(lineas) if l.startswith('posiciones:'))
    except StopIteration:
        sys.exit('✖ demo_poses.yaml no tiene la seccion "posiciones:"')
    fin = ini + 1
    while fin < len(lineas) and (lineas[fin].startswith((' ', '#')) or not lineas[fin].strip()):
        fin += 1
    patron = re.compile(rf'^  {re.escape(nombre)}\s*:')
    for i in range(ini + 1, fin):
        if patron.match(lineas[i]):
            lineas[i] = nueva
            break
    else:
        ultimo = max([ini] + [i for i in range(ini + 1, fin) if lineas[i].startswith('  ')])
        lineas.insert(ultimo + 1, nueva)
    with open(ARCHIVO, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lineas) + '\n')
    return nueva.strip()


# ======================= ROS =======================
class Demo(Node):
    def __init__(self):
        super().__init__('moma_demo')
        self.cli = ActionClient(self, MoveGroup, '/move_action')
        self.goal = None

    def esperar_ros(self):
        if not self.cli.wait_for_server(timeout_sec=5.0):
            sys.exit('✖ MoveIt no responde. ¿Esta corriendo ./start.sh en otra terminal?')

    def parametros_puente(self):
        cli = self.create_client(GetParameters, f'{PUENTE}/get_parameters')
        if not cli.wait_for_service(timeout_sec=3.0):
            sys.exit('✖ El puente no responde. ¿Esta corriendo ./start.sh?')
        req = GetParameters.Request()
        req.names = ['trj_real', 'trj_latch_final', 'trj_vel_deg_s']
        fut = cli.call_async(req)
        rclpy.spin_until_future_complete(self, fut, timeout_sec=3.0)
        if not fut.done() or fut.result() is None:
            sys.exit('✖ El puente no contesto sus parametros.')
        v = fut.result().values
        return v[0].bool_value, v[1].bool_value, v[2].double_value

    def posicion_actual(self, espera_s=3.0):
        dato = {}

        def cb(msg):
            if all(n in msg.name for n in ARTICULACIONES):
                dato['q'] = [math.degrees(msg.position[msg.name.index(n)])
                             for n in ARTICULACIONES]

        sub = self.create_subscription(JointState, '/joint_states', cb, 10)
        fin = time.monotonic() + espera_s
        while 'q' not in dato and time.monotonic() < fin:
            rclpy.spin_once(self, timeout_sec=0.1)
        self.destroy_subscription(sub)
        return dato.get('q')

    def mover(self, q_deg):
        """Planea y ejecuta hasta q_deg. Devuelve (ok, texto)."""
        goal = MoveGroup.Goal()
        r = goal.request
        r.group_name = GRUPO
        r.num_planning_attempts = 5
        r.allowed_planning_time = 5.0
        r.max_velocity_scaling_factor = 1.0
        r.max_acceleration_scaling_factor = 1.0
        r.start_state.is_diff = True
        c = Constraints()
        for nombre, v in zip(ARTICULACIONES, q_deg):
            c.joint_constraints.append(JointConstraint(
                joint_name=nombre, position=math.radians(float(v)),
                tolerance_above=0.002, tolerance_below=0.002, weight=1.0))
        r.goal_constraints = [c]
        goal.planning_options.plan_only = False
        goal.planning_options.replan = False

        fut = self.cli.send_goal_async(goal)
        rclpy.spin_until_future_complete(self, fut, timeout_sec=10.0)
        gh = fut.result() if fut.done() else None
        if gh is None or not gh.accepted:
            return False, 'MoveIt rechazo la orden'
        self.goal = gh
        res_fut = gh.get_result_async()
        rclpy.spin_until_future_complete(self, res_fut, timeout_sec=TIEMPO_MAX_S)
        self.goal = None
        if not res_fut.done():
            return False, f'no termino en {TIEMPO_MAX_S:.0f} s'
        codigo = res_fut.result().result.error_code.val
        if codigo == MoveItErrorCodes.SUCCESS:
            return True, ''
        return False, ERRORES.get(codigo, f'codigo MoveIt {codigo}')

    def gripper(self, accion):
        """abrir | cerrar por el puente. Devuelve (ok, texto)."""
        cli = self.create_client(Trigger, f'/gripper/{accion}')
        if not cli.wait_for_service(timeout_sec=3.0):
            return False, 'el puente no ofrece /gripper (¿Tlaloc V3.1 en la NXP?)'
        fut = cli.call_async(Trigger.Request())
        rclpy.spin_until_future_complete(self, fut, timeout_sec=GRIPPER_MAX_S)
        if not fut.done() or fut.result() is None:
            return False, f'el gripper no contesto en {GRIPPER_MAX_S:.0f} s'
        return fut.result().success, fut.result().message

    def cancelar(self):
        if self.goal is not None:
            fut = self.goal.cancel_goal_async()
            rclpy.spin_until_future_complete(self, fut, timeout_sec=3.0)


# ======================= Ordenes =======================
def lista():
    posiciones, rutinas, pausa = leer_archivo()
    print('Posiciones (grados J0, J1, J2, J3):')
    for n, q in posiciones.items():
        print(f'  {n:16s} ' + '  '.join(f'{float(v):+8.2f}' for v in q))
    print(f'\nRutinas (pausa {pausa:.1f} s entre posiciones):')
    for n, pasos in rutinas.items():
        print(f'  {n:16s} ' + ' -> '.join(pasos or []))
    return 0


def confirmar_real(nodo):
    real, latch, vel = nodo.parametros_puente()
    if latch:
        print('✖ El puente esta en modo latch (se bloquea despues de cada trayectoria).\n'
              '  Para la demo arranca sin latch:  ./start.sh real')
        return False
    if real:
        print(f'MODO REAL a {vel:.0f} deg/s: el brazo se va a mover solo. Nadie dentro de su '
              'alcance y el paro fisico a la mano.')
        try:
            return input('Escribe SI para empezar: ').strip() == 'SI'
        except EOFError:
            return False
    print('Modo SIM: la NXP simula, el brazo no se mueve.')
    return True


def recorrer(nodo, pasos, posiciones, pausa, vueltas, titulo):
    total = len(pasos) * vueltas
    k = 0
    inicio = time.monotonic()
    for v in range(vueltas):
        for nombre in pasos:
            k += 1
            vuelta = f' (vuelta {v + 1}/{vueltas})' if vueltas > 1 else ''
            t0 = time.monotonic()
            if nombre in PASOS_GRIPPER:
                print(f'▶ [{k}/{total}] gripper: {nombre}{vuelta}', flush=True)
                ok, texto = nodo.gripper(nombre)
                if ok:
                    print(f'  ✔ {texto} ({time.monotonic() - t0:.1f} s)', flush=True)
                elif 'sin sentir' in texto:
                    print(f'  ⚠ {texto}: la rutina sigue', flush=True)
                else:
                    print(f'✖ gripper: {texto}')
                    print('  Rutina detenida.')
                    return 1
                continue
            print(f'▶ [{k}/{total}] {nombre}{vuelta}', flush=True)
            ok, texto = nodo.mover(posiciones[nombre])
            if not ok:
                print(f'✖ {nombre}: {texto}')
                print('  Rutina detenida. Si la NXP quedo bloqueada: ./cobot.sh recover')
                return 1
            print(f'  ✔ {time.monotonic() - t0:.1f} s', flush=True)
            if k < total:
                time.sleep(pausa)
    print(f'✔ {titulo} completa en {time.monotonic() - inicio:.0f} s')
    return 0


def main():
    args = sys.argv[1:]
    if args and args[0] in ('-h', '--help', 'ayuda'):
        print(__doc__)
        return 0
    if args and args[0] == 'lista':
        return lista()

    posiciones, rutinas, pausa = leer_archivo()
    # Sin el manejador de Ctrl+C de rclpy: asi el KeyboardInterrupt llega aqui con ROS
    # todavia vivo y se puede cancelar el movimiento.
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    nodo = Demo()
    try:
        if args and args[0] == 'grabar':
            if (len(args) != 2 or not re.fullmatch(r'[a-z0-9_]+', args[1])
                    or args[1] in PASOS_GRIPPER):
                print('Uso: ./demo.sh grabar NOMBRE   (minusculas, numeros y _; '
                      'no puede llamarse abrir ni cerrar)')
                return 2
            q = nodo.posicion_actual()
            if q is None:
                print('✖ No llega /joint_states. ¿Esta corriendo ./start.sh?')
                return 1
            print(f'✔ Guardada en demo_poses.yaml:  {grabar_en_archivo(args[1], q)}')
            print('  Agregala a una rutina en el archivo para usarla en la demo.')
            return 0

        if args and args[0] == 'ir':
            if len(args) != 2 or args[1] not in posiciones:
                print(f'Uso: ./demo.sh ir POSICION   ({", ".join(posiciones)})')
                return 2
            pasos, vueltas, titulo = [args[1]], 1, f'Ir a {args[1]}'
        else:
            nombre = args[0] if args else 'demo'
            if nombre not in rutinas:
                print(f'✖ No existe la rutina "{nombre}". Rutinas: {", ".join(rutinas)}')
                return 2
            try:
                vueltas = int(args[1]) if len(args) > 1 else 1
            except ValueError:
                vueltas = 0
            if not 1 <= vueltas <= 20:
                print('✖ VUELTAS debe ser un numero de 1 a 20')
                return 2
            pasos, titulo = rutinas[nombre], f'Rutina "{nombre}"'

        nodo.esperar_ros()
        if not confirmar_real(nodo):
            print('Cancelado.')
            return 1
        return recorrer(nodo, pasos, posiciones, pausa, vueltas, titulo)
    except KeyboardInterrupt:
        print('\n■ Ctrl+C: deteniendo el brazo...')
        nodo.cancelar()
        print('  Detenido. Si se estaba moviendo, la NXP quedo bloqueada: ./cobot.sh recover')
        return 1
    finally:
        nodo.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    sys.exit(main())
