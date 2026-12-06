"""Chart for sandbox TG-S1 (A49): maps of house lighting time, TG1 off vs on (10 m block, seed 0), and the rule panel."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import tg
here = os.path.dirname(os.path.abspath(__file__)); R = json.load(open(tg.OUT))
fig = plt.figure(figsize=(15, 9.5), facecolor="white")
gs = fig.add_gridspec(2, 3, height_ratios=[1, 0.8], hspace=0.32, wspace=0.18)
fuel, hx, hy, xs = tg.scene(10, 0.30)
for k, (on, title) in enumerate(((False, "M5 today: houses cannot light gardens"), (True, "TG1: a burning house lights garden and trees within 15 m"))):
    ax = fig.add_subplot(gs[0, k]); _, arr, t = tg.run(10, 0, tg=on)
    base = np.where(fuel == tg.TOWN, 0.93, np.where(np.isin(fuel, (tg.GR1, tg.TL1)), 0.75, 0.82))
    ax.imshow(base, cmap="gray", vmin=0, vmax=1, extent=(0, tg.NX * 10, tg.NY * 10, 0))
    b = np.where(np.isfinite(arr), arr / 60, np.nan)
    ax.imshow(b, cmap="Oranges_r", vmin=0, vmax=4, alpha=0.55, extent=(0, tg.NX * 10, tg.NY * 10, 0))
    lit = np.isfinite(t)
    ax.scatter(hx[~lit], hy[~lit], s=9, c="#2b6cb0", lw=0)
    sc = ax.scatter(hx[lit], hy[lit], s=9, c=t[lit] / 60, cmap="inferno", vmin=0, vmax=4, lw=0)
    ax.axvline(tg.EDGE * 10, color="k", lw=0.8, ls="--"); ax.set_xlim(800, 1800); ax.set_ylim(600, 0)
    ax.set_title(f"{title}\n10 m spacing, seed 0: {lit.sum()} of {len(hx)} houses lit\n(zoom: grass edge and first 800 m of town)", fontsize=10)
    ax.set_xlabel("m downwind (wind 15 m/s, left to right)"); ax.text(820, 40, "grass", fontsize=9, weight="bold"); ax.text(tg.EDGE * 10 + 20, 40, "town", fontsize=9, weight="bold")
    ax.set_aspect("equal")
cax = fig.add_subplot(gs[0, 2]); cax.axis("off")
cb = fig.colorbar(sc, ax=cax, fraction=0.12, location="left", shrink=0.8); cb.set_label("hour the house lit (blue = never)")
cax.text(0.18, 0.95, "Made-up town, not a real fire.\nBlocks run one at a time so\nthey cannot light each other.\nGardens: 30 % of town ground,\nhalf grass (GR1), half litter (TL1).\nHouse settings are M5's\nuncalibrated starting values.", transform=cax.transAxes, fontsize=9, va="top")
sp = (4, 10, 20, 40)
ax = fig.add_subplot(gs[1, 0])
ax.plot(sp, [R["pace_med"][f"m5_{s}"] for s in sp], "o-", c="#718096", label="M5 (TG1 off)")
ax.plot(sp, [R["pace_med"][f"tg_{s}"] for s in sp], "o-", c="#c05621", label="TG1 on")
ax.axhspan(3, 30, color="#38a169", alpha=0.12, label="rule 1 band, 3-30 m/min (4 and 10 m)")
ax.set_xlabel("gap between houses, m"); ax.set_ylabel("town front pace, m/min (median of 8)"); ax.legend(fontsize=8); ax.set_xticks(sp)
ax.set_title("Pace through town", fontsize=10)
ax = fig.add_subplot(gs[1, 1])
ax.plot(sp, [100 * R["lost_med"][f"m5_{s}"] / R["runs"][f"m5_{s}"][0]["houses"] for s in sp], "o-", c="#718096", label="M5 (TG1 off)")
ax.plot(sp, [100 * R["lost_med"][f"tg_{s}"] / R["runs"][f"tg_{s}"][0]["houses"] for s in sp], "o-", c="#c05621", label="TG1 on")
ax.plot([40], [100 * R["beyond_first_med"]["tg_40_noembers"]], "s", c="k", label="TG1, embers off (40 m, beyond row 1)")
ax.plot([10], [100 * R["lost_med"]["tg_10_resistant"] / R["runs"]["tg_10_resistant"][0]["houses"]], "^", c="#2b6cb0", label="TG1, fire-resistant houses (10 m)")
ax.set_xlabel("gap between houses, m"); ax.set_ylabel("% of houses lost (median of 8)"); ax.legend(fontsize=8); ax.set_xticks(sp); ax.set_ylim(0, 105)
ax.set_title("Houses lost in 4 hours", fontsize=10)
ax = fig.add_subplot(gs[1, 2]); ax.axis("off")
txt = [("1. Pace 3-30 m/min at 4 and 10 m", R["rule1"], f'{R["pace_med"]["tg_4"]:.1f} and {R["pace_med"]["tg_10"]:.1f} m/min'),
       ("2. Embers off: 40 m block <= 5 % beyond row 1", R["rule2"], f'{100 * R["beyond_first_med"]["tg_40_noembers"]:.1f} %'),
       ("3. Fire-resistant houses: >= 50 % fewer lost", R["rule3"], f'{R["lost_med"]["tg_10_resistant"]:.0f} vs {R["lost_med"]["tg_10"]:.0f} houses'),
       ("4. Off = M5 exactly (no gardens; A44 U5)", R["rule4"], "bit-identical" if R["rule4"] else "differs")]
y = 0.95; ax.text(0, y, "Rules fixed before the run (A49)", fontsize=11, weight="bold"); y -= 0.13
for name, ok, val in txt:
    ax.text(0, y, ("PASS  " if ok else "FAIL  ") + name, fontsize=9.5, color="#276749" if ok else "#c53030", weight="bold"); y -= 0.07
    ax.text(0.06, y, val, fontsize=9); y -= 0.1
ax.text(0, y - 0.02, "Sandbox TG-S1: " + ("PASS" if R["pass_"] else "FAIL"), fontsize=12, weight="bold", color="#276749" if R["pass_"] else "#c53030")
fig.suptitle("Garden town sandbox: should a burning house light the garden and trees next to it?", fontsize=13, weight="bold")
out = os.path.join(here, "a49_garden_town.png"); fig.savefig(out, dpi=110, bbox_inches="tight"); print(out)
