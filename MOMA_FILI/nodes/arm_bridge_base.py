#!/usr/bin/env python3
"""
arm_bridge_base.py (antes moma_moveit_bridge_base.py) - Puente V2 (SYNC4) MoveIt 2 -> NXP S32K344. Base del puente V5
(telemetria STATUS, /joint_states, STOP y RECOVER); el V5 reemplaza la ejecucion por TRJ.

Sigue el MISMO protocolo que sync4_ros.py (que ya funciona):
  1) Esperar NXP lista: 2 STATUS completos con CAN avanzando, SYNC ACT/BLOQ/RECOV/ERR = 0,
     motores REF=1 ERR=0 FCAN=0 EST en (0,2) RPM baja, y 2 s desde el ultimo movimiento.
  2) ACK -> esperar "ACK OK" (sin pedir STATUS mientras tanto).
  3) Verificar que las posiciones no cambiaron (> 0.5 deg).
  4) SYNC4=... -> esperar "ACEPTADO SYNC4".
  5) Terminar con "SYNC4 COMPLETADO" + 2 STATUS seguidos con EST=2, |pos-obj|<=0.8,
     |OBJ100-obj|<=0.3 y RPM baja.
  6) Lineas "ERR...", "STOP LATCH", "ALERTA" = falla.

- UNICO dueno de /dev/ttyACM0 (no correr sync4_ros.py ni nxp_serial a la vez).
- Publica /joint_states (Joint_0..Joint_3) desde POS100 de las lineas STAT.
- Servidor FollowJointTrajectory en /cobot_arm_controller/follow_joint_trajectory.
- Servicio /cobot/nxp_recover (std_srvs/Trigger): envia STOP + RECOVER para desbloquear.
- Paro de emergencia fisico (PTA17): al llegar "PARO LIBERADO" (boton suelto) hace RECOVER
  solo tras auto_recover_estop_delay_s. Desbloquear NO mueve el robot: espera orden nueva.
  Los bloqueos por /cobot/stop o por fallas siguen requiriendo /cobot/nxp_recover manual.
- STOP en cancelacion o falla durante movimiento (el firmware queda bloqueado a proposito;
  se desbloquea con /cobot/nxp_recover).
Convencion: joint_deg = sign * motor_deg  (HOME = 0 deg en ambos sistemas).
"""
import collections
import math
import re
import threading
import time

import serial
import rclpy
from rclpy.node import Node
from rclpy.action import ActionServer, CancelResponse, GoalResponse
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rcl_interfaces.msg import SetParametersResult
from sensor_msgs.msg import JointState
from std_msgs.msg import String
from std_srvs.srv import Trigger
from control_msgs.action import FollowJointTrajectory

MOTORES = ('M1', 'M2', 'M3', 'M4')
CAMPO_RE = re.compile(r'([A-Za-z][A-Za-z0-9]*)=(-?\d+)')

# Mismos valores que sync4_ros.py
PASO_MAX = (15.0, 30.0, 30.0, 30.0)
TOL_POS_DEG = 0.8
TOL_OBJ_DEG = 0.3
TOL_RPM100 = 80
COOLDOWN_S = 2.0
ACK_TIMEOUT_S = 5.0
ACEPTACION_TIMEOUT_S = 12.0
MAX_DURACION_S = 60.0

FASES_ACTIVAS = ('ESPERA_LISTO', 'ESPERA_ACK', 'ESPERA_ACEPTACION', 'MOVIENDO')
FASES_SIN_STATUS = ('ESPERA_ACK', 'ESPERA_ACEPTACION')
STATUS_REPOSO_S = 0.9      # periodo de STATUS en reposo (igual que sync4_ros.py)
STATUS_MOVIENDO_S = 0.3    # periodo de STATUS durante el movimiento
# Firmware RECOVER: >=1000 ms desde STOP, 5 lecturas estables, ventana >=1200 ms
RECOVER_ESPERA_S = 2.5
RECOVER_INTENTOS = 3
RECOVER_REINTENTO_S = 1.5
# Velocidad de sincronizacion permitida (igual que el firmware: VEL=2.0..4.0)
SYNC_RPM_MIN = 2.0
SYNC_RPM_MAX = 4.0
VEL_TIMEOUT_S = 3.0


def campos(texto):
    return {k: int(v) for k, v in CAMPO_RE.findall(texto)}


class Falla(Exception):
    def __init__(self, texto, stop):
        super().__init__(texto)
        self.stop = stop


