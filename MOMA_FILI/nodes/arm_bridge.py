#!/usr/bin/env python3
"""Puente Tlaloc V5: MoveIt 2 (FollowJointTrajectory) -> NXP S32K344 (protocolo TRJ).

Manda TODA la trayectoria de MoveIt de una vez (TRJ_BEGIN, TRJ_PT..., TRJ_ARM,
TRJ_START). La NXP la interpola (Hermite) y ajusta la velocidad C1 de los 4
motores cada ~30-60 ms: el brazo se mueve continuo y solo se detiene al final.

Antes de mover, el puente:
  1. Alarga el tiempo si hace falta (mismo camino): velocidad <= trj_vel_deg_s y
     error de seguimiento PREDICHO <= trj_err_max_deg (simula el lazo C1 de la NXP
     con un motor realista).
  2. Revisa la curva que de verdad seguira la NXP contra la escena de MoveIt
     (/check_state_validity, cada <= 1 grado).

Durante el movimiento NO pide STATUS (ocupa ~75 ms la UART de la NXP y frenaba el
control): las posiciones llegan en cada heartbeat (TRJ_HB_OK P100=...).

Al terminar:
  trj_latch_final=false (defecto)  queda LISTO para la siguiente trayectoria.
  trj_latch_final=true             STOP + ./cobot.sh recover despues de cada una.
Cualquier falla, cancelacion o paro SIEMPRE deja la NXP bloqueada (recover manual).

Hereda de arm_bridge_base.py (puente V2 probado, sin cambios):
telemetria STATUS, /joint_states, /cobot/stop y /cobot/nxp_recover.

Gripper (servo + sensor de fuerza en la misma NXP), servicios std_srvs/Trigger:
  /gripper/abrir    abre y espera "GRIP ABIERTO"
  /gripper/cerrar   cierra hasta sentir la pieza: success=True solo si la agarro
  /gripper/estado   estado, posicion y fuerza
En SIM el gripper tampoco se mueve (el puente contesta como si lo hubiera hecho).

Modo SIM por defecto (la NXP simula, no hay CAN de movimiento).
Firmware requerido: Tlaloc V3.1 (se verifica con VERSION al arrancar).
"""

import bisect
import collections
import math
import re
import threading
import time

import rclpy
from rclpy.action import GoalResponse
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from control_msgs.action import FollowJointTrajectory
from moveit_msgs.srv import GetStateValidity
from std_srvs.srv import Trigger

from arm_bridge_base import MomaMoveItBridge, FASES_ACTIVAS

MOTORES = ('M1', 'M2', 'M3', 'M4')

# ---------------- Firmware Tlaloc V3.1 (no cambiar sin cambiar el firmware) ----------------
FIRMWARE_VERSION = '3.1'
FIRMWARE_LO = (-200.0, -107.41, -157.24, -126.565)   # s_trajROSLo [deg de motor]
FIRMWARE_HI = (200.0, 105.65, 152.10, 125.0)         # s_trajROSHi
GUARDADO = (0.0, -107.41, 152.47, -126.565)          # .home de cada motor
MAX_PUNTOS = 64            # TRAJ_MAX_POINTS
MAX_MS = 60000             # TRAJ_MAX_DURATION_MS
MIN_INTERVALO_MS = 150     # TRAJ_MIN_SEGMENT_MS
NXP_PERIODO_S = 0.06       # C1 cada >= 30 ms; con el lazo de lectura 30-60 ms (peor caso)
NXP_KP = 3.0               # TRAJ_KP_PER_S
NXP_VMAX_RPM = 4.0         # TRAJ_SPEED_LIMIT_RPM (24 deg/s)
NXP_ACEL_RPM_S = 3.0       # TRAJ_ACCEL_LIMIT_RPM_S (18 deg/s^2)
NXP_SETTLE_S = 2.5         # TRAJ_END_SETTLE_MS
NXP_FIN_DEG = 0.8          # TRAJ_FINISH_ERR_DEG
NXP_FIN_RPM = 0.8          # TRAJ_FINISH_RPM

# ---------------- Puente ----------------
START_TOL_DEG = 0.70       # inicio vs encoders (firmware: 0.75)
END_TOL_DEG = 0.80         # llegada confirmada con los encoders
END_RPM100 = 80
VEL_TOPE = 20.0            # tope del parametro trj_vel_deg_s (NXP: 24 deg/s)
VEL_CURVA_MAX = 22.0       # la curva Hermite no puede pasar de esto (NXP rechaza > 23.5)
ERR_TOPE = 2.0             # tope del parametro trj_err_max_deg (la NXP para en 2.5)
RESAMPLE_S = 0.20          # separacion de puntos TRJ (si no caben en 64: T/63)
MAX_DESVIACION_DEG = 0.25  # curva de la NXP vs plan de MoveIt
PASO_COLISION_DEG = 1.0    # revisar colision cada <= 1 grado
HB_S = 0.20                # heartbeat = posiciones para RViz (watchdog de la NXP: 1.2 s)
HB_SILENCIO_S = 1.5        # sin TRJ_HB_OK durante el movimiento -> falla
LECTURA_ATRASO_S = 0.03    # antiguedad media de la posicion en TRJ_HB_OK (medio ciclo)
NXP_SILENCIO_S = 6.0       # aviso si la NXP no contesta al arrancar
GRIP_ABRIR_S = 4.0         # abrir completo tarda ~0.7 s
GRIP_CERRAR_S = 8.0        # cerrar hasta el tope tarda ~3.4 s
GRIP_SIM_S = 1.0           # en SIM: tiempo "simulado" de abrir/cerrar

# Motor real (medido 2026-11-23): la velocidad sigue al comando C1 con 1er orden
# TAU y un retraso fijo. Ajustado al atraso de M2.
MOTOR_TAU_S = 0.30
MOTOR_RETRASO_S = 0.10
SIM_PASO_S = 0.01

RE_HB = re.compile(r'^TRJ_HB_OK P100=(-?\d+),(-?\d+),(-?\d+),(-?\d+)$')
RE_STATS = re.compile(r'^TRJ_STATS MS=(\d+) TICKS=(\d+) TICKMAX=(\d+) C1=(\d+) C1MAX=(\d+)$')

# Causas de STOP LATCH del firmware -> texto
CAUSAS = {99: 'STOP pedido', 200: 'paro fisico (boton PTA17)', 220: 'TRJ cancelada',
          226: 'cambio a SIM durante REAL', 230: 'sin heartbeat del puente (>1.2 s)',
          249: 'no llego al punto final a tiempo'}
