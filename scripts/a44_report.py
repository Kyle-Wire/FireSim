"""PROTOCOL-FIRE A44: TABLE.md, A43's keep rule and a plain chart (a44.png) from results/a44/score/<fire>.json (scripts/a44_score.py).
A copy of scripts/a41_report.py: the "N1" arm in the score files is M5 + U1b here.

python scripts/a44_report.py results/a44
"""
import json, os, sys
import numpy as np

d = sys.argv[1]; sd = os.path.join(d, "score")
ORDER = ["marshall_2021", "east_troublesome_2020", "almeda_2020", "tubbs_2017", "camp_2018", "eaton_2025", "palisades_2025"]
R = {f: json.load(open(os.path.join(sd, f"{f}.json"))) for f in ORDER if os.path.exists(os.path.join(sd, f"{f}.json"))}
fires = [f for f in ORDER if f in R]; n = len(fires)
RL = json.load(open(os.path.join(d, "runlog.json"))) if os.path.exists(os.path.join(d, "runlog.json")) else {}


def rerun(f):   # N1 seeds rerun after the cap, and M5 capped seeds, on this fire (RUNLOG.md)
    if f not in RL:
        return "not logged"
    a = [f"s{r['seed']} capped at h{r['simulated_hour_at_stop']:.1f}, rerun" if r["simulated_hour_at_stop"] is not None else f"s{r['seed']} failed, rerun" for r in RL[f]["n1_reruns"]]
    return (", ".join(a) or "none") + " / M5: " + ("none capped" if not RL[f]["m5"]["capped"] else f"{len(RL[f]['m5']['capped'])} capped")
f3 = lambda v: "-" if v is None else f"{v:.3f}"; sg = lambda v: "-" if v is None else f"{v:+.3f}"
better = [f for f in fires if R[f]["N1"]["house_part"] < R[f]["M5"]["house_part"]]
med = lambda k, m: float(np.median([R[f][m][k] for f in fires]))
dA = med("auc", "N1") - med("auc", "M5"); dJ = med("jaccard", "N1") - med("jaccard", "M5")
dA_pf = float(np.median([R[f]["N1"]["auc"] - R[f]["M5"]["auc"] for f in fires])); dJ_pf = float(np.median([R[f]["N1"]["jaccard"] - R[f]["M5"]["jaccard"] for f in fires]))
alm = R.get("almeda_2020", {}).get("N1", {}); alm_seeds = [j > 0 for j in alm.get("jaccard_seeds", [])]
r1 = dJ >= 0.03                                                        # A43 step 5: median Jaccard rises by at least 0.03
r2 = sum(alm_seeds) >= 6 and alm.get("area_ratio") is not None and 0.33 <= alm["area_ratio"] <= 3.0   # Almeda burns in >= 6 of 8, ratio 0.33-3
r3 = len(better) >= 4                                                  # house part better on at least 4 of 7
kept = r1 and r2 and r3 and n == 7
rule = dict(fires_scored=n, house_part_better_on=len(better), house_part_better=better, median_auc_M5=med("auc", "M5"), median_auc_U1b=med("auc", "N1"),
            median_auc_rise=dA, median_of_per_fire_auc_change=dA_pf, median_jaccard_M5=med("jaccard", "M5"), median_jaccard_U1b=med("jaccard", "N1"),
            median_jaccard_change=dJ, median_of_per_fire_jaccard_change=dJ_pf, almeda_seeds_burning=int(sum(alm_seeds)), almeda_area_ratio=alm.get("area_ratio"),
            parts=dict(jaccard_rise_0_03=r1, almeda_6_of_8_ratio_0_33_to_3=r2, house_part_4_of_7=r3),
            kept=kept, label="exploration: every fire here was seen before (four calibration, three spent blind)")
json.dump(dict(rule=rule, fires={f: {("U1b" if m == "N1" else m): {k: v for k, v in R[f][m].items() if k != "jaccard_seeds"} for m in ("M5", "N1")} for f in fires}),
          open(os.path.join(d, "summary.json"), "w"), indent=1, default=float)
