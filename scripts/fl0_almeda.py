"""FAST-LOOP FL0 (docs/FAST-LOOP.md): why does the model rank Almeda's houses backwards? Diagnostic on saved runs, no new run.

python scripts/fl0_almeda.py <data_root> <runs_root> <out_dir>

Runs: M5 (runs/almeda_2020_M5_72h_ens, 8 seeds) and A55 M6c (runs/a55/almeda_2020/M6c/ens, 8 seeds). Rows: the USGS
building-destruction record joined to model buildings as scripts/a52_score.py does (population B, A41); p = S1 x lit share.
Readings per house, all from files already in data/almeda_2020 (no download):
- d_creek: distance to the main channel, D8 flow accumulation on LANDFIRE's 30 m elevation after a priority-flood fill, cells
  draining >= 30 km2 (in the burned corridor this is Bear Creek; NHD is not on this machine);
- hand: height above that channel (house elevation minus the elevation of its nearest channel cell);
- d_i5, d_primary_road: distance to I-5 and to any primary road (US Census TIGER/Line 2023 Primary Roads, downloaded with the
  owner's yes, 8 Dec 2026, <folder>/roads/tiger_primaryroads.gpkg);
- d_bear_creek_nhd: distance to the NHD flowlines named Bear Creek (USGS NHD Flowline - Large Scale, <folder>/nhd);
- fuel: FBFM40 at the house cell; burnable share and EVT riparian share in the 3x3 ring (90 m);
- dens100: other recorded buildings within 100 m; d_ign: distance to the ignition point;
- per seed: lit share (house), burned area at 72 h, and the ignition cell's fuel and the 7x7 cells around it.
  (Front arrival at a house's own 30 m cell is not used: town cells are FBFM 91 and the front never 'arrives' there.)
Output: <out_dir>/fl0.json (binned breakdowns, per-seed table), fl0_almeda.png (200 m cells, no house points), and
<runs_root>/fl0_almeda_rows.npz (house rows, not committed). No address field is read or written.
"""
import heapq, json, os, sys
import numpy as np

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
import a52_score as SC  # noqa: E402
from a41_score import auc  # noqa: E402

FZ = "almeda_2020"


def d8_accum(z):
    import numba as nb

    @nb.njit(cache=False)
    def run(z):
        ny, nx = z.shape; f = z.copy(); done = np.zeros((ny, nx), np.bool_); h = [(0.0, 0)]; h.pop()
        for r in range(ny):
            for c in range(nx):
                if r == 0 or c == 0 or r == ny - 1 or c == nx - 1:
                    heapq.heappush(h, (f[r, c], r * nx + c)); done[r, c] = True
        while len(h):
            e, k = heapq.heappop(h); r = k // nx; c = k % nx
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    rr = r + dr; cc = c + dc
                    if (dr or dc) and 0 <= rr < ny and 0 <= cc < nx and not done[rr, cc]:
                        done[rr, cc] = True
                        if f[rr, cc] <= e:
                            f[rr, cc] = e + 1e-3
                        heapq.heappush(h, (f[rr, cc], rr * nx + cc))
        rec = -np.ones(ny * nx, np.int64)
        for r in range(ny):
            for c in range(nx):
                best = 0.0
                for dr in (-1, 0, 1):
                    for dc in (-1, 0, 1):
                        rr = r + dr; cc = c + dc
                        if (dr or dc) and 0 <= rr < ny and 0 <= cc < nx:
                            s = (f[r, c] - f[rr, cc]) / (1.41421356 if dr and dc else 1.0)
                            if s > best:
                                best = s; rec[r * nx + c] = rr * nx + cc
        order = np.argsort(-f.ravel()); acc = np.ones(ny * nx)
        for k in order:
            if rec[k] >= 0:
                acc[rec[k]] += acc[k]
        return f, acc.reshape(ny, nx)
    return run(z.astype(np.float64))


def evt_grid(fire):
    import rasterio
    from rasterio.windows import from_bounds
    with rasterio.open(os.path.join(fire.dir, "landfire", "LF2016_EVT.tif")) as ds:
        w = from_bounds(fire.left, fire.bottom, fire.left + fire.nx30 * fire.res, fire.top, ds.transform).round_offsets().round_lengths()
        a = ds.read(1, window=w)
    assert a.shape == fire.fuel.shape, (a.shape, fire.fuel.shape)
    return a[::-1].astype(int)


