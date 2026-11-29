"""USFS aerial detection survey (ADS / IDS damage areas) against the LANDFIRE fuels a fire run reads.
Read-only: reads survey polygons, LANDFIRE rasters and outlines; runs no model.

python scripts/input_check_ads.py <out_dir> <ids_gdb_zip>@<fire cfg>[@<end outline UTC>] ...

Per fire, on the fuel grid of the run (30 m), years 2000 to min(2020, fire year):
- every mortality polygon (DAMAGE_TYPE "Mortality") is burned into a per-year raster, keeping the highest severity
  where polygons of one year overlap; severity is LEGACY_TPA (dead trees per acre, legacy surveys) and PERCENT_MID
  (percent of trees affected, the 2016+ digital mobile sketch-mapping surveys), each as ADS records it;
- mountain pine beetle (DCA_COMMON_NAME "mountain pine beetle") is kept apart from all agents;
- areas: the run's growth (when the config has a start outline and an end time is given), the final perimeter, the box;
- per area: share mapped per year, ever mapped, first and peak year, severity, and the share of lodgepole cells
  (LF2016 EVT 7050/7167 where that layer is on disk) mapped; LANDFIRE fuels in mapped against unmapped cells.
"""
import json, os, sys
from datetime import datetime, timezone
import numpy as np
import rasterio, pyogrio
from rasterio.features import geometry_mask, rasterize
from rasterio.warp import transform_geom, transform_bounds
from shapely.geometry import shape, mapping

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DATA = os.path.abspath(os.path.join(ROOT, "..", "data"))
outd = sys.argv[1]; os.makedirs(outd, exist_ok=True)
LODGE = (7050, 7167)


def med(x):
    return round(float(np.median(x)), 3) if x.size else None


def group(v):
    for lo, hi, g in ((91, 99, "NB"), (101, 109, "GR"), (121, 124, "GS"), (141, 149, "SH"), (161, 165, "TU"), (181, 189, "TL"), (201, 204, "SB")):
        if lo <= v <= hi:
            return g
    return "other"


def layer_of(path):
    names = [n for n, _ in pyogrio.list_layers(path)]
    cand = [n for n in names if "DAMAGE_AREA" in n.upper()]
    return cand[0], names


res = dict(made_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
           source=dict(product="USDA Forest Service, Forest Health Protection and its partners: Insect and Disease Detection Survey (IDS), damage areas",
                       download="https://www.fs.usda.gov/foresthealth/docs/IDS_Data_for_Download/CONUS_Region{2,5}_AllYears.gdb.zip, "
                                "listed at https://www.fs.usda.gov/science-technology/data-tools-products/fhp-mapping-reporting/detection-surveys",
                       citation="USDA Forest Service, Forest Health Protection and its partners (the citation the data's disclaimer asks for)",
                       licence="US federal government work (public domain, 17 U.S.C. 105); the ADS disclaimer: no accuracy assessment has been done; "
                               "FHP is not responsible for missing or inaccurate data",
                       severity="LEGACY_TPA = dead trees per acre (surveys before the digital mobile sketch-mapping system, to about 2015); "
                                "PERCENT_MID = middle of the percent-of-trees-affected class (DMSM surveys, about 2016 on)"),
           fires={})
