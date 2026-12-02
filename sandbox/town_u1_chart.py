"""Chart for sandbox U1-U4 from sandbox/results_town_u1.json. python sandbox/town_u1_chart.py <out_dir>"""
import os, sys, json
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
out = sys.argv[1] if len(sys.argv) > 1 else "."
r = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results_town_u1.json")))
fig, ax = plt.subplots(1, 3, figsize=(16, 5.2), dpi=130)
a = ax[0]; rows = r["U1"]["rows"]
a.axhspan(0.40, 1.22, color="#d5f5e3"); a.axhline(0.81, ls="--", color="#1e8449")
a.text(0.5, 1.35, "green band: research pace 0.81 km/h +- 50 %", fontsize=9, color="#1e8449", ha="center")
a.bar(["very dry, 64 km/h wind", "dry, 56 km/h wind"], [rows["very_low_64kmh"]["head_kmh_solver"], rows["low_56kmh"]["head_kmh_solver"]], color="#c0392b", width=0.5)
a.set_ylabel("fire speed through town cells (km/h)"); a.set_ylim(0, 1.6)
a.set_title("U1: town fuel speed on its own\nPASS: inside the research band (green)")
a = ax[1]; x = np.arange(8)
a.bar(x - 0.2, r["U2"]["area_km2"]["M5"], 0.4, color="#7f8c8d", label="current model: town can't burn")
a.bar(x + 0.2, r["U2"]["area_km2"]["U1"], 0.4, color="#c0392b", label="town fuel on")
a.axhline(1.0, ls=":", color="k"); a.text(-0.4, 0.93, "bar set before the run: 1 km2 in 3 h", fontsize=9)
a.set_xticks(x); a.set_xticklabels([f"seed {i}" for i in x], fontsize=8); a.set_ylabel("area burned in 3 h (km2)"); a.set_ylim(0, 1.45)
a.legend(loc="upper right", fontsize=8)
a.set_title("U2: fire starts in a small field inside town\nFAIL: survives every time, but stays under the bar")
a = ax[2]; m5 = r["U3"]["runs"]["M5"]; u1 = r["U3"]["runs"]["U1"]; n = u1[0]["houses"]
a.bar(x - 0.2, [q["lost"] / n for q in m5], 0.4, color="#7f8c8d", label="current model")
a.bar(x + 0.2, [q["lost"] / n for q in u1], 0.4, color="#c0392b", label="town fuel on")
a.set_xticks(x); a.set_xticklabels([f"seed {i}" for i in x], fontsize=8); a.set_ylabel("share of 11,039 houses lost"); a.set_ylim(0, 1.15)
lag = np.median([q["lag_h"] for q in u1]) * 60
a.text(0, 1.06, f"town fuel: front crosses 1 km of town in {lag:.0f} min (research pace ~74 min)", fontsize=9)
a.legend(loc="lower right", fontsize=8)
a.set_title("U3: grass fire runs into a town\nPASS by its rule, but the town burns out ~3x too fast")
fig.suptitle("Burnable town fuel sandbox (made-up towns, answers fixed before running)", fontsize=13, weight="bold")
fig.tight_layout(); fig.savefig(os.path.join(out, "29_town_fuel_sandbox.png"))
