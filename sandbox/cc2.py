"""Sandbox CC-S2 rule 1 (FireSim sandbox/CASES.md cycle 2, PROTOCOL-FIRE A55 F5b CC30): does M5 underweight a torching
30 m canopy edge? TG-S1's 20 m block with fuel on 30 m blocks (each 3 x 3 solver cells of 10 m). For every house
column, the 30 m block column whose downwind edge is nearest 5 m upwind of the house wall is TU5 (CBH 2 m, CBD 0.15,
cover 50 %, height 10 m: cover and height are my choices) for every second house column and GR1 for the others.
The rest of the town is FBFM 91 with gardens on 30 m blocks (30 %, GR1/TL1, blocks holding a house centre excluded;
my choice, the case does not say). Embers on, TG1 off, wind 15 m/s, 4 h, 8 seeds. Rule 1: houses lost in canopy
columns / grass columns < 1.2 with CC30 off (M5); if >= 1.2 F5b stays out and nothing more runs.
Note: M5's flame step already reads the cell's final (crown-including) fireline intensity (landscape.fields `fli`).
python sandbox/cc2.py ; writes sandbox/results_cc2.json
"""
import os, sys, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import tg
from firesim.landscape import fields
from firesim.levelset import arrival
from firesim.embers import Spot
from firesim.structures import Structures
TU5, GR1, TL1, GR2 = 165, 101, 181, 102; here = os.path.dirname(os.path.abspath(__file__))


def scene(cbh_v=2.0):
    _, hx, hy, xs = tg.scene(20, 0.0)
    nb_y, nb_x = tg.NY // 3, tg.NX // 3; e30 = tg.EDGE // 3 + 1          # 30 m blocks; town from block 34 (1020 m)
    blk = np.full((nb_y, nb_x), 91); blk[:, :e30] = GR2
    rng = np.random.default_rng(0); u = rng.random(blk.shape); half = rng.random(blk.shape) < 0.5
    occ = np.zeros(blk.shape, bool); occ[(hy // 30).astype(int), (hx // 30).astype(int)] = True
    gard = (np.arange(nb_x)[None, :] >= e30) & ~occ & (u < 0.30)
    blk[gard & half] = GR1; blk[gard & ~half] = TL1
    canopy = np.zeros(blk.shape, bool); colkind = {}
    for i, x0 in enumerate(xs):
        target = x0 - tg.RAD - 5.0                                      # downwind edge of the block at x = 30 (j + 1)
        j = int(round(target / 30.0)) - 1
        if j < e30: continue
        is_c = i % 2 == 0
        blk[:, j] = TU5 if is_c else GR1; canopy[:, j] = is_c; colkind[float(x0)] = is_c
    up = lambda a: np.repeat(np.repeat(a, 3, 0), 3, 1)
    fuel, cm = up(blk), up(canopy)
    return fuel, cm, hx, hy, colkind


def run(seed, cbh_v=2.0, U=15.0):
    fuel, cm, hx, hy, colkind = scene()
    cc, ch, cbh, cbd = np.where(cm, 0.5, 0.), np.where(cm, 10., 0.), np.where(cm, cbh_v, 0.), np.where(cm, 0.15, 0.)
    F = fields(fuel, tg.D1L1, U, 0.0, 0.0, 0.0, canopy_cover=cc, canopy_height=ch, cbh=cbh, cbd=cbd)
    st = Structures(hx, hy, tg.AREA, tg.cell, seed=seed)
    sp = Spot(tg.cell, F["fli"], U, 0.0, F["rate"] > 0, seed=seed, structures=st)
    arrival(F["rate"], F["heading"], F["lb"], tg.cell, [(r, 1, 0.0, 0.0) for r in range(2, tg.NY - 2)], 240.0, spot=sp)
    lit = np.isfinite(st.t_ign)
    c = np.array([colkind.get(float(x), None) is True for x in hx]); g = np.array([colkind.get(float(x), None) is False for x in hx])
    return int(lit[c].sum()), int(lit[g].sum()), int(c.sum()), int(g.sum()), int((F["kind"][cm] >= 2).sum())


if __name__ == "__main__":
    t0 = time.time(); rows = []
    for s in range(8):
        rows.append(run(s)); print(s, rows[-1], round(time.time() - t0), flush=True)
    r = np.array(rows, float); ratio = float(np.median((r[:, 0] / r[:, 2]) / np.maximum(r[:, 1] / r[:, 3], 1e-9)))
    out = dict(rows=rows, cols="lost_canopy, lost_grass, n_canopy, n_grass, torching_cells", ratio_off_med=ratio,
               rule1=ratio < 1.2, note="rule 1 false = F5b stays out, no further run (CASES.md)", seconds=round(time.time() - t0))
    json.dump(out, open(os.path.join(here, "results_cc2.json"), "w"), indent=1); print(out)
