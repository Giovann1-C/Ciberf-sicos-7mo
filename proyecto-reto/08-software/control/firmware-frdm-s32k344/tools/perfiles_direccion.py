"""Perfiles de direccion del AMR mecanum (patron de signo de cada rueda por maniobra).

Convencion: la misma de Nav2 y de amr_mecanum_inverse() en core/amr_app.c
    vx > 0 adelante, vy > 0 izquierda, wz > 0 giro antihorario (visto desde arriba).
Ruedas: FL, FR, RL, RR.

Cada numero es el sentido de giro de esa rueda "en el marco del robot": +1 = la rueda empuja al robot
hacia ADELANTE, -1 = hacia atras, 0 = parada. El firmware ya aplica el signo fisico de cada motor
(AMR_WHEEL_MAP, comando "sign"), asi que +1 en las cuatro = avanzar, aunque los motores del lado
derecho giren al reves en el espacio (vistos desde fuera: izquierdas horario, derechas antihorario).
"""

# (nombre, patron FL FR RL RR, vx, vy, wz) -> vx/vy/wz solo informativos (signo)
PERFILES = [
    ("Adelante",            (+1, +1, +1, +1), +1,  0,  0),
    ("Atras",               (-1, -1, -1, -1), -1,  0,  0),
    ("Lateral izquierda",   (-1, +1, +1, -1),  0, +1,  0),
    ("Lateral derecha",     (+1, -1, -1, +1),  0, -1,  0),
    ("Giro antihorario",    (-1, +1, -1, +1),  0,  0, +1),   # izquierdas atras, derechas adelante
    ("Giro horario",        (+1, -1, +1, -1),  0,  0, -1),   # izquierdas adelante, derechas atras
    ("Diag. adelante-izq",  (0, +1, +1, 0),   +1, +1,  0),
    ("Diag. adelante-der",  (+1, 0, 0, +1),   +1, -1,  0),
    ("Diag. atras-izq",     (-1, 0, 0, -1),   -1, +1,  0),
    ("Diag. atras-der",     (0, -1, -1, 0),   -1, -1,  0),
]


import os
import re


def leer_geometria():
    """Lee r, lx, ly de core/amr_config.h para no duplicar numeros (si falla, usa los provisionales)."""
    g = {"AMR_WHEEL_RADIUS_M": 0.0747, "AMR_LX_M": 0.25, "AMR_LY_M": 0.28}
    ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "core", "amr_config.h")
    try:
        txt = open(ruta, encoding="utf-8", errors="replace").read()
        for k in g:
            m = re.search(r"#define\s+%s\s+([0-9.eE+-]+)f?" % k, txt)
            if m:
                g[k] = float(m.group(1))
    except OSError:
        pass
    return g["AMR_WHEEL_RADIUS_M"], g["AMR_LX_M"], g["AMR_LY_M"]


def inversa(vx, vy, wz, r, lx, ly):
    """(vx m/s, vy m/s, wz rad/s) -> [wFL, wFR, wRL, wRR] rad/s. Igual que amr_mecanum_inverse()."""
    k = lx + ly
    return [(vx - vy - k * wz) / r, (vx + vy + k * wz) / r,
            (vx + vy - k * wz) / r, (vx - vy + k * wz) / r]


def directa(w, r, lx, ly):
    """[wFL, wFR, wRL, wRR] rad/s -> (vx, vy, wz). Minimos cuadrados de la inversa (exacta si los 4 son consistentes)."""
    k = lx + ly
    fl, fr, rl, rr = w
    vx = r * (fl + fr + rl + rr) / 4.0
    vy = r * (-fl + fr + rl - rr) / 4.0
    wz = r * (-fl + fr - rl + rr) / (4.0 * k)
    return vx, vy, wz


def patron_desde_cinematica(vx, vy, wz):
    """Mismo signo que amr_mecanum_inverse() con r y k = 1 (solo para verificar los patrones)."""
    return (vx - vy - wz, vx + vy + wz, vx + vy - wz, vx - vy + wz)


def _selftest():
    for nombre, pat, vx, vy, wz in PERFILES:
        w = patron_desde_cinematica(vx, vy, wz)
        # los giros y diagonales mezclan terminos: se compara el signo
        sg = tuple((x > 0) - (x < 0) for x in w)
        if "Diag" in nombre:
            sg = tuple((x > 0) - (x < 0) if abs(x) > 1 else 0 for x in w)
        assert sg == pat, (nombre, sg, pat)
    print("perfiles consistentes con amr_mecanum_inverse")
    r, lx, ly = leer_geometria()
    for v in [(0.3, 0, 0), (0, 0.2, 0), (0, 0, 1.0), (0.1, -0.2, 0.5)]:
        b = directa(inversa(*v, r, lx, ly), r, lx, ly)
        assert all(abs(a - c) < 1e-9 for a, c in zip(v, b)), (v, b)
    print("directa(inversa(v)) = v, con r=%.4f lx=%.3f ly=%.3f" % (r, lx, ly))


if __name__ == "__main__":
    _selftest()
