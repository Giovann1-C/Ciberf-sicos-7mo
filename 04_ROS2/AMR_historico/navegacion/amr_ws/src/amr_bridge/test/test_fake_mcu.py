from amr_bridge import kinematics as K
from amr_bridge import protocol as P
from amr_bridge.fake_mcu import FakeMcu


def run(m, seconds, cmd=None, dt=0.02):
    """Avanza el MCU; si hay cmd, lo reenvia en cada paso (como el puente a 50 Hz)."""
    for i in range(int(seconds / dt)):
        if cmd is not None:
            m.rx(P.encode_cmd(P.Cmd(i, *cmd)))
        m.step(dt)


def test_sigue_comando_y_reporta_estado():
    m = FakeMcu(r=0.0747, k=0.53)
    run(m, 1.0, cmd=(0.4, 0.0, 0.0))
    st = P.FrameParser().feed(m.state_frame())[0]
    vx, vy, wz = K.forward(st.w, 0.0747, 0.53)
    assert abs(vx - 0.4) < 0.01 and abs(vy) < 1e-6
    assert all(t > 0 for t in st.ticks)


def test_watchdog_detiene_el_robot():
    m = FakeMcu()
    run(m, 0.5, cmd=(0.4, 0.0, 0.0))
    assert max(m.w) > 1.0
    run(m, 1.0)                    # el puente deja de mandar
    assert max(abs(x) for x in m.w) < 0.05
    st = P.FrameParser().feed(m.state_frame())[0]
    assert st.flags & P.FLAG_WATCHDOG


def test_comandos_continuos_no_disparan_watchdog():
    m = FakeMcu()
    run(m, 2.0, cmd=(0.2, 0, 0))
    assert not m.watchdog_tripped
