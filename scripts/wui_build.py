"""Build the Almeda town (WUI) fuel map: WUI_FUEL_MAP.md section 7 steps 2-4. Rules and choices: firesim/wui_map.py (header).

python scripts/wui_build.py <data_root> <runs_root> <step> [workers]      steps, in order:
  naip     July 2020 NAIP -> 10 m mean NDVI, share below the bare cut; mean NDVI inside each building footprint
  green    Sentinel-2 (3 dates) -> median NDVI and NDMI, green flag with A47's peak NDVI
  lidar    2009 Medford lidar (NOAA EPT 1171), streamed in 900 m blocks -> 10 m measures only; no point is stored. Env 'lidar'
  classes  class, FBFM40 (10 m and 30 m), flags, canopy; per-class area table
  map      one PNG

Build only: no fire run, no score. Area = section 4.1 town mask inside box.json bbox_with_margin, which is where the NAIP is.
That box was drawn 10 km around the fire, so the map's OUTER EDGE comes from the fire's extent; no cell value does.
Inputs: data/almeda_2020/wui (MANIFEST.json). Rasters go to data/almeda_2020/wui/build; small outputs to results/wui/.
Provenance: written fresh for FireSim, 12 Dec 2026; no third-party code, model or weights.
"""
import glob, json, os, sys, time
import numpy as np

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
import firesim.wui_map as W  # noqa: E402

FZ = "almeda_2020"; FIRE_DAY = "2020-09-08"; DATES = ("2020-07-16", "2020-08-10", "2020-08-30")
EPT = "https://noaa-nos-coastal-lidar-pds.s3.amazonaws.com/entwine/geoid18/1171/ept.json"
BLK, PAD = 90, 2                                        # 10 m cells
log = lambda *a: print(time.strftime("%H:%M:%SZ", time.gmtime()), *a, flush=True)


class Area:
    """The map window: the 30 m grid cells around the domain. inside = domain, by cell centre, on the 30 m grid."""
    def __init__(self, data):
        import a47_green, geopandas as gpd, shapely
        from rasterio import features
        from rasterio.transform import from_origin
        self.d = os.path.join(data, FZ); self.w = os.path.join(self.d, "wui"); self.b = os.path.join(self.w, "build"); os.makedirs(self.b, exist_ok=True)
        g = a47_green.grid(FZ, data); a = g["aff"]; self.crs = "EPSG:5070"
        bx = json.load(open(os.path.join(self.d, "box.json")))["bbox_with_margin"]
        near = gpd.GeoSeries([shapely.box(bx["west"], bx["south"], bx["east"], bx["north"])], crs=4326).to_crs(5070)[0]
        self.geom = gpd.read_file(os.path.join(self.w, "town_mask.geojson")).to_crs(5070).geometry[0].intersection(near)
        full = features.rasterize([self.geom], out_shape=g["fuel"].shape, transform=a, dtype="uint8").astype(bool)
        r, c = np.where(full); self.r0, self.r1, self.c0, self.c1 = r.min(), r.max() + 1, c.min(), c.max() + 1
        self.win = (slice(self.r0, self.r1), slice(self.c0, self.c1)); self.in30 = full[self.win]; self.ny, self.nx = self.in30.shape
        self.x0 = a.c + 30 * self.c0; self.y1 = a.f - 30 * self.r0; self.full_shape = full.shape
        self.t30 = from_origin(self.x0, self.y1, 30, 30); self.t10 = from_origin(self.x0, self.y1, 10, 10)
        self.in10 = W.up(self.in30); self.shape10 = self.in10.shape; self.landfire = g["fuel"][self.win].astype(np.int16)
        self.left, self.top = a.c, a.f

    def same_grid(self, path):                          # NLCD and CDL clips sit on the same 30 m grid
        import rasterio
        with rasterio.open(path) as s:
            assert s.shape == self.full_shape and abs(s.transform.c - self.left) < 0.01 and abs(s.transform.f - self.top) < 0.01, path
            return s.read(1)[self.win]

    def warp(self, src, tr, crs, how, nodata=np.nan):
        from rasterio.warp import reproject, Resampling
        out = np.full(self.shape10, np.nan, np.float32)
        reproject(src.astype(np.float32), out, src_transform=tr, src_crs=crs, src_nodata=nodata, dst_transform=self.t10, dst_crs=self.crs,
                  dst_nodata=np.nan, resampling=getattr(Resampling, how), num_threads=3)
        return out

    def save(self, name, **k): np.savez_compressed(os.path.join(self.b, name + ".npz"), **k)
    def load(self, name): return dict(np.load(os.path.join(self.b, name + ".npz")))

    def tif(self, name, a, nodata=None, t=None):
        import rasterio
        p = os.path.join(self.b, name + ".tif")
        with rasterio.open(p, "w", driver="GTiff", height=a.shape[0], width=a.shape[1], count=1, dtype=a.dtype, crs=self.crs, transform=t or self.t10,
                           compress="deflate", tiled=True, nodata=nodata) as o: o.write(a, 1)

    def footprints(self):
        import pyogrio
        b = self.geom.bounds
        g = pyogrio.read_dataframe(os.path.join(self.d, "buildings_usast", "usa_structures.gpkg"), bbox=b, columns=["IMAGE_DATE"])
        g["pre"] = (g["IMAGE_DATE"].astype(str).str[:10] < FIRE_DAY) & g["IMAGE_DATE"].notna(); return g.reset_index(drop=True)


