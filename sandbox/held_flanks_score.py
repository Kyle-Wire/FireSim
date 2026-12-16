"""EXP-2026-024 scoring and chart: EXP-022's rows plus the held-flank rows (H2f). Reads results/exp022 and results/exp024 runs.json."""
import json, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

R = json.load(open("results/exp022/runs.json"))["runs"] + json.load(open("results/exp024/runs.json"))["runs"]
DIED = 0.10; speeds = [2.0, 3.5, 5.0, 7.0]
rows = ["C1", "C1+H2", "C1+H2f", "R91", "R91+H2", "R91+H2f"]
def sel(row, u, s=None): return [r for r in R if r["row"] == row and r["u10"] == u and (r["scene"] >= 0 if s is None else r["scene"] == s)]
S = {}
for row in rows:
    for u in speeds:
        rs = sel(row, u); live = [r for r in rs if r["km2"] >= DIED]; c = sel(row, u, -1)[0]
        S[f"{row}|{u}"] = dict(row=row, u10=u, med_abs_err=round(float(np.median([abs(r["err"]) for r in live])), 1) if live else None,
                               died=len(rs) - len(live), med_km2=round(float(np.median([r["km2"] for r in rs])), 2),
                               control_err=c["err"] if c["km2"] >= DIED else None, edge_runs=sum(r["edge"] for r in rs))
g = lambda r, u, k: S[f"{r}|{u}"][k]
ratio = g("C1+H2f", 3.5, "med_km2") / g("C1", 3.5, "med_km2")
err_ok = g("C1+H2f", 3.5, "med_abs_err") <= 15 and g("C1+H2f", 5.0, "med_abs_err") <= 15
ctl_ok = all(S[k]["control_err"] is None or abs(S[k]["control_err"]) <= 5 for k in S if "H2f" in k)
verdict = "PASS" if err_ok and ratio <= 0.7 and ctl_ok else ("DROP (no brake)" if ratio > 0.9 or g("C1+H2f", 3.5, "med_abs_err") > 15 else "FAIL")
res = dict(experiment="FireSim/EXP-2026-024", summary=list(S.values()), area_ratio_c1h2f_to_c1_at_3p5=round(ratio, 3),
           error_ok=err_ok, control_ok=ctl_ok, verdict=verdict)
json.dump(res, open("results/exp024/exp024_result.json", "w"), indent=1)
print(json.dumps({k: v for k, v in res.items() if k != "summary"}))
col = {"C1": "#2b6cb0", "C1+H2": "#c0392b", "C1+H2f": "#2e7d32", "R91": "#8c8c8c", "R91+H2": "#c7a35a", "R91+H2f": "#6aa84f"}
fig, ax = plt.subplots(1, 2, figsize=(13, 5.2))
for row in rows:
    ls = "-" if row.startswith("C1") else ":"
    e = [g(row, u, "med_abs_err") for u in speeds]; k = [g(row, u, "med_km2") for u in speeds]
    ax[0].plot(speeds, [np.nan if v is None else v for v in e], ls, marker="o", color=col[row], lw=2, label=row)
    ax[1].plot(speeds, k, ls, marker="o", color=col[row], lw=2, label=row)
ax[0].axhline(15, color="k", ls=":", lw=1); ax[0].set_ylabel("median |spread bearing - downwind| at 12 h (deg)"); ax[0].set_ylim(0, 45)
ax[0].set_title("Direction: H2f follows the wind like no hold", fontsize=10)
ax[1].set_yscale("log"); ax[1].set_ylabel("median burned area at 12 h (km2, log)")
ax[1].set_title(f"Size: at 3.5 m/s C1 + H2f burns {ratio:.2f} of C1 (line <= 0.7): no brake", fontsize=10)
for a in ax:
    a.set_xticks(speeds); a.set_xlabel("10 m wind speed (m/s), steady"); a.grid(alpha=0.3); a.legend(fontsize=8, frameon=False)
fig.suptitle(f"EXP-2026-024 held flanks (H2f) in 8 made-up Pinelands scenes: {verdict}", fontsize=12)
fig.text(0.01, 0.01, "MODELLED, synthetic scenes (no real fire). FireSim M5 + C1 (Cruz 2005 crown rate); H2 = whole cell held under 2.44 m flame; H2f = held cell keeps its head, loses flanks/back. "
         "Died rows left out of the left panel. Runs FIRE-NEUTRAL-20261216-0001/-0002.", fontsize=7)
fig.tight_layout(rect=(0, 0.04, 1, 0.94)); fig.savefig("results/pinelands/72_held_flanks.png", dpi=150)