class Cancelado(Exception):
    def __init__(self, stop):
        super().__init__('cancelado')
        self.stop = stop


class MomaMoveItBridge(Node):
    def __init__(self):
        super().__init__('moma_moveit_bridge')
        p = self.declare_parameter
        p('port', '/dev/ttyACM0')
        p('joint_names', ['Joint_0', 'Joint_1', 'Joint_2', 'Joint_3'])
        p('joint_signs', [1.0, 1.0, 1.0, 1.0])
        # Limites articulares del puente (se revisan en TODOS los puntos, incluido el inicial).
        # = limites del URDF + 0.5 deg de tolerancia por ruido de encoder.
        # Arranque desde GUARDADO (firmware .home): J0=0, J1=-107.41, J2=152.47, J3=-126.565.
        # Firmware: M1 +/-200, M2 -108.4..105.65, M3 +/-157.24, M4 -127.6..125
        p('lower_limits_deg', [-200.5, -107.91, -157.74, -127.07])
        p('upper_limits_deg', [200.5, 106.15, 152.97, 125.5])
        # Limites del URDF (deben ser IGUALES a COMPA_FILI_ALINEADO.urdf / joint_limits.yaml).
        # Si una articulacion esta apenas fuera (<= clamp_tol_deg, p.ej. recargada en el tope de
        # guardado), /joint_states publica el limite para que MoveIt acepte el estado inicial.
        p('urdf_lower_deg', [-200.0, -107.41, -157.24, -126.565])
        p('urdf_upper_deg', [200.0, 105.65, 152.1, 125.0])
        p('clamp_tol_deg', 1.0)   # 2026-12-01: 0.5 -> 1.0 (M3 quedaba en 152.75 > 152.1+0.5 al volver a guardado)
        p('waypoint_step_deg', 10.0)
        # True: se envia SOLO el punto final de la trayectoria en un unico SYNC4
        # (la NXP sincroniza los 4 motores = recta en espacio articular).
        p('single_segment', True)
        # Maximo desplazamiento por SYNC4 y por motor (grados). Limite de seguridad del puente.
        # Firmware: M1_MAX_STEP_DEG = 180, MAX_MOVE = 220
        p('max_step_deg', [180.0, 200.0, 220.0, 220.0])
        p('ready_timeout_s', 10.0)
        p('dry_run', False)
        # False: si MoveIt cancela, se deja terminar el tramo ya aceptado SIN STOP
        # (evita el bloqueo STOP LATCH). Para parar a proposito usar /cobot/stop.
        p('stop_on_cancel', False)
        p('action_name', '/cobot_arm_controller/follow_joint_trajectory')
        # Paro de emergencia: desbloqueo automatico al soltar el boton
        p('auto_recover_estop', True)
        p('auto_recover_estop_delay_s', 1.0)
        # Velocidad de sincronizacion (rpm del motor con mayor recorrido), 2.0 .. 4.0.
        # Se manda VEL=x a la NXP antes de cada SYNC4. Cambiar en reposo con:
        #   ros2 param set /moma_moveit_bridge sync_rpm 3.0
        p('sync_rpm', 2.0)

        g = lambda n: self.get_parameter(n).value
        self.joint_names = list(g('joint_names'))
        self.signs = [float(s) for s in g('joint_signs')]
        self.lo = [float(v) for v in g('lower_limits_deg')]
        self.hi = [float(v) for v in g('upper_limits_deg')]
        self.urdf_lo = [float(v) for v in g('urdf_lower_deg')]
        self.urdf_hi = [float(v) for v in g('urdf_upper_deg')]
        self.clamp_tol = float(g('clamp_tol_deg'))
        self.sync_rpm = min(max(float(g('sync_rpm')), SYNC_RPM_MIN), SYNC_RPM_MAX)
        self.step = float(g('waypoint_step_deg'))
        self.single_segment = bool(g('single_segment'))
        self.max_step = [float(v) for v in g('max_step_deg')]
        self.ready_timeout = float(g('ready_timeout_s'))
        self.dry_run = bool(g('dry_run'))
        self.stop_on_cancel = bool(g('stop_on_cancel'))
        self.cancel_diferido = False
        self.auto_recover = bool(g('auto_recover_estop'))
        self.auto_recover_delay = float(g('auto_recover_estop_delay_s'))
        self.estop_gen = 0                      # cambia en cada paro/liberacion
        self.recover_lock = threading.Lock()    # un solo RECOVER a la vez

        self.lock = threading.Lock()
        self.wlock = threading.Lock()
        self.running = True

        # Telemetria (igual que sync4_ros.py)
        self.estados = {}
        self.sync = {}
        self.frame = {}
        self.frame_seq = 0
        self.frames_listos = 0
        self.status_pendiente = False
        self.status_enviado = 0.0
        self.status_reciente = 0.0
        self.can_reciente = 0.0

        # Estado de ejecucion
        self.fase = 'LISTO'
        self.ultimo_fin = -1e9
        self.nxp_fail = None
        self.ev_ack = threading.Event()
        self.ev_vel = threading.Event()
        self.ev_aceptado = threading.Event()
        self.ev_completado = threading.Event()
        self.ev_recover_ok = threading.Event()
        self.ev_recover_err = threading.Event()
        self.lineas_recientes = collections.deque(maxlen=20)

        self.ser = serial.Serial(g('port'), 115200, timeout=0.1, write_timeout=0.5,
                                 exclusive=True)
        time.sleep(0.5)
        self.ser.reset_input_buffer()
        self.get_logger().info(f"Serial abierto: {g('port')} @ 115200")

        self.pub_raw = self.create_publisher(String, '/nxp/status_raw', 50)
        self.pub_js = self.create_publisher(JointState, '/joint_states', 10)

        self.reader = threading.Thread(target=self._reader, daemon=True)
        self.reader.start()

        self.create_timer(STATUS_MOVIENDO_S, self._solicitar_status)
        self.create_timer(0.05, self._publish_js)

        cb = ReentrantCallbackGroup()
        self.action = ActionServer(
            self, FollowJointTrajectory, g('action_name'),
            execute_callback=self.execute_cb,
            goal_callback=self.goal_cb,
            cancel_callback=lambda gh: CancelResponse.ACCEPT,
            callback_group=cb)
        self.srv_recover = self.create_service(
            Trigger, '/cobot/nxp_recover', self.recover_cb, callback_group=cb)
        self.srv_stop = self.create_service(
            Trigger, '/cobot/stop', self.stop_cb, callback_group=cb)

        self.add_on_set_parameters_callback(self._on_params)

        self.send('PING')
        modo = 'DRY_RUN (no mueve motores)' if self.dry_run else 'REAL (MUEVE MOTORES)'
        self.get_logger().warn(f'Puente listo en modo {modo}. Signos={self.signs} '
                               f'Limites={self.lo}..{self.hi} '
                               f'UnTramo={self.single_segment} MaxPaso={self.max_step} '
                               f'VEL={self.sync_rpm:.2f} rpm')

    def _on_params(self, params):
        """Valida sync_rpm (2.0..4.0); se aplica en el siguiente movimiento."""
        for prm in params:
            if prm.name == 'sync_rpm':
                try:
                    v = float(prm.value)
                except (TypeError, ValueError):
                    return SetParametersResult(successful=False,
                                               reason='sync_rpm debe ser numero')
                if not (SYNC_RPM_MIN <= v <= SYNC_RPM_MAX):
                    return SetParametersResult(
                        successful=False,
                        reason=f'sync_rpm debe estar entre {SYNC_RPM_MIN} y {SYNC_RPM_MAX}')
        for prm in params:
            if prm.name == 'sync_rpm':
                self.sync_rpm = float(prm.value)
                self.get_logger().warn(f'VEL = {self.sync_rpm:.2f} rpm '
                                       '(se aplica en el siguiente movimiento)')
        return SetParametersResult(successful=True)

    # ================= Serial =================
    def send(self, cmd):
        with self.wlock:
            try:
                self.ser.write((cmd + '\n').encode('ascii'))
                self.ser.flush()
                if cmd != 'STATUS':
                    self.get_logger().info(f'UART TX: {cmd}')
                return True
            except (serial.SerialException, OSError) as e:
                self.get_logger().error(f'Error escribiendo "{cmd}": {e}')
                return False

    def _solicitar_status(self):
        if self.fase in FASES_SIN_STATUS:
            return
        ahora = time.monotonic()
        if self.status_pendiente and ahora - self.status_enviado < 3.0:
            return
        if self.fase != 'MOVIENDO' and ahora - self.status_enviado < STATUS_REPOSO_S:
            return
        self.status_pendiente = True
        self.status_enviado = ahora
        with self.lock:
            self.frame = {}
        if not self.send('STATUS'):
            self.status_pendiente = False

    def _reader(self):
        while self.running:
            try:
                raw = self.ser.readline()
            except (serial.SerialException, OSError) as e:
                self.get_logger().error(f'Error leyendo serial: {e}')
                time.sleep(0.5)
                continue
            if not raw:
                continue
            linea = raw.decode('utf-8', errors='replace').strip()
            if linea:
                self.pub_raw.publish(String(data=linea))
                self._procesar(linea)

    def _procesar(self, linea):
        if linea.startswith('STAT '):
            partes = linea.split(maxsplit=2)
            if len(partes) == 3 and partes[1] in MOTORES:
                with self.lock:
                    self.frame[partes[1]] = campos(partes[2])
            return

        if linea.startswith('SYNC '):
            with self.lock:
                if all(m in self.frame for m in MOTORES):
                    nuevo = dict(self.frame)
                    ahora = time.monotonic()
                    can_avanza = len(self.estados) == 4 and all(
                        0 < ((nuevo[m].get('RX', 0) - self.estados[m].get('RX', 0))
                             & 0xffffffff) < 0x80000000 for m in MOTORES)
                    if can_avanza:
                        self.can_reciente = ahora
                    self.estados = nuevo
                    self.sync = campos(linea)
                    self.status_reciente = ahora
                    self.frames_listos = min(self.frames_listos + 1, 1000) if can_avanza else 0
                    self.frame_seq += 1
                self.frame = {}
            self.status_pendiente = False
            return

        if linea == 'PONG':
            return

        self.lineas_recientes.append(linea)
        self.get_logger().info(f'NXP: {linea}')

        if linea.startswith('ACK OK'):
            self.ev_ack.set()
        elif linea.startswith('VEL OK'):
            self.ev_vel.set()
        elif linea.startswith('ACEPTADO SYNC4'):
            self.ev_aceptado.set()
        elif linea.startswith('SYNC4 COMPLETADO'):
            self.ev_completado.set()
        elif linea.startswith('RECOVER OK'):
            self.ev_recover_ok.set()
        elif linea.startswith('ERR RECOVER'):
            self.ev_recover_err.set()
        elif linea.startswith('ALERTA PARO DE EMERGENCIA'):
            self.estop_gen += 1                 # cancela cualquier desbloqueo pendiente
        elif linea.startswith('PARO LIBERADO') and self.auto_recover:
            self.estop_gen += 1
            gen = self.estop_gen
            self.get_logger().warn(
                f'Boton de paro suelto: desbloqueo automatico en {self.auto_recover_delay:.1f} s')
            threading.Timer(self.auto_recover_delay, self._auto_recover_estop,
                            args=(gen,)).start()

        if linea.startswith(('ERR', 'STOP LATCH', 'ALERTA')) and self.fase in FASES_ACTIVAS:
            self.nxp_fail = linea

    # ================= Estado =================
    def motor_pos(self):
        with self.lock:
            return [self.estados[m]['POS100'] / 100.0 for m in MOTORES]

    def joint_deg(self):
        m = self.motor_pos()
        return [self.signs[i] * m[i] for i in range(4)]

    def telemetry_ok(self):
        with self.lock:
            return (len(self.estados) == 4 and
                    time.monotonic() - self.status_reciente < 3.0 and
                    all('POS100' in self.estados[m] for m in MOTORES))

    def listo(self):
        """Mismas condiciones que sync4_ros.py listo() + cooldown."""
        ahora = time.monotonic()
        with self.lock:
            estados = dict(self.estados)
            sy = dict(self.sync)
            frames = self.frames_listos
            st_rec = self.status_reciente
            can_rec = self.can_reciente
        if len(estados) != 4 or ahora - st_rec > 2.8:
            return False, 'Sin STATUS completo y reciente'
        if frames < 2:
            return False, 'Se requieren al menos dos STATUS despues de la ultima prueba'
        if ahora - can_rec > 3.5:
            return False, 'CAN sin respuestas recientes de los cuatro motores'
        for c in ('ACT', 'BLOQ', 'RECOV', 'ERR'):
            if sy.get(c) != 0:
                return False, f'SYNC {c}={sy.get(c)} no esta en cero'
        for m in MOTORES:
            e = estados[m]
            if any(c not in e for c in ('POS100', 'OBJ100', 'EST', 'ERR', 'REF',
                                        'RX', 'FCAN', 'RPM100')):
                return False, f'{m} tiene telemetria incompleta'
            if (e['REF'] != 1 or e['ERR'] != 0 or e['FCAN'] != 0 or e['RX'] <= 0 or
                    e['EST'] not in (0, 2) or abs(e['RPM100']) > TOL_RPM100):
                return False, (f"{m} no esta listo (REF={e['REF']} ERR={e['ERR']} "
                               f"FCAN={e['FCAN']} EST={e['EST']} RPM100={e['RPM100']})")
        if ahora - self.ultimo_fin < COOLDOWN_S:
            return False, 'Esperando 2 s tras la llegada anterior'
        return True, 'OK'

    def _publish_js(self):
        if not self.telemetry_ok():
            return
        msg = JointState()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.name = self.joint_names
        q = self.joint_deg()
        for i in range(4):
            if self.urdf_hi[i] < q[i] <= self.urdf_hi[i] + self.clamp_tol:
                q[i] = self.urdf_hi[i]
            elif self.urdf_lo[i] - self.clamp_tol <= q[i] < self.urdf_lo[i]:
                q[i] = self.urdf_lo[i]
        msg.position = [math.radians(d) for d in q]
        self.pub_js.publish(msg)

    # ================= Servicio STOP (parada deliberada) =================
    def stop_cb(self, req, resp):
        ok = self.send('STOP')
        self.fase = 'FALLO'
        resp.success = ok
        resp.message = ('STOP enviado. La NXP queda bloqueada a proposito; '
                        'desbloquea con /cobot/nxp_recover')
        self.get_logger().warn(resp.message)
        return resp

    # ================= Servicio RECOVER =================
    def recover_cb(self, req, resp):
        if not self.recover_lock.acquire(blocking=False):
            resp.success = False
            resp.message = 'Ya hay un RECOVER en curso; espera a que termine.'
            return resp
        try:
            resp.success, resp.message = self._recuperar(RECOVER_ESPERA_S)
        finally:
            self.recover_lock.release()
        return resp

    def _auto_recover_estop(self, gen):
        """RECOVER automatico tras soltar el paro fisico (lo lanza 'PARO LIBERADO')."""
        if gen != self.estop_gen:
            return                              # se volvio a presionar mientras esperaba
        if not self.recover_lock.acquire(blocking=False):
            return                              # ya hay un RECOVER manual en curso
        try:
            self.get_logger().warn('Paro liberado: desbloqueando la NXP automaticamente...')
            ok, msg = self._recuperar(0.0)
        finally:
            self.recover_lock.release()
        if ok:
            self.get_logger().warn('NXP desbloqueada tras el paro de emergencia. '
                                   'El robot sigue quieto hasta una orden nueva.')
        else:
            self.get_logger().error('No se pudo desbloquear automaticamente; usa '
                                    'ros2 service call /cobot/nxp_recover std_srvs/srv/Trigger '
                                    f'| {msg}')

    def _recuperar(self, espera_s):
        """Devuelve (ok, mensaje). Misma secuencia que el servicio /cobot/nxp_recover."""
        if self.fase in FASES_ACTIVAS:
            return False, 'Hay una trayectoria en ejecucion; cancelala primero.'
        with self.lock:
            sy = dict(self.sync)
        if sy.get('BLOQ', 1) == 0 and sy.get('RECOV', 1) == 0:
            self.fase = 'LISTO'
            return True, f'La NXP ya estaba desbloqueada. SYNC={sy}'

        self.fase = 'RECUPERANDO'
        self.lineas_recientes.clear()
        # Firmware: un STOP nuevo reinicia la cuenta de muestras estables.
        # Solo mandar STOP si NO hay parada pendiente o si no confirmaron los 4 motores.
        if sy.get('RECOV', 0) != 1 or sy.get('STOPMASK', 0) != 15:
            self.send('STOP')
            espera_s = max(espera_s, RECOVER_ESPERA_S)
        else:
            self.get_logger().info('Parada ya pendiente (RECOV=1, STOPMASK=15): sin STOP nuevo')
        time.sleep(espera_s)

        recover_ok = False
        for intento in range(RECOVER_INTENTOS):
            self.ev_recover_ok.clear()
            self.ev_recover_err.clear()
            self.send('RECOVER')
            t0 = time.monotonic()
            while time.monotonic() - t0 < 2.0:
                if self.ev_recover_ok.is_set() or self.ev_recover_err.is_set():
                    break
                time.sleep(0.05)
            if self.ev_recover_ok.is_set():
                recover_ok = True
                break
            self.get_logger().warn(f'RECOVER intento {intento + 1}/{RECOVER_INTENTOS} '
                                   'no aceptado; reintentando...')
            time.sleep(RECOVER_REINTENTO_S)

        self.fase = 'LISTO'
        seq0 = self.frame_seq
        t0 = time.monotonic()
        while self.frame_seq < seq0 + 2 and time.monotonic() - t0 < 5.0:
            time.sleep(0.1)
        with self.lock:
            sy = dict(self.sync)
        self.frames_listos = 0
        self.ultimo_fin = time.monotonic()
        ok = recover_ok and sy.get('BLOQ', 1) == 0 and sy.get('RECOV', 1) == 0
        if not ok:
            self.fase = 'FALLO'
        msg = (('DESBLOQUEADA. ' if ok else 'SIGUE BLOQUEADA. ') +
               'NXP dijo: ' + ' | '.join(self.lineas_recientes) +
               f' || SYNC={sy}')
        (self.get_logger().info if ok else self.get_logger().error)(msg)
        return ok, msg

    # ================= Accion =================
    def goal_cb(self, req):
        if self.fase in FASES_ACTIVAS or self.fase == 'RECUPERANDO':
            self.get_logger().error(f'Rechazado: puente ocupado ({self.fase}).')
            return GoalResponse.REJECT
        with self.lock:
            sy = dict(self.sync)
        if self.fase == 'FALLO' or sy.get('BLOQ', 0) != 0 or sy.get('RECOV', 0) != 0:
            self.get_logger().error(
                'Rechazado: NXP bloqueada. Desbloquea con: '
                'ros2 service call /cobot/nxp_recover std_srvs/srv/Trigger')
            return GoalResponse.REJECT
        if not self.telemetry_ok():
            self.get_logger().error('Rechazado: sin telemetria STATUS valida de los 4 motores.')
            return GoalResponse.REJECT
        names = list(req.trajectory.joint_names)
        missing = [n for n in self.joint_names if n not in names]
        if missing:
            self.get_logger().error(f'Rechazado: faltan articulaciones {missing}.')
            return GoalResponse.REJECT
        idx = [names.index(n) for n in self.joint_names]
        for pt in req.trajectory.points:
            for j, i in enumerate(idx):
                d = math.degrees(pt.positions[i])
                if not (self.lo[j] <= d <= self.hi[j]):
                    self.get_logger().error(
                        f'Rechazado: {self.joint_names[j]}={d:.2f} deg fuera de '
                        f'[{self.lo[j]}, {self.hi[j]}].')
                    return GoalResponse.REJECT
        self.fase = 'ESPERA_LISTO'
        return GoalResponse.ACCEPT

    def _waypoints(self, traj):
        names = list(traj.joint_names)
        idx = [names.index(n) for n in self.joint_names]
        pts = [[math.degrees(pt.positions[i]) for i in idx] for pt in traj.points]
        if self.single_segment and pts:
            actual = self.joint_deg()
            if all(abs(pts[-1][j] - actual[j]) < 0.05 for j in range(4)):
                return []
            return [pts[-1]]
        wps, last = [], self.joint_deg()
        for q in pts:
            if max(abs(q[j] - last[j]) for j in range(4)) >= self.step:
                wps.append(q)
                last = q
        if pts and (not wps or wps[-1] != pts[-1]):
            wps.append(pts[-1])
        # Quitar waypoints que no cambian nada respecto a la posicion actual
        actual = self.joint_deg()
        if len(wps) == 1 and all(abs(wps[0][j] - actual[j]) < 0.05 for j in range(4)):
            return []
        return wps

    def _check_cancel_fail(self, gh, stop):
        """stop=True significa que la NXP ya recibio SYNC4 (motor en movimiento)."""
        if gh.is_cancel_requested:
            if not stop:
                raise Cancelado(False)
            if self.stop_on_cancel and not self.ev_completado.is_set():
                raise Cancelado(True)
            if not self.cancel_diferido:
                self.cancel_diferido = True
                self.get_logger().warn('MoveIt cancelo: se termina el tramo actual SIN STOP '
                                       '(la NXP supervisa la llegada); no se envian mas tramos.')
        if self.nxp_fail:
            raise Falla(f'NXP respondio: {self.nxp_fail}', stop)

    def _ejecutar_waypoint(self, gh, k, n, q):
        objetivos = [round(self.signs[j] * q[j], 2) for j in range(4)]
        cmd = 'SYNC4=' + ','.join(f'{v:.2f}' for v in objetivos)

        # 1) Esperar NXP lista
        self.fase = 'ESPERA_LISTO'
        t0 = time.monotonic()
        while True:
            self._check_cancel_fail(gh, stop=False)
            ok, razon = self.listo()
            if ok:
                break
            if time.monotonic() - t0 > self.ready_timeout:
                raise Falla(f'NXP no lista: {razon}', stop=False)
            time.sleep(0.05)

        inicial = self.motor_pos()
        for i in range(4):
            if abs(objetivos[i] - inicial[i]) > self.max_step[i] + 0.01:
                raise Falla(f'{MOTORES[i]} supera {self.max_step[i]:.0f} deg por paso '
                            '(parametro max_step_deg)', stop=False)

        self.get_logger().info(f'[{k + 1}/{n}] {cmd}')
        if self.dry_run:
            time.sleep(0.3)
            return

        # 1b) Velocidad de sincronizacion: VEL=x -> VEL OK
        self.nxp_fail = None
        self.ev_vel.clear()
        self.fase = 'ESPERA_ACK'          # sin STATUS mientras se espera la respuesta
        vel = self.sync_rpm
        self.send(f'VEL={vel:.2f}')
        t0 = time.monotonic()
        while not self.ev_vel.is_set():
            self._check_cancel_fail(gh, stop=False)
            if time.monotonic() - t0 > VEL_TIMEOUT_S:
                raise Falla('VEL no confirmada (firmware sin comando VEL?)', stop=False)
            time.sleep(0.02)
        self.get_logger().info(f'Velocidad de sincronizacion {vel:.2f} rpm')

        # 2) ACK -> ACK OK
        self.nxp_fail = None
        self.ev_ack.clear()
        self.fase = 'ESPERA_ACK'
        self.send('ACK')
        t0 = time.monotonic()
        while not self.ev_ack.is_set():
            self._check_cancel_fail(gh, stop=False)
            if time.monotonic() - t0 > ACK_TIMEOUT_S:
                raise Falla('ACK no confirmado', stop=False)
            time.sleep(0.02)
        ok, razon = self.listo()
        if not ok:
            raise Falla(f'ACK OK pero {razon}', stop=False)

        # 3) Posiciones no cambiaron
        ahora_pos = self.motor_pos()
        if any(abs(ahora_pos[i] - inicial[i]) > 0.5 for i in range(4)):
            raise Falla('Posiciones cambiaron antes de SYNC4', stop=False)

        # 4) SYNC4 -> ACEPTADO SYNC4
        self.ev_aceptado.clear()
        self.ev_completado.clear()
        self.fase = 'ESPERA_ACEPTACION'
        self.send(cmd)
        t0 = time.monotonic()
        while not self.ev_aceptado.is_set():
            self._check_cancel_fail(gh, stop=True)
            if time.monotonic() - t0 > ACEPTACION_TIMEOUT_S:
                raise Falla('SYNC4 sin aceptacion confirmada', stop=True)
            time.sleep(0.02)

        # 5) MOVIENDO -> SYNC4 COMPLETADO + 2 STATUS en objetivo
        self.fase = 'MOVIENDO'
        t0 = time.monotonic()
        last_seq = self.frame_seq
        confirmaciones = 0
        while True:
            self._check_cancel_fail(gh, stop=True)
            ahora = time.monotonic()
            if ahora - t0 > MAX_DURACION_S:
                raise Falla('SYNC4 excedio tiempo maximo', stop=True)
            if ahora - self.status_reciente > 5.0:
                raise Falla('Telemetria STATUS perdida', stop=True)
            if ahora - self.can_reciente > 5.0:
                raise Falla('Lecturas CAN perdidas', stop=True)
            if self.frame_seq != last_seq:
                last_seq = self.frame_seq
                with self.lock:
                    est = dict(self.estados)
                    sy = dict(self.sync)
                for m in MOTORES:
                    e = est[m]
                    if e.get('ERR', 1) != 0 or e.get('REF') != 1 or e.get('FCAN', 1) != 0:
                        raise Falla(f'Fallo CAN/REF en {m}: {e}', stop=True)
                if sy.get('BLOQ', 1) != 0 or sy.get('RECOV', 1) != 0:
                    raise Falla(f'NXP bloqueada durante SYNC4: {sy}', stop=True)

                pos = [est[m]['POS100'] / 100.0 for m in MOTORES]
                fb = FollowJointTrajectory.Feedback()
                fb.header.stamp = self.get_clock().now().to_msg()
                fb.joint_names = self.joint_names
                fb.desired.positions = [math.radians(v) for v in q]
                fb.actual.positions = [math.radians(self.signs[j] * pos[j]) for j in range(4)]
                fb.error.positions = [fb.desired.positions[j] - fb.actual.positions[j]
                                      for j in range(4)]
                gh.publish_feedback(fb)
                self.get_logger().info('Encoder: ' + ', '.join(
                    f'{m}={pos[i]:.2f}/{objetivos[i]:.2f}' for i, m in enumerate(MOTORES)))

                if self.ev_completado.is_set():
                    llego = all(
                        est[m].get('EST') == 2 and
                        abs(pos[i] - objetivos[i]) <= TOL_POS_DEG and
                        abs(est[m].get('OBJ100', 9999999) / 100.0 - objetivos[i]) <= TOL_OBJ_DEG and
                        abs(est[m].get('RPM100', 999999)) <= TOL_RPM100
                        for i, m in enumerate(MOTORES))
                    confirmaciones = confirmaciones + 1 if llego else 0
                    if confirmaciones >= 2:
                        break
            time.sleep(0.03)

        self.ultimo_fin = time.monotonic()
        self.frames_listos = 0
        self.get_logger().info(f'[{k + 1}/{n}] SYNC4 COMPLETADO Y VERIFICADO EN LOS 4 ENCODERS')

    def execute_cb(self, gh):
        R = FollowJointTrajectory.Result
        result = R()
        self.cancel_diferido = False
        try:
            wps = self._waypoints(gh.request.trajectory)
            self.get_logger().info(f'Ejecutando {len(wps)} waypoints.')
            for k, q in enumerate(wps):
                if self.cancel_diferido or gh.is_cancel_requested:
                    raise Cancelado(False)
                self._ejecutar_waypoint(gh, k, len(wps), q)
            if self.cancel_diferido:
                raise Cancelado(False)
            self.fase = 'LISTO'
            gh.succeed()
            result.error_code = R.SUCCESSFUL
            self.get_logger().info('Trayectoria completada.')
            return result
        except Cancelado as c:
            if c.stop:
                self.send('STOP')
                self.fase = 'FALLO'
                self.get_logger().warn('Cancelado durante movimiento -> STOP enviado. '
                                       'Desbloquea con /cobot/nxp_recover')
            else:
                self.fase = 'LISTO'
                self.ultimo_fin = time.monotonic()
                self.frames_listos = 0
                self.get_logger().warn('Cancelado sin STOP (antes de mover o con '
                                       'SYNC4 ya COMPLETADO).')
            gh.canceled()
            return result
        except Falla as f:
            if f.stop:
                self.send('STOP')
                self.fase = 'FALLO'
                self.get_logger().error(f'ABORTADO: {f} -> STOP enviado. '
                                        'Desbloquea con: ros2 service call '
                                        '/cobot/nxp_recover std_srvs/srv/Trigger')
            else:
                self.fase = 'LISTO'
                self.get_logger().error(f'ABORTADO (sin movimiento, sin STOP): {f}')
            result.error_code = R.PATH_TOLERANCE_VIOLATED
            result.error_string = str(f)
            gh.abort()
            return result
        except Exception as e:
            self.send('STOP')
            self.fase = 'FALLO'
            self.get_logger().error(f'ABORTADO por excepcion: {e!r} -> STOP enviado')
            result.error_code = R.PATH_TOLERANCE_VIOLATED
            result.error_string = repr(e)
            gh.abort()
            return result
        finally:
            self.nxp_fail = None
            if self.fase in FASES_ACTIVAS:
                self.fase = 'LISTO'

    def shutdown(self):
        if self.fase in ('ESPERA_ACEPTACION', 'MOVIENDO'):
            self.send('STOP')
        self.running = False
        time.sleep(0.2)
        try:
            self.ser.close()
        except Exception:
            pass


def main():
    rclpy.init()
    node = MomaMoveItBridge()
    ex = MultiThreadedExecutor(num_threads=4)
    ex.add_node(node)
    try:
        ex.spin()
    except KeyboardInterrupt:
        pass
    finally:
        node.shutdown()
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
