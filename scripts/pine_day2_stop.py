"""EXP-2026-027: why did Jones Road 2025 stop on day 2? Written fresh, 16 Dec 2026, after the proposal (e4e7b5d) and
before any edge, road, water or building value was read. No model run; nothing here reaches the model.

Four causes are read from open data (proposal section 1): W day-2 weather, B barriers on the edge, S suppression on open
fuel, F different fuel beyond the edge (F needs LANDFIRE on THE-COW and is not read here).

    python scripts/pine_day2_stop.py fetch [--scratch DIR]     # HRRR hours, ASOS, Overture roads/buildings/water
    python scripts/pine_day2_stop.py score [--scratch DIR]     # edge table, sidecar, verdicts, chart

Sources: HRRR f00 (NOAA Open Data Dissemination, public domain); NOAA Global Hourly (public domain); Overture Maps
release 2026-12-16.0 transportation/buildings/base water (ODbL / CDLA-Permissive-2.0 by theme, see Overture
attribution; only counts and distances are kept); VIIRS + Sentinel-2 outlines of EXP-2026-012.
"""
import argparse, csv, datetime as dt, json, math, os, sys
from pathlib import Path
import numpy as np
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "pinelands"
sys.path.insert(0, str(ROOT / "scripts"))
import pine_m5_score as S   # outlines() exactly as scored in EXP-014/026
import pine_weather as W    # hrrr_hour(), isd(), STATIONS (EXP-013)

RELEASE = "2026-12-16.0"
BB = (-74.4404, 39.7157, -74.1032, 39.9432)        # the run box (fires/pinelands/jones_road_2025.json)
MAJOR = {"motorway", "trunk", "primary", "secondary"}
H0, H1 = dt.datetime(2025, 4, 22, 16), dt.datetime(2025, 4, 24, 8)
NIGHT1 = (dt.datetime(2025, 4, 22, 17), dt.datetime(2025, 4, 23, 7))
DAY2 = (dt.datetime(2025, 4, 23, 15), dt.datetime(2025, 4, 23, 22))   # 11 AM - 6 PM EDT
DAY2_ALL = (dt.datetime(2025, 4, 23, 8), dt.datetime(2025, 4, 24, 8))
IGN = (39.81357, -74.32352)
CENTRE = (39.815, -74.28)
TILE_M = 2000.0
BARRIER_M = 150.0      # proposal line 2
BUILT_PER_HA = 10.0
GROW_R = 300.0         # "the scar grew past it": final scar cells within 300 m outward
GROW_SHARE = 0.25


def overture(theme, typ, cols, scratch, where=None):
    import pyarrow.fs as pfs, pyarrow.dataset as ds, pyarrow.compute as pc, pyarrow.parquet as pq
    dst = scratch / f"overture_{typ}.parquet"
    if dst.exists():
        return pq.read_table(dst)
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    fs = pfs.S3FileSystem(anonymous=True, region="us-west-2", **({"proxy_options": proxy} if proxy else {}))
    d = ds.dataset(f"overturemaps-us-west-2/release/{RELEASE}/theme={theme}/type={typ}/", filesystem=fs, format="parquet")
    b = lambda k: pc.field(("bbox", k))
    f = (b("xmax") >= BB[0]) & (b("xmin") <= BB[2]) & (b("ymax") >= BB[1]) & (b("ymin") <= BB[3])
    if where is not None:
        f = f & where
    t = d.to_table(columns=cols, filter=f)
    pq.write_table(t, dst); print(f"  overture {typ}: {t.num_rows} rows", flush=True)
    return t


