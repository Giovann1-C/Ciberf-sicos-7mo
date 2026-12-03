#!/usr/bin/env python3
"""Prueba completa del camino de bring-up contra el simulador de PC:
   ver/bat/enc -> escalones -> identificacion -> sintonia -> PI -> paro.
Uso:  python3 test_bringup_sim.py [ruta_a_amr_fw_sim]
Salida: PASS/FAIL por paso. Termina con codigo 0 solo si todo pasa."""
import os
import subprocess
import sys
import tempfile
import time

import fwconsole

HERE = os.path.dirname(os.path.abspath(__file__))
SIM = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "port", "posix", "amr_fw_sim")
LINK = "/tmp/amr_mcu_test"
K_REAL = 22.0 / 32767.0
TAU_REAL = 0.12
DB_REAL = 600.0

fails = 0


def check(nombre, cond, detalle=""):
    global fails
    print("%s  %s  %s" % ("PASS" if cond else "FAIL", nombre, detalle))
    if not cond:
        fails += 1


env = dict(os.environ, SIM_K=str(K_REAL), SIM_TAU=str(TAU_REAL), SIM_DEADBAND=str(DB_REAL))
sim = subprocess.Popen([SIM, "--link", LINK, "--bringup"], env=env, stderr=subprocess.DEVNULL)
try:
    for _ in range(50):
        if os.path.exists(LINK):
            break
        time.sleep(0.1)
    c = fwconsole.Console(LINK)

    # 1) prueba de cableado simulada
    r = c.cmd("ver")
    check("ver: las dos unidades contestan", r.count("RoboClaw ST 2x45A") == 2, r.strip().replace("\r\n", " | ")[:100])
    r = c.cmd("bat")
    check("bat: 24.6 V", r.count("24.6 V") == 2)
    r = c.cmd("enc")
    check("enc: 4 valores", "ticks FL FR RL RR: 0 0 0 0" in r, r.strip().replace("\r\n", " | ")[:80])

    # 2) limites de seguridad
    r = c.cmd("duty 0 9000")
    check("duty sobre el limite se rechaza", "ERR" in r and "limite" in r, r.strip()[:60])
    r = c.cmd("duty 9 100")
    check("rueda invalida se rechaza", "ERR" in r)

    # 3) duty y parada por tecla (CRLF no debe cortarlo)
    c.ser.write(b"duty 1 1500 5000\r\n")
    time.sleep(0.5)
    r = c.cmd("enc")  # cualquier tecla detiene: el primer byte para la prueba
    r2 = c.cmd("enc")
    check("cualquier tecla detiene el duty", "STOP" in r, r.strip().replace("\r\n", " | ")[:80])
    ticks = [int(x) for x in r2.split("RR:")[1].split()[0:4]] if "RR:" in r2 else []
    check("la rueda 1 giro con duty (ticks != 0)", len(ticks) == 4 and ticks[1] != 0, str(ticks))
    time.sleep(0.4)

    # 4) escalones a tres duty distintos
    tmp = tempfile.mkdtemp()
    archivos = []
    for duty in (2000, 3000, 4000):
        txt = c.timed("step 0 %d 1500" % duty, 200 + 1500)
        rows = fwconsole.csv_rows(txt)
        p = os.path.join(tmp, "paso_%d.csv" % duty)
        with open(p, "w") as f:
            f.write(txt)
        archivos.append(p)
        check("step %d: registra datos y termina" % duty, len(rows) > 120 and "END" in txt, "%d filas" % len(rows))
        time.sleep(1.2)                       # que la rueda simulada se frene

    # 5) identificacion y sintonia automatica
    out = subprocess.run([sys.executable, os.path.join(HERE, "ident_pid.py")] + archivos,
                         capture_output=True, text=True).stdout
    print(out)
    import re
    m = re.search(r"K = ([0-9.e+-]+) rad/s por duty,\s+zona muerta d0 = (-?[0-9]+)", out)
    check("identifica K (error < 5 %)", bool(m) and abs(float(m.group(1)) - K_REAL) / K_REAL < 0.05,
          m.group(1) if m else "sin K")
    check("identifica la zona muerta (error < 150 duty)", bool(m) and abs(float(m.group(2)) - DB_REAL) < 150,
          m.group(2) if m else "")
    t = re.search(r"tau = ([0-9.]+) s", out)
    check("identifica tau (error < 30 %)", bool(t) and abs(float(t.group(1)) - TAU_REAL) / TAU_REAL < 0.30,
          t.group(1) if t else "")
    g = re.search(r"^gains (.+)$", out, re.M)
    check("propone la linea gains", bool(g))

    # 6) aplicar y probar el PI
    r = c.cmd("gains " + g.group(1))
    check("gains aplicado", "kp=" in r, r.strip().replace("\r\n", " | ")[:70])
    ref = 2.0
    txt = c.timed("pid 0 %.1f 2500" % ref, 200 + 2500)
    rows = fwconsole.csv_rows(txt)
    check("pid: registra datos y termina", len(rows) > 200 and "END" in txt, "%d filas" % len(rows))
    t_ms = [x[0] for x in rows]
    w = [x[2] for x in rows]
    fin = [x for x in rows if x[0] > 200 + 1800]
    w_fin = sum(x[2] for x in fin) / max(1, len(fin))
    check("PI: error en regimen < 5 %%", abs(w_fin - ref) / ref < 0.05, "w=%.3f rad/s (ref %.1f)" % (w_fin, ref))
    pico = max(w)
    check("PI: sobreimpulso < 25 %%", pico < ref * 1.25, "pico=%.3f" % pico)
    t90 = next((x[0] - 200 for x in rows if x[0] >= 200 and x[2] >= 0.9 * ref), None)
    check("PI: llega al 90 %% en < 600 ms", t90 is not None and t90 < 600, "t90=%s ms" % t90)
    duty_max = max(abs(x[3]) for x in rows)
    check("PI: respeta el limite de duty", duty_max <= 4000, "duty max=%d" % duty_max)
    time.sleep(1.0)

    # 7) paro de emergencia durante un pid
    open("/tmp/amr_estop", "w").close()
    r = c.cmd("pid 0 2.0 1000")
    check("paro activo: no arranca", "ERR paro" in r, r.strip().replace("\r\n", " | ")[:60])
    os.remove("/tmp/amr_estop")
    c.ser.write(b"pid 0 1.5 6000\n")
    time.sleep(0.6)
    open("/tmp/amr_estop", "w").close()
    r = c._read_until(["STOP"], 2.0)
    os.remove("/tmp/amr_estop")
    check("paro durante la prueba la detiene", "STOP" in r and "paro" in r, r.strip().replace("\r\n", " | ")[-70:])
    time.sleep(0.3)

    # 8) signos en caliente
    r = c.cmd("sign 1 -1 -1")
    check("sign cambia el mapa", "1 (FR): -1 -1" in r)

    # 9) jog: 4 ruedas a la vez, no se corta con teclas, se apaga solo sin renovar
    c.ser.write(b"jog p 1.0 0 0.5 0\r\n")
    txt = c._read_until(["J,"], 2.0)
    check("jog arranca", "OK jog" in txt, txt.strip().replace("\r\n", " | ")[:70])
    t0 = time.time()
    last = ""
    while time.time() - t0 < 1.5:
        c.ser.write(b"jog p 1.0 0 0.5 0\r\n")
        last += c._read_until(["\n"], 0.1)
        time.sleep(0.1)
    rows = [l.split(",") for l in last.replace("\r", "").split("\n") if l.startswith("J,") and l.count(",") == 12]
    check("jog: telemetria J", len(rows) > 5, "%d filas" % len(rows))
    if rows:
        w = [float(x) for x in rows[-1][1:5]]
        check("jog: rueda 0 ~1.0 rad/s, rueda 1 quieta, rueda 2 ~0.5", abs(w[0] - 1.0) < 0.2 and abs(w[1]) < 0.05 and abs(w[2] - 0.5) < 0.15, str(w))
    r = c._read_until(["STOP"], 2.0)
    check("jog sin renovar se apaga solo", "STOP" in r and "jog" in r, r.strip().replace("\r\n", " | ")[-60:])
    r = c.cmd("jog d 9000 0 0 0")
    check("jog d sobre el limite se rechaza", "ERR" in r)
finally:
    sim.terminate()
    sim.wait(timeout=3)
    for p in (LINK, "/tmp/amr_estop"):
        if os.path.lexists(p):
            os.remove(p)

print("\n%s" % ("TODO PASA" if fails == 0 else "%d FALLAS" % fails))
sys.exit(1 if fails else 0)
