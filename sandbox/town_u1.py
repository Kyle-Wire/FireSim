"""Burnable town fuel sandbox, cases U1-U4 of sandbox/CASES.md (answers fixed there before this ran, 2 Dec 2026).

Provenance: written fresh for FireSim. Protocol A43 setting U1 (firesim/urban.py): town cells burn as Anderson FM9.
M5 = towns non-burnable (FBFM 91). Uses firesim.landscape.fields, firesim.levelset.arrival, firesim.embers.Spot and
firesim.structures.Structures as sandbox/houses.py does. python sandbox/town_u1.py <out_dir>
Writes sandbox/results_town_u1.json and <out_dir>/29_town_fuel_sandbox.png.
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from firesim.rothermel import BY_NUMBER
from firesim.landscape import fields
from firesim.levelset import arrival
from firesim.embers import Spot
from firesim.structures import Structures

assert 9 in BY_NUMBER, "FM9 not loaded: its 1-h SAV must be filled from a quoted source first"
out = sys.argv[1] if len(sys.argv) > 1 else "."
D1L1 = (0.03, 0.04, 0.05, 0.30, 0.60)                   # Scott and Burgan 2005 D1L1
TOWN, NB, GRASS, WATER = 9, 91, 102, 98
cell = 10.0; res = {}


def kmh(rate_m_min):
    return float(rate_m_min) * 0.06


# U1 town rate ------------------------------------------------------------------------------------------------------
u1 = {}
for label, U, moist in (("very_low_64kmh", 64 / 3.6, D1L1), ("low_56kmh", 56 / 3.6, (0.06, 0.07, 0.08, 0.60, 0.90))):
    F = fields(np.full((3, 3), TOWN), moist, U, 0.0, 0.0, 0.0)
    head = kmh(F["rate"][1, 1])
    ny, nx = 60, 400
    Fg = fields(np.full((ny, nx), TOWN), moist, U, 0.0, 0.0, 0.0)
    arr, _ = arrival(Fg["rate"], Fg["heading"], Fg["lb"], cell, [(r, 2, 0.0, 0.0) for r in range(ny)], 600.0)
    t1, t3 = np.median(arr[10:-10, 102]), np.median(arr[10:-10, 302])
    solver = 2.0 / ((t3 - t1) / 60.0) if np.isfinite(t3) else 0.0
    u1[label] = dict(head_kmh_fields=head, head_kmh_solver=solver, lb=float(Fg["lb"][0, 0]), flame_m=float(Fg["flame"][0, 0]))
res["U1"] = dict(rows=u1, target_kmh=0.81, band=[0.40, 1.22], pass_=0.40 <= u1["very_low_64kmh"]["head_kmh_solver"] <= 1.22)


# U2 field next to town -----------------------------------------------------------------------------------------------
def u2_run(town_code, seed, U=12.0, hours=3):
    ny, nx = 300, 600
    fuel = np.full((ny, nx), town_code); r0, c0 = ny // 2, 100
    fuel[r0 - 4:r0 + 5, c0 - 4:c0 + 5] = GRASS
    F = fields(fuel, D1L1, U, 0.0, 0.0, 0.0)
    sp = Spot(cell, F["fli"], U, 0.0, F["rate"] > 0, seed=seed)
    arr, _ = arrival(F["rate"], F["heading"], F["lb"], cell, [(r0, c0, 0.0, 15.0)], hours * 60.0, spot=sp)
    return float(np.isfinite(arr).sum() * cell * cell / 1e6)


u2 = {k: [u2_run(code, s) for s in range(8)] for k, code in (("M5", NB), ("U1", TOWN))}
res["U2"] = dict(area_km2=u2, m5_dead=int(sum(a < 0.02 for a in u2["M5"])), u1_over_1km2=int(sum(a > 1.0 for a in u2["U1"])),
                 pass_=sum(a > 1.0 for a in u2["U1"]) >= 7)


# U3 grass to town ----------------------------------------------------------------------------------------------------
AREA = 150.0; RAD = np.sqrt(AREA / np.pi)


def u3_run(town_code, seed, U=15.0, hours=4):
    ny, nx = 200, 420
    fuel = np.full((ny, nx), town_code); fuel[:, :100] = GRASS; edge = 100
    pitch = 2 * RAD + 10
    gx, gy = np.meshgrid(np.arange(edge * cell + 15, nx * cell - 20, pitch), np.arange(20, ny * cell - 20, pitch))
    hx, hy = gx.ravel(), gy.ravel()
    F = fields(fuel, D1L1, U, 0.0, 0.0, 0.0)
    st = Structures(hx, hy, AREA, cell, seed=seed)
    sp = Spot(cell, F["fli"], U, 0.0, F["rate"] > 0, seed=seed, structures=st)
    arr, _ = arrival(F["rate"], F["heading"], F["lb"], cell, [(r, 1, 0.0, 0.0) for r in range(5, ny - 5)], hours * 60.0, spot=sp)
    mid = slice(40, ny - 40)
    t_edge = float(np.median(arr[mid, edge])); t_in = float(np.median(arr[mid, edge + 100]))
    return dict(t_edge_min=t_edge, t_1km_min=t_in, lag_h=(t_in - t_edge) / 60 if np.isfinite(t_in) else None,
                houses=int(len(hx)), lost=int(np.isfinite(st.t_ign).sum()))


u3 = {k: [u3_run(code, s) for s in range(8)] for k, code in (("M5", NB), ("U1", TOWN))}
lags = [r["lag_h"] for r in u3["U1"]]
res["U3"] = dict(runs=u3, u1_median_lag_h=float(np.median([l if l is not None else np.inf for l in lags])),
                 pass_=float(np.median([l if l is not None else np.inf for l in lags])) <= 2.5
                 and all(a["lost"] >= b["lost"] for a, b in zip(u3["U1"], u3["M5"])))

# U4 non-burnable kept ------------------------------------------------------------------------------------------------
ny, nx = 60, 400
fuel = np.full((ny, nx), TOWN); fuel[:, 150:156] = WATER; fuel[:, 250:254] = NB
F = fields(fuel, D1L1, 64 / 3.6, 0.0, 0.0, 0.0)
arr, _ = arrival(F["rate"], F["heading"], F["lb"], cell, [(r, 2, 0.0, 0.0) for r in range(ny)], 600.0)
nb_burn = int(np.isfinite(arr[:, 150:156]).sum() + np.isfinite(arr[:, 250:254]).sum())
past = int(np.isfinite(arr[:, 160:]).sum())
res["U4"] = dict(nonburnable_cells_burned=nb_burn, cells_burned_past_river=past, rate_on_water=float(F["rate"][:, 150:156].max()),
                 pass_=nb_burn == 0 and float(F["rate"][:, 150:156].max()) == 0 and float(F["rate"][:, 250:254].max()) == 0 and past == 0)

json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results_town_u1.json"), "w"), indent=1, default=float)
print(json.dumps(res, indent=1, default=float))
