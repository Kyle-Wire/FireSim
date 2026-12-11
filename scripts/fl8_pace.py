"""FAST-LOOP FL8 reads (a) head distance against time and (c) fire in non-burnable / town cells. Saved Almeda seeds, no new run.

python scripts/fl8_pace.py <data_root> <runs_root> <out_dir>
Choices fixed before reading: corridor line as fl8_tiles.py (WFIGS point to the perimeter's Medford end); distances are along
that line, counted from Almeda Drive (the runs start 1.5 km behind it). Band = within 1 km of the line. Reach = 99th
percentile of the burned cells' distance along the line (not the single farthest cell). Width = area / reach length.
Reported towns = OpenStreetMap town points; reported times are press reports passed on by the coordinator, not checked here.
"""
import json, os, sys
import numpy as np
REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
import a52_score as SC  # noqa: E402
TOWNS = {"Talent": (42.2438, -122.7889, 2.0), "Phoenix": (42.2740, -122.8153, 4.0), "Medford south limit": (42.2888, -122.8400, 5.5)}


def main():
    data, runs, out = sys.argv[1:4]; ctx = SC.FireCtx("almeda_2020", data); f = ctx.fire
    import geopandas as gpd
    from scipy.spatial import cKDTree
    f.use_fuel_disturbance("ads", data); fuel0 = np.asarray(f.fuel).copy(); f.use_creek_fuel(30, data, "nhd"); fuel1 = np.asarray(f.fuel)
    xy = lambda la, lo: [float(np.ravel(v)[0]) for v in f.xy(lo, la)]; h = .5 * f.cell
    ix, iy = xy(f.cfg["ignition"]["lat"], f.cfg["ignition"]["lon"]); fin = gpd.read_file(os.path.join(f.dir, "perimeters", "final.geojson")).to_crs(f.crs)
    V = np.vstack([np.asarray(q.exterior.coords)[:, :2] for g in fin.geometry for q in getattr(g, "geoms", [g])]) - [f.left + h, f.bottom + h]
    d = V - [ix, iy]; far = d[np.argmax(np.hypot(*d.T))]; L = np.hypot(*far); ux, uy = far / L
    R, C = np.indices(fuel0.shape); X = (C + .5) * f.res - h; Y = (R + .5) * f.res - h
    pos = lambda x, y: ((x - ix) * ux + (y - iy) * uy, (x - ix) * uy - (y - iy) * ux); ax0 = pos(*xy(42.2120, -122.7141))[0]
    al, cr = pos(X, Y); al = (al - ax0) / 1e3; cr = cr / 1e3; band = np.abs(cr) <= 1.0; km2 = ctx.km2
    def shape(m):
        if m.sum() < 5: return None
        b = m & band; ahead = m & (al > 0)
        return dict(km2=float(m.sum() * km2), reach_km=float(np.quantile(al[m], .99)), reach_in_band_km=float(np.quantile(al[b], .99)) if b.sum() > 4 else None,
                    cross_p5_km=float(np.quantile(cr[m], .05)), cross_p95_km=float(np.quantile(cr[m], .95)), share_in_band=float(b.sum() / m.sum()))
    res = dict(along_zero="Almeda Drive", run_start_km=float(-ax0 / 1e3), medford_end_km=float((L - ax0) / 1e3), towns={}, outlines={}, runs={})
    for n, (la, lo, t) in TOWNS.items():
        a, c = pos(*xy(la, lo)); res["towns"][n] = dict(along_km=(a - ax0) / 1e3, cross_km=c / 1e3, reported_h=t)
    for o in ctx.outlines: res["outlines"][f"FEDS {o['hours']} h"] = shape(o["mask"])
    from rasterio.features import rasterize
    from rasterio.transform import from_origin
    res["outlines"]["WFIGS final"] = shape(rasterize(((g, 1) for g in fin.geometry), out_shape=fuel0.shape, transform=from_origin(f.left, f.top, f.res, f.res), dtype="uint8")[::-1].astype(bool))
    sets = {"M5": ("fastloop/FL9/almeda_2020/M5_noswitch_reruns", [1], fuel0), "FL2+3": ("fastloop/FL23/almeda_2020/fix", [0, 1, 2, 3], fuel1)}
    for lab, (p, ks, fu) in sets.items():
        S = []
        for k in ks:
            s = os.path.join(runs, p, f"seed{k}"); a = SC.arrivals(s)[1][0]; q = dict(seed=k, at={str(t): shape(a <= t * 60) for t in (2, 4, 4.15, 6, 12, 17.25)}, town_first_h={})
            for n, t in res["towns"].items():
                m = np.isfinite(a) & band & (np.abs(al - t["along_km"]) <= .25); q["town_first_h"][n] = float(a[m].min() / 60) if m.any() else None
            t1k = np.sort(a[np.isfinite(a)]); q["hours_to_1000_acres"] = float(t1k[int(4.047 / km2)] / 60)
            # (c) town and other non-burnable cells
            b = np.load(os.path.join(s, "buildings.npz"), allow_pickle=True); ti = np.where(b["lit_seed"][0], b["t_mean"], np.inf)
            r = np.clip(((b["y"] + h) // f.res).astype(int), 0, f.ny30 - 1); c = np.clip(((b["x"] + h) // f.res).astype(int), 0, f.nx30 - 1); nb = (fu[r, c] >= 91) & (fu[r, c] <= 99)
            q["nonburnable"] = {}
            for T in (17.25, 72):
                m = a <= T * 60; lit = ti <= T * 60; rr, cc = np.nonzero(m); tr = cKDTree(np.c_[(cc + .5) * f.res - h, (rr + .5) * f.res - h]); dist = tr.query(np.c_[b["x"], b["y"]][lit & nb])[0]
                q["nonburnable"][str(T)] = dict(burned_km2_in_91_99=float((m & (fu >= 91) & (fu <= 99)).sum() * km2), houses_lit=int(lit.sum()), houses_lit_in_91_99=int((lit & nb).sum()), houses_in_91_99=int(nb.sum()),
                                                lit_in_91_99_over_60m_from_fire=float((dist > 60).mean()) if len(dist) else None, over_150m=float((dist > 150).mean()) if len(dist) else None, dist_median_m=float(np.median(dist)) if len(dist) else None)
            S.append(q)
        res["runs"][lab] = S
    json.dump(res, open(os.path.join(out, "fl8_pace.json"), "w"), indent=1)
    fm = lambda v: "-" if v is None else f"{v:.1f}"; mean = lambda S, g: (lambda z: None if not z else float(np.mean(z)))([g(q) for q in S if g(q) is not None])
    print("run start", res["run_start_km"], "end", res["medford_end_km"], res["towns"]); print(json.dumps(res["outlines"], indent=1))
    for lab, S in res["runs"].items():
        for t in S[0]["at"]: print(lab, t, {w: fm(mean(S, lambda q: None if q["at"][t] is None else q["at"][t][w])) for w in ("km2", "reach_km", "reach_in_band_km", "cross_p5_km", "cross_p95_km", "share_in_band")}, [None if q["at"][t] is None else round(q["at"][t]["reach_in_band_km"] or -9, 1) for q in S])
        print(lab, "towns", [q["town_first_h"] for q in S], "1000 acres", [round(q["hours_to_1000_acres"], 1) for q in S])
        for T in ("17.25", "72"): print(lab, T, [q["nonburnable"][T] for q in S])


main()
