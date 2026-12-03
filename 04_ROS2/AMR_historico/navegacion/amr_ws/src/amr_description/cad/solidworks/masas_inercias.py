import os, json
import numpy as np
import win32com.client as w
sw = w.GetActiveObject("SldWorks.Application")
def g(o, n):
    a = getattr(o, n); return a() if callable(a) and not hasattr(a, "_oleobj_") else a
r = sw.OpenDoc6(r"C:\Users\rodri\Documents\CAD_y_Diseno\solid\7° semestre\AMR\Chasis_ruedas.SLDASM", 2, 3, "", 0, 0)
doc = r[0]
print("doc:", g(doc, "GetPathName"), flush=True)
asm = w.CastTo(doc, "IAssemblyDoc")
root = asm.GetComponents(True)[0]
kids = {c.Name2.split("/")[-1]: c for c in root.GetChildren}
prev = {n: c.Visible for n, c in kids.items()}
ext = doc.Extension
xf = ext.GetCoordinateSystemTransformByName("AMR_CENTER")
C = np.array(xf.ArrayData[9:12])            # m
print("AMR_CENTER [m]:", C, flush=True)
res = {}
def props(tag):
    mp = ext.CreateMassProperty2()
    try: mp.IncludeHiddenBodiesOrComponents = False
    except Exception as e: print("  (sin IncludeHidden)", e)
    mp.SetCoordinateSystem(xf)
    mp.UseSystemUnits = True
    _ = mp.Recalculate
    m = mp.Mass; com = np.array(mp.CenterOfMass)
    I0 = np.array(mp.GetMomentOfInertia(0)).reshape(3, 3)
    I1 = np.array(mp.GetMomentOfInertia(1)).reshape(3, 3)
    vol = mp.Volume
    # comprobacion parallel-axis: I_out = I_com + m(|r|^2 E - r r^T)
    r = com
    chk = I0 + m * (r @ r * np.eye(3) - np.outer(r, r))
    print(f"[{tag}] m={m:.4f} kg  vol={vol*1e6:.1f} cm3  COM(rel AMR_CENTER?)={com.round(4)}", flush=True)
    print("  I(tipo0)=\n", I0.round(6), "\n  I(tipo1)=\n", I1.round(6), "\n  I0 trasladado a origen=\n", chk.round(6), flush=True)
    res[tag] = dict(mass=m, com=com.tolist(), I0=I0.tolist(), I1=I1.tolist(), vol=vol)
try:
    wheels = ["Mecanum_wheels_v7-1", "Mecanum_wheels_v7-2", "MirrorMecanum_wheels_v7-5", "MirrorMecanum_wheels_v7-6"]
    for n in wheels: kids[n].Visible = 0
    props("chasis_sin_ruedas")
    for tag, tgt in [("rueda_A", "Mecanum_wheels_v7-2"), ("rueda_B", "MirrorMecanum_wheels_v7-5")]:
        for n, c in kids.items(): c.Visible = 1 if n == tgt else 0
        props(tag)
finally:
    for n, v in prev.items(): kids[n].Visible = v
    print("visibilidad restaurada", flush=True)
json.dump(res, open("mass.json", "w"), indent=1)