yes = lambda b: "**met**" if b else "**not met**"
L = ["# A44: M5 + U1b (town cells burn as FM9, no embers onto them) against M5 on the seven fires", "",
     "PROTOCOL-FIRE A43 step 5 / A44 (gridzip-lab `physics/PROTOCOL-FIRE.md`). **Exploration**: all seven fires were seen before; nothing here is a blind score.",
     "Runs: the FREEZE command (model code 52a2c69) plus `--urban-fuel fm9n`, 8 seeds, one seed per run, CPU, 115-minute cap (`run.sh`). "
     "U1b: FBFM 91 cells whose LANDFIRE EVT is Developed-Low, -Medium or -Open Space burn as Anderson FM9 (hardwood litter, Moran et al. 2025's nearest stock model); "
     "embers cannot light those cells (FlamMap's convention). No fitted number. Scorer: `scripts/a44_score.py` (a copy of A41's).", "",
     "## Keep rule (A43 step 5, fixed before any run; A44: unchanged)", "",
     f"- Median Jaccard at each fire's scored outline rises by at least 0.03: {med('jaccard', 'M5'):.3f} -> {med('jaccard', 'N1'):.3f} ({dJ:+.3f}). {yes(r1)} (median of per-fire changes: {dJ_pf:+.3f})",
     f"- Almeda burns more than 0 km2 in at least 6 of 8 seeds, median area ratio 0.33-3 at its scored outline: {int(sum(alm_seeds))} of 8 seeds, ratio "
     f"{alm.get('area_ratio', float('nan')):.2f} (seed mean; per-seed areas are not saved for blind fires, but all 8 seeds' Jaccard is 0.05-0.06, so they burn alike). {yes(r2)}",
     f"- House part of A8 better on at least 4 of 7 fires: {len(better)} of {n} ({', '.join(better) or 'none'}). {yes(r3)}",
     f"- Beside it (not in the rule): median house AUC {med('auc', 'M5'):.3f} -> {med('auc', 'N1'):.3f} ({dA:+.3f}; median of per-fire changes {dA_pf:+.3f}).",
     "", (f"**U1b {'is kept as a candidate (M6 to be frozen)' if kept else 'is not kept'}.**" if n == 7 else f"**No verdict yet: {n} of 7 fires scored.**"), "",
     "## Per fire", "", "House part = bits per house / bits at the fire's own loss rate (lower is better; 1 = no better than the rate). "
     "Calibration fires: every labelled USGS point, fit outline = last in-window outline not from GeoMAC. Blind fires: population B, G3 outline.", "",
     "| Fire | Kind | Houses (lost) | House part M5 | U1b | Change | AUC M5 | U1b | Change | Outline | Jaccard M5 | U1b | Change | Houses expected lost M5 / U1b | U1b seeds rerun / M5 seeds capped |",
     "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for f in fires:
    a, b = R[f]["M5"], R[f]["N1"]
    L.append(f"| {f} | {R[f]['kind']} | {a['n']} ({a['destroyed']}) | {f3(a['house_part'])} | {f3(b['house_part'])} | {sg(b['house_part'] - a['house_part'])} | "
             f"{f3(a['auc'])} | {f3(b['auc'])} | {sg(b['auc'] - a['auc'])} | {a['fit_outline']['source']} {a['fit_outline']['hours']} h | "
             f"{f3(a['jaccard'])} | {f3(b['jaccard'])} | {sg(b['jaccard'] - a['jaccard'])} | {a['sum_p']:.0f} / {b['sum_p']:.0f} | {rerun(f)} |")
ar = lambda v: "-" if v is None else f"{v:.2f}"; km = lambda v: "-" if v is None else f"{v:.1f}"
L += ["", "## Burned area and houses lost, model against record", "",
      "Area: model burned area at the scored outline's time (seed mean) over the mapped area of that outline (1 = right size; "
      "it says nothing about place, which Jaccard measures). Houses: the model's expected houses lost (sum of p) against the record's "
      "destroyed count, on the scored population (every labelled USGS point on calibration fires, population B on blind fires).", "",
      "| Fire | Outline | Mapped km2 | Model km2 M5 / U1b | Area ratio M5 | U1b | Houses scored | Recorded lost | Expected lost M5 | U1b | Ratio M5 | U1b |",
      "|---|---|---|---|---|---|---|---|---|---|---|---|"]
for f in fires:
    a, b = R[f]["M5"], R[f]["N1"]
    L.append(f"| {f} | {a['fit_outline']['source']} {a['fit_outline']['hours']} h | {km(a.get('observed_km2'))} | {km(a.get('model_km2'))} / {km(b.get('model_km2'))} | "
             f"{ar(a.get('area_ratio'))} | {ar(b.get('area_ratio'))} | {a['n']} | {a['destroyed']} | {a['sum_p']:.0f} | {b['sum_p']:.0f} | "
             f"{a['sum_p'] / a['destroyed']:.2f} | {b['sum_p'] / b['destroyed']:.2f} |")
cal = [f for f in fires if "nbr" in R[f]["M5"]]
if cal:
    L += ["", "## Neighbours-lost, model against record (calibration fires; A40-correction diagnostic, untimed)", "",
          "Share of buildings within 30 m the model lit (seed mean) against the share the record lost; Pearson over labelled buildings with a neighbour. "
          "Not computed on the blind fires (model buildings and records are different point sets there).", "",
          "| Fire | M5 vs record | U1b vs record | M5 vs loss | U1b vs loss |", "|---|---|---|---|---|"]
    for f in cal:
        a, b = R[f]["M5"]["nbr"], R[f]["N1"]["nbr"]
        L.append(f"| {f} | {sg(a['vs_record'])} | {sg(b['vs_record'])} | {sg(a['vs_loss'])} | {sg(b['vs_loss'])} |")
L += ["", "## Disclosures", "",
      "- Calibration M5 is the A35 M4 8-seed run with p = 0.7121 x lit share (as A35-A40); U1b runs were made with `--house-survival 0.7121`, so their p already holds S1.",
      "- Blind M5 numbers are A38's stored scores; the U1b blind numbers come from the same `blind_score.score` with only the run folder changed and the seal check widened to allow "
      "the U1/U1b option files (firesim/urban.py, real.py, rothermel.py, data/urban_fuels.csv) and firesim/structures.py, checked and logged in `RUNLOG.md`.",
      "- Area columns were added to the A44 scorer after the first scoring pass (the same lines A41's scorer has); the files were rescored whole and the other numbers did not change.",
      "- \"Median Jaccard rises\" is read as the change between the two medians; the median of per-fire changes is shown beside them.",
      "- Tubbs and Camp have no pre-fire outlines (A40); U1b runs on the model's buildings as M5 does (USGS points on calibration fires, Overture 2026 points on blind fires).",
      "- run.sh reruns a seed whole when it ends without a result (the 115-minute cap included); the M5 runs kept a capped seed as a partial result. "
      "A rerun uses the same seed number and so the same random draws; only wall time differs. Every rerun and every capped M5 seed is in `RUNLOG.md` and in the last column above.",
      "- No address, parcel or value in any output."]
open(os.path.join(d, "TABLE.md"), "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")

import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fig, ax = plt.subplots(1, 3, figsize=(16, 5.6), dpi=150); yy = np.arange(n)[::-1]; lab = [f.replace("_", " ") for f in fires]
for k, (key, title, xl) in enumerate((("house_part", "Which houses burned:\nbits per house vs the fire's own rate", "lower is better (1 = no better than the rate)"),
                                       ("auc", "Which houses burned:\nranking (AUC)", "higher is better (0.5 = coin toss)"),
                                       ("jaccard", "Where the fire went:\noverlap with the mapped outline", "higher is better"))):
    ax[k].barh(yy + 0.2, [R[f]["M5"][key] for f in fires], 0.4, color="#7f8c8d", label="M5 (frozen model)")
    ax[k].barh(yy - 0.2, [R[f]["N1"][key] for f in fires], 0.4, color="#2e86c1", label="M5 + U1b (town cells burn as FM9)")
    ax[k].set_yticks(yy); ax[k].set_yticklabels(lab if k == 0 else []); ax[k].set_title(title); ax[k].set_xlabel(xl); ax[k].grid(axis="x", alpha=0.3)
ax[0].axvline(1, color="k", lw=0.8); ax[1].axvline(0.5, color="k", lw=0.8)
ax[1].legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.16))
fig.suptitle(f"A44 (exploration, fires seen before): does burnable town fuel (U1b) help?  Keep rule {'met' if kept else 'not met'}", fontsize=11)
fig.tight_layout(); fig.savefig(os.path.join(d, "a44.png")); print("\n".join(L[:14]))