def fetch(scratch):
    import pyarrow.compute as pc
    overture("transportation", "segment", ["id", "class", "subtype", "geometry"], scratch, pc.field("subtype") == "road")
    overture("buildings", "building", ["id", "bbox"], scratch)
    overture("base", "water", ["id", "subtype", "class", "geometry"], scratch)
    hrrr = scratch / "hrrr_day2.json"
    rows = json.loads(hrrr.read_text()) if hrrr.exists() else {}
    pts = {"fire centre": CENTRE, "ignition": IGN}
    t = H0
    while t <= H1:
        k = t.isoformat() + "Z"
        if k not in rows:
            rows[k] = W.hrrr_hour(t, scratch, pts); hrrr.write_text(json.dumps(rows)); print(k, flush=True)
        t += dt.timedelta(hours=1)
    W.T0, W.T1 = H0, H1
    obs = {k: [dict(o, t=o["t"].isoformat()) for o in W.isd(v)] for k, v in W.STATIONS.items() if k in W.INLAND}
    (scratch / "asos_day2.json").write_text(json.dumps(obs))


# ------------------------------------------------------------------ scoring
def weather(scratch):
    rows = json.loads((scratch / "hrrr_day2.json").read_text())
    obs = json.loads((scratch / "asos_day2.json").read_text())
    def win(a, b, key="fire centre"):
        v = [r[key] for k, r in rows.items() if a <= dt.datetime.fromisoformat(k[:-1]) <= b]
        u = np.mean([x["u"] for x in v]); w = np.mean([x["v"] for x in v])
        return dict(n=len(v), mean_spd=float(np.mean([x["spd"] for x in v])), max_spd=float(np.max([x["spd"] for x in v])),
                    mean_gust=float(np.mean([x["gust"] for x in v])), min_rh=float(np.min([x["rh"] for x in v])),
                    mean_rh=float(np.mean([x["rh"] for x in v])),
                    vec_dir_from=float((math.degrees(math.atan2(-u, -w)) + 360) % 360))
    def asos(a, b):
        out = {}
        for k, oo in obs.items():
            v = [o for o in oo if a <= dt.datetime.fromisoformat(o["t"]) <= b and o["spd"] is not None]
            rh = [o["rh"] for o in v if o["rh"] is not None]
            out[k] = dict(n=len(v), mean_spd=float(np.mean([o["spd"] for o in v])) if v else None,
                          min_rh=float(np.min(rh)) if rh else None)
        return out
    res = dict(night1=win(*NIGHT1), day2_afternoon=win(*DAY2), day2_all=win(*DAY2_ALL),
               asos_night1=asos(*NIGHT1), asos_day2_afternoon=asos(*DAY2))
    res["wind_ratio_day2_over_night1"] = res["day2_afternoon"]["mean_spd"] / res["night1"]["mean_spd"]
    res["W_lead"] = bool(res["wind_ratio_day2_over_night1"] < 0.8 or res["day2_afternoon"]["min_rh"] >= 40)
    series = [dict(time=k, **r["fire centre"]) for k, r in sorted(rows.items())]
    return res, series


