"""Chart for U3 (M5, U1) and U5 (U1b) from results_town_u1.json and results_town_u1b.json. python sandbox/town_u1b_chart.py <out>"""
import os, sys, json
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
out = sys.argv[1] if len(sys.argv) > 1 else "."
h = os.path.dirname(os.path.abspath(__file__))
a1 = json.load(open(os.path.join(h, "results_town_u1.json"))); b = json.load(open(os.path.join(h, "results_town_u1b.json")))
m5, u1, u1b = a1["U3"]["runs"]["M5"], a1["U3"]["runs"]["U1"], b["U5"]["runs"]; n = u1[0]["houses"]
fig, ax = plt.subplots(1, 2, figsize=(13, 5.2), dpi=130)
a = ax[0]
vals = [np.median([r["lag_h"] for r in u1]) * 60, b["U5"]["median_cross_min"]]
a.axhspan(37, 111, color="#d5f5e3"); a.axhline(74, ls="--", color="#1e8449")
a.bar(["town fuel,\nembers light town ground", "town fuel,\nembers light houses only"], vals, color=["#e59866", "#c0392b"], width=0.5)
a.text(0.5, 118, "green band: research pace (74 min per km +- 50 %)", ha="center", fontsize=9, color="#1e8449")
a.text(-0.25, 5, "current model: front never\ncrosses the town edge", fontsize=8.5, color="#555")
a.set_ylabel("minutes for the front to cross 1 km of town"); a.set_ylim(0, 130)
a.set_title("Made-up grass fire running into a town (54 km/h wind)\nfirst try too fast; second try inside the research band")
a = ax[1]; x = np.arange(8)
for k, (rows, col, lab) in enumerate(((m5, "#7f8c8d", "current model"), (u1, "#e59866", "town fuel, embers on ground"), (u1b, "#c0392b", "town fuel, embers on houses only"))):
    a.bar(x + (k - 1) * 0.27, [r["lost"] / n for r in rows], 0.27, color=col, label=lab)
a.set_xticks(x); a.set_xticklabels([f"seed {i}" for i in x], fontsize=8); a.set_ylim(0, 1.25)
a.set_ylabel("share of 11,039 houses lost"); a.legend(loc="upper right", fontsize=8, ncol=3)
a.set_title("Houses lost in the same made-up town")
fig.suptitle("Town fuel sandbox, second try: passes both checks fixed before running", fontsize=13, weight="bold")
fig.tight_layout(); fig.savefig(os.path.join(out, "30_town_fuel_second_try.png"))
