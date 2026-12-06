"""PROTOCOL-FIRE A47, real data step: pre-fire greenness on each fire's 30 m LANDFIRE grid (no fit to burn outcomes).

WSL conda env 'green' (pystac-client, odc-stac, planetary-computer, rasterio, geopandas, matplotlib):
python scripts/a47_green.py <data_root> <runs_root> [fire ...]          composites -> runs/a47_green/<fire>.npz
python scripts/a47_green.py <data_root> <runs_root> --maps [fire ...]   maps -> results/a47_green/*.png

Source: Landsat Collection 2 Level-2 surface reflectance (Landsat 8 and 9 OLI only; USGS, public domain) through the
Microsoft Planetary Computer STAC (collection landsat-c2-l2), each scene warped window by window onto the fire grid (no
scene downloaded whole). Not HLS: the Planetary Computer's HLS v2.0 collections (hls2-l30, hls2-s30) begin in 2020
(checked 5 Dec 2026: no Marshall item before 2020), and the full HLS archive at NASA LP DAAC needs an Earthdata login.
Landsat alone keeps one sensor family across the fire year and the five years before it, so the anomalies compare like
with like. Landsat 5 and 7 are left out (Landsat 7 scan-line gaps striped the first Marshall run); so Tubbs (2017)
has four prior years in its normal, 2013 to 2016.

Per year: the window is the 16 days before ignition (strictly before the ignition time), widened to 32 days when under
60 % of land cells have a clear look, and to 48 days when still under (OLI alone revisits every 8 to 16 days); the
width used is stored per year. Clear = QA_PIXEL fill, dilated cloud, cirrus, cloud, shadow, snow and water bits
all unset. Reflectance = DN x 2.75e-5 - 0.2.
Per scene NDVI = (NIR-Red)/(NIR+Red) and NDMI = (NIR-SWIR1)/(NIR+SWIR1) (assets red, nir08, swir16);
the composite is the per-cell median of clear scenes. Prior years: the same calendar window in each of the 5 years
before (same rule). Then
  rg        = (NDVI - min_prior)/(max_prior - min_prior)   (NaN where max - min < 0.05: no usable range)
  ndvi_anom = NDVI - median_prior;  ndmi_anom = NDMI - median_prior
  curing    = 1 - (NDVI - 0.2)/(peak - 0.2), clipped 0..1 (CWFIS form). peak = the cell's 95th percentile clear NDVI
              over the 5 years before ignition, all months (peak_ndvi); NaN where peak <= 0.3: never green, bare or paved.
label: 0 ok, 1 cloud gap (no clear look this year), 2 water (FBFM 98, outside LANDFIRE = open ocean, or water in half the looks), 3 snow (snow in
half the looks), 4 town (FBFM 91). Values are kept under every label; the label says how to read them.
"""
import datetime as dt, json, os, sys
import numpy as np

FIRES = {"camp_2018": "camp_2018", "east_troublesome_2020": "east_troublesome_2020", "marshall_2021": "marshall_2021",
         "tubbs_2017": "tubbs_2017", "almeda_2020": "blind/almeda_2020", "eaton_2025": "blind/eaton_2025",
         "palisades_2025": "blind/palisades_2025"}
# East Troublesome's run starts from the 21 Oct outline; the fire itself started on 14 Oct 2020 (InciWeb), so the
# window ends at the start of that day.
IGN_OVERRIDE = {"east_troublesome_2020": "2020-10-14T00:00:00Z"}
STAC = "https://planetarycomputer.microsoft.com/api/stac/v1"
BANDS = {"landsat-c2-l2": dict(red="red", nir="nir08", swir="swir16", qa="qa_pixel")}
# OLI only (Landsat 8 from April 2013, Landsat 9 from late 2021): Landsat 7's scan-line gaps (SLC-off) striped the
# first Marshall composites and Landsat 5/7 TM/ETM+ bands differ from OLI, so the normal and the fire year use one sensor.
OLI = ["landsat-8", "landsat-9"]
REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CREDIT = "Landsat Collection 2 Level-2 courtesy of the U.S. Geological Survey ({y}), via Microsoft Planetary Computer"