figs = []
for arg in sys.argv[2:]:
    parts = arg.split("@"); gdb, cfgp = parts[0], parts[1]; t_end = parts[2] if len(parts) > 2 else None
    cfg = json.load(open(cfgp)); F = os.path.join(DATA, cfg["folder"]); lf = cfg["landfire"]; u = lf["units"]
    ref = rasterio.open(os.path.join(F, lf["fbfm40"])); crs, tr, shp = ref.crs, ref.transform, ref.shape
    fb = ref.read(1); G = np.vectorize(group, otypes=[object])(fb)
    cbd = rasterio.open(os.path.join(F, lf["cbd"])).read(1) * u["cbd"]; cc = rasterio.open(os.path.join(F, lf["cc"])).read(1) * u["cc"]
    cbh = rasterio.open(os.path.join(F, lf["cbh"])).read(1) * u["cbh"]
    evp = os.path.join(F, "landfire", "LF2016_EVT.tif"); evt = rasterio.open(evp).read(1) if os.path.exists(evp) else None
    fire_year = int(cfg["ignition_utc"][:4]); years = list(range(2000, min(2020, fire_year) + 1))
    lyr, names = layer_of(gdb)
    info = pyogrio.read_info(gdb, layer=lyr)
    b = cfg["box"]; bb = transform_bounds("EPSG:4326", info["crs"], *b, densify_pts=21)
    df = pyogrio.read_dataframe(gdb, layer=lyr, bbox=bb, where=f"SURVEY_YEAR >= 2000 AND SURVEY_YEAR <= {years[-1]}")
    df.columns = [c.upper() if c != "geometry" else c for c in df.columns]
    df = df.to_crs(crs)
    mort = df[df["DAMAGE_TYPE"].str.lower() == "mortality"]
    is_mpb = mort["DCA_COMMON_NAME"].str.lower().str.contains("mountain pine beetle", na=False)

    def stack(sub, field):
        out = {}
        for y in years:
            s = sub[(sub["SURVEY_YEAR"] == y)]
            vals = s[field].astype(float).fillna(-1).clip(lower=0)
            if len(s):
                order = np.argsort(vals.values)          # rasterize keeps the last; draw the highest severity last
                shapes = [(g, max(v, 1e-3)) for g, v in zip(s.geometry.values[order], vals.values[order]) if g is not None and not g.is_empty]
                out[y] = rasterize(shapes, out_shape=shp, transform=tr, fill=0.0, dtype="float32") if shapes else np.zeros(shp, np.float32)
            else:
                out[y] = np.zeros(shp, np.float32)
        return out

    tpa = stack(mort[is_mpb], "LEGACY_TPA"); pct = stack(mort[is_mpb], "PERCENT_MID")
    anyagent = stack(mort, "LEGACY_TPA"); anyagent_p = stack(mort, "PERCENT_MID")
    mapped = {y: (tpa[y] > 0) | (pct[y] > 0) for y in years}
    mapped_any = {y: (anyagent[y] > 0) | (anyagent_p[y] > 0) for y in years}
    ever = np.any([mapped[y] for y in years], axis=0)
    ever_any = np.any([mapped_any[y] for y in years], axis=0)
    cum_tpa = np.sum([np.where(tpa[y] > 1e-3, tpa[y], 0) for y in years], axis=0)
    first = np.where(ever, np.argmax(np.array([mapped[y] for y in years]), axis=0) + years[0], 0)

    def mask_of(g):
        return ~geometry_mask([transform_geom("EPSG:4326", crs, mapping(g))], out_shape=shp, transform=tr)

    areas = {}
    if t_end and cfg.get("start"):
        st = cfg["start"]; P = json.load(open(os.path.join(F, st["file"])))
        ol = lambda t: shape([f for f in P["features"] if f["properties"].get(st["time_field"]) == t][0]["geometry"]).buffer(0)
        areas["run_growth"] = mask_of(ol(t_end)) & ~mask_of(ol(st["time_utc"]))
    final = shape(json.load(open(os.path.join(F, "perimeters/final.geojson")))["features"][0]["geometry"]).buffer(0)
    areas["final_perimeter"] = mask_of(final)
    areas["box"] = np.ones(shp, bool)
    cell_ac = abs(tr.a * tr.e) / 4046.856
    FR = dict(config=os.path.basename(cfgp), gdb=os.path.basename(gdb), layer=lyr, years=[years[0], years[-1]],
              polygons_in_box=int(len(df)), mortality_polygons=int(len(mort)), mpb_mortality_polygons=int(is_mpb.sum()),
              mortality_agents_in_box={k: int(v) for k, v in mort["DCA_COMMON_NAME"].value_counts().head(8).items()},
              fuels=lf["fbfm40"].split("/")[-1].split("_")[0], areas={})
    for name, m in areas.items():
        n = int(m.sum()); A = dict(cells=n, km2=round(n * abs(tr.a * tr.e) / 1e6, 1))
        per = {}
        for y in years:
            k = m & mapped[y]
            if not k.any() and not (m & mapped_any[y]).any():
                continue
            t_ = tpa[y][k & (tpa[y] > 1e-3)]; p_ = pct[y][k & (pct[y] > 1e-3)]
            per[y] = dict(mpb_share=round(float(k.sum()) / n, 5), mpb_km2=round(float(k.sum()) * abs(tr.a * tr.e) / 1e6, 2),
                          mpb_tpa_median=med(t_), mpb_tpa_mean=round(float(t_.mean()), 2) if t_.size else None,
                          mpb_pct_median=med(p_), all_agents_share=round(float((m & mapped_any[y]).sum()) / n, 5))
        A["by_year"] = per
        A["mpb_ever_share"] = round(float((m & ever).sum()) / n, 4)
        A["all_agents_ever_share"] = round(float((m & ever_any).sum()) / n, 4)
        yrs = [y for y in per if per[y]["mpb_share"] > 0]
        A["mpb_first_year"] = min(yrs) if yrs else None
        A["mpb_peak_year"] = max(yrs, key=lambda y: per[y]["mpb_share"]) if yrs else None
        ft = first[m & ever]
        A["mpb_first_year_of_cells"] = {int(y): round(float((ft == y).sum()) / max(ft.size, 1), 3) for y in np.unique(ft)} if ft.size else {}
        A["mpb_years_mapped_per_cell_median"] = med(np.sum([mapped[y][m & ever] for y in years], axis=0)) if (m & ever).any() else None
        A["mpb_cumulative_tpa_median_where_mapped"] = med(cum_tpa[m & ever & (cum_tpa > 0)])

        def fuel(sel):
            k = int(sel.sum())
            if not k:
                return dict(cells=0)
            gg = {g_: round(float((sel & (G == g_)).sum()) / k, 3) for g_ in ("TL", "TU", "SH", "GR", "GS", "NB", "SB", "other") if (sel & (G == g_)).any()}
            t = np.unique(fb[sel], return_counts=True); o = np.argsort(-t[1])[:4]
            can = sel & (cbd > 0)
            return dict(cells=k, groups=gg, top_fbfm40={int(t[0][i]): round(float(t[1][i]) / k, 3) for i in o},
                        canopy_share=round(float(can.sum()) / k, 3), cbd_med=med(cbd[can]), cbh_med=med(cbh[can]), cc_med=med(cc[can]))

        if evt is not None:
            lp = m & np.isin(evt, LODGE)
            A["lodgepole_cells"] = int(lp.sum())
            A["lodgepole_mpb_ever_share"] = round(float((lp & ever).sum()) / max(int(lp.sum()), 1), 4)
            A["lodgepole_mpb_by_year_share"] = {y: round(float((lp & mapped[y]).sum()) / max(int(lp.sum()), 1), 4) for y in years if (lp & mapped[y]).any()}
            A["fuel_lodgepole_mpb_mapped"] = fuel(lp & ever)
            A["fuel_lodgepole_not_mapped"] = fuel(lp & ~ever)
            hi = lp & ever & (cum_tpa >= 20)
            A["fuel_lodgepole_cumulative_tpa_ge_20"] = fuel(hi)
        A["fuel_mpb_mapped"] = fuel(m & ever)
        A["fuel_not_mapped"] = fuel(m & ~ever)
        FR["areas"][name] = A
    res["fires"][cfg["folder"]] = FR
    figs.append((cfg, crs, tr, shp, G, cbd, ever, first, cum_tpa, areas, years, final))
    print(cfg["folder"], json.dumps({k: {kk: v.get(kk) for kk in ("km2", "mpb_ever_share", "all_agents_ever_share", "mpb_first_year", "mpb_peak_year",
                                                               "lodgepole_mpb_ever_share", "mpb_cumulative_tpa_median_where_mapped")} for k, v in FR["areas"].items()}))
