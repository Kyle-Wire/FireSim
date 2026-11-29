"""Fuel-map input check for a fire (read-only: reads LANDFIRE rasters and outlines, runs no model).

python scripts/input_check_fuel.py fires/<fire>.json <data_root> <out_dir> [end_outline_utc]

Areas: the run's growth (FEDS outline at the end of the run minus the start outline) and the final perimeter.
Per area: FBFM40 groups, canopy medians, LANDFIRE annual disturbance 1999-2020 by type (legend CSVs from
landfire.gov DistCSV_AllYears.zip, kept in <fire>/landfire/legends), the LF2016 fuel-disturbance layer (FDist),
and, for lodgepole EVT cells, how insect/disease-disturbed cells are fuelled against undisturbed ones.
"""
import csv, glob, json, os, sys
from datetime import datetime, timezone
import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.warp import transform_geom
from shapely.geometry import shape, mapping

cfg_path, data, outd = sys.argv[1:4]
t_end = sys.argv[4] if len(sys.argv) > 4 else "2020-10-23T10:00:00Z"
cfg = json.load(open(cfg_path)); F = os.path.abspath(os.path.join(data, cfg["folder"])); LF = os.path.join(F, "landfire")
os.makedirs(outd, exist_ok=True)
lf = cfg["landfire"]; u = lf["units"]
ref = rasterio.open(os.path.join(F, lf["fbfm40"])); crs, tr, shp = ref.crs, ref.transform, ref.shape
fb = ref.read(1)


def rd(p):
    r = rasterio.open(p if os.path.isabs(p) else os.path.join(F, p))
    assert r.shape == shp and abs(r.transform.c - tr.c) < 1 and abs(r.transform.f - tr.f) < 1, p
    return r.read(1)


cbd = rd(lf["cbd"]) * u["cbd"]; cbh = rd(lf["cbh"]) * u["cbh"]; cc = rd(lf["cc"]) * u["cc"]; ch = rd(lf["ch"]) * u["ch"]
evt = rd(os.path.join(LF, "LF2016_EVT.tif")); fdist = rd(os.path.join(LF, "LF2016_FDist.tif"))


def mask_of(geom):
    g = transform_geom("EPSG:4326", crs, mapping(geom))
    return ~geometry_mask([g], out_shape=shp, transform=tr)


st = cfg["start"]; P = json.load(open(os.path.join(F, st["file"])))


def outline(t):
    fs = [f for f in P["features"] if f["properties"].get(st["time_field"]) == t]
    return shape(fs[0]["geometry"]).buffer(0)


g0, g1 = outline(st["time_utc"]), outline(t_end)
final = shape(json.load(open(os.path.join(F, "perimeters/final.geojson")))["features"][0]["geometry"]).buffer(0)
areas = {"run_growth": (mask_of(g1) & ~mask_of(g0), f"{st['file']}: outline passed at {t_end} minus the start outline at {st['time_utc']}"),
         "final_perimeter": (mask_of(final), "perimeters/final.geojson (WFIGS final perimeter, the whole fire, 14 Oct - 30 Nov 2020)")}


def group(v):
    for lo, hi, g in ((91, 99, "NB"), (101, 109, "GR"), (121, 124, "GS"), (141, 149, "SH"), (161, 165, "TU"), (181, 189, "TL"), (201, 204, "SB")):
        if lo <= v <= hi:
            return g
    return "other"


G = np.vectorize(group, otypes=[object])(fb)
canopy = cbd > 0

leg = {}
for p in sorted(glob.glob(os.path.join(LF, "legends", "LF20*_Dist*.csv"))):
    yy = int(os.path.basename(p).split("_Dist")[1][:2]); y = 1999 if yy == 99 else 2000 + yy
    with open(p, newline="") as fh:
        leg[y] = {int(r["VALUE"]): (r["DIST_TYPE"], r["SEVERITY"]) for r in csv.DictReader(fh)}
INS = ("Insects", "Disease", "Insects/Disease")
YEARS = list(range(1999, 2021))
dist = {y: rd(glob.glob(os.path.join(LF, f"LF20*_Dist{y % 100:02d}.tif"))[0]) for y in YEARS}


def ins_mask(y):
    return np.isin(dist[y], [v for v, (t, s) in leg[y].items() if t in INS])


def codes_by_type(y):
    out = {}
    for v, (t, s) in leg[y].items():
        out.setdefault(t, []).append(v)
    return out


ins = {y: ins_mask(y) for y in YEARS}
ins_9909 = np.any([ins[y] for y in range(1999, 2010)], axis=0)
ins_1016 = np.any([ins[y] for y in range(2010, 2017)], axis=0)
ins_1719 = np.any([ins[y] for y in range(2017, 2020)], axis=0)
ins_all = ins_9909 | ins_1016 | ins_1719
LODGE = (7050, 7167)


def med(x):
    return round(float(np.median(x)), 3) if x.size else None


