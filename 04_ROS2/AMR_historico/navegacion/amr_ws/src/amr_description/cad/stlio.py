import numpy as np, glob, os
def read_stl(path):
    b = open(path, "rb").read()
    n = int(np.frombuffer(b[80:84], "<u4")[0])
    if 84 + 50 * n == len(b):
        a = np.frombuffer(b[84:], dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), count=n)
        return a["v"].astype(np.float64).reshape(-1, 3)
    # ASCII
    import re
    t = b.decode("latin1")
    v = re.findall(r"vertex\s+(\S+)\s+(\S+)\s+(\S+)", t)
    return np.array(v, dtype=np.float64)
def write_stl(path, V):
    T = V.reshape(-1, 3, 3).astype(np.float32)
    nrm = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); l = np.linalg.norm(nrm, axis=1, keepdims=True); l[l == 0] = 1
    rec = np.zeros(len(T), dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    rec["n"] = nrm / l; rec["v"] = T
    with open(path, "wb") as f:
        f.write(b"stl".ljust(80, b"\0")); f.write(np.uint32(len(T)).tobytes()); f.write(rec.tobytes())
def merge(files):
    return np.vstack([read_stl(f) for f in files])