def rasters(scratch, T, shape):
    """Distance (m) to a major road and to water, and buildings per hectare within 150 m, on the 20 m scar grid."""
    import shapely, pyarrow.parquet as pq
    from pyproj import Transformer
    from rasterio import features
    from rasterio.transform import Affine
    tr = Transformer.from_crs(4326, 32618, always_xy=True)
    aff = Affine(T[0], T[1], T[2], T[3], T[4], T[5])
    proj = lambda g: shapely.transform(g, lambda xy: np.column_stack(tr.transform(xy[:, 0], xy[:, 1])))
    seg = pq.read_table(scratch / "overture_segment.parquet").to_pydict()
    roads = [proj(shapely.from_wkb(g)) for g, c in zip(seg["geometry"], seg["class"]) if c in MAJOR]
    road = features.rasterize([(g, 1) for g in roads], out_shape=shape, transform=aff, all_touched=True, dtype="uint8") > 0
    wat = pq.read_table(scratch / "overture_water.parquet").to_pydict()
    wg = [proj(shapely.from_wkb(g)) for g in wat["geometry"]]
    wg = [g for g in wg if g.geom_type in ("Polygon", "MultiPolygon") or g.length > 0]
    water = features.rasterize([(g, 1) for g in wg], out_shape=shape, transform=aff, all_touched=False, dtype="uint8") > 0 if wg else np.zeros(shape, bool)
    bld = pq.read_table(scratch / "overture_building.parquet").column("bbox").to_pylist()
    cx = np.array([(b["xmin"] + b["xmax"]) / 2 for b in bld]); cy = np.array([(b["ymin"] + b["ymax"]) / 2 for b in bld])
    x, y = tr.transform(cx, cy)
    c = np.floor((np.array(x) - T[2]) / T[0]).astype(int); r = np.floor((np.array(y) - T[5]) / T[4]).astype(int)
    ok = (r >= 0) & (r < shape[0]) & (c >= 0) & (c < shape[1])
    cnt = np.zeros(shape, np.float32); np.add.at(cnt, (r[ok], c[ok]), 1)
    rad = int(round(BARRIER_M / T[0])); yy, xx = np.mgrid[-rad:rad + 1, -rad:rad + 1]; disk = (xx ** 2 + yy ** 2 <= rad ** 2).astype(np.float32)
    dens = ndimage.convolve(cnt, disk, mode="constant") / (disk.sum() * T[0] ** 2 / 1e4)
    d_road = ndimage.distance_transform_edt(~road) * T[0]
    d_water = ndimage.distance_transform_edt(~water) * T[0]
    return dict(d_road=d_road, d_water=d_water, built=dens, road=road, water=water, n_roads=len(roads), n_bld=int(ok.sum()), n_water=len(wg))


