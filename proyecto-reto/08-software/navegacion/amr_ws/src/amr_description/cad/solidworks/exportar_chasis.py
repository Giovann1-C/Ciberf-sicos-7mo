import os, sys
import win32com.client as w
from win32com.client import VARIANT
import pythoncom as pc

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "raw")
sw = w.GetActiveObject("SldWorks.Application")
doc = sw.ActiveDoc
def val(x): return x() if callable(x) else x

def save_stl(model, path):
    if os.path.exists(path): os.remove(path)
    nul = VARIANT(pc.VT_DISPATCH, None)
    err = VARIANT(pc.VT_BYREF | pc.VT_I4, 0)
    wrn = VARIANT(pc.VT_BYREF | pc.VT_I4, 0)
    ok = model.Extension.SaveAs3(path, 0, 1, nul, nul, err, wrn)
    print("  SaveAs3 ->", ok, "err", err.value, "warn", wrn.value,
          "| existe:", os.path.exists(path), os.path.getsize(path) if os.path.exists(path) else 0)
    return ok

root = doc.GetComponents(True)[0]
kids = {c.Name2.split("/")[-1]: c for c in val(root.GetChildren)}
wheels = ["Mecanum_wheels_v7-1", "Mecanum_wheels_v7-2", "MirrorMecanum_wheels_v7-5", "MirrorMecanum_wheels_v7-6"]

# 1) Chasis sin ruedas (oculta y restaura)
prev = {n: kids[n].Visible for n in wheels}
print("Visible previo:", prev)
try:
    for n in wheels: kids[n].Visible = 0
    print("Chasis sin ruedas:")
    save_stl(doc, os.path.join(OUT, "chasis_raw.stl"))
finally:
    for n, v in prev.items(): kids[n].Visible = v
    print("Visible restaurado:", {n: kids[n].Visible for n in wheels})

# (Las ruedas se exportan con exportar_ruedas.py. NO exportar desde comp.GetModelDoc2: tumba SolidWorks.)
