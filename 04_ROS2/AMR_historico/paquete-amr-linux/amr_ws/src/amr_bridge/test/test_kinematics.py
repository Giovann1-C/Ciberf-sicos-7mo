import math

from amr_bridge import kinematics as K
from amr_bridge.odometry import Odometry

R, KK = 0.0747, 0.53


def test_ida_y_vuelta():
    for v in [(0.3, 0.0, 0.0), (0.0, 0.2, 0.0), (0.0, 0.0, 0.8), (0.3, -0.2, 0.5)]:
        w = K.inverse(*v, R, KK)
        back = K.forward(w, R, KK)
        assert all(abs(a - b) < 1e-9 for a, b in zip(v, back))


def test_avance_recto_ruedas_iguales():
    w = K.inverse(0.4, 0, 0, R, KK)
    assert max(w) - min(w) < 1e-12 and w[0] > 0


def test_lateral_signos_cruzados():
    w = K.inverse(0, 0.3, 0, R, KK)
    assert w[0] < 0 < w[1] and w[2] > 0 > w[3]


def test_odometria_recta_2m():
    o = Odometry(R, KK)
    w = K.inverse(0.5, 0, 0, R, KK)
    t = 0
    o.update(t, w)
    for _ in range(400):          # 4 s a 100 Hz -> 2 m
        t += 10
        o.update(t, w)
    assert abs(o.x - 2.0) < 1e-6 and abs(o.y) < 1e-9


def test_odometria_giro_360():
    o = Odometry(R, KK)
    w = K.inverse(0, 0, math.pi / 2, R, KK)
    t = 0
    o.update(t, w)
    for _ in range(400):          # 4 s a pi/2 rad/s = 2pi
        t += 10
        o.update(t, w)
    assert abs(o.yaw) < 1e-6 or abs(abs(o.yaw) - 2 * math.pi) < 1e-6
    assert abs(o.x) < 1e-6


def test_odometria_lateral_con_yaw():
    o = Odometry(R, KK)
    o.yaw = math.pi / 2           # mirando a +y del mundo
    w = K.inverse(0.5, 0, 0, R, KK)
    t = 0
    o.update(t, w)
    for _ in range(200):
        t += 10
        o.update(t, w)
    assert abs(o.y - 1.0) < 1e-6 and abs(o.x) < 1e-6


def test_salto_de_reloj_no_integra():
    o = Odometry(R, KK)
    w = K.inverse(0.5, 0, 0, R, KK)
    o.update(0, w)
    o.update(5000, w)             # 5 s de golpe: se ignora
    assert o.x == 0.0


def test_reloj_con_vuelta_u32():
    o = Odometry(R, KK)
    w = K.inverse(0.5, 0, 0, R, KK)
    o.update(0xFFFFFFF0, w)
    o.update(0x00000008, w)       # 24 ms
    assert abs(o.x - 0.5 * 0.024) < 1e-9