def grid(fz, data):
    """The fire's 30 m LANDFIRE window, as firesim.real.Fire builds it (box clipped to the FBFM40 raster)."""
    import rasterio
    from rasterio.windows import from_bounds
    from pyproj import Transformer
    c = json.load(open(os.path.join(REPO, "fires", FIRES[fz] + ".json")))
    d = os.path.join(data, c["folder"])
    with rasterio.open(os.path.join(d, c["landfire"]["fbfm40"])) as ds:
        tr = Transformer.from_crs("EPSG:4326", ds.crs, always_xy=True); b = c["box"]
        xs, ys = tr.transform([b[0], b[2], b[0], b[2]], [b[1], b[1], b[3], b[3]])
        L, B, R, T = (max(min(xs), ds.bounds.left), max(min(ys), ds.bounds.bottom), min(max(xs), ds.bounds.right), min(max(ys), ds.bounds.top))
        win = from_bounds(L, B, R, T, ds.transform).round_offsets().round_lengths()
        fuel = ds.read(1, window=win); aff = ds.window_transform(win); crs = ds.crs
    ign = dt.datetime.fromisoformat(IGN_OVERRIDE.get(fz, c["ignition_utc"]).replace("Z", "+00:00"))
    return dict(cfg=c, dir=d, fuel=fuel, aff=aff, crs=crs, ign=ign, box=b, lonlat=(c["ignition"]["lon"], c["ignition"]["lat"]))


def read_item(it, bd, g):
    """One Landsat scene warped onto the fire grid (bilinear reflectance, nearest QA), read window by window through
    GDAL's /vsicurl; None when it does not reach the grid or the read fails after GDAL's retries."""
    import rasterio
    from rasterio.vrt import WarpedVRT
    from rasterio.enums import Resampling
    from concurrent.futures import ThreadPoolExecutor
    ny, nx = g["fuel"].shape

    def one(key):
        rs = Resampling.nearest if key == bd["qa"] else Resampling.bilinear
        nd = 1 if key == bd["qa"] else 0                                      # QA 1 = fill bit; reflectance 0 = no data
        try:
            with rasterio.open(it.assets[key].href) as src, WarpedVRT(src, crs=g["crs"], transform=g["aff"], width=nx, height=ny,
                                                                         resampling=rs, nodata=nd, src_nodata=nd) as v:
                return v.read(1)
        except Exception as e:
            print("   read failed", it.id, key, repr(e)[:100], flush=True); return None
    with ThreadPoolExecutor(4) as P:
        f, r, n, w = P.map(one, [bd["qa"], bd["red"], bd["nir"], bd["swir"]])
    if any(a is None for a in (f, r, n, w)): return None
    f = f.astype(np.int32); bad = ((f & 1) == 1) | (r == 0) | (n == 0) | (w == 0)
    sc = lambda a: np.where(bad, np.nan, a.astype(np.float32) * 2.75e-5 - 0.2)
    return np.where(bad, 1, f), sc(r), sc(n), sc(w)


