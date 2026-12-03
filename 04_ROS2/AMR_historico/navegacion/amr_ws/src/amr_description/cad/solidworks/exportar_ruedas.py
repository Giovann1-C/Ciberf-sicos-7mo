import os, sys
import win32com.client as w
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "raw")
sw = w.GetActiveObject("SldWorks.Application")
path = r"C:\Users\rodri\Documents\CAD_y_Diseno\solid\7° semestre\AMR\Chasis_ruedas.SLDASM"
r = sw.OpenDoc6(path, 2, 3, "", 0, 0)       # asm, silent | solo lectura
doc = r[0] if isinstance(r, tuple) else r
print("abierto:", doc is not None, r[1:] if isinstance(r, tuple) else "", flush=True)
asm = w.CastTo(doc, "IAssemblyDoc")
root = asm.GetComponents(True)[0]
kids = {c.Name2.split("/")[-1]: c for c in root.GetChildren}
prev = {n: c.Visible for n, c in kids.items()}
print("hijos:", len(kids), flush=True)
try:
    for tag, target in [("wA_global", "Mecanum_wheels_v7-2"), ("wB_global", "MirrorMecanum_wheels_v7-5")]:
        d = os.path.join(OUT, tag); os.makedirs(d, exist_ok=True)
        for n, c in kids.items():
            c.Visible = 1 if n == target else 0
        r2 = doc.Extension.SaveAs3(os.path.join(d, "w.stl"), 0, 1, None, None, 0, 0)
        print(tag, target, "->", r2, "| archivos:", len(os.listdir(d)), flush=True)
finally:
    for n, v in prev.items():
        kids[n].Visible = v
    print("visibilidad restaurada", flush=True)
