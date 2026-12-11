"""WUI fuel map prototype tile (Bear Creek at Talent, OR). Rules as in FireSim docs/research/WUI_FUEL_MAP.md section 4.
Usage: proto.py <work_dir> <out_dir>. Reads pts2009.npz, pts2023.npz, ov_*.parquet, meta_chm.tif from work_dir.

Provenance: written fresh for FireSim, 11 Dec 2026 (WUI fuel map research, docs/research/WUI_FUEL_MAP.md). No third-party
code or model. Data inputs (untrusted downloads, read as data only): NOAA Digital Coast EPT 1171 (DOGAMI 2009 Medford lidar) and
14002 (DOGAMI/OLC 2022-23 Jackson County lidar, CC0), Overture 2026-11-18.0 (buildings, segments, water, land_use: ODbL),
Meta/WRI CHM tile 021232203 (CC BY 4.0, imagery of 11 Oct 2019 and 23 Feb 2020 over this tile; cross-check only, not a rule input).
"""
import json, os, sys
import numpy as np
import pyarrow.parquet as pq, shapely
from shapely.ops import transform as stransform
from pyproj import Transformer
import rasterio
from rasterio import features
from rasterio.transform import from_origin
from rasterio.warp import reproject, Resampling
from scipy import ndimage

W, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
X0, Y0, X1, Y1 = 517400.0, 4676030.0, 518900.0, 4677530.0
R1, R10 = 1.0, 10.0
n1 = int((X1 - X0) / R1); n10 = int((X1 - X0) / R10)
T1 = from_origin(X0, Y1, R1, R1); T10 = from_origin(X0, Y1, R10, R10)
CRS = "EPSG:26910"
to_utm = Transformer.from_crs(4326, 26910, always_xy=True).transform


def ov(name):
    rows = pq.read_table(os.path.join(W, f"ov_{name}.parquet")).to_pylist()
    for r in rows:
        r["g"] = stransform(to_utm, shapely.from_wkb(r["geometry"]))
    return rows


def burn(geoms, T, n):
    geoms = [g for g in geoms if g is not None and not g.is_empty]
    if not geoms:
        return np.zeros((n, n), bool)
    return features.rasterize([(g, 1) for g in geoms], out_shape=(n, n), transform=T, fill=0, dtype="uint8").astype(bool)


def frac10(m1):
    k = int(R10 / R1)
    return m1.reshape(n10, k, n10, k).mean(axis=(1, 3))


# ---------- vector layers (Overture 2026-11-18.0) ----------
bld = ov("building"); seg = ov("segment"); wat = ov("water"); lu = ov("landuse")
bmask1 = burn([r["g"] for r in bld], T1, n1)
mh1 = burn([r["g"] for r in bld if r.get("class") == "static_caravan"], T1, n1)
# road half-widths in m by class: our own assumption (lanes x 3.6 m / 2 plus shoulder), not sourced
HALF = dict(motorway=12.0, trunk=9.0, primary=8.0, secondary=7.0, tertiary=6.0, residential=4.5, unclassified=4.0,
            service=3.0, living_street=3.5)
road1 = burn([r["g"].buffer(HALF[r["class"]]) for r in seg if r["subtype"] == "road" and r["class"] in HALF], T1, n1)
water1 = burn([r["g"] if r["g"].geom_type != "LineString" else r["g"].buffer(2.0) for r in wat], T1, n1)
streams = [r["g"] for r in wat if r["subtype"] in ("stream", "river") and (r.get("names") or {}).get("primary")]
bear = [r["g"] for r in wat if (r.get("names") or {}).get("primary") == "Bear Creek"]
maint = burn([r["g"] for r in lu if (r["subtype"], r["class"]) in
              {("managed", "grass"), ("recreation", "pitch"), ("recreation", "playground"), ("park", "park"),
               ("park", "dog_park"), ("recreation", "recreation_ground"), ("horticulture", "flowerbed"),
               ("recreation", "golf_course"), ("cemetery", "cemetery")}], T10, n10)
orch = burn([r["g"] for r in lu if r["class"] in ("orchard", "vineyard")], T10, n10)
farm = burn([r["g"] for r in lu if r["class"] in ("farmland", "meadow")], T10, n10)
resid = burn([r["g"] for r in lu if r["subtype"] == "residential"], T10, n10)