def composite(cat, g, end, days):
    """Median NDVI/NDMI of clear looks in [end - days, end) on the fire grid; also clear, snow and water counts."""
    import planetary_computer
    t0 = end - dt.timedelta(days=days)
    nd, nm, dates = [], [], []
    ny, nx = g["fuel"].shape; looks = np.zeros((ny, nx), np.int16); snow = np.zeros_like(looks); water = np.zeros_like(looks)
    for col, bd in BANDS.items():
        items = list(cat.search(collections=[col], bbox=g["box"], query={"platform": {"in": OLI}}, datetime=f"{t0:%Y-%m-%dT%H:%M:%SZ}/{end - dt.timedelta(seconds=1):%Y-%m-%dT%H:%M:%SZ}").items())
        items = [planetary_computer.sign(i) for i in items if i.datetime < end]
        if not items: continue
        days_ = {}
        for i in items: days_.setdefault(i.datetime.date(), []).append(i)          # one look per day: MGRS tiles of that day merged
        for day, its in sorted(days_.items()):
            fm = np.ones((ny, nx), np.int32); r = np.full((ny, nx), np.nan, np.float32); n = r.copy(); w = r.copy()
            for it in its:
                parts = read_item(it, bd, g)
                if parts is None: continue
                f2, r2, n2, w2 = parts; take = ((fm & 1) == 1) & ((f2 & 1) == 0)
                fm[take], r[take], n[take], w[take] = f2[take], r2[take], n2[take], w2[take]
            look = (fm & 1) == 0
            clear = look & ((fm & 0b10111110) == 0)                            # dilated cloud, cirrus, cloud, shadow, snow, water
            looks += look; snow += look & ((fm >> 5) & 1 == 1); water += look & ((fm >> 7) & 1 == 1)
            with np.errstate(all="ignore"):
                nd.append(np.where(clear, (n - r) / (n + r), np.nan).astype(np.float32)); nm.append(np.where(clear, (n - w) / (n + w), np.nan).astype(np.float32))
            if clear.any(): dates.append(f"{day.isoformat()} {'+'.join(sorted({i.properties.get('platform', '?').replace('landsat-', 'L') for i in its}))}")
    if nd:
        with np.errstate(all="ignore"):
            import warnings; warnings.simplefilter("ignore", RuntimeWarning)
            ndvi = np.nanmedian(np.stack(nd), 0); ndmi = np.nanmedian(np.stack(nm), 0); cc = np.isfinite(np.stack(nd)).sum(0).astype(np.int16)
    else:
        ndvi = ndmi = np.full((ny, nx), np.nan, np.float32); cc = np.zeros((ny, nx), np.int16)
    return ndvi, ndmi, cc, looks, snow, water, sorted(set(dates))


def year_composite(cat, g, end, land):
    out = composite(cat, g, end, 16); days = 16
    share = float((out[2][land] > 0).mean())
    for wide in (32, 48):                                                     # OLI alone revisits every 8-16 days
        if share >= 0.60: break
        out = composite(cat, g, end, wide); days = wide; share = float((out[2][land] > 0).mean())
    return out, days, share


def peak_ndvi(cat, g, ign, years=5, per_month=2):
    """CWFIS's NDVI_max: the greenest each cell has been in the years before the fire, from every month, not only the
    fire window (in a December or January window dormant grass never looks green). Per calendar month of the 5 years
    before ignition, the 2 least cloudy scene days (eo:cloud_cover < 40); peak = per-cell 95th percentile of clear NDVI
    over those looks (a percentile, so one bad look cannot set it)."""
    import planetary_computer
    bd = BANDS["landsat-c2-l2"]; ny, nx = g["fuel"].shape; vals = []; used = []
    start = ign.replace(year=ign.year - years)
    t0 = dt.datetime(start.year, start.month, 1, tzinfo=dt.timezone.utc)
    while t0 < ign:
        t1 = min(dt.datetime(t0.year + (t0.month == 12), t0.month % 12 + 1, 1, tzinfo=dt.timezone.utc), ign)
        items = [i for i in cat.search(collections=["landsat-c2-l2"], bbox=g["box"], query={"eo:cloud_cover": {"lt": 40}, "platform": {"in": OLI}},
                                       datetime=f"{t0:%Y-%m-%dT%H:%M:%SZ}/{t1 - dt.timedelta(seconds=1):%Y-%m-%dT%H:%M:%SZ}").items() if i.datetime < ign]
        byday = {}
        for i in items: byday.setdefault(i.datetime.date(), []).append(i)
        best = sorted(byday.items(), key=lambda kv: np.mean([i.properties.get("eo:cloud_cover", 100) for i in kv[1]]))[:per_month]
        for day, its in best:
            ndv = np.full((ny, nx), np.nan, np.float16)
            for it in its:
                parts = read_item(planetary_computer.sign(it), bd, g)
                if parts is None: continue
                f, r, n, _ = parts; clear = ((f & 0b10111111) == 0) & np.isnan(ndv)
                with np.errstate(all="ignore"): ndv[clear] = ((n - r) / (n + r))[clear]
            vals.append(ndv); used.append(day.isoformat())
        t0 = t1
    import warnings; warnings.simplefilter("ignore", RuntimeWarning)
    V = np.stack(vals).astype(np.float32)
    return np.nanpercentile(V, 95, axis=0), np.isfinite(V).sum(0).astype(np.int16), used


