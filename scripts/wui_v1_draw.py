"""EXP-2026-007 (V1): draw the blind hand-label points for the Almeda town fuel map and cut their photo chips.

python scripts/wui_v1_draw.py <data_root> <key_dir>
300 random 10 m cells, seed 7007. Frame: mapped cells (town mask inside the study box, plus the 50 m Bear Creek strip) whose whole
cell has NAIP. Strata = the map's coarse class: 20 points each, the other 120 shared in proportion to stratum area (largest
remainder), without replacement. Chips: 60 x 60 m of NAIP July 2020 true colour on the map grid (EPSG:5070), 240 px, centre 10 m cell
outlined. Chip names are random ids and carry nothing else. Class, flags and coordinates go ONLY to <key_dir>/key.csv, which must
lie outside this repository (it is committed on a branch of its own). No fire, burn or damage data is opened.
"""
import csv, glob, os, sys
import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path[:0] = [REPO, os.path.join(REPO, "scripts")]
from firesim import wui_map as W

SEED, N, MIN_PER, CHIP_M, PX = 7007, 300, 20, 60.0, 240
COARSE = {"trees": (W.S3, W.S4, W.FOREST), "shrub": (W.S1, W.S2), "grass/turf": (W.T1, W.T2, W.T3, W.A2), "orchard/vineyard": (W.A1,),
          "roof": (W.ROOF,), "pavement": (W.PAVED,), "water": (W.WATER,), "unknown: yard rule": (W.YARD,), "unknown: LANDFIRE kept": (W.KEPT,)}


def allocate(area, n=N, least=MIN_PER):
    """least per stratum, the rest in proportion to area by largest remainder; a stratum never gets more points than it has cells."""
    area = np.asarray(area, float); a = np.minimum(least, area).astype(int); left = n - a.sum(); want = left * area / area.sum()
    a = a + np.floor(want).astype(int); r = np.argsort(-(want - np.floor(want)), kind="stable")[:n - a.sum()]; a[r] += 1
    assert a.sum() == n and (a <= area).all()
    return a


def draw(cls, frame, rng):
    """[(stratum name, row, col, stratum cells, stratum points)] in stratum order."""
    S = [(k, np.flatnonzero(np.isin(cls, v) & frame)) for k, v in COARSE.items()]; n = allocate([len(i) for _, i in S]); out = []
    for (k, i), m in zip(S, n):
        for j in rng.choice(i, m, replace=False): out.append((k, *np.unravel_index(j, cls.shape), len(i), m))
    return out


def chip(src, x, y):
    """(picture, NAIP files used, whether the centre cell has a hole) of the 60 m chip round the cell centre x, y (EPSG:5070)."""
    import rasterio
    from PIL import Image, ImageDraw
    from rasterio.enums import Resampling
    from rasterio.transform import from_origin
    from rasterio.warp import reproject, transform_bounds
    h = CHIP_M / 2; t = from_origin(x - h, y + h, CHIP_M / PX, CHIP_M / PX); im = np.zeros((3, PX, PX), np.uint8); used = []
    for s in src:
        b = transform_bounds(5070, s.crs, x - h, y - h, x + h, y + h)
        if b[0] > s.bounds.right or b[2] < s.bounds.left or b[1] > s.bounds.top or b[3] < s.bounds.bottom: continue
        a = np.zeros_like(im); reproject(rasterio.band(s, [1, 2, 3]), a, dst_transform=t, dst_crs="EPSG:5070", src_nodata=0, dst_nodata=0, resampling=Resampling.cubic)
        hole = (im == 0).all(0) & (a > 0).any(0)
        if hole.any(): im[:, hole] = a[:, hole]; used.append(os.path.basename(s.name))
    e = int(round(PX * (CHIP_M / 2 - 5) / CHIP_M)); f = int(round(PX * (CHIP_M / 2 + 5) / CHIP_M)); gap = bool((im[:, e:f, e:f] == 0).all(0).any())
    pic = Image.fromarray(im.transpose(1, 2, 0)); d = ImageDraw.Draw(pic); d.rectangle([e - 2, e - 2, f + 1, f + 1], outline=(0, 0, 0)); d.rectangle([e - 1, e - 1, f, f], outline=(255, 255, 0))
    return pic, used, gap


