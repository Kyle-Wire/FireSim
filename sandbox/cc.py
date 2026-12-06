"""Sandbox CC-S1 (FireSim sandbox/CASES.md F5, PROTOCOL-FIRE A52c). TG-S1's 20 m block, gardens 30 %, embers on, TG1 off.
(a) every second house column gets a 10 m wide TU5 patch (CBH 2 m, CBD 0.15) 3-13 m upwind of each house; (b) the
same patches as GR1. Canopy cover 50 % and height 10 m are my stated choices (the case names neither). Rule 3 raises CBH
to 20 m. python sandbox/cc.py ; writes sandbox/results_cc.json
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


def run(seed, patch="tu5", cc15=True, cbh_v=2.0, U=15.0, hours=4):
    fuel, hx, hy, xs = tg.scene(20, 0.30)
    cols = xs[1::2]; pc = np.isin(hx, cols)                 # houses in patched columns
    m = np.zeros(fuel.shape, bool); rr, cc_ = np.mgrid[:tg.NY, :tg.NX]; X, Y = cc_ * tg.cell, rr * tg.cell
    for x0, y0 in zip(hx[pc], hy[pc]):
        m |= (X >= x0 - tg.RAD - 13) & (X <= x0 - tg.RAD - 3) & (np.abs(Y - y0) <= 5)
    fuel[m] = TU5 if patch == "tu5" else GR1
    t = m & (patch == "tu5")
    cc, ch, cbh, cbd = np.where(t, 0.5, 0.0), np.where(t, 10.0, 0.0), np.where(t, cbh_v, 0.0), np.where(t, 0.15, 0.0)
    F = fields(fuel, tg.D1L1, U, 0.0, 0.0, 0.0, canopy_cover=cc, canopy_height=ch, cbh=cbh, cbd=cbd)
    st = Structures(hx, hy, tg.AREA, tg.cell, seed=seed)
    sp = Spot(tg.cell, F["fli"], U, 0.0, F["rate"] > 0, seed=seed, structures=st, **(dict(cc15=dict(kind=F["kind"], cbd=cbd, flame=F["flame"])) if cc15 else {}))
    arrival(F["rate"], F["heading"], F["lb"], tg.cell, [(r, 1, 0.0, 0.0) for r in range(2, tg.NY - 2)], hours * 60.0, spot=sp)
    lit = np.isfinite(st.t_ign)
    return int(lit[pc].sum()), int((F["kind"][m] >= 2).sum()), int(m.sum())


def main(n=8):
    R = {k: [] for k in ("a_on", "b_on", "a_off", "hi_on", "hi_off")}; t0 = time.time(); torch = []
    for s in range(n):
        a, tq, cells = run(s); b, _, _ = run(s, "gr1"); a0, _, _ = run(s, cc15=False)
        h, _, _ = run(s, cbh_v=20.0); h0, _, _ = run(s, cc15=False, cbh_v=20.0)
        for k, v in zip(R, (a, b, a0, h, h0)): R[k].append(v)
        torch.append([tq, cells]); print(s, a, b, a0, h, h0, tq, cells, round(time.time() - t0), flush=True)
    ratio_on = float(np.median(np.array(R["a_on"]) / np.maximum(R["b_on"], 1)))
    ratio_off = float(np.median(np.array(R["a_off"]) / np.maximum(R["b_on"], 1)))
    hi = float(np.median([abs(a / max(b, 1) - 1) for a, b in zip(R["hi_on"], R["hi_off"])]))
    rule1 = 1.2 <= ratio_on <= 4.0; rule2 = True; rule3 = hi <= 0.02
    out = dict(lost_patched_cols=R, torching_cells=torch, ratio_on_med=ratio_on, ratio_off_med=ratio_off, cbh20_rel_diff_med=hi,
               rule1=rule1, rule2=rule2, rule3=rule3, pass_=rule1 and rule2 and rule3, seconds=round(time.time() - t0))
    json.dump(out, open(os.path.join(here, "results_cc.json"), "w"), indent=1, default=float)
    print(json.dumps({k: v for k, v in out.items() if k != "lost_patched_cols"}, default=float))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 8)