def run_fire(fz, data, runs):
    import pystac_client
    cat = pystac_client.Client.open(STAC)
    g = grid(fz, data); fuel = g["fuel"]; land = (fuel != 98) & (fuel > 0); ign = g["ign"]   # fuel < 0: outside LANDFIRE (open ocean off Palisades)
    t = dt.datetime.now()
    (ndvi, ndmi, cc, looks, snow, water, dates), days, share = year_composite(cat, g, ign, land)
    print(fz, ign.date(), "window", days, "d, clear share", round(share, 3), len(dates), "scene days", flush=True)
    prior = []
    for k in range(1, 6):
        e = ign.replace(year=ign.year - k)
        (pv, pm, pc, *_ , pd), pdays, psh = year_composite(cat, g, e, land)
        if not np.isfinite(pv).any(): print("  ", e.year, "no clear Landsat look", flush=True); continue
        prior.append(dict(year=e.year, ndvi=pv, ndmi=pm, days=pdays, share=psh, dates=pd))
        print("  ", e.year, "window", pdays, "d, clear share", round(psh, 3), len(pd), "scene days", flush=True)
    pk, pk_n, pk_days = peak_ndvi(cat, g, ign)
    print("   peak NDVI from", len(pk_days), "scene days", flush=True)
    import warnings; warnings.simplefilter("ignore", RuntimeWarning)
    PV = np.stack([p["ndvi"] for p in prior]); PM = np.stack([p["ndmi"] for p in prior])
    mn, mx, md, mdm = np.nanmin(PV, 0), np.nanmax(PV, 0), np.nanmedian(PV, 0), np.nanmedian(PM, 0)
    with np.errstate(all="ignore"):
        rg = np.where(mx - mn >= 0.05, (ndvi - mn) / (mx - mn), np.nan)
        curing = np.where(pk > 0.3, np.clip(1 - (ndvi - 0.2) / (pk - 0.2), 0, 1), np.nan)
    label = np.zeros(fuel.shape, np.uint8)
    label[cc == 0] = 1
    label[(fuel == 98) | (fuel < 0) | ((looks > 0) & (water * 2 >= looks))] = 2
    label[(looks > 0) & (snow * 2 >= looks) & (label != 2)] = 3
    label[fuel == 91] = 4
    out = os.path.join(runs, "a47_green"); os.makedirs(out, exist_ok=True)
    meta = dict(fire=fz, ignition_used=ign.isoformat(), window_days=days, clear_share_land=share, scene_dates=dates,
                prior=[{k: v for k, v in p.items() if k not in ("ndvi", "ndmi")} for p in prior], peak_scene_days=pk_days,
                label_share={n: float((label == i).mean()) for i, n in enumerate(["ok", "cloud_gap", "water", "snow", "town"])},
                crs=g["crs"].to_wkt(), transform=list(g["aff"])[:6], seconds=(dt.datetime.now() - t).seconds, source="Landsat Collection 2 Level-2 (USGS) via Planetary Computer STAC")
    np.savez_compressed(os.path.join(out, f"{fz}.npz"), ndvi=ndvi.astype(np.float32), ndmi=ndmi.astype(np.float32), rg=rg.astype(np.float32),
                        ndvi_anom=(ndvi - md).astype(np.float32), ndmi_anom=(ndmi - mdm).astype(np.float32), curing=curing.astype(np.float32),
                        peak_ndvi=pk.astype(np.float32), peak_looks=pk_n,
                        clear_count=cc, label=label, scene_dates=np.array(dates), meta=json.dumps(meta))
    json.dump(meta | dict(crs=None), open(os.path.join(out, f"{fz}.json"), "w"), indent=1)
    print(fz, "wrote", meta["label_share"], meta["seconds"], "s", flush=True)