for _j, _m in enumerate(MOTORES):
    CAUSAS[231 + _j] = f'{_m} no siguio la referencia (>2.5 deg, CAN o limite)'
    CAUSAS[240 + _j] = f'{_m} no confirmo la velocidad C1 por CAN'
    CAUSAS[245 + _j] = f'{_m} no confirmo el alto final por CAN'
    CAUSAS[71 + _j] = f'{_m} timeout de movimiento'
    CAUSAS[81 + _j] = f'{_m} perdio comunicacion CAN'

RE_CAUSA = re.compile(r'CAUSE=(\d+)\s+ACKMASK=(\d+)')


def causa_texto(c):
    return CAUSAS.get(c, f'causa {c}')


class ErrorPuente(Exception):
    def __init__(self, texto, pista=None):
        super().__init__(texto)
        self.pista = pista


class Cancelacion(Exception):
    pass


# ======================= Curvas (identicas a la NXP) =======================
def interpolar_linear(datos, t):
    """Plan de MoveIt, lineal entre sus puntos. datos = [(t, [q1..q4]), ...]."""
    if t <= datos[0][0]:
        return list(datos[0][1])
    if t >= datos[-1][0]:
        return list(datos[-1][1])
    lo, hi = 0, len(datos) - 1
    while hi - lo > 1:
        k = (lo + hi) // 2
        if datos[k][0] <= t:
            lo = k
        else:
            hi = k
    t0, a = datos[lo]
    t1, b = datos[hi]
    u = (t - t0) / (t1 - t0)
    return [a[j] + (b[j] - a[j]) * u for j in range(4)]


def slope_hermite(datos, i, j):
    """Igual que TrajSlope() del firmware."""
    if i == 0 or i == len(datos) - 1:
        return 0.0
    t0, q0 = datos[i-1]
    t1, q1 = datos[i]
    t2, q2 = datos[i+1]
    a = (q1[j] - q0[j]) / (t1 - t0)
    b = (q2[j] - q1[j]) / (t2 - t1)
    if a * b <= 0:
        return 0.0
    return math.copysign(min(abs(a), abs(b)), a)


def interpolar_hermite(datos, i, u):
    """Igual que TrajSample() del firmware: tramo i, u en [0, 1]."""
    t0, q0 = datos[i]
    t1, q1 = datos[i+1]
    dt = t1 - t0
    h00 = 2*u**3 - 3*u**2 + 1
    h10 = u**3 - 2*u**2 + u
    h01 = -2*u**3 + 3*u**2
    h11 = u**3 - u**2
    return [h00*q0[j] + h10*dt*slope_hermite(datos, i, j)
            + h01*q1[j] + h11*dt*slope_hermite(datos, i+1, j)
            for j in range(4)]


def curva_nxp(puntos, t):
    """Posicion de la curva Hermite de la NXP en el instante t (s). puntos = [(s, q)]."""
    if t <= puntos[0][0]:
        return list(puntos[0][1])
    if t >= puntos[-1][0]:
        return list(puntos[-1][1])
    i = max(0, min(len(puntos) - 2, bisect.bisect_right([p[0] for p in puntos], t) - 1))
    u = (t - puntos[i][0]) / (puntos[i+1][0] - puntos[i][0])
    return interpolar_hermite(puntos, i, u)


