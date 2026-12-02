"""PROTOCOL-FIRE A43 step 1: why Almeda's seeds die at ignition or run away (no model change, no new runs).

python scripts/a43_almeda_diagnosis.py <data_root> <runs_root> results/a43

Loads fires/blind/almeda_2020.json as scripts/run_fire.py does with the frozen command (Fire, then F1 fuel
disturbance "ads", then the road rule R1 with L_cross 0), and reports:
(a) FBFM40 codes and LANDFIRE EVT names (LF 2016 Remap, legend LF16_EVT_200.csv) of the 30 m cells whose centres lie
    within 100, 250 and 500 m of the ignition point, with shares;
(b) the cells under the 15 m ignition circle (10 m solver cells, as run_fire lights them) and their fuel;
(c) per seed, the first simulated hours from the saved stdout of every A41 (M5 + N1) and A38 (M5) seed: area, embers,
    spot fires, and the seed's final burned area. No seed was rerun;
(d) fuel shares inside each mapped outline up to 24 h (the Bear Creek corridor, A43 step 1).
Chart: almeda_ignition.png (fuel codes within 600 m, rings at 100/250/500 m, ignition circle).
"""
import csv, glob, json, os, re, sys
from collections import Counter
import numpy as np
REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, REPO)
from firesim.real import Fire  # noqa: E402

data, runs, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
cfgp = os.path.join(REPO, "fires", "blind", "almeda_2020.json")
fire = Fire(cfgp, data, 10.0)
fuel_raw = fire.fuel.copy()
fd = fire.use_fuel_disturbance("ads", data)
fuel_f1 = fire.fuel.copy()
fire.use_roads(0.0)
fuel_road, thin = fire.fuel_road, fire.thin

# EVT on the same window (same file layout as the fuels; rows flipped so row 0 = south)
import rasterio
from rasterio.windows import from_bounds
with rasterio.open(os.path.join(fire.dir, "landfire", "LF2016_EVT.tif")) as ds:
    win = from_bounds(fire.left, fire.bottom, fire.left + fire.nx30 * fire.res, fire.top, ds.transform).round_offsets().round_lengths()
    evt = ds.read(1, window=win)[::-1].astype(int)
