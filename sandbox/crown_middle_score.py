"""EXP-2026-025 scoring and chart (after the runs; reads results/exp025/runs.json and, for the bit-check, results/exp022/runs.json).

Pass line (proposal, fixed before the run): a row "is the middle" if at 3.5 and 5 m/s its median 12 h area is <= 0.75 of C1's AND
>= 3x R91's, its median |bearing error| <= 15 deg, and the uniform control is within 5 deg. Drop: area at 3.5 m/s > 0.9 of C1's
or < 3x R91's. Rows under 0.10 km2 count as died (EXP-022 rule).
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

R = json.load(open("results/exp025/runs.json"))["runs"]
OLD = json.load(open("results/exp022/runs.json"))["runs"]
DIED = 0.10
speeds = [2.0, 3.5, 5.0, 7.0]
rows = ["R91", "C1", "C1+CS1", "AS", "AS+CS1"]


def sel(rs, row, u, s=None):
    return [r for r in rs if r["row"] == row and r["u10"] == u and (r["scene"] >= 0 if s is None else r["scene"] == s)]


# bit-check: R91 and C1 rows must equal EXP-022's
bit = all(abs(a["km2"] - b["km2"]) < 1e-9 and a["err"] == b["err"]
          for row in ("R91", "C1") for u in speeds for s in range(-1, 8)
          for a in sel(R, row, u, s) for b in sel(OLD, row, u, s))

S = {}
for row in rows:
    for u in speeds:
        rs = sel(R, row, u); live = [r for r in rs if r["km2"] >= DIED]; c = sel(R, row, u, -1)[0]
        S[(row, u)] = dict(row=row, u10=u, med_km2=round(float(np.median([r["km2"] for r in rs])), 2),
                           med_abs_err=round(float(np.median([abs(r["err"]) for r in live])), 1) if live else None,
                           med_reach_km=round(float(np.median([r["reach_km"] for r in live])), 2) if live else None,
                           died=len(rs) - len(live), edge=sum(r["edge"] for r in rs),
                           control_err=c["err"] if c["km2"] >= DIED else None)
verdicts = {}
for row in ("C1+CS1", "AS", "AS+CS1"):
    ok = True
    for u in (3.5, 5.0):
        k = S[(row, u)]; r_c1 = k["med_km2"] / S[("C1", u)]["med_km2"]; r_r91 = k["med_km2"] / max(S[("R91", u)]["med_km2"], 1e-9)
        ok &= r_c1 <= 0.75 and r_r91 >= 3.0 and k["med_abs_err"] is not None and k["med_abs_err"] <= 15
    ok &= all(S[(row, u)]["control_err"] is None or abs(S[(row, u)]["control_err"]) <= 5 for u in speeds)
    a35 = S[(row, 3.5)]["med_km2"]
    drop = a35 > 0.9 * S[("C1", 3.5)]["med_km2"] or a35 < 3.0 * S[("R91", 3.5)]["med_km2"]
    verdicts[row] = "PASS (the middle)" if ok else ("DROP" if drop else "FAIL")
res = dict(experiment="FireSim/EXP-2026-025", bit_identical_to_exp022=bit, verdicts=verdicts,
           area_vs_c1={row: {u: round(S[(row, u)]["med_km2"] / S[("C1", u)]["med_km2"], 3) for u in speeds} for row in rows},
           summary=list(S.values()))
json.dump(res, open("results/exp025/exp025_result.json", "w"), indent=1)
print(json.dumps({k: v for k, v in res.items() if k != "summary"}, indent=1))
for k in S.values():
    print(k)

col = {"R91": "#8c8c8c", "C1": "#2b6cb0", "C1+CS1": "#2e7d32", "AS": "#c0392b", "AS+CS1": "#e08e0b"}
fig, ax = plt.subplots(1, 3, figsize=(17, 5.2))
for row in rows:
    ls = "-" if "CS1" in row else ("--" if row == "AS" else ":")
    e = [S[(row, u)]["med_abs_err"] for u in speeds]; a = [S[(row, u)]["med_km2"] for u in speeds]
    rr = [S[(row, u)]["med_reach_km"] for u in speeds]
    ax[0].plot(speeds, a, ls, marker="o", color=col[row], lw=2, label=row)
    ax[1].plot(speeds, [np.nan if v is None else v for v in rr], ls, marker="o", color=col[row], lw=2, label=row)
    ax[2].plot(speeds, [np.nan if v is None else v for v in e], ls, marker="o", color=col[row], lw=2, label=row)
ax[0].set_yscale("log"); ax[0].set_ylabel("median burned area at 12 h (km2, log)"); ax[0].set_title("Size", fontsize=10)
ax[1].set_ylabel("median distance, ignition to burned-area centre (km)"); ax[1].set_title("Forward reach", fontsize=10)
ax[2].axhline(15, color="k", ls=":", lw=1); ax[2].set_ylim(0, 30)
ax[2].set_ylabel("median |spread bearing - downwind| (deg)"); ax[2].set_title("Direction (line 15 deg)", fontsize=10)
for a in ax:
    a.set_xticks(speeds); a.set_xlabel("10 m wind speed (m/s), steady"); a.grid(alpha=0.3); a.legend(fontsize=8, frameon=False)
v = "; ".join(f"{k} {w}" for k, w in verdicts.items())
fig.suptitle(f"EXP-2026-025 thin-canopy middle in 8 made-up Pinelands scenes, no hold: {v}", fontsize=12)
fig.text(0.01, 0.01, "MODELLED, synthetic scenes (no real fire), 12 h, embers on. R91 = M5 crown rate; C1 = Cruz 2005; CS1 = crown-fire "
         "length-to-breadth 1 + 0.125 V (Rothermel 1991 RP-438 eq. 10); AS = Anderson et al. 2015 shrubland rate in SH cells. "
         "Run FIRE-NEUTRAL-20261216-0001 (cloud-local id, EXP-2026-025).", fontsize=7)
fig.tight_layout(rect=(0, 0.04, 1, 0.94))
os.makedirs("results/pinelands", exist_ok=True)
fig.savefig("results/pinelands/73_crown_middle.png", dpi=150)
