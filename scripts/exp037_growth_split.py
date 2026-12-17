"""EXP-2026-037 (T0, no new run): split the saved East Troublesome area growth into spot-started area and the main front's
head, flank and back, for EXP-032's C1 + CS1 partial seed 0 and EXP-030's off-switch M5 seed 0, both cut at the 23.68 h FEDS outline.

    python scripts/exp037_growth_split.py fires/east_troublesome_2020.json <data_root> <c1cs1_partial.npz> <m5_seed0.npz> <out_dir>

Heading per hour comes from Fire.coarse with the FROZEN M5 inputs (HRRR, gust share 0, ADS fuels, road rule 0); heading is the
wind+slope direction and does not depend on the crown rate. Analysis only: nothing here feeds the model. Written 17 Dec 2026.
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from firesim.growth_split import direction_class, origins, root_distance, spread_angle  # noqa: E402
from firesim.real import Fire  # noqa: E402

cfg, data, f_c1, f_m5, out = sys.argv[1:6]
os.makedirs(out, exist_ok=True)
t_start = time.time()
fire = Fire(cfg, data, 10.0)
fire.use_fuel_disturbance("ads", data)
fire.use_hrrr(gust_share=0.0)
fire.use_roads(0.0)
pers = fire.perimeters()
p23 = [p for p in pers if abs(p[0] / 60 - 23.68) < 0.1]
p12 = [p for p in pers if abs(p[0] / 60 - 12.32) < 0.1]
assert p23 and p12, [p[0] / 60 for p in pers]
T23, OBS23 = p23[0][0], p23[0][1]; T12 = p12[0][0]
res = fire.res
heading = np.full((int(np.ceil(T23 / 60)) + 1, fire.ny30, fire.nx30), np.nan, np.float32)
for h in range(heading.shape[0]):
    heading[h] = fire.coarse(h)["heading"]
    print(f"[{h + 1}/{heading.shape[0] + 2}] heading hour {h}", flush=True)
km2 = res ** 2 / 1e6


def split(arr):
    a = np.where(np.isfinite(arr) & (arr <= T23), arr, np.inf).astype(np.float64)
    burned = np.isfinite(a)
    root, is_root = origins(a)
    rt = np.where(root >= 0, a.ravel()[np.maximum(root, 0)].reshape(a.shape), np.nan)
    spot = burned & (rt > 0)
    hh = np.clip(np.where(burned, a, 0) // 60, 0, heading.shape[0] - 1).astype(int)
    hd = np.take_along_axis(heading, hh[None], 0)[0]
    dc = direction_class(spread_angle(a, hd))
    rr, cc, tr, dist = root_distance(a, is_root, res, T23 / 60)
    # jump class of each spot root, spread to its basin
    jump = np.full(a.size, -1, np.int8)
    jc = np.where(dist < 150, 0, np.where(dist <= 1000, 1, 2)); jc[~np.isfinite(dist)] = -1
    jump_root = np.full(a.size, -1, np.int8); jump_root[rr * a.shape[1] + cc] = jc
    jump = np.where(root.ravel() >= 0, jump_root[np.maximum(root.ravel(), 0)], -1).reshape(a.shape)
    outside = burned & ~OBS23
    late = burned & (a > T12)
    def area(m):
        return round(float(m.sum() * km2), 1)
    rows = {}
    for nm, sel in (("all", burned), ("outside", outside), ("inside", burned & OBS23), ("outside_late", outside & late),
                    ("outside_early", outside & ~late)):
        main = sel & ~spot
        rows[nm] = dict(km2=area(sel), spot=area(sel & spot), spot_jump_lt150=area(sel & spot & (jump == 0)),
                        spot_jump_150_1000=area(sel & spot & (jump == 1)), spot_jump_gt1000=area(sel & spot & (jump == 2)),
                        main_head=area(main & (dc == 0)), main_flank=area(main & (dc == 1)), main_back=area(main & (dc == 2)),
                        main_undef=area(main & (dc < 0)), spot_head=area(sel & spot & (dc == 0)), spot_flank=area(sel & spot & (dc == 1)),
                        spot_back=area(sel & spot & (dc == 2)))
    n_roots = int((is_root & (a > 0)).sum())
    return rows, dict(spot_roots=n_roots, roots_by_jump=[int((jc == k).sum()) for k in (0, 1, 2)],
                      basin_km2_median=None), dict(spot=spot, dc=dc, a=a)


out_all = {}
maps = {}
for i, (nm, f) in enumerate((("C1CS1", f_c1), ("M5", f_m5))):
    z = np.load(f)
    rows, meta, mp = split(z["arrival_min"].astype(np.float64))
    out_all[nm] = dict(rows=rows, **meta, file=f)
    maps[nm] = mp
    print(f"[{heading.shape[0] + 1 + i}/{heading.shape[0] + 2}] {nm}: {json.dumps(rows['outside'])}", flush=True)
o = out_all["C1CS1"]["rows"]["outside"]
tot = max(o["km2"], 1e-9)
shares = dict(spot=o["spot"] / tot, main_flank_back=(o["main_flank"] + o["main_back"]) / tot, main_head=o["main_head"] / tot,
              main_undef=o["main_undef"] / tot)
lead = [k for k, v in shares.items() if v >= 0.5 and k != "main_undef"]
verdict = (lead[0] + "-led") if lead else "MIXED: " + ", ".join(sorted([k for k in shares if k != "main_undef"], key=lambda k: -shares[k])[:2])
out_all.update(T23_h=T23 / 60, T12_h=T12 / 60, observed_23h_km2=round(float(OBS23.sum() * km2), 1),
               c1cs1_outside_shares={k: round(v, 3) for k, v in shares.items()}, verdict=verdict,
               dropped_under_20pct=[k for k, v in shares.items() if v < 0.2 and k != "main_undef"], seconds=round(time.time() - t_start, 1))
json.dump(out_all, open(os.path.join(out, "exp037_result.json"), "w"), indent=1)
np.savez_compressed(os.path.join(out, "exp037_maps.npz"), obs23=OBS23, **{f"{k}_{n}": v for k, m in maps.items() for n, v in
                    (("spot", m["spot"]), ("dc", m["dc"]), ("arr", np.where(np.isfinite(m["a"]), m["a"], np.nan).astype(np.float32)))})
print("verdict:", verdict, json.dumps(out_all["c1cs1_outside_shares"]))
print("ALL_DONE", flush=True)
