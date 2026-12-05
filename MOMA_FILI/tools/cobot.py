#!/usr/bin/env python3
"""Ordenes rapidas al cobot mientras corre ./start.sh (lo llama ./cobot.sh).

  recover   desbloquea la NXP despues de un STOP / paro (motores quietos)
  stop      paro por software: la NXP frena los 4 motores y se bloquea
  estado    posiciones, velocidad y corriente de los 4 motores
  abrir     abre el gripper
  cerrar    cierra el gripper hasta sentir la pieza
  pinza     estado del gripper (posicion, fuerza, umbral)
"""
import re
import sys
import time

import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from std_srvs.srv import Trigger

MOTORES = ('M1', 'M2', 'M3', 'M4')
NOMBRES = {'M1': 'base   (Joint_0)', 'M2': 'hombro (Joint_1)',
           'M3': 'codo   (Joint_2)', 'M4': 'muneca (Joint_3)'}
GUARDADO = {'M1': 0.0, 'M2': -107.41, 'M3': 152.47, 'M4': -126.565}
CAMPO = re.compile(r'([A-Za-z][A-Za-z0-9]*)=(-?\d+)')
CAMPO_TXT = re.compile(r'([A-Z_]+)=(\S+)')
CAUSAS = {99: 'STOP pedido', 200: 'paro fisico', 220: 'TRJ cancelada',
          230: 'sin heartbeat del puente', 249: 'no llego al final'}
for j, m in enumerate(MOTORES):
    CAUSAS[231 + j] = f'{m} no siguio la referencia'
    CAUSAS[240 + j] = f'{m} sin respuesta CAN (C1)'
    CAUSAS[81 + j] = f'{m} perdio CAN'


def servicio(nodo, nombre, espera_s):
    cli = nodo.create_client(Trigger, nombre)
    if not cli.wait_for_service(timeout_sec=3.0):
        print('✖ El puente no responde. ¿Esta corriendo ./start.sh en otra terminal?')
        return 1
    fut = cli.call_async(Trigger.Request())
    rclpy.spin_until_future_complete(nodo, fut, timeout_sec=espera_s)
    if not fut.done() or fut.result() is None:
        print('✖ Sin respuesta del puente a tiempo.')
        return 1
    r = fut.result()
    return r.success, r.message


def recover(nodo):
    print('Desbloqueando la NXP (unos 3 s)...')
    res = servicio(nodo, '/cobot/nxp_recover', 25.0)
    if res == 1:
        return 1
    ok, msg = res
    if ok:
        print('✔ NXP desbloqueada: lista para la siguiente trayectoria.')
        return 0
    nxp = msg.split('NXP dijo:', 1)[-1].split('||')[0].strip() if 'NXP dijo:' in msg else msg
    print('✖ Sigue bloqueada. Revisa que el brazo este quieto y el boton de paro suelto.')
    if nxp:
        print(f'  NXP: {nxp[:200]}')
    return 1


def stop(nodo):
    res = servicio(nodo, '/cobot/stop', 5.0)
    if res == 1:
        return 1
    print('■ STOP enviado: motores frenados y NXP bloqueada. Para seguir: ./cobot.sh recover')
    return 0


def estado(nodo):
    frame, final = {}, {}

    def cb(msg):
        t = msg.data
        if t.startswith('STAT '):
            partes = t.split(maxsplit=2)
            if len(partes) == 3:
                frame[partes[1]] = {k: int(v) for k, v in CAMPO.findall(partes[2])}
        elif t.startswith('SYNC ') and all(m in frame for m in MOTORES):
            final.update(frame)
            final['SYNC'] = {k: int(v) for k, v in CAMPO.findall(t)}

    nodo.create_subscription(String, '/nxp/status_raw', cb, 50)
    fin = time.monotonic() + 4.0
    while time.monotonic() < fin and 'SYNC' not in final:
        rclpy.spin_once(nodo, timeout_sec=0.1)
    if 'SYNC' not in final:
        print('✖ No llegan datos de la NXP. ¿Esta corriendo ./start.sh? ¿La NXP contesta?')
        return 1

    print(f'{"Motor":24s} {"Posicion":>10s} {"Vel":>9s} {"Corriente":>10s}  Estado')
    for m in MOTORES:
        e = final[m]
        pos = e.get('POS100', 0) / 100.0
        problemas = []
        if e.get('REF') != 1:
            problemas.append('SIN REFERENCIA')
        if e.get('ERR'):
            problemas.append(f'ERR {e["ERR"]}')
        if e.get('FCAN'):
            problemas.append(f'CAN fallo x{e["FCAN"]}')
        txt = ', '.join(problemas) if problemas else 'ok'
        if abs(pos - GUARDADO[m]) <= 0.6:
            txt += ' (guardado)'
        print(f'{m} {NOMBRES[m]:21s} {pos:+9.2f}° {e.get("RPM100", 0)/100:+6.2f}rpm '
              f'{e.get("IQmA", 0)/1000:+8.2f} A  {txt}')
    s = final['SYNC']
    if s.get('ESTOP'):
        print('NXP: PARO FISICO activo -> soltar el boton y ./cobot.sh recover')
    elif s.get('RECOV') or s.get('BLOQ'):
        causa = CAUSAS.get(s.get('WHY', 0), f'causa {s.get("WHY")}')
        print(f'NXP: bloqueada ({causa}) -> ./cobot.sh recover')
    else:
        print('NXP: lista')
    return 0


def gripper(nodo, accion):
    res = servicio(nodo, f'/gripper/{accion}', 12.0)
    if res == 1:
        return 1
    ok, msg = res
    if accion == 'estado':
        if not ok:
            print(f'✖ Gripper: {msg}')
            return 1
        campos = dict(CAMPO_TXT.findall(msg))
        print(f'Gripper: {campos.get("EST", "?")} | {campos.get("ANG", "?")}° '
              f'({campos.get("POS_US", "?")} us) | fuerza {campos.get("F", "?")} '
              f'(agarra en {campos.get("U", "?")}, re-aprieta bajo '
              f'{int(campos["U"]) - int(campos["H"]) if "U" in campos and "H" in campos else "?"}, '
              f'tara {campos.get("TARA", "?")})')
        return 0
    print(('✔ Gripper: ' if ok else '✖ Gripper: ') + msg)
    return 0 if ok else 1


def main():
    orden = sys.argv[1] if len(sys.argv) > 1 else ''
    acciones = {'recover': recover, 'stop': stop, 'estado': estado,
                'abrir': lambda n: gripper(n, 'abrir'),
                'cerrar': lambda n: gripper(n, 'cerrar'),
                'pinza': lambda n: gripper(n, 'estado')}
    if orden not in acciones:
        print(__doc__)
        return 2
    rclpy.init()
    nodo = Node('cobot_cli')
    try:
        return acciones[orden](nodo)
    finally:
        nodo.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    sys.exit(main())
