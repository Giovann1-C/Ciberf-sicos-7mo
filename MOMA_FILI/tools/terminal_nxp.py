#!/usr/bin/env python3
"""Terminal directa con la NXP (con ./start.sh APAGADO): escribes una orden y ves la respuesta.

Sirve para calibrar el gripper sin ROS:
  GRIP_FUERZA      lectura del sensor        GRIP_TARA        poner el sensor en cero
  GRIP_ANG=40      mover a un angulo (0..81) GRIP_UMBRAL=1500 umbral de agarre
  GRIP_ABRIR       abrir                     GRIP_CERRAR      cerrar hasta sentir la pieza
  GRIP_ESTADO      estado del gripper        STATUS / VERSION / PING
El brazo NO se mueve desde aqui (solo con trayectorias del puente).

Uso:  python3 tools/terminal_nxp.py [/dev/ttyACM0]      'salir' o Ctrl+C para terminar
"""
import glob
import sys
import threading
import time

import serial

BAUDIOS = 115200


def puerto():
    if len(sys.argv) > 1:
        return sys.argv[1]
    puertos = sorted(glob.glob('/dev/ttyACM*'))
    if len(puertos) != 1:
        sys.exit(f'✖ No hay un unico /dev/ttyACM* ({puertos}). Uso: terminal_nxp.py /dev/ttyACMx')
    return puertos[0]


def lector(ser, activo):
    while activo.is_set():
        try:
            linea = ser.readline()
        except (serial.SerialException, OSError):
            print('\n✖ Se perdio la conexion con la NXP')
            activo.clear()
            return
        texto = linea.decode('utf-8', errors='replace').strip()
        if texto and not texto.startswith('TRJ_HB'):
            print(f'\r<< {texto}\n>> ', end='', flush=True)


def main():
    nombre = puerto()
    try:
        ser = serial.Serial(nombre, BAUDIOS, timeout=0.2, write_timeout=0.5, exclusive=True)
    except serial.SerialException as e:
        sys.exit(f'✖ No se pudo abrir {nombre}: {e}\n  ¿Esta corriendo ./start.sh? Cierralo primero.')
    print(f'Conectado a {nombre}. Ordenes: GRIP_..., STATUS, VERSION, PING | salir')
    activo = threading.Event()
    activo.set()
    threading.Thread(target=lector, args=(ser, activo), daemon=True).start()
    ser.write(b'VERSION\n')
    try:
        while activo.is_set():
            orden = input('>> ').strip()
            if orden.lower() in ('salir', 'exit', 'q'):
                break
            if orden:
                ser.write((orden.upper() + '\n').encode('ascii', errors='ignore'))
    except (KeyboardInterrupt, EOFError):
        pass
    finally:
        activo.clear()
        time.sleep(0.3)
        ser.close()
        print('\nPuerto cerrado.')


if __name__ == '__main__':
    main()
