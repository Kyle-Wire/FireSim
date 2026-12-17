"""EXP-2026-038 (T2 sandbox): does tying the ember count to C1's crown intensity cause the spot-fire overrun on a western fire?

Written 17 Dec 2026 with the proposal (experiments/proposed/EXP-2026-038-ember-crown-coupling.md), before any run.
Made-up flat western timber scenes (beetle-kill lodgepole-like mix), dry fuel, steady wind toward 90 deg (east) for 3 h, 30 m cells,
20 x 20 km. Fields as `firesim.real.Fire.coarse` builds them (landscape.fields); front and embers through `levelset.arrival` and
`embers.Spot` with M5's ember priors, intensity source E0 (fli sets count and throw: ET's FROZEN E3 before its hour-27 cut).
Rows:
  M5          R91 crown rate, embers from its fli
  C1CS1       C1 + CS1, embers from C1's fli (EXP-032's setting)
  C1CS1-noE   C1 + CS1, no embers
  C1CS1-EC1   C1 + CS1 front, ember count AND throw from the R91 fli of the same cell (new form)
  C1CS1-E1    C1 + CS1 front, ember count from fli_ember (surface rate x surface+canopy heat), throw from C1's fli
              (the existing A27 E1 form, `--ember-source fuel`)

    python sandbox/ember_crown_coupling.py results/exp038 [--scenes 4] [--workers 4]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from firesim.embers import Spot  # noqa: E402
from firesim.growth_split import origins  # noqa: E402
from firesim.landscape import fields  # noqa: E402
from firesim.levelset import arrival  # noqa: E402
from firesim.synth import _smooth  # noqa: E402

CELL = 30.0
SIZE = 20_000.0
N = int(SIZE / CELL)
HOURS = 3
MOIST = (0.045, 0.055, 0.065, 0.6, 0.9)                 # dry dead 4.5/5.5/6.5 % (ET h0-h3 HRRR 3.9-6.4 %), live herb 60 %, woody 90 %
SHARES = {165: 0.35, 183: 0.20, 121: 0.20, 161: 0.15, 102: 0.10}   # TU5, TL3, GS1, TU1, GR2: a beetle-kill lodgepole mix (ADS moves 183/165 -> 121)
CANOPY = dict(share=0.75, cc=0.5, ch=15.0, cbh=1.0, cbd=0.12)
SPEEDS = (6.0, 9.0)                                      # 10 m wind, m/s (ET box mean 20-ft 5-8.5 m/s, x1.15)
ROWS = ("M5", "C1CS1", "C1CS1-noE", "C1CS1-EC1", "C1CS1-E1")


def scene(seed):
    rng = np.random.default_rng(7038 + seed)
    k = int((SIZE / 250.0) ** 2)
    sy = rng.uniform(0, N, k); sx = rng.uniform(0, N, k)
    codes = np.array(list(SHARES)); p = np.array(list(SHARES.values())); p = p / p.sum()
    cls = rng.choice(codes, k, p=p)
    fuel = np.empty((N, N), int)
    yy, xx = np.mgrid[:N, :N]
    for r0 in range(0, N, 32):
        d = (yy[r0:r0 + 32, :, None] - sy) ** 2 + (xx[r0:r0 + 32, :, None] - sx) ** 2
        fuel[r0:r0 + 32] = cls[np.argmin(d, axis=-1)]
    f = _smooth(rng, N, 300.0 / CELL)
    canopy = f > np.quantile(f, 1.0 - CANOPY["share"])
    z = lambda v: np.where(canopy, v, 0.0)
    return fuel, z(CANOPY["cc"]), z(CANOPY["ch"]), z(CANOPY["cbh"]), z(CANOPY["cbd"])


def one(job):
    seed, u10, row = job
    fuel, cc, ch, cbh, cbd = scene(seed)
    u20 = u10 / 1.15; to = 0.0                            # solver angle 0 = +x = east
    if row == "M5":
        F = fields(fuel, MOIST, u20, to, 0.0, 0.0, cc, ch, cbh, cbd, crown=True, crown_rate="r91")
    else:
        F = fields(fuel, MOIST, u20, to, 0.0, 0.0, cc, ch, cbh, cbd, crown=True, crown_rate="cruz05", crown_lb="r91c")
    burnable = F["rate"] > 0
    w = np.full((N, N), u20, np.float32); wd = np.full((N, N), to, np.float32)
    sp = None
    if row in ("M5", "C1CS1"):
        sp = Spot(CELL, F["fli"].astype(np.float32), w, wd, burnable, seed=seed + 100)
    elif row == "C1CS1-EC1":
        R = fields(fuel, MOIST, u20, to, 0.0, 0.0, cc, ch, cbh, cbd, crown=True, crown_rate="r91")
        sp = Spot(CELL, R["fli"].astype(np.float32), w, wd, burnable, seed=seed + 100)
    elif row == "C1CS1-E1":
        sp = Spot(CELL, F["fli"].astype(np.float32), w, wd, burnable, seed=seed + 100, fli_n=F["fli_ember"].astype(np.float32))
    ign = [(N // 2, int(2000.0 / CELL), 0.0, 150.0)]       # 2 km in from the west edge, wind toward east
    t0 = time.time()
    arr, _ = arrival(F["rate"], F["heading"], F["lb"], CELL, ign, HOURS * 60.0, spot=sp)
    a = np.where(np.isfinite(arr) & (arr <= HOURS * 60.0), arr, np.inf)
    b = np.isfinite(a)
    root, _ = origins(a)
    rt = np.where(root >= 0, a.ravel()[np.maximum(root, 0)].reshape(a.shape), np.nan)
    spot = b & (rt > 0)
    yy, xx = np.nonzero(b)
    along = (xx - ign[0][1]) * CELL
    main = b & ~spot
    my, mx = np.nonzero(main)
    km2 = CELL ** 2 / 1e6
    return dict(scene=seed, u10=u10, row=row, km2=round(float(b.sum() * km2), 2), spot_km2=round(float(spot.sum() * km2), 2),
                spot_share=round(float(spot.sum() / max(b.sum(), 1)), 3),
                reach95_km=round(float(np.percentile(along, 95) / 1000.0), 2) if len(along) else 0.0,
                main_reach95_km=round(float(np.percentile((mx - ign[0][1]) * CELL, 95) / 1000.0), 2) if len(mx) else 0.0,
                width_km=round(float((np.percentile(yy, 97.5) - np.percentile(yy, 2.5)) * CELL / 1000.0), 2) if len(yy) else 0.0,
                embers=int(sp.n_thrown) if sp else 0, spots=int(sp.n_spots) if sp else 0,
                edge=bool(b[0].any() or b[-1].any() or b[:, -1].any()), wall_s=round(time.time() - t0, 1),
                torch_share=round(float((F["kind"] >= 2)[burnable].mean()), 3))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("--scenes", type=int, default=4); ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    jobs = [(s, u, r) for s in range(a.scenes) for u in SPEEDS for r in ROWS]
    res = []
    with ProcessPoolExecutor(a.workers) as ex:
        for i, r in enumerate(ex.map(one, jobs), 1):
            res.append(r); print(f"[{i}/{len(jobs)}]", json.dumps(r), flush=True)
    json.dump(res, open(os.path.join(a.out, "runs.json"), "w"), indent=1)
    summ = {}
    for u in SPEEDS:
        for r in ROWS:
            g = [x for x in res if x["u10"] == u and x["row"] == r]
            summ[f"{r}@{u}"] = {k: round(float(np.median([x[k] for x in g])), 3) for k in ("km2", "spot_share", "reach95_km", "main_reach95_km", "width_km", "spots")}
    json.dump(summ, open(os.path.join(a.out, "summary.json"), "w"), indent=1)
    print(json.dumps(summ, indent=1)); print("ALL_DONE")


if __name__ == "__main__":
    main()