def score(scratch):
    import pandas as pd
    S.use("jones")
    outl, T = S.outlines()
    o747 = outl[("07:47Z 23 Apr", 375)][0]; final = outl[("final scar", 0)][0]
    shape = o747.shape
    R = rasters(scratch, T, shape)
    wx, series = weather(scratch)
    # edge of the 07:47Z outline: outline cells with an outside 4-neighbour
    edge = o747 & ~ndimage.binary_erosion(o747)
    rr, cc = np.nonzero(edge)
    # thin to about one point per 40 m of edge (every other edge pixel on a 20 m grid)
    keep = ((rr + cc) % 2) == 0; rr, cc = rr[keep], cc[keep]
    X = T[2] + (cc + 0.5) * T[0]; Y = T[5] + (rr + 0.5) * T[4]
    from pyproj import Transformer
    ix, iy = Transformer.from_crs(4326, 32618, always_xy=True).transform(IGN[1], IGN[0])
    bearing = (np.degrees(np.arctan2(X - ix, Y - iy)) + 360) % 360
    # did the scar grow past this point after 07:47Z? share of outside cells within 300 m that are final scar
    rad = int(GROW_R / T[0]); yy, xx = np.mgrid[-rad:rad + 1, -rad:rad + 1]; disk = (xx ** 2 + yy ** 2 <= rad ** 2).astype(np.float32)
    outside = (~o747).astype(np.float32); grown = (final & ~o747).astype(np.float32)
    n_out = ndimage.convolve(outside, disk, mode="constant"); n_gr = ndimage.convolve(grown, disk, mode="constant")
    gshare = np.where(n_out > 0, n_gr / np.maximum(n_out, 1), 0.0)[rr, cc]
    d_road = R["d_road"][rr, cc]; d_water = R["d_water"][rr, cc]; built = R["built"][rr, cc]
    kind = np.where(d_water <= BARRIER_M, "water", np.where(d_road <= BARRIER_M, "road", np.where(built >= BUILT_PER_HA, "built", "open")))
    barrier = kind != "open"
    wind_to = (wx["day2_afternoon"]["vec_dir_from"] + 180) % 360
    downwind = np.abs((bearing - wind_to + 180) % 360 - 180) <= 90
    tile = [f"t{int(a // TILE_M)}_{int(b // TILE_M)}" for a, b in zip(X, Y)]
    grew = gshare >= GROW_SHARE
    df = pd.DataFrame(dict(x_utm18=X.round(1), y_utm18=Y.round(1), tile=tile, kind=kind, barrier=barrier.astype(int),
                           downwind_day2=downwind.astype(int), bearing_deg=bearing.round(1), d_road_m=d_road.round(0),
                           d_water_m=d_water.round(0), built_per_ha=built.round(2), grown_share=gshare.round(3), grew=grew.astype(int),
                           stop_resid=(1 - grew.astype(int))))
    tab = OUT / "exp027_edge.csv"; df.to_csv(tab, index=False)
    meta = {"schema": "physlib-residual-table/1", "engine": "FireSim", "commit": os.popen(f"git -C {ROOT} rev-parse --short HEAD").read().strip(),
            "run": "FIRE-NJC-20261216-5001 (EXP-2026-027, no model run)", "bucket": "DEV",
            "y": "stop_resid", "y_def": "free-spread null minus observed: 1 where the real fire did NOT grow past this 07:47Z edge point by the final scar (a free-spread model predicts growth everywhere), 0 where it grew",
            "unit": "indicator (0/1)", "groups": "tile", "coords": ["x_utm18", "y_utm18"],
            "inputs": {"barrier": {"unit": "0/1", "meaning": f"major road or water within {BARRIER_M:.0f} m, or >= {BUILT_PER_HA:.0f} buildings/ha within {BARRIER_M:.0f} m (Overture {RELEASE})", "uses_obs": False, "cap": None},
                       "d_road_m": {"unit": "m", "meaning": "distance to Overture motorway/trunk/primary/secondary", "uses_obs": False, "cap": None},
                       "d_water_m": {"unit": "m", "meaning": "distance to Overture base water", "uses_obs": False, "cap": None},
                       "built_per_ha": {"unit": "buildings/ha", "meaning": "Overture building count within 150 m", "uses_obs": False, "cap": None},
                       "downwind_day2": {"unit": "0/1", "meaning": "bearing from ignition within 90 deg of the HRRR day-2 afternoon wind-to direction", "uses_obs": False, "cap": None},
                       "bearing_deg": {"unit": "deg", "meaning": "bearing of the edge point from the ignition; the outline itself comes from the observation", "uses_obs": True, "cap": None}},
            "notes": "Edge points every ~40 m along the D375 07:47Z outline (EXP-014 scorer). Group = 2 km map tile (per-pixel table cut into tiles, RESIDUAL-GATE)."}
    (OUT / "exp027_edge.meta.json").write_text(json.dumps(meta, indent=1))
    # tile-grouped bootstrap of the grow-rate gap (open minus barrier)
    rng = np.random.default_rng(7027); tiles = np.array(sorted(set(tile))); tix = {t: np.nonzero(np.array(tile) == t)[0] for t in tiles}
    def gap(idx):
        b, o = barrier[idx], ~barrier[idx]
        return grew[idx][o].mean() - grew[idx][b].mean() if b.any() and o.any() else np.nan
    full = gap(np.arange(len(grew)))
    boots = []
    for _ in range(2000):
        pick = rng.choice(tiles, len(tiles), replace=True); idx = np.concatenate([tix[t] for t in pick]); boots.append(gap(idx))
    boots = np.array(boots); lo, hi = np.nanpercentile(boots, [5, 95])
    # VIIRS after 07:47Z: inside the 07:47Z outline (or within 375 m of it)?
    det = list(csv.DictReader(open(OUT / "jones_viirs.csv")))
    from pyproj import Transformer as TT
    tr = TT.from_crs(4326, 32618, always_xy=True)
    late = [d for d in det if S.ts(d["time"]) > S.PASSES[1][1]]
    lx, ly = tr.transform([float(d["lon"]) for d in late], [float(d["lat"]) for d in late])
    lc = np.floor((np.array(lx) - T[2]) / T[0]).astype(int); lr = np.floor((np.array(ly) - T[5]) / T[4]).astype(int)
    okk = (lr >= 0) & (lr < shape[0]) & (lc >= 0) & (lc < shape[1])
    near = ndimage.distance_transform_edt(~o747) * T[0]
    inside = (near[lr[okk], lc[okk]] <= 0).mean() if okk.any() else float("nan")
    within375 = (near[lr[okk], lc[okk]] <= 375).mean() if okk.any() else float("nan")
    gp = lambda m: float(grew[m].mean()) if m.any() else None
    res = dict(experiment="FireSim/EXP-2026-027", run="FIRE-NJC-20261216-5001", weather=wx,
               edge=dict(n_points=int(len(grew)), n_tiles=int(len(tiles)),
                         share_by_kind={k: float((kind == k).mean()) for k in ("road", "water", "built", "open")},
                         barrier_share=float(barrier.mean()), barrier_share_downwind=float(barrier[downwind].mean()) if downwind.any() else None,
                         grew_share_all=float(grew.mean()), grew_share_barrier=gp(barrier), grew_share_open=gp(~barrier),
                         grew_share_by_kind={k: gp(kind == k) for k in ("road", "water", "built", "open")},
                         grew_share_downwind=gp(downwind), grew_share_upwind=gp(~downwind),
                         gap_open_minus_barrier=float(full), gap_90=[float(lo), float(hi)]),
               viirs_after_0747=dict(n=int(okk.sum()), inside_outline=float(inside), within_375m=float(within375)),
               area=dict(o747_km2=float(o747.sum() * T[0] ** 2 / 1e6), final_km2=float(final.sum() * T[0] ** 2 / 1e6),
                         grown_after_km2=float((final & ~o747).sum() * T[0] ** 2 / 1e6)),
               layers=dict(roads=R["n_roads"], buildings=R["n_bld"], water=R["n_water"], release=RELEASE),
               hrrr_fire_centre=series)
    e = res["edge"]
    res["B_lead"] = bool(e["barrier_share"] >= 0.5 and full >= 0.15 and lo > 0)
    res["verdict"] = "B" if res["B_lead"] and not wx["W_lead"] else ("W" if wx["W_lead"] and not res["B_lead"] else ("B+W" if res["B_lead"] else "S (neither B nor W)"))
    (OUT / "exp027_result.json").write_text(json.dumps(res, indent=1, default=float))
    chart(res, o747, final, R, df, T)
    print(json.dumps({k: v for k, v in res.items() if k != "hrrr_fire_centre"}, indent=1, default=float))


