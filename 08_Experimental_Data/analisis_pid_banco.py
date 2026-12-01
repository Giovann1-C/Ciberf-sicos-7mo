#!/usr/bin/env python3
"""Resume las respuestas del PI de banco (salida de la consola 'pid W REF MS' del firmware de Tlaloc).

Escrito el 2026-11-30 para la documentacion: NO modifica los CSV originales, solo los lee.
Uso (desde la raiz del repo):
    python 08_Experimental_Data/analisis_pid_banco.py

Cada linea de datos de los CSV tiene el formato  "[t s] t_ms,ref,w_rad_s,duty,ticks".
Metricas: pico, sobrepaso = pico/ref - 1, t90 = primer instante con w >= 0.9 ref desde el escalon,
regimen = promedio de w en el ultimo segundo.
Las rad/s usan AMR_TICKS_PER_REV = 4096 (provisional), asi que son relativas.
"""
import glob
import os
import re

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                    "proyecto-reto", "08-software", "control", "firmware-frdm-s32k344", "datos")
PATRON = re.compile(r"\[[\d.]+ s\] (-?[\d.]+),(-?[\d.]+),(-?[\d.]+),(-?\d+),(-?\d+)")


def analizar(ruta):
    filas = []
    with open(ruta, encoding="utf-8", errors="ignore") as f:
        for linea in f:
            m = PATRON.match(linea)
            if m:
                filas.append([float(x) for x in m.groups()])
    if not filas:
        return None
    ref = filas[-1][1]
    t0 = next(r[0] for r in filas if r[1] != 0)
    pico = max(r[2] for r in filas)
    t90 = next((r[0] - t0 for r in filas if r[0] >= t0 and r[2] >= 0.9 * ref), None)
    t_fin = filas[-1][0]
    cola = [r[2] for r in filas if r[0] >= t_fin - 1000]
    return len(filas), ref, pico, (pico / ref - 1) * 100, t90, sum(cola) / len(cola)


def main():
    print(f"{'archivo':58s} {'n':>4s} {'ref':>5s} {'pico':>6s} {'sobrep%':>8s} {'t90ms':>6s} {'regimen':>8s}")
    for ruta in sorted(glob.glob(os.path.join(RAIZ, "*", "pid_*.csv"))):
        r = analizar(ruta)
        nombre = os.path.relpath(ruta, RAIZ)
        if r is None:
            print(f"{nombre:58s} sin datos")
            continue
        n, ref, pico, sob, t90, reg = r
        print(f"{nombre:58s} {n:4d} {ref:5.2f} {pico:6.3f} {sob:8.0f} {t90!s:>6s} {reg:8.3f}")


if __name__ == "__main__":
    main()
