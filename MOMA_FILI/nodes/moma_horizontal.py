#!/usr/bin/env python3
"""moma_horizontal.py - Objetivos x, y, z con el gripper SIEMPRE horizontal (cobot MoMa, 4 GDL).

Que hace:
  - Lee el URDF de /robot_description y arma la cinematica directa world -> Tool_0.
  - Para un punto (x, y, z) en el marco 'world' resuelve los 4 angulos con dos condiciones:
      1) Tool_0 llega al punto.
      2) La linea muneca (Joint_3) -> Tool_0 queda HORIZONTAL y apuntando hacia afuera.
      3) La camara queda BOCA ARRIBA (V6): descarta la solucion "volteada" (Joint_0 girado
         ~180 grados con el brazo echado hacia atras), que llega al mismo punto de cabeza.
  - Coordenadas (V6): en metros desde el CENTRO DEL CHASIS (amr_base_link: centro entre las
    4 ruedas, a la altura de su eje). X al frente (hacia donde queda el gripper en GUARDADO),
    Y a la izquierda, Z arriba. Se puede mover el origen con origen_xyz.
  - Desfases del gripper real: ajuste_z (+0.015 = llega 1.5 cm mas arriba) y avance_gripper
    (0.06 = Tool_0 se queda 6 cm atras del punto, porque al cerrar el gripper avanza).
  - Revisa limites (URDF y puente, con margen) y elige la solucion mas cercana a la pose actual.
  - Manda los 4 angulos a MoveIt (accion /move_action) como objetivo ARTICULAR:
    MoveIt revisa colisiones y el puente moma_moveit_bridge.py lo ejecuta como siempre.
  - Como la NXP mueve los 4 motores sincronizados (SYNC4), si el inicio y el final
    estan horizontales, el gripper se mantiene casi horizontal durante el trayecto.

Formas de usarlo:
  - RViz: arrastra la esfera "objetivo" (display InteractiveMarkers, namespace /moma_horizontal).
          Al soltarla se calcula: VERDE = alcanzable (fantasma en el display RobotState /moma/preview),
          ROJA = no alcanzable con el gripper horizontal. Clic derecho sobre la esfera -> "Ejecutar".
  - Terminal: python3 moma_ir.py X Y Z        (calcula y EJECUTA)
              python3 moma_ir.py X Y Z --ver  (solo vista previa)

Topicos:  /moma/objetivo (geometry_msgs/Point)  -> calcula y ejecuta
          /moma/ver      (geometry_msgs/Point)  -> solo vista previa
          /moma/preview  (moveit_msgs/DisplayRobotState) -> fantasma para RViz
Seguridad: no ejecuta si /joint_states esta viejo, si MoveIt esta ocupado o si la solucion
           sale de limites. Paro: ros2 service call /cobot/stop std_srvs/srv/Trigger
"""
import math
import time
import xml.etree.ElementTree as ET

import numpy as np
import rclpy
from rclpy.action import ActionClient
from rclpy.callback_groups import MutuallyExclusiveCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy

from geometry_msgs.msg import Point
from interactive_markers import InteractiveMarkerServer, MenuHandler
from moveit_msgs.action import MoveGroup
from moveit_msgs.msg import Constraints, DisplayRobotState, JointConstraint
from sensor_msgs.msg import JointState
from std_msgs.msg import ColorRGBA, String
from visualization_msgs.msg import (InteractiveMarker, InteractiveMarkerControl,
                                    InteractiveMarkerFeedback, Marker)


# ----------------------------------------------------------------------------------------
# Cinematica (sin ROS: se puede probar sola)
# ----------------------------------------------------------------------------------------
def _rot_rpy(r, p, y):
    cr, sr, cp, sp, cy, sy = (math.cos(r), math.sin(r), math.cos(p), math.sin(p),
                              math.cos(y), math.sin(y))
    rx = np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])
    ry = np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])
    rz = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]])
    return rz @ ry @ rx


def _rot_eje(eje, a):
    k = np.asarray(eje, float)
    k = k / np.linalg.norm(k)
    kx = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(a) * kx + (1.0 - math.cos(a)) * (kx @ kx)


def _homog(rot, pos):
    t = np.eye(4)
    t[:3, :3] = rot
    t[:3, 3] = pos
    return t


def _envolver(a):
    return (a + math.pi) % (2.0 * math.pi) - math.pi