def ign_reading(ctx):
    f = ctx.fire; ix, iy = f.xy(ctx.cfg["ignition"]["lon"], ctx.cfg["ignition"]["lat"])
    r = int((iy + 0.5 * f.cell) // f.res); c = int((ix + 0.5 * f.cell) // f.res); w = f.fuel[r - 3:r + 4, c - 3:c + 4]
    import shapely
    _, _, _, fin = ctx._rec; P = shapely.Point(ix + f.left + 0.5 * f.cell, iy + f.bottom + 0.5 * f.cell); g = fin.to_crs(f.crs)
    return dict(fuel_cell=int(f.fuel[r, c]), fuel_7x7_counts={int(k): int(v) for k, v in zip(*np.unique(w, return_counts=True))},
                inside_final=bool(g.contains(P).any()), dist_to_final_m=float(g.distance(P).min()))


def per_seed(ctx, run, data):
    ks, A, idx = SC.arrivals(run)
    lit = np.array([ctx.houses(run, [i], [A[i]], data)["lit"] for i in range(len(ks))])
    gx, gy, y, _ = ctx._rec; f = ctx.fire
    r = np.clip(((gy + 0.5 * f.cell) // f.res).astype(int), 0, f.ny30 - 1); c = np.clip(((gx + 0.5 * f.cell) // f.res).astype(int), 0, f.nx30 - 1)
    arr = np.array([X[r, c] for X in A])
    area = np.array([(X <= ctx.T).sum() * ctx.km2 for X in A])
    return ks, lit, arr, area


def bins(name, x, y, p5, p6, q=(0, .2, .4, .6, .8, 1.0), edges=None):
    e = np.unique(np.quantile(x, q)) if edges is None else np.asarray(edges, float)
    out = []
    for i in range(len(e) - 1):
        m = (x >= e[i]) & ((x < e[i + 1]) if i < len(e) - 2 else (x <= e[i + 1]))
        if m.sum() == 0:
            continue
        out.append(dict(lo=float(e[i]), hi=float(e[i + 1]), n=int(m.sum()), destroyed_rate=float(y[m].mean()), p_M5=float(p5[m].mean()),
                        p_M6c=float(p6[m].mean()), auc_M5_within=auc(y[m], p5[m]) if 0 < y[m].sum() < m.sum() else None))
    return dict(reading=name, auc_alone=auc(y, x), bins=out)


def main():
    data, runs, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
    from scipy.ndimage import distance_transform_edt, binary_opening, label, uniform_filter
    from scipy.spatial import cKDTree
    ctx = SC.FireCtx(FZ, data); f = ctx.fire
    m5 = SC.m5_run(FZ, runs); m6 = os.path.join(runs, "a55", FZ, "M6c", "ens")
    k5, lit5, arr5, area5 = per_seed(ctx, m5, data); k6, lit6, arr6, area6 = per_seed(ctx, m6, data)
    gx, gy, y, fin = ctx._rec
    L5 = ctx.houses(m5, list(range(len(k5))), SC.arrivals(m5)[1], data)["lit"]
    assert np.allclose(L5, lit5.mean(0)), "per-seed rows must average to the scorer's rows"
    p5 = SC.S * lit5.mean(0); p6 = SC.S * lit6.mean(0)
    r = np.clip(((gy + 0.5 * f.cell) // f.res).astype(int), 0, f.ny30 - 1); c = np.clip(((gx + 0.5 * f.cell) // f.res).astype(int), 0, f.nx30 - 1)
    # channel and height above it
    fill, acc = d8_accum(f.elev); chan = acc * f.res ** 2 / 1e6 >= 30.0
    dch, (ir, ic) = distance_transform_edt(~chan, return_indices=True)
    d_creek = dch[r, c] * f.res; hand = f.elev[r, c] - f.elev[ir[r, c], ic[r, c]]
    evt = evt_grid(f)
    # ring readings
    import csv
    phys = {}
    for row in csv.DictReader(open(os.path.join(data, "_national", "landfire_frdb", "LF16_EVT_200.csv"))):
        phys[int(row["VALUE"])] = row["EVT_PHYS"]
    rip = np.vectorize(lambda v: phys.get(int(v), "") == "Riparian")(evt).astype(float)
    burn = (f.fuel > 100).astype(float)
    rip3 = uniform_filter(rip, 3, mode="nearest")[r, c]; burn3 = uniform_filter(burn, 3, mode="nearest")[r, c]; fuel = f.fuel[r, c]
    t = cKDTree(np.c_[gx, gy]); dens = np.array([len(v) - 1 for v in t.query_ball_point(np.c_[gx, gy], 100.0)])
    ix, iy = f.xy(ctx.cfg["ignition"]["lon"], ctx.cfg["ignition"]["lat"]); d_ign = np.hypot(gx - ix, gy - iy)
    import geopandas as gpd, shapely
    pts = shapely.points(gx + f.left + 0.5 * f.cell, gy + f.bottom + 0.5 * f.cell)
    rd = gpd.read_file(os.path.join(f.dir, "roads", "tiger_primaryroads.gpkg")).to_crs(f.crs)
    i5 = rd[rd["FULLNAME"].astype(str).str.replace(" ", "").str.upper().isin(["I-5"])]
    d_i5 = shapely.distance(pts, shapely.union_all(i5.geometry.values)); d_prim = shapely.distance(pts, shapely.union_all(rd.geometry.values))
    nh = gpd.read_file(os.path.join(f.dir, "nhd", "nhd_flowline.geojson")).to_crs(f.crs)
    bear = nh[nh["gnis_name"].astype(str) == "Bear Creek"]
    d_bear = shapely.distance(pts, shapely.union_all(bear.geometry.values))
    R = dict(d_i5=d_i5, d_primary_road=d_prim, d_bear_creek_nhd=d_bear, d_creek=d_creek, hand=hand, rip3=rip3, burn3=burn3, dens100=dens.astype(float), d_ign=d_ign)
    res = dict(fire=FZ, n=int(len(y)), destroyed=int(y.sum()), runs=dict(M5=os.path.basename(m5), M6c="a55/almeda_2020/M6c/ens"),
               auc=dict(M5=auc(y, p5), M6c=auc(y, p6)), channel=dict(threshold_km2=30.0, cells=int(chan.sum())),
               ignition=ign_reading(ctx))
    res["readings"] = {k: bins(k, v, y, p5, p6) for k, v in R.items()}
    import shapely
    inside = shapely.contains(shapely.union_all(fin.to_crs(f.crs).geometry.values), shapely.points(gx + f.left + 0.5 * f.cell, gy + f.bottom + 0.5 * f.cell))
    res["inside_final"] = {nm: dict(n=int(m.sum()), destroyed=int(y[m].sum()), p_M5_destroyed=float(p5[m & (y == 1)].mean()) if (m & (y == 1)).any() else None,
                                    p_M5_survived=float(p5[m & (y == 0)].mean()) if (m & (y == 0)).any() else None,
                                    lit_seeds_1_4_destroyed=float(lit5[[1, 4]][:, m & (y == 1)].mean()) if (m & (y == 1)).any() else None,
                                    lit_seeds_1_4_survived=float(lit5[[1, 4]][:, m & (y == 0)].mean()) if (m & (y == 0)).any() else None,
                                    auc_M5=auc(y[m], p5[m]) if 0 < y[m].sum() < m.sum() else None)
                           for nm, m in (("inside", inside), ("outside", ~inside))}
    fu = {}
    for v in np.unique(fuel):
        m = fuel == v
        fu[int(v)] = dict(n=int(m.sum()), destroyed_rate=float(y[m].mean()), p_M5=float(p5[m].mean()), p_M6c=float(p6[m].mean()))
    res["fuel_at_house"] = fu
    # where the errors sit
    over = (y == 0) & (p5 >= 0.5); miss = (y == 1) & (p5 < 0.1)
    res["errors"] = {nm: dict(n=int(m.sum()), **{k: float(np.median(v[m])) for k, v in R.items()})
                     for nm, m in (("survived_but_p_ge_0.5", over), ("destroyed_but_p_lt_0.1", miss), ("destroyed", y == 1), ("survived", y == 0))}
    res["seeds"] = dict(
        M5=dict(seeds=k5, area_km2_72h=area5.tolist(), lit_destroyed=lit5[:, y == 1].mean(1).tolist(), lit_survived=lit5[:, y == 0].mean(1).tolist(),
                auc_per_seed=[auc(y, l) for l in lit5], reach_share=(arr5 <= ctx.T).mean(1).tolist()),
        M6c=dict(seeds=k6, area_km2_72h=area6.tolist(), lit_destroyed=lit6[:, y == 1].mean(1).tolist(), lit_survived=lit6[:, y == 0].mean(1).tolist(),
                 auc_per_seed=[auc(y, l) for l in lit6], reach_share=(arr6 <= ctx.T).mean(1).tolist()))
    fin_km2 = float(fin.to_crs(f.crs).area.sum() / 1e6); res["final_perimeter_km2"] = fin_km2
    res["seeds"]["M5"]["early_death"] = int(sum(a < 0.25 * fin_km2 for a in area5)); res["seeds"]["M6c"]["early_death"] = int(sum(a < 0.25 * fin_km2 for a in area6))
    json.dump(res, open(os.path.join(out, "fl0.json"), "w"), indent=1, default=float)
    np.savez_compressed(os.path.join(runs, "fl0_almeda_rows.npz"), y=y, p5=p5, p6=p6, lit5=lit5, lit6=lit6, arr5=arr5, **R)
    chart(out, ctx, gx, gy, y, p5, chan, fin, ix, iy)
    print(json.dumps(dict(auc=res["auc"], errors=res["errors"], seeds=res["seeds"]), indent=1, default=float))
    for k, v in res["readings"].items():
        print(k, "AUC alone %.3f" % v["auc_alone"], [(round(b["lo"], 1), b["n"], round(b["destroyed_rate"], 2), round(b["p_M5"], 2)) for b in v["bins"]])


def chart(out, ctx, gx, gy, y, p, chan, fin, ix, iy):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    f = ctx.fire; G = 200.0
    ex = (gx.min() - 2000, gx.max() + 2000, gy.min() - 2000, gy.max() + 2000)
    nxg = int((ex[1] - ex[0]) // G) + 1; nyg = int((ex[3] - ex[2]) // G) + 1
    fig, axs = plt.subplots(1, 2, figsize=(14, 8), sharex=True, sharey=True)
    for ax, sel, ttl in ((axs[0], y == 1, "Burned houses (USGS record)"), (axs[1], y == 0, "Houses that survived")):
        S = np.zeros((nyg, nxg)); N = np.zeros((nyg, nxg))
        ii = ((gy[sel] - ex[2]) // G).astype(int); jj = ((gx[sel] - ex[0]) // G).astype(int)
        np.add.at(S, (ii, jj), p[sel]); np.add.at(N, (ii, jj), 1)
        M = np.where(N > 0, S / np.maximum(N, 1), np.nan)
        im = ax.imshow(M, origin="lower", extent=(ex[0] / 1e3, (ex[0] + nxg * G) / 1e3, ex[2] / 1e3, (ex[2] + nyg * G) / 1e3), cmap="viridis", vmin=0, vmax=0.3)
        cr, cc = np.nonzero(chan); ax.scatter(cc * f.res / 1e3, cr * f.res / 1e3, s=0.3, c="#3a7bd5", label="main channel (Bear Creek in the corridor)")
        for g in fin.to_crs(f.crs).geometry:
            for poly in getattr(g, "geoms", [g]):
                xx, yy = poly.exterior.xy
                ax.plot((np.asarray(xx) - f.left - 0.5 * f.cell) / 1e3, (np.asarray(yy) - f.bottom - 0.5 * f.cell) / 1e3, c="#d62728", lw=1.2)
        ax.plot([ix / 1e3], [iy / 1e3], ls="none", marker="*", ms=14, c="#d62728", mec="k", label="ignition point (WFIGS)")
        ax.set_title(f"{ttl}: {int(sel.sum())} houses"); ax.set_xlim(ex[0] / 1e3, ex[1] / 1e3); ax.set_ylim(ex[2] / 1e3, ex[3] / 1e3)
        ax.set_xlabel("km east (model grid)"); ax.set_aspect("equal")
    axs[0].set_ylabel("km north (model grid)"); from matplotlib.lines import Line2D
    axs[0].legend(handles=[Line2D([], [], c="#3a7bd5", label="main channel from the DEM (Bear Creek here)"), Line2D([], [], c="#d62728", label="final perimeter"),
                           Line2D([], [], ls="none", marker="*", ms=12, c="#d62728", mec="k", label="ignition point (WFIGS)")], loc="lower left", fontsize=8)
    cb = fig.colorbar(im, ax=axs, shrink=0.7); cb.set_label("model chance of loss, M5 (mean over houses in each 200 m square)")
    fig.suptitle("Almeda 2020, M5: model chance of loss for burned (left) and surviving (right) houses.\nOnly 2 of 8 seeds spread; both run far past the final perimeter (red), so p is low and flat everywhere.", y=0.98)
    fig.savefig(os.path.join(out, "fl0_almeda.png"), dpi=130, bbox_inches="tight")


if __name__ == "__main__":
    main()
