"""Sandbox U5-U6 of sandbox/CASES.md (protocol A44, answers fixed before this ran, 2 Dec 2026): U1b = town cells burn as
FM9 but embers cannot light them. Same scenes and seeds as U2 and U3 in sandbox/town_u1.py.
python sandbox/town_u1b.py ; writes sandbox/results_town_u1b.json
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from firesim.landscape import fields
from firesim.levelset import arrival
from firesim.embers import Spot
from firesim.structures import Structures

D1L1 = (0.03, 0.04, 0.05, 0.30, 0.60); TOWN, GRASS = 9, 102; cell = 10.0
AREA = 150.0; RAD = np.sqrt(AREA / np.pi)


def u6_run(seed, U=12.0, hours=3):
    ny, nx = 300, 600
    fuel = np.full((ny, nx), TOWN); r0, c0 = ny // 2, 100
    fuel[r0 - 4:r0 + 5, c0 - 4:c0 + 5] = GRASS
    F = fields(fuel, D1L1, U, 0.0, 0.0, 0.0)
    sp = Spot(cell, F["fli"], U, 0.0, (F["rate"] > 0) & (fuel != TOWN), seed=seed)
    arr, _ = arrival(F["rate"], F["heading"], F["lb"], cell, [(r0, c0, 0.0, 15.0)], hours * 60.0, spot=sp)
    return float(np.isfinite(arr).sum() * cell * cell / 1e6)


def u5_run(seed, U=15.0, hours=4):
    ny, nx = 200, 420
    fuel = np.full((ny, nx), TOWN); fuel[:, :100] = GRASS; edge = 100
    pitch = 2 * RAD + 10
    gx, gy = np.meshgrid(np.arange(edge * cell + 15, nx * cell - 20, pitch), np.arange(20, ny * cell - 20, pitch))
    hx, hy = gx.ravel(), gy.ravel()
    F = fields(fuel, D1L1, U, 0.0, 0.0, 0.0)
    st = Structures(hx, hy, AREA, cell, seed=seed)
    sp = Spot(cell, F["fli"], U, 0.0, (F["rate"] > 0) & (fuel != TOWN), seed=seed, structures=st)
    arr, _ = arrival(F["rate"], F["heading"], F["lb"], cell, [(r, 1, 0.0, 0.0) for r in range(5, ny - 5)], hours * 60.0, spot=sp)
    mid = slice(40, ny - 40)
    t_edge = float(np.median(arr[mid, edge])); t_in = float(np.median(arr[mid, edge + 100]))
    return dict(t_edge_min=t_edge, t_1km_min=t_in, cross_min=t_in - t_edge if np.isfinite(t_in) else None,
                houses=int(len(hx)), lost=int(np.isfinite(st.t_ign).sum()))


here = os.path.dirname(os.path.abspath(__file__))
m5 = json.load(open(os.path.join(here, "results_town_u1.json")))["U3"]["runs"]["M5"]
u5 = [u5_run(s) for s in range(8)]
cross = float(np.median([r["cross_min"] if r["cross_min"] is not None else np.inf for r in u5]))
res = dict(U5=dict(runs=u5, median_cross_min=cross, m5_lost=[r["lost"] for r in m5],
                   pass_=37 <= cross <= 111 and all(a["lost"] >= b["lost"] for a, b in zip(u5, m5))))
u6 = [u6_run(s) for s in range(8)]
res["U6"] = dict(area_km2=u6, pass_=sum(a > 0.1 for a in u6) >= 7)
json.dump(res, open(os.path.join(here, "results_town_u1b.json"), "w"), indent=1, default=float)
print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "runs"} for k, v in res.items()}, indent=1, default=float))
print([(r["cross_min"], r["lost"]) for r in u5])
