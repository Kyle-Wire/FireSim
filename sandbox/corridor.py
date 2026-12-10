"""Sandbox COR-S1 "valley corridor" (sandbox/CASES.md, rules fixed 10 Dec 2026 before this was coded).
python sandbox/corridor.py [seeds] ; writes sandbox/results_corridor.json
"""
import os, sys, json, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from scipy.spatial import cKDTree
from firesim.landscape import fields
from firesim.levelset import arrival
from firesim.embers import Spot
from firesim.structures import Structures, FLAME, EMBER, NEIGHBOUR

D1L1 = (0.03, 0.04, 0.05, 0.30, 0.60); SH7, TOWN = 147, 91; cell = 10.0
AREA = 150.0; RAD = np.sqrt(AREA / np.pi); NY, NX = 260, 500; MIDY = NY // 2; HALF = 2   # strip rows MIDY-2..MIDY+2 = 50 m
U = 15.0; HOURS = 4
here = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(here, "results_corridor.json")


def scene(strip_fuel):
    fuel = np.full((NY, NX), TOWN)
    strip = np.zeros((NY, NX), bool); strip[MIDY - HALF:MIDY + HALF + 1, :] = True
    fuel[strip] = strip_fuel
    pitch = 2 * RAD + 10.0
    xs = np.arange(RAD + 5, NX * cell - RAD, pitch); ys = np.arange(RAD + 5, NY * cell - RAD, pitch)
    gx, gy = np.meshgrid(xs, ys); hx, hy = gx.ravel(), gy.ravel()
    sy0, sy1 = (MIDY - HALF) * cell, (MIDY + HALF + 1) * cell
    keep = (hy + RAD < sy0) | (hy - RAD > sy1)           # no house on the strip
    hx, hy = hx[keep], hy[keep]
    dist = np.where(hy < sy0, sy0 - hy, hy - sy1)         # centre to strip edge, m
    return fuel, strip, hx, hy, dist


def run(variant, seed):
    strip_fuel = TOWN if variant == "b" else SH7
    fuel, strip, hx, hy, dist = scene(strip_fuel)
    F = fields(fuel, D1L1, U, 0.0, 0.0, 0.0)
    st = Structures(hx, hy, AREA, cell, seed=seed)
    sp = Spot(cell, F["fli"], U, 0.0, F["rate"] > 0, seed=seed, structures=st)
    r0, c0 = MIDY - HALF - 15, 20                       # 150 m beside the strip edge, 200 m from the upwind end
    if variant == "a":                                  # FL2 rule: nearest burnable cell
        br, bc = np.nonzero(F["rate"] > 0)
        k = np.argmin((br - r0) ** 2 + (bc - c0) ** 2); r0, c0 = int(br[k]), int(bc[k])
    arr, _ = arrival(F["rate"], F["heading"], F["lb"], cell, [(r0, c0, 0.0, 0.0)], HOURS * 60.0, spot=sp)
    lit = np.isfinite(st.t_ign)
    sa = arr[MIDY, :]; burnt_cols = np.nonzero(np.isfinite(sa))[0]
    reach_m = float(burnt_cols.max() * cell - c0 * cell) if len(burnt_cols) else 0.0
    near, far = dist <= 200, dist > 1000
    t4 = sa[min(NX - 1, c0 + 400)]
    return dict(reach_m=reach_m, strip_4km_min=float(t4) if np.isfinite(t4) else None,
                pace_m_min=float(reach_m / np.nanmax(sa[burnt_cols])) if len(burnt_cols) and np.nanmax(sa[burnt_cols]) > 0 else 0.0,
                houses=int(len(hx)), lost=int(lit.sum()), lost_all=float(lit.mean()),
                lost_near=float(lit[near].mean()), lost_far=float(lit[far].mean()),
                lost_200_500=float(lit[(dist > 200) & (dist <= 500)].mean()),
                lost_500_1000=float(lit[(dist > 500) & (dist <= 1000)].mean()),
                escaped=bool(lit.sum() > 0 or len(burnt_cols) > 1),
                cause={k: int((st.cause == v).sum()) for k, v in (("flame", FLAME), ("ember", EMBER), ("neighbour", NEIGHBOUR))},
                spots=sp.n_spots, ign=[r0, c0])


def main(n=8):
    t0 = time.time(); R = {}
    for v in ("a", "b", "c"):
        R[v] = []
        for s in range(n):
            R[v].append(run(v, s)); print(v, s, {k: R[v][-1][k] for k in ("reach_m", "lost_near", "lost_far", "lost_all")}, round(time.time() - t0), "s", flush=True)
    med = lambda v, f: float(np.median([(r[f] if r[f] is not None else np.inf) for r in R[v]]))
    r1 = med("a", "strip_4km_min") <= HOURS * 60
    r2 = med("a", "lost_near") >= 0.25
    r3 = med("a", "lost_far") <= 0.05
    r4 = med("b", "lost_all") <= 0.01
    out = dict(runs=R, rule1=r1, rule2=r2, rule3=r3, rule4=r4, pass_=r1 and r2 and r3 and r4,
               med={v: {f: med(v, f) for f in ("reach_m", "strip_4km_min", "pace_m_min", "lost_near", "lost_200_500", "lost_500_1000", "lost_far", "lost_all")} for v in R},
               c_escaped=sum(r["escaped"] for r in R["c"]), seconds=round(time.time() - t0))
    json.dump(out, open(OUT, "w"), indent=1, default=float)
    print(json.dumps({k: v for k, v in out.items() if k != "runs"}, indent=1, default=float))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 8)