assert evt.shape == fuel_f1.shape, (evt.shape, fuel_f1.shape)
names = {int(r["VALUE"]): r["EVT_NAME"] for r in csv.DictReader(open(os.path.join(data, "_national", "landfire_frdb", "LF16_EVT_200.csv"), newline=""))}
FB = {91: "NB1 urban/developed", 92: "NB2 snow/ice", 93: "NB3 agricultural", 98: "NB8 open water", 99: "NB9 bare ground"}
fbname = lambda c: FB.get(c, {1: "GR", 2: "GS", 3: "SH", 4: "TU", 5: "TL", 6: "SB"}.get(c // 20 - 4, "?") + str(c % 20) if c >= 100 else str(c))

c = fire.cfg["ignition"]; ix, iy = fire.xy(c["lon"], c["lat"])          # metres from the grid's south-west corner
YY, XX = np.mgrid[0:fire.ny30, 0:fire.nx30]; dist = np.hypot((XX + 0.5) * fire.res - ix, (YY + 0.5) * fire.res - iy)


def share(mask, arr, namef):
    n = int(mask.sum()); cn = Counter(arr[mask].tolist())
    return dict(n_cells=n, classes=[dict(code=int(k), name=namef(int(k)), cells=v, share=v / n) for k, v in cn.most_common()])


U1N = ("Developed-Low Intensity", "Developed-Medium Intensity", "Developed-Open Space")   # A43 step 3 class rule, by name
u1 = (fuel_f1 == 91) & np.isin(evt, [v for v, n in names.items() if n in U1N])
rings = {}
for r in (100, 250, 500):
    m = dist <= r
    rings[f"{r}m"] = dict(fbfm40_after_F1=share(m, fuel_f1, fbname), evt=share(m, evt, lambda v: names.get(v, "?")),
                          nonburnable_share=float(np.isin(fuel_f1[m], list(FB)).mean()), fbfm91_share=float((fuel_f1[m] == 91).mean()),
                          road_rule_thin_cells=int(thin[m].sum()),
                          u1_would_burn_share=float(u1[m].mean()), burnable_now_or_u1_share=float((~np.isin(fuel_f1[m], list(FB)) | u1[m]).mean()))
# (b) ignition circle on the 10 m solver grid
r0, c0, _, rad = fire.ignitions()[0]
k = fire.k; yy, xx = np.mgrid[r0 - 5:r0 + 6, c0 - 5:c0 + 6]
lit = np.hypot((yy - r0) * fire.cell, (xx - c0) * fire.cell) <= rad
cells30 = sorted({(int(a) // k, int(b) // k) for a, b in zip(yy[lit], xx[lit])})
ign = dict(radius_m=rad, solver_cells_lit=int(lit.sum()), point_cell_30m=[int(iy // fire.res), int(ix // fire.res)],
           cells_30m=[dict(row=a, col=b, fbfm40_raw=int(fuel_raw[a, b]), fbfm40_after_F1=int(fuel_f1[a, b]), name=fbname(int(fuel_f1[a, b])),
                           fuel_road=int(fuel_road[a, b]), thin=bool(thin[a, b]), evt=int(evt[a, b]), evt_name=names.get(int(evt[a, b]), "?"),
                           distance_m=float(dist[a, b])) for a, b in cells30])
ign["all_nonburnable"] = all(x["fbfm40_after_F1"] in FB for x in ign["cells_30m"])
near = np.where((~np.isin(fuel_f1, list(FB))))
nb_d = float(dist[near].min()) if len(near[0]) else None
ign["nearest_burnable_cell_centre_m"] = nb_d

# (c) seeds
seeds = {}
pat = re.compile(r"seed (\d+) hour\s+(\d+):\s+([0-9.]+) s, area ([0-9.]+) km2, embers (\d+), spot fires (\d+)")
for arm, globp in (("M5+N1 (A41)", os.path.join(runs, "almeda_2020_M5N1_s[0-7]", "stdout.txt")),
                   ("M5 (A38)", os.path.join(REPO, "results", "a38", "almeda_2020", "runs", "almeda_2020_M5_72h_s[0-7]", "stdout.txt"))):
    rows = []
    for p in sorted(glob.glob(globp)):
        hrs = {int(h): dict(area_km2=float(a), embers=int(e), spot_fires=int(s)) for _, h, _, a, e, s in pat.findall(open(p, errors="replace").read())}
        res = json.load(open(os.path.join(os.path.dirname(p), "result.json")))
        sd = res.get("seed_results", [{}])
        fin = hrs[max(hrs)] if hrs else {}
        rows.append(dict(run=os.path.basename(os.path.dirname(p)), hours={h: hrs[h] for h in sorted(hrs) if h <= 3}, final_hour=max(hrs) if hrs else None, final=fin))
    seeds[arm] = rows

# (d) inside mapped outlines up to 24 h
outl = []
sys.path.insert(0, os.path.join(REPO, "scripts")); import blind_score as BS   # the outlines A36 scored against (FEDS pass times, A19)
for mins, mask, src, _tf in BS.outlines(fire, fire.dir, (c["lon"], c["lat"]))[0]:
    if mins > 24 * 60:
        continue
    outl.append(dict(source=src, hours=round(mins / 60, 2), cells=int(mask.sum()), fbfm91_share=float((fuel_f1[mask] == 91).mean()),
                     nonburnable_share=float(np.isin(fuel_f1[mask], list(FB)).mean()), u1_would_burn_share=float(u1[mask].mean()), fbfm40=share(mask, fuel_f1, fbname)["classes"][:8]))

R = dict(fire="almeda_2020", protocol="PROTOCOL-FIRE A43 step 1 (diagnosis; no model change, no new runs)",
         landfire="LF 2016 Remap FBFM40 and EVT (data/almeda_2020/landfire/VERSION.md)", fuel_disturbance_F1=fd,
         ignition=dict(lat=c["lat"], lon=c["lon"], source=c.get("source")), rings=rings, ignition_circle=ign, seeds=seeds, outlines_to_24h=outl)
json.dump(R, open(os.path.join(out, "almeda_diagnosis.json"), "w"), indent=1, default=float)

# chart
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
w = int(600 // fire.res) + 1; ri, ci = int(iy // fire.res), int(ix // fire.res)
sub = fuel_f1[ri - w:ri + w + 1, ci - w:ci + w + 1]
codes = sorted(set(sub.ravel().tolist())); idx = np.searchsorted(codes, sub)
pal = {91: "#7f7f7f", 93: "#d4c58a", 98: "#3b7dd8", 99: "#bbbbbb"}
fam = {1: "#f2e14c", 2: "#c9d65a", 3: "#9a7b4f", 4: "#5e9e4f", 5: "#2f6b3a", 6: "#b5651d"}
cols = [pal.get(cd, fam.get(cd // 20 - 4, "#ff00ff")) for cd in codes]
fig, ax = plt.subplots(figsize=(8.5, 7.5), dpi=150)
ext = [(-w - 0.5) * fire.res, (w + 0.5) * fire.res, (-w - 0.5) * fire.res, (w + 0.5) * fire.res]
ax.imshow(idx, origin="lower", extent=ext, cmap=ListedColormap(cols), norm=BoundaryNorm(np.arange(len(codes) + 1) - 0.5, len(codes)), interpolation="nearest")
ox, oy = ix - (ci + 0.5) * fire.res, iy - (ri + 0.5) * fire.res
for r in (100, 250, 500):
    ax.add_patch(plt.Circle((ox, oy), r, fill=False, ls="--", lw=0.9, color="k")); ax.text(ox + r * 0.71, oy + r * 0.71, f"{r} m", fontsize=8)
ax.add_patch(plt.Circle((ox, oy), rad, color="red", lw=0)); ax.plot(ox, oy, "r+", ms=12)
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=cl, label=f"{fbname(cd)} ({cd})") for cd, cl in zip(codes, cols)] + [Patch(color="red", label=f"ignition circle ({rad:.0f} m)")],
          fontsize=7, loc="upper left", bbox_to_anchor=(1.01, 1))
ax.set_xlabel("m east of ignition cell"); ax.set_ylabel("m north of ignition cell")
ax.set_title("Almeda 2020: fuel model around the reported ignition point\n(FBFM40, LANDFIRE 2016 Remap, after F1; 30 m cells)", fontsize=10)
fig.tight_layout(); fig.savefig(os.path.join(out, "almeda_ignition.png"))
print(json.dumps(dict(rings={k: dict(nonburnable=v["nonburnable_share"], fbfm91=v["fbfm91_share"], top=v["fbfm40_after_F1"]["classes"][:4]) for k, v in rings.items()},
                      ignition=ign), indent=1, default=float))
