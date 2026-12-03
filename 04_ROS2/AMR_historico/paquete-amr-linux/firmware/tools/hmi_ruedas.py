#!/usr/bin/env python3
"""HMI para girar las 4 ruedas del AMR desde la PC, por la consola de bring-up de la FRDM.

Uso:   python hmi_ruedas.py [PUERTO]     (sin argumento detecta la FRDM sola: COM7 en Windows, /dev/ttyACM0 en Linux)
Requiere: pyserial (tkinter viene con Python). Cierra fwconsole.py antes: solo uno puede tener el COM.

Como funciona: manda "jog p r0 r1 r2 r3" (rad/s con PI) o "jog d d0 d1 d2 d3" (duty) a 10 Hz.
El firmware apaga los motores solo si pasan 600 ms sin recibirlo: si se cierra el HMI, se cae el cable
o se traba la PC, las ruedas paran. Los topes (duty maximo 4000) los pone el firmware.
Atajos: ESPACIO = PARO. Rueda 0..3 = FL FR RL RR.
"""
import sys
import threading
import tkinter as tk
from tkinter import ttk

import serial
from serial.tools import list_ports

from perfiles_direccion import PERFILES, directa, inversa, leer_geometria

NAMES = ["FL (0)", "FR (1)", "RL (2)", "RR (3)"]
PI_MAX = 1.6      # rad/s: con el limite de duty 4000 no se alcanza mas sin carga
DUTY_MAX = 4000
VX_MAX = 0.12     # m/s de cada eje en los sliders (PI_MAX * r = 1.6 * 0.0747)
WZ_MAX = 0.8      # rad/s


