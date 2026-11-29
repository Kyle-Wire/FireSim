"""Summarise and plot a wind_check.py table (read-only: reads station and HRRR numbers, runs no model).

python scripts/input_check_wind.py <table.csv> <stations.json> <start UTC> <out stem> [split UTC ...]

Writes <out stem>.json (per station: hours, observed and HRRR 10 m mean, ratio, bias, RMSE, correlation, gust ratio,
for the whole window and for each sub-window cut at the split times) and <out stem>.png (time series per station).
Observed RAWS 20 ft wind is already brought to 10 m (x 1.15) by wind_check.py; FireSim divides the HRRR 10 m wind by
1.15 to get its 20 ft wind, so every ratio here is the same at 20 ft.
"""
import csv, json, sys
from datetime import datetime, timedelta, timezone
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

table, stations, start, stem = sys.argv[1:5]
P = lambda s: datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
t0 = P(start); splits = [P(s) for s in sys.argv[5:]]
meta = {s["id"]: s for s in json.load(open(stations))}
rows = {}
with open(table, newline="") as fh:
    for r in csv.DictReader(fh):
        rows.setdefault(r["id"], []).append({k: (float(v) if k not in ("id", "kind") else v) for k, v in r.items()})


def stats(rs):
    o = np.array([r["obs"] for r in rs]); m = np.array([r["h10"] for r in rs])
    og = np.array([r["obs_gust"] for r in rs]); mg = np.array([r["hrrr_gust"] for r in rs]); g = np.isfinite(og)
    if len(o) == 0:
        return dict(hours=0)
    return dict(hours=len(o), obs_mean=round(o.mean(), 2), hrrr_mean=round(m.mean(), 2), ratio=round(m.mean() / max(o.mean(), 1e-9), 3),
                bias=round((m - o).mean(), 2), rmse=round(float(np.sqrt(((m - o) ** 2).mean())), 2),
                r=round(float(np.corrcoef(o, m)[0, 1]), 3) if len(o) > 2 and o.std() > 0 and m.std() > 0 else None,
                obs_max=round(o.max(), 2), hrrr_max=round(m.max(), 2),
                gust_hours=int(g.sum()), obs_gust_mean=round(og[g].mean(), 2) if g.any() else None,
                hrrr_gust_mean=round(mg[g].mean(), 2) if g.any() else None,
                gust_ratio=round(mg[g].mean() / og[g].mean(), 3) if g.any() and og[g].mean() > 0 else None,
                obs_gust_max=round(og[g].max(), 2) if g.any() else None, hrrr_gust_max=round(mg[g].max(), 2) if g.any() else None,
                dir_mae_deg=round(float(np.nanmean(np.abs([r["dir_diff"] for r in rs]))), 1))


edges = [t0] + splits + [t0 + timedelta(hours=10 ** 4)]
out = dict(table=table, start_utc=start, splits_utc=sys.argv[5:], stations={})
for sid, rs in rows.items():
    s = meta.get(sid, {})
    d = dict(kind=rs[0]["kind"], name=s.get("name"), lat=s.get("lat"), lon=s.get("lon"), whole=stats(rs))
    for a, b in zip(edges[:-1], edges[1:]):
        sub = [r for r in rs if a <= t0 + timedelta(hours=r["hour"]) < b]
        d[f"{a:%d}Oct{a:%H}Z-end" if b == edges[-1] else f"{a:%d}Oct{a:%H}Z-{b:%d}Oct{b:%H}Z"] = stats(sub)
    out["stations"][sid] = d
W = [v["whole"] for v in out["stations"].values() if v["whole"]["hours"]]
R = np.array([w["ratio"] for w in W]); O = np.array([w["obs_mean"] for w in W])
out["all"] = dict(stations=len(W), median_ratio=round(float(np.median(R)), 3), mean_bias=round(float(np.mean([w["bias"] for w in W])), 2),
                  mean_rmse=round(float(np.mean([w["rmse"] for w in W])), 2),
                  median_r=round(float(np.median([w["r"] for w in W if w["r"] is not None])), 3),
                  windy_median_ratio=round(float(np.median(R[O >= 5])), 3) if (O >= 5).any() else None,
                  median_gust_ratio=round(float(np.median([w["gust_ratio"] for w in W if w["gust_ratio"]])), 3))
json.dump(out, open(stem + ".json", "w"), indent=1)

ids = list(rows); n = len(ids); nc = 5; nr = int(np.ceil(n / nc))
fig, axs = plt.subplots(nr, nc, figsize=(4 * nc, 2.5 * nr), sharex=True, squeeze=False)
for ax, sid in zip(axs.flat, ids):
    rs = rows[sid]; t = [r["hour"] + 0.5 for r in rs]
    ax.plot(t, [r["obs"] for r in rs], "k-", lw=1.2, label="observed 10 m")
    ax.plot(t, [r["h10"] for r in rs], "b-", lw=1.2, label="HRRR 10 m")
    ax.plot(t, [r["obs_gust"] for r in rs], "k:", lw=1, label="observed gust")
    ax.plot(t, [r["hrrr_gust"] for r in rs], "b:", lw=1, label="HRRR gust")
    w = out["stations"][sid]["whole"]
    ax.set_title(f"{sid} {meta.get(sid, {}).get('name', '')[:18]}  ratio {w['ratio']:.2f}  r {w['r'] if w['r'] is not None else float('nan'):.2f}", fontsize=8)
    for sp in splits:
        ax.axvline((sp - t0) / timedelta(hours=1), color="0.6", lw=0.6)
    ax.tick_params(labelsize=7)
for ax in axs.flat[n:]:
    ax.axis("off")
axs.flat[0].legend(fontsize=6)
for ax in axs[-1]:
    ax.set_xlabel(f"hours after {start} (MDT = UTC-6)", fontsize=7)
fig.suptitle(f"Station wind against HRRR 10 m (as FireSim reads it: analysis f00, mid-hour), m/s; window from {start}", fontsize=10)
fig.tight_layout(); fig.savefig(stem + ".png", dpi=100)
print(json.dumps(out["all"]))
for sid, d in out["stations"].items():
    print(sid, {k: (v.get("ratio"), v.get("bias"), v.get("r"), v.get("gust_ratio")) for k, v in d.items() if isinstance(v, dict)})
