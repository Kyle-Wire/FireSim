"""PROTOCOL-FIRE A44: maps of where M5 + U1b over-burned, missed and agreed, at the outline A41/A44 scored (a copy of
scripts/a45_maps.py with the U1b runs, runs/<fire>_M5U1b_ens, in place of M5's).

python scripts/a44_maps.py <data_root> <runs_root> results/a44/maps
Writes <fire>.png for the seven fires and overview.png (7 panels). Model burned = seed-mean burn probability >= 0.5 by
the outline's time (outline and time from scripts/a45_cell_tables.setup; arrival grids from the U1b runs). Grey: town cells (LANDFIRE FBFM 91) in the
frame. Green: burned in both; red: model only (over-burned); blue: map only (missed), dark blue where the missed cell
is town. Black line: the mapped outline. Area ratio: seed-mean area over the mapped area (results/a44/summary.json), M5 beside U1b.
Zoomed to the union of model and mapped burn with a 1 km margin; north up. No buildings, addresses or coordinates.
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from a45_cell_tables import setup, ORDER  # noqa: E402
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
from matplotlib.lines import Line2D

data, runs, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SM = json.load(open(os.path.join(REPO, "results", "a44", "summary.json")))["fires"]
NAME = {"marshall_2021": "Marshall 2021", "east_troublesome_2020": "East Troublesome 2020", "almeda_2020": "Almeda 2020", "tubbs_2017": "Tubbs 2017",
        "camp_2018": "Camp 2018", "eaton_2025": "Eaton 2025", "palisades_2025": "Palisades 2025"}
COLS = ["#ffffff", "#d5d8dc", "#27ae60", "#e74c3c", "#5dade2", "#1a3d7c"]   # none, town, both, over, missed, missed town
LEG = [Patch(color=COLS[2], label="burned in both"), Patch(color=COLS[3], label="model only (over-burned)"),
       Patch(color=COLS[4], label="map only (missed)"), Patch(color=COLS[5], label="missed, town cell"),
       Patch(color=COLS[1], label="town (LANDFIRE FBFM 91)"), Line2D([], [], color="k", lw=1.2, label="mapped outline")]


def frame(fz):
    fire, run, A0, t, mask, src = setup(fz, data, runs)
    A = [np.load(os.path.join(runs, f"{fz}_M5U1b_ens", f"arrival_seed{k}.npz"))["arrival_min"].astype(np.float64) for k in range(8)]
    assert A[0].shape == mask.shape
    model = np.mean([np.isfinite(a) & (a <= t) for a in A], 0) >= 0.5; town = fire.fuel == 91
    C = np.zeros(mask.shape, int); C[town] = 1; C[model & mask] = 2; C[model & ~mask] = 3; C[mask & ~model] = 4; C[mask & ~model & town] = 5
    rr, cc = np.where(model | mask); m = int(1000 / fire.res)
    r0, r1 = max(rr.min() - m, 0), min(rr.max() + m, C.shape[0] - 1); c0, c1 = max(cc.min() - m, 0), min(cc.max() + m, C.shape[1] - 1)
    km = fire.res / 1000.0; a = lambda *k: float(np.isin(C, k).sum() * fire.res ** 2 / 1e6)
    return dict(C=C[r0:r1 + 1, c0:c1 + 1], M=mask[r0:r1 + 1, c0:c1 + 1], km=km, t=t, src=src,
                areas=dict(both=a(2), over=a(3), missed=a(4, 5)), ratio=SM[fz]["U1b"]["area_ratio"], ratio5=SM[fz]["M5"]["area_ratio"])


def draw(ax, fz, f, small=False):
    C, km = f["C"], f["km"]; ny, nx = C.shape; ext = (0, nx * km, 0, ny * km)
    ax.imshow(C, origin="lower", cmap=ListedColormap(COLS), vmin=0, vmax=5, interpolation="nearest", extent=ext)
    ax.contour(np.arange(nx) * km + km / 2, np.arange(ny) * km + km / 2, f["M"].astype(float), levels=[0.5], colors="k", linewidths=0.8 if small else 1.2)
    w = nx * km; L = next(v for v in (50, 20, 10, 5, 2, 1, 0.5) if v <= w / 4)       # scale bar
    x0, y0 = w * 0.04, ny * km * 0.04
    ax.plot([x0, x0 + L], [y0, y0], color="k", lw=3, solid_capstyle="butt"); ax.text(x0 + L / 2, y0 + ny * km * 0.015, f"{L:g} km", ha="center", va="bottom", fontsize=8 if small else 10)
    ax.set_xticks([]); ax.set_yticks([]); ax.set_aspect("equal")
    a = f["areas"]; since = "after the start outline" if fz == "east_troublesome_2020" else "after ignition"
    extra = ""
    ax.set_title(f"{NAME[fz]}: outline at {f['t'] / 60:.1f} h {since}, area ratio {f['ratio']:.2f} (M5 {f['ratio5']:.2f})\n"
                 f"both {a['both']:.0f} km², over-burned {a['over']:.0f} km², missed {a['missed']:.0f} km²{extra}", fontsize=9 if small else 11)


F = {fz: frame(fz) for fz in ORDER}
note = "M5 + U1b (town cells burn as FM9, no embers onto them), 8 seeds; a cell counts as model-burned where at least half the seeds burned it. Exploration, fires seen before."
for fz in ORDER:
    f = F[fz]; ny, nx = f["C"].shape; h = 8.0; w = min(max(h * nx / ny + 3.0, 7.0), 16.0)
    fig, ax = plt.subplots(figsize=(w, h), dpi=150); draw(ax, fz, f)
    ax.legend(handles=LEG, loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize=9, frameon=False)
    fig.text(0.01, 0.01, note + (" East Troublesome: hours from the start outline (21 Oct 2020), not the 14 Oct ignition." if fz == "east_troublesome_2020" else ""), fontsize=7)
    fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(os.path.join(out, f"{fz}.png"), facecolor="white"); plt.close(fig)
fig, axs = plt.subplots(2, 4, figsize=(20, 10.5), dpi=150); axs = axs.ravel()
for ax, fz in zip(axs, ORDER):
    draw(ax, fz, F[fz], small=True)
axs[-1].axis("off"); axs[-1].legend(handles=LEG, loc="center", fontsize=12, frameon=False, title="Where M5 + U1b's fire went, against the map", title_fontsize=12)
fig.suptitle("A44: where M5 + U1b (burnable town) went too far (red) and not far enough (blue), at each fire's scored outline", fontsize=13)
fig.text(0.01, 0.005, note + " East Troublesome hours are from its start outline.", fontsize=8)
fig.tight_layout(rect=(0, 0.02, 1, 0.97)); fig.savefig(os.path.join(out, "overview.png"), facecolor="white")
print("wrote", out)