json.dump(res, open(os.path.join(outd, "ads_beetle.json"), "w"), indent=1)

import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
cfg, crs, tr, shp, G, cbd, ever, first, cum_tpa, areas, years, final = figs[0]
fig, ax = plt.subplots(1, 2, figsize=(17, 6.5), gridspec_kw=dict(width_ratios=[2.2, 1]))
ex = [tr.c, tr.c + tr.a * shp[1], tr.f + tr.e * shp[0], tr.f]
base = np.where(np.isin(G, ["TL", "TU"]), 0.35, 0.1); base[cbd > 0] = 0.45
ax[0].imshow(base, cmap="Greens", vmin=0, vmax=1.2, extent=ex, interpolation="nearest")
fy = np.ma.masked_where(first == 0, first.astype(float))
im = ax[0].imshow(fy, cmap="plasma", vmin=years[0], vmax=years[-1], extent=ex, interpolation="nearest")
plt.colorbar(im, ax=ax[0], fraction=0.03, label="first year mapped as mountain pine beetle mortality (ADS)")
fs = json.load(open(os.path.join(DATA, cfg["folder"], cfg["start"]["file"])))
lines = []
for t, col, lab in ((cfg["start"]["time_utc"], "k", "start outline"), (sys.argv[2].split("@")[2] if len(sys.argv[2].split("@")) > 2 else None, "b", "end outline")):
    if not t:
        continue
    g = shape([f for f in fs["features"] if f["properties"].get(cfg["start"]["time_field"]) == t][0]["geometry"]).buffer(0)
    gg = shape(transform_geom("EPSG:4326", crs, mapping(g)))
    for p in getattr(gg, "geoms", [gg]):
        x, y = p.exterior.xy; ax[0].plot(x, y, col, lw=0.9)
    lines.append(Line2D([], [], color=col, label=f"{lab} {t}"))
gg = shape(transform_geom("EPSG:4326", crs, mapping(final)))
for p in getattr(gg, "geoms", [gg]):
    x, y = p.exterior.xy; ax[0].plot(x, y, "m", lw=0.9)
lines.append(Line2D([], [], color="m", label="final perimeter"))
ax[0].legend(handles=lines, fontsize=7, loc="lower left"); ax[0].set_xticks([]); ax[0].set_yticks([])
ax[0].set_title(f"{cfg['name']}: ADS mountain pine beetle mortality {years[0]}-{years[-1]} over LF2016 fuels (green: timber; darker: canopy)", fontsize=9)
FR = res["fires"][cfg["folder"]]
for nm, col in (("run_growth", "tab:blue"), ("final_perimeter", "tab:purple"), ("box", "0.5")):
    if nm in FR["areas"]:
        by = FR["areas"][nm]["by_year"]
        ax[1].plot(years, [by.get(y, by.get(str(y), {})).get("mpb_share", 0) * 100 for y in years], "-o", ms=3, color=col, label=nm.replace("_", " "))
ax[1].set_ylabel("% of area mapped as MPB mortality that year"); ax[1].set_xlabel("survey year"); ax[1].legend(fontsize=8); ax[1].grid(alpha=0.3)
ax[1].set_title("share mapped per survey year (control fires in ads_beetle.json)", fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(outd, "ads_beetle.png"), dpi=110)
