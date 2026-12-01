#!/usr/bin/env python3
"""Mapa de prueba: cuarto de 6 x 4 m con dos pilares (slalom).

    python3 make_room_map.py ../src/amr_navigation/maps

Escribe room.pgm y room.yaml. Resolucion 0.05 m. Origen del mapa (-1, -1): el cuarto
interior ocupa x en [0, 6], y en [0, 4].
"""
import os
import sys

import numpy as np

RES = 0.05
ORIGIN = (-1.0, -1.0)
W_M, H_M = 8.0, 6.0                      # imagen total
WALL = 0.10


def cells(x0, x1, y0, y1):
    """Rectangulo en metros (marco del mapa) -> indices de imagen (fila, col)."""
    c0 = int(round((x0 - ORIGIN[0]) / RES)); c1 = int(round((x1 - ORIGIN[0]) / RES))
    r1 = int(round((H_M - (y0 - ORIGIN[1])) / RES)); r0 = int(round((H_M - (y1 - ORIGIN[1])) / RES))
    return slice(r0, r1), slice(c0, c1)


def main(outdir):
    n_r, n_c = int(H_M / RES), int(W_M / RES)
    img = np.full((n_r, n_c), 205, np.uint8)               # desconocido
    img[cells(0, 6, 0, 4)] = 254                           # libre
    for rect in [(-WALL, 0, -WALL, 4 + WALL), (6, 6 + WALL, -WALL, 4 + WALL),
                 (-WALL, 6 + WALL, -WALL, 0), (-WALL, 6 + WALL, 4, 4 + WALL),
                 (2.5, 3.0, 0.0, 2.0), (4.0, 4.5, 2.0, 4.0)]:   # paredes y pilares
        img[cells(*rect)] = 0
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "room.pgm"), "wb") as f:
        f.write(b"P5\n%d %d\n255\n" % (n_c, n_r))
        f.write(img.tobytes())
    with open(os.path.join(outdir, "room.yaml"), "w") as f:
        f.write("image: room.pgm\nmode: trinary\nresolution: %s\n" % RES)
        f.write("origin: [%s, %s, 0.0]\nnegate: 0\noccupied_thresh: 0.65\nfree_thresh: 0.25\n" % ORIGIN)
    print("mapa en", outdir)


if __name__ == "__main__":
    main(sys.argv[1])
