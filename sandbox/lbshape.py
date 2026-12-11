"""Sandbox LB-S1 fire shape at high wind (sandbox/CASES.md, rules fixed 10 Dec 2026 before the switch was coded).
python sandbox/lbshape.py [seeds] ; writes sandbox/results_lbshape.json
"""
import os, sys, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from firesim.landscape import fields
from firesim.levelset import arrival
from firesim.embers import Spot
from firesim.structures import Structures
import corridor as C

GR2 = 102; here = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(here, "results_lbshape.json")


def open_field(form):
    ny, nx = 300, 900; fuel = np.full((ny, nx), GR2)
    kw = {} if form is None else dict(lb_form=form)
    F = fields(fuel, C.D1L1, 15.0, 0.0, 0.0, 0.0, **kw)
    arr, _ = arrival(F["rate"], F["heading"], F["lb"], 10.0, [(ny // 2, 50, 0.0, 0.0)], 120.0)
    b = np.isfinite(arr) & (arr <= 120.0)
    rows, cols = np.nonzero(b)
    L = (cols.max() - cols.min() + 1) * 10.0; W = (rows.max() - rows.min() + 1) * 10.0
    return dict(lb_formula=float(np.median(F["lb"])), lb_measured=float(L / W), length_m=L, width_m=W,
                edge=bool(cols.max() >= nx - 2 or rows.min() <= 1 or rows.max() >= ny - 2)), arr


def corridor_dry(form, seed):
    fuel, strip, hx, hy, dist = C.scene(C.SH7)
    rr, cc = np.mgrid[:C.NY, :C.NX]
    sy0, sy1 = (C.MIDY - C.HALF) * C.cell, (C.MIDY + C.HALF + 1) * C.cell
    yc = rr * C.cell + C.cell / 2
    dcell = np.where(yc < sy0, sy0 - yc, np.where(yc > sy1, yc - sy1, 0.0))
    fuel[dcell > 300] = GR2
    keep = dist <= 300; hx, hy = hx[keep], hy[keep]
    kw = {} if form is None else dict(lb_form=form)
    F = fields(fuel, C.D1L1, C.U, 0.0, 0.0, 0.0, **kw)
    st = Structures(hx, hy, C.AREA, C.cell, seed=seed)
    sp = Spot(C.cell, F["fli"], C.U, 0.0, F["rate"] > 0, seed=seed, structures=st)
    r0, c0 = C.MIDY - C.HALF - 15, 20
    br, bc = np.nonzero(F["rate"] > 0); k = np.argmin((br - r0) ** 2 + (bc - c0) ** 2); r0, c0 = int(br[k]), int(bc[k])
    arr, _ = arrival(F["rate"], F["heading"], F["lb"], C.cell, [(r0, c0, 0.0, 0.0)], C.HOURS * 60.0, spot=sp)
    t4 = arr[C.MIDY, min(C.NX - 1, c0 + 400)]
    return dict(burn_far_km2=float((np.isfinite(arr) & (dcell > 500)).sum() * 1e-4), strip_4km_min=float(t4) if np.isfinite(t4) else None)


def main(n=8):
    t0 = time.time()
    o_m5, a_m5 = open_field(None); o_r91, a_r91 = open_field("r91")
    O = {f: open_field(f)[0] for f in ("anderson", "anderson_mph", "fbp_grass")}; O["m5"] = o_m5
    r4 = bool(np.array_equal(np.nan_to_num(a_m5, posinf=-1), np.nan_to_num(a_r91, posinf=-1)))
    rule1 = {k: abs(o["lb_measured"] / o["lb_formula"] - 1) <= 0.20 for k, o in O.items()}
    R = {"m5": [corridor_dry(None, s) for s in range(n)]}
    for f in ("anderson", "anderson_mph", "fbp_grass"):
        R[f] = [corridor_dry(f, s) for s in range(n)]; print(f, round(time.time() - t0), flush=True)
    med = lambda v, f: float(np.median([(r[f] if r[f] is not None else np.inf) for r in R[v]]))
    fm, tm = med("m5", "burn_far_km2"), med("m5", "strip_4km_min")
    arms = {}
    for f in ("anderson", "anderson_mph", "fbp_grass"):
        fl, tl = med(f, "burn_far_km2"), med(f, "strip_4km_min")
        r2 = fl <= 0.7 * fm; r3 = abs(tl / tm - 1) <= 0.10
        arms[f] = dict(far_km2=fl, far_ratio=fl / fm if fm else None, strip_min=tl, rule1=rule1[f], rule2=r2, rule3=r3,
                       pass_=bool(rule1[f] and r2 and r3 and r4 and rule1["m5"]), keepable=f != "anderson_mph")
    out = dict(open=O, corridor=R, far_m5=fm, strip_m5=tm, rule1_m5=rule1["m5"], rule4=r4, arms=arms, seconds=round(time.time() - t0))
    json.dump(out, open(OUT, "w"), indent=1, default=float)
    print(json.dumps({k: v for k, v in out.items() if k != "corridor"}, indent=1, default=float))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 8)
