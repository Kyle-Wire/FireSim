"""Sandbox COR-S2 "irrigated valley fields" (sandbox/CASES.md, rules fixed 10 Dec 2026 before coding).
python sandbox/corridor2.py [seeds] ; writes sandbox/results_corridor2.json
"""
import os, sys, json, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from firesim.landscape import fields
from firesim.levelset import arrival
from firesim.embers import Spot
from firesim.structures import Structures
import corridor as C

GR2 = 102; here = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(here, "results_corridor2.json")


def run(green_on, seed):
    fuel, strip, hx, hy, dist = C.scene(C.SH7)
    rr, cc = np.mgrid[:C.NY, :C.NX]
    sy0, sy1 = (C.MIDY - C.HALF) * C.cell, (C.MIDY + C.HALF + 1) * C.cell
    yc = rr * C.cell + C.cell / 2
    dcell = np.where(yc < sy0, sy0 - yc, np.where(yc > sy1, yc - sy1, 0.0))
    field = dcell > 300
    fuel[field] = GR2
    keep = dist <= 300; hx, hy, dist = hx[keep], hy[keep], dist[keep]
    green = field if green_on else None
    F = fields(fuel, C.D1L1, C.U, 0.0, 0.0, 0.0, green=green)
    st = Structures(hx, hy, C.AREA, C.cell, seed=seed)
    sp = Spot(C.cell, F["fli"], C.U, 0.0, F["rate"] > 0, seed=seed, structures=st,
              **(dict(green=green, p_ign_green=0.0) if green_on else {}))
    r0, c0 = C.MIDY - C.HALF - 15, 20
    br, bc = np.nonzero(F["rate"] > 0); k = np.argmin((br - r0) ** 2 + (bc - c0) ** 2); r0, c0 = int(br[k]), int(bc[k])
    arr, _ = arrival(F["rate"], F["heading"], F["lb"], C.cell, [(r0, c0, 0.0, 0.0)], C.HOURS * 60.0, spot=sp)
    burnt = np.isfinite(arr)
    lit = np.isfinite(st.t_ign); t4 = arr[C.MIDY, min(C.NX - 1, c0 + 400)]
    return dict(burn_far_km2=float((burnt & (dcell > 500)).sum() * C.cell ** 2 / 1e6),
                burn_km2=float(burnt.sum() * C.cell ** 2 / 1e6),
                strip_4km_min=float(t4) if np.isfinite(t4) else None,
                lost_near=float(lit[dist <= 200].mean()), houses=int(len(hx)), spots=sp.n_spots)


def main(n=8):
    t0 = time.time(); R = {"a": [run(False, s) for s in range(n)]}; print("a", round(time.time() - t0), flush=True)
    R["b"] = [run(True, s) for s in range(n)]
    med = lambda v, f: float(np.median([(r[f] if r[f] is not None else np.inf) for r in R[v]]))
    fa, fb = med("a", "burn_far_km2"), med("b", "burn_far_km2")
    r1 = fb <= 0.10 * fa if fa > 0 else False
    r2 = med("b", "strip_4km_min") <= C.HOURS * 60
    r3 = med("b", "lost_near") >= 0.25
    out = dict(runs=R, rule1=r1, rule2=r2, rule3=r3, pass_=r1 and r2 and r3,
               med={v: {f: med(v, f) for f in ("burn_far_km2", "burn_km2", "strip_4km_min", "lost_near")} for v in R},
               seconds=round(time.time() - t0))
    json.dump(out, open(OUT, "w"), indent=1, default=float)
    print(json.dumps({k: v for k, v in out.items() if k != "runs"}, indent=1, default=float))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 8)
