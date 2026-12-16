"""EXP-2026-010: draw the blind label set for the Marshall town fuel map and cut its chips. Written before the map was built.

python scripts/wui_marshall_draw.py <data_root> --size          stratum sizes and quotas only: no point is drawn
python scripts/wui_marshall_draw.py <data_root> <key_dir>       390 cells, seed 7010, without replacement
Frame: mapped cells with NAIP on the cell and its eight neighbours. It is cut into parts that do not overlap, so every point's weight is known
(stratum cells / stratum points):
  built-up 150 at random over the NLCD 2020 class 22-24 cells, any map class;
  edge      60 at random in the town-edge band: not built-up, within 100 m of a built-up cell. NLCD only, no fire record;
  rest     180 over the other cells by coarse class: floors of 20 trees, grass (with orchard), roof, pavement; 25 woody (S1, S2); 10 water; 5 per
           unknown class; the other 55 by area. A class with fewer cells than its floor gives all it has, and the rest go by area.
Chips as in scripts/wui_v1_draw.py. Class, flags and coordinates go ONLY to <key_dir>/key.csv, outside this repository, kept off GitHub until
the labels are committed. No fire, burn or damage data is opened.
"""
import csv, glob, os, sys
import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path[:0] = [REPO, os.path.join(REPO, "scripts")]
from firesim import wui_map as W
import wui_v1_draw as D

SEED, N_BUILT, N_EDGE, N_REST = 7010, 150, 60, 180
COARSE = {"trees": (W.S3, W.S4, W.FOREST), "woody": (W.S1, W.S2), "grass/turf": (W.T1, W.T2, W.T3, W.A2, W.A1), "roof": (W.ROOF,), "pavement": (W.PAVED,), "water": (W.WATER,),
          "unknown: yard rule": (W.YARD,), "unknown: LANDFIRE kept": (W.KEPT,)}
FLOOR = {"trees": 20, "woody": 25, "grass/turf": 20, "roof": 20, "pavement": 20, "water": 10, "unknown: yard rule": 5, "unknown: LANDFIRE kept": 5}


def allocate(area, floor, n):
    """Floors first (capped at what exists), the rest by area, largest remainder; nothing above what exists."""
    area = np.asarray(area, int); a = np.minimum(np.asarray(floor, int), area); assert area.sum() >= n >= a.sum()
    while a.sum() < n:
        room = a < area; want = (n - a.sum()) * np.where(room, area, 0) / area[room].sum(); add = np.floor(want).astype(int); o = np.argsort(-(want - add), kind="stable")[:n - a.sum() - add.sum()]; add[o] += 1
        a = np.minimum(a + add, area)
    return a


def strata(cls, frame, built, edge):
    assert not (built & edge).any(); rest = frame & ~built & ~edge
    S = [("built-up", np.flatnonzero(frame & built)), ("edge", np.flatnonzero(frame & edge))] + [("rest: " + k, np.flatnonzero(rest & np.isin(cls, v))) for k, v in COARSE.items()]
    return S, [N_BUILT, N_EDGE] + allocate([len(i) for _, i in S[2:]], [FLOOR[k] for k in COARSE], N_REST).tolist()


def draw(cls, frame, built, edge, rng):
    """[(stratum, row, col, stratum cells, stratum points)]"""
    S, n = strata(cls, frame, built, edge)
    return [(k, *(int(v) for v in np.unravel_index(j, cls.shape)), len(i), m) for (k, i), m in zip(S, n) if m for j in rng.choice(i, m, replace=False)]


def main():
    import rasterio, wui_build as B
    from scipy import ndimage
    B.use("marshall_2021"); data = sys.argv[1]; A = B.Area(data); rd = lambda n: rasterio.open(os.path.join(A.b, n + ".tif")).read(1); cls, flags, fb = rd("wui_class_10m"), rd("wui_flags_10m"), rd("wui_fbfm40_10m")
    built = np.isin(W.up(A.same_grid(os.path.join(A.w, "nlcd", f"annual_nlcd_lndcov_{B.SET['nlcd_year']}_clip.tif"))), (22, 23, 24)); edge = ~built & (ndimage.distance_transform_edt(~built) * 10.0 <= 100.0)
    frame = A.in10 & (cls > 0) & ndimage.binary_erosion(np.isfinite(A.load("naip")["ndvi"]), np.ones((3, 3))); coarse = {c: k for k, v in COARSE.items() for c in v}
    if sys.argv[2] == "--size":
        S, n = strata(cls, frame, built, edge); print(f"frame {frame.sum() * 1e-4:.1f} km2 of {A.in10.sum() * 1e-4:.1f} km2 mapped")
        for (k, i), m in zip(S, n): c, q = np.unique([coarse[int(x)] for x in np.unique(cls.ravel()[i])] or [""], return_counts=True); print(f"{k:30s} {len(i) * 1e-4:8.2f} km2 {m:4d} points", {x: round(float(np.isin(cls.ravel()[i], COARSE[x]).mean()), 3) for x in c} if not k.startswith("rest") else "")
        return
    kd = os.path.abspath(sys.argv[2]); assert not kd.startswith(REPO + os.sep), "the key must stay outside the repository"
    rng = np.random.default_rng(SEED); P = draw(cls, frame, built, edge, rng); ids = [f"{i:05d}" for i in rng.permutation(100000)[:len(P)]]
    src = [rasterio.open(p) for p in sorted(glob.glob(os.path.join(A.w, "naip", "*.tif")))]; o = os.path.join(REPO, "results", "wui", "marshall_v1"); os.makedirs(os.path.join(o, "chips"), exist_ok=True); os.makedirs(kd, exist_ok=True); rows = []; gaps = 0
    for pid, (st, r, c, Nk, nk) in sorted(zip(ids, P)):
        x, y = A.x0 + (c + 0.5) * 10, A.y1 - (r + 0.5) * 10; pic, used, gap = D.chip(src, x, y); gaps += gap; pic.save(os.path.join(o, "chips", pid + ".png"), optimize=True); k, f = int(cls[r, c]), int(flags[r, c])
        rows.append([pid, st, coarse[k], W.NAMES[k], int(fb[r, c]), int(f & W.GREEN > 0), int(f & W.NO_LIDAR == 0), int(built[r, c]), int(edge[r, c]), int(f & W.HARD_UNSURE > 0), r, c, x, y, Nk, nk, "|".join(used)])
    with open(os.path.join(kd, "key.csv"), "w", newline="") as q:
        w = csv.writer(q); w.writerow("id,stratum,coarse_class,map_class,fbfm40,map_green,has_lidar,built_up_nlcd22_24,town_edge_100m,hard_share_uncertain,row,col,x_5070,y_5070,stratum_cells,stratum_points,naip_file".split(",")); w.writerows(rows)
    with open(os.path.join(o, "points.csv"), "w", newline="") as q: w = csv.writer(q); w.writerow(["id"]); w.writerows([[r[0]] for r in rows])
    print(f"{len(rows)} points, {gaps} with a hole in the centre cell; per stratum {dict((k, m) for k, *_, m in P)}")


if __name__ == "__main__":
    main()
