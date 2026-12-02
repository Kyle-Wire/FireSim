"""PROTOCOL-FIRE A43 step 2: TABLE.md and a43_terms.png from the compressor search (gridzip-lab physics/fire_a43.py).

python scripts/a43_compressor_report.py results/a43/compressor
Reads <dir>/search.json (copied from gridzip-lab results/a43/search.json).
"""
import json, os, sys
import numpy as np

d = sys.argv[1]; S = json.load(open(os.path.join(d, "search.json")))
NEW = ["urban_path", "urban_path_u1", "fm9_crossing"]; SHOW = NEW + ["wildland_edge", "house_neighbours_any"]
fires = list(S["tables"]); f3 = lambda v: "-" if v is None else f"{v:+.3f}"
ck = S["checks"]; lr = S["lead_rule"]
L = ["# A43 step 2: does the fire's reach through towns explain M5's house errors?", "",
     "Exploration. gridzip-lab `physics/fire_a43.py` (fire_a39b.py's method: Bernoulli code, 19 within-fire permutation nulls, 30 block-bootstrap "
     "re-searches, leave-one-fire-out held-out bits). Tables: FireSim `scripts/a43_terms_tables.py` (runs/diag_tables + the A43 readings). "
     f"Lead rule: named, keeps its sign on at least {lr['keeps_sign_at_least']} of 7 fires alone, lowers held-out bits on at least {lr['lowers_heldout_at_least']} of 7.", "",
     "New terms (physlib/terms.py URBAN_FIRE): `urban_path` = share of FBFM 91 cells on the straight line from the ignition to the house; "
     "`urban_path_u1` = the same, only cells U1 would burn (EVT Developed-Low/-Medium/-Open Space); `fm9_crossing` = ln(1 + hours an FM9 front "
     "needs to cross those cells at the fire's 12 h mean wind and moisture); `house_neighbours_any` = the model's untimed neighbours-lost (A40 "
     "correction). The distance to the nearest burnable non-urban cell is A35's `wildland_edge` (recomputed: identical on the calibration fires, "
     "89-96 % within 1 m on the blind fires, where the table reads the nearest Overture point's cell).", "",
     "## Checks", "",
     f"- Planted (+0.8 per sd of urban_path on {ck['planted']['fire']}): pooled winner {ck['planted']['pooled_winner']}, refit on the fire alone "
     f"{ck['planted']['fire_alone_coef_per_sd']:.2f} per sd. **{'pass' if ck['planted']['pass_'] else 'FAIL'}**.",
     f"- Noise twin (urban readings shuffled within each fire): offset winner {ck['noise_twin']['offset']['pooled_winner']}; no-offset winner "
     f"{ck['noise_twin']['no_offset']['pooled_winner']}. **{'pass' if ck['noise_twin']['pass_'] else 'FAIL'}**.", ""]
for key, title in (("offset", "With M5's log-odds as offset (what M5 misses)"), ("no_offset", "No offset (which houses burn, from these readings alone)")):
    p = S["passes"][key]
    L += [f"## {title}", "", f"Pooled winner: {p['winner']}; bits saved {p['bits_saved_per_reading']:.4f} per reading; null max {p['null_bits_saved']['max']:.4f}"
          + (" (**the nulls save more than the real data: nothing can be named in this pass**)" if p["bits_saved_per_reading"] <= p["null_bits_saved"]["max"] else "") + ".", "",
          "| Term | Coef | In winner | Bootstrap | Named | Keeps sign (of 7) | Lowers held-out bits (of 7) | **Lead** | Held-out bits change per fire (- = helps): " + ", ".join(f[:4] for f in fires) + " |",
          "|---|---|---|---|---|---|---|---|---|"]
    for t, v in p["terms"].items():
        h = v["heldout"]; dd = ", ".join(f"{h[f]['formula_bpr'] - h[f]['constants_bpr']:+.3f}" for f in fires)
        L.append(f"| {'**' + t + '**' if t in NEW else t} | {f3(p['coef'].get(t))} | {'yes' if v['in_winner'] else 'no'} | {v['bootstrap_share']:.2f} | {'yes' if v['named'] else 'no'} | "
                 f"{v['keeps_sign_on']} | {v['lowers_heldout_on']} | **{'lead' if v['lead'] else 'no'}** | {dd} |")
    L.append("")
so = S["spacing_only"]
L += ["## Held-out bits per building, no-offset named terms only (fit on six fires, scored on the seventh)", "",
      f"Terms: {so['terms']}.", "", "| Fire | Named terms | Named, no model terms | M5 | B0 | B2 |", "|---|---|---|---|---|---|"]
for f, r in so["per_fire"].items():
    L.append(f"| {f} | {r['spacing_only']:.3f} | {r['spacing_only_no_model_terms']:.3f} | {r['M5']:.3f} | {r['B0']:.3f} | {r['B2']:.3f} |")
L += ["", f"Beats M5 on {so['beats_M5_on']} of 7, B0 on {so['beats_B0_on']} of 7, B2 on {so['beats_B2_on']} of 7.", "",
      "## Each fire alone (no offset): winner and coefficients", "", "| Fire | Winner | Coefficients |", "|---|---|---|"]
for f, r in S["passes"]["no_offset"]["each_fire_alone"].items():
    L.append(f"| {f} | {', '.join(r['winner'])} | {', '.join(f'{k} {v:+.2f}' for k, v in r['coef'].items())} |")
L += ["", "No address, parcel or value in any output; the tables hold no coordinates."]
open(os.path.join(d, "TABLE.md"), "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")

import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fig, ax = plt.subplots(1, 2, figsize=(15, 5.4), dpi=150)
for k, (key, title) in enumerate((("offset", "Added to M5 (what M5 misses)"), ("no_offset", "On their own (no M5)"))):
    p = S["passes"][key]["terms"]
    M = np.array([[p[t]["heldout"][f]["formula_bpr"] - p[t]["heldout"][f]["constants_bpr"] for t in SHOW] for f in fires])
    v = np.nanmax(np.abs(np.clip(M, -0.3, 0.3)))
    im = ax[k].imshow(np.clip(M, -0.3, 0.3), cmap="RdBu_r", vmin=-v, vmax=v, aspect="auto")
    for i in range(len(fires)):
        for j in range(len(SHOW)):
            ax[k].text(j, i, f"{M[i, j]:+.2f}", ha="center", va="center", fontsize=7)
    ax[k].set_xticks(range(len(SHOW))); ax[k].set_xticklabels([s.replace("_", "\n") + ("\n(LEAD)" if p[s]["lead"] else "") for s in SHOW], fontsize=8)
    ax[k].set_yticks(range(len(fires))); ax[k].set_yticklabels([f.replace("_", " ") for f in fires] if k == 0 else [])
    ax[k].set_title(title + "\nchange in bits per house on the left-out fire (blue = term helps)", fontsize=10)
fig.colorbar(im, ax=ax, shrink=0.8, label="bits per house, with term minus without (clipped at ±0.3)")
fig.suptitle("A43 step 2 (exploration): do readings of the town between ignition and house help predict which houses burned?", fontsize=11)
fig.savefig(os.path.join(d, "a43_terms.png"), bbox_inches="tight"); print("wrote TABLE.md and a43_terms.png")
