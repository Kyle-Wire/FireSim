"""EXP-2026-022 (T2 sandbox): does the held-edge rule H2 pull the model off a light wind?

Written 16 Dec 2026 after the proposal (experiments/proposed/EXP-2026-022-light-wind-drift.md) was pushed (de5a834).
Made-up flat scenes with the Jones Road burned-ground fuel shares (EXP-015) and Pinelands canopy medians; fixed night
moisture and a steady wind toward 142 deg for 12 h; rows R91, R91 + H2, C1, C1 + H2 (embers on) and C1 + H2 (embers off).
The fields are built exactly as `firesim.real.Fire.coarse` builds them (landscape.fields, then the H2 hold), and the
front and embers run through `levelset.arrival` and `embers.Spot` with M5's ember priors (intensity source E0).

    python sandbox/light_wind_drift.py results/exp022 [--scenes 8] [--workers 4]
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
from firesim.landscape import fields  # noqa: E402
from firesim.levelset import arrival  # noqa: E402
from firesim.synth import _smooth  # noqa: E402

CELL = 30.0
SIZE = 10_000.0
N = int(SIZE / CELL)
HOURS = 12
MOIST = (0.08, 0.09, 0.10, 0.9, 1.2)                     # night dead 8/9/10 %, live L3 (Wharton config)
SHARES = {148: 0.661 + 0.016, 105: 0.112, 149: 0.09, 144: 0.058, 186: 0.025, 143: 0.019, 102: 0.010, 103: 0.007}
#   EXP-015 burned-ground shares; the 1.6 % left (91 urban, 123 GS3 and smaller codes) is given to SH8, as the proposal says
CANOPY = dict(share=0.70, cc=0.45, ch=11.0, cbh=1.5, cbd=0.09)   # EXP-015 medians
HOLD = 2.44                                               # m, M5's H2/H3 flame line (PMS 437, 8 ft)
TO_COMPASS = 142.0                                        # deg, the wind blows toward (Wharton overnight HRRR, EXP-021)
SPEEDS = (2.0, 3.5, 5.0, 7.0)                             # 10 m wind, m/s
ROWS = (("R91", "r91", False, True), ("R91+H2", "r91", True, True), ("C1", "cruz05", False, True),
        ("C1+H2", "cruz05", True, True), ("C1+H2 no embers", "cruz05", True, False))
ROWS_H2F = (("R91+H2f", "r91", "flank", True), ("C1+H2f", "cruz05", "flank", True))   # EXP-2026-024
ROWS_025 = (("R91", "r91", False, True), ("C1", "cruz05", False, True), ("C1+CS1", ("cruz05", "r91c", None), False, True),
            ("AS", ("r91", "surface", "anderson15"), False, True), ("AS+CS1", ("r91", "r91c", "anderson15"), False, True))   # EXP-2026-025
HOLD_FLANK_LB = 1e6                                       # as firesim.real.HOLD_FLANK_LB


def scene(seed):
    """Fuel number and canopy layers on the N x N grid; seed -1 = the uniform control (SH8 under canopy everywhere)."""
    if seed < 0:
        fuel = np.full((N, N), 148)
        canopy = np.ones((N, N), bool)
    else:
        rng = np.random.default_rng(7022 + seed)
        k = int((SIZE / 250.0) ** 2)                       # patches about 250 m across (nearest seed point), as synth.landscape
        sy = rng.uniform(0, N, k); sx = rng.uniform(0, N, k)
        codes = np.array(list(SHARES)); p = np.array(list(SHARES.values())); p = p / p.sum()
        cls = rng.choice(codes, k, p=p)
        fuel = np.empty((N, N), int)
        yy, xx = np.mgrid[:N, :N]
        for r0 in range(0, N, 64):                         # nearest seed point, in row blocks to keep memory small
            d = (yy[r0:r0 + 64, :, None] - sy) ** 2 + (xx[r0:r0 + 64, :, None] - sx) ** 2
            fuel[r0:r0 + 64] = cls[np.argmin(d, axis=-1)]
        f = _smooth(rng, N, 300.0 / CELL)
        canopy = f > np.quantile(f, 1.0 - CANOPY["share"])
    z = lambda v: np.where(canopy, v, 0.0)
    return fuel, z(CANOPY["cc"]), z(CANOPY["ch"]), z(CANOPY["cbh"]), z(CANOPY["cbd"])


def build(fuel, cc, ch, cbh, cbd, u10, crown_rate, hold):
    """Fields as Fire.coarse: 10 m wind to 20 ft (/1.15, no gust share), landscape.fields, then H2."""
    u20 = u10 / 1.15
    to = np.radians(90.0 - TO_COMPASS)                     # solver angle: 0 = +x (east), counter-clockwise, +y = north
    extra = {}
    if isinstance(crown_rate, tuple):                      # EXP-2026-025: (crown rate, crown_lb, shrub_rate)
        crown_rate, clb, shr = crown_rate
        extra = dict(crown_lb=clb, shrub_rate=shr)
    F = fields(fuel, MOIST, u20, to, 0.0, 0.0, cc, ch, cbh, cbd, crown=True, crown_rate=crown_rate, **extra)
    hot = (F["rate"] > 0) & (F["flame"] >= HOLD)
    if hold:
        weak = (F["rate"] > 0) & ~hot
        if hold == "flank":                                # EXP-2026-024 H2f, as Fire.coarse with form="flank"
            F["lb"] = np.where(weak, HOLD_FLANK_LB, F["lb"]); F["fli"] = np.where(weak, 0.0, F["fli"])
        else:
            for k in ("rate", "fli"):
                F[k] = np.where(weak, 0.0, F[k])
    return F, u20, to, hot


def one(job):
    seed, u10, name, crown_rate, hold, embers = job
    fuel, cc, ch, cbh, cbd = scene(seed)
    F, u20, to, hot = build(fuel, cc, ch, cbh, cbd, u10, crown_rate, hold)
    burnable = (F["rate"] > 0) | hot | (fuel != 91)        # embers may still light a held cell (run_fire.py: burnable before the hold)
    t0 = time.time()
    # ignition 3 km upwind of the scene centre, radius 150 m
    up = np.radians(90.0 - TO_COMPASS)
    cx = N / 2 - 3000.0 / CELL * np.cos(up); cy = N / 2 - 3000.0 / CELL * np.sin(up)
    ign = [(int(round(cy)), int(round(cx)), 0.0, 150.0)]
    sp = None
    if embers:
        sp = Spot(CELL, F["fli"].astype(np.float32), np.full((N, N), u20, np.float32), np.full((N, N), to, np.float32),
                  burnable, seed=seed + 100)
    arr, _ = arrival(F["rate"], F["heading"], F["lb"], CELL, ign, HOURS * 60.0, spot=sp)
    b = np.isfinite(arr) & (arr <= HOURS * 60.0)
    km2 = float(b.sum() * CELL ** 2 / 1e6)
    out = dict(scene=seed, u10=u10, row=name, km2=round(km2, 3), wall_s=round(time.time() - t0, 1),
               hot_share=round(float(hot[fuel != 91].mean()), 4),
               rate_med=round(float(np.median(F["rate"][F["rate"] > 0])) if (F["rate"] > 0).any() else 0.0, 2),
               embers=int(sp.n_thrown) if sp else 0, spots=int(sp.n_spots) if sp else 0,
               edge=bool(b[0].any() or b[-1].any() or b[:, 0].any() or b[:, -1].any()))
    if km2 >= 0.05:
        yy, xx = np.nonzero(b)
        dx = (xx.mean() - ign[0][1]) * CELL; dy = (yy.mean() - ign[0][0]) * CELL
        bearing = (90.0 - np.degrees(np.arctan2(dy, dx))) % 360.0
        out.update(bearing=round(float(bearing), 1), err=round(float((bearing - TO_COMPASS + 180.0) % 360.0 - 180.0), 1),
                   reach_km=round(float(np.hypot(dx, dy) / 1000.0), 2))
        if seed in (-1, 0, 1) and u10 == 3.5 and name in ("C1", "C1+H2", "C1+H2f", "C1+CS1", "AS", "AS+CS1"):
            np.savez_compressed(os.path.join(OUT, f"shape_s{seed}_{name.replace('+', '')}.npz"),
                                arr=np.where(b, arr, np.nan).astype(np.float32), hot=hot, fuel=fuel.astype(np.int16), ign=np.array(ign[0][:2]))
    else:
        out.update(bearing=None, err=None, reach_km=None, died=True)
    return out


OUT = "."


def main():
    global OUT
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("--scenes", type=int, default=8); ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--rows", default="exp022", choices=("exp022", "h2f", "exp025"))
    a = ap.parse_args()
    OUT = a.out; os.makedirs(OUT, exist_ok=True)
    jobs = [(s, u, n, cr, h, e) for s in [-1] + list(range(a.scenes)) for u in SPEEDS for n, cr, h, e in {"exp022": ROWS, "h2f": ROWS_H2F, "exp025": ROWS_025}[a.rows]]
    print(f"[0/{len(jobs)}] EXP-2026-022 sandbox: {len(jobs)} runs", flush=True)
    res = []
    with ProcessPoolExecutor(a.workers, initializer=_init, initargs=(OUT,)) as ex:
        for i, r in enumerate(ex.map(one, jobs), 1):
            res.append(r)
            print(f"[{i}/{len(jobs)}] scene {r['scene']:2d} u10 {r['u10']} {r['row']:16s} {r['km2']:8.2f} km2 err {r['err']} hot {r['hot_share']} ({r['wall_s']} s)", flush=True)
    json.dump(dict(experiment={"exp022": "FireSim/EXP-2026-022", "h2f": "FireSim/EXP-2026-024", "exp025": "FireSim/EXP-2026-025"}[a.rows], runs=res), open(os.path.join(OUT, "runs.json"), "w"), indent=1)
    print("ALL_DONE", flush=True)


def _init(out):
    global OUT
    OUT = out


if __name__ == "__main__":
    main()
