#!/usr/bin/env python3
"""Control de Xbox para el MoMa: ruedas (AMR), brazo (COBOT) y gripper (paquete moma_xbox).

Se arranca con moma.launch.py (xbox:=true) o solo con:  ros2 launch moma_xbox xbox.launch.py

Lee /joy (joy/game_controller_node, mapeo estandar de SDL). Dos modos, se cambia con Y:

  Modo AMR (ruedas, al arrancar). Mantener LB = hombre muerto:
    LB + stick izq.     adelante/atras y de lado (omnidireccional, se combinan)
    LB + stick der. X   girar
    clic en stick izq.  TURBO (vel_*_turbo) hasta soltar LB
    Publica /cmd_vel a 20 Hz solo mientras LB esta apretado; al soltarlo manda un cero.
    Si Nav2 tiene una meta activa, el control y Nav2 se pelean /cmd_vel: no usar los dos a la vez.

  Modo COBOT (brazo). Los mandos mueven un FANTASMA del gripper horizontal (display "Vista previa
  gripper horizontal"); el brazo real NO se mueve hasta apretar A (lo resuelve moma_horizontal:
  VERDE = alcanzable, ROJA = no). Las ruedas quedan en cero.
    stick der.          X / Y del gripper (arriba = adelante, izquierda = izquierda)
    RT / LT             Z del gripper: sube / baja
    A                   ejecutar el fantasma
    BACK                fantasma = posicion actual del brazo

  En los dos modos:
    RB  INICIALIZAR el brazo: lo saca de GUARDADO a un punto seguro (inicio_xyz, x=0.40 y=0 z=0.40 m)
        y pasa a modo COBOT. Hacerlo ANTES de mover el brazo con el fantasma.
    START  GUARDAR el brazo: lo lleva a GUARDADO (MoveIt planea y revisa choques)
    Y   cambiar de modo AMR <-> COBOT
    X   gripper: abre si esta cerrado y cierra si esta abierto (cierra hasta sentir la pieza)
    B   STOP: frena el brazo y las ruedas
    Clic en los DOS sticks a la vez: recover de la NXP (despues de un STOP o falla)

Si se pierde el control (sin /joy por 0.5 s) las ruedas reciben cero.

Modo de la interfaz web (./web.sh): /moma/control_manual (std_msgs/Bool, latched).
  false = AUTOMATICO: el control queda desactivado (solo B = STOP y recover) para no pelear con Nav2 ni con la pagina.
  true  = MANUAL: el control funciona normal y arranca en modo AMR.
  Sin ese topico (web.sh apagado o cerrado) el control funciona como siempre: si la interfaz se cierra estando
  en AUTOMATICO, el control se reactiva solo en ~1 s.
Publica su estado en /moma/xbox (std_msgs/String, latched): "AMR", "COBOT" o "DESACTIVADO".
"""
import math
import os
import sys
import time

import numpy as np
import rclpy
from rclpy.action import ActionClient
from rclpy.callback_groups import MutuallyExclusiveCallbackGroup
from rclpy.executors import ExternalShutdownException, MultiThreadedExecutor
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from rcl_interfaces.srv import GetParameters

from geometry_msgs.msg import Point, Twist
from moveit_msgs.action import MoveGroup
from moveit_msgs.msg import Constraints, JointConstraint, MoveItErrorCodes
from sensor_msgs.msg import Joy, JointState
from std_msgs.msg import Bool, String
from std_srvs.srv import Trigger

ARTICULACIONES = ('Joint_0', 'Joint_1', 'Joint_2', 'Joint_3')
GRUPO = 'brazo'
GUARDADO = (0.0, -107.10, 151.90, -126.26)     # grados, como en demo_poses.yaml
PERIODO_S = 0.05
JOY_VIEJO_S = 0.5
VER_CADA_S = 0.3          # /moma/ver como maximo cada 0.3 s (calcula IK)
JS_MAX_EDAD_S = 2.0

