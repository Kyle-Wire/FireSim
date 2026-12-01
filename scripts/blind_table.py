"""A36 step (3): gates G1-G5, TABLE.md, score.json and gates.png from results/a38/score/<fire>.json (results/a38/SCORING.md).

python scripts/blind_table.py results/a38
"""
import glob, json, os, sys
import numpy as np

d = sys.argv[1]
R = {os.path.basename(p)[:-5]: json.load(open(p)) for p in sorted(glob.glob(os.path.join(d, "score", "*.json")))}
NS = "not scored (A1/A3: three blind fires with damage records, four needed with one outside California)"
H = {k: v["houses"] for k, v in R.items() if isinstance(v["houses"], dict)}
med = lambda xs: float(np.median(xs)) if xs else None


def pooled(pop, cand, fires):
    n = sum(H[f][pop]["n"] for f in fires); return sum(H[f][pop]["scores"][cand]["bits"] * H[f][pop]["n"] for f in fires) / n if n else None


g = {}
# G1
hf = list(H); rows = {}
for b in ("B0", "B1", "B2"):
    fs = [f for f in hf if b in H[f]["B"]["scores"]]
    if not fs:
        continue
    m5, bb = pooled("B", "M5", fs), pooled("B", b, fs); wins = sum(H[f]["B"]["scores"]["M5"]["bits"] < H[f]["B"]["scores"][b]["bits"] for f in fs)
    rows[b] = dict(fires=fs, M5_pooled=m5, baseline_pooled=bb, M5_below_pooled=m5 < bb, M5_below_on=wins, of=len(fs), two_thirds=wins >= 2 * len(fs) / 3)
g["G1"] = dict(rule="pooled bits per building (population B) below each of B0, B1, B2, and below each on at least two-thirds of scored fires",
               per_baseline=rows, would_pass=all(r["M5_below_pooled"] and r["two_thirds"] for r in rows.values()) if rows else None, status=NS)
# G2
aucA = [H[f]["A"]["scores"]["M5"]["auc"] for f in hf]; b1f = [f for f in hf if "B1" in H[f]["A"]["scores"]]
mA = med(aucA); mB1 = med([H[f]["A"]["scores"]["B1"]["auc"] for f in b1f])
g["G2"] = dict(rule="median AUC (population A) >= 0.70 and >= B1's median + 0.05", M5_median_auc=mA, B1_median_auc=mB1, B1_fires=b1f,
               would_pass=(mA is not None and mA >= 0.70 and (mB1 is None or mA >= mB1 + 0.05)), status=NS)
# G3
j = {k: v["g3_outline"]["jaccard"] for k, v in R.items() if v["g3_outline"]}
g["G3"] = dict(rule="median Jaccard >= 0.51 (A38 window: last outline inside 24 h, else first up to 72 h)", per_fire=j, median=med(list(j.values())),
               passes=(med(list(j.values())) or 0) >= 0.51, status="scored on %d fires" % len(j))
# G4
cr = {f: H[f]["count"]["ratio"] for f in hf}; ok = {f: (1 / 1.5 <= r <= 1.5) for f, r in cr.items()}
g["G4"] = dict(rule="count ratio within a factor of 1.5 on at least two-thirds of scored fires", ratio=cr, within=ok,
               would_pass=sum(ok.values()) >= 2 * len(ok) / 3 if ok else None, status=NS,
               a3_note="A3: the USGS per-fire destroyed totals of Almeda were seen on 23 Nov, before any run")
# G5
n = sum(H[f]["g5_bin"]["n"] for f in hf); obs = sum(H[f]["g5_bin"]["destroyed"] for f in hf) / n if n else None; mp = sum(H[f]["g5_bin"]["sum_p"] for f in hf) / n if n else None
g["G5"] = dict(rule="buildings with p in 20-80 % (population A, pooled): |observed destroyed fraction - mean p| <= 0.15", n=n, observed=obs, mean_p=mp,
               gap=(abs(obs - mp) if n else None), would_pass=(abs(obs - mp) <= 0.15 if n else None), status=NS)
overall = "fail" if not g["G3"]["passes"] else "not scored (house gates)"
json.dump(dict(protocol="PROTOCOL-FIRE A36 step 3, rules results/a38/SCORING.md", overall=overall, gates=g, fires=R), open(os.path.join(d, "score.json"), "w"), indent=1, default=float)

f2 = lambda v: "-" if v is None else (f"{v:.3f}" if isinstance(v, float) else str(v))
L = ["# A36 blind score of M5 (one time)", "", f"Overall: **{overall}**. Rules: `SCORING.md`. Per-fire detail: `score/<fire>.json`. Chart: `gates.png`.", "",
     "## Gates", "", "| Gate | Rule | Result | Status |", "|---|---|---|---|",
     f"| G1 | {g['G1']['rule']} | " + "; ".join(f"{b}: M5 {f2(r['M5_pooled'])} vs {f2(r['baseline_pooled'])} bits, below on {r['M5_below_on']}/{r['of']}" for b, r in rows.items()) + f" (would {'pass' if g['G1']['would_pass'] else 'fail'}) | not scored |",
     f"| G2 | {g['G2']['rule']} | M5 median AUC {f2(mA)}; B1 median {f2(mB1)} ({', '.join(b1f)}) (would {'pass' if g['G2']['would_pass'] else 'fail'}) | not scored |",
     f"| G3 | {g['G3']['rule']} | median {f2(g['G3']['median'])} over {len(j)} fires | **{'pass' if g['G3']['passes'] else 'fail'}** |",
     f"| G4 | {g['G4']['rule']} | " + ", ".join(f"{k} {v:.2f}" for k, v in cr.items()) + f" (would {'pass' if g['G4']['would_pass'] else 'fail'}) | not scored |",
     f"| G5 | {g['G5']['rule']} | n {n}, observed {f2(obs)}, mean p {f2(mp)} (would {'pass' if g['G5']['would_pass'] else 'fail'}) | not scored |", "",
     "## Area (G3 outline)", "", "| Fire | Outline (source, h) | Observed km² | Area ratio | Jaccard M5 | Sørensen M5 | Jaccard circle | Jaccard no spread | Final km² | Jaccard at 72 h vs final |", "|---|---|---|---|---|---|---|---|---|---|"]
