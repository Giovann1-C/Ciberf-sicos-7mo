"""Cinematica mecanum en X (rodillos a 45 grados). Orden de ruedas: FL, FR, RL, RR.

x hacia el frente, y a la izquierda, wz antihorario.
r = radio de rueda [m]; k = lx + ly, con lx = semi-distancia entre ejes (eje X)
y ly = semi-via (eje Y).

Los signos dependen de la orientacion real de los rodillos de las ruedas V6:
validar en el robot (ruedas en el aire, vy > 0) y ajustar WHEEL_SIGNS si hace falta.
"""
from typing import Sequence, Tuple


def inverse(vx: float, vy: float, wz: float, r: float, k: float) -> Tuple[float, float, float, float]:
    """Velocidad del cuerpo -> velocidad angular de cada rueda [rad/s]."""
    return (
        (vx - vy - k * wz) / r,
        (vx + vy + k * wz) / r,
        (vx + vy - k * wz) / r,
        (vx - vy + k * wz) / r,
    )


def forward(w: Sequence[float], r: float, k: float) -> Tuple[float, float, float]:
    """Velocidad de las ruedas [rad/s] -> (vx, vy, wz) del cuerpo."""
    w1, w2, w3, w4 = w
    return (
        r / 4.0 * (w1 + w2 + w3 + w4),
        r / 4.0 * (-w1 + w2 + w3 - w4),
        r / (4.0 * k) * (-w1 + w2 - w3 + w4),
    )
