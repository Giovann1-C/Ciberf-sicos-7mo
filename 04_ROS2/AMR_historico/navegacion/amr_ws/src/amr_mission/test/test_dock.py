from amr_mission.dock_logic import DockCfg, compute

C = DockCfg()


def simula(x, y, yaw, dt=0.05, t_max=60.0):
    """Integra el robot con holonomica ideal; el tag se mueve en sentido opuesto."""
    import math
    t = 0.0
    while t < t_max:
        vx, vy, wz, fin = compute(x, y, yaw, C)
        if fin:
            return t, x, y, yaw
        # el tag en marco robot: derivada = -v - w x p
        dx = -vx + wz * y
        dy = -vy - wz * x
        x, y, yaw = x + dx * dt, y + dy * dt, yaw - wz * dt
        t += dt
    return None


def test_converge_desde_lateral_y_angulo():
    r = simula(0.9, 0.20, 0.30)
    assert r is not None
    _, x, y, yaw = r
    assert abs(x - C.objetivo_x) < 0.02 and abs(y) < 0.012 and abs(yaw) < 0.025


def test_no_avanza_si_esta_desalineado():
    vx, vy, wz, fin = compute(0.9, 0.30, 0.4, C)
    assert vx == 0.0 and vy > 0 and wz > 0 and not fin


def test_limites_de_velocidad():
    vx, vy, wz, _ = compute(5.0, 0.0, 0.0, C)
    assert vx <= C.vmax_x + 1e-9


def test_terminado_en_el_objetivo():
    assert compute(C.objetivo_x, 0.0, 0.0, C)[3] is True
