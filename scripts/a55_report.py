"""PROTOCOL-FIRE A55 rehearsal: TABLE.md from results/a55_rehearsal/score.json (scripts/a55_score.py).

python scripts/a55_report.py results/a55_rehearsal
"""
import json, math, os, sys

NAMES = {"marshall_2021": "Marshall 2021", "east_troublesome_2020": "East Troublesome 2020", "almeda_2020": "Almeda 2020"}
ROWS = [("M5 (S1)", "M5", "S1", "8"), ("M5, F4b", "M5", "F4b", "8"), ("M6c (F4b)", "M6c", "F4b", "8"), ("M6c, S1 (F4b off)", "M6c", "S1", "8"),
        ("M6c, F4b leave-one-fire-out s", "M6c", "F4b_lofo", "8"), ("M6c seeds 0-3 (F4b)", "M6c_s0to3", "F4b", "0-3"),
        ("M6c - TG1 (F1 off)", "noTG1", "F4b", "0-3"), ("M6c - CR1 (F3 off)", "noCR1", "F4b", "0-3")]


def main(d):
    S = json.load(open(os.path.join(d, "score.json"))); V = S["variants"]; st = S["stop_rule"]; dr = S["drop_rule"]; rg = S["regression"]
    yn = lambda b: "yes" if b else "no"
    L = ["# A55 rehearsal score (fire cycle 2: M6c = M5 + TG1 + CR1 + F4b)", "",
         "gridzip-lab PROTOCOL-FIRE A55 + addendum, A52 section 3 rules. DEV fires (exploration). Scorer `scripts/a55_score.py`; this table "
         "`scripts/a55_report.py`. House bits are population B, p clipped 0.005-0.995 (A41); per building. Jaccard and area ratio are over "
         "R-QA-usable outlines. Runs `runs/a55/<fire>/<variant>`; M6c seeds 0-3 are A52's M6noF2 runs (bit-identical, smoke-checked). "
         "A power cut stopped the chain on Almeda noCR1 seed 1; every finished output was checked (result.json, no Traceback, all npz load) "
         "and the chain was relaunched; it reran only that seed and the two after it.", "",
         f"F4b: s = {S['f4b']['s']:.3f} (fit_s1 on the saved M5 lit shares of all seven DEV fires, each fire weighted equally; S1's s is 0.7121). "
         f"Leave-one-fire-out s: " + ", ".join(f"{NAMES[f]} {v:.3f}" for f, v in S["f4b"]["s_lofo"].items()) + ".", "",
         f"**Verdict: {S['verdict']}.**", "", "## Stop rule (M6c 8 seeds, F4b, vs M5, S1)", "",
         "| test | M5 | M6c | threshold | holds |", "|---|---|---|---|---|",
         f"| pooled house bits per building | {st['house']['M5_S1']:.4f} | {st['house']['M6c_F4b']:.4f} | M6c > M5 | {yn(st['house']['holds'])} |",
         f"| median Jaccard | {st['jaccard']['M5']:.3f} | {st['jaccard']['M6c']:.3f} | fall > 0.01 | {yn(st['jaccard']['holds'])} |"]
    for f, a in st["area"].items():
        L.append(f"| {NAMES[f]} mean abs ln area ratio | {a['M5']:.3f} | {a['M6c']:.3f} | grows > ln 1.25 = {math.log(1.25):.3f} | {yn(a['holds'])} |")
    L += ["", "## Drop rule (removing the fix; TG1, CR1: ablations vs M6c seeds 0-3; F4b: M6c with S1 vs F4b, 8 seeds)", "",
          "| fix | house bits better by (when removed) | median Jaccard better by | dropped (>= 0.005 or >= 0.01) |", "|---|---|---|---|"]
    for k, v in dr.items():
        L.append(f"| {k} | {v['house_bits_improve_when_removed']:+.4f} | {v['median_jaccard_improve_when_removed']:+.4f} | {'**drop**' if v['drop'] else 'keep'} |")
    L += ["", "## Regression cases", "", "| case | M5 | M6c | factor or test | passes |", "|---|---|---|---|---|"]
    for k in ("RG-ET1", "RG-ALM1"):
        L.append(f"| {k} area ratio | {rg[k]['M5']:.2f} | {rg[k]['M6c']:.2f} | x{rg[k]['factor']:.3f} (within x1.25) | {yn(rg[k]['passes'])} |")
    for f, v in rg["RG-CAL1"]["per_fire"].items():
        L.append(f"| RG-CAL1 {NAMES[f]} AUC | {v['M5_S1']:.3f} | {v['M6c_F4b']:.3f} | not more than 0.05 below | {yn(v['M6c_F4b'] >= v['M5_S1'] - 0.05)} |")
    for f in S["fires"]:
        n = V["M5"]["houses"]["per_fire"][f]["S1"]["n"]; y = V["M5"]["houses"]["per_fire"][f]["S1"]["destroyed"]
        L += ["", f"## {NAMES[f]}", "", "| variant | seeds | house bits | AUC | expected lost / recorded | Jaccard | area ratio | abs ln area |",
              "|---|---|---|---|---|---|---|---|"]
        for lab, v, k, sd in ROWS:
            h = V[v]["houses"]["per_fire"][f][k]; sp = V[v]["spread"][f]
            L.append(f"| {lab} | {sd} | {h['bits']:.4f} | {h['auc']:.3f} | {h['sum_p']:.0f} / {y} | {sp['jaccard']:.3f} | {sp['area_ratio']:.2f} | {sp['abs_ln_area']:.3f} |")
        L.append(f"\n{n} buildings, {y} destroyed.")
    L += ["", "## Pooled house bits per building", "", "| variant | S1 | F4b | F4b LOFO |", "|---|---|---|---|"]
    for v, e in V.items():
        p = e["houses"]["pooled"]; L.append(f"| {v} | {p['S1']:.4f} | {p['F4b']:.4f} | {p['F4b_lofo']:.4f} |")
    open(os.path.join(d, "TABLE.md"), "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])
