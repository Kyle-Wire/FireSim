"""PROTOCOL-FIRE A40: TABLE.md and a plain chart (a40.png) from results/a40 (gridzip-lab physics/fire_a39b.py runs).

python scripts/a40_report.py <results/a40> <runs_root>
Reads: search.json (pre-fire outlines, Bernoulli code), a39_outlines_5fires.json (the same five fires and code on A39's
2026 outlines, so the outline change is the only difference), runs/a40_tables and runs/a39_tables (joined shares).
"""
import json, os, sys
import numpy as np

d, runs = sys.argv[1], sys.argv[2]
S = json.load(open(os.path.join(d, "search.json"))); R = json.load(open(os.path.join(d, "a39_outlines_5fires.json")))
fires = list(S["tables"]); f3 = lambda v: "-" if v is None else f"{v:.3f}"; sg = lambda v: "+" if v > 0 else ("-" if v < 0 else "0")
SRC = {"marshall_2021": "Microsoft (release 1 + release 2 captured 2018-10 to 2019-04)", "east_troublesome_2020": "Microsoft release 1 (June 2018, undated imagery)",
       "almeda_2020": "Microsoft release 2 (captured 2018-11 to 2019-10)", "eaton_2025": "Overture 2024-12-18.0", "palisades_2025": "Overture 2024-12-18.0"}
J = {}
for f in fires:
    a = np.load(os.path.join(runs, "a40_tables", f"{f}.npz")); y = a["y"]
    J[f] = dict(a40=float(a["fp_joined"].mean()), a39=float(a["fp_joined_a39"].mean()), n=int(len(y)),
                rate_with=float(y[a["fp_joined"]].mean()), rate_without=float(y[~a["fp_joined"]].mean()) if (~a["fp_joined"]).any() else None,
                rate_with_a39=float(y[a["fp_joined_a39"]].mean()), rate_without_a39=float(y[~a["fp_joined_a39"]].mean()) if (~a["fp_joined_a39"]).any() else None)
ck = S["checks"]
L = ["# A40: house spacing re-measured on outlines mapped before each fire", "",
     "PROTOCOL-FIRE A40 (gridzip-lab 170049d). Search: gridzip-lab `physics/fire_a39b.py` (A39 unchanged, Bernoulli code; the code passed its own checks first, "
     "`results/physics/bernoulli_checks.json`). Same five fires on A39's 2026 outlines with the same code: `a39_outlines_5fires.json`. Chart: `a40.png`.", "",
     "## Fires and outlines", "",
     "Tubbs 2017 and Camp 2018: **no pre-fire outlines**, left out. Every Microsoft outline in their boxes comes from imagery captured after the fire "
     "(Camp: 12 Dec 2018; Tubbs: 2019-2020), the June 2018 release-1 files are no longer public, and no Overture release predates them.", "",
     "| Fire | Pre-fire outlines | Damage points with an outline within 15 m: A40 | A39 (2026 Overture) | Loss rate with / without an outline, A40 | A39 |", "|---|---|---|---|---|---|"]
for f in fires:
    j = J[f]
    L.append(f"| {f} | {SRC.get(f, '?')} | {j['a40']:.1%} | {j['a39']:.1%} | {f3(j['rate_with'])} / {f3(j['rate_without'])} | {f3(j['rate_with_a39'])} / {f3(j['rate_without_a39'])} |")
L += ["", "## Checks", "", f"- Planted (Eaton, ssd -0.8): pooled winner {ck['planted']['pooled_winner']}, ssd {f3(ck['planted']['pooled_ssd_coef'])} pooled, "
      f"{f3(ck['planted']['fire_alone_ssd_coef'])} on the fire alone. **{'pass' if ck['planted']['pass_'] else 'FAIL'}**.",
      f"- Noise twin: offset winner {ck['noise_twin']['offset']['pooled_winner']}; no-offset winner {ck['noise_twin']['no_offset']['pooled_winner']}. **{'pass' if ck['noise_twin']['pass_'] else 'FAIL'}**.", ""]
for key, title in (("offset", "With M5's log-odds as offset"), ("no_offset", "No offset")):
    p, q = S["passes"][key], R["passes"][key]
    L += [f"## {title}", "", f"Pooled winner, pre-fire outlines: {p['winner']} (bits saved {p['bits_saved_per_reading']:.4f}, null max {p['null_bits_saved']['max']:.4f}). "
          f"On 2026 outlines: {q['winner']}.", "",
          "| Term | Coef (pre-fire) | Named | Keeps sign (of 5) | Lowers held-out bits (of 5) | **Lead** | Coef, 2026 outlines | Lead, 2026 outlines |", "|---|---|---|---|---|---|---|---|"]
    for t, v in p["terms"].items():
        w = q["terms"][t]
        L.append(f"| {t} | {f3(p['coef'].get(t))} | {'yes' if v['named'] else 'no'} | {v['keeps_sign_on']} | {v['lowers_heldout_on']} | **{'lead' if v['lead'] else 'no'}** | "
                 f"{f3(q['coef'].get(t))} | {'lead' if w['lead'] else 'no'} |")
    L.append("")