cx = X0 + (np.arange(n10) + 0.5) * R10; cy = Y1 - (np.arange(n10) + 0.5) * R10
GX, GY = np.meshgrid(cx, cy)
stream1 = burn([g.buffer(1.0) for g in streams], T10, n10)
d_stream = ndimage.distance_transform_edt(~stream1) * R10
bear10 = burn([g.buffer(1.0) for g in bear], T10, n10)
d_bear = ndimage.distance_transform_edt(~bear10) * R10


# ---------- lidar ----------
def lidar(path, bmask):
    P = np.load(path)
    x, y, z, cls, rn, P_nr = P["x"], P["y"], P["z"], P["cls"], P["rn"], P["nr"]
    keep = cls != 7
    x, y, z, cls, rn, P_nr = x[keep], y[keep], z[keep], cls[keep], rn[keep], P_nr[keep]
    c = ((x - X0) / R1).astype(int); r = ((Y1 - y) / R1).astype(int)
    ok = (c >= 0) & (c < n1) & (r >= 0) & (r < n1)
    x, y, z, cls, rn, c, r, P_nr = x[ok], y[ok], z[ok], cls[ok], rn[ok], c[ok], r[ok], P_nr[ok]
    g = cls == 2
    dtm = np.full(n1 * n1, np.inf); np.minimum.at(dtm, r[g] * n1 + c[g], z[g]); dtm = dtm.reshape(n1, n1)
    miss = ~np.isfinite(dtm)
    idx = ndimage.distance_transform_edt(miss, return_distances=False, return_indices=True)
    dtm = dtm[tuple(idx)]
    dtm = ndimage.uniform_filter(dtm, 3)
    hag = z - dtm[r, c]
    # roofs seen by the lidar itself (no building class in these clouds): 1 m cells whose returns above 2 m are almost all
    # single returns (a hard surface), opened and closed, patches >= 20 m2. Own rule, our code; catches buildings that the
    # footprint file (another year) does not have.
    hi = hag > 2.0
    k1 = r * n1 + c
    n_hi = np.bincount(k1[hi], minlength=n1 * n1); n_hi1 = np.bincount(k1[hi & (P_nr == 1)], minlength=n1 * n1)
    roof = ((n_hi >= 3) & (n_hi1 >= 0.9 * n_hi)).reshape(n1, n1)
    roof = ndimage.binary_closing(ndimage.binary_opening(roof, iterations=1), iterations=1)
    lab, nl = ndimage.label(roof); sz = ndimage.sum(roof, lab, np.arange(1, nl + 1))
    roof = np.isin(lab, np.nonzero(sz >= 20)[0] + 1)
    roof = ndimage.binary_dilation(roof, iterations=1)
    bm = bmask | roof
    inb = bm[r, c]                                     # returns on roofs are not vegetation
    rr, cc = r // 10, c // 10
    k = rr * n10 + cc
    def cnt(m):
        return np.bincount(k[m], minlength=n10 * n10).reshape(n10, n10).astype(float)
    first = (rn == 1) & ~inb
    nf = cnt(first)
    cc4 = cnt(first & (hag > 4.0)) / np.maximum(nf, 1)                        # tree canopy cover
    shr_top = cnt(first & (hag > 0.5) & (hag <= 4.0)) / np.maximum(nf, 1)     # shrub seen from above
    low = (~inb) & (hag <= 4.0)
    shr_den = cnt(low & (hag > 0.5)) / np.maximum(cnt(low), 1)                # shrub density below 4 m, all returns
    herb = cnt(first & (hag > 0.15) & (hag <= 0.5)) / np.maximum(nf, 1)       # tall grass / herb above mowing height
    # 95th percentile height of non-roof returns per 10 m cell
    p95 = np.zeros(n10 * n10); order = np.argsort(k[~inb], kind="stable"); kk = k[~inb][order]; hh = hag[~inb][order]
    starts = np.searchsorted(kk, np.arange(n10 * n10)); ends = np.searchsorted(kk, np.arange(n10 * n10), side="right")
    for i in range(n10 * n10):
        if ends[i] > starts[i]:
            p95[i] = np.percentile(hh[starts[i]:ends[i]], 95)
    # shrub height: 95th pct of returns in 0.5-4 m
    return dict(cc4=cc4, shr_top=shr_top, shr_den=shr_den, herb=herb, p95=p95.reshape(n10, n10), nf=nf,
                dens=len(x) / (n1 * n1), roof10=frac10(bm), lidar_roof_only=frac10(roof & ~bmask))


L09 = lidar(os.path.join(W, "pts2009.npz"), bmask1)
L23 = lidar(os.path.join(W, "pts2023.npz"), bmask1)

