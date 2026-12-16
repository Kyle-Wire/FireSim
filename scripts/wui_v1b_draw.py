"""EXP-2026-008 (V1b): draw the second blind label set for the Almeda town fuel map (amendment A1 of the proposal) and cut its chips.

python scripts/wui_v1b_draw.py <data_root> <key_dir>
390 cells, seed 7008, without replacement, never one of EXP-2026-007's 300. Frame: mapped cells with NAIP on the cell and its eight
neighbours (007 had two points on the photo's edge). The frame is cut into parts that do not overlap, so every point's weight is known
(stratum cells / stratum points):
  strip     60 at random in the 50 m Bear Creek strip;
  built-up 150 at random among map grass/turf and woody (S1, S2) cells on NLCD 22-24 outside the strip. "Vegetation" is read as grass and
            woody here: the 150 were sized for the green/dry check, which leaves trees out, and orchards are drawn in the rest;
  rest     180 over the other cells by coarse class: floors of 20 trees, grass, orchard, roof, pavement; 25 woody; 10 water; 5 per
            unknown class; the other 35 by area (largest remainder).
Chips are cut as in scripts/wui_v1_draw.py. Class, flags and coordinates go ONLY to <key_dir>/key.csv, outside this repository, kept off
GitHub until the labels are committed. No fire, burn or damage data is opened.
"""
import csv, glob, os, sys
import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path[:0] = [REPO, os.path.join(REPO, "scripts")]
from firesim import wui_map as W
import wui_v1_draw as D

SEED, N_STRIP, N_BUILT, N_REST = 7008, 60, 150, 180
COARSE = {("woody" if k == "shrub" else k): v for k, v in D.COARSE.items()}
FLOOR = {"trees": 20, "woody": 25, "grass/turf": 20, "orchard/vineyard": 20, "roof": 20, "pavement": 20, "water": 10, "unknown: yard rule": 5, "unknown: LANDFIRE kept": 5}


def allocate(area, floor, n):
    area, floor = np.asarray(area, float), np.asarray(floor, int); want = (n - floor.sum()) * area / area.sum(); a = floor + np.floor(want).astype(int)
    a[np.argsort(-(want - np.floor(want)), kind="stable")[:n - a.sum()]] += 1; assert a.sum() == n and (a <= area).all()
    return a


def draw(cls, frame, strip, built, rng):
    """[(stratum, row, col, stratum cells, stratum points)]"""
    s = frame & strip; b = frame & ~strip & built & np.isin(cls, COARSE["grass/turf"] + COARSE["woody"]); rest = frame & ~s & ~b
    S = [("strip", np.flatnonzero(s)), ("built-up", np.flatnonzero(b))] + [("rest: " + k, np.flatnonzero(rest & np.isin(cls, v))) for k, v in COARSE.items()]
    n = [N_STRIP, N_BUILT] + allocate([len(i) for _, i in S[2:]], [FLOOR[k] for k in COARSE], N_REST).tolist()
    return [(k, *(int(v) for v in np.unravel_index(j, cls.shape)), len(i), m) for (k, i), m in zip(S, n) for j in rng.choice(i, m, replace=False)]


def main():
    import geopandas as gpd, rasterio, wui_build as B
    from rasterio import features
    from scipy import ndimage
    data, kd = sys.argv[1], os.path.abspath(sys.argv[2]); assert not kd.startswith(REPO + os.sep), "the key must stay outside the repository"
    A = B.Area(data); rd = lambda n: rasterio.open(os.path.join(A.b, n + ".tif")).read(1); cls, flags, fb = rd("wui_class_10m"), rd("wui_flags_10m"), rd("wui_fbfm40_10m")
    old = list(csv.DictReader(open(os.path.join(REPO, "results", "wui", "v1", "key.csv")))); assert len(old) == 300
    frame = A.in10 & (cls > 0) & ndimage.binary_erosion(np.isfinite(A.load("naip")["ndvi"]), np.ones((3, 3)))
    for o in old: frame[int(o["row"]), int(o["col"])] = False
    n = gpd.read_file(os.path.join(A.d, "nhd", "nhd_flowline.geojson"), bbox=tuple(gpd.GeoSeries([A.geom.buffer(1000)], crs=5070).to_crs(4326).total_bounds)).to_crs(5070)
    n = n[(n["gnis_name"] == "Bear Creek") & n["ftype"].isin([460, 558])]
    strip = ndimage.distance_transform_edt(~features.rasterize(n.geometry.values, out_shape=A.shape10, transform=A.t10, all_touched=True, dtype="uint8").astype(bool)) * 10.0 <= 50.0
    built = np.isin(B.W.up(A.same_grid(os.path.join(A.w, "nlcd", "annual_nlcd_lndcov_2019_clip.tif"))), (22, 23, 24))
    rng = np.random.default_rng(SEED); P = draw(cls, frame, strip, built, rng); used_ids = {int(o["id"]) for o in old}
    ids = [f"{i:05d}" for i in rng.permutation([i for i in range(100000) if i not in used_ids])[:len(P)]]; coarse = {c: k for k, v in COARSE.items() for c in v}
    src = [rasterio.open(p) for p in sorted(glob.glob(os.path.join(A.w, "naip", "*.tif")))]; o = os.path.join(REPO, "results", "wui", "v1b"); os.makedirs(os.path.join(o, "chips"), exist_ok=True)
    os.makedirs(kd, exist_ok=True); rows = []; gaps = 0
    for pid, (st, r, c, Nk, nk) in sorted(zip(ids, P)):
        x, y = A.x0 + (c + 0.5) * 10, A.y1 - (r + 0.5) * 10; pic, used, gap = D.chip(src, x, y); gaps += gap; pic.save(os.path.join(o, "chips", pid + ".png"), optimize=True); k = int(cls[r, c])
        rows.append([pid, st, coarse[k], W.NAMES[k], int(fb[r, c]), int(flags[r, c] & W.GREEN > 0), int(flags[r, c] & W.NO_LIDAR == 0), int(built[r, c]), int(strip[r, c]), r, c, x, y, Nk, nk, "|".join(used)])
    with open(os.path.join(kd, "key.csv"), "w", newline="") as q:
        w = csv.writer(q); w.writerow("id,stratum,coarse_class,map_class,fbfm40,map_green,has_lidar,built_up_nlcd22_24,bear_creek_50m,row,col,x_5070,y_5070,stratum_cells,stratum_points,naip_file".split(",")); w.writerows(rows)
    with open(os.path.join(o, "points.csv"), "w", newline="") as q: w = csv.writer(q); w.writerow(["id"]); w.writerows([[r[0]] for r in rows])
    print(f"{len(rows)} points, {gaps} with a hole in the centre cell; per stratum {dict((k, m) for k, *_, m in P)}")


if __name__ == "__main__":
    main()
