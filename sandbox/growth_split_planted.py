"""EXP-2026-037 planted test: can firesim.growth_split see spot-started area and head/flank/back where the answer is known?

Made-up flat scenes run through the real solver (levelset.arrival), 30 m cells, 6 h:
  P1  uniform rate, 6 planted spots ahead and beside the front at known times. Truth = cells the spots-only run reaches
      before the main-only run. Pass: spot-started IoU >= 0.90 and area within 10 %.
  P2  patchy rates (0, 2-20 m/min, 250 m patches, 15 % unburnable) with the same spots: the same lines, plus the main-only run
      shows spot-started area < 1 % of its burned area (no false roots from wrap-around and merging fronts).
  P3  direction: circle (lb 1) head/flank/back shares 25/50/25 % within 4 points; lb 4 with heading east and with heading
      north: head cells lie on the heading side of the ignition (mean offset along the heading > 0, back < 0).
Written 17 Dec 2026, before EXP-037 reads any fire.  python sandbox/growth_split_planted.py results/exp037
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from firesim.growth_split import direction_class, origins, spread_angle  # noqa: E402
from firesim.levelset import arrival  # noqa: E402

CELL = 30.0; N = 300; T = 360.0
MAIN = [(150, 40, 0.0, 60.0)]
SPOTS = [(150, 140, 60.0, 30.0), (120, 170, 90.0, 30.0), (185, 160, 120.0, 30.0), (150, 220, 150.0, 30.0),
         (90, 110, 100.0, 30.0), (215, 120, 140.0, 30.0)]


def patchy(seed=37):
    rng = np.random.default_rng(seed)
    k = int((N * CELL / 250.0) ** 2); sy = rng.uniform(0, N, k); sx = rng.uniform(0, N, k)
    v = rng.uniform(2, 20, k); v[rng.random(k) < 0.15] = 0.0
    yy, xx = np.mgrid[:N, :N]
    out = np.empty((N, N))
    for r0 in range(0, N, 50):
        d = (yy[r0:r0 + 50, :, None] - sy) ** 2 + (xx[r0:r0 + 50, :, None] - sx) ** 2
        out[r0:r0 + 50] = v[np.argmin(d, axis=-1)]
    for r, c, _, _ in MAIN + SPOTS:                         # ignition cells burnable
        out[r - 2:r + 3, c - 2:c + 3] = np.maximum(out[r - 2:r + 3, c - 2:c + 3], 5.0)
    return out


def run(rate, heading, lb, ign):
    a, _ = arrival(rate, np.full((N, N), heading), np.full((N, N), lb), CELL, ign, T)
    return np.where(np.isfinite(a) & (a <= T), a, np.inf)


def spot_case(name, rate, lb=2.5):
    both = run(rate, 0.0, lb, MAIN + SPOTS); m = run(rate, 0.0, lb, MAIN); s = run(rate, 0.0, lb, SPOTS)
    truth = np.isfinite(both) & (s < m)
    root, is_root = origins(both)
    rt = np.where(root >= 0, both.ravel()[np.maximum(root, 0)], np.nan)
    pred = np.isfinite(both) & (rt > 0)
    iou = float((truth & pred).sum() / max((truth | pred).sum(), 1))
    rm, _ = origins(m)
    false_m = float((np.isfinite(m) & (np.where(rm >= 0, m.ravel()[np.maximum(rm, 0)], np.nan) > 0)).sum() / max(np.isfinite(m).sum(), 1))
    out = dict(case=name, burned_cells=int(np.isfinite(both).sum()), truth_cells=int(truth.sum()), pred_cells=int(pred.sum()),
               iou=round(iou, 3), area_ratio=round(pred.sum() / max(truth.sum(), 1), 3), roots_t_gt0=int((is_root & (both > 0)).sum()),
               main_only_false_spot_share=round(false_m, 4))
    out["pass"] = bool(iou >= 0.90 and abs(out["area_ratio"] - 1) <= 0.10 and false_m < 0.01)
    return out


def dir_case():
    res = {}
    circ = run(np.full((N, N), 8.0), 0.0, 1.0, [(150, 150, 0.0, 60.0)])
    c = direction_class(spread_angle(circ, np.zeros((N, N))))
    ok = c >= 0
    sh = [float((c[ok] == k).mean()) for k in (0, 1, 2)]
    res["circle_shares_head_flank_back"] = [round(x, 3) for x in sh]
    pass_c = abs(sh[0] - 0.25) <= 0.04 and abs(sh[1] - 0.5) <= 0.04 and abs(sh[2] - 0.25) <= 0.04
    off = {}
    for nm, hd, ign in (("east", 0.0, (150, 60)), ("north", np.pi / 2, (60, 150))):
        e = run(np.full((N, N), 8.0), hd, 4.0, [(ign[0], ign[1], 0.0, 60.0)])
        cl = direction_class(spread_angle(e, np.full((N, N), hd)))
        yy, xx = np.mgrid[:N, :N]
        along = (xx - ign[1]) * np.cos(hd) + (yy - ign[0]) * np.sin(hd)
        off[nm] = dict(head_mean_m=round(float(along[cl == 0].mean() * CELL), 0), back_mean_m=round(float(along[cl == 2].mean() * CELL), 0),
                       shares=[round(float((cl[cl >= 0] == k).mean()), 3) for k in (0, 1, 2)])
    res["lb4_offsets"] = off
    res["pass"] = bool(pass_c and all(v["head_mean_m"] > 0 > v["back_mean_m"] for v in off.values()))
    return res


def main():
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    r = dict(P1=spot_case("P1 uniform", np.full((N, N), 8.0)), P2=spot_case("P2 patchy", patchy()), P3=dir_case())
    r["pass"] = bool(r["P1"]["pass"] and r["P2"]["pass"] and r["P3"]["pass"])
    print(json.dumps(r, indent=1))
    json.dump(r, open(os.path.join(out, "planted.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