def step_naip(A):
    import rasterio
    from rasterio import features
    fs = sorted(glob.glob(os.path.join(A.w, "naip", "*.tif"))); fp = A.footprints()
    g26 = fp.to_crs(26910); bb = g26.bounds.values; s0 = np.zeros(A.shape10, np.float64); n0 = np.zeros(A.shape10, np.uint8)
    fs_ = np.zeros(len(fp)); fn = np.zeros(len(fp))

    def ndvi(p):
        with rasterio.open(p) as d: r, n, tr, crs, b = d.read(1).astype(np.float32), d.read(4).astype(np.float32), d.transform, d.crs, d.bounds
        v = np.where(r + n > 0, (n - r) / np.maximum(n + r, 1), np.nan).astype(np.float32); return v, tr, crs, b
    for i, p in enumerate(fs):
        v, tr, crs, b = ndvi(p); assert crs.to_epsg() == 26910, p
        a = A.warp(v, tr, crs, "average"); ok = np.isfinite(a); s0[ok] += a[ok]; n0[ok] += 1
        hit = np.where((bb[:, 0] < b.right) & (bb[:, 2] > b.left) & (bb[:, 1] < b.top) & (bb[:, 3] > b.bottom))[0]
        if len(hit):
            lab = features.rasterize(zip(g26.geometry.values[hit], hit + 1), out_shape=v.shape, transform=tr, dtype="int32"); m = (lab > 0) & np.isfinite(v)
            fs_ += np.bincount(lab[m] - 1, weights=v[m], minlength=len(fp)); fn += np.bincount(lab[m] - 1, minlength=len(fp))
        log(f"naip pass 1, {i + 1} of {len(fs)}")
    nd = np.where(n0 > 0, s0 / np.maximum(n0, 1), np.nan).astype(np.float32)
    imp = W.up(A.same_grid(os.path.join(A.w, "nlcd", "annual_nlcd_fctimp_2019_clip.tif"))); lc = W.up(A.same_grid(os.path.join(A.w, "nlcd", "annual_nlcd_lndcov_2019_clip.tif")))
    ok = np.isfinite(nd) & A.in10; m1 = float(np.median(nd[ok & (imp >= W.BARE_IMP) & (imp <= 100)])); m2 = float(np.median(nd[ok & (lc == 71)])); cut = 0.5 * (m1 + m2)
    log(f"bare cut {cut:.3f} = midway between paved {m1:.3f} and grassland {m2:.3f}")
    s0[:] = 0; n0[:] = 0
    for i, p in enumerate(fs):
        v, tr, crs, _ = ndvi(p); a = A.warp(np.where(np.isfinite(v), v < cut, np.nan), tr, crs, "average"); ok = np.isfinite(a); s0[ok] += a[ok]; n0[ok] += 1
        log(f"naip pass 2, {i + 1} of {len(fs)}")
    A.save("naip", ndvi=nd, bare=np.where(n0 > 0, s0 / np.maximum(n0, 1), np.nan).astype(np.float32), cut=cut, paved_median=m1, grass_median=m2,
           foot_ndvi=np.where(fn > 0, fs_ / np.maximum(fn, 1), np.nan))
    log(f"domain cells with NAIP: {np.isfinite(nd)[A.in10].mean():.4f}")


