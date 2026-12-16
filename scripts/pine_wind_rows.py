"""EXP-2026-023: spread bearing of each saved row (M5, C1, C1 + H2, seed 0) against HRRR on both Pinelands DEV fires.
Written 16 Dec 2026 after the proposal (experiments/proposed/EXP-2026-023-hold-real-bearings.md) was pushed.
Reuses EXP-021's functions in scripts/pine_wind_check.py unchanged; only the run per row changes.

    python scripts/pine_wind_rows.py <data_root> <scratch_root>
Writes results/pinelands/exp023_result.json and results/pinelands/71_pinelands_rows_bearing.png.
"""
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pine_wind_check as W  # noqa: E402

ROWS = {"jones": {"M5": "FIRE-NJC-20261216-0001", "C1": "FIRE-NJC-20261216-0002", "C1+H2": "FIRE-NJC-20261216-0003"},
        "wharton22": {"M5": "FIRE-BUR-20261216-0003", "C1": "FIRE-BUR-20261216-0004", "C1+H2": "FIRE-BUR-20261216-0005"}}
LIGHT = 4.5          # m/s, HRRR 10 m (EXP-021 crossover), fixed in the proposal
MIN_NEW = W.MIN_NEW_KM2


def main(root, scratch):
    res = {"experiment": "FireSim/EXP-2026-023", "light_ms": LIGHT, "fires": {}}
    for name, f in W.FIRES.items():
        cfg = json.load(open(W.ROOT / "fires" / "pinelands" / f["cfg"]))
        t_ign = W.ts(cfg["ignition_utc"]); il, io = cfg["ignition"]["lat"], cfg["ignition"]["lon"]
        obs = W.observed_series(f)
        mods = {}
        for row, run in ROWS[name].items():
            p = Path(scratch) / run / "arrival_seed0.npz"
            mods[row] = W.model_series({**f, "run": run}, scratch, obs, t_ign) if p.exists() else [None] * len(obs)
        iv = []
        for k, o in enumerate(obs):
            hb, hs = W.hrrr_toward(root, cfg, W.ts(o["t0"]), W.ts(o["t1"]), il, io)
            x = dict(t0=o["t0"], t1=o["t1"], obs_new_km2=o["new_km2"], obs_bearing=o["bearing"], hrrr_toward=hb, hrrr_ms=hs)
            for row in ROWS[name]:
                m = mods[row][k]
                ok = m is not None and hb is not None and m.get("new_km2", MIN_NEW) >= MIN_NEW
                x[row] = None if not ok else dict(bearing=m["bearing"], new_km2=m.get("new_km2"), minus_hrrr=round(W.adiff(m["bearing"], hb), 1))
            x["light"] = hb is not None and hs < LIGHT and o["new_km2"] >= MIN_NEW
            iv.append(x)
        key = [x for x in iv if x["light"] and x["C1+H2"] and abs(x["C1+H2"]["minus_hrrr"]) > 30]
        c1 = [x["C1"] for x in key if x["C1"]]
        n_ok = sum(abs(c["minus_hrrr"]) <= 20 for c in c1); n_off = sum(abs(c["minus_hrrr"]) > 30 for c in c1)
        res["fires"][name] = dict(intervals=iv, key_intervals=len(key), c1_scored=len(c1), c1_within20=n_ok, c1_off30=n_off)
    v = {}
    for name, r in res["fires"].items():
        n = r["c1_scored"]
        v[name] = "no verdict" if n < 2 else ("hold" if r["c1_within20"] >= 0.75 * n else ("not only the hold" if r["c1_off30"] >= 0.5 * n else "mixed"))
    if all(x == "hold" for x in v.values()):
        res["verdict"] = "THE HOLD IS THE CAUSE ON THE REAL FIRES"
    elif any(x == "not only the hold" for x in v.values()):
        res["verdict"] = "NOT ONLY THE HOLD"
    else:
        res["verdict"] = "NO VERDICT / MIXED"
    res["by_fire"] = v
    (W.OUT / "exp023_result.json").write_text(json.dumps(res, indent=1, default=str) + "\n")
    print(json.dumps({"verdict": res["verdict"], "by_fire": v, **{n: {k: r[k] for k in ("key_intervals", "c1_scored", "c1_within20", "c1_off30")} for n, r in res["fires"].items()}}, indent=1))
    for name, r in res["fires"].items():
        for x in r["intervals"]:
            print(name, x["t0"][5:16], "->", x["t1"][5:16], "hrrr", x["hrrr_toward"], x["hrrr_ms"], "light" if x["light"] else "     ",
                  *[f"{row} {(x[row] or {}).get('minus_hrrr')}" for row in ROWS[name]])
    chart(res)


def chart(res):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    col = {"M5": "#8c8c8c", "C1": "#2b6cb0", "C1+H2": "#c0392b"}
    fig, ax = plt.subplots(1, 2, figsize=(15, 5.5))
    for a, (name, r) in zip(ax, res["fires"].items()):
        for x in r["intervals"]:
            t0, t1 = datetime.fromisoformat(x["t0"][:19]), datetime.fromisoformat(x["t1"][:19])
            if x["light"]:
                a.axvspan(t0, t1, color="#f3e6b3", alpha=0.6, lw=0)
            if x["hrrr_toward"] is not None:
                a.hlines(x["hrrr_toward"], t0, t1, color="tab:orange", lw=4, alpha=0.7)
            for row, c in col.items():
                if x[row]:
                    a.hlines(x[row]["bearing"], t0, t1, color=c, lw=2, ls="--" if row != "C1" else "-")
        for row, c in col.items():
            a.plot([], [], color=c, ls="--" if row != "C1" else "-", label=f"FireSim {row} seed 0 spread bearing (modelled)")
        a.plot([], [], color="tab:orange", lw=4, label="HRRR 10 m wind, toward (modelled analysis)")
        a.fill_between([], [], color="#f3e6b3", label=f"light wind (HRRR < {LIGHT} m/s)")
        a.set_ylim(0, 360); a.set_yticks(range(0, 361, 45)); a.set_ylabel("bearing, deg from north (direction travelled)")
        a.set_title(f"{name}: verdict {res['by_fire'][name]}", fontsize=10); a.grid(alpha=0.3)
        a.tick_params(axis="x", labelrotation=30, labelsize=8); a.legend(fontsize=7.5, loc="lower left")
    fig.suptitle(f"EXP-2026-023: which rows follow a light wind on the real fires? {res['verdict']}", fontsize=12)
    fig.text(0.01, 0.01, "Sources: NOAA HRRR f00 (5 km around the ignition), NOAA VIIRS 375 m pass times; FireSim saved runs "
             + ", ".join(v for d in ROWS.values() for v in d.values()) + ".", fontsize=7)
    fig.tight_layout(rect=(0, 0.04, 1, 0.94)); fig.savefig(W.OUT / "71_pinelands_rows_bearing.png", dpi=120)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
