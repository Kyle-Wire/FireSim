"""Chart for EXP-2026-013 (observed stations vs HRRR analysis). Written fresh 16 Dec 2026."""
import csv, datetime as dt, json
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
OUT = Path(__file__).resolve().parents[1] / "results" / "pinelands"
rows = list(csv.DictReader(open(OUT / "exp013_hours.csv")))
res = json.load(open(OUT / "exp013_result.json"))
fig, ax = plt.subplots(3, 1, figsize=(11, 9), sharex=True)
cols = {"KMJX": "#1f77b4", "KWRI": "#2ca02c", "KBLM": "#9467bd", "KNEL": "#8c564b", "JCNERR (coast)": "#7f7f7f"}
for k, c in cols.items():
    rr = [r for r in rows if r["station"] == k]
    t = [dt.datetime.fromisoformat(r["time"][:19]) for r in rr]
    f = lambda key: [float(r[key]) if r[key] not in ("", "None") else None for r in rr]
    ax[0].plot(t, f("obs_dir"), "o", color=c, ms=4, label=f"{k} observed")
    ax[0].plot(t, f("hrrr_dir"), "-", color=c, lw=1, alpha=0.8)
    ax[1].plot(t, f("obs_spd"), "o", color=c, ms=4); ax[1].plot(t, f("hrrr_spd"), "-", color=c, lw=1)
    ax[2].plot(t, f("obs_rh"), "o", color=c, ms=4); ax[2].plot(t, f("hrrr_rh"), "-", color=c, lw=1)
ax[0].set_ylabel("wind from (deg)"); ax[0].set_ylim(150, 360)
ax[1].set_ylabel("10 m wind (m/s)"); ax[2].set_ylabel("2 m relative humidity (%)")
ax[0].legend(ncol=3, fontsize=8, loc="lower left")
ax[0].set_title("Jones Road run, 22-23 Apr 2025: stations (dots, observed) vs HRRR analysis (lines, modelled)\n"
                + ", ".join(f"{k} dir {v['dir_diff_deg_clockwise']:+.0f} deg, speed {100*v['speed_bias']:+.0f} %"
                            for k, v in res["stations"].items() if k != "JCNERR (coast)"), fontsize=9.5)
for a in ax:
    a.axvspan(dt.datetime(2025, 4, 22, 17, 30), dt.datetime(2025, 4, 23, 8), color="#ff7f0e", alpha=0.08)
ax[2].text(dt.datetime(2025, 4, 22, 17, 40), 85, "main run (reported start to last big VIIRS growth)", fontsize=8, color="#b35900")
ax[2].tick_params(axis="x", rotation=30)
fig.text(0.01, 0.005, "Sources: NOAA Global Hourly (ISD), NOAA HRRR f00 nearest cell, 10 m winds rotated from grid to earth. "
         "UTC. FireSim EXP-2026-013, input check only.", fontsize=7.5)
fig.tight_layout(rect=(0, 0.02, 1, 1)); fig.savefig(OUT / "58_jones_road_weather.png", dpi=130)
