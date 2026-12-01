"""PROTOCOL-FIRE A39: population-B T3 house tables for the seven fires with damage records, from saved M5 runs.

python scripts/a39_tables.py <data_root> <runs_root> <out_dir> [fire ...] [--fp=<outline folder under runs, default a39_footprints>]

Calibration fires (Marshall, Tubbs, East Troublesome, Camp): the A35 tables (runs/a35_tables, scripts/house_table.py on
the M4 8-seed runs) with M5's p = 0.7121 x lit share; the model's buildings are the USGS points (all exposure types =
population B, A3). Blind fires (Almeda, Eaton, Palisades): scripts/house_table_all.py on the M5 8-seed ensembles
(runs/a39_tables/<fire>_all.npz), joined to the damage record and population B exactly as scripts/blind_score.py
(a record takes the nearest Overture point within 15 m; without one, p = 0.7121 x the share of seeds reaching its
30 m cell and the cell-level terms of its nearest Overture point, flame and embers 0).
Added per house:
- ssd_m: edge-to-edge distance from the house's footprint (the Overture footprint within 15 m of its point) to the
  nearest other footprint; a point with no footprint within 15 m uses the point's distance to the nearest footprint
  (A39). Footprints: Overture 2026-11-18.0 (runs/a39_footprints/<fire>.gpkg, converted from data/<fire>/buildings).
- nbr_lost: the model's share of buildings within 30 m lit before this one, mean over the 8 seeds; per-seed lighting
  minutes are not saved, so "before" uses each building's mean lighting minute (t_mean) and a building the seed did
  not light counts every lit neighbour as before it.
- nbr_any: the untimed model version (share of buildings within 30 m the model lit at all, seed mean), A40 correction.
- nbr_lost_obs (diagnostic only, uses the outcome): share of recorded buildings within 30 m that were destroyed.
- offset = logit(clip(p_M5, 1e-4, 1 - 1e-4)).
- fp_joined: an outline of the chosen source within 15 m of the point; fp_joined_a39: the same with A39's outlines (A40).
- b1, b2: the A38 baselines at the house (B1 NaN before 2021), for the held-out comparison.
Written: <out_dir>/<fire>.npz with these columns plus y, p, popA, joined, blk, blk3 (300 m / 3 km block ids). No
coordinates, addresses, parcels or values.
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scipy.spatial import cKDTree  # noqa: E402

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
S = 0.7121
CAL = ["marshall_2021", "tubbs_2017", "east_troublesome_2020", "camp_2018"]
BLIND = ["almeda_2020", "eaton_2025", "palisades_2025"]
FP = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--fp=")), "a39_footprints")   # A40: outline source folder under runs/
YEAR = dict(marshall_2021=2021, tubbs_2017=2017, east_troublesome_2020=2020, camp_2018=2018, almeda_2020=2020, eaton_2025=2025, palisades_2025=2025)


def ssd(fp_path, crs, qx, qy):
    """Per query point (world metres in crs): SSD as A39 defines it, and whether a footprint lies within 15 m."""
    import geopandas as gpd, shapely
    fp = gpd.read_file(fp_path, layer="fp").to_crs(crs); geoms = fp.geometry.values
    tree = shapely.STRtree(geoms); pts = shapely.points(qx, qy)
    (qi, ti), d = tree.query_nearest(pts, return_distance=True, all_matches=False)
    near = np.full(len(pts), -1); dist = np.full(len(pts), np.inf); near[qi] = ti; dist[qi] = d
    joined = dist <= 15.0
    need = np.unique(near[joined])
    (fi, fj), dd = tree.query_nearest(geoms[need], return_distance=True, exclusive=True, all_matches=False)
    fssd = dict(zip(need[fi], dd))
    out = np.where(joined, [fssd.get(int(k), np.nan) for k in near], dist)
    return out, joined


def neighbours(x, y, lit, tm, qx=None, qy=None, self_idx=None):
    """Model share of buildings within 30 m lit before the house (seed mean). Query = the buildings themselves
    (self_idx) or other points (qx, qy: no lighting of their own)."""
    tree = cKDTree(np.c_[x, y])
    if qx is None:
        qx, qy = x[self_idx], y[self_idx]
    nb = tree.query_ball_point(np.c_[qx, qy], 30.0)
    t = np.where(np.isfinite(tm), tm, np.inf); out = np.zeros(len(qx))
    for k, js in enumerate(nb):
        i = None if self_idx is None else self_idx[k]
        js = [j for j in js if j != i]
        if not js:
            continue
        js = np.array(js); L = lit[:, js]
        if i is None:
            out[k] = L.mean()
        else:
            before = L & ((~lit[:, [i]]) | (t[js][None, :] < t[i]))
            out[k] = before.mean()
    return out


def neighbours_any(x, y, lit, qx=None, qy=None, self_idx=None):
    """Untimed (A40 correction): share of model buildings within 30 m that the model lit at all, seed mean."""
    tree = cKDTree(np.c_[x, y])
    if qx is None:
        qx, qy = x[self_idx], y[self_idx]
    nb = tree.query_ball_point(np.c_[qx, qy], 30.0); out = np.zeros(len(qx))
    for k, js in enumerate(nb):
        i = None if self_idx is None else self_idx[k]
        js = [j for j in js if j != i]
        if js:
            out[k] = lit[:, js].mean()
    return out


def obs_neighbours(x, y, lab):
    tree = cKDTree(np.c_[x, y]); nb = tree.query_ball_point(np.c_[x, y], 30.0); out = np.zeros(len(x))
    for k, js in enumerate(nb):
        js = [j for j in js if j != k]
        out[k] = float(np.mean(lab[js])) if js else 0.0
    return out


def b12(year, cfg, fd, wx, wy, crs):
    """Per-house B1 (2021+ fires only, else NaN) and B2 probabilities, fits from results/a38/baseline_fits.json
    (the rules of scripts/blind_score.py b1b2)."""
    import geopandas as gpd, rasterio
    from scipy.ndimage import distance_transform_edt
    fits = json.load(open(os.path.join(REPO, "results", "a38", "baseline_fits.json")))
    pts = gpd.GeoSeries(gpd.points_from_xy(wx, wy), crs=crs); lg = lambda z: 1 / (1 + np.exp(-z))
    b1 = np.full(len(wx), np.nan)
    if year >= 2021:
        with rasterio.open(os.path.join(fd, "wrc", "RPS.tif")) as r:
            q = pts.to_crs(r.crs); v = np.array([x[0] for x in r.sample(zip(q.x, q.y))], float); nd = r.nodata
        if nd is not None:
            v[v == nd] = np.nan
        b1 = lg(fits["B1"]["a"] + fits["B1"]["b"] * np.log1p(np.nan_to_num(np.clip(v, 0, None), nan=0.0) / fits["B1"]["rps_median"]))
    with rasterio.open(os.path.join(fd, cfg["landfire"]["fbfm40"])) as r:
        a = r.read(1); tf = r.transform; rc = r.crs
    d = distance_transform_edt(~(a > 100)) * abs(tf.a)
    q = pts.to_crs(rc); rr, cc = rasterio.transform.rowcol(tf, q.x.values, q.y.values)
    dd = d[np.clip(np.asarray(rr), 0, a.shape[0] - 1), np.clip(np.asarray(cc), 0, a.shape[1] - 1)]
    return b1, lg(fits["B2"]["a"] + fits["B2"]["b"] * np.log1p(dd / 30.0))


def save(path, **c):
    off = np.log(np.clip(c["p"], 1e-4, 1 - 1e-4) / (1 - np.clip(c["p"], 1e-4, 1 - 1e-4)))
    np.savez_compressed(path, offset=off, **c)


def calibration(fz, data, runs, out):
    from firesim.real import Fire
    d = np.load(os.path.join(runs, "a35_tables", f"{fz}.npz")); m = json.loads(str(d["meta"]))
    b = np.load(os.path.join(runs, m["run"], "buildings.npz"), allow_pickle=True)
    assert np.allclose(b["p_model"][b["label"] >= 0], d["p"])
    fire = Fire(os.path.join(REPO, "fires", f"{fz}.json"), data, 10.0)
    x, y = b["x"], b["y"]; lit = b["lit_seed"].astype(bool); tm = b["t_mean"]
    wx, wy = x + fire.left + 0.5 * fire.cell, y + fire.bottom + 0.5 * fire.cell
    s, j = ssd(os.path.join(runs, FP, f"{fz}.gpkg"), fire.crs, wx, wy)
    j39 = ssd(os.path.join(runs, "a39_footprints", f"{fz}.gpkg"), fire.crs, wx, wy)[1] if FP != "a39_footprints" else j
    lab = d["label"].astype(float)
    b1, b2 = b12(YEAR[fz], fire.cfg, os.path.join(data, fire.cfg["folder"]), wx, wy, fire.crs)
    save(os.path.join(out, f"{fz}.npz"), y=lab, p=S * d["p"], popA=(b["expos_type"].astype(str) == "Direct"), joined=j, fp_joined=j, fp_joined_a39=j39, ssd_m=s, b1=b1, b2=b2,
         nbr_lost=neighbours(x, y, lit, tm, self_idx=np.arange(len(x))), nbr_any=neighbours_any(x, y, lit, self_idx=np.arange(len(x))), nbr_lost_obs=obs_neighbours(x, y, lab),
         bld100=d["bld100"], cc30=d["cc30"], flame=d["flame"], embers=d["embers"], wild_d=d["wild_d"], blk=d["blk"], blk3=d["blk3"],
         meta=json.dumps(dict(fire=fz, run=m["run"], model="M5 = M4 lit share x 0.7121 (A35)", buildings="USGS points (model and record)")))


def blind(fz, data, runs, out):
    import blind_score as BS
    from firesim.real import Fire
    import geopandas as gpd, shapely
    cfgp = os.path.join(REPO, "fires", "blind", f"{fz}.json"); cfg = json.load(open(cfgp)); fire = Fire(cfgp, data, 10.0)
    fd = os.path.join(data, cfg["folder"])
    T = np.load(os.path.join(runs, "a39_tables", f"{fz}_all.npz"), allow_pickle=False)
    bx, by, pm, lit, tm = T["x"], T["y"], T["p"], T["lit_seed"].astype(bool), T["t_mean"]
    A = [np.load(os.path.join(runs, f"{fz}_M5_72h_ens", f"arrival_seed{k}.npz"))["arrival_min"].astype(np.float64) for k in range(8)]
    fin = gpd.read_file(os.path.join(fd, "perimeters", "final.geojson")).to_crs(fire.crs)
    g, note = BS.damage(fz, fire, fd, data, fin.geometry)
    gx = g.geometry.x.values - fire.left - 0.5 * fire.cell; gy = g.geometry.y.values - fire.bottom - 0.5 * fire.cell
    inbox = (gx > 0) & (gy > 0) & (gx < fire.nx30 * fire.res) & (gy < fire.ny30 * fire.res)
    g, gx, gy = g[inbox], gx[inbox], gy[inbox]
    tree = cKDTree(np.c_[bx, by]); dd, ii = tree.query(np.c_[gx, gy]); joined = dd <= 15.0
    r30 = np.clip(((gy + 0.5 * fire.cell) // fire.res).astype(int), 0, fire.ny30 - 1); c30 = np.clip(((gx + 0.5 * fire.cell) // fire.res).astype(int), 0, fire.nx30 - 1)
    reach = np.mean([X[r30, c30] <= 72 * 60 for X in A], 0)
    p = np.where(joined, pm[ii], S * reach)
    lab = g["y"].values.astype(float); popA = g["popA"].values.astype(bool)
    idx_all = ii.copy()
    nbr = np.where(joined, 0.0, neighbours(bx, by, lit, tm, qx=gx, qy=gy))
    if joined.any():
        nbr[joined] = neighbours(bx, by, lit, tm, self_idx=ii[joined])
    nba = np.where(joined, 0.0, neighbours_any(bx, by, lit, qx=gx, qy=gy))
    if joined.any():
        nba[joined] = neighbours_any(bx, by, lit, self_idx=ii[joined])
    ex = np.zeros(0, int)
    if BS.FIRES[fz]["record"] == "dins":                        # population B extras, as blind_score.py
        fu = shapely.union_all(fin.geometry.values); ring = shapely.difference(shapely.buffer(fu, 2000.0), fu)
        inring = shapely.contains(ring, shapely.points(bx + fire.left + 0.5 * fire.cell, by + fire.bottom + 0.5 * fire.cell))
        dr, _ = cKDTree(np.c_[gx, gy]).query(np.c_[bx, by], distance_upper_bound=15.0)
        ex = np.where(inring & ~np.isfinite(dr))[0]
    col = lambda a: np.r_[a[idx_all], a[ex]]
    flame = np.r_[np.where(joined, T["flame"][idx_all], 0.0), T["flame"][ex]]
    emb = np.r_[np.where(joined, T["embers"][idx_all], 0.0), T["embers"][ex]]
    qx = np.r_[gx, bx[ex]] + fire.left + 0.5 * fire.cell; qy = np.r_[gy, by[ex]] + fire.bottom + 0.5 * fire.cell
    s, jfp = ssd(os.path.join(runs, FP, f"{fz}.gpkg"), fire.crs, qx, qy)
    j39 = ssd(os.path.join(runs, "a39_footprints", f"{fz}.gpkg"), fire.crs, qx, qy)[1] if FP != "a39_footprints" else jfp
    yy = np.r_[lab, np.zeros(len(ex))]
    b1, b2 = b12(YEAR[fz], cfg, fd, qx, qy, fire.crs)
    obs = obs_neighbours(np.r_[gx, bx[ex]], np.r_[gy, by[ex]], yy)
    save(os.path.join(out, f"{fz}.npz"), y=yy, p=np.r_[p, pm[ex]], popA=np.r_[popA, np.zeros(len(ex), bool)], joined=np.r_[joined, np.ones(len(ex), bool)], fp_joined=jfp, fp_joined_a39=j39, ssd_m=s, b1=b1, b2=b2,
         nbr_lost=np.r_[nbr, neighbours(bx, by, lit, tm, self_idx=ex)], nbr_any=np.r_[nba, neighbours_any(bx, by, lit, self_idx=ex)], nbr_lost_obs=obs, bld100=col(T["bld100"]), cc30=col(T["cc30"]), flame=flame, embers=emb,
         wild_d=col(T["wild_d"]), blk=col(T["blk"]), blk3=col(T["blk3"]),
         meta=json.dumps(dict(fire=fz, run=f"{fz}_M5_72h_ens", model="M5 (A38 runs)", record=note, extras=int(len(ex)), records=int(len(lab)),
                              no_footprint_15m=int((~joined).sum()))))


if __name__ == "__main__":
    argv = [a for a in sys.argv[1:] if not a.startswith("--")]; data, runs, out = argv[:3]; os.makedirs(out, exist_ok=True)
    for fz in (argv[3:] or CAL + BLIND):
        p = os.path.join(out, f"{fz}.npz")
        if os.path.exists(p):
            print(fz, "exists, kept", flush=True); continue
        (calibration if fz in CAL else blind)(fz, data, runs, out)
        d = np.load(p); print(fz, "rows", len(d["y"]), "destroyed", int(d["y"].sum()), "ssd median", float(np.nanmedian(d["ssd_m"])),
                              "nbr_lost mean", float(d["nbr_lost"].mean()), "joined", float(d["joined"].mean()), flush=True)
