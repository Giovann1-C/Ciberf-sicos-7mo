#!/usr/bin/env python3
"""Vista limpia de 'ros2 launch' para el MoMa completo.

Lee la salida completa del launch por la entrada estandar y muestra solo lo
importante: puente del brazo y gripper, puente de ruedas (bateria, IMU, banderas),
Nav2 (listo, metas), EKF (avisos), mapeo, LiDAR, camara, moma_horizontal, MoveIt listo y errores reales.
El log completo lo guarda start.sh con 'tee' en logs/.

Uso (lo hace start.sh):  ros2 launch ... 2>&1 | tee -i log | python3 console.py
"""
import re
import signal
import sys
import time

# Ctrl+C lo maneja ros2 launch; este filtro termina cuando se cierra la tuberia.
signal.signal(signal.SIGINT, signal.SIG_IGN)
try:
    sys.stdin.reconfigure(errors='replace')   # basura en la UART no debe tumbar el filtro
except AttributeError:
    pass

COLOR = sys.stdout.isatty()
try:
    '✔✖⚠▶■•'.encode(sys.stdout.encoding or 'ascii')
    SIMBOLOS = {}
except UnicodeEncodeError:   # terminal sin UTF-8: letras
    SIMBOLOS = {'✔': 'OK', '✖': 'X', '⚠': '!', '▶': '>', '■': '#', '•': '-'}


def c(codigo, texto):
    for s, r in SIMBOLOS.items():
        texto = texto.replace(s, r)
    return f'\033[{codigo}m{texto}\033[0m' if COLOR else texto


VERDE, ROJO, AMARILLO, CIAN, GRIS, NEGRITA = '32', '31', '33', '36', '90', '1'

RE_NODO = re.compile(r'^\[(?P<proc>[\w\-]+?)-\d+\] \[(?P<lvl>DEBUG|INFO|WARN|ERROR|FATAL)\] '
                     r'\[[\d.]+\] \[(?P<logger>[^\]]+)\]: (?P<msg>.*)$')
RE_CRUDO = re.compile(r'^\[(?P<proc>[\w\-]+?)-\d+\] (?P<msg>.*)$')
RE_LAUNCH = re.compile(r'^\[(?P<lvl>INFO|WARNING|ERROR)\] \[(?P<src>[^\]]+)\]: (?P<msg>.*)$')

# Mensajes del puente base (V2) que el puente V5 ya dice mejor
PUENTE_OCULTAR = ('Serial abierto:', 'Puente listo en modo', 'Parada ya pendiente',
                  'DESBLOQUEADA.', 'SIGUE BLOQUEADA.')
# Errores de MoveIt/RViz que solo repiten lo que ya explico el puente, o son inofensivos
OCULTAR_ERRORES = ('/recognize_objects not available', 'No 3D sensor plugin',
                   'MoveGroupInterface::execute() failed',
                   'MoveGroupInterface::move() failed', 'Failed to send trajectory part',
                   'Goal was rejected by server', 'reports status ABORTED',
                   'failed with error PATH_TOLERANCE_VIOLATED', 'Execution request aborted')
SIN_PLAN = ('Unable to solve the planning problem', 'No motion plan found',
            'Planning failed', 'MoveGroupInterface::plan() failed')

estado = {'cerrando': False, 'sin_plan': 0.0}


def hora():
    return c(GRIS, time.strftime('%H:%M:%S'))


def mostrar(simbolo, texto, color=None):
    for sim, letra in SIMBOLOS.items():
        simbolo = simbolo.replace(sim, letra)
    s = f'{simbolo} {texto}' if simbolo else f'  {texto}'
    print(f'{hora()} {c(color, s) if color else s}', flush=True)


