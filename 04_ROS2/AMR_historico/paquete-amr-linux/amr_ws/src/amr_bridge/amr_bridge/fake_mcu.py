"""MCU falso: habla el protocolo de protocol.py para desarrollar sin el S32K312.

Uso (crea un puerto virtual y lo enlaza a /tmp/amr_mcu):
    ros2 run amr_bridge fake_mcu --link /tmp/amr_mcu
y en el puente:  port:=/tmp/amr_mcu

Modela: watchdog de 250 ms, rampa de primer orden en las ruedas, encoders.
"""
import argparse
import math
import os
import pty
import time
import tty

from . import kinematics, protocol


class FakeMcu:
    def __init__(self, r=0.0747, k=0.53, tau=0.08, watchdog_s=0.25,
                 ticks_per_rev=4096, vbat_mv=24500):
        self.r, self.k, self.tau = r, k, tau
        self.watchdog_s = watchdog_s
        self.ticks_per_rev = ticks_per_rev
        self.vbat_mv = vbat_mv
        self.parser = protocol.FrameParser()
        self.target = [0.0] * 4
        self.w = [0.0] * 4
        self._ticks_f = [0.0] * 4
        self.t = 0.0
        self.last_cmd_t = None
        self.last_seq = None
        self.watchdog_tripped = False

    def rx(self, data: bytes):
        for msg in self.parser.feed(data):
            if isinstance(msg, protocol.Cmd):
                self.last_cmd_t = self.t
                self.last_seq = msg.seq
                self.watchdog_tripped = False
                self.target = list(kinematics.inverse(msg.vx, msg.vy, msg.wz, self.r, self.k))

    def step(self, dt: float):
        self.t += dt
        if self.last_cmd_t is None or self.t - self.last_cmd_t > self.watchdog_s:
            self.target = [0.0] * 4
            self.watchdog_tripped = self.last_cmd_t is not None
        a = 1.0 - math.exp(-dt / self.tau)
        for i in range(4):
            self.w[i] += a * (self.target[i] - self.w[i])
            self._ticks_f[i] += self.w[i] * dt / (2 * math.pi) * self.ticks_per_rev

    def state_frame(self) -> bytes:
        flags = protocol.FLAG_WATCHDOG if self.watchdog_tripped else 0
        s = protocol.State(
            t_ms=int(self.t * 1000), w=tuple(self.w),
            ticks=tuple(int(round(x)) for x in self._ticks_f),
            flags=flags, vbat_mv=self.vbat_mv)
        return protocol.encode_state(s)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--link", default="/tmp/amr_mcu", help="symlink al puerto virtual")
    ap.add_argument("--rate", type=float, default=50.0)
    ap.add_argument("--radius", type=float, default=0.0747)
    ap.add_argument("--k", type=float, default=0.53, help="lx + ly [m]")
    a = ap.parse_args(argv)

    master, slave = pty.openpty()
    tty.setraw(master)
    tty.setraw(slave)
    name = os.ttyname(slave)
    if os.path.islink(a.link) or os.path.exists(a.link):
        os.remove(a.link)
    os.symlink(name, a.link)
    print("fake_mcu: puerto %s -> %s" % (a.link, name), flush=True)

    mcu = FakeMcu(r=a.radius, k=a.k)
    dt = 1.0 / a.rate
    nxt = time.monotonic()
    os.set_blocking(master, False)
    try:
        while True:
            try:
                data = os.read(master, 4096)
                if data:
                    mcu.rx(data)
            except BlockingIOError:
                pass
            except OSError:
                pass
            mcu.step(dt)
            try:
                os.write(master, mcu.state_frame())
            except OSError:
                pass
            nxt += dt
            time.sleep(max(0.0, nxt - time.monotonic()))
    except KeyboardInterrupt:
        pass
    finally:
        if os.path.islink(a.link):
            os.remove(a.link)


if __name__ == "__main__":
    main()
