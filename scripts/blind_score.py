"""A36 step (3): the one-time blind score of M5, per fire (rules: results/a38/SCORING.md, written before this ran).

python scripts/blind_score.py <data_root> <runs_root> <out_dir> [fire ...]

Writes <out_dir>/<fire>.json and skips a fire whose file exists (each fire is scored once; a restart only finishes
what is missing). Fires: almeda_2020, lahaina_2023 (AM + PM union), smokehouse_creek_2024, eaton_2025, palisades_2025.
Reads, for scoring only: perimeters/final.geojson and perimeters/progression_*.geojson, the damage record (DINS
geojson, or the USGS CC0 release), the VIIRS detections for A19 FEDS pass times. No address, parcel or value field
is read or written: only positions and the damage class.
"""
import glob, json, os, re, subprocess, sys, time
from datetime import datetime, timedelta, timezone
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from firesim.real import Fire, overlap  # noqa: E402

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
FREEZE_CODE = "52a2c69744d817d916e5601eeb0389461c490668"
S = 0.7121
CLIP = (0.005, 0.995)
USGS = "_national/usgs_building_destruction/CONUS_bldg_loss_pts_2002_2022.zip"
TIME_FIELDS = ["t_pass_utc", "poly_PolygonDateTime", "PolygonDateTime"]   # the time the outline describes only (FEDS: A19 pass time); no edit or upload time
FIRES = {
    "almeda_2020": dict(runs=["almeda_2020"], record="usgs", usgs_name="ALMEDA", year=2020, state="OR"),
    "lahaina_2023": dict(runs=["lahaina_2023_am", "lahaina_2023_pm"], record=None, year=2023),
    "smokehouse_creek_2024": dict(runs=["smokehouse_creek_2024"], record=None, year=2024),
    "eaton_2025": dict(runs=["eaton_2025"], record="dins", year=2025),
    "palisades_2025": dict(runs=["palisades_2025"], record="dins", year=2025),
}


def utc(s):
    return datetime.fromisoformat(str(s).replace("Z", "+00:00")).astimezone(timezone.utc)


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def seal(fz):
    """Every run behind the fire's ensemble must have model code equal to FREEZE code_commit."""
    commits = set()
    for key in FIRES[fz]["runs"]:
        for p in glob.glob(os.path.join(REPO, "results", "a38", key, "runs", f"{key}_M5_72h_s[0-9]", "result.json")):
            commits.add(json.load(open(p))["commit"])
    for c in commits:
        d = subprocess.run(["git", "diff", "--quiet", FREEZE_CODE, c, "--", "firesim", "scripts/run_fire.py", "scripts/wind_event.py"], cwd=REPO)
        if d.returncode != 0:
            raise SystemExit(f"{fz}: run commit {c[:7]} differs from the freeze model code; refused (section 1, Seal)")
    return sorted(commits)


def arrivals(runs_root, key):
    d = os.path.join(runs_root, f"{key}_M5_72h_ens")
    files = sorted(glob.glob(os.path.join(d, "arrival_seed[0-9].npz")), key=lambda p: int(re.findall(r"seed(\d+)", p)[0]))
    assert len(files) == 8, (key, files)
    return d, [np.load(p) for p in files]


def rasterize(fire, geoms):
    from rasterio import features
    from rasterio.transform import from_origin
    return features.rasterize([(q, 1) for q in geoms], out_shape=(fire.ny30, fire.nx30), transform=from_origin(fire.left, fire.top, fire.res, fire.res),
                              fill=0, dtype="uint8")[::-1].astype(bool)


def outlines(fire, fd, ign_lonlat):
    """Dated outlines (minutes after ignition, 30 m mask, source, time field) from every progression file."""
    import geopandas as gpd, pandas as pd
    from shapely.geometry import Point
    ig = gpd.GeoSeries([Point(*ign_lonlat)], crs=4326).to_crs(fire.crs).iloc[0]
    out, notes = [], []
    for f in sorted(glob.glob(os.path.join(fd, "perimeters", "progression_*.geojson"))):
        g = gpd.read_file(f); name = os.path.basename(f)[len("progression_"):-len(".geojson")]
        if "FEDS" in name and "passtimes" not in name:
            g, tf = feds_pass_times(g, fd, fire, ig)
        else:
            tf = next((k for k in TIME_FIELDS if k in g.columns), None)
        if tf is None or g.empty:
            notes.append(dict(source=name, used=False, reason="no time field from the fixed list" if tf is None else "no outline of this fire")); continue
        g = g.to_crs(fire.crs)
        g = g[g.geometry.notna() & ~g.geometry.is_empty]
        g = g[g.geometry.distance(ig) <= 2000.0]                       # this fire's outlines: within 2 km of the ignition point
        t = pd.to_datetime(g[tf], utc=True, errors="coerce")
        n0 = len(out)
        for geom, tt in zip(g.geometry, t):
            if pd.isna(tt):
                continue
            mins = (tt.to_pydatetime() - fire.t0) / timedelta(minutes=1)
            if mins <= 0:
                continue
            out.append((float(mins), rasterize(fire, [geom]), name, tf))
        notes.append(dict(source=name, used=True, time_field=tf, outlines=len(out) - n0))
    return sorted(out, key=lambda v: v[0]), notes