def puente(lvl, msg):
    if msg.startswith(PUENTE_OCULTAR):
        return
    if msg.startswith('> '):
        mostrar(c(CIAN, '▶'), c(NEGRITA, msg[2:]))
    elif msg.startswith('OK:'):
        mostrar(c(VERDE, '✔'), msg[3:].strip(), VERDE)
    elif msg.startswith('X '):
        mostrar(c(ROJO, '✖'), msg[2:], ROJO)
    elif msg.startswith('  '):
        mostrar('', msg.strip(), GRIS)
    elif lvl in ('ERROR', 'FATAL'):
        mostrar(c(ROJO, '✖'), msg, ROJO)
    elif lvl == 'WARN':
        mostrar(c(AMARILLO, '⚠'), msg, AMARILLO)
    elif msg.startswith(('Puente V5 listo', 'NXP conectada', 'NXP desbloqueada',
                         'Firmware de la NXP', 'Gripper conectado')):
        mostrar(c(VERDE, '✔'), msg)
    elif msg.startswith('NXP: '):
        mostrar('', msg, GRIS)      # respuesta suelta de la NXP (raro en V5)
    else:
        mostrar('•', msg)


def moveit_o_rviz(proc, lvl, msg):
    if 'Ready to take commands for planning group' in msg and proc.startswith('rviz'):
        mostrar(c(VERDE, '✔'), 'RViz listo: planea con Plan y ejecuta con Execute')
        return
    if any(s in msg for s in SIN_PLAN):
        ahora = time.monotonic()
        if ahora - estado['sin_plan'] > 2.0:
            mostrar(c(ROJO, '✖'), 'MoveIt no encontro un camino: prueba otro objetivo o '
                    'Plan otra vez', ROJO)
        estado['sin_plan'] = ahora
        return
    if lvl in ('ERROR', 'FATAL') and not any(s in msg for s in OCULTAR_ERRORES):
        mostrar(c(ROJO, '✖'), f'{proc}: {msg}', ROJO)


NOMBRE = {'wheel_bridge': 'Ruedas', 'moma_horizontal': 'Horizontal', 'part_detector': 'Vision', 'xbox_teleop': 'Xbox'}


def nodo_propio(proc, lvl, msg):
    """Puente de ruedas y moma_horizontal: todo lo que dicen es importante."""
    quien = NOMBRE[proc.split('-')[0]]
    if lvl in ('ERROR', 'FATAL'):
        mostrar(c(ROJO, '✖'), f'{quien}: {msg}', ROJO)
    elif lvl == 'WARN':
        mostrar(c(AMARILLO, '⚠'), f'{quien}: {msg}', AMARILLO)
    else:
        mostrar('•', f'{quien}: {msg}')


def otros(proc, lvl, msg, logger=''):
    """Nav2, LiDAR y camara: solo los avisos de 'listo' y de metas. Devuelve True si ya se mostro."""
    if proc.startswith('lifecycle_manager') and 'Managed nodes are active' in msg:
        if logger == 'lifecycle_manager_localization':
            mostrar(c(VERDE, '✔'), 'Mapa cargado y AMCL listo (si el robot no esta en el inicio del mapeo: '
                    '"2D Pose Estimate" en RViz)')
        else:
            mostrar(c(VERDE, '✔'), 'Nav2 listo: meta con "2D Goal Pose" en RViz')
    elif proc.startswith('amcl') and lvl in ('WARN', 'ERROR'):
        mostrar(c(AMARILLO, '⚠'), f'AMCL: {msg}', AMARILLO)
    elif proc.startswith('bt_navigator') and msg.startswith('Begin navigating'):
        mostrar(c(CIAN, '▶'), 'Nav2: ' + msg.replace('Begin navigating from current location', 'navegando de')
                .replace(' to ', ' a '))
    elif proc.startswith('bt_navigator') and msg.startswith('Goal succeeded'):
        mostrar(c(VERDE, '✔'), 'Nav2: llego a la meta', VERDE)
    elif proc.startswith('bt_navigator') and msg.startswith(('Goal failed', 'Goal canceled')):
        mostrar(c(ROJO, '✖'), 'Nav2: ' + ('no llego a la meta' if 'failed' in msg else 'meta cancelada'), ROJO)
    elif proc.startswith('rplidar') and 'health status' in msg:
        mostrar(c(VERDE, '✔'), f'LiDAR: {msg}')
    elif proc.startswith('game_controller_node') and 'Opened game controller' in msg:
        mostrar(c(VERDE, '✔'), f'Control: {msg}')
    elif proc.startswith('usb_cam') and msg.startswith('Starting'):
        mostrar(c(VERDE, '✔'), f'Camara: {msg}')
    elif proc.startswith('ekf_node') and lvl == 'WARN':
        mostrar(c(AMARILLO, '⚠'), f'EKF: {msg}', AMARILLO)
    elif proc.startswith('async_slam_toolbox_node') and msg.startswith('Registering sensor'):
        mostrar(c(VERDE, '✔'), 'Mapeo: slam_toolbox recibiendo el LiDAR (guardar: ./save_map.sh nombre)')
    elif proc.startswith(('async_slam_toolbox_node', 'scan_to_scan_filter_chain')) and lvl == 'WARN':
        quien = 'Mapeo' if proc.startswith('async') else 'Filtro LiDAR'
        mostrar(c(AMARILLO, '⚠'), f'{quien}: {msg}', AMARILLO)
    else:
        return False
    return True


