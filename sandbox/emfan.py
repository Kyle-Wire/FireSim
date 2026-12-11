"""Sandbox EM-S1 ember fan width (sandbox/CASES.md, rules fixed before coding)."""
import os, sys, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from firesim.landscape import fields
from firesim.levelset import arrival
from firesim.embers import Spot
from firesim.structures import Structures
import corridor as C
GR2 = 102; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results_emfan.json")

def run(sig, seed):
    fuel, strip, hx, hy, dist = C.scene(C.SH7)
    rr, cc = np.mgrid[:C.NY, :C.NX]; sy0, sy1 = (C.MIDY - C.HALF) * C.cell, (C.MIDY + C.HALF + 1) * C.cell
    yc = rr * C.cell + C.cell / 2; dcell = np.where(yc < sy0, sy0 - yc, np.where(yc > sy1, yc - sy1, 0.0))
    fuel[dcell > 300] = GR2; keep = dist <= 300; hx, hy = hx[keep], hy[keep]
    F = fields(fuel, C.D1L1, C.U, 0.0, 0.0, 0.0)
    st = Structures(hx, hy, C.AREA, C.cell, seed=seed)
    sp = Spot(C.cell, F["fli"], C.U, 0.0, F["rate"] > 0, seed=seed, structures=st, **({} if sig is None else dict(sig_theta=sig)))
    r0, c0 = C.MIDY - C.HALF - 15, 20
    br, bc = np.nonzero(F["rate"] > 0); k = np.argmin((br - r0) ** 2 + (bc - c0) ** 2); r0, c0 = int(br[k]), int(bc[k])
    arr, _ = arrival(F["rate"], F["heading"], F["lb"], C.cell, [(r0, c0, 0.0, 0.0)], C.HOURS * 60.0, spot=sp)
    t4 = arr[C.MIDY, min(C.NX - 1, c0 + 400)]
    return dict(far=float((np.isfinite(arr) & (dcell > 500)).sum() * 1e-4), strip=float(t4) if np.isfinite(t4) else np.inf)

t0 = time.time(); R = {str(s): [run(s, k) for k in range(8)] for s in (None, 0.1, 0.05)}
med = lambda v, f: float(np.median([r[f] for r in R[v]]))
out = dict(runs=R, med={v: dict(far=med(v, "far"), strip=med(v, "strip")) for v in R})
out["pass_"] = bool(med("0.1", "far") <= 0.7 * med("None", "far") and abs(med("0.1", "strip") / med("None", "strip") - 1) <= 0.10)
out["seconds"] = round(time.time() - t0); json.dump(out, open(OUT, "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "runs"}, indent=1))
