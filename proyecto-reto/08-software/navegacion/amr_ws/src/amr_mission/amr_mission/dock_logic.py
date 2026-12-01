"""Control de acoplamiento por AprilTag (logica pura).

Entrada: pose del tag en el marco del robot (x adelante [m], y a la izquierda [m],
yaw relativo del tag respecto al robot [rad], 0 = el tag de frente).
Salida: (vx, vy, wz) hacia el tag, aprovechando que la base es holonomica:
alinea el lateral y el giro mientras se acerca. Nunca avanza si el error lateral o
angular es grande (primero alinea, luego entra).
"""
from dataclasses import dataclass


@dataclass
class DockCfg:
    objetivo_x: float = 0.30      # distancia final tag-robot [m]
    kp_x: float = 0.8
    kp_y: float = 1.5
    kp_yaw: float = 1.5
    vmax_x: float = 0.15
    vmax_y: float = 0.15
    wmax: float = 0.4
    tol_x: float = 0.015
    tol_y: float = 0.010
    tol_yaw: float = 0.02
    gate_y: float = 0.05          # error lateral maximo para seguir avanzando
    gate_yaw: float = 0.10


def _clamp(v, lim):
    return max(-lim, min(lim, v))


def compute(x: float, y: float, yaw: float, c: DockCfg = DockCfg()):
    """Devuelve (vx, vy, wz, terminado)."""
    ex = x - c.objetivo_x
    if abs(ex) < c.tol_x and abs(y) < c.tol_y and abs(yaw) < c.tol_yaw:
        return 0.0, 0.0, 0.0, True
    vy = _clamp(c.kp_y * y, c.vmax_y)
    wz = _clamp(c.kp_yaw * yaw, c.wmax)
    alineado = abs(y) < c.gate_y and abs(yaw) < c.gate_yaw
    vx = _clamp(c.kp_x * ex, c.vmax_x) if alineado else 0.0
    return vx, vy, wz, False