def fuel_of(sel):
    k = int(sel.sum())
    if not k:
        return dict(cells=0)
    gg = {g_: round(float((sel & (G == g_)).sum()) / k, 3) for g_ in ("TU", "TL", "SH", "GR", "GS", "NB", "SB", "other") if (sel & (G == g_)).any()}
    t = np.unique(fb[sel], return_counts=True); o_ = np.argsort(-t[1])[:5]
    return dict(cells=k, groups=gg, top_fbfm40={int(t[0][i]): round(float(t[1][i]) / k, 3) for i in o_},
                canopy_share=round(float((sel & canopy).sum()) / k, 3), cbd_med=med(cbd[sel & canopy]), cbh_med=med(cbh[sel & canopy]),
                cc_med=med(cc[sel & canopy]), ch_med=med(ch[sel & canopy]))


res = dict(fire=cfg["name"], made_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
           fuels=dict(version="LF 2016 Remap (LF 2.0.0), marked 'fallback' in landfire/VERSION.md",
                      layers={k: lf[k] for k in ("fbfm40", "cc", "ch", "cbh", "cbd")},
                      vintage="LF Remap products 'reflect circa 2016 ground conditions'; LF2016 fuel transition rules cover 2010-2016 disturbances "
                              "(landfire.gov/data). Disturbances of 2017-2019 are not in these fuels. Fire 14 Oct - 30 Nov 2020; the run is 21-23 Oct 2020.",
                      source="https://lfps.usgs.gov/arcgis/rest/services/Landfire_LF2016/LF2016_<LAYER>_CONUS/ImageServer"),
           sources=dict(annual_disturbance="https://lfps.usgs.gov/arcgis/rest/services/Landfire_Disturbance/LF20xx_DistYY_CONUS/ImageServer, 1999-2020 (LF2001_Dist99, Dist00-07; LF2010_Dist08-10; LF2012..LF2020)",
                        legends="https://landfire.gov/sites/default/files/CSV/AllYears/DistCSV_AllYears.zip (VALUE, DIST_TYPE, SEVERITY); copies in landfire/legends",
                        fdist="Landfire_LF2016/LF2016_FDist_CONUS. Digits read with the LF2025 FDist legend (type, severity, time since): type 1 fire, 2 mech. add, "
                              "3 mech. remove, 4 windthrow, 5 insects-disease, 6 mech. unknown (LF2025 names); the LF2016 legend was not found",
                        evt="Landfire_LF2016/LF2016_EVT_CONUS; legend https://landfire.gov/sites/default/files/CSV/LF2016/LF16_EVT_200.csv; "
                            "lodgepole = 7050 Rocky Mountain Lodgepole Pine Forest, 7167 Rocky Mountain Poor-Site Lodgepole Pine Forest",
                        licence="USGS public domain"),
           areas={})
