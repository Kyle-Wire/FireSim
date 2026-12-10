"""FAST-LOOP FL8 (diagnostic, no new run): where the Almeda FL2+3 runaway burns.

python scripts/fl8_almeda_runaway.py <data_root> <runs_root> <out_dir>

Runs: runs/fastloop/FL23/almeda_2020/fix/seed0-3 (M5 + --ign-snap 500 --creek-fuel 30 --creek-lines nhd). The grid is rebuilt
with the run's own fuels (A32 ads, then FL3 creek fuel), so FBFM40 classes are the ones the model burned.
- Burned area (km2, mean over the 4 seeds) by FBFM40 and by LANDFIRE 2016 EVT group (EVT_PHYS in LF16_EVT_200.csv:
  agriculture, developed, grass, shrub, forest, riparian, sparse, other), in 6-hour bins of arrival time, 0-72 h.
- Share of each seed's 72 h burn inside the observed final perimeter (perimeters/final.geojson); for the burn outside it,
  distance to the perimeter (quantiles) and area by compass octant (bearing from the perimeter's centroid).
- First hour each seed's burned area passes the final perimeter's area.
- HRRR 10 m wind (true east/north, as the model reads it, no gust share) at the ignition point, hourly, hours 0-35.
- The hold rule's event-end hour (H3; result.json hold_from).
- Chart: seed 1's arrival time with the final perimeter, NHD Bear Creek and TIGER I-5 (fl8_almeda_seed1.png).
"""
import csv, json, math, os, sys
import numpy as np

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
import a52_score as SC  # noqa: E402
from firesim.real import Fire  # noqa: E402

FZ = "almeda_2020"
GROUP = {"Agricultural": "agriculture", "Grassland": "grass", "Exotic Herbaceous": "grass", "Shrubland": "shrub", "Exotic Tree-Shrub": "shrub",
         "Conifer": "forest", "Hardwood": "forest", "Conifer-Hardwood": "forest", "Riparian": "riparian", "Sparsely Vegetated": "sparse"}


def evt_group(data, evt):
    m = {}
    for row in csv.DictReader(open(os.path.join(data, "_national", "landfire_frdb", "LF16_EVT_200.csv"))):
        ph = row["EVT_PHYS"]; m[int(row["VALUE"])] = GROUP.get(ph, "developed" if ph.startswith("Developed") or ph.startswith("Quarries") else "other")
    return np.vectorize(lambda v: m.get(int(v), "other"))(evt)


def main():
    data, runs, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
    import geopandas as gpd, shapely
    from rasterio.features import rasterize
    from rasterio.transform import from_origin
    from firesim.corridor import evt_grid
    base = os.path.join(runs, "fastloop", "FL23", FZ, "fix")
    res0 = json.load(open(os.path.join(base, "seed0", "result.json")))
    f = Fire(SC.cfg_path(FZ), data, res0["cell"])
    f.use_fuel_disturbance(res0["fuel_disturbance"], data); f.use_creek_fuel(res0["creek_fuel"]["dist_m"], data, "nhd")
    A = []
    for k in range(4):
        _, X, _ = SC.arrivals(os.path.join(base, f"seed{k}")); A.append(X[0])
    T = 72 * 60.0; km2 = f.res ** 2 / 1e6
    evt, _ = evt_grid(f); grp = evt_group(data, evt); fuel = f.fuel
    fin = gpd.read_file(os.path.join(f.dir, "perimeters", "final.geojson")).to_crs(f.crs)
    inside = rasterize(((g, 1) for g in fin.geometry), out_shape=fuel.shape, transform=from_origin(f.left, f.top, f.res, f.res), dtype="uint8")[::-1].astype(bool)
    fin_km2 = float(fin.area.sum() / 1e6)
    bins = list(range(0, 73, 6))
    def table(lab):
        anyb = np.any([X <= T for X in A], 0); keys = np.unique(lab[anyb]).tolist()
        t = {}
        for key in keys:
            row = []
            for b0, b1 in zip(bins[:-1], bins[1:]):
                row.append(float(np.mean([((X > b0 * 60) & (X <= b1 * 60) & (lab == key)).sum() * km2 for X in A])))
            t[str(key)] = dict(km2_by_6h=row, total=float(sum(row)))
        return dict(sorted(t.items(), key=lambda kv: -kv[1]["total"]))
    res = dict(runs="runs/fastloop/FL23/almeda_2020/fix/seed0-3", switches=dict(ign_snap=res0.get("ign_snap"), creek_fuel=res0.get("creek_fuel")),
               final_perimeter_km2=fin_km2, hold_from_hour_H3=res0.get("hold_from"), hours=res0["hours"], bins_h=bins,
               by_fbfm40=table(fuel), by_evt_group=table(grp))
    # inside / outside, distance and direction
    cy, cx = [float(v) for v in np.argwhere(inside).mean(0)]
    from scipy.ndimage import distance_transform_edt
    dout = distance_transform_edt(~inside) * f.res
    seeds = []
    for k, X in enumerate(A):
        b = X <= T; tot = b.sum() * km2
        o = b & ~inside; rr, cc = np.nonzero(o)
        brg = (np.degrees(np.arctan2(cc - cx, rr - cy)) + 360) % 360      # rows run north (row 0 = south), cols east
        octs = {n: float((((brg - i * 45 + 22.5) % 360) < 45).sum() * km2) for i, n in enumerate(["N", "NE", "E", "SE", "S", "SW", "W", "NW"])}
        hrs = [h for h in range(0, 73) if (X <= h * 60).sum() * km2 > fin_km2]
        seeds.append(dict(seed=k, burned_km2_72h=float(tot), inside_final_share=float((b & inside).sum() * km2 / max(tot, 1e-9)),
                          final_covered_share=float((b & inside).sum() / max(inside.sum(), 1)),
                          outside_km2=float(o.sum() * km2), outside_dist_m_q=[float(np.quantile(dout[o], q)) for q in (0.25, 0.5, 0.75, 0.95)] if o.any() else None,
                          outside_km2_by_octant=octs, first_hour_area_gt_final=hrs[0] if hrs else None,
                          area_km2_by_hour=[float((X <= h * 60).sum() * km2) for h in (3, 6, 12, 18, 24, 36, 48, 72)]))
    res["seeds"] = seeds
    # HRRR wind at the ignition point
    f.use_hrrr(gust_share=0.0); ix, iy = f.xy(f.cfg["ignition"]["lon"], f.cfg["ignition"]["lat"])
    W = []
    for h in range(36):
        u = f._hrrr_at(h, np.array([float(ix)]), np.array([float(iy)]))
        ue, vn = float(np.ravel(u[0])[0]), float(np.ravel(u[1])[0])
        W.append(dict(hour=h, utc=(f.t0 + __import__("datetime").timedelta(hours=h)).strftime("%m-%d %H:%M"), speed_ms=math.hypot(ue, vn),
                      from_deg=(math.degrees(math.atan2(-ue, -vn)) + 360) % 360))
    res["hrrr_10m_at_ignition"] = W
    json.dump(res, open(os.path.join(out, "fl8.json"), "w"), indent=1, default=float)
    chart(out, f, A[1], fin, inside, ix, iy)
    print(json.dumps({k: res[k] for k in ("final_perimeter_km2", "hold_from_hour_H3")}, default=float))
    for nm in ("by_evt_group", "by_fbfm40"):
        print(nm); [print("  %-12s total %7.1f  by 6h %s" % (k, v["total"], [round(x, 1) for x in v["km2_by_6h"]])) for k, v in list(res[nm].items())[:10]]
    for s in seeds:
        print(json.dumps(s, default=lambda x: round(x, 2)))
    for w in W:
        print(w["hour"], w["utc"], round(w["speed_ms"], 1), round(w["from_deg"]))