def linea_cruda(proc, msg):
    if proc.startswith('move_group') and 'You can start planning now' in msg:
        mostrar(c(VERDE, '✔'), 'MoveIt listo')
    elif proc.startswith(('arm_bridge', 'wheel_bridge', 'moma_horizontal', 'part_detector', 'xbox_teleop')) and msg.strip():
        mostrar('', msg.strip(), GRIS)   # print/traceback de los puentes y moma_horizontal: siempre visible


def linea_launch(lvl, src, msg):
    if 'user interrupted' in msg:
        estado['cerrando'] = True
        mostrar(c(AMARILLO, '■'), 'Cerrando (Ctrl+C)...', AMARILLO)
    elif src == 'launch.user' and not estado['cerrando']:
        mostrar(c(AMARILLO, '⚠'), msg, AMARILLO)
    elif lvl == 'ERROR' and not estado['cerrando']:
        if 'process has died' in msg:
            mostrar(c(ROJO, '✖'), f'Se cerro {src} inesperadamente ({msg.split(",")[1].strip()})',
                    ROJO)
        elif 'Caught exception' in msg:
            mostrar(c(ROJO, '✖'), msg.split(':', 1)[-1].strip(), ROJO)
        else:
            mostrar(c(ROJO, '✖'), msg, ROJO)


def main():
    for bruto in sys.stdin:
        linea = bruto.rstrip('\n')
        if linea.startswith('^C'):
            linea = linea[2:]
        if not linea.strip():
            continue
        m = RE_NODO.match(linea)
        if m:
            proc, lvl, msg = m.group('proc'), m.group('lvl'), m.group('msg')
            if proc.startswith('arm_bridge'):
                if lvl != 'DEBUG':
                    puente(lvl, msg)
            elif proc.startswith(('move_group', 'rviz')):
                moveit_o_rviz(proc, lvl, msg)
            elif proc.startswith(('wheel_bridge', 'moma_horizontal', 'part_detector', 'xbox_teleop')):
                if lvl != 'DEBUG':
                    nodo_propio(proc, lvl, msg)
            elif otros(proc, lvl, msg, m.group('logger')):
                pass
            elif lvl in ('ERROR', 'FATAL') and not estado['cerrando']:
                mostrar(c(ROJO, '✖'), f'{proc}: {msg}', ROJO)
            continue
        m = RE_LAUNCH.match(linea)
        if m:
            linea_launch(m.group('lvl'), m.group('src'), m.group('msg'))
            continue
        m = RE_CRUDO.match(linea)
        if m:
            linea_cruda(m.group('proc'), m.group('msg'))
            continue
        print(linea, flush=True)   # texto propio del launch (sin prefijo)


if __name__ == '__main__':
    try:
        main()
    except (BrokenPipeError, KeyboardInterrupt):
        pass