def feds_pass_times(g, fd, fire, ig):
    """A19 on the FEDS archive: the fire id whose earliest outline is within 5 km of the ignition point (largest final
    area if several); each outline timed at the latest VIIRS detection within 2 km of it in [t, t + 12 h) UTC."""
    import geopandas as gpd, pandas as pd
    gg = g.to_crs(fire.crs)
    ids = []
    for fid, sub in gg.groupby("fireid"):
        first = sub.sort_values("t").iloc[0]
        if first.geometry is not None and first.geometry.distance(ig) <= 5000.0:
            ids.append((float(sub["farea"].max()) if "farea" in sub else 0.0, fid))
    if not ids:
        return g.iloc[0:0], "t_pass_utc"
    fid = max(ids)[1]; sub = gg[gg.fireid == fid].copy()
    det = pd.concat([pd.read_csv(p) for p in glob.glob(os.path.join(fd, "viirs", "*.csv"))], ignore_index=True)
    tcol = "time_utc" if "time_utc" in det else None
    if tcol is None:
        det["time_utc"] = pd.to_datetime(det["acq_date"] + " " + det["acq_time"].astype(int).astype(str).str.zfill(4), format="%Y-%m-%d %H%M", utc=True)
    det["t"] = pd.to_datetime(det["time_utc"], utc=True)
    pts = gpd.GeoDataFrame(det, geometry=gpd.points_from_xy(det.longitude, det.latitude), crs=4326).to_crs(fire.crs)
    tp = []
    for _, row in sub.iterrows():
        t0 = pd.Timestamp(str(row["t"])); t0 = t0.tz_localize("UTC") if t0.tzinfo is None else t0
        near = pts[(pts.t >= t0) & (pts.t < t0 + pd.Timedelta(hours=12))]; near = near[near.distance(row.geometry) <= 2000.0]
        tp.append(near.t.max() if len(near) else pd.NaT)
    sub["t_pass_utc"] = tp
    return sub.to_crs(4326), "t_pass_utc"


def burned_lahaina(fire_am, fire_pm, A_am, A_pm, lag_min):
    """PM arrivals put on the AM grid (nearest cell centre) and shifted by the PM ignition lag; union, seed by seed."""
    ys = fire_am.bottom + (np.arange(fire_am.ny30) + 0.5) * fire_am.res; xs = fire_am.left + (np.arange(fire_am.nx30) + 0.5) * fire_am.res
    r = np.clip(np.round((ys - fire_pm.bottom) / fire_pm.res - 0.5).astype(int), 0, fire_pm.ny30 - 1)
    c = np.clip(np.round((xs - fire_pm.left) / fire_pm.res - 0.5).astype(int), 0, fire_pm.nx30 - 1)
    inside = (((ys - fire_pm.bottom) >= 0) & ((ys - fire_pm.bottom) < fire_pm.ny30 * fire_pm.res))[:, None] & \
             (((xs - fire_pm.left) >= 0) & ((xs - fire_pm.left) < fire_pm.nx30 * fire_pm.res))[None, :]
    out = []
    for a, p in zip(A_am, A_pm):
        pm = np.where(inside, p[np.ix_(r, c)] + lag_min, np.inf)
        out.append(np.minimum(a, pm))
    return out


def bits(y, p):
    p = np.clip(p, *CLIP); return float(-(y * np.log2(p) + (1 - y) * np.log2(1 - p)).mean())


