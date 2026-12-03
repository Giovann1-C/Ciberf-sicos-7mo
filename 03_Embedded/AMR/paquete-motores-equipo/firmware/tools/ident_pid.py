#!/usr/bin/env python3
"""Identifica el motor a partir de escalones de duty y propone ganancias del PI.

Uso:
    python3 ident_pid.py paso_2000.csv paso_3000.csv paso_4000.csv
Cada archivo es la salida de   step W D MS   de la consola (puede incluir las lineas '#' y 'END').

Modelo: G(s) = K e^(-theta s) / (tau s + 1)   [rad/s por unidad de duty]
Con varios escalones de distinto duty se ajusta  w_ss = K (duty - d0)  y d0 es la zona muerta
(duty que hay que vencer antes de que la rueda gire).

Sintonia (IMC / lambda): kff = 1/K, kp = tau/(K lambda), ki = kp/tau, db = d0,
con lambda = max(tau, 0.08 s) por defecto (robusta frente al retardo y al filtro de la velocidad).
Imprime la linea lista para pegar:  gains kp ki kff db
"""
import argparse
import math
import sys

TS = 0.010           # periodo del lazo del firmware
LPF_ALPHA = 0.35     # filtro de la velocidad (amr_config.h)
# Constante de tiempo equivalente del filtro de primer orden discreto: Ts (1 - a) / a
TAU_FILTRO = TS * (1.0 - LPF_ALPHA) / LPF_ALPHA


def leer(path):
    rows = []
    with open(path, encoding="utf-8", errors="replace") as f:
        for ln in f:
            ln = ln.strip()
            if not ln or ln[0] in "#t>" or ln.startswith(("END", "STOP", "ERR", "OK")):
                continue
            try:
                rows.append([float(x) for x in ln.split(",")])
            except ValueError:
                pass
    return rows


def analizar(rows):
    """rows: t_ms, ticks, w, duty. Devuelve dict con duty, w_ss, tau, theta."""
    t = [r[0] / 1000.0 for r in rows]
    w = [r[2] for r in rows]
    d = [r[3] for r in rows]
    i0 = next((i for i, x in enumerate(d) if x != 0), None)
    if i0 is None:
        raise ValueError("el archivo no tiene escalon (duty siempre 0)")
    duty = d[i0]
    base = sum(w[:max(1, i0)]) / max(1, i0)
    n_ss = max(5, (len(w) - i0) // 4)
    w_ss = sum(w[-n_ss:]) / n_ss - base
    spread = (max(w[-n_ss:]) - min(w[-n_ss:]))
    t0 = t[i0]

    def cruza(frac):
        objetivo = base + frac * w_ss
        for k in range(i0, len(w)):
            if (w_ss > 0 and w[k] >= objetivo) or (w_ss < 0 and w[k] <= objetivo):
                if k == i0:
                    return t[k] - t0
                x0, x1, y0, y1 = t[k - 1], t[k], w[k - 1], w[k]
                return (x0 + (objetivo - y0) * (x1 - x0) / (y1 - y0 if y1 != y0 else 1e-9)) - t0
        return None

    t63 = cruza(0.632)
    t10 = cruza(0.10)
    t28 = cruza(0.283)
    if t63 is None:
        raise ValueError("la rueda no llego al 63 %% del valor final: sube la duracion o el duty")
    # dos puntos (28.3 % y 63.2 %) separan retardo de constante de tiempo: tau = 1.5 (t63 - t28)
    if t28 is not None and t63 > t28:
        tau_med = 1.5 * (t63 - t28)
        theta_med = max(0.0, t63 - tau_med)
    else:
        tau_med, theta_med = t63, 0.0
    tau = max(0.005, tau_med - TAU_FILTRO)      # quita el filtro de velocidad del firmware
    theta = theta_med
    return dict(duty=duty, w_ss=w_ss, tau=tau, theta=theta, ruido=spread, t10=t10)


def regresion(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx == 0:
        return None
    k = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    return k, my - k * mx


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("archivos", nargs="+")
    ap.add_argument("--lambda", dest="lam", type=float, default=None, help="constante de tiempo deseada en lazo cerrado [s]")
    a = ap.parse_args()

    res = []
    for p in a.archivos:
        try:
            r = analizar(leer(p))
        except ValueError as e:
            print("%s: %s" % (p, e)); continue
        res.append(r)
        print("%-24s duty=%6d  w_ss=%7.3f rad/s  K=%.3e  tau=%.3f s  retardo=%.3f s  (ruido %.3f rad/s)" % (
            p, r["duty"], r["w_ss"], r["w_ss"] / r["duty"], r["tau"], r["theta"], r["ruido"]))
    if not res:
        sys.exit(1)

    if len(res) >= 2 and len({r["duty"] for r in res}) >= 2:
        k, b = regresion([r["duty"] for r in res], [r["w_ss"] for r in res])
        d0 = -b / k if k else 0.0
        print("\najuste w_ss = K (duty - d0):  K = %.3e rad/s por duty,  zona muerta d0 = %.0f duty" % (k, d0))
        if d0 < 0:
            d0 = 0.0
    else:
        k = res[0]["w_ss"] / res[0]["duty"]
        d0 = 0.0
        print("\n(un solo escalon: sin zona muerta; haz 2 o 3 escalones de distinto duty para medirla)")

    tau = sorted(r["tau"] for r in res)[len(res) // 2]
    theta = sorted(r["theta"] for r in res)[len(res) // 2]
    lam = a.lam if a.lam else max(tau, 0.08)
    kff = 1.0 / k
    kp = tau / (k * lam)
    ki = kp / tau
    print("tau = %.3f s, retardo = %.3f s, lambda = %.3f s" % (tau, theta, lam))
    if theta > 0.3 * lam:
        print("AVISO: el retardo es grande frente a lambda; sube --lambda para no oscilar.")
    print("\nPega en la consola:\ngains %.1f %.1f %.1f %.1f" % (kp, ki, kff, d0))


if __name__ == "__main__":
    main()
