"""A40 correction: the model's neighbours-lost, untimed (share of buildings within 30 m the model lit at all, seed mean),
against the record's neighbours-lost (share of recorded buildings within 30 m destroyed) and against loss, per fire,
beside A39/A40's timed version ("lit earlier" for houses the model lit). Sandbox REPORT.md H5 explains why.

python scripts/a40_neighbours_untimed.py <runs>/diag_tables results/a40
Tables: scripts/a39_tables.py with nbr_any (pre-fire outlines for the five A40 fires, A39 outlines for Tubbs and Camp;
the outline only changes SSD, not the neighbour columns).
"""
import json, os, sys
import numpy as np
d, out = sys.argv[1:3]; R = {}
c = lambda a, b: float(np.corrcoef(a, b)[0, 1]) if a.std() > 0 and b.std() > 0 else None
for f in ["marshall_2021", "tubbs_2017", "east_troublesome_2020", "camp_2018", "almeda_2020", "eaton_2025", "palisades_2025"]:
    t = np.load(os.path.join(d, f"{f}.npz")); y, o, tm, un = t["y"], t["nbr_lost_obs"], t["nbr_lost"], t["nbr_any"]
    R[f] = dict(n=int(len(y)), untimed_vs_record=c(un, o), untimed_vs_loss=c(un, y), timed_vs_record=c(tm, o), timed_vs_loss=c(tm, y),
                record_vs_loss=c(o, y), untimed_mean=float(un.mean()), timed_mean=float(tm.mean()), record_mean=float(o.mean()))
json.dump(R, open(os.path.join(out, "neighbours_untimed.json"), "w"), indent=1)
f3 = lambda v: "-" if v is None else f"{v:+.2f}"
L = ["# A40 correction: the model's neighbours-lost, untimed", "", "Correlation over every building of the fire (population B).", "",
     "| Fire | n | untimed model vs record | timed model vs record (A39) | untimed model vs loss | timed model vs loss | record vs loss (uses the outcome) |", "|---|---|---|---|---|---|---|"]
for f, r in R.items():
    L.append(f"| {f} | {r['n']} | {f3(r['untimed_vs_record'])} | {f3(r['timed_vs_record'])} | {f3(r['untimed_vs_loss'])} | {f3(r['timed_vs_loss'])} | {f3(r['record_vs_loss'])} |")
open(os.path.join(out, "NEIGHBOURS_UNTIMED.md"), "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n"); print("\n".join(L))