cell_km2 = abs(tr.a * tr.e) / 1e6
for name, (m, note) in areas.items():
    n = int(m.sum()); A = dict(note=note, cells=n, km2=round(n * cell_km2, 1))
    grp = {g_: round(float((m & (G == g_)).sum()) / n, 4) for g_ in ("NB", "GR", "GS", "SH", "TU", "TL", "SB", "other")}
    grp["TL_with_canopy"] = round(float((m & (G == "TL") & canopy).sum()) / n, 4)
    grp["TL_no_canopy"] = round(float((m & (G == "TL") & ~canopy).sum()) / n, 4)
    A["fbfm40_group_share"] = grp
    t = np.unique(fb[m], return_counts=True); o = np.argsort(-t[1])[:8]
    A["fbfm40_top"] = {int(t[0][i]): round(float(t[1][i]) / n, 4) for i in o}
    A["canopy_share"] = round(float((m & canopy).sum()) / n, 4)
    A["median_with_canopy"] = dict(cbd_kg_m3=med(cbd[m & canopy]), cbh_m=med(cbh[m & canopy]), cc_frac=med(cc[m & canopy]), ch_m=med(ch[m & canopy]))
    A["median_all_cells"] = dict(cbd_kg_m3=med(cbd[m]), cbh_m=med(cbh[m]))
    D = {}
    for y in YEARS:
        row = {tp: int((m & np.isin(dist[y], cs)).sum()) for tp, cs in codes_by_type(y).items() if tp != "NA"}
        D[y] = dict(by_type={k: v for k, v in row.items() if v}, insect_disease_cells=int((m & ins[y]).sum()))
    A["annual_disturbance"] = D
    A["insect_disease_1999_2019_cells"] = int((m & ins_all).sum())
    A["insect_disease_1999_2019_share"] = round(float((m & ins_all).sum()) / n, 5)
    A["insect_disease_1999_2009_cells_before_LF2016_rules"] = int((m & ins_9909).sum())
    A["insect_disease_2010_2016_cells_in_LF2016_rules"] = int((m & ins_1016).sum())
    A["insect_disease_2017_2019_cells_not_in_LF2016_fuels"] = int((m & ins_1719 & ~ins_1016 & ~ins_9909).sum())
    A["insect_disease_2020_cells"] = int((m & ins[2020]).sum())
    fd = np.unique(fdist[m], return_counts=True)
    A["fdist_LF2016"] = {int(v): int(c) for v, c in zip(*fd) if v != 0}
    A["fdist_LF2016_type5_cells"] = int((m & (fdist // 100 == 5)).sum())
    A["fdist_any_overlap_with_annual_insect_2010_2016"] = int((m & (fdist > 0) & ins_1016).sum())
    lp = m & np.isin(evt, LODGE)
    A["evt_lodgepole_cells"] = int(lp.sum()); A["evt_lodgepole_share"] = round(float(lp.sum()) / n, 4)
    ev = np.unique(evt[m], return_counts=True); o = np.argsort(-ev[1])[:8]
    A["evt_top"] = {int(ev[0][i]): round(float(ev[1][i]) / n, 4) for i in o}
    A["lodgepole_insect_disease_1999_2009"] = fuel_of(lp & ins_9909 & ~ins_1016 & ~ins_1719)
    A["lodgepole_insect_disease_2010_2016"] = fuel_of(lp & ins_1016 & ~ins_1719)
    A["lodgepole_insect_disease_2017_2019"] = fuel_of(lp & ins_1719)
    A["lodgepole_no_insect_disease_1999_2019"] = fuel_of(lp & ~ins_all)
    res["areas"][name] = A
json.dump(res, open(os.path.join(outd, "fuel_map.json"), "w"), indent=1)

import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
codes = {"NB": 0, "GR": 1, "GS": 2, "SH": 3, "TU": 4, "TL": 5, "SB": 6, "other": 0}
img = np.vectorize(lambda g_: codes[g_])(G).astype(float); img[canopy & (G == "TL")] = 7
cm = ListedColormap(["#d9d9d9", "#e6d36a", "#c7b25a", "#a6773f", "#5f9e5a", "#b9d6ad", "#7a5c99", "#1f5d2e"])
fig, ax = plt.subplots(1, 2, figsize=(16, 6.5), gridspec_kw=dict(width_ratios=[2.2, 1]))
ex = [tr.c, tr.c + tr.a * shp[1], tr.f + tr.e * shp[0], tr.f]
ax[0].imshow(img, cmap=cm, vmin=-0.5, vmax=7.5, extent=ex, interpolation="nearest")
ov = np.ma.masked_where(~ins_all, np.ones(shp)); ax[0].imshow(ov, cmap=ListedColormap(["red"]), extent=ex, interpolation="nearest", alpha=0.9)
lines = []
for g_, col, lab in ((g0, "k", "start outline 21 Oct 21:10Z"), (g1, "b", f"end outline {t_end}"), (final, "m", "final perimeter")):
    gg = shape(transform_geom("EPSG:4326", crs, mapping(g_)))
    for poly in getattr(gg, "geoms", [gg]):
        x_, y_ = poly.exterior.xy; ax[0].plot(x_, y_, col, lw=0.9)
    lines.append(Line2D([], [], color=col, label=lab))
hand = [Patch(color=cm(i), label=l) for i, l in enumerate(["NB/other", "GR", "GS", "SH", "TU", "TL, no canopy", "SB", "TL with canopy"])]
hand.append(Patch(color="red", label="insect/disease 1999-2019 (LF annual disturbance)"))
ax[0].legend(handles=hand + lines, fontsize=7, loc="lower left")
ax[0].set_title("LF2016 Remap FBFM40 groups (the fuel FireSim reads for Oct 2020)"); ax[0].set_xticks([]); ax[0].set_yticks([])
ks = ["NB", "GR", "GS", "SH", "TU", "TL_no_canopy", "TL_with_canopy", "SB"]; w = 0.4
for i, (nm, col) in enumerate((("run_growth", "tab:blue"), ("final_perimeter", "tab:purple"))):
    ax[1].bar(np.arange(len(ks)) + (i - .5) * w, [res["areas"][nm]["fbfm40_group_share"][k] for k in ks], w, color=col,
              label=f"{nm.replace('_', ' ')} ({res['areas'][nm]['km2']} km2)")
ax[1].set_xticks(range(len(ks))); ax[1].set_xticklabels([k.replace("_", "\n") for k in ks], fontsize=7)
ax[1].set_ylabel("share of cells"); ax[1].legend(fontsize=8); ax[1].set_title("fuel group shares")
fig.tight_layout(); fig.savefig(os.path.join(outd, "fuel_map.png"), dpi=110)
keys = ("km2", "fbfm40_group_share", "fbfm40_top", "median_with_canopy", "canopy_share", "insect_disease_1999_2009_cells_before_LF2016_rules", "insect_disease_2010_2016_cells_in_LF2016_rules", "insect_disease_2017_2019_cells_not_in_LF2016_fuels",
        "insect_disease_2020_cells", "evt_lodgepole_share", "evt_top", "lodgepole_insect_disease_1999_2009", "lodgepole_insect_disease_2010_2016", "lodgepole_insect_disease_2017_2019",
        "lodgepole_no_insect_disease_1999_2019", "fdist_LF2016", "fdist_any_overlap_with_annual_insect_2010_2016")
print(json.dumps({k: {kk: v[kk] for kk in keys} for k, v in res["areas"].items()}, indent=1))
print(json.dumps({k: {y: d["insect_disease_cells"] for y, d in v["annual_disturbance"].items()} for k, v in res["areas"].items()}))
