"""Integracion de odometria holonomica (sin ROS, para poder probarla)."""
import math

from . import kinematics


class Odometry:
    def __init__(self, r: float, k: float):
        self.r, self.k = r, k
        self.x = self.y = self.yaw = 0.0
        self.vx = self.vy = self.wz = 0.0
        self.wheel_pos = [0.0] * 4
        self._t_ms = None

    def update(self, t_ms: int, w) -> None:
        """t_ms: reloj del MCU (u32, con vuelta). w: rad/s de las 4 ruedas."""
        if self._t_ms is None:
            self._t_ms = t_ms
            return
        dt = ((t_ms - self._t_ms) & 0xFFFFFFFF) / 1000.0
        self._t_ms = t_ms
        if dt <= 0.0 or dt > 0.5:       # salto raro: no integrar
            return
        self.vx, self.vy, self.wz = kinematics.forward(w, self.r, self.k)
        # punto medio del giro para menor error en curvas
        yaw_mid = self.yaw + 0.5 * self.wz * dt
        c, s = math.cos(yaw_mid), math.sin(yaw_mid)
        self.x += (self.vx * c - self.vy * s) * dt
        self.y += (self.vx * s + self.vy * c) * dt
        self.yaw = math.atan2(math.sin(self.yaw + self.wz * dt),
                              math.cos(self.yaw + self.wz * dt))
        for i in range(4):
            self.wheel_pos[i] += w[i] * dt