# Meta/WRI CHM (imagery 2019-10-11 and 2020-02-23 over this tile) to 10 m: 95th percentile of the 1 m cells
meta1 = np.zeros((n1, n1), np.float32)
with rasterio.open(os.path.join(W, "meta_chm.tif")) as d:
    reproject(d.read(1).astype(np.float32), meta1, src_transform=d.transform, src_crs=d.crs, dst_transform=T1, dst_crs=CRS,
              resampling=Resampling.bilinear)
meta_p95 = np.percentile(meta1.reshape(n10, 10, n10, 10).transpose(0, 2, 1, 3).reshape(n10, n10, 100), 95, axis=2)
meta_cc = (meta1 > 4).reshape(n10, 10, n10, 10).mean(axis=(1, 3))

bfrac = frac10(bmask1); rfrac = frac10(road1 & ~bmask1); wfrac = frac10(water1 & ~bmask1 & ~road1)
mhfrac = frac10(mh1)
# mobile home park: 10 m cells within 30 m of >= 6 mobile-home footprints per hectare-scale window (own rule)
mh_cnt = ndimage.uniform_filter(mhfrac, 7) * 49
mhpark = ndimage.binary_dilation(mh_cnt > 1.0, iterations=2)


# ---------- classes ----------
CLASSES = [  # id, name, FBFM40 number, flag
    (0, "unclassified", 0, ""),
    (1, "roof", 91, "structure (house model)"),
    (2, "pavement", 91, ""),
    (3, "water", 98, ""),
    (4, "maintained turf / park (irrigation unknown)", 101, "green if irrigated"),
    (5, "dry grass / vacant", 102, ""),
    (6, "tall dry grass", 104, ""),
    (7, "ornamental shrub / hedge", 142, ""),
    (8, "riparian shrub thicket (blackberry-type)", 147, ""),
    (9, "trees over shrub understory", 165, ""),
    (10, "yard trees over lawn", 161, "green if irrigated"),
    (11, "orchard / vineyard", 101, "green if irrigated"),
    (12, "mixed yard (built > 30 %)", 0, "keep LANDFIRE or yard rule"),
]


def classify(L):
    c = np.zeros((n10, n10), np.uint8)
    bf = L["roof10"]
    built = bf + rfrac
    veg = 1 - built - wfrac
    riparian = d_stream <= 60.0
    shrubby = (L["shr_den"] >= 0.25) | (L["shr_top"] >= 0.30)
    trees = L["cc4"] >= 0.40
    c[:] = 5
    c[(L["herb"] >= 0.25) & ~shrubby & ~trees] = 6
    c[maint & ~shrubby] = 4
    c[farm & ~shrubby & ~trees] = 5
    c[trees & ~shrubby] = 10
    c[shrubby & ~trees] = 7
    c[shrubby & ~trees & riparian] = 8
    c[shrubby & trees] = 9
    c[orch] = 11
    c[built > 0.30] = 12
    c[(rfrac >= 0.5)] = 2
    c[(bf >= 0.5)] = 1
    c[wfrac >= 0.5] = 3
    return c


cl09 = classify(L09); cl23 = classify(L23)
fb = np.vectorize({k: f for k, _, f, _ in CLASSES}.get)(cl09).astype(np.int16)
prof = dict(driver="GTiff", height=n10, width=n10, count=1, crs=CRS, transform=T10, compress="deflate")
with rasterio.open(os.path.join(OUT, "wui_class_2009.tif"), "w", dtype="uint8", **prof) as o: o.write(cl09, 1)
with rasterio.open(os.path.join(OUT, "wui_fbfm40_2009.tif"), "w", dtype="int16", nodata=0, **prof) as o: o.write(fb, 1)

# ---------- numbers ----------
names = {k: n for k, n, _, _ in CLASSES}
def share(cl, m):
    v, n = np.unique(cl[m], return_counts=True); return {names[int(a)]: round(float(b) / m.sum(), 3) for a, b in zip(v, n)}