for k, v in R.items():
    o = v["g3_outline"]
    if o:
        L.append(f"| {k} | {o['source']}, {o['hours']} h ({v['window_rule']}) | {o['observed_km2']:.1f} | {o['area_ratio']:.2f} | {o['jaccard']:.3f} | {o['sorensen']:.3f} | {o['baseline_circle']['jaccard']:.3f} | {o['baseline_no_spread']['jaccard']:.4f} | {v['final']['observed_km2']:.1f} | {v['final']['jaccard_72h']:.3f} |")
    else:
        L.append(f"| {k} | none ({v['window_rule']}) | | | | | | | {v['final']['observed_km2']:.1f} | {v['final']['jaccard_72h']:.3f} |")
L += ["", "## Houses", "", "| Fire | Pop. | n | destroyed | M5 bits | B0 | B1 | B2 | no spread | own rate | M5 AUC | B1 AUC | B2 AUC | count ratio | no footprint 15 m |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for k, h in H.items():
    for pop in ("A", "B"):
        s = h[pop]["scores"]; gb = lambda c, m: f2(s[c][m]) if c in s else "n/a (pre-2021)"
        L.append(f"| {k} | {pop} | {h[pop]['n']} | {h[pop]['destroyed']} | {f2(s['M5']['bits'])} | {gb('B0','bits')} | {gb('B1','bits')} | {gb('B2','bits')} | {gb('no_spread','bits')} | {gb('climatology','bits')} | {f2(s['M5']['auc'])} | {gb('B1','auc')} | {gb('B2','auc')} | "
                 + (f"{h['count']['ratio']:.2f} ({h['count']['modelled']:.0f}/{h['count']['observed']})" if pop == "A" else "") + f" | {h['no_footprint_15m']['share']:.1%} |")
L += ["", "Lahaina and Smokehouse Creek: houses not scored (no open damage record). E0: not run. Arrival-time score: not computed (no calibration-fit sd).", "",
      "## Disclosures", "",
      "- Stations were re-picked from the ignition point (A38). The 23 Nov lists, picked from the perimeter centroid, are kept unused, and Lahaina's centroid point was seen once.",
      "- Almeda seeds 1 and 2 were rerun after a memory-watchdog stop. The stopped run's arrival files were deleted, so the check that the rerun matches them was lost (RUNLOG.md).",
      "- Smokehouse Creek reached the box edge in all 8 seeds, at 23.5-24.5 h. The box was not changed (A37).",
      "- F1 cells with no rule were left at their pre-fire fuel: Almeda 23,787 (21.4 km²), Eaton 3,453 (3.1 km²).",
      "- A3: Almeda's USGS destroyed total was known before any run. It is printed beside G4.",
      "- Damage records with no Overture point within 15 m got p = 0.7121 × the share of seeds reaching their cell (shares above). Scores on joined records only are in score/<fire>.json.",
      "- Overture 2026-11-18.0 postdates every fire. B1 is scored on 2021+ fires only (A1). Chimney Tops 2 was not run (no pre-fire fuels).",
      "- No address, parcel or value from any damage record appears in these outputs."]
open(os.path.join(d, "TABLE.md"), "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")

import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
names = list(R); yy = np.arange(len(names))[::-1]
fig, ax = plt.subplots(1, 3, figsize=(13, 0.7 * len(names) + 2), dpi=150, sharey=True)
ar = [R[k]["g3_outline"]["area_ratio"] if R[k]["g3_outline"] else np.nan for k in names]
jj = [R[k]["g3_outline"]["jaccard"] if R[k]["g3_outline"] else np.nan for k in names]
au = [H[k]["A"]["scores"]["M5"]["auc"] if k in H else np.nan for k in names]
ax[0].scatter(ar, yy, color="#c0392b", zorder=3); ax[0].set_xscale("log"); ax[0].axvline(1, color="k", lw=0.8)
for v in (1 / 1.5, 1.5):
    ax[0].axvline(v, color="gray", ls="--", lw=0.8)
ax[0].set_title("Area ratio, model / mapped\n(dashed: factor 1.5, G4's band, shown for reference)"); ax[0].set_yticks(yy); ax[0].set_yticklabels(names)
ax[1].scatter(jj, yy, color="#c0392b", zorder=3); ax[1].axvline(0.51, color="k", ls="--", lw=1); ax[1].set_xlim(0, 1); ax[1].set_title("Overlap (Jaccard) at the G3 outline\n(dashed: G3 median line 0.51)")
ax[2].scatter(au, yy, color="#c0392b", zorder=3); ax[2].axvline(0.70, color="k", ls="--", lw=1); ax[2].axvline(0.5, color="gray", lw=0.6); ax[2].set_xlim(0.3, 1)
ax[2].set_title("House AUC, population A\n(dashed: G2 line 0.70; blank = not scored)")
for a in ax:
    a.grid(axis="x", alpha=0.3)
fig.suptitle(f"M5 on the blind fires (one-time score, A36 step 3). Overall: {overall}", fontsize=11); fig.tight_layout()
fig.savefig(os.path.join(d, "gates.png")); print("wrote TABLE.md, score.json, gates.png; overall", overall)