class App:
    def __init__(self, root, port):
        self.root = root
        root.title("HMI ruedas AMR")
        self.ser = None
        self.lock = threading.Lock()
        self.armed = False
        self.rx_buf = ""
        top = ttk.Frame(root, padding=8)
        top.pack(fill="x")
        self.port = tk.StringVar(value=port or "")
        ttk.Label(top, text="Puerto").pack(side="left")
        self.cb = ttk.Combobox(top, textvariable=self.port, width=8,
                               values=[p.device for p in list_ports.comports()])
        self.cb.pack(side="left", padx=4)
        self.btn_conn = ttk.Button(top, text="Conectar", command=self.toggle_conn)
        self.btn_conn.pack(side="left", padx=4)
        self.mode = tk.StringVar(value="p")
        ttk.Radiobutton(top, text="Velocidad PI (rad/s)", variable=self.mode, value="p",
                        command=self.mode_changed).pack(side="left", padx=8)
        ttk.Radiobutton(top, text="Duty (lazo abierto)", variable=self.mode, value="d",
                        command=self.mode_changed).pack(side="left")
        self.status = ttk.Label(top, text="desconectado", foreground="gray")
        self.status.pack(side="right")

        self.arm = tk.BooleanVar(value=False)
        mid = ttk.Frame(root, padding=8)
        mid.pack(fill="x")
        ttk.Checkbutton(mid, text="HABILITAR movimiento", variable=self.arm,
                        command=self.arm_changed).pack(side="left")
        tk.Button(mid, text="PARO (espacio)", bg="#c0392b", fg="white", font=("Segoe UI", 12, "bold"),
                  command=self.estop).pack(side="right")
        ttk.Button(mid, text="Todas a 0", command=self.zero_all).pack(side="right", padx=8)

        grid = ttk.Frame(root, padding=8)
        grid.pack(fill="both", expand=True)
        for j, h in enumerate(["Rueda", "Consigna", "", "Medida [rad/s]", "Duty", "Ticks"]):
            ttk.Label(grid, text=h, font=("Segoe UI", 9, "bold")).grid(row=0, column=j, padx=4)
        self.sl, self.val, self.meas, self.dut, self.tk_ = [], [], [], [], []
        for i in range(4):
            ttk.Label(grid, text=NAMES[i]).grid(row=i + 1, column=0, padx=4, pady=6)
            v = tk.DoubleVar(value=0.0)
            s = ttk.Scale(grid, from_=-PI_MAX, to=PI_MAX, variable=v, length=320,
                          command=lambda _x, k=i: self.slider_moved(k))
            s.grid(row=i + 1, column=1, padx=4)
            s.bind("<Double-Button-1>", lambda _e, k=i: self.zero_one(k))
            lab = ttk.Label(grid, text="0.00", width=7)
            lab.grid(row=i + 1, column=2)
            m, d, t = ttk.Label(grid, text="-", width=9), ttk.Label(grid, text="-", width=7), ttk.Label(grid, text="-", width=10)
            m.grid(row=i + 1, column=3); d.grid(row=i + 1, column=4); t.grid(row=i + 1, column=5)
            self.sl.append((v, s)); self.val.append(lab); self.meas.append(m); self.dut.append(d); self.tk_.append(t)
        # ---- perfiles de direccion ----
        pf = ttk.LabelFrame(root, text="Perfiles de direccion (+ = la rueda empuja al robot hacia adelante)", padding=6)
        pf.pack(fill="x", padx=8, pady=4)
        self.mag = tk.DoubleVar(value=0.5)
        ttk.Label(pf, text="Magnitud").grid(row=0, column=0, sticky="w")
        ttk.Scale(pf, from_=0.1, to=PI_MAX, variable=self.mag, length=200,
                  command=lambda _x: self.mag_lab.configure(text=self._mag_txt())).grid(row=0, column=1, columnspan=2)
        self.mag_lab = ttk.Label(pf, text=self._mag_txt(), width=10)
        self.mag_lab.grid(row=0, column=3, sticky="w")
        self.prof_lab = ttk.Label(pf, text="perfil: ninguno", foreground="gray")
        self.prof_lab.grid(row=0, column=4, columnspan=2, sticky="e")
        for n, (nombre, pat, _vx, _vy, _wz) in enumerate(PERFILES):
            ttk.Button(pf, text=nombre, command=lambda p=pat, nm=nombre: self.apply_profile(p, nm)
                       ).grid(row=1 + n // 5, column=n % 5, padx=3, pady=3, sticky="ew")
        # ---- cinematica del robot (la misma que usara Nav2 via la NUC) ----
        rb = ttk.LabelFrame(root, text="Movimiento del robot (cinematica mecanum, solo modo PI)", padding=6)
        rb.pack(fill="x", padx=8, pady=4)
        r0, lx0, ly0 = leer_geometria()
        self.geo = {}
        for j, (k, lab, v0) in enumerate([("r", "radio rueda r [m]", r0), ("lx", "lx [m]", lx0), ("ly", "ly [m]", ly0)]):
            ttk.Label(rb, text=lab).grid(row=0, column=2 * j, sticky="e", padx=(6, 2))
            sv = tk.StringVar(value="%.4f" % v0)
            ttk.Entry(rb, textvariable=sv, width=8).grid(row=0, column=2 * j + 1)
            self.geo[k] = sv
        self.follow = tk.BooleanVar(value=False)
        ttk.Checkbutton(rb, text="Las ruedas siguen a vx, vy, wz", variable=self.follow,
                        command=self.robot_moved).grid(row=0, column=6, padx=10)
        self.rv, self.rv_lab, self.rv_meas = [], [], []
        for i, (nm, lim, un) in enumerate([("vx adelante", VX_MAX, "m/s"), ("vy izquierda", VX_MAX, "m/s"),
                                           ("wz antihorario", WZ_MAX, "rad/s")]):
            ttk.Label(rb, text=nm).grid(row=1 + i, column=0, sticky="e", padx=4)
            v = tk.DoubleVar(value=0.0)
            s = ttk.Scale(rb, from_=-lim, to=lim, variable=v, length=300, command=lambda _x: self.robot_moved())
            s.grid(row=1 + i, column=1, columnspan=4, padx=4, pady=3)
            s.bind("<Double-Button-1>", lambda _e, vv=v: (vv.set(0.0), self.robot_moved()))
            lab = ttk.Label(rb, text="0.000 " + un, width=12)
            lab.grid(row=1 + i, column=5)
            m = ttk.Label(rb, text="medido: -", width=22)
            m.grid(row=1 + i, column=6, sticky="w")
            self.rv.append(v); self.rv_lab.append((lab, un)); self.rv_meas.append(m)
        ttk.Label(root, text="Doble clic en un slider lo pone en 0. Si el HMI se cierra, el firmware frena solo a los 600 ms.",
                  foreground="gray").pack(pady=(0, 6))
        self.log = tk.Text(root, height=5, state="disabled", font=("Consolas", 9))
        self.log.pack(fill="x", padx=8, pady=(0, 8))
        root.bind("<space>", lambda _e: self.estop())
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.mode_changed()
        self.root.after(100, self.tick)

    # ---- util ----
    def say(self, txt):
        self.log.configure(state="normal")
        self.log.insert("end", txt + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def write(self, s):
        if self.ser:
            try:
                with self.lock:
                    self.ser.write(s.encode("ascii"))
            except Exception as e:
                self.say("ERROR serie: %s" % e)
                self.disconnect()

    # ---- conexion ----
    def toggle_conn(self):
        self.disconnect() if self.ser else self.connect()

    def connect(self):
        try:
            self.ser = serial.Serial(self.port.get(), 115200, timeout=0)
        except Exception as e:
            self.say("No pude abrir %s: %s (cierra fwconsole.py u otro programa)" % (self.port.get(), e))
            return
        self.btn_conn.configure(text="Desconectar")
        self.status.configure(text="conectado " + self.port.get(), foreground="green")
        self.write("\r")
        self.write("stop\r")

    def disconnect(self):
        if self.ser:
            try:
                self.ser.write(b"stop\r")
                self.ser.close()
            except Exception:
                pass
        self.ser = None
        self.arm.set(False)
        self.armed = False
        self.btn_conn.configure(text="Conectar")
        self.status.configure(text="desconectado", foreground="gray")

    def close(self):
        self.disconnect()
        self.root.destroy()

    # ---- control ----
    def mode_changed(self):
        pi = self.mode.get() == "p"
        lim = PI_MAX if pi else DUTY_MAX
        if not pi:
            self.follow.set(False)
        for i, (v, s) in enumerate(self.sl):
            s.configure(from_=-lim, to=lim)
            v.set(0.0)
            self.slider_moved(i)
        self.mag_lab.configure(text=self._mag_txt())

    def slider_moved(self, i):
        v = self.sl[i][0].get()
        self.val[i].configure(text=("%.2f" % v) if self.mode.get() == "p" else "%d" % round(v))

    def arm_changed(self):
        self.armed = bool(self.arm.get())
        if not self.armed:
            self.zero_all()
            self.write("stop\r")

    def geometry(self):
        try:
            g = [float(self.geo[k].get()) for k in ("r", "lx", "ly")]
            if min(g) <= 0:
                raise ValueError
            return g
        except ValueError:
            return None

    def robot_moved(self):
        for v, (lab, un) in zip(self.rv, self.rv_lab):
            lab.configure(text="%.3f %s" % (v.get(), un))
        if not self.follow.get():
            return
        if self.mode.get() != "p":
            self.follow.set(False)
            self.say("La cinematica solo funciona en modo PI (rad/s)")
            return
        g = self.geometry()
        if g is None:
            self.follow.set(False)
            self.say("r, lx y ly deben ser numeros positivos")
            return
        w = inversa(self.rv[0].get(), self.rv[1].get(), self.rv[2].get(), *g)
        m = max(abs(x) for x in w)
        if m > PI_MAX:                       # conserva la direccion, como el firmware
            w = [x * PI_MAX / m for x in w]
            self.prof_lab.configure(text="velocidad recortada a %.1f rad/s" % PI_MAX, foreground="#b9770e")
        else:
            self.prof_lab.configure(text="cinematica", foreground="black")
        for i in range(4):
            self.sl[i][0].set(w[i])
            self.slider_moved(i)

    def robot_measured(self, w):
        g = self.geometry()
        if g is None:
            return
        vx, vy, wz = directa(w, *g)
        for m, v, un in zip(self.rv_meas, (vx, vy, wz), ("m/s", "m/s", "rad/s")):
            m.configure(text="medido: %+.3f %s" % (v, un))

    def _mag_txt(self):
        return ("%.2f rad/s" % self.mag.get()) if self.mode.get() == "p" else ("duty %d" % self._mag_duty())

    def _mag_duty(self):
        return int(round(self.mag.get() / PI_MAX * DUTY_MAX))

    def apply_profile(self, pat, nombre):
        """Pone los 4 sliders segun el patron; hay que tener HABILITAR marcado para que se muevan."""
        self.follow.set(False)
        m = self.mag.get() if self.mode.get() == "p" else self._mag_duty()
        for i in range(4):
            self.sl[i][0].set(pat[i] * m)
            self.slider_moved(i)
        self.prof_lab.configure(text="perfil: " + nombre, foreground="black")

    def zero_one(self, i):
        self.sl[i][0].set(0.0)
        self.slider_moved(i)

    def zero_all(self):
        for i in range(4):
            self.zero_one(i)

    def estop(self):
        self.arm.set(False)
        self.armed = False
        self.zero_all()
        self.write("stop\r")
        self.say("PARO")

    def tick(self):
        if self.ser:
            if self.armed:
                pi = self.mode.get() == "p"
                vals = [self.sl[i][0].get() for i in range(4)]
                args = " ".join(("%.2f" % x) if pi else str(int(round(x))) for x in vals)
                self.write("jog %s %s\r" % ("p" if pi else "d", args))
            try:
                data = self.ser.read(4096).decode("ascii", "replace")
            except Exception:
                data = ""
            self.rx_buf += data
            while "\n" in self.rx_buf:
                line, self.rx_buf = self.rx_buf.split("\n", 1)
                line = line.strip().lstrip("> ")
                if line.startswith("J,"):
                    f = line.split(",")
                    if len(f) == 13:
                        for i in range(4):
                            self.meas[i].configure(text=f[1 + i])
                            self.dut[i].configure(text=f[5 + i])
                            self.tk_[i].configure(text=f[9 + i])
                        try:
                            self.robot_measured([float(x) for x in f[1:5]])
                        except ValueError:
                            pass
                elif line and not line.startswith("#"):
                    self.say(line)
                    if line.startswith("STOP") and self.armed:
                        self.arm.set(False)
                        self.armed = False
        self.root.after(100, self.tick)


def detectar_puerto():
    """Busca la FRDM (OpenSDA, VID 0x1357) entre los puertos serie. Si no la ve, usa un valor por omision."""
    for p in list_ports.comports():
        if p.vid == 0x1357 or "OpenSDA" in (p.description or ""):
            return p.device
    return "COM7" if sys.platform.startswith("win") else "/dev/ttyACM0"


def main():
    port = sys.argv[1] if len(sys.argv) > 1 else detectar_puerto()
    root = tk.Tk()
    App(root, port)
    root.mainloop()


if __name__ == "__main__":
    main()
