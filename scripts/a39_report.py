"""PROTOCOL-FIRE A39: TABLE.md and a plain chart (a39.png) from results/a39/search.json (gridzip-lab physics/fire_a39.py).

python scripts/a39_report.py results/a39
"""
import json, os, sys
import numpy as np

d = sys.argv[1]; S = json.load(open(os.path.join(d, "search.json")))
P = S["passes"]; so = S["spacing_only"]; fires = list(S["tables"]); ck = S["checks"]
PLAIN = {"ssd": "space to the nearest building", "ssd_close": "nearest building under 9.6 m", "house_neighbours_lost": "neighbours the model burned first",
         "building_density": "buildings within 100 m", "house_canopy": "tree cover around the house", "house_flame": "model flame length at the house",
         "house_embers": "model embers landing at the house", "wildland_edge": "distance to wildland"}
f3 = lambda v: "-" if v is None else f"{v:.3f}"
sg = lambda v: "+" if v > 0 else ("-" if v < 0 else "0")

L = ["# A39: which houses burn, with house spacing and the model's neighbour loss", "",
     "PROTOCOL-FIRE A39 (gridzip-lab 7d6aaeb). Search: gridzip-lab `physics/fire_a39.py`; tables: `scripts/a39_tables.py`. "
     "Full output: `search.json`. Chart: `a39.png`. The blind fires are spent (A39): nothing here is a blind result.", "",
     "## Checks (run first)", "",
     f"- Planted check on {ck['planted']['fire']} ({ck['planted']['rule']}): true ssd coefficient -0.8 per ln unit. Pooled winner "
     f"{ck['planted']['pooled_winner']}; logistic refit on that fire {ck['planted']['logistic_refit_on_fire']:.3f} "
     f"(within 30 %: {ck['planted']['within_30pct']}). **{'pass' if ck['planted']['pass_'] else 'FAIL'}**.",
     f"- Noise twin (ssd shuffled inside each fire): offset pass winner {ck['noise_twin']['offset']['pooled_winner']}, no-offset pass winner "
     f"{ck['noise_twin']['no_offset']['pooled_winner']}. ssd named: {'no' if ck['noise_twin']['pass_'] else 'YES'}. **{'pass' if ck['noise_twin']['pass_'] else 'FAIL'}**.", ""]
for key, title in (("offset", "With M5's log-odds as offset (what M5 misses)"), ("no_offset", "No offset (a constant per fire: what explains loss on its own)")):
    p = P[key]
    L += [f"## {title}", "", f"Pooled MDL winner: {p['winner'] or 'none'}; bits saved per reading {p['bits_saved_per_reading']:.4f} "
          f"(block-shuffled nulls: max {p['null_bits_saved']['max']:.4f}). Thinned rows: {p['n']}.", "",
          "| Term | Model-derived | In pooled winner | Bootstrap share | Named | Pooled sign | Keeps sign (of 7) | Lowers held-out bits (of 7) | **Lead** |",
          "|---|---|---|---|---|---|---|---|---|"]
    for t, v in p["terms"].items():
        L.append(f"| {t} | {'yes' if v['model_derived'] else 'no'} | {'yes' if v['in_pooled_winner'] else 'no'} | {v['bootstrap_share']:.2f} | {'yes' if v['named'] else 'no'} | "
                 f"{sg(v['pooled_sign'])} | {v['keeps_sign_on']} | {v['lowers_heldout_on']} | **{'lead' if v['lead'] else 'no'}** |")
    L += ["", "Sign of each term on each fire alone (single-term logistic" + (", M5 offset" if key == "offset" else "") + "):", "",
          "| Term | " + " | ".join(fires) + " |", "|---|" + "---|" * len(fires)]
    for t, v in p["terms"].items():
        L.append(f"| {t} | " + " | ".join(f"{v['sign_alone'][f]:+.3f}" for f in fires) + " |")
    L += ["", "Each fire alone, MDL winner (every 5th building): " + "; ".join(f"{f}: {p['each_fire_alone_mdl'][f]['winner'] or 'none'}" for f in fires), ""]
L += ["## Spacing-only model against the baselines (held-out bits per building, lower is better)", "",
      f"Spacing-only = a constant per fire + the no-offset pass's named terms {so['terms'] or '(none named: the constant alone)'}, fitted on six fires, "
      f"scored on the seventh with the mean of the six constants. Without model-derived terms: {so['terms_no_model'] or '(none)'}.", "",
      "| Fire | n | Spacing-only | Spacing-only, no model terms | M5 | B0 flat 0.284 | B1 | B2 | own rate (in-sample) |", "|---|---|---|---|---|---|---|---|---|"]
for f, r in so["per_fire"].items():
    L.append(f"| {f} | {r['n']} | {f3(r['spacing_only'])} | {f3(r['spacing_only_no_model_terms'])} | {f3(r['M5'])} | {f3(r['B0'])} | {f3(r['B1']) if r['B1'] is not None else 'n/a (pre-2021)'} | {f3(r['B2'])} | {f3(r['own_rate_in_sample'])} |")