# Mapeo estandar de SDL (joy/game_controller_node). Ejes: izquierda y arriba = +1.
EJE_IZQ_X, EJE_IZQ_Y, EJE_DER_X, EJE_DER_Y = 0, 1, 2, 3
EJE_LT, EJE_RT = 4, 5     # 0 suelto; apretado ~ +-1 (se usa el valor absoluto)
BTN_A, BTN_B, BTN_X, BTN_Y = 0, 1, 2, 3
BTN_BACK, BTN_START, BTN_LS, BTN_RS, BTN_LB, BTN_RB = 4, 6, 7, 8, 9, 10


class XboxTeleop(Node):
    def __init__(self):
        super().__init__('moma_xbox')
        p = self.declare_parameter
        p('vel_x', 0.15)            # m/s, igual que Nav2
        p('vel_y', 0.15)
        p('vel_giro', 0.5)          # rad/s
        p('vel_x_turbo', 0.3)       # con clic en el stick izq.: el maximo del puente de ruedas
        p('vel_y_turbo', 0.3)
        p('vel_giro_turbo', 1.0)
        # Carpeta con moma_horizontal.py. Vacio = <workspace>/nodes
        p('nodes_dir', '')
        p('zona_muerta', 0.15)
        p('cartesiano_m_s', 0.08)   # m/s que avanza el fantasma con el stick o gatillo al tope
        p('inicio_xyz', [0.40, 0.0, 0.40])   # m desde el centro del chasis: punto seguro para salir de GUARDADO
        g = lambda n: self.get_parameter(n).value  # noqa: E731
        self.vel = (g('vel_x'), g('vel_y'), g('vel_giro'))
        self.vel_turbo = (g('vel_x_turbo'), g('vel_y_turbo'), g('vel_giro_turbo'))
        self.nodes_dir = g('nodes_dir')
        self.zona = g('zona_muerta')
        self.m_s = g('cartesiano_m_s')
        self.inicio = np.array(g('inicio_xyz'), dtype=float)

        self.joy = None
        self.t_joy = 0.0
        self.prev_btn = []
        self.modo = 'AMR'
        self.habilitado = True          # false = modo AUTOMATICO de la interfaz web (solo STOP y recover)
        self.t_revisar_web = 0.0
        self.turbo = False
        self.ruedas_activas = False
        self.gripper_cerrado = False    # la NXP abre el gripper al arrancar
        self.q_actual = None            # grados
        self.t_js = 0.0
        self.punto = None               # m, coordenadas de moma_horizontal
        self.punto_enviado = None
        self.t_ver = 0.0
        self.cadena = None
        self.urdf = None
        self.origen = None

        qos_latch = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL,
                               reliability=ReliabilityPolicy.RELIABLE)
        self.create_subscription(Joy, '/joy', self._on_joy, 10)
        self.create_subscription(JointState, '/joint_states', self._on_js, 10)
        self.create_subscription(String, '/robot_description', self._on_urdf, qos_latch)
        self.pub_vel = self.create_publisher(Twist, '/cmd_vel', 10)
        self.pub_ver = self.create_publisher(Point, '/moma/ver', 10)
        self.pub_obj = self.create_publisher(Point, '/moma/objetivo', 10)
        self.pub_estado = self.create_publisher(String, '/moma/xbox', qos_latch)
        self.create_subscription(Bool, '/moma/control_manual', self._on_control_manual, qos_latch)
        self.mg = ActionClient(self, MoveGroup, '/move_action')
        self.goal = None
        self.guardando = False
        self.srv = {n: self.create_client(Trigger, n) for n in
                    ('/cobot/stop', '/cobot/nxp_recover', '/gripper/abrir', '/gripper/cerrar')}
        # Grupo aparte: la respuesta llega mientras _preparar_horizontal espera en otro callback
        self.cli_param = self.create_client(GetParameters, '/moma_horizontal/get_parameters',
                                            callback_group=MutuallyExclusiveCallbackGroup())
        self.create_timer(PERIODO_S, self._tick)
        self._publicar_estado()
        self.get_logger().info('Control de Xbox listo. Modo AMR: LB + sticks = ruedas, clic stick izq. = turbo. '
                               'RB = inicializar brazo, START = guardar brazo, Y = cambiar a COBOT, X = gripper, B = STOP')

    # ---------------- entradas ----------------
    def _on_joy(self, msg):
        self.joy = msg
        self.t_joy = time.monotonic()
        btn = list(msg.buttons)
        nuevos = [i for i, v in enumerate(btn)
                  if v and (i >= len(self.prev_btn) or not self.prev_btn[i])]
        self.prev_btn = btn
        for b in nuevos:
            self._boton(b, btn)

    def _on_control_manual(self, msg):
        if msg.data == self.habilitado:
            return
        if self.ruedas_activas:
            self.pub_vel.publish(Twist())
            self.ruedas_activas = False
        self.turbo = False
        self.habilitado = msg.data
        if self.habilitado:
            self.modo = 'AMR'
            self.get_logger().info('Interfaz web en MANUAL: control activo, modo AMR (LB + sticks = ruedas)')
        else:
            self.punto = None
            self.get_logger().warn('Interfaz web en AUTOMATICO: control desactivado (B = STOP sigue funcionando)')
        self._publicar_estado()

    def _publicar_estado(self):
        self.pub_estado.publish(String(data=self.modo if self.habilitado else 'DESACTIVADO'))

    def _on_js(self, msg):
        if not all(n in msg.name for n in ARTICULACIONES):
            return      # /joint_states de las ruedas
        self.q_actual = [math.degrees(msg.position[msg.name.index(n)]) for n in ARTICULACIONES]
        self.t_js = time.monotonic()

    def _on_urdf(self, msg):
        self.urdf = msg.data

    def _eje(self, i):
        if self.joy is None or i >= len(self.joy.axes):
            return 0.0
        v = self.joy.axes[i]
        if abs(v) < self.zona:
            return 0.0
        return math.copysign((abs(v) - self.zona) / (1.0 - self.zona), v)

    def _apretado(self, i):
        return self.joy is not None and i < len(self.joy.buttons) and bool(self.joy.buttons[i])

    # ---------------- botones ----------------
    def _boton(self, b, btn):
        apretado = lambda i: i < len(btn) and bool(btn[i])  # noqa: E731
        if b == BTN_B:
            self._stop()
        elif b in (BTN_LS, BTN_RS) and apretado(BTN_LS) and apretado(BTN_RS):
            self.turbo = False
            self._trigger('/cobot/nxp_recover', 'Recover de la NXP')
        elif not self.habilitado:
            self.get_logger().warn('Control desactivado: la interfaz web esta en AUTOMATICO (cambiala a Manual)',
                                   throttle_duration_sec=3.0)
        elif b == BTN_LS and self.modo == 'AMR':
            if apretado(BTN_LB) and not self.turbo:
                self.turbo = True
                self.get_logger().info('TURBO (hasta soltar LB)')
        elif b == BTN_RB:
            self._inicializar()
        elif b == BTN_START:
            self._guardar()
        elif b == BTN_Y:
            self._cambiar_modo()
        elif b == BTN_X:
            self._gripper()
        elif b == BTN_A:
            if self.modo == 'COBOT':
                self._ejecutar()
            else:
                self.get_logger().warn('A ejecuta el brazo solo en modo COBOT (Y = cambiar de modo)')
        elif b == BTN_BACK and self.modo == 'COBOT':
            self._fantasma_actual()

    def _trigger(self, nombre, texto, al_terminar=None):
        cli = self.srv[nombre]
        if not cli.service_is_ready():
            self.get_logger().error(f'{texto}: {nombre} no esta disponible (¿corre ./start.sh?)')
            return
        self.get_logger().info(f'{texto}...')

        def listo(fut):
            r = fut.result()
            if r is None:
                self.get_logger().error(f'{texto}: sin respuesta')
                return
            if r.success:
                self.get_logger().info(f'{texto}: {r.message}')
            else:
                self.get_logger().warn(f'{texto}: {r.message}')
            if al_terminar is not None:
                al_terminar(r)
        cli.call_async(Trigger.Request()).add_done_callback(listo)

    def _gripper(self):
        if self.gripper_cerrado:
            def abierto(r):
                if r.success:
                    self.gripper_cerrado = False
            self._trigger('/gripper/abrir', 'Gripper: abrir', abierto)
        else:
            # Aunque no sienta pieza, ya quedo cerrado: el siguiente X abre
            def cerrado(r):
                self.gripper_cerrado = True
            self._trigger('/gripper/cerrar', 'Gripper: cerrar', cerrado)

    def _stop(self):
        self.get_logger().warn('STOP (boton B): frenando brazo y ruedas. '
                               'Para seguir: clic en los dos sticks (recover)')
        self.turbo = False
        self.pub_vel.publish(Twist())
        if self.goal is not None:
            self.goal.cancel_goal_async()
        self._trigger('/cobot/stop', 'STOP del brazo')

    def _cambiar_modo(self):
        if self.ruedas_activas:
            self.pub_vel.publish(Twist())
            self.ruedas_activas = False
        self.turbo = False
        self.modo = 'COBOT' if self.modo == 'AMR' else 'AMR'
        self._publicar_estado()
        if self.modo == 'COBOT':
            self.get_logger().info('Modo COBOT: stick der. = X/Y, RT/LT = subir/bajar, A = ejecutar, '
                                   'BACK = fantasma a la posicion actual')
            self.punto = None
            self._fantasma_actual()
        else:
            self.get_logger().info('Modo AMR: LB + stick izq. = moverse, LB + stick der. = girar, '
                                   'clic stick izq. = turbo')

    # ---------------- ciclo ----------------
    def _tick(self):
        joy_ok = self.joy is not None and time.monotonic() - self.t_joy < JOY_VIEJO_S
        if not self.habilitado:
            joy_ok = False      # _ruedas manda un cero si venia moviendo y despues no hace nada
            if time.monotonic() - self.t_revisar_web > 1.0:
                self.t_revisar_web = time.monotonic()
                if self.count_publishers('/moma/control_manual') == 0:
                    self.habilitado = True
                    self.modo = 'AMR'
                    self.get_logger().info('La interfaz web se cerro: control activo otra vez (modo AMR)')
                    self._publicar_estado()
        self._ruedas(joy_ok)
        if joy_ok and self.modo == 'COBOT':
            self._mover_fantasma()

    def _ruedas(self, joy_ok):
        if joy_ok and self.modo == 'AMR' and self._apretado(BTN_LB):
            vx, vy, wz = self.vel_turbo if self.turbo else self.vel
            t = Twist()
            t.linear.x = vx * self._eje(EJE_IZQ_Y)
            t.linear.y = vy * self._eje(EJE_IZQ_X)
            t.angular.z = wz * self._eje(EJE_DER_X)
            self.pub_vel.publish(t)
            self.ruedas_activas = True
            return
        self.turbo = False      # soltar LB (o perder el control) apaga el turbo
        if self.ruedas_activas:
            if not joy_ok:
                self.get_logger().warn('Se perdio el control: ruedas en cero')
            self.pub_vel.publish(Twist())
            self.ruedas_activas = False

    def _mover_fantasma(self):
        dx, dy = self._eje(EJE_DER_Y), self._eje(EJE_DER_X)
        dz = abs(self._eje(EJE_RT)) - abs(self._eje(EJE_LT))
        if not (dx or dy or dz):
            return
        if self.punto is None and not self._fantasma_actual():
            return
        self.punto += self.m_s * PERIODO_S * np.array([dx, dy, dz])
        ahora = time.monotonic()
        if (not np.array_equal(self.punto, self.punto_enviado)
                and ahora - self.t_ver >= VER_CADA_S):
            self.pub_ver.publish(Point(x=float(self.punto[0]), y=float(self.punto[1]),
                                       z=float(self.punto[2])))
            self.punto_enviado = self.punto.copy()
            self.t_ver = ahora
            u = self.punto
            self.get_logger().info(f'Fantasma x={u[0]:.3f} y={u[1]:.3f} z={u[2]:.3f} m',
                                   throttle_duration_sec=1.0)

    # ---------------- fantasma ----------------
    def _js_fresco(self):
        if self.q_actual is None or time.monotonic() - self.t_js > JS_MAX_EDAD_S:
            self.get_logger().warn('No llega /joint_states del brazo (¿corre ./start.sh?)',
                                   throttle_duration_sec=3.0)
            return False
        return True

    def _fantasma_actual(self):
        if not self._js_fresco() or not self._preparar_horizontal():
            return False
        q = np.radians([self.q_actual[ARTICULACIONES.index(n)] for n in self.cadena.nombres])
        self.punto = self.cadena.punto(q) - self.origen
        self.punto_enviado = None
        u = self.punto
        self.get_logger().info(f'Punto del gripper: x={u[0]:.3f} y={u[1]:.3f} z={u[2]:.3f} m')
        return True

    def _preparar_horizontal(self):
        """Misma cinematica y desfases que moma_horizontal (lee sus parametros)."""
        if self.cadena is not None:
            return True
        if self.urdf is None:
            self.get_logger().warn('Aun no llega /robot_description', throttle_duration_sec=3.0)
            return False
        cli = self.cli_param
        if not cli.wait_for_service(timeout_sec=1.0):
            self.get_logger().error('moma_horizontal no responde (lo arranca ./start.sh)')
            return False
        req = GetParameters.Request()
        req.names = ['frame', 'tip_link', 'origen_xyz', 'ajuste_z', 'avance_gripper']
        fut = cli.call_async(req)
        fin = time.monotonic() + 2.0
        while not fut.done() and time.monotonic() < fin:
            time.sleep(0.02)    # el executor atiende la respuesta en otro hilo
        if not fut.done() or fut.result() is None:
            self.get_logger().error('moma_horizontal no contesto sus parametros')
            return False
        v = fut.result().values
        Cadena = self._importar_cadena()
        if Cadena is None:
            return False
        cadena = Cadena(self.urdf, v[0].string_value, v[1].string_value)
        cadena.avance = v[4].double_value
        if any(n not in ARTICULACIONES for n in cadena.nombres):
            self.get_logger().error(f'Cadena inesperada: {cadena.nombres}')
            return False
        self.origen = np.array(list(v[2].double_array_value)) + np.array([0.0, 0.0, v[3].double_value])
        self.cadena = cadena
        return True

    def _importar_cadena(self):
        """Cadena de nodes/moma_horizontal.py: misma cinematica que el nodo que ejecuta el objetivo."""
        carpetas = [self.nodes_dir] if self.nodes_dir else []
        # Con --symlink-install este archivo vive en <ws>/src/moma_xbox/moma_xbox/
        real = os.path.realpath(__file__)
        carpetas.append(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
            os.path.dirname(real)))), 'nodes'))
        carpetas.append(os.path.join(os.getcwd(), 'nodes'))
        for c in carpetas:
            if os.path.isfile(os.path.join(c, 'moma_horizontal.py')):
                if c not in sys.path:
                    sys.path.insert(0, c)
                from moma_horizontal import Cadena
                return Cadena
        self.get_logger().error('No encuentro moma_horizontal.py (busque en: '
                                f'{", ".join(carpetas)}). Pon nodes_dir.')
        return None

    # ---------------- ejecutar ----------------
    def _inicializar(self):
        """Brazo de GUARDADO a inicio_xyz (gripper horizontal) y modo COBOT."""
        if not self._js_fresco():
            return
        if self.modo != 'COBOT':
            if self.ruedas_activas:
                self.pub_vel.publish(Twist())
                self.ruedas_activas = False
            self.turbo = False
            self.modo = 'COBOT'
            self._publicar_estado()
        self.punto = self.inicio.copy()
        self.punto_enviado = self.punto.copy()
        u = self.punto
        self.pub_obj.publish(Point(x=float(u[0]), y=float(u[1]), z=float(u[2])))
        self.get_logger().warn(f'INICIALIZANDO el brazo -> x={u[0]:.2f} y={u[1]:.2f} z={u[2]:.2f} m '
                               '(B = STOP). Modo COBOT: stick der. = X/Y, RT/LT = Z, A = ejecutar')

    def _guardar(self):
        """Brazo a GUARDADO con MoveIt (igual que ./demo.sh ir guardado)."""
        if self.guardando:
            self.get_logger().warn('Ya va a GUARDADO; espera (B = STOP)')
            return
        if not self._js_fresco():
            return
        if not self.mg.server_is_ready():
            self.get_logger().error('MoveIt (/move_action) no esta disponible')
            return
        goal = MoveGroup.Goal()
        r = goal.request
        r.group_name = GRUPO
        r.num_planning_attempts = 5
        r.allowed_planning_time = 5.0
        r.max_velocity_scaling_factor = 1.0
        r.max_acceleration_scaling_factor = 1.0
        r.start_state.is_diff = True
        restr = Constraints()
        restr.joint_constraints = [
            JointConstraint(joint_name=n, position=math.radians(v), tolerance_above=0.002,
                            tolerance_below=0.002, weight=1.0)
            for n, v in zip(ARTICULACIONES, GUARDADO)]
        r.goal_constraints = [restr]
        goal.planning_options.plan_only = False
        goal.planning_options.replan = False
        self.guardando = True
        self.punto = None
        self.get_logger().warn('GUARDANDO el brazo (B = STOP)')
        self.mg.send_goal_async(goal).add_done_callback(self._on_aceptado)

    def _on_aceptado(self, fut):
        gh = fut.result()
        if gh is None or not gh.accepted:
            self.guardando = False
            self.get_logger().error('MoveIt rechazo ir a GUARDADO')
            return
        self.goal = gh
        gh.get_result_async().add_done_callback(self._on_terminado)

    def _on_terminado(self, fut):
        self.guardando = False
        self.goal = None
        codigo = fut.result().result.error_code.val
        if codigo == MoveItErrorCodes.SUCCESS:
            self.get_logger().info('Brazo en GUARDADO')
        else:
            self.get_logger().error(f'No llego a GUARDADO (codigo MoveIt {codigo}): '
                                    'revisa la terminal de start.sh')

    def _ejecutar(self):
        if not self._js_fresco():
            return
        if self.punto is None:
            self.get_logger().warn('Primero mueve el fantasma (stick der. y RT/LT)')
            return
        # moma_horizontal calcula, revisa limites y manda a MoveIt
        self.pub_obj.publish(Point(x=float(self.punto[0]), y=float(self.punto[1]),
                                   z=float(self.punto[2])))
        u = self.punto
        self.get_logger().warn(f'EJECUTANDO -> x={u[0]:.3f} y={u[1]:.3f} z={u[2]:.3f} m (B = STOP)')


def main():
    rclpy.init()
    nodo = XboxTeleop()
    ejecutor = MultiThreadedExecutor(num_threads=2)
    ejecutor.add_node(nodo)
    try:
        ejecutor.spin()
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    except Exception:  # noqa: BLE001  - SIGTERM de ros2 launch invalida el contexto a medio spin
        if rclpy.ok():
            raise
    finally:
        # ros2 launch puede mandar un segundo Ctrl+C mientras se cierra: no debe dejar traceback
        try:
            if rclpy.ok():
                nodo.pub_vel.publish(Twist())
            nodo.destroy_node()
            if rclpy.ok():
                rclpy.shutdown()
        except (KeyboardInterrupt, Exception):  # noqa: BLE001
            pass


if __name__ == '__main__':
    main()