def main():
    import geopandas as gpd, rasterio, wui_build as B
    from rasterio import features
    from scipy import ndimage
    data, kd = sys.argv[1], os.path.abspath(sys.argv[2]); assert not kd.startswith(REPO + os.sep), "the key must stay outside the repository"
    A = B.Area(data); rd = lambda n: rasterio.open(os.path.join(A.b, n + ".tif")).read(1); cls, flags, fb = rd("wui_class_10m"), rd("wui_flags_10m"), rd("wui_fbfm40_10m")
    frame = A.in10 & (cls > 0) & np.isfinite(A.load("naip")["ndvi"]); rng = np.random.default_rng(SEED); P = draw(cls, frame, rng)
    ids = [f"{i:05d}" for i in rng.choice(100000, len(P), replace=False)]
    n = gpd.read_file(os.path.join(A.d, "nhd", "nhd_flowline.geojson"), bbox=tuple(gpd.GeoSeries([A.geom.buffer(1000)], crs=5070).to_crs(4326).total_bounds)).to_crs(5070)
    n = n[(n["gnis_name"] == "Bear Creek") & n["ftype"].isin([460, 558])]
    creek = ndimage.distance_transform_edt(~features.rasterize(n.geometry.values, out_shape=A.shape10, transform=A.t10, all_touched=True, dtype="uint8").astype(bool)) * 10.0 <= 50.0
    lc = B.W.up(A.same_grid(os.path.join(A.w, "nlcd", "annual_nlcd_lndcov_2019_clip.tif"))); built = np.isin(lc, (22, 23, 24))
    src = [rasterio.open(p) for p in sorted(glob.glob(os.path.join(A.w, "naip", "*.tif")))]; o = os.path.join(REPO, "results", "wui", "v1"); os.makedirs(os.path.join(o, "chips"), exist_ok=True)
    os.makedirs(kd, exist_ok=True); rows = []; blank = 0
    for pid, (k, r, c, Nk, nk) in sorted(zip(ids, P)):
        x, y = A.x0 + (c + 0.5) * 10, A.y1 - (r + 0.5) * 10; pic, used, gap = chip(src, x, y); blank += gap
        pic.save(os.path.join(o, "chips", pid + ".png"), optimize=True)
        rows.append([pid, k, W.NAMES[int(cls[r, c])], int(fb[r, c]), int(flags[r, c] & W.GREEN > 0), int(flags[r, c] & W.NO_LIDAR == 0), int(built[r, c]), int(creek[r, c]), int(r), int(c), x, y, Nk, nk, "|".join(used)])
    with open(os.path.join(kd, "key.csv"), "w", newline="") as q:
        w = csv.writer(q); w.writerow("id,coarse_class,map_class,fbfm40,map_green,has_lidar,built_up_nlcd22_24,bear_creek_50m,row,col,x_5070,y_5070,stratum_cells,stratum_points,naip_file".split(",")); w.writerows(rows)
    with open(os.path.join(o, "points.csv"), "w", newline="") as q: w = csv.writer(q); w.writerow(["id"]); w.writerows([[r[0]] for r in rows])
    print(f"{len(rows)} points, {blank} with a hole in the centre cell; per stratum {dict((k, int(m)) for k, *_, m in P)}; creek strip cells outside the map {int((creek & ~A.in10 & (A.in10.any())).sum())}; "
          f"photo dates {sorted({u.split('_')[-1][:8] for r in rows for u in r[-1].split('|')})}")


if __name__ == "__main__":
    main()
