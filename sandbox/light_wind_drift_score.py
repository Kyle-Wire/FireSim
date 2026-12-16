"""EXP-2026-022 scoring and chart (after the runs; reads results/exp022/runs.json only).

Deviation, disclosed in the result: the proposal called a row "died" under 0.05 km2, below the 150 m ignition disc
itself (0.071 km2), so a row that never left its disc would get a bearing from cell rounding. Rows under 0.10 km2 are
reported as died here.
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

D = sys.argv[1] if len(sys.argv) > 1 else "results/exp022"
R = json.load(open(os.path.join(D, "runs.json")))["runs"]
DIED = 0.10
rows = ["R91", "R91+H2", "C1", "C1+H2", "C1+H2 no embers"]
speeds = sorted({r["u10"] for r in R})


def sel(row, u, scene=None):
    return [r for r in R if r["row"] == row and r["u10"] == u and ((r["scene"] >= 0) if scene is None else r["scene"] == scene)]


summary = {}
for row in rows:
    for u in speeds:
        rs = sel(row, u)
        live = [r for r in rs if r["km2"] >= DIED]
        e = np.array([abs(r["err"]) for r in live])
        ctl = sel(row, u, -1)[0]
        summary[f"{row}|{u}"] = dict(
            row=row, u10=u, n=len(rs), died=len(rs) - len(live),
            med_abs_err=None if not len(e) else round(float(np.median(e)), 1),
            med_signed_err=None if not live else round(float(np.median([r["err"] for r in live])), 1),
            med_km2=round(float(np.median([r["km2"] for r in rs])), 2),
            hot_share=round(float(np.median([r["hot_share"] for r in rs])), 3),
            control_err=None if ctl["km2"] < DIED else ctl["err"], control_km2=ctl["km2"], control_edge=ctl["edge"],
            edge_runs=sum(r["edge"] for r in rs))
for k, v in summary.items():
    print(f"{v['row']:16s} u10 {v['u10']}: |err| med {v['med_abs_err']}, signed {v['med_signed_err']}, died {v['died']}/{v['n']}, "
          f"km2 {v['med_km2']}, hot {v['hot_share']}, control err {v['control_err']} ({v['control_km2']} km2)")

g = lambda row, u: summary[f"{row}|{u}"]
ctl_ok = all(g(r, u)["control_err"] is None or abs(g(r, u)["control_err"]) <= 5 for r in rows for u in speeds)
c1h2_35, c1_35, c1h2_7 = g("C1+H2", 3.5)["med_abs_err"], g("C1", 3.5)["med_abs_err"], g("C1+H2", 7.0)["med_abs_err"]
emb = [abs(((a["bearing"] - b["bearing"]) + 180) % 360 - 180) for u in speeds for a in sel("C1+H2", u) for b in sel("C1+H2 no embers", u)
       if a["scene"] == b["scene"] and a["km2"] >= DIED and b["km2"] >= DIED]
verdict = dict(
    engine_check=ctl_ok,
    h2_drives=bool(c1h2_35 is not None and c1h2_35 >= 30 and c1_35 is not None and c1_35 <= 15 and c1h2_7 is not None and c1h2_7 <= 15),
    patchwork_alone=bool(c1_35 is not None and c1_35 >= 30),
    embers_carry=bool(len(emb) and np.median(emb) > 20), embers_bearing_shift_med=round(float(np.median(emb)), 1) if emb else None)
print(verdict)
json.dump(dict(experiment="FireSim/EXP-2026-022", died_km2=DIED, summary=list(summary.values()), verdict=verdict),
          open(os.path.join(D, "exp022_result.json"), "w"), indent=1)

# chart: |bearing error| vs wind, per row (scenes as dots, median line), and two shapes at 3.5 m/s
fig = plt.figure(figsize=(14, 6.2))
ax = fig.add_axes([0.05, 0.16, 0.40, 0.72])
col = {"R91": "#8c8c8c", "R91+H2": "#c7a35a", "C1": "#2b6cb0", "C1+H2": "#c0392b", "C1+H2 no embers": "#e8a09a"}
for j, row in enumerate(rows):
    xs, ys, mx, my = [], [], [], []
    for u in speeds:
        live = [r for r in sel(row, u) if r["km2"] >= DIED]
        xs += [u + (j - 2) * 0.08] * len(live); ys += [abs(r["err"]) for r in live]
        if live:
            mx.append(u + (j - 2) * 0.08); my.append(np.median([abs(r["err"]) for r in live]))
    ax.scatter(xs, ys, s=12, color=col[row], alpha=0.55)
    ax.plot(mx, my, "-o", color=col[row], lw=2, ms=5, label=row)
ax.axhspan(0, 15, color="#2e7d32", alpha=0.07); ax.axhline(30, color="k", ls=":", lw=1)
ax.text(7.25, 31, "30 deg line", fontsize=8, va="bottom", ha="right")
ax.set_xlabel("10 m wind speed (m/s), steady, toward 142 deg"); ax.set_ylabel("|spread bearing - downwind| at 12 h (deg)")
ax.set_xticks(speeds); ax.set_ylim(0, 100); ax.legend(fontsize=8, frameon=False, loc="upper right")
ax.set_title("Bearing error vs wind (8 made-up Pinelands scenes; rows that never left the\nignition disc left out: R91+H2 died in 22 of 32)", fontsize=10)
for k, (s, row) in enumerate([(0, "C1"), (0, "C1H2")]):
    p = os.path.join(D, f"shape_s{s}_{row}.npz")
    if not os.path.exists(p):
        continue
    z = np.load(p); a = z["arr"] / 60.0; hot = z["hot"]
    axs = fig.add_axes([0.49 + k * 0.235, 0.16, 0.22, 0.72])
    axs.imshow(np.where(hot, 1.0, 0.0), origin="lower", cmap="Greys", vmin=0, vmax=3.5, extent=[0, 10, 0, 10])
    im = axs.imshow(a, origin="lower", cmap="inferno_r", vmin=0, vmax=12, extent=[0, 10, 0, 10], alpha=0.9)
    iy, ix = z["ign"]; axs.plot(ix * 0.03, iy * 0.03, "c*", ms=12)
    t = np.radians(90 - 142); axs.annotate("", xy=(ix * 0.03 + 2.5 * np.cos(t), iy * 0.03 + 2.5 * np.sin(t)), xytext=(ix * 0.03, iy * 0.03),
                                         arrowprops=dict(arrowstyle="->", color="#1f77b4", lw=2))
    axs.set_title(f"scene 0, 3.5 m/s: {row.replace('C1H2', 'C1 + H2')}\ngrey = can carry fire under H2 (flame >= 2.44 m),\nwhite = held; arrow = wind", fontsize=9)
    axs.set_xlabel("km"); axs.set_yticks([] if k else axs.get_yticks())
cb = fig.add_axes([0.955, 0.2, 0.01, 0.6]); fig.colorbar(im, cax=cb, label="arrival (h)")
fig.text(0.05, 0.02, "MODELLED, synthetic scenes (no real fire). FireSim M5 + switches C1 (Cruz 2005 crown rate), H2 (2.44 m held edge from the start); "
         "fuel shares from Jones Road burned ground (EXP-015),\nnight moisture 8/9/10 %, live L3. EXP-2026-022, run FIRE-NEUTRAL-20261216-0001.", fontsize=7.5)
fig.savefig(os.path.join("results", "pinelands", "70_light_wind_drift.png"), dpi=150)
print("chart written")
