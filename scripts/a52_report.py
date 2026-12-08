"""PROTOCOL-FIRE A52 rehearsal: TABLE.md and a52_rehearsal.png from results/a52_rehearsal/score.json (a52_score.py).

python scripts/a52_report.py results/a52_rehearsal
House columns follow the rule reading: M5 with S1 (s 0.7121); every M6 variant with S2 fitted leave-one-fire-out on the
other two rehearsal fires' own lit shares (A52d). "M6, S1" is the F4 ablation; "M6, S2 second" is A52d's second reading
(S2 fitted on M5 lit shares of the other DEV fires with a damage record; reported only, decides nothing).
"""
import json, math, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

out = sys.argv[1]
R = json.load(open(os.path.join(out, "score.json")))
V = R["variants"]; F = R["fires"]; SR = R["stop_rule"]; DR = R["drop_rule"]
NAME = {"marshall_2021": "Marshall 2021", "east_troublesome_2020": "East Troublesome 2020", "almeda_2020": "Almeda 2020"}
# (label, variant key, house scale S1/S2/S2second, seeds)
ROWS = [("M5 (S1)", "M5", "S1", "8"), ("M6", "M6", "S2", "8"), ("M6, S1 (F4 off)", "M6", "S1", "8"),
        ("M6, S2 second reading", "M6", "S2_second", "8"), ("M6 seeds 0-3", "M6_s0to3", "S2", "0-3"),
        ("M6 - TG1 (F1 off)", "M6noTG1", "S2", "0-3"), ("M6 - curing (F2 off)", "M6noF2", "S2", "0-3"), ("M6 - CR1 (F3 off)", "M6noCR1", "S2", "0-3")]


def hcell(v, f, sc):
    h = V[v]["houses"][f]
    if sc == "S2_second":
        return dict(bits=h["S2_second_bits"], part=None, auc=None, sum_p=None, n=h.get("n"), destroyed=h.get("destroyed"))
    return dict(bits=h[f"{sc}_bits"], part=h[f"{sc}_house_part"], auc=h[f"{sc}_auc"], sum_p=h[f"{sc}_sum_p"], n=h.get("n"), destroyed=h.get("destroyed"))


fmt = lambda x, d=3: "n/a" if x is None else f"{x:.{d}f}"
stop = SR["any_holds"]
L = ["# A52 rehearsal score (fire cycle 1, stage 3)", "",
     "gridzip-lab PROTOCOL-FIRE A52 sections 3 and 5, A52d. DEV fires (exploration). Scorer `scripts/a52_score.py`; this table "
     "`scripts/a52_report.py`. House bits are population B, p clipped 0.005-0.995 (A41). Jaccard and area ratio are means over "
     "R-QA-usable outlines (every outline here passed R-QA). Area ratio is the geometric mean of model/observed; |ln| is the mean of "
     "|ln ratio|.", "",
     f"**Verdict: {'STOP, no TEST look' if stop else 'GO to the TEST look'}.**", "",
     "## Stop rule (M6 8 seeds vs M5)", "",
     "| test | M5 | M6 | threshold | holds |", "|---|---|---|---|---|",
     f"| pooled house bits per building | {SR['house']['M5']:.4f} | {SR['house']['M6']:.4f} | M6 > M5 | {'yes' if SR['house']['holds'] else 'no'} |",
     f"| median Jaccard | {SR['jaccard']['M5']:.3f} | {SR['jaccard']['M6']:.3f} | fall > 0.01 | {'yes' if SR['jaccard']['holds'] else 'no'} |"]
for f in F:
    a = SR["area"][f]
    L.append(f"| {NAME[f]} mean abs ln area ratio | {a['M5']:.3f} | {a['M6']:.3f} | grows > ln 1.25 = 0.223 | {'yes' if a['holds'] else 'no'} |")
