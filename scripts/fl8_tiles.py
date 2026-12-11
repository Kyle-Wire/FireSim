"""FAST-LOOP FL8: Almeda FL2+3's over-burn by hour band and by head / flank / back, plus a residual table of map tiles.

python scripts/fl8_tiles.py <data_root> <runs_root> <out_dir>        (saved seeds 0-3; no new run)

Over-burned = burned by the model within 72 h and outside the WFIGS final perimeter. Corridor line: from the WFIGS incident
point to the perimeter point farthest from it (the Medford end), length L.
Head / flank / back (corridor frame, the main read): along < 0 = back, 0..L = flank, > L = head. Second read by bearing from
the incident point: within 45 degrees of the line = head, more than 135 = back, else flank.
Tiles: one 6 x 6 grid turned to the corridor line over the four seeds' joint burn, the same tiles for every seed. A tile a seed
never burns has no arrival time, so it gets no row. Table form: gridzip-lab physlib/residuals.py ("physlib-residual-table/1").
"""
import json, math, os, subprocess, sys
import numpy as np
REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
import a52_score as SC  # noqa: E402
from firesim.real import Fire  # noqa: E402
BANDS = [(0, 6), (6, 12), (12, 24), (24, 72)]; PART = ["back", "flank", "head"]


def main():
    data, runs, out = sys.argv[1:4]
    import geopandas as gpd, pandas as pd
    from rasterio.features import rasterize
    from rasterio.transform import from_origin
    base = os.path.join(runs, "fastloop", "FL23", "almeda_2020", "fix"); r0 = json.load(open(os.path.join(base, "seed0", "result.json")))
    f = Fire(SC.cfg_path("almeda_2020"), data, r0["cell"]); f.use_fuel_disturbance(r0["fuel_disturbance"], data)
    f.use_creek_fuel(r0["creek_fuel"]["dist_m"], data, "nhd"); fuel = np.asarray(f.fuel)
    ag = f.use_ag_green(os.path.join(runs, "a47_green", "almeda_2020.npz"), data); agreen = f.ag_green
    cur = np.load(os.path.join(runs, "a52", "curing_almeda_2020.npz"))["curing"]; green = np.isfinite(cur) & (cur < 20)
    f.use_hrrr(gust_share=0.0); ix, iy = [float(np.ravel(v)[0]) for v in f.xy(f.cfg["ignition"]["lon"], f.cfg["ignition"]["lat"])]
    fin = gpd.read_file(os.path.join(f.dir, "perimeters", "final.geojson")).to_crs(f.crs)
    inside = rasterize(((g, 1) for g in fin.geometry), out_shape=fuel.shape, transform=from_origin(f.left, f.top, f.res, f.res), dtype="uint8")[::-1].astype(bool)
    h = 0.5 * f.cell                                             # solver x = map x - left - half a solver cell (f.xy)
    V = np.vstack([np.asarray(q.exterior.coords)[:, :2] for g in fin.geometry for q in getattr(g, "geoms", [g])]) - [f.left + h, f.bottom + h]
    far = V[np.argmax(np.hypot(V[:, 0] - ix, V[:, 1] - iy))]; L = float(np.hypot(far[0] - ix, far[1] - iy)); ux, uy = (far - [ix, iy]) / L
    R, C = np.indices(fuel.shape); X = (C + .5) * f.res - h; Y = (R + .5) * f.res - h
    al = (X - ix) * ux + (Y - iy) * uy; cr = (X - ix) * uy - (Y - iy) * ux          # cr > 0 = right of the line looking to Medford (north-east side)
    part = np.where(al < 0, 0, np.where(al > L, 2, 1)); ang = np.degrees(np.arctan2(np.abs(cr), al)); part2 = np.where(ang > 135, 0, np.where(ang <= 45, 2, 1))
    A = [SC.arrivals(os.path.join(base, f"seed{k}"))[1][0] / 60.0 for k in range(4)]; km2 = f.res ** 2 / 1e6
    U = np.any([a <= 72 for a in A], 0); ea = np.linspace(al[U].min(), al[U].max() + 1e-6, 7); ec = np.linspace(cr[U].min(), cr[U].max() + 1e-6, 7)
    tid = np.where(U, np.clip(np.digitize(al, ea) - 1, 0, 5) * 6 + np.clip(np.digitize(cr, ec) - 1, 0, 5), -1)
    rows, per = [], []
    for k, a in enumerate(A):
        b = a <= 72; o = b & ~inside; wind = np.full(a.shape, np.nan)
        for hr in np.unique(np.floor(a[b]).astype(int)):
            m = b & (np.floor(np.where(b, a, -9)) == hr); u = f._hrrr_at(min(int(hr), f.hours - 1), X[m], Y[m]); wind[m] = np.hypot(np.ravel(u[0]), np.ravel(u[1]))
        bands = [o & (a > (lo if lo else -1)) & (a <= hi) for lo, hi in BANDS]; assert sum(x.sum() for x in bands) == o.sum()
        per.append(dict(seed=k, over_km2=float(o.sum() * km2), by_band=[float(x.sum() * km2) for x in bands],
                        corridor_frame={n: [float((x & (part == i)).sum() * km2) for x in bands] for i, n in enumerate(PART)},
                        by_bearing={n: [float((x & (part2 == i)).sum() * km2) for x in bands] for i, n in enumerate(PART)},
                        flank_sides_km2=dict(north_east=float((o & (part == 1) & (cr > 0)).sum() * km2), south_west=float((o & (part == 1) & (cr <= 0)).sum() * km2))))
        for t in range(36):
            m = b & (tid == t)
            if not m.any(): continue
            i, j = divmod(t, 6); am, cm = (ea[i] + ea[i + 1]) / 2, (ec[j] + ec[j + 1]) / 2; fv, fn = np.unique(fuel[m], return_counts=True); am_h = float(np.median(a[m]))
            lab = 0 if am < 0 else 2 if am > L else 1
            rows.append(dict(seed=f"seed{k}", tile=t, x=float(ix + am * ux + cm * uy + f.left + h), y=float(iy + am * uy - cm * ux + f.bottom + h), over_km2=float((m & ~inside).sum() * km2),
                             burned_km2=float(m.sum() * km2), arrival_h=am_h, arrival_band=next(n for n, (lo, hi) in enumerate(BANDS) if am_h <= hi), fbfm40=int(fv[fn.argmax()]), fuel_share=float(fn.max() / m.sum()),
                             timber_share=float(((fuel[m] >= 161) & (fuel[m] <= 189)).mean()), grass_share=float(((fuel[m] >= 101) & (fuel[m] <= 109)).mean()), green_flag=int(green[m].mean() > 0.5), green_share=float(green[m].mean()),
                             green_ag_share=float(agreen[m].mean()), along_km=am / 1e3, cross_km=cm / 1e3, part=PART[lab], part_code=lab, hrrr_ms=float(np.nanmean(wind[m]))))
    d = pd.DataFrame(rows); p = os.path.join(out, "almeda_fl23_tiles.csv"); d.to_csv(p, index=False)
    obs = lambda u, w, o: dict(unit=u, meaning=w, uses_obs=o, cap=None)
    I = dict(arrival_h=obs("h", "median model arrival over the tile's burned cells", False), arrival_band=obs("code", "0: 0-6 h, 1: 6-12, 2: 12-24, 3: 24-72 (band of the median)", False),
             timber_share=obs("share", "burned cells in timber fuel (FBFM40 161-189)", False), grass_share=obs("share", "burned cells in grass fuel (FBFM40 101-109)", False),
             green_flag=obs("0/1", "more than half the burned cells read green (A47 curing < 20 %)", False), green_share=obs("share", "burned cells reading green, any land cover", False), green_ag_share=obs("share", "burned cells that are green farmland (AG1 mask)", False),
             along_km=obs("km", "tile centre along the corridor line from the incident point; the line ends at the observed perimeter's far end", True), cross_km=obs("km", "tile centre across the line, + = north-east side", True),
             part_code=obs("code", "0 back, 1 flank, 2 head of the tile centre, corridor frame", True), hrrr_ms=obs("m/s", "mean HRRR 10 m wind speed at each burned cell in its arrival hour", False))
    dropped = [c for c in I if d[c].std() == 0]; I = {c: v for c, v in I.items() if c not in dropped}
    meta = dict(schema="physlib-residual-table/1", engine="FireSim", commit=r0.get("firesim_commit") or r0.get("commit"), run="runs/fastloop/FL23/almeda_2020/fix/seed0-3", bucket="DEV", y="over_km2", unit="km2",
                y_def="area in the tile the model burned within 72 h outside the observed final perimeter (model-only area, never negative)", groups="seed", coords=["x", "y"], coords_crs="EPSG:5070 family (the fire's LANDFIRE Albers grid)", inputs=I,
                constant_columns_left_out_of_inputs=dropped, categorical="fbfm40 is a class code, kept as a column but not an input", tile_km=[float(ea[1] - ea[0]) / 1e3, float(ec[1] - ec[0]) / 1e3],
                limits="the 4 groups are seeds of one fire with one wind field, not independent fires; rows only where the seed burned the tile; runs start from the WFIGS point, about 1.6 km from the reported origin (REFERENCE_CHECK.md)")
    json.dump(meta, open(os.path.join(out, "almeda_fl23_tiles.meta.json"), "w"), indent=1)
    res = dict(bands_h=BANDS, corridor=dict(length_km=L / 1e3, bearing_deg=(math.degrees(math.atan2(ux, uy)) + 360) % 360), per_seed=per, tiles_per_seed=d.groupby("seed").size().to_dict(), constant=dropped)
    res["mean"] = dict(over_km2=float(np.mean([q["over_km2"] for q in per])), by_band=np.mean([q["by_band"] for q in per], 0).tolist(), **{w: {n: np.mean([q[w][n] for q in per], 0).tolist() for n in PART} for w in ("corridor_frame", "by_bearing")},
                       flank_sides_km2={s: float(np.mean([q["flank_sides_km2"][s] for q in per])) for s in ("north_east", "south_west")})
    assert abs(d.over_km2.sum() - sum(q["over_km2"] for q in per)) < 1e-6
    json.dump(res, open(os.path.join(out, "fl8_bands.json"), "w"), indent=1); print(json.dumps(res, indent=1)); print(d.drop(columns=["x", "y"]).head(8).to_string())


main()
