"""PROTOCOL-FIRE A41: TABLE.md, keep rule and a plain chart (a41.png) from results/a41/score/<fire>.json (scripts/a41_score.py).

python scripts/a41_report.py results/a41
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
r1, r2, r3 = len(better) >= 5, dA >= 0.05, dJ >= -0.02
kept = r1 and r2 and r3 and n == 7
rule = dict(fires_scored=n, house_part_better_on=len(better), house_part_better=better, median_auc_M5=med("auc", "M5"), median_auc_N1=med("auc", "N1"),
            median_auc_rise=dA, median_of_per_fire_auc_change=dA_pf, median_jaccard_M5=med("jaccard", "M5"), median_jaccard_N1=med("jaccard", "N1"),
            median_jaccard_change=dJ, median_of_per_fire_jaccard_change=dJ_pf, parts=dict(house_part_5_of_7=r1, auc_rise_0_05=r2, jaccard_fall_le_0_02=r3),
            kept=kept, label="exploration: every fire here was seen before (four calibration, three spent blind)")
json.dump(dict(rule=rule, fires={f: {m: {k: v for k, v in R[f][m].items() if k != "jaccard_seeds"} for m in ("M5", "N1")} for f in fires}),
          open(os.path.join(d, "summary.json"), "w"), indent=1, default=float)
yes = lambda b: "**met**" if b else "**not met**"
L = ["# A41: M5 + N1 (research-shaped house-to-house step) against M5 on the seven fires", "",
     "PROTOCOL-FIRE A41 (gridzip-lab `physics/PROTOCOL-FIRE.md`). **Exploration**: all seven fires were seen before; nothing here is a blind score.",
     "Runs: the FREEZE command (model code 52a2c69) plus `--neighbour-kernel nist`, 8 seeds, one seed per run, CPU, 115-minute cap (`run.sh`). "
     "N1: an unlit house at edge distance d lights with chance 0.95 exp(-(d/9.6 m)^4), with the reach growing downwind above 4 m/s; "
     "the exponent 4 and the downwind growth are stated choices, not sourced constants. Scorer: `scripts/a41_score.py` (self-check: M5 scored through it equals A38's M5 exactly).", "",
     "## Keep rule (fixed in A41 before any run)", "",
     f"- House part of A8 better with N1 on at least 5 of 7 fires: {len(better)} of {n} ({', '.join(better) or 'none'}). {yes(r1)}",
     f"- Median house AUC rises by at least 0.05: {med('auc', 'M5'):.3f} -> {med('auc', 'N1'):.3f} ({dA:+.3f}). {yes(r2)} (median of per-fire changes: {dA_pf:+.3f})",
     f"- Median Jaccard at each fire's scored outline falls by no more than 0.02: {med('jaccard', 'M5'):.3f} -> {med('jaccard', 'N1'):.3f} ({dJ:+.3f}). {yes(r3)} (median of per-fire changes: {dJ_pf:+.3f})",
     "", (f"**N1 {'is kept as a candidate' if kept else 'is not kept'}.**" if n == 7 else f"**No verdict yet: {n} of 7 fires scored.**"), "",
     "## Per fire", "", "House part = bits per house / bits at the fire's own loss rate (lower is better; 1 = no better than the rate). "
     "Calibration fires: every labelled USGS point, fit outline = last in-window outline not from GeoMAC. Blind fires: population B, G3 outline.", "",
     "| Fire | Kind | Houses (lost) | House part M5 | N1 | Change | AUC M5 | N1 | Change | Outline | Jaccard M5 | N1 | Change | Houses expected lost M5 / N1 | N1 seeds rerun / M5 seeds capped |",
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
      "| Fire | Outline | Mapped km2 | Model km2 M5 / N1 | Area ratio M5 | N1 | Houses scored | Recorded lost | Expected lost M5 | N1 | Ratio M5 | N1 |",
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
          "| Fire | M5 vs record | N1 vs record | M5 vs loss | N1 vs loss |", "|---|---|---|---|---|"]
    for f in cal:
        a, b = R[f]["M5"]["nbr"], R[f]["N1"]["nbr"]
        L.append(f"| {f} | {sg(a['vs_record'])} | {sg(b['vs_record'])} | {sg(a['vs_loss'])} | {sg(b['vs_loss'])} |")
L += ["", "## Disclosures", "",
      "- Calibration M5 is the A35 M4 8-seed run with p = 0.7121 x lit share (as A35-A40); N1 runs were made with `--house-survival 0.7121`, so their p already holds S1.",
      "- Blind M5 numbers are A38's stored scores; the N1 blind numbers come from the same `blind_score.score` with only the run folder changed and the seal check widened to allow `firesim/structures.py` (the N1 option) and, from 4 Dec, the U1 option files (firesim/urban.py, real.py, rothermel.py, data/urban_fuels.csv; "
      "unused by the A41 command, checked and logged in `RUNLOG.md`). Eaton seeds 6-7 and all Palisades seeds were run at a commit carrying that code.",
      "- \"Median AUC rises\" and \"median Jaccard falls\" are read as the change between the two medians; the median of per-fire changes is shown beside them.",
      "- Tubbs and Camp have no pre-fire outlines (A40); N1 runs on the model's buildings as M5 does (USGS points on calibration fires, Overture 2026 points on blind fires).",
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
    ax[k].barh(yy - 0.2, [R[f]["N1"][key] for f in fires], 0.4, color="#2e86c1", label="M5 + N1 (house-to-house step from research)")
    ax[k].set_yticks(yy); ax[k].set_yticklabels(lab if k == 0 else []); ax[k].set_title(title); ax[k].set_xlabel(xl); ax[k].grid(axis="x", alpha=0.3)
ax[0].axvline(1, color="k", lw=0.8); ax[1].axvline(0.5, color="k", lw=0.8)
ax[1].legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.16))
fig.suptitle(f"A41 (exploration, fires seen before): does a house-to-house step from research help?  Keep rule {'met' if kept else 'not met'}", fontsize=11)
fig.tight_layout(); fig.savefig(os.path.join(d, "a41.png")); print("\n".join(L[:14]))