class Cadena:
    """Cadena serie del URDF desde `base` hasta `punta` (solo joints revolute/fixed)."""

    def __init__(self, urdf_xml, base='world', punta='Tool_0'):
        raiz = ET.fromstring(urdf_xml)
        por_hijo = {j.find('child').get('link'): j for j in raiz.findall('joint')}
        camino, link = [], punta
        while link != base:
            j = por_hijo.get(link)
            if j is None:
                raise ValueError(f'No hay camino en el URDF de {base} a {punta}')
            camino.append(j)
            link = j.find('parent').get('link')
        camino.reverse()

        # Distancia (m) del punto objetivo DELANTE de Tool_0, sobre la direccion del gripper:
        # Tool_0 se queda 'avance' mas atras porque al cerrar el gripper avanza.
        self.avance = 0.0
        self.elems = []          # (T_origen, eje o None)
        self.nombres, self.lower, self.upper = [], [], []
        for j in camino:
            o = j.find('origin')
            xyz = [float(v) for v in (o.get('xyz', '0 0 0') if o is not None else '0 0 0').split()]
            rpy = [float(v) for v in (o.get('rpy', '0 0 0') if o is not None else '0 0 0').split()]
            t0 = _homog(_rot_rpy(*rpy), xyz)
            tipo = j.get('type')
            if tipo in ('revolute', 'continuous'):
                a = j.find('axis')
                eje = [float(v) for v in (a.get('xyz') if a is not None else '1 0 0').split()]
                lim = j.find('limit')
                if tipo == 'revolute' and lim is not None:
                    lo, hi = float(lim.get('lower')), float(lim.get('upper'))
                else:
                    lo, hi = -math.pi, math.pi
                self.elems.append((t0, np.array(eje)))
                self.nombres.append(j.get('name'))
                self.lower.append(lo)
                self.upper.append(hi)
            elif tipo == 'fixed':
                self.elems.append((t0, None))
            else:
                raise ValueError(f'Joint {j.get("name")}: tipo {tipo} no soportado')
        if len(self.nombres) != 4:
            raise ValueError(f'Se esperaban 4 articulaciones, hay {len(self.nombres)}: {self.nombres}')

    def fk(self, q):
        """Devuelve (p_tcp, p_eje_base, p_muneca) en el marco base."""
        t = np.eye(4)
        i = 0
        p_base = p_muneca = None
        for t0, eje in self.elems:
            t = t @ t0
            if eje is not None:
                if i == 0:
                    p_base = t[:3, 3].copy()
                p_muneca = t[:3, 3].copy()        # origen de la ultima articulacion
                t = t @ _homog(_rot_eje(eje, q[i]), [0, 0, 0])
                i += 1
        return t[:3, 3].copy(), p_base, p_muneca

    def _marcos(self, q):
        """Devuelve (T de la punta, ejes de giro de cada articulacion en el marco base)."""
        t = np.eye(4)
        i = 0
        ejes = []
        for t0, eje in self.elems:
            t = t @ t0
            if eje is not None:
                ejes.append(t[:3, :3] @ (eje / np.linalg.norm(eje)))
                t = t @ _homog(_rot_eje(eje, q[i]), [0, 0, 0])
                i += 1
        return t, ejes

    def rot_tool(self, q):
        return self._marcos(q)[0][:3, :3]

    def direccion_gripper(self, q):
        p, _, pm = self.fk(q)
        d = p - pm
        return d / np.linalg.norm(d)

    def arriba(self, q):
        """Componente vertical (-1..1) del 'techo' del gripper = eje de Joint_1 x direccion.
        Joint_1..Joint_3 son paralelos: el gripper no puede girar sobre su propio eje, este
        vector solo cambia de signo cuando el brazo se voltea (Joint_0 ~180 grados al reves y
        el brazo pasando por encima). Un signo = camara boca arriba, el otro = de cabeza."""
        _, ejes = self._marcos(q)
        u = np.cross(ejes[1], self.direccion_gripper(q))
        n = np.linalg.norm(u)
        return float(u[2] / n) if n > 1e-9 else 0.0

    def punto(self, q):
        """Punto que debe coincidir con el objetivo: Tool_0 + avance sobre la direccion del gripper."""
        p, _, pm = self.fk(q)
        d = p - pm
        return p + self.avance * d / np.linalg.norm(d)

    def _residuo(self, q, objetivo):
        p, _, pm = self.fk(q)
        d = p - pm
        d = d / np.linalg.norm(d)
        p = p + self.avance * d
        return np.concatenate([p - objetivo, [d[2]]])   # d[2] = componente vertical del gripper

    def resolver(self, objetivo, q_actual, lo, hi, tol_pos=5e-4, tol_horiz=0.005,
                 signo_camara=0.0):
        """Devuelve (q, motivo). q=None si no hay solucion valida.
        signo_camara: +1/-1 exige arriba(q)*signo > 0.5 (camara boca arriba); 0 = no revisa."""
        objetivo = np.asarray(objetivo, float)
        q_actual = np.asarray(q_actual, float)
        semillas = [q_actual.copy()]
        for j0 in (q_actual[0], 0.0, math.pi / 2, -math.pi / 2, math.pi):
            for j1 in (0.0, 0.8, 1.6):
                for j2 in (-1.2, 1.2):
                    for s in (1.0, -1.0):
                        semillas.append(np.array([j0, j1, j2, s * math.pi / 2 - j1 - j2]))

        sols = []
        motivo = 'fuera de alcance'
        for q in semillas:
            q = q.copy()
            for _ in range(40):
                f = self._residuo(q, objetivo)
                if np.linalg.norm(f) < 1e-7:
                    break
                jac = np.zeros((4, 4))
                h = 1e-6
                for k in range(4):
                    dq = q.copy()
                    dq[k] += h
                    jac[:, k] = (self._residuo(dq, objetivo) - f) / h
                paso = np.linalg.solve(jac.T @ jac + 1e-6 * np.eye(4), jac.T @ f)
                n = np.linalg.norm(paso)
                if n > 0.5:
                    paso *= 0.5 / n
                q -= paso
            q = np.array([_envolver(v) for v in q])
            f = self._residuo(q, objetivo)
            if np.linalg.norm(f[:3]) > tol_pos or abs(f[3]) > tol_horiz:
                continue
            if np.any(q < lo) or np.any(q > hi):
                motivo = 'alcanzable pero fuera de limites articulares'
                continue
            # El gripper debe apuntar hacia afuera (alejandose del eje de la base)
            p, pb, _ = self.fk(q)
            d = self.direccion_gripper(q)
            radial = p[:2] - pb[:2]
            if np.linalg.norm(radial) > 0.02 and float(np.dot(d[:2], radial)) <= 0.0:
                motivo = 'solo alcanzable con el gripper apuntando hacia la base'
                continue
            if signo_camara and self.arriba(q) * signo_camara < 0.5:
                motivo = 'solo alcanzable con la camara de cabeza'
                continue
            if not any(np.linalg.norm(q - s) < 1e-3 for s in sols):
                sols.append(q)

        if not sols:
            return None, motivo
        peso = np.array([1.0, 1.0, 1.0, 1.0])
        mejor = min(sols, key=lambda s: float(np.sum(peso * (s - q_actual) ** 2)))
        return mejor, 'ok'


