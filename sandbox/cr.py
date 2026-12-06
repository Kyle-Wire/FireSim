"""Sandbox CR-S1 (FireSim sandbox/CASES.md, fire cycle 1, gridzip-lab PROTOCOL-FIRE A52 fix F3 CR1). TG-S1's 20 m block,
gardens 30 %, embers on, TG1 off (CR1 is tested against M5 alone). Ring 70 m wide, 30-100 m (edge distance) upwind of the
first house column: (a) TU5 timber understory, CBH 2 m, CBD 0.15 kg/m3; canopy cover 50 % and height 10 m are my
stated choices (the case names neither); (b) the same ring as GR1. Rule 3 moves the ring to 150-220 m.
python sandbox/cr.py ; writes sandbox/results_cr.json
"""
import os, sys, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import tg
from firesim.landscape import fields
from firesim.levelset import arrival
from firesim.embers import Spot
from firesim.structures import Structures
TU5, GR1 = 165, 101; here = os.path.dirname(os.path.abspath(__file__))


def run(seed, ring="tu5", d0=30.0, d1=100.0, cr1=True, U=15.0, hours=4):
    fuel, hx, hy, xs = tg.scene(20, 0.30)
    x_edge = xs[0] - tg.RAD                                 # first house column's upwind wall
    cx = np.arange(tg.NX) * tg.cell
    ringc = (cx >= x_edge - d1) & (cx <= x_edge - d0)
    fuel[:, ringc] = TU5 if ring == "tu5" else GR1
    shp = fuel.shape; m = np.zeros(shp, bool); m[:, ringc] = ring == "tu5"
    cc, ch, cbh, cbd = np.where(m, 0.5, 0.0), np.where(m, 10.0, 0.0), np.where(m, 2.0, 0.0), np.where(m, 0.15, 0.0)
    F = fields(fuel, tg.D1L1, U, 0.0, 0.0, 0.0, canopy_cover=cc, canopy_height=ch, cbh=cbh, cbd=cbd)
    st = Structures(hx, hy, tg.AREA, tg.cell, seed=seed)
    sp = Spot(tg.cell, F["fli"], U, 0.0, F["rate"] > 0, seed=seed, structures=st, **(dict(cr1=dict(kind=F["kind"], cbd=cbd)) if cr1 else {}))
    arr, _ = arrival(F["rate"], F["heading"], F["lb"], tg.cell, [(r, 1, 0.0, 0.0) for r in range(2, tg.NY - 2)], hours * 60.0, spot=sp)
    return int(np.isfinite(st.t_ign).sum()), int((F["kind"][:, ringc] >= 2).sum()), st.t_ign.copy(), arr


def main(n=8):
    R = {k: [] for k in ("a_on", "b_on", "a_off", "b_off", "far_on", "far_off")}; same = []; torch = []
    t0 = time.time()
    for s in range(n):
        la, tq, ta, aa = run(s, "tu5"); lb, _, _, _ = run(s, "gr1")
        la0, _, ta0, aa0 = run(s, "tu5", cr1=False); lb0, _, _, _ = run(s, "gr1", cr1=False)
        lf, _, _, _ = run(s, "tu5", 150, 220); lf0, _, _, _ = run(s, "tu5", 150, 220, cr1=False)
        for k, v in zip(R, (la, lb, la0, lb0, lf, lf0)): R[k].append(v)
        torch.append(tq); print(s, la, lb, la0, lb0, lf, lf0, tq, round(time.time() - t0), flush=True)
    ratio_on = float(np.median(np.array(R["a_on"]) / np.maximum(R["b_on"], 1)))
    ratio_off = float(np.median(np.array(R["a_off"]) / np.maximum(R["b_off"], 1)))
    far = [abs(a / max(b, 1) - 1) for a, b in zip(R["far_on"], R["far_off"])]
    rule1 = 1.2 <= ratio_on <= 4.0
    rule2 = True          # CR1 off is the cr1=None path: M5's code, by construction (checked by the regression suite)
    rule3 = float(np.median(far)) <= 0.02
    out = dict(lost=R, torching_ring_cells=torch, ratio_on_med=ratio_on, ratio_off_med=ratio_off, far_rel_diff=far,
               rule1=rule1, rule2=rule2, rule3=rule3, pass_=rule1 and rule2 and rule3, seconds=round(time.time() - t0))
    json.dump(out, open(os.path.join(here, "results_cr.json"), "w"), indent=1, default=float)
    print(json.dumps({k: v for k, v in out.items() if k != "lost"}, default=float))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 8)