def maps(fzs, data, runs):
    import geopandas as gpd, matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    from pyproj import Transformer
    res = os.path.join(REPO, "results", "a47_green"); os.makedirs(res, exist_ok=True)
    NAMES = dict(camp_2018="Camp 2018", east_troublesome_2020="East Troublesome 2020", marshall_2021="Marshall 2021", tubbs_2017="Tubbs 2017",
                 almeda_2020="Almeda 2020", eaton_2025="Eaton 2025", palisades_2025="Palisades 2025")
    PAN = [("ndvi_anom", "NDVI anomaly (this year − prior median)", "BrBG", -0.25, 0.25),
           ("ndmi_anom", "NDMI anomaly (this year − prior median)", "BrBG", -0.25, 0.25),
           ("curing", "Curing (CWFIS form, 0 green … 1 cured)", "YlOrBr", 0, 1)]

    def draw(ax, fz, key, cmap, lo, hi, g, z, outline, small=False):
        a = z[key].copy(); lab = z["label"]; aff = g["aff"]; ny, nx = lab.shape
        ext = (aff.c, aff.c + nx * aff.a, aff.f + ny * aff.e, aff.f)
        a[lab > 0] = np.nan
        im = ax.imshow(a, cmap=cmap, vmin=lo, vmax=hi, extent=ext, interpolation="nearest")
        ax.imshow(np.where(lab == 4, 1.0, np.nan), cmap=ListedColormap(["#c8c8c8"]), extent=ext, interpolation="nearest")
        ax.imshow(np.where(lab == 2, 1.0, np.nan), cmap=ListedColormap(["#b9d7ea"]), extent=ext, interpolation="nearest")
        ax.imshow(np.where(lab == 3, 1.0, np.nan), cmap=ListedColormap(["#eef3f7"]), extent=ext, interpolation="nearest")
        gap = lab == 1
        if gap.any():
            ax.contourf(np.linspace(ext[0], ext[1], nx), np.linspace(ext[3], ext[2], ny), gap.astype(float), levels=[0.5, 1.5],
                        colors=["#9a9a9a"], hatches=["////"], alpha=0.6)
        outline.boundary.plot(ax=ax, color="black", lw=0.6 if small else 0.9)
        x, y = Transformer.from_crs("EPSG:4326", g["crs"], always_xy=True).transform(*g["lonlat"])
        ax.plot(x, y, marker="*", ms=9 if small else 13, mfc="#d7191c", mec="black", mew=0.7, ls="none")
        ax.set_xlim(ext[0], ext[1]); ax.set_ylim(ext[2], ext[3]); ax.set_xticks([]); ax.set_yticks([]); ax.set_aspect("equal"); ax.set_xlabel(""); ax.set_ylabel("")
        sb = 5000 if (ext[1] - ext[0]) > 20000 else 2000
        ax.plot([ext[0] + 0.05 * (ext[1] - ext[0]), ext[0] + 0.05 * (ext[1] - ext[0]) + sb], [ext[2] + 0.05 * (ext[3] - ext[2])] * 2, color="black", lw=2.5)
        ax.text(ext[0] + 0.05 * (ext[1] - ext[0]) + sb / 2, ext[2] + 0.07 * (ext[3] - ext[2]), f"{sb // 1000} km", ha="center", va="bottom", fontsize=7)
        return im

    LEG = [Line2D([], [], color="black", lw=1, label="Final mapped burn outline"),
           Line2D([], [], marker="*", color="none", mfc="#d7191c", mec="black", ms=11, label="Ignition point"),
           Patch(facecolor="#9a9a9a", hatch="////", alpha=0.6, label="Cloud or data gap (no clear look)"),
           Patch(facecolor="#c8c8c8", label="Town (LANDFIRE FBFM 91)"), Patch(facecolor="#b9d7ea", label="Water"), Patch(facecolor="#eef3f7", edgecolor="#bbb", label="Snow"),
           Patch(facecolor="white", edgecolor="#bbb", label="No value (curing: never green in 5 years)")]
    loaded = {}
    for fz in fzs:
        g = grid(fz, data); z = np.load(os.path.join(runs, "a47_green", f"{fz}.npz")); m = json.loads(str(z["meta"]))
        outline = gpd.read_file(os.path.join(g["dir"], "perimeters", "final.geojson")).to_crs(g["crs"])
        loaded[fz] = (g, z, m, outline)
        fig, axs = plt.subplots(1, 3, figsize=(17, 6.6), constrained_layout=True)
        for ax, (k, t, cm, lo, hi) in zip(axs, PAN):
            im = draw(ax, fz, k, cm, lo, hi, g, z, outline); ax.set_title(t, fontsize=10)
            cb = fig.colorbar(im, ax=ax, orientation="horizontal", fraction=0.05, pad=0.02)
            if k != "curing": cb.set_label("browner = drier than this place's normal   ·   greener = wetter", fontsize=8)
        yrs = ", ".join(f"{p['year']} ({p['days']} d)" for p in m["prior"])
        plat = " + ".join(sorted({d.split()[-1].replace("L8", "Landsat 8").replace("L9", "Landsat 9") for d in m["scene_dates"] + [x for p in m["prior"] for x in p["dates"]]}))
        dts = m["scene_dates"]; dshow = f"{dts[0][:10]} to {dts[-1][:10]}, {len(dts)} scene days" if dts else "no clear scene"
        fig.suptitle(f"{NAMES[fz]}: pre-fire greenness, {m['window_days']} days before ignition {m['ignition_used'][:10]} "
                     f"(scenes {dshow}; clear land {100 * m['clear_share_land']:.0f} %)\nNormal = median of the same window in {yrs}. Platforms: {plat} (OLI only)", fontsize=11)
        fig.legend(handles=LEG, loc="lower center", ncol=7, fontsize=8, frameon=False, bbox_to_anchor=(0.5, -0.06))
        fig.text(0.995, -0.09, CREDIT.format(y=m["ignition_used"][:4]) + ". Exploratory; no fit to burn outcomes (PROTOCOL-FIRE A47).", ha="right", fontsize=7, color="#444")
        fig.savefig(os.path.join(res, f"{fz}.png"), dpi=130, bbox_inches="tight"); plt.close(fig); print("map", fz, flush=True)
    if len(loaded) > 1:
        fig, axs = plt.subplots(2, 4, figsize=(20, 10.5), constrained_layout=True)
        for ax, (fz, (g, z, m, outline)) in zip(axs.flat, loaded.items()):
            im = draw(ax, fz, "ndmi_anom", "BrBG", -0.25, 0.25, g, z, outline, small=True)
            ax.set_title(f"{NAMES[fz]}  ·  {m['window_days']} d before {m['ignition_used'][:10]}  ·  clear {100 * m['clear_share_land']:.0f} %", fontsize=9)
        last = axs.flat[-1]; last.axis("off")
        fig.colorbar(im, ax=last, orientation="horizontal", fraction=0.3, label="NDMI anomaly: this year − median of the same window in prior years\nbrowner = drier than normal")
        last.legend(handles=LEG, loc="upper center", fontsize=8, frameon=False)
        yrs = sorted({m["ignition_used"][:4] for (_, _, m, _) in loaded.values()})
        last.text(0.5, 0.02, CREDIT.format(y=", ".join(yrs)) + ".\nExploratory; no fit to burn outcomes (PROTOCOL-FIRE A47).", ha="center", fontsize=7, transform=last.transAxes, color="#444")
        fig.suptitle("Pre-fire canopy moisture against each place's own normal (NDMI anomaly), seven fires", fontsize=13)
        fig.savefig(os.path.join(res, "overview.png"), dpi=110, bbox_inches="tight"); plt.close(fig); print("map overview", flush=True)
    summ = {fz: dict(ignition_used=m["ignition_used"], window_days=m["window_days"], clear_share_land=round(m["clear_share_land"], 3), scene_dates=m["scene_dates"],
                     prior=[dict(year=p["year"], days=p["days"], share=round(p["share"], 3), scenes=len(p["dates"])) for p in m["prior"]], label_share=m["label_share"])
            for fz, (g, z, m, o) in loaded.items()}
    json.dump(summ, open(os.path.join(res, "summary.json"), "w"), indent=1)


if __name__ == "__main__":
    data, runs = sys.argv[1:3]; rest = [a for a in sys.argv[3:] if not a.startswith("--")] or list(FIRES)
    if "--maps" in sys.argv: maps(rest, data, runs)
    else:
        for fz in rest:
            if os.path.exists(os.path.join(runs, "a47_green", f"{fz}.npz")) and "--redo" not in sys.argv: print(fz, "exists, skipped", flush=True); continue
            run_fire(fz, data, runs)