def chart(res, o747, final, R, df, T):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(15, 7.5), dpi=110)
    ax = fig.add_axes([0.03, 0.08, 0.5, 0.82])
    H, Wd = o747.shape; ext = [T[2], T[2] + Wd * T[0], T[5] + H * T[4], T[5]]
    r0, r1 = np.nonzero(final.any(1))[0][[0, -1]]; c0, c1 = np.nonzero(final.any(0))[0][[0, -1]]
    pad = 150; sl = (slice(max(r0 - pad, 0), r1 + pad), slice(max(c0 - pad, 0), c1 + pad))
    img = np.ones(o747.shape + (3,), np.float32)
    img[R["built"] >= BUILT_PER_HA] = (0.85, 0.85, 0.85)
    img[R["water"]] = (0.75, 0.87, 1.0)
    img[final & ~o747] = (1.0, 0.6, 0.2)
    img[o747] = (0.55, 0.15, 0.1)
    img[R["road"]] = (0.1, 0.1, 0.1)
    sub = img[sl]; x0 = T[2] + sl[1].start * T[0]; y0 = T[5] + sl[0].start * T[4]
    ax.imshow(sub, extent=[x0, x0 + sub.shape[1] * T[0], y0 + sub.shape[0] * T[4], y0])
    col = {"road": "#000000", "water": "#1f6fd1", "built": "#7a7a7a", "open": "#2ca02c"}
    for k, c in col.items():
        d = df[df.kind == k]; ax.scatter(d.x_utm18, d.y_utm18, s=3, c=c, label=f"edge: {k}")
    ax.set_title("Jones Road 2025: observed fire at 07:47Z 23 Apr (dark red) and what burned after (orange)\nedge points by what lies within 150 m", fontsize=10)
    ax.set_xticks([]); ax.set_yticks([]); ax.legend(loc="lower left", fontsize=8, markerscale=4)
    ax.text(0.99, 0.01, "Observed (Sentinel-2 dNBR + VIIRS, EXP-012). Roads/buildings/water: Overture 2026-12-16.0.\nGrey = >= 10 buildings/ha. Black = major roads.",
            transform=ax.transAxes, ha="right", va="bottom", fontsize=7, bbox=dict(fc="white", ec="none", alpha=0.8))
    a2 = fig.add_axes([0.6, 0.55, 0.37, 0.35])
    s = res["hrrr_fire_centre"]; tt = [dt.datetime.fromisoformat(x["time"][:-1]) for x in s]
    a2.plot(tt, [x["spd"] for x in s], "k-", label="HRRR 10 m wind (m/s)"); a2.plot(tt, [x["gust"] for x in s], "k:", label="HRRR gust")
    a2.set_ylabel("m/s"); a3 = a2.twinx(); a3.plot(tt, [x["rh"] for x in s], "b-", label="HRRR RH (%)"); a3.set_ylabel("RH %", color="b")
    a2.axvline(dt.datetime(2025, 4, 23, 7, 47), color="r", lw=1); a2.text(dt.datetime(2025, 4, 23, 8), a2.get_ylim()[1] * 0.92, "07:47Z pass", color="r", fontsize=8)
    a2.axvspan(*DAY2, color="orange", alpha=0.15); a2.axvspan(*NIGHT1, color="grey", alpha=0.12)
    a2.set_title("Fire-centre weather, HRRR f00 (modelled input). Grey: night 1, orange: day-2 afternoon", fontsize=9)
    a2.legend(loc="upper left", fontsize=7); a2.tick_params(axis="x", labelsize=7)
    a4 = fig.add_axes([0.6, 0.1, 0.37, 0.32]); e = res["edge"]
    ks = ["road", "water", "built", "open"]
    a4.bar(np.arange(4) - 0.2, [e["share_by_kind"][k] for k in ks], 0.4, label="share of edge", color="#999")
    a4.bar(np.arange(4) + 0.2, [e["grew_share_by_kind"][k] or 0 for k in ks], 0.4, label="share where fire grew past", color="#f39a3a")
    a4.set_xticks(range(4)); a4.set_xticklabels(ks); a4.set_ylim(0, 1); a4.legend(fontsize=8)
    a4.set_title(f"07:47Z edge (observed): open minus barrier grow rate {e['gap_open_minus_barrier']:+.2f} (tile 90 % {e['gap_90'][0]:+.2f} to {e['gap_90'][1]:+.2f})", fontsize=9)
    fig.text(0.5, 0.005, f"FireSim EXP-2026-027 (T0, no model run), verdict {res['verdict']}. Wind day-2 afternoon / night 1 = {res['weather']['wind_ratio_day2_over_night1']:.2f}; day-2 min RH {res['weather']['day2_afternoon']['min_rh']:.0f} %.",
             ha="center", fontsize=9)
    fig.savefig(OUT / "76_jones_day2_stop.png")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("step", choices=["fetch", "score"]); ap.add_argument("--scratch", default=os.path.expanduser("~/sparc-data/scratch/FIRE-NJC-20261216-5001"))
    a = ap.parse_args(); sc = Path(a.scratch); sc.mkdir(parents=True, exist_ok=True)
    fetch(sc) if a.step == "fetch" else score(sc)
