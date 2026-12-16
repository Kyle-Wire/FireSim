"""EXP-2026-026: Wharton overnight spread bearing for C1 + CS1, by the EXP-023 method (pine_wind_check functions unchanged).

    python scripts/pine_cs1_bearing.py <data_root> <scratch_root> <cs1_run> [c1_run]
Bearing of each row = centroid of new modelled area minus centroid of prior area, over the VIIRS pass interval 19 Jun 18:26Z ->
20 Jun 05:54Z (the light-wind night interval EXP-023 scored), compared with HRRR 10 m toward and the observed (VIIRS) bearing.
EXP-023 used seed 0; this reports seeds 0-2 where arrival files exist, and seed 0 for the C1 reference.
Writes results/pinelands/exp026_bearing.json.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pine_wind_check as W  # noqa: E402

NIGHT = ("2022-06-19T18:26", "2022-06-20T05:54")


def series(f, scratch, run, seed, obs, t_ign):
    """W.model_series (EXP-021/023) reads arrival_seed0 only; for other seeds give it a one-seed view of the run folder."""
    p = Path(scratch) / run / f"arrival_seed{seed}.npz"
    if not p.exists():
        return None
    if seed == 0:
        return W.model_series({**f, "run": run}, scratch, obs, t_ign)
    view = Path(scratch) / run / f"_seed{seed}_view"
    view.mkdir(exist_ok=True)
    link = view / "arrival_seed0.npz"
    if not link.exists():
        link.symlink_to(p)
    return W.model_series({**f, "run": "."}, view, obs, t_ign)


def main(root, scratch, cs1, c1="FIRE-BUR-20261216-0004"):
    f = W.FIRES["wharton22"]
    cfg = json.load(open(W.ROOT / "fires" / "pinelands" / f["cfg"]))
    t_ign = W.ts(cfg["ignition_utc"]); il, io = cfg["ignition"]["lat"], cfg["ignition"]["lon"]
    obs = W.observed_series(f)
    k = [i for i, o in enumerate(obs) if o["t0"].startswith(NIGHT[0]) and o["t1"].startswith(NIGHT[1])]
    assert len(k) == 1, [(o["t0"], o["t1"]) for o in obs]
    k = k[0]; o = obs[k]
    hb, hs = W.hrrr_toward(root, cfg, W.ts(o["t0"]), W.ts(o["t1"]), il, io)
    res = dict(experiment="FireSim/EXP-2026-026", interval=[o["t0"], o["t1"]], observed_bearing=o["bearing"], observed_new_km2=o["new_km2"],
               hrrr_toward=hb, hrrr_ms=hs, rows={})
    for name, run, seeds in (("C1", c1, [0]), ("C1+CS1", cs1, [0, 1, 2])):
        rows = {}
        for s in seeds:
            m = series(f, scratch, run, s, obs, t_ign)
            m = None if m is None else m[k]
            rows[f"seed{s}"] = None if m is None else dict(bearing=m["bearing"], new_km2=m["new_km2"],
                                                            minus_hrrr=round(W.adiff(m["bearing"], hb), 1),
                                                            minus_observed=round(W.adiff(m["bearing"], o["bearing"]), 1))
        ok = [r for r in rows.values() if r]
        med = dict(minus_hrrr=float(np.median([r["minus_hrrr"] for r in ok])), minus_observed=float(np.median([r["minus_observed"] for r in ok]))) if ok else None
        res["rows"][name] = dict(run=run, seeds=rows, median=med)
    (W.OUT / "exp026_bearing.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:5])
