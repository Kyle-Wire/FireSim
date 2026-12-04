"""PROTOCOL-FIRE A45 step 1: TABLE.md and a45_terms.png from the cell-level compressor (gridzip-lab physics/fire_a45.py).

python scripts/a45_report.py results/a45
Reads <dir>/search.json (copied from gridzip-lab results/a45/search.json) and, if present, <dir>/area24.json (the
timestamped 24 h observed areas, disclosure only) with results/a41/summary.json for the model areas.
"""
import json, os, sys
import numpy as np

d = sys.argv[1]; S = json.load(open(os.path.join(d, "search.json")))
ORDER = ["marshall_2021", "east_troublesome_2020", "almeda_2020", "tubbs_2017", "camp_2018", "eaton_2025", "palisades_2025"]
SH = {f: f.split("_")[0][:4] for f in ORDER}; SH["east_troublesome_2020"] = "ET"
TITLE = {"over": "Over-burned against agreed (cells the model burned)", "miss": "Missed against agreed (cells the map burned)"}
sg = lambda v: "-" if v is None else f"{v:+.3f}"
L = ["# A45 step 1: which readings of a 30 m cell say where M5's spread went wrong?", "",
     "Exploration, no model change. Saved A41 M5 runs (8 seeds) on the seven fires, at the outline A41 scored. One row per (30 m cell, seed): "
     "over side y = 1 over-burned / 0 agreed among the cells the seed burned; miss side y = 1 missed / 0 agreed among the mapped cells. "
     "So each cell counts once per seed: its weight is its seed-mean burn probability. At most 10,000 rows per side per fire (seeded draw). "
     "Tables: FireSim `scripts/a45_cell_tables.py`. Search: gridzip-lab `physics/fire_a45.py` (Bernoulli code, fire constants, no offset, "
     "19 within-fire permutation nulls, 30 block-bootstrap re-searches on 3 km blocks, leave-one-fire-out held-out bits). Terms: "
     "gridzip-lab `physlib/terms.py` SPREAD_A45 (formula, meaning and source each). z0: WRF v4.6.1 VEGPARM.TBL MODIS Z0MAX by LANDFIRE EVT "
     "lifeform (`docs/sources/wind/wrf_vegparm_modis_z0.txt`).", "",
     "Lead rule (A45, as written): lowers held-out bits on at least 5 of 7 fires and keeps its sign on at least 5 of 7; counted only if the "
     "planted check and noise twin pass. 'Named' (pooled winner, bootstrap >= 0.5, bits saved above the null maximum) is shown beside it.", "",
     "## Cells per fire (seed-mean burn probability >= 0.5 for the km2; shares per seed)", "",
     "| Fire | Outline | Mapped km2 | Model km2 | Over-burned km2 | Missed km2 | Agreed km2 | Over share per seed | Missed share per seed | Burned via spots per seed |",
     "|---|---|---|---|---|---|---|---|---|---|"]
for f in ORDER:
    m = S["over"]["tables"][f]["meta"]; a = m["seed_mean_P_ge_half"]; p = m["per_seed"]
    L.append(f"| {f} | {m['outline']} {m['hours']} h | {a['mapped_km2']:.1f} | {a['model_km2']:.1f} | {a['over_km2']:.1f} | {a['missed_km2']:.1f} | "
             f"{a['agreed_km2']:.1f} | {p['over_share']:.2f} | {p['missed_share']:.2f} | {p['spot_share_of_burned']:.2f} |")
for side in ("over", "miss"):
    s = S[side]; ck = s["checks"]
    L += ["", f"## {TITLE[side]}", "",
          f"- Planted check ({ck['planted']['term']} +0.8 per sd on {ck['planted']['fire']}): pooled winner {ck['planted']['pooled_winner']}, "
          f"refit on the fire alone {ck['planted']['fire_alone_coef_per_sd']:.2f} per sd. **{'pass' if ck['planted']['pass_'] else 'FAIL'}**.",
          f"- Noise twin (every reading shuffled within each fire): pooled winner {ck['noise_twin']['pooled_winner']}. **{'pass' if ck['noise_twin']['pass_'] else 'FAIL'}**.",
          f"- Pooled winner: {s['winner']}; bits saved {s['bits_saved_per_reading']:.4f} per reading; null max {s['null_bits_saved']['max']:.4f}"
          + (" (**the nulls save as much: nothing can be named**)" if s["bits_saved_per_reading"] <= s["null_bits_saved"]["max"] else "") + ".", "",
          "| Term | Coef | Bootstrap | Named | Keeps sign (of 7) | Lowers held-out bits (of 7) | **Lead** | Held-out change, bits per cell (- = helps): " + ", ".join(SH[f] for f in ORDER) + " |",
          "|---|---|---|---|---|---|---|---|"]
    for t, v in sorted(s["terms"].items(), key=lambda kv: (-kv[1]["lead"], -kv[1]["lowers_heldout_on"], -kv[1]["keeps_sign_on"])):
        h = v["heldout"]; dd = ", ".join(f"{h[f]['formula_bpr'] - h[f]['constants_bpr']:+.3f}" for f in ORDER)
        L.append(f"| {t} | {sg(s['coef'].get(t))} | {v['bootstrap_share']:.2f} | {'yes' if v['named'] else 'no'} | {v['keeps_sign_on']} | "
                 f"{v['lowers_heldout_on']} | **{'lead' if v['lead'] else 'no'}** | {dd} |")
    L += ["", "Each fire alone (winner and coefficients):", "", "| Fire | Winner | Coefficients |", "|---|---|---|"]
    for f, r in s["each_fire_alone"].items():
        L.append(f"| {f} | {', '.join(r['winner']) or '(none)'} | {', '.join(f'{k} {v:+.2f}' for k, v in r['coef'].items())} |")
