"""Protocol A34: M4 against E0 at equal seeds (8) on every score, beside the three no-model baselines (scoring only).

python scripts/a34_table.py results/a34/seed_spread_m4_e0_ens8.json results/a34/baselines.json results/a34/TABLE.md
The first file is scripts/seed_spread.py run with E0's 8-seed runs as E0 and M4's 8-seed runs as the candidate.
"""
import json, sys

ss, bl, outp = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])), sys.argv[3]
f2 = lambda x, n=3: "-" if x is None else f"{x:.{n}f}"
sp = lambda s, n=3: "" if not s else f" [{f2(s['min'], n)} {f2(s['median'], n)} {f2(s['max'], n)}]"
L = ["# A34: M4 against E0 at 8 seeds, and the no-model baselines", "",
     "Ensemble value, then [min median max] over the 8 seeds alone. A8: lower is better, 2 = no skill. A single seed's A8 is",
     "not comparable with an ensemble's (0/1 probabilities clipped to 0.005/0.995). Baselines: (a) no spread, houses 0.005;",
     "(b) climatology houses (building part 1 by construction); (c) circle growing linearly to the final area at the window end,",
     "with (b)'s houses. Baselines are reference rows, not gates.", ""]
worse = []
for fz, v in ss["fires"].items():
    e, m = v["e0"], v["cand"]; se, sm = v["spread_e0"], v["spread"]; b = bl[fz]["baselines"]
    L += [f"## {fz}", "", "| Score | E0 (8) | M4 (8) | (a) no spread | (b) climatology | (c) circle |", "|---|---|---|---|---|---|"]
    for k, (qe, qm) in enumerate(zip(e["perimeters"], m["perimeters"])):
        pa, pc = b["a_no_spread"]["perimeters"][k], b["c_circle"]["perimeters"][k]
        tag = f"{qm['source']} {qm['hours']} h" + (" (after window)" if qm["after_window"] else "")
        L.append(f"| ratio {tag} | {f2(qe['ratio_ens'], 2)}{sp(se['ratio'][k], 2)} | {f2(qm['ratio_ens'], 2)}{sp(sm['ratio'][k], 2)} | {f2(pa['ratio'], 2)} | | {f2(pc['ratio'], 2)} |")
        L.append(f"| overlap {tag} | {f2(qe['overlap_ens'])}{sp(se['overlap'][k])} | {f2(qm['overlap_ens'])}{sp(sm['overlap'][k])} | {f2(pa['overlap'])} | | {f2(pc['overlap'])} |")
    ae, am = e["a8_ens"], m["a8_ens"]
    L.append(f"| A8 | {f2(ae['score'])}{sp(se['a8'])} | {f2(am['score'])}{sp(sm['a8'])} | {f2(b['a_no_spread'].get('a8'))} | | {f2(b['c_circle'].get('a8'))} |")
    L.append(f"| A8 building part | {f2(ae['building'])}{sp(se['a8_building'])} | {f2(am['building'])}{sp(sm['a8_building'])} | {f2(b['a_no_spread']['a8_building'])} | 1.000 | 1.000 |")
    L.append(f"| A8 area part | {f2(ae['area'])}{sp(se['a8_area'])} | {f2(am['area'])}{sp(sm['a8_area'])} | {f2(b['a_no_spread'].get('a8_area'))} | | {f2(b['c_circle'].get('a8_area'))} |")
    he, hm = e["houses_ens"], m["houses_ens"]
    L.append(f"| houses lit (destroyed {he['destroyed_observed']} of {he['n']}) | {he['lit_mean']:.0f}{sp(se['houses_lit'], 0)} | {hm['lit_mean']:.0f}{sp(sm['houses_lit'], 0)} | {b['a_no_spread']['houses_lit']:.0f} | {b['b_climatology_houses']['houses_lit']:.0f} | {b['c_circle']['houses_lit']:.0f} |")
    L.append(f"| AUC | {f2(he['auc'])}{sp(se['auc'])} | {f2(hm['auc'])}{sp(sm['auc'])} | 0.500 | 0.500 | 0.500 |")
    if fz == "tubbs_2017":
        L.append(f"| 5.5 h outside-share | {f2(e['outside_5h5_ens'])}{sp(se['outside_5h5'])} | {f2(m['outside_5h5_ens'])}{sp(sm['outside_5h5'])} | {f2(b['a_no_spread']['outside_5h5'])} | | {f2(b['c_circle']['outside_5h5'])} |")
    if am["score"] > ae["score"]:
        worse.append(fz)
    L.append("")
L += ["## Rule clauses against E0 at 8 seeds (reported, not a gate in A34)", "", "```", json.dumps(ss["ensemble"], indent=1), "```", "",
      f"M4's A8 worse than E0's at equal seeds on: {', '.join(worse) if worse else 'no fire'}."]
open(outp, "w").write("\n".join(L) + "\n")
print("\n".join(L))