L += ["", "## Drop rule (removing the fix; ablations vs M6 seeds 0-3, F4 vs M6 8 seeds)", "",
      "| fix | house bits better by (when removed) | median Jaccard better by | dropped (>= 0.005 or >= 0.01) |", "|---|---|---|---|"]
for k, d in DR.items():
    L.append(f"| {k} | {d['house_bits_improve_when_removed']:+.4f} | {d['median_jaccard_improve_when_removed']:+.4f} | {'**drop**' if d['drop'] else 'keep'} |")
fs = R["frozen_s2"]
L += ["", f"A52d frozen-S2 rule: the second reading beats the rule reading on {fs['second_beats_rule_on']} of 3 fires, so the "
      f"frozen S2 would be: {fs['chosen']}, theta (a, b, c) = ({', '.join(f'{t:.3f}' for t in fs['theta'])}). Moot while the stop rule holds.", ""]
for f in F + ["pooled"]:
    title = NAME.get(f, "Pooled (all three fires' buildings)")
    L += [f"## {title}", "", "| variant | seeds | house bits | house part | AUC | expected lost / recorded | Jaccard | area ratio | abs ln area |",
          "|---|---|---|---|---|---|---|---|---|"]
    for lab, v, sc, sd in ROWS:
        h = hcell(v, f, sc)
        if f == "pooled":
            J = V[v]["median_jaccard"]; ar = al = None; jl = f"{J:.3f} (median)"
        else:
            s = V[v]["spread"][f]; jl = fmt(s["jaccard"]); ar = s["area_ratio"]; al = s["abs_ln_area"]
        dest = h["destroyed"]
        el = "n/a" if h["sum_p"] is None else f"{h['sum_p']:.0f} / {dest}"
        L.append(f"| {lab} | {sd} | {h['bits']:.4f} | {fmt(h['part'])} | {fmt(h['auc'])} | {el} | {jl} | {fmt(ar, 2)} | {fmt(al)} |")
    if f != "pooled":
        n = V["M5"]["houses"][f]
        L.append(f"\n{n['n']} buildings, {n['destroyed']} destroyed; own-rate bits {n['own_rate_bits']:.4f}. Outlines: " +
                 "; ".join(f"{o['source']} {o['hours']} h {o['observed_km2']:.1f} km2 ({'usable' if o['usable'] else 'not usable'})" for o in R["outlines"][f]))
    L.append("")
L += ["## S2 fits (a, b, c; p = sigmoid(a + b logit(lit) + c ln(1 + d/100 m)))", "",
      "| fire scored | rule reading, M6 LOFO | second reading, M5 other DEV fires |", "|---|---|---|"]
for f in F:
    L.append(f"| {NAME[f]} | {', '.join(f'{t:.3f}' for t in V['M6']['houses'][f]['theta'])} | {', '.join(f'{t:.3f}' for t in R['second_reading_theta'][f])} |")
L += ["", "M5 self-check against results/a41/score (n, destroyed, house bits, own-rate bits, AUC, expected lost): " +
      ("all equal on all three fires." if all(c["equal"] for f in R["m5_self_check"] for c in R["m5_self_check"][f].values()) else "MISMATCH")]
open(os.path.join(out, "TABLE.md"), "w").write("\n".join(L) + "\n")

# chart: light background; per fire house bits (rule reading) and Jaccard per variant
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
fig, ax = plt.subplots(2, 4, figsize=(16, 7.6), facecolor="white")
CH = [("M5", "M5", "S1", "#6b6b6b"), ("M6", "M6", "S2", "#1f5fa8"), ("M6\nS1", "M6", "S1", "#7fa6d6"),
      ("M6\nS2 2nd", "M6", "S2_second", "#a9c4e4"), ("M6\ns0-3", "M6_s0to3", "S2", "#2e8b57"), ("-TG1", "M6noTG1", "S2", "#d08a2e"), ("-curing", "M6noF2", "S2", "#c0392b"), ("-CR1", "M6noCR1", "S2", "#8e5ea2")]