a24 = os.path.join(d, "area24.json")
if os.path.exists(a24):
    A = json.load(open(a24)); SM = json.load(open(os.path.join(d, "..", "a41", "summary.json")))["fires"]
    L += ["", "## M5 area at a timestamped observed area near 24 h (disclosure only, not a gate)", "", A["note"], "",
          "| Fire | Observed (status) | Time as stated | Hours after start | Observed km2 | M5 km2 then | Ratio | At the scored outline: hours, mapped km2, ratio |",
          "|---|---|---|---|---|---|---|---|"]
    for f in ORDER:
        r = A["fires"].get(f)
        if not r: continue
        m5 = SM[f]["M5"]; nt = f" ({r['note']}, {r['model_hours']} h)" if r.get("note") else ""
        L.append(f"| {f} | [{r['acres']:,} ac]({r['url']}) ({r['status']}) | {r['time']} | {r['hours_after_start']} | {r['observed_km2']:.1f} | "
                 f"{r['model_km2']:.1f}{nt} | {r['area_ratio']:.2f} | {m5['fit_outline']['hours']}, {m5.get('observed_km2', 0):.1f}, {m5['area_ratio']:.2f} |")
L += ["", "## Limits", "",
      "- Rows are (cell, seed) pairs and neighbouring cells are not independent: the block bootstrap and the leave-one-fire-out folds carry the "
      "evidence, not the row count.",
      "- Over side only: arrival-hour wind, RH, hour of day, spot origin (a missed cell has no model arrival). Miss side: window wind and RH.",
      "- spot_origin is a reading of the arrival grid (steepest-descent basins), not a saved ember log; on most fires most burned cells lie in "
      "spot-rooted basins, so it is close to 'far from the start'.",
      "- z0 depends on lifeform only (forest and town are both 0.5 m in the WRF MODIS table); wind_x_developed separates towns.",
      "- Fuel groups are LANDFIRE FBFM40 as read, before FireSim's fuel-disturbance rules; EVT is LANDFIRE 2016 on every fire.",
      "- Almeda: 6 of 8 seeds die near the ignition, so its over side is the two runaway seeds' area.",
      "- fuel_urban on the miss side is partly built in: M5 treats FBFM 91 as non-burnable, so it burns a mapped town cell only where its front "
      "crosses it. Mapped town cells were missed on 54-97 % of (cell, seed) rows against 8-75 % elsewhere (per fire, in the A45 FINDINGS).",
      "- fuel_slash: almost no slash cells (some on Tubbs only); constant on six fires, so it keeps no sign there and cannot lead.",
      "- The Bernoulli search does not hold one term per group (the over-side winner has both RH terms); the lead rule reads each term alone.",
      "- The 19 within-fire permutation nulls saved nothing (0.0000 bits per reading) on both sides.",
      "- No address, parcel or value in any output; the tables hold no coordinates."]
open(os.path.join(d, "TABLE.md"), "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")

import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
names = sorted(set(S["over"]["terms"]) | set(S["miss"]["terms"]), key=lambda t: [x["name"] for x in S["library_all"]].index(t))
fig, ax = plt.subplots(1, 2, figsize=(13, 0.42 * len(names) + 2.2), dpi=150, sharey=True); yy = np.arange(len(names))[::-1]
for k, side in enumerate(("over", "miss")):
    T = S[side]["terms"]
    low = [T[t]["lowers_heldout_on"] if t in T else np.nan for t in names]; kp = [T[t]["keeps_sign_on"] if t in T else np.nan for t in names]
    col = ["#c0392b" if t in T and T[t]["lead"] else "#2e86c1" for t in names]
    ax[k].barh(yy, low, 0.6, color=col, label="held-out fires where the term lowers bits")
    ax[k].scatter(kp, yy, marker="|", s=160, color="k", label="fires where it keeps its sign")
    for j, t in enumerate(names):
        if t not in T: ax[k].text(0.1, yy[j], "not defined on this side", va="center", fontsize=7, color="#7f8c8d")
        else: ax[k].text(7.15, yy[j], {1: "+", -1: "-"}.get(T[t]["pooled_sign"], "0") + (" LEAD" if T[t]["lead"] else ""), va="center", fontsize=8)
    ax[k].axvline(5, color="k", lw=0.8, ls="--"); ax[k].set_xlim(0, 8); ax[k].set_xticks(range(8))
    ax[k].set_yticks(yy)
    if k == 0: ax[k].set_yticklabels([n.replace("_", " ") for n in names])
    else: ax[k].tick_params(labelleft=False)
    ax[k].set_title(TITLE[side] + "\n(sign: + = more of that error where the reading is high)", fontsize=10); ax[k].set_xlabel("of 7 fires (lead needs 5 on both)")
ax[1].legend(fontsize=8, loc="lower right")
fig.suptitle("A45 step 1 (exploration): which cell readings say where M5's fire went too far or not far enough?", fontsize=11)
fig.tight_layout(); fig.savefig(os.path.join(d, "a45_terms.png")); print("wrote TABLE.md and a45_terms.png")