near = d_bear <= 50.0
res = dict(
    tile_utm10n=[X0, Y0, X1, Y1], cell_m=R10,
    lidar_density_pts_m2={"2009": round(L09["dens"], 1), "2023": round(L23["dens"], 1)},
    cells=int(n10 * n10), cells_within_50m_of_bear_creek=int(near.sum()),
    class_share_tile_2009=share(cl09, np.ones_like(near)), class_share_bear50_2009=share(cl09, near),
    class_share_bear50_2023=share(cl23, near),
    bear50_shrub_density_mean={"2009": round(float(L09["shr_den"][near].mean()), 3), "2023": round(float(L23["shr_den"][near].mean()), 3)},
    bear50_canopy_cover_mean={"2009": round(float(L09["cc4"][near].mean()), 3), "2023": round(float(L23["cc4"][near].mean()), 3)},
    lidar_roof_share_not_in_overture={"2009": round(float(L09["lidar_roof_only"].mean()), 3), "2023": round(float(L23["lidar_roof_only"].mean()), 3)},
    overture_roof_share=round(float(bfrac.mean()), 3),
    mobile_home_footprints=int(sum(r.get("class") == "static_caravan" for r in bld)), mobile_home_park_cells=int(mhpark.sum()),
)
shr = (cl09 == 8) | (cl09 == 7)
res["meta_vs_lidar2009_in_shrub_cells"] = dict(
    n=int(shr.sum()), lidar_p95_median=round(float(np.median(L09["p95"][shr])), 2), meta_p95_median=round(float(np.median(meta_p95[shr])), 2),
    meta_share_cells_p95_below_0p5m=round(float((meta_p95[shr] < 0.5).mean()), 3))
tr = cl09 == 9
res["meta_vs_lidar2009_in_riparian_tree_cells"] = dict(n=int(tr.sum()), lidar_p95_median=round(float(np.median(L09["p95"][tr])), 2),
                                                      meta_p95_median=round(float(np.median(meta_p95[tr])), 2))
ok = (bfrac < 0.05) & (rfrac < 0.05)
res["meta_vs_lidar2009_canopy_cover_corr_open_cells"] = round(float(np.corrcoef(L09["cc4"][ok], meta_cc[ok])[0, 1]), 3)
json.dump(res, open(os.path.join(OUT, "proto_stats.json"), "w"), indent=1)
print(json.dumps(res, indent=1))

# ---------- figure ----------
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
cols = ["#ffffff", "#444444", "#9a9a9a", "#3b7dd8", "#9fd28a", "#e8d27a", "#d9a441", "#b07ad1", "#c0392b", "#6b2a1a", "#3f8f3f", "#7fbf7f", "#d6d6d6"]
cm = ListedColormap(cols)
ext = [0, (X1 - X0) / 1000, 0, (Y1 - Y0) / 1000]
fig, ax = plt.subplots(2, 3, figsize=(15, 10))
panels = [(L09["p95"], "Lidar 2009: 95th pct height (m)", "viridis", (0, 20)), (L09["shr_den"], "Lidar 2009: shrub density 0.5-4 m", "magma", (0, 0.8)),
          (meta_p95, "Meta/WRI CHM (Oct 2019 + Feb 2020 imagery): p95 (m)", "viridis", (0, 20)), (L23["shr_den"], "Lidar 2023 (post-fire): shrub density", "magma", (0, 0.8))]
for a, (img, t, cmap, lim) in zip(ax.flat[:4], panels):
    im = a.imshow(img, extent=ext, cmap=cmap, vmin=lim[0], vmax=lim[1]); a.set_title(t, fontsize=10); fig.colorbar(im, ax=a, shrink=0.7)
for a, (cl, t) in zip(ax.flat[4:], [(cl09, "Prototype classes, 2009 lidar"), (cl23, "Same rules, 2023 lidar")]):
    a.imshow(cl, extent=ext, cmap=cm, vmin=-0.5, vmax=len(cols) - 0.5, interpolation="nearest"); a.set_title(t, fontsize=10)
for a in ax.flat:
    for g in bear:
        xs, ys = np.asarray(g.coords).T; a.plot((xs - X0) / 1000, (ys - Y0) / 1000, color="cyan", lw=0.6)
    a.set_xlim(ext[:2]); a.set_ylim(ext[2:]); a.set_xlabel("km east"); a.set_ylabel("km north")
from matplotlib.patches import Patch
fig.legend([Patch(color=cols[k]) for k, *_ in CLASSES[1:]], [f"{n} ({f or '-'})" for k, n, f, _ in CLASSES[1:]], loc="lower center", ncol=4, fontsize=8)
fig.suptitle("WUI fuel prototype, Bear Creek at Talent OR, 1.5 km tile, 10 m cells (cyan: Bear Creek)", fontsize=11)
fig.tight_layout(rect=[0, 0.07, 1, 0.97]); fig.savefig(os.path.join(OUT, "proto_tile.png"), dpi=110)