def step_green(A, runs):
    import rasterio
    V, M = [], []
    for day in DATES:
        sv = np.zeros(A.shape10); sm = np.zeros(A.shape10); n = np.zeros(A.shape10)
        for red in sorted(glob.glob(os.path.join(A.w, "s2", f"s2l2a_{day}_*_red.tif"))):
            B = {}
            for k in ("red", "nir", "swir16", "scl"):
                with rasterio.open(red.replace("_red.", f"_{k}.")) as d: B[k] = A.warp(d.read(1), d.transform, d.crs, "nearest" if k == "scl" else "bilinear", 0)
            ok = np.isin(B["scl"], (4, 5, 6, 7)) & (B["red"] + B["nir"] > 0) & np.isfinite(B["swir16"])      # SCL vegetation, bare, water, unclassified
            with np.errstate(invalid="ignore", divide="ignore"):
                v = (B["nir"] - B["red"]) / (B["nir"] + B["red"]); w = (B["nir"] - B["swir16"]) / (B["nir"] + B["swir16"])
            sv[ok] += v[ok]; sm[ok] += w[ok]; n[ok] += 1
        with np.errstate(invalid="ignore"): V.append(np.where(n > 0, sv / n, np.nan)); M.append(np.where(n > 0, sm / n, np.nan))
        log(day, f"clear share of the map area {(n > 0)[A.in10].mean():.4f}")
    import warnings
    with warnings.catch_warnings(): warnings.simplefilter("ignore"); v = np.nanmedian(V, 0).astype(np.float32); w = np.nanmedian(M, 0).astype(np.float32)
    z = np.load(os.path.join(runs, "a47_green", FZ + ".npz")); assert z["peak_ndvi"].shape == A.full_shape; peak = W.up(z["peak_ndvi"][A.win])
    g, cur = W.green_flag(v, w, peak); share = {c: float(W.green_flag(v, w, peak, c)[0][A.in10].mean()) for c in (0.35, 0.40, 0.45)}
    A.save("green", ndvi=v, ndmi=w, green=g, curing=cur.astype(np.float32)); log("green share of the map area at NDVI cut", {k: round(s, 3) for k, s in share.items()})
    json.dump(share, open(os.path.join(A.b, "green_share.json"), "w"))


_S = {}


def _init(data):
    import tempfile
    d = tempfile.mkdtemp(prefix=f"wui_{os.getpid()}_"); os.environ["TMPDIR"] = d; tempfile.tempdir = d
    A = Area(data); fp = A.footprints(); z = A.load("naip"); _S.update(A=A, fp=fp, bb=fp.bounds.values, pre=fp["pre"].values, bare=z["foot_ndvi"] <= float(z["cut"]))


def _block(job):
    import pdal
    from pyproj import Transformer
    from rasterio import features
    from rasterio.transform import from_origin
    br, bc = job; A = _S["A"]; out = os.path.join(A.b, "lidar", f"b{br:03d}_{bc:03d}.npz")
    if os.path.exists(out): return job, -1
    n10 = BLK + 2 * PAD; x0 = A.x0 + (bc * BLK - PAD) * 10.0; y1 = A.y1 - (br * BLK - PAD) * 10.0; S = n10 * 10.0
    t = Transformer.from_crs(5070, 26910, always_xy=True)
    P = [t.transform(a, b) for a, b in ((x0 - 2, y1 + 2), (x0 + S + 2, y1 + 2), (x0 + S + 2, y1 - S - 2), (x0 - 2, y1 - S - 2), (x0 - 2, y1 + 2))]
    poly = "POLYGON((" + ",".join(f"{a:.2f} {b:.2f}" for a, b in P) + "))"; err = None
    for k in range(4):
        try:
            p = pdal.Pipeline(json.dumps([dict(type="readers.ept", filename=EPT, polygon=poly, threads=2)])); p.execute(); a = p.arrays[0] if p.arrays else np.zeros(0, [("X", "f8"), ("Y", "f8"), ("Z", "f8"), ("Classification", "u1"), ("ReturnNumber", "u1"), ("NumberOfReturns", "u1")]); break   # no array = no point there: past the survey edge
        except Exception as e:
            err = e; time.sleep(5 * (k + 1))
    else:
        raise RuntimeError(f"block {job}: {str(err)[:200]}")
    x, y = t.transform(a["X"], a["Y"], direction="INVERSE") if len(a) else (np.zeros(0), np.zeros(0))
    bb = _S["bb"]; hit = np.where((bb[:, 0] < x0 + S) & (bb[:, 2] > x0) & (bb[:, 1] < y1) & (bb[:, 3] > y1 - S))[0]; used = [0, 0]

    def pick(roof):                                     # choice 3: which footprints stood in July 2020
        if not len(hit): return np.zeros(roof.shape, bool)
        lab = features.rasterize(zip(_S["fp"].geometry.values[hit], range(1, len(hit) + 1)), out_shape=roof.shape, transform=from_origin(x0, y1, 1, 1), dtype="int32")
        n = np.bincount(lab.ravel(), minlength=len(hit) + 1)[1:]; s = np.bincount(lab[roof], minlength=len(hit) + 1)[1:] / np.maximum(n, 1)
        keep = _S["pre"][hit] | (s >= 0.30) | _S["bare"][hit]; used[:] = [int(keep.sum()), int((~keep).sum())]; return np.r_[False, keep][lab]
    L, _ = W.lidar_cells(x, y, a["Z"], a["Classification"], a["ReturnNumber"], a["NumberOfReturns"], x0, y1, n10, pick, PAD)
    np.savez_compressed(out[:-4] + ".tmp.npz", used=used, points=len(a), **L); os.replace(out[:-4] + ".tmp.npz", out)
    return job, len(a)