# ----------------------------------------------------------------------------------------
# Nodo ROS 2
# ----------------------------------------------------------------------------------------
class MomaHorizontal(Node):
    VERDE = ColorRGBA(r=0.1, g=0.85, b=0.2, a=0.9)
    ROJO = ColorRGBA(r=0.9, g=0.1, b=0.1, a=0.9)
    GRIS = ColorRGBA(r=0.6, g=0.6, b=0.6, a=0.9)

    def __init__(self):
        super().__init__('moma_horizontal')
        p = self.declare_parameter
        # V6 (filiV5): marco del CHASIS. X = frente (hacia donde queda el gripper en GUARDADO),
        # Y = izquierda, Z = arriba. (base_link esta girado 164 grados: no usarlo.)
        p('frame', 'amr_base_link')
        p('tip_link', 'Tool_0')
        p('planning_group', 'brazo')
        # Limites de la NXP (Tlaloc) en grados; se usa la interseccion con el URDF
        p('bridge_lower_deg', [-200.0, -107.41, -157.24, -126.565])
        p('bridge_upper_deg', [200.0, 105.65, 152.10, 125.0])
        p('margen_deg', 3.0)
        p('velocidad', 1.0)              # escala de MoveIt; con 0.1 pasaba del limite de 60 s
        p('joint_states_max_edad_s', 2.0)   # el puente deja de publicar si la NXP calla >3 s
        # Camara boca arriba: +1 = la de GUARDADO (Joint_0 mirando al objetivo),
        # -1 = al reves (si en el robot real la camara queda de cabeza), 0 = no revisar.
        p('camara_signo', 1.0)
        # Origen de las coordenadas que escribe el usuario, en el marco 'frame'.
        # [0,0,0] = centro del chasis. (Base del brazo, eje de Joint_0: [-0.0845, 0.0, 0.1062].)
        p('origen_xyz', [0.0, 0.0, 0.0])
        # Desfase vertical del punto que llega (m): el centro real del gripper no coincide con
        # Tool_0. +0.015 = el brazo llega 1.5 cm MAS ARRIBA de la Z que se escribe.
        p('ajuste_z', 0.0)          # 2026-12-01: 0.015 -> 0.0 (el desfase ahora lo da avance_gripper)
        # Tool_0 se queda esta distancia (m) ATRAS del punto, sobre la direccion del gripper,
        # porque al cerrar el gripper avanza. 0 = Tool_0 justo en el punto.
        p('avance_gripper', 0.095)  # 2026-12-01: centro de los dedos ~9.5 cm delante de Tool_0 (muneca->Tool_0 25.5 cm, pieza a ~35 cm)
        g = lambda n: self.get_parameter(n).value  # noqa: E731
        self.frame = g('frame')
        self.tip = g('tip_link')
        self.grupo = g('planning_group')
        self.b_lo = np.radians(g('bridge_lower_deg'))
        self.b_hi = np.radians(g('bridge_upper_deg'))
        self.margen = math.radians(g('margen_deg'))
        self.vel = float(g('velocidad'))
        self.max_edad = float(g('joint_states_max_edad_s'))
        self.origen = np.array(g('origen_xyz'), dtype=float)
        if self.origen.shape != (3,):
            raise ValueError('origen_xyz debe ser [x, y, z]')
        # El gripper siempre llega horizontal: el desfase en Z es igual en todos los puntos,
        # asi que basta con sumarlo al origen (los mensajes muestran la Z como se escribe).
        self.origen = self.origen + np.array([0.0, 0.0, float(g('ajuste_z'))])
        self.avance = float(g('avance_gripper'))
        self.camara = float(g('camara_signo'))
        if self.camara not in (-1.0, 0.0, 1.0):
            raise ValueError('camara_signo debe ser 1, -1 o 0')

        self.cadena = None
        self.lo = self.hi = None
        self.q_actual = None
        self.t_js = 0.0
        self.ocupado = False
        self.pos_marker = None
        self.ultima_sol = None

        qos_latch = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL,
                               reliability=ReliabilityPolicy.RELIABLE)
        self.create_subscription(String, '/robot_description', self._on_urdf, qos_latch)
        # /joint_states en su propio grupo (hilo aparte): sigue al dia aunque el nodo este calculando
        self.create_subscription(JointState, '/joint_states', self._on_js, 10,
                                 callback_group=MutuallyExclusiveCallbackGroup())
        self.create_subscription(Point, '/moma/objetivo', lambda m: self._on_punto(m, True), 10)
        self.create_subscription(Point, '/moma/ver', lambda m: self._on_punto(m, False), 10)
        self.pub_prev = self.create_publisher(DisplayRobotState, '/moma/preview', 10)
        self.mg = ActionClient(self, MoveGroup, '/move_action')

        self.server = InteractiveMarkerServer(self, 'moma_horizontal')
        self.menu = MenuHandler()
        self.menu.insert('Ejecutar', callback=self._menu_ejecutar)
        self.menu.insert('Volver a la posicion actual', callback=self._menu_actual)

        self._timer_ini = self.create_timer(0.5, self._inicializar)
        self.get_logger().info('Esperando /robot_description y /joint_states...')

    # ---------------- entradas ----------------
    def _on_urdf(self, msg):
        if self.cadena is not None:
            return
        try:
            self.cadena = Cadena(msg.data, self.frame, self.tip)
            self.cadena.avance = self.avance
        except Exception as e:  # noqa: BLE001
            self.get_logger().error(f'No pude leer la cadena del URDF: {e}')
            return
        u_lo, u_hi = np.array(self.cadena.lower), np.array(self.cadena.upper)
        self.lo = np.maximum(u_lo, self.b_lo) + self.margen
        self.hi = np.minimum(u_hi, self.b_hi) - self.margen
        txt = ', '.join(f'{n}[{math.degrees(a):.0f},{math.degrees(b):.0f}]'
                        for n, a, b in zip(self.cadena.nombres, self.lo, self.hi))
        self.get_logger().info(f'Cadena {self.frame}->{self.tip} OK. Limites usados (deg): {txt}')

    def _on_js(self, msg):
        if self.cadena is None:
            return
        idx = {n: i for i, n in enumerate(msg.name)}
        if not all(n in idx for n in self.cadena.nombres):
            return
        self.q_actual = np.array([msg.position[idx[n]] for n in self.cadena.nombres])
        self.t_js = time.monotonic()

    def _inicializar(self):
        if self.cadena is None or self.q_actual is None:
            return
        self._timer_ini.cancel()
        p, _, _ = self.cadena.fk(self.q_actual)
        d = self.cadena.direccion_gripper(self.q_actual)
        incl = math.degrees(math.asin(max(-1.0, min(1.0, d[2]))))
        p = self.cadena.punto(self.q_actual)     # con el avance del gripper
        u = p - self.origen
        self.get_logger().info(
            f'Listo. Punto actual (desde el centro del chasis, con desfases): x={u[0]:.3f} y={u[1]:.3f} z={u[2]:.3f} m '
            f'(inclinacion del gripper {incl:+.1f} deg, {self._txt_camara(self.q_actual)}). '
            f'Arrastra la esfera en RViz o usa moma_ir.py')
        self.pos_marker = p
        self._poner_marker(p, self.GRIS)

    def _on_punto(self, msg, ejecutar):
        if self.cadena is None or self.q_actual is None:
            self.get_logger().warn('Aun no tengo URDF o /joint_states; ignoro el objetivo.')
            return
        edad = time.monotonic() - self.t_js      # se mide ANTES de calcular
        p = np.array([msg.x, msg.y, msg.z]) + self.origen   # usuario -> marco del chasis
        self.pos_marker = p
        ok = self._evaluar(p)
        if ok and ejecutar:
            self._ejecutar(self.ultima_sol, edad)

    # ---------------- marker de RViz ----------------
    def _poner_marker(self, pos, color):
        im = InteractiveMarker()
        im.header.frame_id = self.frame
        im.name = 'objetivo'
        im.description = 'Objetivo (gripper horizontal)'
        im.scale = 0.15
        im.pose.position = Point(x=float(pos[0]), y=float(pos[1]), z=float(pos[2]))
        im.pose.orientation.w = 1.0

        esfera = Marker(type=Marker.SPHERE)
        esfera.scale.x = esfera.scale.y = esfera.scale.z = 0.04
        esfera.color = color
        c = InteractiveMarkerControl()
        c.name = 'mover_3d'
        c.always_visible = True
        c.interaction_mode = InteractiveMarkerControl.MOVE_3D
        c.markers.append(esfera)
        im.controls.append(c)

        s = 1.0 / math.sqrt(2.0)
        for nombre, (w, x, y, z) in (('mover_x', (s, s, 0.0, 0.0)),
                                     ('mover_z', (s, 0.0, s, 0.0)),
                                     ('mover_y', (s, 0.0, 0.0, s))):
            c = InteractiveMarkerControl()
            c.name = nombre
            c.interaction_mode = InteractiveMarkerControl.MOVE_AXIS
            c.orientation.w, c.orientation.x, c.orientation.y, c.orientation.z = w, x, y, z
            im.controls.append(c)

        self.server.insert(im, feedback_callback=self._on_feedback)
        self.menu.apply(self.server, 'objetivo')
        self.server.applyChanges()

    def _on_feedback(self, fb):
        if fb.event_type == InteractiveMarkerFeedback.MOUSE_UP:
            pp = fb.pose.position
            self.pos_marker = np.array([pp.x, pp.y, pp.z])
            self._evaluar(self.pos_marker)

    def _menu_ejecutar(self, fb):
        if self.pos_marker is None:
            return
        edad = time.monotonic() - self.t_js      # se mide ANTES de calcular
        if self._evaluar(self.pos_marker):
            self._ejecutar(self.ultima_sol, edad)

    def _menu_actual(self, fb):
        if self.q_actual is None:
            return
        p = self.cadena.punto(self.q_actual)
        self.pos_marker = p
        self.ultima_sol = None
        self._poner_marker(p, self.GRIS)

    # ---------------- calculo y ejecucion ----------------
    def _txt_camara(self, q):
        a = self.cadena.arriba(q)
        if self.camara == 0.0:
            return f'camara sin revisar ({a:+.2f})'
        return 'camara boca ARRIBA' if a * self.camara >= 0.5 else f'camara NO arriba ({a * self.camara:+.2f})'

    def _evaluar(self, p):
        q, motivo = self.cadena.resolver(p, self.q_actual, self.lo, self.hi,
                                         signo_camara=self.camara)
        u = p - self.origen                  # coordenadas como las escribe el usuario
        if q is None:
            self.ultima_sol = None
            self.get_logger().warn(f'({u[0]:.3f}, {u[1]:.3f}, {u[2]:.3f}) NO valido: {motivo}')
            self._poner_marker(p, self.ROJO)
            return False
        self.ultima_sol = q
        d = self.cadena.direccion_gripper(q)
        incl = math.degrees(math.asin(max(-1.0, min(1.0, d[2]))))
        grados = ', '.join(f'{math.degrees(v):+.1f}' for v in q)
        self.get_logger().info(f'({u[0]:.3f}, {u[1]:.3f}, {u[2]:.3f}) OK -> [{grados}] deg, '
                               f'inclinacion gripper {incl:+.2f} deg, {self._txt_camara(q)}')
        self._poner_marker(p, self.VERDE)
        prev = DisplayRobotState()
        prev.state.joint_state.name = list(self.cadena.nombres)
        prev.state.joint_state.position = [float(v) for v in q]
        self.pub_prev.publish(prev)
        return True

    def _ejecutar(self, q, edad):
        if q is None:
            return
        if self.ocupado:
            self.get_logger().warn('Hay un movimiento en curso; espera a que termine.')
            return
        if edad > self.max_edad:
            self.get_logger().error(f'/joint_states viejo ({edad:.1f} s > {self.max_edad:.1f} s): '
                                    'la NXP no esta reportando. No ejecuto.')
            return
        if not self.mg.server_is_ready():
            self.get_logger().error('move_group (/move_action) no esta disponible. No ejecuto.')
            return
        goal = MoveGroup.Goal()
        r = goal.request
        r.group_name = self.grupo
        r.num_planning_attempts = 5
        r.allowed_planning_time = 5.0
        r.max_velocity_scaling_factor = self.vel
        r.max_acceleration_scaling_factor = self.vel
        r.start_state.is_diff = True
        c = Constraints()
        c.joint_constraints = [
            JointConstraint(joint_name=n, position=float(v), tolerance_above=1e-3,
                            tolerance_below=1e-3, weight=1.0)
            for n, v in zip(self.cadena.nombres, q)]
        r.goal_constraints = [c]
        goal.planning_options.plan_only = False
        goal.planning_options.planning_scene_diff.is_diff = True
        goal.planning_options.planning_scene_diff.robot_state.is_diff = True
        self.ocupado = True
        self.get_logger().warn('EJECUTANDO movimiento (paro: ros2 service call /cobot/stop '
                               'std_srvs/srv/Trigger)')
        self.mg.send_goal_async(goal).add_done_callback(self._on_aceptado)

    def _on_aceptado(self, fut):
        gh = fut.result()
        if not gh.accepted:
            self.ocupado = False
            self.get_logger().error('MoveIt rechazo el objetivo.')
            return
        gh.get_result_async().add_done_callback(self._on_terminado)

    def _on_terminado(self, fut):
        self.ocupado = False
        code = fut.result().result.error_code.val
        if code == 1:
            self.get_logger().info('Movimiento TERMINADO con exito.')
        else:
            self.get_logger().error(f'Movimiento fallo (MoveItErrorCode {code}).')


def main():
    rclpy.init()
    nodo = MomaHorizontal()
    ejecutor = MultiThreadedExecutor(num_threads=2)
    ejecutor.add_node(nodo)
    try:
        ejecutor.spin()
    except KeyboardInterrupt:
        pass
    finally:
        nodo.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