class TlalocBridgeV5(MomaMoveItBridge):
    def __init__(self):
        # Lo que usa _procesar() debe existir antes: el lector serial arranca en la base.
        self.trj_cond = threading.Condition()
        self.trj_lines = collections.deque(maxlen=512)
        self.trj_fault = None
        self.trj_in_progress = False
        self.trj_real_running = False
        self.trj_execution_lock = threading.Lock()
        self._stop_propio = False
        self._nxp_anunciada = False
        self.fw_version = None       # 'VERSION TLALOC x.y' o el aviso de arranque
        self.hb_reciente = 0.0       # ultimo TRJ_HB_OK con posiciones
        self.trj_stats = None        # TRJ_STATS de la ultima trayectoria
        self.trj_ref = None          # curva en curso [(s, q)] para medir el error real
        self.trj_t0 = 0.0
        self.trj_err_real = 0.0
        self.trj_err_pred = 0.0
        self.grip_cond = threading.Condition()
        self.grip_lines = collections.deque(maxlen=64)
        self.grip_lock = threading.Lock()   # una orden de gripper a la vez
        self._grip_anunciado = False
        super().__init__()

        p = self.declare_parameter
        p('trj_real', False)
        p('trj_vel_deg_s', 18.0)
        p('trj_err_max_deg', 1.2)
        p('trj_latch_final', False)
        p('trj_check_colision', True)
        p('planning_group', 'brazo')
        g = lambda n: self.get_parameter(n).value
        self.real = bool(g('trj_real'))
        self.vel = float(g('trj_vel_deg_s'))
        self.err_max = float(g('trj_err_max_deg'))
        self.latch_final = bool(g('trj_latch_final'))
        self.check_colision = bool(g('trj_check_colision'))
        self.planning_group = str(g('planning_group'))
        if not 0.5 <= self.vel <= VEL_TOPE:
            raise RuntimeError(f'trj_vel_deg_s debe estar entre 0.5 y {VEL_TOPE}')
        if not 0.2 <= self.err_max <= ERR_TOPE:
            raise RuntimeError(f'trj_err_max_deg debe estar entre 0.2 y {ERR_TOPE}')
        if self.auto_recover:
            raise RuntimeError('El puente V5 requiere auto_recover_estop:=false')

        self.cli_validez = self.create_client(
            GetStateValidity, '/check_state_validity',
            callback_group=ReentrantCallbackGroup())
        self._timer_silencio = self.create_timer(NXP_SILENCIO_S, self._vigilar_nxp)
        cb = ReentrantCallbackGroup()
        for accion in ('abrir', 'cerrar', 'estado'):
            self.create_service(Trigger, f'/gripper/{accion}',
                                lambda req, resp, a=accion: self._srv_gripper(a, resp),
                                callback_group=cb)

        modo = 'REAL (mueve motores)' if self.real else 'SIM (la NXP simula, no se mueve)'
        self._info(f'Puente V5 listo | modo {modo} | {self.get_parameter("port").value} | '
                   f'{self.vel:.0f} deg/s | colision {"SI" if self.check_colision else "NO"} | '
                   + ('bloqueo despues de cada trayectoria' if self.latch_final
                      else 'trayectorias seguidas'))
        if not self.check_colision:
            self._warn('Revision de colisiones DESACTIVADA: solo para pruebas sin obstaculos')
        self.send('VERSION')

    # ======================= Mensajes =======================
    def _info(self, texto):
        self.get_logger().info(texto)

    def _warn(self, texto):
        self.get_logger().warn(texto)

    def _error(self, texto):
        self.get_logger().error(texto)

    def _anunciar_nxp(self):
        """Primer STATUS completo: posiciones y si la NXP esta lista."""
        self._nxp_anunciada = True
        with self.lock:
            sy = dict(self.sync)
        pos = self.motor_pos()
        txt = '  '.join(f'{m} {p:+.2f}' for m, p in zip(MOTORES, pos))
        en_guardado = all(abs(p - h) <= 0.6 for p, h in zip(pos, GUARDADO))
        if sy.get('ESTOP'):
            estado = 'PARO FISICO activo -> soltar boton y ./cobot.sh recover'
        elif sy.get('RECOV') or sy.get('BLOQ'):
            estado = f'bloqueada ({causa_texto(sy.get("WHY", 0))}) -> ./cobot.sh recover'
        else:
            estado = 'lista'
        self._info(f'NXP conectada | {txt} | ' + ('GUARDADO | ' if en_guardado else '') + estado)
        if not en_guardado:
            self._warn('El brazo NO esta en GUARDADO. Normal si ya se movio en esta sesion; '
                       'si acabas de reiniciar la NXP, sus referencias estan mal: '
                       'pon el brazo en GUARDADO y reiniciala.')
        if self.fw_version is None:
            self.send('VERSION')

    def _firmware_ok(self):
        return self.fw_version == FIRMWARE_VERSION

    def _aviso_firmware(self):
        if self.fw_version is None:
            self._error(f'La NXP no dijo su version: graba Tlaloc V{FIRMWARE_VERSION} '
                        '(proyecto Tlaloc_Cobot en S32DS). No se aceptaran trayectorias.')
        elif not self._firmware_ok():
            self._error(f'La NXP tiene Tlaloc V{self.fw_version} y este puente necesita '
                        f'V{FIRMWARE_VERSION}. No se aceptaran trayectorias.')

    def _vigilar_nxp(self):
        self._timer_silencio.cancel()
        if not self._nxp_anunciada:
            self._error('La NXP no contesta STATUS. Revisa el USB y reinicia la NXP '
                        '(con el brazo en GUARDADO).')
        elif not self._firmware_ok():
            self._aviso_firmware()

    # ======================= Serial =======================
    def send(self, cmd):
        """Igual que la base, pero sin imprimir cada comando (van al log en DEBUG)."""
        with self.wlock:
            try:
                self.ser.write((cmd + '\n').encode('ascii'))
                self.ser.flush()
            except Exception as e:
                self._error(f'Error escribiendo "{cmd}" en la UART: {e}')
                return False
        self.get_logger().debug(f'UART TX: {cmd}')
        return True

    def _posiciones_hb(self, linea):
        """TRJ_HB_OK P100=a,b,c,d -> posiciones para /joint_states y el feedback."""
        m = RE_HB.match(linea)
        if not m:
            return
        ahora = time.monotonic()
        pos = [int(v) / 100.0 for v in m.groups()]
        with self.lock:
            if len(self.estados) == 4:
                for motor, valor in zip(MOTORES, m.groups()):
                    self.estados[motor] = dict(self.estados[motor], POS100=int(valor))
                self.status_reciente = ahora
        self.hb_reciente = ahora
        # Error de seguimiento REAL (solo REAL): encoder vs la curva que sigue la NXP.
        # La lectura tiene hasta un ciclo del lazo de antiguedad (~30 ms).
        ref = self.trj_ref
        if ref and self.real:
            q = curva_nxp(ref, ahora - self.trj_t0 - LECTURA_ATRASO_S)
            self.trj_err_real = max(self.trj_err_real,
                                    max(abs(q[j] - pos[j]) for j in range(4)))

    def _procesar(self, linea):
        # --- Version del firmware ---
        if linea.startswith('VERSION TLALOC '):
            nueva = linea.split()[-1]
            if nueva != self.fw_version:
                self.fw_version = nueva
                if self._firmware_ok():
                    self._info(f'Firmware de la NXP: Tlaloc V{nueva}')
                    self.send('GRIP_ESTADO')
                else:
                    self._aviso_firmware()
            return

        # --- Gripper: lo consumen los servicios /gripper/*; los eventos se muestran ---
        if linea.startswith('GRIP'):
            self._gripper_linea(linea)
            return

        # --- Protocolo TRJ: lo consume execute_cb, sin imprimir ---
        if linea.startswith('TRJ_HB_OK'):
            self._posiciones_hb(linea)
            return
        if linea == 'ERR TRJ_HB IDLE':
            return   # un HB cruzo con el final de la trayectoria: normal
        if linea.startswith('TRJ_STATS '):
            self.trj_stats = linea
            return
        if linea.startswith(('TRJ_', 'ERR TRJ', 'CLK_STATUS')):
            with self.trj_cond:
                self.trj_lines.append(linea)
                if linea.startswith('ERR ') and self.trj_in_progress and self.trj_fault is None:
                    self.trj_fault = linea
                self.trj_cond.notify_all()
            return

        # --- Paro enclavado ---
        if linea.startswith('STOP LATCH'):
            self.lineas_recientes.append(linea)
            m = RE_CAUSA.search(linea)
            causa, mask = (int(m.group(1)), int(m.group(2))) if m else (0, 0)
            if self.fase in FASES_ACTIVAS:
                self.nxp_fail = linea
            if self.trj_in_progress:
                with self.trj_cond:
                    if self.trj_fault is None:
                        self.trj_fault = causa_texto(causa)
                    self.trj_cond.notify_all()
            if mask != 15:
                self._error(f'PARO SIN CONFIRMAR: solo {bin(mask).count("1")}/4 motores '
                            'respondieron. Usa el paro fisico y revisa el CAN.')
            elif not (causa == 99 and self._stop_propio):
                self._warn(f'NXP en paro: {causa_texto(causa)}. Motores frenados (4/4).')
            self._stop_propio = False
            return
        if linea.startswith(('STOP SOLICITADO', 'RECOVCHK', 'CLOCK DWT', 'LISTO:')):
            self.lineas_recientes.append(linea)
            return

        # --- RECOVER (los eventos los espera la base) ---
        if linea.startswith('RECOVER OK'):
            self.lineas_recientes.append(linea)
            self.ev_recover_ok.set()
            if self.fase != 'RECUPERANDO':
                # RECOVER que no pidio el puente: boton fisico PTB20 (Tlaloc V7).
                # La NXP ya se desbloqueo; el puente tambien queda listo.
                if self.fase not in FASES_ACTIVAS:
                    self.fase = 'LISTO'
                self.nxp_fail = None
                self.frames_listos = 0
                self.ultimo_fin = time.monotonic()
                self._info('NXP desbloqueada con el boton RECOVER: lista para la siguiente '
                           'trayectoria.')
            return
        if linea.startswith('ERR RECOVER'):
            self.lineas_recientes.append(linea)
            self.ev_recover_err.set()
            if self.fase != 'RECUPERANDO':
                self._error(f'Boton RECOVER: la NXP NO se desbloqueo ({linea[4:]}). '
                            'Espera a que el brazo este quieto y vuelve a apretar.')
            return

        # --- Reinicio de la NXP en plena sesion ---
        if linea.startswith('TLALOC V'):
            self.lineas_recientes.append(linea)
            self._nxp_anunciada = False
            self.fw_version = linea.split(':')[0].split('V')[-1].strip()
            if not self._firmware_ok():
                self._aviso_firmware()
            self._grip_anunciado = False
            self._warn('La NXP se acaba de REINICIAR: tomo la posicion actual del brazo como '
                       'GUARDADO. Si el brazo no estaba en GUARDADO, no lo muevas: ponlo en '
                       'GUARDADO y reinicia la NXP otra vez.')
            return

        # --- Paro fisico ---
        if linea.startswith('ALERTA PARO DE EMERGENCIA'):
            self.lineas_recientes.append(linea)
            self.estop_gen += 1
            if self.fase in FASES_ACTIVAS:
                self.nxp_fail = linea
            if self.trj_in_progress:
                with self.trj_cond:
                    self.trj_fault = 'paro fisico presionado'
                    self.trj_cond.notify_all()
            self._warn('PARO FISICO presionado: motores frenados. '
                       'Suelta el boton y ./cobot.sh recover')
            return
        if linea.startswith('PARO LIBERADO'):
            self.lineas_recientes.append(linea)
            self.estop_gen += 1
            self._info('Boton de paro liberado -> ./cobot.sh recover para seguir')
            return

        # --- Otras fallas durante TRJ ---
        if linea.startswith(('ALERTA', 'ERR ')) and self.trj_in_progress:
            with self.trj_cond:
                if self.trj_fault is None:
                    self.trj_fault = linea
                self.trj_cond.notify_all()

        # --- Telemetria y todo lo demas: la base (STAT/SYNC, /joint_states, eventos) ---
        super()._procesar(linea)
        if linea.startswith('SYNC ') and not self._nxp_anunciada and self.telemetry_ok():
            self._anunciar_nxp()

    # ======================= Gripper =======================
    def _gripper_linea(self, linea):
        with self.grip_cond:
            self.grip_lines.append(linea)
            self.grip_cond.notify_all()
        # 'GRIP_X datos' (respuestas) o 'GRIP EVENTO datos' (eventos): resto = datos
        n = 2 if linea.startswith('GRIP ') else 1
        partes = linea.split(' ', n)
        resto = partes[n] if len(partes) > n else ''
        if linea.startswith('GRIP_ESTADO') and not self._grip_anunciado:
            self._grip_anunciado = True
            self._info(f'Gripper conectado | {resto}')
        elif linea.startswith('GRIP LISTO'):
            self._grip_anunciado = True
            self._info(f'Gripper conectado | ABIERTO {resto}')
        elif linea.startswith('GRIP AGARRADO'):
            self._info(f'Gripper: pieza agarrada ({resto})')
        elif linea.startswith('GRIP ABIERTO'):
            self._info('Gripper abierto')
        elif linea.startswith('GRIP SIN_PIEZA'):
            self._warn('Gripper: cerro hasta el tope sin sentir ninguna pieza')
        elif linea.startswith('GRIP PIEZA_PERDIDA'):
            self._warn(f'Gripper: se SOLTO la pieza ({resto})')
        elif linea.startswith('GRIP REAPRETANDO'):
            self._info(f'Gripper: la pieza se aflojo, re-apretando ({resto})')
        elif linea.startswith('GRIP REAPRIETE_AL_LIMITE'):
            self._warn(f'Gripper: re-apreto todo lo permitido y no recupero la fuerza ({resto})')
        elif linea.startswith('GRIP DETENIDO'):
            self._warn(f'Gripper detenido: {resto}')
        elif linea.startswith('GRIP_ERR'):
            self._error(f'Gripper: {resto}')
        else:
            self.get_logger().debug(f'NXP: {linea}')

    def _gripper_orden(self, orden, finales, espera_s):
        """Manda una orden GRIP_ y devuelve la primera respuesta que empiece con 'finales'."""
        with self.grip_cond:
            self.grip_lines.clear()
        if not self.send(orden):
            raise ErrorPuente('no se pudo escribir en la UART')
        fin = time.monotonic() + espera_s
        with self.grip_cond:
            while True:
                while self.grip_lines:
                    linea = self.grip_lines.popleft()
                    if linea.startswith(('GRIP_ERR', 'GRIP DETENIDO')):
                        raise ErrorPuente(linea.split(' ', 1)[-1])
                    if linea.startswith(finales):
                        return linea
                restante = fin - time.monotonic()
                if restante <= 0:
                    raise ErrorPuente(f'el gripper no contesto en {espera_s:.0f} s')
                self.grip_cond.wait(min(restante, 0.2))

    def _gripper(self, accion):
        """accion: abrir | cerrar | estado. Devuelve (ok, mensaje)."""
        if not self._firmware_ok():
            return False, f'la NXP no tiene Tlaloc V{FIRMWARE_VERSION} (no hay gripper)'
        if not self.grip_lock.acquire(timeout=GRIP_CERRAR_S):
            return False, 'otra orden del gripper sigue en curso'
        try:
            if accion == 'estado':
                return True, self._gripper_orden('GRIP_ESTADO', ('GRIP_ESTADO',), 2.0)
            if not self.real:
                time.sleep(GRIP_SIM_S)
                texto = f'SIM: gripper {"abierto" if accion == "abrir" else "cerrado"} (no se movio)'
                self._info(texto)
                return True, texto
            if accion == 'abrir':
                self._gripper_orden('GRIP_ABRIR', ('GRIP ABIERTO',), GRIP_ABRIR_S)
                return True, 'abierto'
            linea = self._gripper_orden('GRIP_CERRAR', ('GRIP AGARRADO', 'GRIP SIN_PIEZA'),
                                        GRIP_CERRAR_S)
            if linea.startswith('GRIP AGARRADO'):
                return True, 'pieza agarrada (' + linea.split(' ', 2)[-1] + ')'
            return False, 'cerro hasta el tope sin sentir ninguna pieza'
        except ErrorPuente as e:
            return False, str(e)
        finally:
            self.grip_lock.release()

    def _srv_gripper(self, accion, resp):
        resp.success, resp.message = self._gripper(accion)
        return resp

    def _solicitar_status(self):
        # Reposo: como la base (cada 0.9 s). Cargando puntos o moviendo: nada
        # (STATUS ocupa ~75 ms la UART de la NXP; las posiciones llegan en el heartbeat).
        if self.fase in ('TRJ_CARGANDO', 'TRJ_EJECUTANDO'):
            return
        return super()._solicitar_status()

    def goal_cb(self, req):
        if not self._firmware_ok():
            self._aviso_firmware()
            return GoalResponse.REJECT
        if self.trj_in_progress or self.fase.startswith('TRJ_'):
            self._error('Rechazada: ya hay una trayectoria en curso.')
            return GoalResponse.REJECT
        return super().goal_cb(req)

    def _recuperar(self, espera_s):
        if self.trj_in_progress:
            return False, 'No hacer RECOVER mientras TRJ se ejecuta'
        self._info('Desbloqueando la NXP (RECOVER)...')
        ok, msg = super()._recuperar(espera_s)
        if ok:
            self._info('NXP desbloqueada: lista para la siguiente trayectoria.')
        else:
            self._error('La NXP sigue bloqueada. Revisa que el brazo este quieto y repite '
                        './cobot.sh recover')
        return ok, msg

    def _tx_esperar(self, orden, prefijo, segundos=8.0):
        """Manda una orden TRJ y espera su respuesta; ERR -> excepcion."""
        nombre = orden.split('=')[0]
        with self.trj_cond:
            self.trj_lines.clear()
            if not self.send(orden):
                raise ErrorPuente(f'no se pudo enviar {nombre}')
            fin = time.monotonic() + segundos
            while True:
                while self.trj_lines:
                    linea = self.trj_lines.popleft()
                    if linea.startswith('ERR '):
                        raise ErrorPuente(f'la NXP rechazo {nombre}: {linea}')
                    if linea.startswith(prefijo):
                        return linea
                restante = fin - time.monotonic()
                if restante <= 0:
                    raise ErrorPuente(f'la NXP no respondio a {nombre}')
                self.trj_cond.wait(min(restante, 0.2))

    def _detener_si_real(self):
        """REAL: STOP con enclavamiento y verificar ACKMASK=15. SIM: TRJ_ABORT."""
        if not self.trj_real_running:
            self.send('TRJ_ABORT')
            return True
        self._stop_propio = True
        if not self.send('STOP'):
            self._error('NO SE PUDO ENVIAR STOP: usa el paro fisico')
            return False
        limite = time.monotonic() + 8.0
        while time.monotonic() < limite:
            with self.lock:
                sy = dict(self.sync)
            if sy.get('RECOV') == 1 and sy.get('STOPMASK') == 15:
                return True
            time.sleep(0.1)
        self._error('STOP no confirmado por los 4 motores: revisa fisicamente')
        return False

    # ======================= Preparacion de la trayectoria =======================
    def _leer_meta(self, goal):
        """Puntos de MoveIt en grados de MOTOR: [(t, [q1..q4]), ...]."""
        nombres = list(goal.trajectory.joint_names)
        indices = [nombres.index(n) for n in self.joint_names]
        original = []
        for pt in goal.trajectory.points:
            t = pt.time_from_start.sec + pt.time_from_start.nanosec / 1e9
            if not math.isfinite(t) or t < 0:
                raise ErrorPuente('MoveIt mando un tiempo invalido')
            if len(pt.positions) < len(nombres):
                raise ErrorPuente('MoveIt mando un punto incompleto')
            q = [math.degrees(pt.positions[indices[j]]) * self.signs[j] for j in range(4)]
            for j, ang in enumerate(q):
                if not math.isfinite(ang):
                    raise ErrorPuente(f'{MOTORES[j]} valor no finito')
                if ang < FIRMWARE_LO[j] - 0.02 or ang > FIRMWARE_HI[j] + 0.02:
                    raise ErrorPuente(f'{MOTORES[j]}={ang:.2f} deg fuera del rango de la NXP')
                q[j] = min(max(ang, FIRMWARE_LO[j]), FIRMWARE_HI[j])
            if original and t <= original[-1][0] + 1e-6:
                original[-1] = (original[-1][0], q)   # mismo instante: vale el ultimo
                continue
            original.append((t, q))
        return original

    @staticmethod
    def _vel_pico(datos, paso=0.05):
        """Velocidad maxima (deg/s) del plan, medida en una rejilla de 50 ms.

        No usa velocidades/aceleraciones reportadas por MoveIt ni diferencias
        entre puntos muy juntos (eso daba picos falsos y tiempos absurdos).
        """
        T = datos[-1][0]
        n = max(1, int(math.ceil(T / paso)))
        ts = [min(T, k * paso) for k in range(n + 1)]
        qs = [interpolar_linear(datos, t) for t in ts]
        vp = 0.0
        for k in range(1, len(ts)):
            h = ts[k] - ts[k-1]
            if h > 1e-6:
                vp = max(vp, max(abs(qs[k][j] - qs[k-1][j]) / h for j in range(4)))
        return vp

    @staticmethod
    def _simular_nxp(puntos):
        """Simula TrajTick() de la NXP con un motor realista.

        Mismo control que el firmware: v_ref/6 + Kp*(q-pos)/6 [RPM], tope y rampa
        NXP_VMAX_RPM / NXP_ACEL_RPM_S; termina con error <= 0.8 deg y <= 0.8 RPM. El motor sigue
        al comando con 1er orden (MOTOR_TAU_S) y retraso (MOTOR_RETRASO_S).
        Devuelve (error maximo en deg, llega_a_tiempo).
        """
        tiempos = [p[0] for p in puntos]
        T = tiempos[-1]

        def referencia(t):
            if t >= T:
                return list(puntos[-1][1]), [0.0] * 4
            i = max(0, min(len(puntos) - 2, bisect.bisect_right(tiempos, t) - 1))
            dt = tiempos[i+1] - tiempos[i]
            u = (t - tiempos[i]) / dt
            ua, ub = min(1.0, u + 1e-3), max(0.0, u - 1e-3)
            qa = interpolar_hermite(puntos, i, ua)
            qb = interpolar_hermite(puntos, i, ub)
            h = (ua - ub) * dt
            return (interpolar_hermite(puntos, i, u),
                    [(qa[j] - qb[j]) / h for j in range(4)])

        pos = list(puntos[0][1])
        cmd = [0.0] * 4          # comando C1 [RPM]
        w = [0.0] * 4            # velocidad real del motor [deg/s]
        cola = []                # comandos en transito (retraso)
        dmax = NXP_ACEL_RPM_S * NXP_PERIODO_S
        t = 0.0
        t_ctrl = 0.0
        err = 0.0
        while t <= T + NXP_SETTLE_S:
            q, v = referencia(t)
            err = max(err, max(abs(q[j] - pos[j]) for j in range(4)))
            if t >= t_ctrl:
                if t >= T and all(abs(q[j] - pos[j]) <= NXP_FIN_DEG and
                                  abs(w[j]) / 6.0 <= NXP_FIN_RPM for j in range(4)):
                    return err, True
                for j in range(4):
                    c = v[j] / 6.0 + NXP_KP * (q[j] - pos[j]) / 6.0
                    c = min(max(c, -NXP_VMAX_RPM), NXP_VMAX_RPM)
                    c = min(max(c, cmd[j] - dmax), cmd[j] + dmax)
                    cmd[j] = c
                cola.append((t + MOTOR_RETRASO_S, list(cmd)))
                t_ctrl += NXP_PERIODO_S
            while len(cola) > 1 and cola[1][0] <= t:
                cola.pop(0)
            activo = cola[0][1] if cola and cola[0][0] <= t else [0.0] * 4
            for j in range(4):
                w[j] += (activo[j] * 6.0 - w[j]) * SIM_PASO_S / MOTOR_TAU_S
                pos[j] += w[j] * SIM_PASO_S
            t += SIM_PASO_S
        return err, False

    @staticmethod
    def _remuestrear(original, factor):
        """Escala el tiempo por 'factor' (mismo camino) y remuestrea para la NXP.

        Devuelve (datos escalados, puntos TRJ, duracion) o (None, None, T) si T > 60 s.
        """
        T = original[-1][0] * factor
        if T > MAX_MS / 1000:
            return None, None, T
        datos = [(t * factor, q) for t, q in original]
        n = min(MAX_PUNTOS, max(2, math.ceil(T / RESAMPLE_S) + 1))
        Tms = int(round(T * 1000))
        tiempos = [int(round(i * Tms / (n - 1))) for i in range(n)]
        if any(tiempos[i] - tiempos[i-1] < MIN_INTERVALO_MS for i in range(1, n)):
            raise ErrorPuente('menos de 150 ms entre puntos (movimiento demasiado corto)')
        puntos = [(ms / 1000, interpolar_linear(datos, ms / 1000)) for ms in tiempos]
        return datos, puntos, T

    def _puntos_trj(self, goal):
        """Prepara la trayectoria para la NXP.

        Devuelve (puntos [(ms, q)], resumen) o ([], '') si no hay que moverse.
        """
        if not self.telemetry_ok():
            raise ErrorPuente('sin telemetria reciente de los 4 motores',
                              'revisa que la NXP conteste (./cobot.sh estado)')
        raw = self.motor_pos()
        actual = [min(max(raw[j], FIRMWARE_LO[j]), FIRMWARE_HI[j]) for j in range(4)]
        for j in range(4):
            if abs(raw[j] - actual[j]) > START_TOL_DEG:
                raise ErrorPuente(f'{MOTORES[j]} esta {abs(raw[j]-actual[j]):.2f} deg fuera del '
                                  'rango de trayectorias')

        original = self._leer_meta(goal)
        if not original:
            raise ErrorPuente('MoveIt no mando puntos')
        # MoveIt suele incluir el punto inicial en t=0; si no, usar los encoders.
        if original[0][0] > 1e-6:
            original.insert(0, (0.0, actual))
        for j in range(4):
            if abs(original[0][1][j] - raw[j]) > START_TOL_DEG:
                raise ErrorPuente(f'el plan empieza en {MOTORES[j]}={original[0][1][j]:.2f} pero el '
                                  f'encoder dice {raw[j]:.2f}',
                                  'vuelve a planear (Plan) desde la posicion actual')
        inicio, final = original[0][1], original[-1][1]
        if all(abs(final[j] - inicio[j]) <= 0.05 for j in range(4)):
            return [], ''
        if len(original) < 2 or original[-1][0] <= 0:
            raise ErrorPuente('MoveIt mando una trayectoria sin duracion')

        # 1) Tiempo: SOLO mas lento y con el mismo camino (factor uniforme).
        T0 = original[-1][0]
        vpico = self._vel_pico(original)
        factor = max(1.0, vpico / self.vel, 0.5 / T0)
        err_pred = None
        for _ in range(30):
            datos, puntos, T = self._remuestrear(original, factor)
            if puntos is None:
                raise ErrorPuente(f'tardaria {T:.0f} s y el maximo es 60 s '
                                  f'(MoveIt: {T0:.1f} s a {vpico:.1f} deg/s)',
                                  'en RViz pon Velocity/Accel. Scaling en 1.0 o divide el movimiento')
            err_pred, llega = self._simular_nxp(puntos)
            if llega and err_pred <= self.err_max:
                break
            factor *= 1.08
        else:
            raise ErrorPuente(f'la NXP no podria seguirla (error previsto {err_pred:.1f} deg)')

        # 2) La curva de la NXP debe seguir el plan de MoveIt.
        desviacion = 0.0
        vmax = 0.0
        for i in range(len(puntos) - 1):
            t0, t1 = puntos[i][0], puntos[i+1][0]
            anterior = None
            for k in range(21):
                u = k / 20.0
                q = interpolar_hermite(puntos, i, u)
                ref = interpolar_linear(datos, t0 + (t1 - t0) * u)
                desviacion = max(desviacion, max(abs(q[j] - ref[j]) for j in range(4)))
                for j in range(4):
                    if q[j] < FIRMWARE_LO[j] - 1e-5 or q[j] > FIRMWARE_HI[j] + 1e-5:
                        raise ErrorPuente(f'la curva se sale del limite de {MOTORES[j]}')
                if anterior is not None:
                    vmax = max(vmax, max(abs(q[j] - anterior[j]) / ((t1 - t0) / 20)
                                         for j in range(4)))
                anterior = q
        if desviacion > MAX_DESVIACION_DEG:
            raise ErrorPuente(f'la curva se separa {desviacion:.2f} deg del plan',
                              'vuelve a planear; si se repite, el camino es demasiado quebrado')
        if vmax >= VEL_CURVA_MAX:
            raise ErrorPuente(f'velocidad de la curva {vmax:.1f} deg/s (maximo {VEL_CURVA_MAX:.0f})')

        # 3) Colisiones de la curva real contra la escena.
        muestras = self._revisar_colisiones(puntos)
        self.trj_err_pred = err_pred

        resumen = (f'{T:.1f} s ({len(puntos)} puntos'
                   + (f', x{factor:.2f} mas lento que MoveIt' if factor > 1.005 else '')
                   + f') | error previsto {err_pred:.1f} deg | '
                   + (f'colision OK ({muestras} revisiones)' if muestras
                      else 'colision NO revisada'))
        return [(int(round(t * 1000)), q) for t, q in puntos], resumen

    def _revisar_colisiones(self, puntos):
        """Revisa la curva de la NXP contra la escena de MoveIt (cada <= 1 grado).

        Devuelve cuantas posiciones reviso (0 si esta desactivado). Solo detecta
        lo que este en la escena de planificacion.
        """
        if not self.check_colision:
            return 0
        if not self.cli_validez.wait_for_service(timeout_sec=2.0):
            raise ErrorPuente('/check_state_validity no disponible (move_group no arranco?)')
        muestras = []
        ultimo = None
        for i in range(len(puntos) - 1):
            for k in range(21):
                if i > 0 and k == 0:
                    continue
                q = interpolar_hermite(puntos, i, k / 20.0)
                es_final = (i == len(puntos) - 2 and k == 20)
                if (ultimo is None or es_final or
                        max(abs(q[j] - ultimo[j]) for j in range(4)) >= PASO_COLISION_DEG):
                    muestras.append(q)
                    ultimo = q
        for n, q in enumerate(muestras):
            req = GetStateValidity.Request()
            req.group_name = self.planning_group
            req.robot_state.is_diff = True
            req.robot_state.joint_state.name = list(self.joint_names)
            req.robot_state.joint_state.position = [
                math.radians(q[j] * self.signs[j]) for j in range(4)]
            fut = self.cli_validez.call_async(req)
            fin = time.monotonic() + 2.0
            while not fut.done():
                if time.monotonic() > fin:
                    raise ErrorPuente('/check_state_validity no respondio')
                time.sleep(0.002)
            res = fut.result()
            if res is None:
                raise ErrorPuente('respuesta vacia de /check_state_validity')
            if not res.valid:
                choques = ', '.join(f'{c.contact_body_1} con {c.contact_body_2}'
                                    for c in list(res.contacts)[:3])
                raise ErrorPuente(f'COLISION en la curva ({n+1}/{len(muestras)}): '
                                  f'{choques or "estado invalido"}',
                                  'vuelve a planear o ajusta los objetos de la escena')
        return len(muestras)

    # ======================= Ejecucion =======================
    def _feedback(self, gh, objetivo):
        if not self.telemetry_ok():
            return
        actual = self.motor_pos()
        fb = FollowJointTrajectory.Feedback()
        fb.header.stamp = self.get_clock().now().to_msg()
        fb.joint_names = list(self.joint_names)
        fb.desired.positions = [math.radians(objetivo[j] * self.signs[j]) for j in range(4)]
        fb.actual.positions = [math.radians(actual[j] * self.signs[j]) for j in range(4)]
        fb.error.positions = [fb.desired.positions[j] - fb.actual.positions[j]
                              for j in range(4)]
        gh.publish_feedback(fb)

    def _confirmar_posiciones(self, final):
        """Dos STATUS seguidos con los 4 motores quietos en el punto final."""
        last_seq = self.frame_seq
        fin = time.monotonic() + 6.0
        validas = 0
        while time.monotonic() < fin:
            if self.frame_seq != last_seq:
                last_seq = self.frame_seq
                with self.lock:
                    est = dict(self.estados)
                    sy = dict(self.sync)
                if len(est) != 4:
                    continue
                if sy.get('BLOQ', 1) or sy.get('RECOV', 1):
                    raise ErrorPuente('la NXP se detuvo antes de confirmar la llegada')
                llego = all(
                    e['REF'] == 1 and e['ERR'] == 0 and e['FCAN'] == 0
                    and abs(e['RPM100']) <= END_RPM100
                    and abs(e['POS100'] / 100.0 - final[j]) <= END_TOL_DEG
                    for j, e in enumerate(est[m] for m in MOTORES))
                validas = validas + 1 if llego else 0
                if validas >= 2:
                    return
            time.sleep(0.06)
        raise ErrorPuente('la NXP dijo que termino, pero los encoders no confirman la llegada')

    def _esperar_listo(self, gh):
        inicio = time.monotonic()
        while True:
            if gh.is_cancel_requested:
                raise Cancelacion()
            ok, razon = self.listo()
            if ok:
                return
            if time.monotonic() - inicio > self.ready_timeout:
                with self.lock:
                    sy = dict(self.sync)
                if sy.get('RECOV') or sy.get('BLOQ'):
                    raise ErrorPuente('la NXP esta bloqueada', './cobot.sh recover')
                raise ErrorPuente(f'la NXP no esta lista: {razon}')
            time.sleep(0.05)

    def _cargar(self, gh, puntos):
        """Sube los puntos a la NXP y la arma. Devuelve el tiempo de carga."""
        self.fase = 'TRJ_CARGANDO'
        t0 = time.monotonic()
        self._tx_esperar('TRJ_MODE=SIM', 'TRJ_MODE_SIM_OK')
        self._tx_esperar(f'TRJ_BEGIN={len(puntos)}', 'TRJ_BEGIN_OK')
        for i, (ms, q) in enumerate(puntos):
            if gh.is_cancel_requested:
                raise Cancelacion()
            orden = f'TRJ_PT={i},{ms},' + ','.join(f'{v:.3f}' for v in q)
            if len(orden) >= 95:
                raise ErrorPuente('linea TRJ_PT demasiado larga para la UART')
            self._tx_esperar(orden, 'TRJ_PT_OK')
        self._tx_esperar('TRJ_ARM', 'TRJ_ARM_OK')
        if self.real:
            # No habilitar con el cobot cargado: C1=0 no garantiza sostenerlo.
            self._tx_esperar('TRJ_MODE=REAL', 'TRJ_MODE_REAL_BENCH_ARMED')
        return time.monotonic() - t0

    def _seguir(self, gh, puntos):
        """Heartbeat + feedback hasta TRJ_DONE. Devuelve la duracion."""
        esperado = 'TRJ_DONE_REAL' if self.real else 'TRJ_DONE_SIM_NO_CAN'
        final_ms, objetivo = puntos[-1]
        inicio = time.monotonic()
        self.hb_reciente = inicio
        ultimo_hb = 0.0
        ultimo_fb = 0.0
        while time.monotonic() - inicio < final_ms / 1000.0 + 10.0:
            ahora = time.monotonic()
            if gh.is_cancel_requested:
                raise Cancelacion()
            if self.fase == 'FALLO':
                raise ErrorPuente('se pidio STOP')
            if self.trj_fault is not None:
                raise ErrorPuente(f'la NXP paro: {self.trj_fault}', self._pista_paro())
            if ahora - ultimo_hb >= HB_S:
                if not self.send('TRJ_HB'):
                    raise ErrorPuente('no se pudo enviar el heartbeat')
                ultimo_hb = ahora
            if ahora - ultimo_fb >= 0.5:
                self._feedback(gh, objetivo)
                ultimo_fb = ahora
            with self.trj_cond:
                lineas = list(self.trj_lines)
                self.trj_lines.clear()
            if esperado in lineas:
                return time.monotonic() - inicio
            if time.monotonic() - self.hb_reciente > HB_SILENCIO_S:
                raise ErrorPuente('la NXP dejo de contestar el heartbeat',
                                  'revisa el USB; la NXP frena sola a los 1.2 s')
            time.sleep(0.02)
        raise ErrorPuente('la NXP no confirmo el final de la trayectoria')

    def _texto_stats(self):
        """'control cada ~X ms (max Y ms)' a partir de TRJ_STATS, o ''."""
        m = RE_STATS.match(self.trj_stats or '')
        if not m:
            return ''
        ms, ticks, tickmax, c1, c1max = (int(x) for x in m.groups())
        if self.real and c1 > 1:
            return (f'control C1 cada {ms / c1:.0f} ms (max {c1max} ms) | error de '
                    f'seguimiento medido {self.trj_err_real:.1f} deg '
                    f'(previsto {self.trj_err_pred:.1f}, la NXP para en 2.5)')
        if ticks > 1:
            return f'lazo NXP cada {ms / ticks:.0f} ms (max {tickmax} ms)'
        return ''

    def _pista_paro(self):
        f = self.trj_fault or ''
        if 'no siguio la referencia' in f:
            return ('si no reiniciaste la NXP con el brazo en GUARDADO, hazlo; '
                    'si se repite, baja la velocidad: vel:=12')
        if 'heartbeat' in f:
            return 'el puente o la UART se trabaron; revisa la carga de la NUC'
        if 'paro fisico' in f:
            return 'suelta el boton y ./cobot.sh recover'
        return './cobot.sh estado para ver los motores'

    def execute_cb(self, gh):
        R = FollowJointTrajectory.Result
        result = R()
        if not self.trj_execution_lock.acquire(blocking=False):
            result.error_code = R.INVALID_GOAL
            result.error_string = 'Otra trayectoria en curso'
            gh.abort()
            return result
        iniciado = False
        self.trj_in_progress = True
        self.trj_real_running = False
        self.trj_fault = None
        self.trj_stats = None
        try:
            self.fase = 'ESPERA_LISTO'
            self._esperar_listo(gh)
            puntos, resumen = self._puntos_trj(gh.request)
            if not puntos:
                self.fase = 'LISTO'
                self._info('Ya esta en el objetivo: no hay que moverse.')
                gh.succeed()
                result.error_code = R.SUCCESSFUL
                result.error_string = 'Sin movimiento necesario'
                return result
            self._info(f'> Trayectoria: {resumen}')
            if gh.is_cancel_requested:
                raise Cancelacion()

            t_carga = self._cargar(gh, puntos)
            if gh.is_cancel_requested:
                raise Cancelacion()
            self._tx_esperar('TRJ_START',
                             'TRJ_STARTED_REAL_C1' if self.real else 'TRJ_STARTED_SIM_NO_CAN')
            iniciado = True
            self.trj_t0 = time.monotonic()
            self.trj_err_real = 0.0
            self.trj_ref = [(ms / 1000.0, q) for ms, q in puntos]
            self.trj_real_running = self.real
            self.fase = 'TRJ_EJECUTANDO'
            self._info(f'  Cargada en {t_carga:.1f} s. '
                       + ('MOVIENDO...' if self.real else 'Simulando (el brazo no se mueve)...'))

            duracion = self._seguir(gh, puntos)
            stats = self._texto_stats()

            if self.real:
                self.fase = 'TRJ_VERIFICANDO'
                self._confirmar_posiciones(puntos[-1][1])
                if self.latch_final:
                    if not self._detener_si_real():
                        raise ErrorPuente('no se confirmo el STOP final')
                    self.fase = 'FALLO'   # hasta RECOVER manual
                    texto = (f'OK: llego en {duracion:.1f} s (confirmado con los 4 encoders). '
                             'NXP bloqueada -> ./cobot.sh recover')
                else:
                    self.fase = 'LISTO'   # la NXP ya mando C1=0 a los 4 motores
                    texto = (f'OK: llego en {duracion:.1f} s (confirmado con los 4 encoders). '
                             'Lista para la siguiente.')
            else:
                self.fase = 'LISTO'
                texto = f'OK: simulacion completa en {duracion:.1f} s (el brazo no se movio).'
            self.ultimo_fin = time.monotonic()
            self.frames_listos = 0
            result.error_code = R.SUCCESSFUL
            result.error_string = texto
            gh.succeed()
            self._info(texto)
            if stats:
                self._info(f'  {stats}')
            return result
        except Cancelacion:
            if iniciado and self.real:
                self._detener_si_real()
                self.fase = 'FALLO'
                self._warn('Cancelada desde MoveIt: STOP enviado -> ./cobot.sh recover')
            else:
                self.send('TRJ_ABORT')
                self.fase = 'LISTO'
                self._warn('Cancelada desde MoveIt (no se movio).')
            gh.canceled()
            result.error_string = 'Cancelada'
            return result
        except Exception as exc:
            pista = getattr(exc, 'pista', None)
            if iniciado and self.real:
                self._detener_si_real()
                self.fase = 'FALLO'
                pista = (pista + '; ' if pista else '') + 'despues ./cobot.sh recover'
            else:
                self.send('TRJ_ABORT')
                self.fase = 'LISTO'
            self._error(f'X Abortada: {exc}' + (f' -> {pista}' if pista else ''))
            result.error_code = R.PATH_TOLERANCE_VIOLATED
            result.error_string = str(exc)
            gh.abort()
            return result
        finally:
            self.trj_ref = None
            self.trj_in_progress = False
            self.trj_real_running = False
            self.trj_execution_lock.release()

    def shutdown(self):
        if self.trj_real_running:
            self._error('Cerrando con una trayectoria REAL activa: STOP')
            self.send('STOP')
        elif self.trj_in_progress:
            self.send('TRJ_ABORT')
        super().shutdown()


def main():
    rclpy.init()
    nodo = TlalocBridgeV5()
    ex = MultiThreadedExecutor(num_threads=4)
    ex.add_node(nodo)
    try:
        ex.spin()
    except KeyboardInterrupt:
        pass
    finally:
        nodo.shutdown()
        nodo.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