def step_lidar(A, data, workers):
    import multiprocessing as mp
    from concurrent.futures import ProcessPoolExecutor, as_completed
    os.makedirs(os.path.join(A.b, "lidar"), exist_ok=True); ny, nx = A.shape10
    jobs = [(r, c) for r in range(-(-ny // BLK)) for c in range(-(-nx // BLK)) if A.in10[r * BLK:(r + 1) * BLK, c * BLK:(c + 1) * BLK].any()]
    t0 = time.time(); m = fresh = pts = 0; bad = []
    with ProcessPoolExecutor(workers, mp_context=mp.get_context("spawn"), initializer=_init, initargs=(data,)) as P:
        fut = {P.submit(_block, j): j for j in jobs}
        for f in as_completed(fut):
            m += 1
            try: _, n = f.result()
            except Exception as e: bad.append(fut[f]); log("FAILED", fut[f], str(e)[:160]); continue
            if n >= 0: fresh += 1; pts += n
            if m % 10 == 0 or m == len(jobs):
                el = time.time() - t0; log(f"lidar block {m} of {len(jobs)}, {pts / 1e6:.0f} M points, {el / 60:.0f} min, about {el / max(fresh, 1) * (len(jobs) - m) / 60:.0f} min left")
    if bad: raise SystemExit(f"{len(bad)} blocks failed; run the step again (finished blocks are kept): {bad[:10]}")
    G = {}; used = np.zeros(2, int); total = 0
    for r, c in jobs:
        z = np.load(os.path.join(A.b, "lidar", f"b{r:03d}_{c:03d}.npz")); used += z["used"]; total += int(z["points"])
        for k in z.files:
            if k in ("used", "points"): continue
            if k not in G: G[k] = np.full(A.shape10, 0 if z[k].dtype.kind == "i" else np.nan, z[k].dtype)
            rs = slice(r * BLK, min((r + 1) * BLK, ny)); cs = slice(c * BLK, min((c + 1) * BLK, nx)); G[k][rs, cs] = z[k][:rs.stop - rs.start, :cs.stop - cs.start]
    A.save("lidar", points=total, foot_used=used[0], foot_dropped=used[1], **G)
    log(f"lidar done: {total / 1e9:.2f} G points; footprints used {used[0]}, dropped {used[1]}; map area with returns {(G['n_first'] > 0)[A.in10].mean():.4f}")


def road_share(A):
    """Amendment 4, H2: share of each 10 m cell under a TIGER/Line road of W.ROAD_W's width, on 2 m pixels."""
    import geopandas as gpd
    from rasterio import features
    from rasterio.transform import from_origin
    g = gpd.read_file("zip://" + glob.glob(os.path.join(A.w, "tiger", "tl_*_roads.zip"))[0]).to_crs(5070); g = g[g["MTFCC"].isin(list(W.ROAD_W))]; g = g[g.intersects(A.geom.buffer(100))]
    s = features.rasterize(g.geometry.buffer(g["MTFCC"].map(W.ROAD_W).values / 2, cap_style="flat").values, out_shape=(A.shape10[0] * 5, A.shape10[1] * 5), transform=from_origin(A.x0, A.y1, 2, 2), dtype="uint8")
    return W.block_mean(s, 5).astype(np.float64), {k: round(float(v) / 1000, 1) for k, v in g.clip(A.geom).length.groupby(g["MTFCC"]).sum().items()}


def table(cls, m):
    n = int(m.sum()); return {W.NAMES[k]: dict(km2=round(float((cls[m] == k).sum()) * 1e-4, 2), share=round(float((cls[m] == k).sum()) / max(n, 1), 4)) for k in W.NAMES}


def step_classes(A):
    import csv, geopandas as gpd, rasterio
    from rasterio import features
    from scipy import ndimage
    N, G, L = A.load("naip"), A.load("green"), A.load("lidar"); nl = os.path.join(A.w, "nlcd")
    imp = A.same_grid(os.path.join(nl, "annual_nlcd_fctimp_2019_clip.tif")); imp = np.where(imp <= 100, imp, 0) / 100.0; lc = A.same_grid(os.path.join(nl, "annual_nlcd_lndcov_2019_clip.tif"))
    roof = np.nan_to_num(L["roof"]).astype(np.float64); paved3 = W.share_paved(imp, roof, np.nan_to_num(N["bare"]).astype(np.float64))      # paved3 = before amendment 4
    road, road_km = road_share(A); paved = W.place_paved(imp, roof, N["ndvi"], road)
    n = gpd.read_file(os.path.join(A.d, "nhd", "nhd_flowline.geojson"), bbox=tuple(gpd.GeoSeries([A.geom.buffer(1000)], crs=5070).to_crs(4326).total_bounds)).to_crs(5070)
    n = n[n["gnis_name"].notna() & n["ftype"].isin([460, 558])]

    def dist(g): return ndimage.distance_transform_edt(~features.rasterize(g.geometry.values, out_shape=A.shape10, transform=A.t10, all_touched=True, dtype="uint8").astype(bool)) * 10.0
    ds = dist(n); db = dist(n[n["gnis_name"] == "Bear Creek"])
    with rasterio.open(os.path.join(A.d, "tcc", "science_tcc_2019_clip.tif")) as s: t = s.read(1).astype(np.float32); tcc = A.warp(np.where(t <= 100, t, np.nan), s.transform, s.crs, "nearest")
    m = dict(roof=roof, paved=paved3, water=W.up((lc == 11).astype(float)), cc4=L["cc4"], shrub=L["shrub"], shrub_top=L["shrub_top"], herb=L["herb"], h95=L["h95"], n_first=L["n_first"],
             green=G["green"], ndvi=G["ndvi"], ndmi=G["ndmi"], crop=W.up(A.same_grid(os.path.join(A.w, "cdl", "cdl_2020_clip.tif"))), d_stream=ds, tcc=np.nan_to_num(tcc) / 100.0,
             naip_ndvi=N["ndvi"], naip_bare=N["bare"], bare_cut=float(N["cut"]), landfire=W.up(A.landfire))
    c = A.footprints().geometry.centroid; pt = np.ones(A.shape10, bool); r_ = ((A.y1 - c.y.values) // 10).astype(int); c_ = ((c.x.values - A.x0) // 10).astype(int)
    ok = (r_ >= 0) & (r_ < pt.shape[0]) & (c_ >= 0) & (c_ < pt.shape[1]); pt[r_[ok], c_[ok]] = False
    near = ndimage.distance_transform_edt(pt) * 10.0 <= 100.0; dev = W.developed(W.up(lc), near); dev1 = W.up(np.isin(lc, (21, 22, 23, 24))) | near      # dev1 = amendment 1
    s_cls, s_fb, s_fl, _, _ = W.classify(m, ()); a_cls, a_fb, a_fl, _, _ = W.classify(dict(m, developed=dev1), ()); m["developed"] = dev                              # s_ = the spec as first written
    step3 = {k: W.classify(m, a)[:3] for k, a in (("amendment_2", ()), ("R1 alone", ("R1",)), ("R2 alone", ("R2",)), ("R3 alone", ("R3",)), ("R1-R3", ("R1", "R2", "R3")), ("WOODY fuel alone", ("WOODY",)), ("R1-R3 and WOODY", ("R1", "R2", "R3", "WOODY")))}
    A3 = ("R1", "R2", "R3", "WOODY"); m4 = dict(m, paved=paved); step4 = {k: W.classify(q_, a)[:3] for k, q_, a in (("before", m, A3), ("H1 alone", m, A3 + ("H1",)), ("H2 alone", m4, A3), ("H1 and H2", m4, A3 + ("H1",)))}
    m = m4; cls, fb, flags, vf, veg = W.classify(m); out = ~A.in10
    cls[out] = 0; fb[out] = 0; flags[out] = 0; f30 = W.to30(fb, A.in10, A.landfire)
    A.tif("wui_class_10m", cls, 0); A.tif("wui_fbfm40_10m", fb, 0); A.tif("wui_flags_10m", flags); A.tif("wui_fbfm40_30m", f30, None, A.t30)
    for k in ("cc4", "h95", "cbh"): A.tif("wui_" + {"cc4": "cc", "h95": "ch", "cbh": "cbh"}[k] + "_10m", np.where(out, np.nan, L[k]).astype(np.float32), np.nan)
    A.tif("wui_veg_frac_10m", vf)
    i, creek = A.in10, A.in10 & (db <= 50.0); fl = lambda b, w=i: round(float(((flags[w] & b) > 0).mean()), 4); lf10 = m["landfire"]
    codes = sorted(set(np.unique(A.landfire[A.in30]).tolist()) | set(np.unique(f30[A.in30]).tolist())); km = lambda a, c: round(float((a == c).sum()) * 9e-4, 2)
    burn = lambda a: round(float((a >= 101).mean()), 4)
    q = lambda w: round(float((w & i).sum()) * 1e-4, 2); moved = cls == W.FOREST
    trio = lambda f: dict(as_written=q(f(s_cls, s_fl)), amendment_1=q(f(a_cls, a_fl)), amendment_2=q(f(*step3["amendment_2"][::2])), amended=q(f(cls, flags)))
    amend = dict(rule="green-tree rule on developed land only; amendment 2: NLCD 21 counts as developed only within 100 m of a FEMA building (12 Dec 2026, before any scoring)",
                 developed_km2=dict(amendment_1=q(dev1), amended=q(dev)), fuel_code_changed_by_amendment_2_km2=q(a_fb != step3["amendment_2"][1]),
                 trees_over_lawn_km2=trio(lambda a, f_: a == W.S4), green_trees_km2=trio(lambda a, f_: (a == W.S4) & (f_ & W.GREEN > 0)), green_trees_over_100m_from_a_building_km2=trio(lambda a, f_: (a == W.S4) & (f_ & W.GREEN > 0) & ~near),
                 all_green_km2=trio(lambda a, f_: f_ & W.GREEN > 0), forest_km2=dict(amendment_1=q(a_cls == W.FOREST), amended=q(moved)), forest_with_landfire_timber_km2=q(moved & (lf10 >= 161) & (lf10 <= 189)),
                 forest_where_landfire_has_no_timber_km2=q(moved & ((lf10 < 161) | (lf10 > 189))), trees_over_shrubs_not_developed_km2=q((cls == W.S3) & ~dev), fuel_code_changed_km2=q(s_fb != fb))
    c2, f2, g2 = step3["amendment_2"]; am3 = {}
    for k in ("R1 alone", "R2 alone", "R3 alone", "R1-R3", "WOODY fuel alone", "R1-R3 and WOODY"):
        c3, f3, g3 = step3[k]; mv = (c3 != c2) & i; pr, nn = np.unique(c2[mv].astype(int) * 100 + c3[mv], return_counts=True); gc = (g3 & W.GREEN) != (g2 & W.GREEN)
        am3[k] = dict(class_changed_km2=q(mv), fuel_code_changed_km2=q(f3 != f2), green_changed_km2=q(gc), any_change_km2=q(mv | (f3 != f2) | gc), any_change_share=round(float(((mv | (f3 != f2) | gc) & i).sum() / i.sum()), 4),
                      class_moves_km2={f"{W.NAMES[int(p) // 100]} -> {W.NAMES[int(p) % 100]}": round(int(n) * 1e-4, 2) for p, n in sorted(zip(pr, nn), key=lambda t: -t[1])[:12]})
    c2, f2, g2 = step4["before"]; hard = lambda a: np.isin(a, (W.ROOF, W.PAVED)); built = np.isin(W.up(lc), (22, 23, 24)); am4 = {}; b30 = W.to30(np.where(A.in10, f2, 0), A.in10, A.landfire)
    for k in ("H1 alone", "H2 alone", "H1 and H2"):
        c3, f3, g3 = step4[k]; mv = (c3 != c2) & i; pr, nn = np.unique(c2[mv].astype(int) * 100 + c3[mv], return_counts=True); anyc = mv | (f3 != f2) | ((g3 & W.GREEN) != (g2 & W.GREEN))
        am4[k] = dict(class_changed_km2=q(mv), fuel_code_changed_km2=q(f3 != f2), any_change_km2=q(anyc), any_change_share=round(float((anyc & i).sum() / i.sum()), 4),
                      **{f"{n}_{w}_km2": q(x & y) for w, y in (("built_up", built), ("elsewhere", ~built)) for n, x in (("plant_to_hard", ~hard(c2) & hard(c3)), ("hard_to_plant", hard(c2) & ~hard(c3)))},
                      class_moves_km2={f"{W.NAMES[int(p) // 100]} -> {W.NAMES[int(p) % 100]}": round(int(n) * 1e-4, 2) for p, n in sorted(zip(pr, nn), key=lambda t: -t[1])[:14]})
    ar = lambda a: round(float(a[i].sum()) * 1e-4, 2)
    am4["inputs"] = dict(road_km=road_km, road_km2=ar(np.minimum(road, 1 - roof)), paved_before_km2=ar(paved3), paved_now_km2=ar(paved), above_nlcd_because_of_roads_km2=ar(paved - paved3), built_up_km2=q(built), built_up_plant_before_km2=q(built & ~hard(c2) & (c2 != W.WATER)),
                        built_up_plant_now_km2=q(built & ~hard(cls) & (cls != W.WATER)), fbfm40_30m_changed_km2=round(float((f30 != b30)[A.in30].sum()) * 9e-4, 2))
    res = dict(fire=FZ, amendment=amend, amendment_3=am3, amendment_4=am4, map_area_km2=round(float(i.sum()) * 1e-4, 1), grid=dict(crs=A.crs, x0=A.x0, y1=A.y1, rows10=A.shape10[0], cols10=A.shape10[1], row0_in_fire_grid=int(A.r0), col0_in_fire_grid=int(A.c0)),
               classes_whole_area=table(cls, i), classes_within_50m_of_bear_creek=table(cls, creek),
               flags_share=dict(mixed=fl(W.MIXED), green=fl(W.GREEN), no_lidar=fl(W.NO_LIDAR), lidar_stale=fl(W.LIDAR_STALE)), green_share_by_ndvi_cut=json.load(open(os.path.join(A.b, "green_share.json"))),
               fbfm40_30m_km2={str(c): dict(landfire=km(A.landfire[A.in30], c), ours=km(f30[A.in30], c)) for c in codes},
               burnable_share=dict(landfire=burn(lf10[i]), ours_10m=burn(fb[i]), ours_30m=burn(f30[A.in30]), bear_creek_50m=dict(landfire=burn(lf10[creek]), ours_10m=burn(fb[creek]), ours_30m=burn(W.up(f30)[creek]))),
               thicket_green_wet_share=round(float(((flags[(cls == W.S2)] & W.GREEN) > 0).mean()), 4), lidar_points=int(L["points"]), footprints=dict(used=int(L["foot_used"]), dropped_not_in_2020=int(L["foot_dropped"])),
               roof_km2=dict(all=round(float(roof[i].sum()) * 1e-4, 2), seen_by_2009_lidar=round(float(np.nan_to_num(L["roof_lidar"])[i].sum()) * 1e-4, 2)),
               naip_bare_cut=round(float(N["cut"]), 4), naip_paved_median=round(float(N["paved_median"]), 4), naip_grass_median=round(float(N["grass_median"]), 4))
    o = os.path.join(REPO, "results", "wui"); os.makedirs(o, exist_ok=True); json.dump(res, open(os.path.join(o, "almeda_2020_stats.json"), "w"), indent=1)
    with open(os.path.join(o, "almeda_2020_class_table.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["class", "km2", "share", "share_within_50m_of_bear_creek", "km2_rules_as_first_written", "km2_without_lidar", "km2_green_no_ember_catch", "km2_green_rules_as_first_written"])
        inv = {v: k for k, v in W.NAMES.items()}; kk = [inv[n] for n in res["classes_whole_area"]]; kk += [k for k in W.NAMES if k not in kk and ((s_cls == k) & i).any()]
        for k in kk:
            n = W.NAMES[k]; c_ = cls == k; z = dict(km2=0.0, share=0.0)
            w.writerow([n, res["classes_whole_area"].get(n, z)["km2"], res["classes_whole_area"].get(n, z)["share"], res["classes_within_50m_of_bear_creek"].get(n, z)["share"], q(s_cls == k),
                        q(c_ & (flags & W.NO_LIDAR > 0)), q(c_ & (flags & W.GREEN > 0)), q((s_cls == k) & (s_fl & W.GREEN > 0))])
        t_ = np.ones_like(i); w.writerow(["TOTAL", q(t_), 1.0, "", q(t_), q(flags & W.NO_LIDAR > 0), q(flags & W.GREEN > 0), q(s_fl & W.GREEN > 0)])
    print(json.dumps(res, indent=1))


def step_map(A):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt, rasterio
    from matplotlib.colors import ListedColormap
    from matplotlib.patches import Patch, Rectangle
    from pyproj import Transformer
    with rasterio.open(os.path.join(A.b, "wui_class_10m.tif")) as d: c = d.read(1)
    col = {0: "#ffffff", W.ROOF: "#3a3a3a", W.PAVED: "#a6a6a6", W.WATER: "#2f7ed8", W.T1: "#b7e4a0", W.T2: "#f3e3a1", W.T3: "#e0b040", W.S1: "#b58ad6", W.S2: "#d62728", W.S3: "#7a3b1d",
           W.S4: "#2f7d32", W.A1: "#f29ac0", W.A2: "#8fd3c8", W.YARD: "#d8d2c0", W.KEPT: "#c3cbe3", W.FOREST: "#9db89a"}
    cm = ListedColormap([col[k] for k in range(16)]); S = json.load(open(os.path.join(REPO, "results", "wui", "almeda_2020_stats.json"))); T = S["classes_whole_area"]
    ext = [0, c.shape[1] / 100, 0, c.shape[0] / 100]; tr = Transformer.from_crs(4326, 5070, always_xy=True)
    km = lambda lo, la: (lambda p: ((p[0] - A.x0) / 1000, ext[3] - (A.y1 - p[1]) / 1000))(tr.transform(lo, la)); towns = dict(Medford=(-122.8756, 42.3265), Phoenix=(-122.8181, 42.2754), Talent=(-122.7887, 42.2457), Ashland=(-122.7095, 42.1946))
    fig = plt.figure(figsize=(17, 12.6), dpi=130); a1 = fig.add_axes([0.03, 0.24, 0.46, 0.68]); a2 = fig.add_axes([0.52, 0.24, 0.46, 0.68])
    a1.imshow(c, extent=ext, cmap=cm, vmin=-0.5, vmax=15.5, interpolation="nearest"); a2.imshow(c, extent=ext, cmap=cm, vmin=-0.5, vmax=15.5, interpolation="nearest")
    cx, cy = km(-122.797, 42.256); h = 2.6; a2.set_xlim(cx - h, cx + h); a2.set_ylim(cy - h * 1.07, cy + h * 1.07); a1.add_patch(Rectangle((cx - h, cy - h * 1.07), 2 * h, 2.14 * h, fill=False, ec="k", lw=1.8))
    with rasterio.open(os.path.join(A.b, "wui_flags_10m.tif")) as d: nol = ((d.read(1) & W.NO_LIDAR) > 0) & (c > 0)
    b = 20; v = nol[:nol.shape[0] // b * b, :nol.shape[1] // b * b].reshape(nol.shape[0] // b, b, nol.shape[1] // b, b).mean((1, 3)) > 0.5      # 200 m blocks, so the hatch stays readable
    X = (np.arange(v.shape[1]) + 0.5) * b / 100; Y = ext[3] - (np.arange(v.shape[0]) + 0.5) * b / 100; plt.rcParams["hatch.linewidth"] = 0.6
    for a in (a1, a2): a.contourf(X, Y, v.astype(float), levels=[0.5, 1.5], colors="none", hatches=["////"])
    for a in (a1, a2):
        for n, (lo, la) in towns.items():
            x, y = km(lo, la)
            if a is a1 or (abs(x - cx) < h and abs(y - cy) < h): a.text(x, y, n, fontsize=13, weight="bold", ha="center", bbox=dict(fc="white", ec="none", alpha=0.8, pad=2))
        a.set_xlabel("km (grid east)"); a.set_ylabel("km (grid north)")
    a1.set_title(f"Whole map area, {S['map_area_km2']:.0f} km², 10 m cells (box = right panel)", fontsize=12); a2.set_title("Talent to Phoenix, Bear Creek corridor", fontsize=12)
    fig.suptitle("Almeda 2020: our own town fuel map, before the fire (EXPLORATORY, not yet checked against hand labels)", fontsize=16, weight="bold", y=0.965)
    fig.legend([Patch(fc=col[k], ec="#666") for k in W.NAMES] + [Patch(fc="white", ec="#333", hatch="////")], [f"{v}  {100 * T[v]['share']:.1f} %" for k, v in W.NAMES.items()] + [f"No 2009 lidar here  {100 * S['flags_share']['no_lidar']:.1f} %"], loc="lower center", bbox_to_anchor=(0.5, 0.1), ncol=5, fontsize=10, columnspacing=1.2, handlelength=1.6, frameon=False, title="Class and share of the map area", title_fontsize=12)
    fig.text(0.03, 0.015, "Sources: 2009 DOGAMI Medford lidar via NOAA Digital Coast (heights); USDA NAIP July 2020; contains modified Copernicus Sentinel data 2020 (greenness); USGS Landsat (peak NDVI); USGS Annual NLCD 2019;\n"
             "USDA CDL 2020; FEMA USA Structures; USGS NHD; USFS tree canopy 2019; LANDFIRE 2016 for forest, unknown cells and outside the map area (white).\n"
             "Gaps: the lidar is 11 years older than the fire. Most FEMA buildings were drawn after the fire, so homes built 2009-2020 and burned can be missing. Greenness cuts are provisional. No mobile-home, park or\n"
             "golf layer (share-alike licence). Pavement is 30 m NLCD placed by photo, plus US Census TIGER/Line 2020 roads. No burn perimeter or damage record set any cell; only the outer edge of the study box comes from the fire's extent.", fontsize=10, va="bottom")
    p = os.path.join(REPO, "results", "wui", "almeda_2020_wui_classes.png"); fig.savefig(p); log("wrote", p)


if __name__ == "__main__":
    data, runs, step = sys.argv[1:4]; A = Area(data); log(f"step {step}: map area {A.in30.sum() * 9e-4:.1f} km2, window {A.shape10} cells of 10 m")
    {"naip": lambda: step_naip(A), "green": lambda: step_green(A, runs), "lidar": lambda: step_lidar(A, data, int(sys.argv[4]) if len(sys.argv) > 4 else 4), "classes": lambda: step_classes(A), "map": lambda: step_map(A)}[step]()
