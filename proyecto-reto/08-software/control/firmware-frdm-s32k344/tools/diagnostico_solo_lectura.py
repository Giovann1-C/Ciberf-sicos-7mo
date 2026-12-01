#!/usr/bin/env python3
"""Diagnostico del montaje del AMR SIN MOVER MOTORES (solo lee).

Uso:   python diagnostico_solo_lectura.py [PUERTO] [SEGUNDOS]
       (sin PUERTO detecta la FRDM sola; SEGUNDOS de lecturas de encoders, 10 por omision)

Revisa, en orden:
  1. la FRDM contesta (firmware en modo BRING-UP, 115200),
  2. los dos RoboClaw contestan y su voltaje esta en rango (22.5 a 26.5 V con fuente de 24 V),
  3. la comunicacion con cada RoboClaw es limpia en reposo (contadores de `diag`),
  4. los encoders no se mueven solos.
Termina con un resumen de lo que hay que arreglar. Cierra el HMI antes: solo un programa puede tener el puerto.
"""
import re
import sys
import time

import serial
from serial.tools import list_ports

from fwconsole import Console

VMIN, VMAX = 22.5, 26.5


def detectar_puerto():
    for p in list_ports.comports():
        if p.vid == 0x1357 or "OpenSDA" in (p.description or ""):
            return p.device
    return "COM7" if sys.platform.startswith("win") else "/dev/ttyACM0"


def main():
    port = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].isdigit() else detectar_puerto()
    segs = float(sys.argv[2]) if len(sys.argv) > 2 else (float(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 10.0)
    problemas = []

    print("Puerto:", port)
    try:
        c = Console(port)
    except (serial.SerialException, OSError) as e:
        print("NO PUEDO ABRIR EL PUERTO:", e)
        print("-> Cierra el HMI/consola/Motion Studio que lo tenga abierto, revisa el cable USB (J11) y que la placa tenga energia.")
        sys.exit(1)

    c.cmd("")  # despierta el prompt
    ver = c.cmd("ver")
    if not ver.strip():
        print("La FRDM no contesta.")
        print("-> Puede estar en modo RUN (solo habla binario) o con el firmware equivocado. Compila en modo BRING-UP y vuelve a flashear.")
        c.close()
        sys.exit(1)
    print(ver.strip())
    for m in re.finditer(r"unidad (\d) dir (0x\w+): SIN RESPUESTA", ver):
        problemas.append("RoboClaw %s (unidad %s) no contesta: revisa alimentacion, GND comun, S1/S2 (TX->S1, RX->S2), Packet Serial y 115200." % (m.group(2), m.group(1)))

    bat = c.cmd("bat")
    print(bat.strip())
    for u, v in re.findall(r"unidad (\d): ([\d.]+) V", bat):
        v = float(v)
        if not (VMIN <= v <= VMAX):
            problemas.append("Unidad %s lee %.1f V (esperado %.1f-%.1f V con fuente de 24 V): los RoboClaw entran en alarma fuera de rango. Ajusta la fuente y mide en los bornes." % (u, v, VMIN, VMAX))

    print("\nLeyendo encoders %.0f s (NO muevas las ruedas)..." % segs)
    c.cmd("diag r")
    t0, primera, ultima, fallas, n = time.time(), None, None, 0, 0
    while time.time() - t0 < segs:
        r = c.cmd("enc", timeout=1.0)
        n += 1
        m = re.search(r"ticks FL FR RL RR: (-?\d+) (-?\d+) (-?\d+) (-?\d+)", r)
        if "no contesto" in r or not m:
            fallas += 1
        if m:
            t = tuple(int(x) for x in m.groups())
            primera = primera or t
            ultima = t
        time.sleep(0.05)
    print("Lecturas: %d, con falla: %d" % (n, fallas))
    if primera and ultima:
        d = tuple(b - a for a, b in zip(primera, ultima))
        print("Ticks FL FR RL RR: %s -> %s  (cambio %s)" % (primera, ultima, d))
        for nombre, dd in zip(("FL", "FR", "RL", "RR"), d):
            if abs(dd) > 5:
                problemas.append("El encoder %s cambio %d ticks con la rueda quieta: ruido en sus cables A/B o la rueda se esta moviendo." % (nombre, dd))
    print(c.cmd("diag").strip())
    if fallas:
        problemas.append("%d lecturas fallaron EN REPOSO: eso es cableado (GND comun, S1/S2 flojos o cables delgados), no software." % fallas)

    c.close()
    print("\n=== RESUMEN ===")
    if not problemas:
        print("Todo bien en reposo. Siguiente: abre el HMI (robot en el aire) y prueba el perfil 'Adelante' con magnitud baja.")
        print("Si algo falla solo cuando giran los motores, es ruido: usa `diag` en la consola y lee la guia del paquete.")
    else:
        for i, p in enumerate(problemas, 1):
            print("%d. %s" % (i, p))
        sys.exit(2)


if __name__ == "__main__":
    main()