so, sq = S["spacing_only"], R["spacing_only"]
L += ["## Held-out bits per building (lower is better)", "", f"Spacing-only = fire constants + the no-offset named terms {so['terms']} (pre-fire) / {sq['terms']} (2026 outlines), "
      "fitted on four fires, scored on the fifth.", "",
      "| Fire | Spacing-only, pre-fire | Spacing-only, 2026 outlines | M5 | B0 | B1 | B2 |", "|---|---|---|---|---|---|---|"]
for f in fires:
    r, r2 = so["per_fire"][f], sq["per_fire"][f]
    L.append(f"| {f} | {f3(r['spacing_only'])} | {f3(r2['spacing_only'])} | {f3(r['M5'])} | {f3(r['B0'])} | {f3(r['B1']) if r['B1'] is not None else 'n/a'} | {f3(r['B2'])} |")
L += ["", f"Spacing-only (pre-fire) beats M5 on {so['beats_M5_on']} of 5, B0 on {so['beats_B0_on']} of 5, B1 on {so['beats_B1_on']} of {so['B1_fires']}, B2 on {so['beats_B2_on']} of 5.", "",
      "## Disclosures", "",
      "- A40 named Microsoft's 2018 release; its files are no longer public, so the legacy release-2 files (which keep release-1 outlines) were used, keeping release-1 outlines "
      "and release-2 outlines whose capture range ends before the ignition. A fire was to be left out if under 90 % of its outlines qualified (only Tubbs and Camp, at 0 %).",
      "- East Troublesome's outlines are release-1 only: released June 2018, imagery dates not given.",
      "- Overture 2024-12-18.0 came from the Fused mirror on Source Cooperative (Overture keeps two months of releases); newest source update in the Eaton and Palisades boxes 2024-11-29/30.",
      "- Microsoft's outlines are machine-traced from imagery and Overture's are mostly OpenStreetMap: the two sources differ in how they split attached buildings and outbuildings, so SSD levels are not comparable across sources; each fire has one source.",
      "- Calibration fires: the model's buildings and the record are the USGS points; the blind fires: Overture 2026 points for the model (M5 ran on them, unchanged).",
      "- Every download, with its licence, is in data/prefire_downloads.jsonl (not committed: data folder) and copied to results/a40/DOWNLOADS.jsonl. No address, parcel or value in any output."]
open(os.path.join(d, "TABLE.md"), "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")

import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fig, ax = plt.subplots(1, 3, figsize=(16, 5.8), dpi=150); yy = np.arange(len(fires))[::-1]; lab = [f.replace("_", " ") for f in fires]
ax[0].barh(yy + 0.2, [J[f]["a39"] * 100 for f in fires], 0.4, color="#bbbbbb", label="outlines mapped after the fire (A39)")
ax[0].barh(yy - 0.2, [J[f]["a40"] * 100 for f in fires], 0.4, color="#2e86c1", label="outlines mapped before the fire (A40)")
ax[0].set_yticks(yy); ax[0].set_yticklabels(lab); ax[0].set_xlim(0, 100); ax[0].set_xlabel("% of recorded houses with an outline within 15 m")
ax[0].set_title("Can each recorded house be matched\nto a building outline?"); ax[0].legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.16))
ca = [S["passes"]["offset"]["coef"].get("ssd"), R["passes"]["offset"]["coef"].get("ssd")]   # pre-fire, 2026
ax[1].bar([0, 1], [v if v is not None else 0 for v in ca[::-1]], color=["#bbbbbb", "#2e86c1"]); ax[1].axhline(0, color="k", lw=0.8)
ax[1].set_xticks([0, 1]); ax[1].set_xticklabels(["after the fire\n(A39 outlines)", "before the fire\n(A40 outlines)"])
ax[1].set_ylabel("effect of more space on loss, beyond M5\n(+ = more space, more loss; - = more space, less loss)")
ax[1].set_title("Space to the nearest building:\nwhich way does it point?" + ("" if all(v is not None for v in ca) else "\n(0 = not in the winning formula)"))
w = 0.27
for k, (key, labk, col) in enumerate((("spacing_only", "Spacing-only (no fire model)", "#2e86c1"), ("M5", "Fire model M5", "#c0392b"), ("B0", "Flat rate (28 % lost)", "#7f8c8d"))):
    ax[2].barh(yy + w - k * w, [so["per_fire"][f][key] for f in fires], w, color=col, label=labk)
ax[2].set_yticks(yy); ax[2].set_yticklabels(lab); ax[2].set_xlabel("Guess error on a fire the fit never saw, bits per house (lower is better)")
ax[2].set_title("Which way of guessing loses fewer bits\n(pre-fire outlines)"); ax[2].legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.16))
for a in (ax[0], ax[2]): a.grid(axis="x", alpha=0.3)
fig.suptitle("Which houses burned, with house spacing measured on outlines mapped BEFORE each fire (five fires; Tubbs and Camp have none)", fontsize=11)
fig.tight_layout(); fig.savefig(os.path.join(d, "a40.png")); print("wrote TABLE.md and a40.png")