L += ["", f"Spacing-only beats M5 on {so['beats_M5_on']} of 7, B0 on {so['beats_B0_on']} of 7, B1 on {so['beats_B1_on']} of {so['B1_fires']}, B2 on {so['beats_B2_on']} of 7.", "",
      "## Tables", "", "| Fire | Buildings (pop. B) | Destroyed | Rate | M5 mean p | SSD median (m) | SSD < 9.6 m | Model neighbours lost (mean) | No footprint within 15 m | Rate with / without footprint |",
      "|---|---|---|---|---|---|---|---|---|---|"]
for f, t in S["tables"].items():
    L.append(f"| {f} | {t['n']} | {t['destroyed']} | {t['rate']:.3f} | {t['m5_mean_p']:.3f} | {t['ssd_median_m']:.1f} | {t['ssd_close_share']:.2f} | {t['nbr_lost_model_mean']:.3f} | "
             f"{t['no_footprint_15m_share']:.1%} | {f3(t['rate_with_footprint'])} / {f3(t['rate_no_footprint'])} |")
L += ["", "Observed neighbours lost (diagnostic only, it uses the outcome): correlation with destroyed per fire " +
      ", ".join(f"{f} {f3(v['corr_with_y'])}" for f, v in S["diagnostic_observed_neighbours"].items()) + "; with the model's neighbours lost " +
      ", ".join(f"{f} {f3(v['corr_with_model_nbr'])}" for f, v in S["diagnostic_observed_neighbours"].items()) + ".", "",
      "## Disclosures", "",
      "- Footprints are Overture 2026-11-18.0, which postdates every fire. Destroyed buildings that were not rebuilt have no footprint, so the record's point then "
      "takes its distance to the nearest surviving or rebuilt footprint, and missing footprints go with loss (rates above). SSD is therefore partly an outcome "
      "proxy on fires with many unrebuilt losses (Camp, Tubbs, East Troublesome). A pre-fire footprint layer is needed before any SSD lead is used.",
      "- SSD counts any other footprint, sheds and garages included.",
      "- Model neighbours lost uses each building's mean lighting minute over the seeds (per-seed minutes are not saved). Calibration fires: the model's "
      "buildings are the USGS points; blind fires: the Overture points.",
      "- The engine codes Gaussian residuals of a 0/1 outcome. Its robust sd was switched off: with most residuals exactly 0 it collapsed, and the planted "
      "check of a test run (four calibration fires) failed for that reason. Signs, sizes and held-out bits come from a logistic refit on every building.",
      "- B0, B1 and B2 were fitted on the four calibration fires, so they are in-sample there. B1 exists only for 2021+ fires.",
      "- year_built is left out: no open year-built data (Overture carries none). Spread terms wait for their own amendment.",
      "- No address, parcel or value appears in any output; the tables hold no coordinates."]
open(os.path.join(d, "TABLE.md"), "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")

import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
po = P["offset"]; named = [t for t, v in po["terms"].items() if v["named"]]; show = named or list(po["terms"])
base = po["lofo_bits_without_term"]
fig, ax = plt.subplots(1, 2, figsize=(14, 7.5), dpi=150, gridspec_kw=dict(width_ratios=[1.25, 1]))
yy = np.arange(len(fires))[::-1]; h = 0.8 / len(show); cmap = plt.get_cmap("tab10")
for k, t in enumerate(show):
    v = [(base[f] - po["terms"][t]["lofo_bits_with_term"][f]) * 1000 for f in fires]
    lead = po["terms"][t]["lead"]
    ax[0].barh(yy + 0.4 - (k + 0.5) * h, v, h, color=cmap(k), label=PLAIN.get(t, t) + (" (lead, " + ("more" if po["terms"][t]["pooled_sign"] > 0 else "less") + " loss than M5 says as it grows)" if lead else ""), alpha=1.0 if named else 0.45)
ax[0].axvline(0, color="k", lw=0.8); ax[0].set_yticks(yy); ax[0].set_yticklabels([f.replace("_", " ") for f in fires])
ax[0].set_xlabel("Better guesses on a fire the fit never saw  →\n(thousandths of a bit per house saved over M5 alone)")
ax[0].set_title("How much each clue helps, fire by fire" + ("" if named else "\n(no clue passed the naming rule; all shown faded)"))
ax[0].legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=1); ax[0].grid(axis="x", alpha=0.3)
w = 0.27
for k, (key, lab, col) in enumerate((("spacing_only", "Spacing-only (no fire model)", "#2e86c1"), ("M5", "Fire model M5", "#c0392b"), ("B0", "Flat rate (28 % lost)", "#7f8c8d"))):
    v = [so["per_fire"][f][key] for f in fires]
    ax[1].barh(yy + w - k * w, v, w, color=col, label=lab)
ax[1].set_yticks(yy); ax[1].set_yticklabels([]); ax[1].set_xlabel("Guess error, bits per house (lower is better)")
ax[1].set_title("Which way of guessing loses fewer bits"); ax[1].legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=1); ax[1].grid(axis="x", alpha=0.3)
fig.suptitle("Which houses burned: does the space between houses help? (seven fires, each judged by a fit that never saw it)", fontsize=11)
fig.tight_layout(); fig.savefig(os.path.join(d, "a39.png")); print("wrote TABLE.md and a39.png")