def auc(y, p):
    y = np.asarray(y, bool); n1 = int(y.sum()); n0 = len(y) - n1
    if not n1 or not n0:
        return None
    o = np.argsort(p, kind="stable"); r = np.empty(len(o)); r[o] = np.arange(1, len(o) + 1)
    u, inv = np.unique(p, return_inverse=True); r = (np.bincount(inv, r) / np.bincount(inv))[inv]
    return float((r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def b1b2(fz, cfg, fd, xy_lonlat, fits):
    import geopandas as gpd, rasterio
    from scipy.ndimage import distance_transform_edt
    pts = gpd.GeoSeries(gpd.points_from_xy(xy_lonlat[:, 0], xy_lonlat[:, 1]), crs=4326)
    out = {}
    if FIRES[fz]["year"] >= 2021:
        with rasterio.open(os.path.join(fd, "wrc", "RPS.tif")) as r:
            q = pts.to_crs(r.crs); v = np.array([x[0] for x in r.sample(zip(q.x, q.y))], float); nd = r.nodata
        if nd is not None:
            v[v == nd] = np.nan
        x = np.log1p(np.nan_to_num(np.clip(v, 0, None), nan=0.0) / fits["B1"]["rps_median"])
        out["B1"] = 1 / (1 + np.exp(-(fits["B1"]["a"] + fits["B1"]["b"] * x)))
    with rasterio.open(os.path.join(fd, cfg["landfire"]["fbfm40"])) as r:
        a = r.read(1); tf = r.transform; crs = r.crs
    d = distance_transform_edt(~(a > 100)) * abs(tf.a)
    q = pts.to_crs(crs); rr, cc = rasterio.transform.rowcol(tf, q.x.values, q.y.values)
    dd = d[np.clip(np.asarray(rr), 0, a.shape[0] - 1), np.clip(np.asarray(cc), 0, a.shape[1] - 1)]
    out["B2"] = 1 / (1 + np.exp(-(fits["B2"]["a"] + fits["B2"]["b"] * np.log1p(dd / 30.0))))
    return out


def damage(fz, fire, fd, data, final_geoms):
    """Recorded buildings (lon, lat, destroyed, population A flag) and population B extras (Overture points within
    2 km outside the final perimeter with no record within 15 m, DINS fires), in solver metres too. No other field."""
    import geopandas as gpd
    F = FIRES[fz]
    if F["record"] == "dins":
        f = glob.glob(os.path.join(fd, "damage", "dins_*.geojson"))[0]
        g = gpd.read_file(f); col = next(c for c in g.columns if c.upper() == "DAMAGE")
        y = g[col].astype(str).str.startswith("Destroyed").values.astype(float)
        g = gpd.GeoDataFrame(dict(y=y, popA=np.ones(len(g), bool)), geometry=g.geometry, crs=g.crs)
        note = f"CAL FIRE DINS ({os.path.basename(f)}), field {col}; destroyed = 'Destroyed (>50%)'"
    else:
        z = os.path.join(data, USGS)
        import pyogrio
        lyr = "CONUS_bldg_loss_pts_2002_2022"
        ids = pyogrio.read_dataframe(f"zip://{z}!CONUS_bldg_loss_pts_2002_2022/{lyr}.shp", columns=["Fire_ID"], read_geometry=False)["Fire_ID"].unique()
        fid = [i for i in ids if F["usgs_name"] in str(i).upper() and str(F["year"]) in str(i) and str(i).startswith(F["state"])]
        assert len(fid) == 1, fid
        g = gpd.read_file(f"zip://{z}!CONUS_bldg_loss_pts_2002_2022/{lyr}.shp", where=f"Fire_ID = '{fid[0]}'", columns=["Fire_ID", "bldg_cond", "expos_type"])
        g = gpd.GeoDataFrame(dict(y=(g["bldg_cond"].astype(str) == "B").values.astype(float), popA=(g["expos_type"].astype(str) == "Direct").values),
                             geometry=g.geometry, crs=g.crs)
        note = f"USGS CC0 release, Fire_ID {fid[0]}; bldg_cond 'B' = destroyed; population A = expos_type Direct, B = Direct + Indirect (A3)"
    g = g[g.geometry.notna()].to_crs(fire.crs)
    return g, note


def score(fz, data, runs_root):
    F = FIRES[fz]; commits = seal(fz)
    keys = F["runs"]; cfgs = [os.path.join(REPO, "fires", "blind", f"{k}.json") for k in keys]
    fires = [Fire(c, data, 10.0) for c in cfgs]; fire = fires[0]; cfg = json.load(open(cfgs[0]))
    fd = os.path.join(data, cfg["folder"]); T = 72 * 60.0
    ens = [arrivals(runs_root, k) for k in keys]
    A = [z["arrival_min"].astype(np.float64) for z in ens[0][1]]
    lag = None
    if len(keys) == 2:
        lag = (fires[1].t0 - fires[0].t0) / timedelta(minutes=1)
        A = burned_lahaina(fires[0], fires[1], A, [z["arrival_min"].astype(np.float64) for z in ens[1][1]], lag)
    import geopandas as gpd
    fin = gpd.read_file(os.path.join(fd, "perimeters", "final.geojson")).to_crs(fire.crs)
    fmask = rasterize(fire, fin.geometry); km2 = fire.res ** 2 / 1e6; final_km2 = float(fin.geometry.area.sum() / 1e6)
    outl, src_notes = outlines(fire, fd, (cfg["ignition"]["lon"], cfg["ignition"]["lat"]))
    inside = [o for o in outl if o[0] <= 24 * 60]
    window = inside if inside else [o for o in outl if o[0] <= T][:1]
    rule = "last outline inside 24 h" if inside else ("first outline up to 72 h (none inside 24 h)" if window else "no outline up to 72 h")
    ix, iy = fire.xy(cfg["ignition"]["lon"], cfg["ignition"]["lat"])
    YY, XX = np.mgrid[0:fire.ny30, 0:fire.nx30]; dist = np.hypot((XX + 0.5) * fire.res - ix, (YY + 0.5) * fire.res - iy)
    ign_cell = dist == dist.min()
    rows = []
    for mins, m, name, tf in window:
        ms = [X <= mins for X in A]; js = [overlap(b, m) for b in ms]
        circ = dist <= np.sqrt(final_km2 * 1e6 * min(mins / T, 1.0) / np.pi)
        rows.append(dict(source=name, time_field=tf, hours=round(mins / 60, 2), observed_km2=float(m.sum() * km2),
                         model_km2_mean=float(np.mean([b.sum() * km2 for b in ms])), area_ratio=float(np.mean([b.sum() for b in ms]) / max(m.sum(), 1)),
                         jaccard_seeds=[j[0] for j in js], jaccard=float(np.mean([j[0] for j in js])), sorensen=float(np.mean([j[1] for j in js])),
                         baseline_no_spread=dict(jaccard=overlap(ign_cell, m)[0], area_ratio=float(ign_cell.sum() / max(m.sum(), 1))),
                         baseline_circle=dict(jaccard=overlap(circ, m)[0], sorensen=overlap(circ, m)[1], area_ratio=float(circ.sum() / max(m.sum(), 1)))))
    fb = [X <= T for X in A]; fj = [overlap(b, fmask) for b in fb]
    res = dict(fire=fz, runs=[e[0] for e in ens], run_commits=commits, freeze_code_commit=FREEZE_CODE, scored_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
               lahaina_pm_lag_min=lag, outline_sources=src_notes, outlines_all=[dict(source=o[2], hours=round(o[0] / 60, 2), observed_km2=float(o[1].sum() * km2)) for o in outl],
               window_rule=rule, window=rows, g3_outline=(rows[-1] if rows else None),
               final=dict(observed_km2=final_km2, model_km2_72h=float(np.mean([b.sum() * km2 for b in fb])), jaccard_72h=float(np.mean([j[0] for j in fj]))),
               arrival_time="not computed: section 4 needs a calibration-fit sd, none was fitted (A1-A38)", E0="E0 not run")
    if F["record"] is None:
        res["houses"] = "not scored: no open damage record (A1, A2)"; return res
    # ---- houses
    from scipy.spatial import cKDTree
    b = np.load(os.path.join(ens[0][0], "buildings.npz"), allow_pickle=True); bx, by, pm = b["x"], b["y"], b["p_model"]
    g, note = damage(fz, fire, fd, data, fin.geometry)
    gx = g.geometry.x.values - fire.left - 0.5 * fire.cell; gy = g.geometry.y.values - fire.bottom - 0.5 * fire.cell
    tree = cKDTree(np.c_[bx, by]); dd, ii = tree.query(np.c_[gx, gy], distance_upper_bound=15.0)
    joined = np.isfinite(dd)
    r30 = np.clip(((gy + 0.5 * fire.cell) // fire.res).astype(int), 0, fire.ny30 - 1); c30 = np.clip(((gx + 0.5 * fire.cell) // fire.res).astype(int), 0, fire.nx30 - 1)
    reach = np.mean([X[r30, c30] <= T for X in A], 0)
    p = np.where(joined, pm[np.minimum(ii, len(pm) - 1)], S * reach)
    y = g["y"].values; popA = g["popA"].values; inbox = (gx > 0) & (gy > 0) & (gx < fire.nx30 * fire.res) & (gy < fire.ny30 * fire.res)
    # population B
    if F["record"] == "dins":
        import shapely
        fu = shapely.union_all(fin.geometry.values); ring = shapely.difference(shapely.buffer(fu, 2000.0), fu)
        bpts = shapely.points(bx + fire.left + 0.5 * fire.cell, by + fire.bottom + 0.5 * fire.cell)
        inring = shapely.contains(ring, bpts)
        rec_tree = cKDTree(np.c_[gx, gy]); dr, _ = rec_tree.query(np.c_[bx, by], distance_upper_bound=15.0)
        extra = inring & ~np.isfinite(dr)
        pB = np.r_[p[inbox], pm[extra]]; yB = np.r_[y[inbox], np.zeros(extra.sum())]
        xyB = np.r_[np.c_[g.geometry.x.values, g.geometry.y.values][inbox], np.c_[bx[extra] + fire.left + 0.5 * fire.cell, by[extra] + fire.bottom + 0.5 * fire.cell]]
        popBnote = "DINS points + Overture points within 2 km outside the final perimeter with no DINS point within 15 m, counted survived"
    else:
        pB, yB = p[inbox], y[inbox]; xyB = np.c_[g.geometry.x.values, g.geometry.y.values][inbox]
        popBnote = "USGS Direct + Indirect (A3)"
    sel = inbox & popA; pA, yA = p[sel], y[sel]; jA = joined[sel]
    from pyproj import Transformer
    tr = Transformer.from_crs(fire.crs, 4326, always_xy=True)
    lonB, latB = tr.transform(xyB[:, 0], xyB[:, 1]); lonA, latA = tr.transform(np.c_[g.geometry.x.values, g.geometry.y.values][sel][:, 0], np.c_[g.geometry.x.values, g.geometry.y.values][sel][:, 1])
    fits = json.load(open(os.path.join(REPO, "results", "a38", "baseline_fits.json")))
    bA = b1b2(fz, cfg, fd, np.c_[lonA, latA], fits); bB = b1b2(fz, cfg, fd, np.c_[lonB, latB], fits)
    own = float(yA.mean())

    def cands(yy, pp, bb, own_rate):
        c = dict(M5=pp, B0=np.full(len(yy), fits["B0"]["p"]), B2=bb["B2"], no_spread=np.full(len(yy), 0.005), climatology=np.full(len(yy), own_rate))
        if "B1" in bb:
            c["B1"] = bb["B1"]
        return {k: dict(bits=bits(yy, v), auc=auc(yy, v), sum_p=float(np.sum(v))) for k, v in c.items()}

    mid = (pA >= 0.2) & (pA <= 0.8)
    res["houses"] = dict(record=note, population_B=popBnote, n_records=int(len(g)), records_in_box=int(inbox.sum()),
                         no_footprint_15m=dict(n=int((~joined[inbox]).sum()), share=float((~joined[inbox]).mean()), rule="p = 0.7121 x share of seeds reaching the record's 30 m cell"),
                         A=dict(n=int(len(yA)), destroyed=int(yA.sum()), scores=cands(yA, pA, bA, own),
                                joined_only=dict(n=int(jA.sum()), destroyed=int(yA[jA].sum()), M5_bits=bits(yA[jA], pA[jA]), M5_auc=auc(yA[jA], pA[jA]))),
                         B=dict(n=int(len(yB)), destroyed=int(yB.sum()), scores=cands(yB, pB, bB, float(yB.mean()))),
                         count=dict(modelled=float(pA.sum()), observed=int(yA.sum()), ratio=float(pA.sum() / max(yA.sum(), 1))),
                         g5_bin=dict(n=int(mid.sum()), observed=float(yA[mid].mean()) if mid.any() else None, mean_p=float(pA[mid].mean()) if mid.any() else None,
                                     destroyed=int(yA[mid].sum()), sum_p=float(pA[mid].sum())))
    return res


if __name__ == "__main__":
    data, runs_root, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
    for fz in (sys.argv[4:] or list(FIRES)):
        p = os.path.join(out, f"{fz}.json")
        if os.path.exists(p):
            log(fz, "already scored, kept"); continue
        log(fz, "scoring")
        r = score(fz, data, runs_root)
        json.dump(r, open(p + ".tmp", "w"), indent=1, default=float); os.replace(p + ".tmp", p)
        log(fz, "done", json.dumps(dict(g3=r["g3_outline"] and {k: r["g3_outline"][k] for k in ("source", "hours", "jaccard", "area_ratio")},
                                         houses=r["houses"] if isinstance(r["houses"], str) else dict(n=r["houses"]["A"]["n"], count=r["houses"]["count"])), default=float))
    log("ALL_DONE")
