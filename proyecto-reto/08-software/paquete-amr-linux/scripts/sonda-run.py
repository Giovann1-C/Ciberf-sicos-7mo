#!/usr/bin/env python3
"""Sonda del firmware en modo RUN: manda CMD con velocidad CERO a 50 Hz y lee STATE. No mueve nada.
Uso:  python3 scripts/sonda-run.py [/dev/ttyACM0] [115200] [segundos]
Sirve para comprobar el enlace SIN ROS 2 (cierra el puente antes: solo uno puede tener el puerto).
Esperado con los RoboClaw energizados: STATE 50/s, flags=0x0, vbat ~ 24000 mV."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "amr_ws", "src", "amr_bridge", "amr_bridge"))
import serial
from protocol import Cmd, FrameParser, State, encode_cmd

port = sys.argv[1] if len(sys.argv) > 1 else "/dev/ttyACM0"
baud = int(sys.argv[2]) if len(sys.argv) > 2 else 115200
dur = float(sys.argv[3]) if len(sys.argv) > 3 else 3.0
s = serial.Serial(port, baud, timeout=0.01)
p = FrameParser(); states = []; raw = 0; seq = 0
t0 = time.time(); nxt = t0
while time.time() - t0 < dur:
    if time.time() >= nxt:
        s.write(encode_cmd(Cmd(seq & 0xFFFF, 0.0, 0.0, 0.0))); seq += 1; nxt += 0.02
    d = s.read(4096); raw += len(d)
    for f in p.feed(d):
        if isinstance(f, State): states.append(f)
s.close()
print("baud %d: CMD %d, bytes %d, STATE ok %d, crc_err %d" % (baud, seq, raw, len(states), p.crc_errors))
if states:
    a = states[-1]
    print("ultimo STATE: w=%s ticks=%s flags=0x%X vbat=%d mV  (%.1f STATE/s)"
          % (tuple(round(x, 3) for x in a.w), a.ticks, a.flags, a.vbat_mv, len(states) / dur))
