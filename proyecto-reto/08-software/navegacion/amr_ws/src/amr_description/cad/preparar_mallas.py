"""Convierte las mallas STL exportadas de SolidWorks a mallas de URDF y calcula inercias.

Entrada (carpeta RAW, exportada con la API de SolidWorks desde Chasis_ruedas.SLDASM, en mm y en el
marco GLOBAL del ensamble: X izquierda, Y arriba, Z adelante):
    chasis_raw*.STL     chasis SIN ruedas (un STL por pieza)
    wA_global/*.STL     rueda tipo A (Mecanum_wheels_v7), tal como esta en la esquina trasera-izquierda
    wB_global/*.STL     rueda tipo B (MirrorMecanum_wheels_v7), esquina delantera-izquierda
    masas_solidworks.json  masa / inercia por IMassProperty (marco AMR_CENTER)

Salida: ../meshes/{base_link,wheel_A,wheel_B}.stl en METROS y convencion ROS (REP-103),
con el origen del link ya aplicado, y cad_params.json con los numeros que usa el xacro.

Cambio de marco SolidWorks -> ROS:  x_ros = z_sw (adelante), y_ros = x_sw (izquierda), z_ros = y_sw (arriba)
    M = [[0,0,1],[1,0,0],[0,1,0]]   (det = +1, rotacion propia: no invierte las caras)

Uso:  python preparar_mallas.py <carpeta_raw>
"""
import glob
import json
import os
import sys

import numpy as np

from stlio import merge, write_stl

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(AQUI, "..", "meshes")

M = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]], float)

# AMR_CENTER en el marco global del ensamble [mm] (sistema de coordenadas del CAD)
C_AMR = np.array([675.27005, 911.44509, 1267.06261])
# Centro de las ruedas respecto de AMR_CENTER, marco SW [mm] (promedio de las 4; ver README)
WX, WY, WZ = 199.3, -32.17, 257.57          # |x| lateral, y vertical, |z| longitudinal
C_EJE = C_AMR + np.array([0.0, WY, 0.0])    # origen de base_link: AMR_CENTER bajado a la altura del eje


def a_ros(V_mm, origen_mm):
    return ((V_mm - origen_mm) / 1000.0) @ M.T


def tensor_ros(I_sw_solidworks):
    """SolidWorks entrega los productos de inercia con signo opuesto al tensor de URDF."""
    I = np.array(I_sw_solidworks, float)
    T = -I
    np.fill_diagonal(T, np.diag(I))
    return M @ T @ M.T


def main(raw):
    masas = json.load(open(os.path.join(AQUI, "masas_solidworks.json")))
    os.makedirs(SALIDA, exist_ok=True)
    p = {}

    # --- chasis: origen en AMR_CENTER bajado a la altura del eje de las ruedas
    V = merge(glob.glob(os.path.join(raw, "chasis_raw*.STL")))
    Vr = a_ros(V, C_EJE)
    write_stl(os.path.join(SALIDA, "base_link.stl"), Vr)
    p["base_bbox_min"], p["base_bbox_max"] = Vr.min(0).round(4).tolist(), Vr.max(0).round(4).tolist()
    m = masas["chasis_sin_ruedas"]
    com_sw_mm = (np.array(m["com"]) * 1000.0)             # relativo a AMR_CENTER, marco SW
    com_ros = ((com_sw_mm - np.array([0, WY, 0])) / 1000.0) @ M.T   # relativo al origen de base_link
    p["base_mass"] = m["mass"]
    p["base_com"] = com_ros.round(5).tolist()
    p["base_inertia"] = tensor_ros(m["I0"]).round(6).tolist()

    # --- ruedas: origen en el centro de la rueda
    for tag, raw_dir, signo_z in [("A", "wA_global", -1), ("B", "wB_global", +1)]:
        V = merge(glob.glob(os.path.join(raw, raw_dir, "*.STL")))
        centro = C_AMR + np.array([WX, WY, signo_z * WZ])
        Vr = a_ros(V, centro)
        write_stl(os.path.join(SALIDA, f"wheel_{tag}.stl"), Vr)
        ext = Vr.max(0) - Vr.min(0)
        rad = np.hypot(Vr[:, 0], Vr[:, 2]).max()
        p[f"wheel_{tag}_extent"] = ext.round(4).tolist()
        p[f"wheel_{tag}_radio_max"] = round(float(rad), 4)
        p[f"wheel_{tag}_centro_malla"] = ((Vr.min(0) + Vr.max(0)) / 2).round(5).tolist()
    mw = masas["rueda_A"]
    p["wheel_mass"] = mw["mass"]
    p["wheel_inertia"] = tensor_ros(mw["I0"]).round(6).tolist()

    json.dump(p, open(os.path.join(AQUI, "cad_params.json"), "w"), indent=1)
    print(json.dumps(p, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