def chart(out, f, X, fin, inside, ix, iy):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    import geopandas as gpd
    H = np.where(X <= 72 * 60, X / 60.0, np.nan)
    rr, cc = np.nonzero(np.isfinite(H)); pad = 30
    r0, r1, c0, c1 = max(rr.min() - pad, 0), min(rr.max() + pad, H.shape[0] - 1), max(cc.min() - pad, 0), min(cc.max() + pad, H.shape[1] - 1)
    ext = (c0 * f.res / 1e3, (c1 + 1) * f.res / 1e3, r0 * f.res / 1e3, (r1 + 1) * f.res / 1e3)
    fig, ax = plt.subplots(figsize=(11, 10))
    im = ax.imshow(H[r0:r1 + 1, c0:c1 + 1], origin="lower", extent=ext, cmap="magma_r", vmin=0, vmax=72)
    def line(geoms, **kw):
        for g in geoms:
            for part in getattr(g, "geoms", [g]):
                xs, ys = (part.exterior.xy if part.geom_type == "Polygon" else part.xy)
                ax.plot((np.asarray(xs) - f.left - 0.5 * f.cell) / 1e3, (np.asarray(ys) - f.bottom - 0.5 * f.cell) / 1e3, **kw)
    nh = gpd.read_file(os.path.join(f.dir, "nhd", "nhd_flowline.geojson")).to_crs(f.crs); line(nh[nh["gnis_name"].astype(str) == "Bear Creek"].geometry, c="#1f77b4", lw=1.6)
    rd = gpd.read_file(os.path.join(f.dir, "roads", "tiger_primaryroads.gpkg")).to_crs(f.crs)
    line(rd[rd["FULLNAME"].astype(str).str.replace(" ", "").str.upper() == "I-5"].geometry, c="#2ca02c", lw=1.6)
    line(fin.geometry, c="#00bcd4", lw=2.2)
    ax.plot([ix / 1e3], [iy / 1e3], "w*", ms=16, mec="k")
    from matplotlib.lines import Line2D
    ax.legend(handles=[Line2D([], [], c="#00bcd4", lw=2.2, label="observed final perimeter (11 km²)"), Line2D([], [], c="#1f77b4", label="Bear Creek (NHD)"),
                       Line2D([], [], c="#2ca02c", label="I-5 (TIGER)"), Line2D([], [], ls="none", marker="*", ms=12, mfc="w", mec="k", label="reported ignition point")],
              loc="upper left", fontsize=9)
    cb = fig.colorbar(im, ax=ax, shrink=0.75); cb.set_label("hours after ignition when the model fire arrives (seed 1)")
    ax.set_xlabel("km east (model grid)"); ax.set_ylabel("km north (model grid)"); ax.set_aspect("equal")
    ax.set_title("Almeda 2020, FL2+3 seed 1: the model fire's spread over 72 h against the real final perimeter")
    fig.savefig(os.path.join(out, "fl8_almeda_seed1.png"), dpi=120, bbox_inches="tight")


if __name__ == "__main__":
    main()