for j, f in enumerate(F + ["pooled"]):
    a = ax[0, j]; vals = [hcell(v, f, sc)["bits"] for _, v, sc, _ in CH]
    a.bar(range(len(CH)), vals, color=[c for *_, c in CH])
    m5 = vals[0]; a.axhline(m5, color="#333", ls="--", lw=1)
    a.text(len(CH) - 0.5, m5, "M5 = stop line" if f == "pooled" else "M5", ha="right", va="top", fontsize=7.5, color="#333")
    if f != "pooled":
        a.axhline(V["M5"]["houses"][f]["own_rate_bits"], color="#999", ls=":", lw=1)
        a.text(-0.4, V["M5"]["houses"][f]["own_rate_bits"], "own rate", fontsize=7, color="#777", va="bottom")
    a.set_xticks(range(len(CH))); a.set_xticklabels([l for l, *_ in CH], fontsize=7.5)
    a.set_title(f"{NAME.get(f, 'Pooled, all buildings')}\nhouse bits per building (lower is better)", fontsize=9)
    b = ax[1, j]; JC = [c for c in CH if c[2] == "S2" or c[0] == "M5"]
    if f == "pooled":
        jv = [V[v]["median_jaccard"] for _, v, _, _ in JC]; tt = "Median over fires\nmean usable-outline Jaccard (higher is better)"
    else:
        jv = [V[v]["spread"][f]["jaccard"] or 0 for _, v, _, _ in JC]; tt = f"{NAME[f]}\nmean usable-outline Jaccard (higher is better)"
    b.bar(range(len(JC)), jv, color=[c for *_, c in JC]); b.axhline(jv[0], color="#333", ls="--", lw=1)
    if f == "pooled":
        b.axhline(jv[0] - 0.01, color="#c0392b", ls=":", lw=1.2); b.text(len(JC) - 0.5, jv[0] - 0.03, "stop line: M5 - 0.01", ha="right", va="top", fontsize=7.5, color="#c0392b")
    else:
        ar = [V[v]["spread"][f]["area_ratio"] for _, v, _, _ in JC]
        for i, (y, r) in enumerate(zip(jv, ar)):
            b.text(i, y, f"x{r:.2f}", ha="center", va="bottom", fontsize=7, color="#444")
    b.set_xticks(range(len(JC))); b.set_xticklabels([l for l, *_ in JC], fontsize=7.5); b.set_title(tt, fontsize=9)
    b.set_ylim(0, max(jv) * 1.25 + 0.01)
held = [k for k, ok in [("house bits", SR["house"]["holds"]), ("median Jaccard", SR["jaccard"]["holds"])] if ok] + \
       [f"area {NAME[f].split(' 2')[0]}" for f in F if SR["area"][f]["holds"]]
dropped = [k for k, d in DR.items() if d["drop"]]
fig.suptitle(f"A52 rehearsal (DEV, exploration): {'STOP, no TEST look' if stop else 'GO to TEST look'}; stop rule holds on "
             f"{', '.join(held) or 'nothing'}\nFixes dropped by the ablation rule: {', '.join(dropped) or 'none'}.   Numbers above Jaccard bars: model / observed area.", fontsize=11)
fig.text(0.01, 0.005, "House bits: M5 with S1 (s 0.7121); M6 variants with S2 fitted leave-one-fire-out on the other two fires' own lit shares (A52d rule reading). "
         "Ablations (4 seeds) compare with M6 seeds 0-3. 'M6 S1' = F4 off; 'M6 S2 2nd' = A52d second reading, reported only.", fontsize=7.5, color="#555")
fig.tight_layout(rect=(0, 0.03, 1, 0.93)); fig.savefig(os.path.join(out, "a52_rehearsal.png"), dpi=150, facecolor="white")
print("wrote TABLE.md and a52_rehearsal.png")
