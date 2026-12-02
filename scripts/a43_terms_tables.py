"""PROTOCOL-FIRE A43 step 2: the urban-fuel readings for the compressor, added to the A40-correction house tables.

python scripts/a43_terms_tables.py <data_root> <runs_root> [fire ...]

Reads runs/diag_tables/<fire>.npz (scripts/a39_tables.py: population B, one row per building, M5 offset, untimed
neighbour column nbr_any) and writes runs/a43_tables/<fire>.npz = the same columns plus:
- path91: share of the straight line from the ignition point to the building that lies on FBFM 91 (urban,
  non-burnable) cells, sampled every 15 m on the 30 m fuel grid as the model ran it (LANDFIRE FBFM40 after F1);
- pathU1: the same share counting only the FBFM 91 cells that A43's U1 would make burnable (LANDFIRE EVT named
  Developed-Low Intensity, Developed-Medium Intensity or Developed-Open Space, firesim/urban.py);
- path_m: the line's length (m); u1_m = pathU1 x path_m;
- wild_d_check: distance (m) from the building's 30 m cell to the nearest burnable non-urban cell (FBFM40 not 91-99),
  recomputed; the table's wild_d (house_table.py) is the same quantity and is the A35 term wildland_edge;
- r9: FM9 head rate (m/min) at the ignition cell, mean over the first 12 hours, from the model's own hourly wind (HRRR,
  20 ft) and dead moisture, through firesim.landscape.fields with no crown fire (one number per fire);
- t9_min = u1_m / r9: minutes an FM9 front would need to cross the U1 part of the line.
East Troublesome has no ignition point (the run starts from a mapped outline): its line starts at the config's point,
the start outline's centroid. Row order is rebuilt as a39_tables.py builds it and checked against the table's y.
No coordinates are written.
"""
import json, os, sys
import numpy as np
REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
from scipy.spatial import cKDTree  # noqa: E402
from scipy.ndimage import distance_transform_edt  # noqa: E402
from firesim.real import Fire  # noqa: E402
from firesim import urban as U  # noqa: E402
from firesim.fuel_disturbance import _read  # noqa: E402
from firesim.landscape import fields  # noqa: E402

CAL = ["marshall_2021", "tubbs_2017", "east_troublesome_2020", "camp_2018"]
BLIND = ["almeda_2020", "eaton_2025", "palisades_2025"]
NB = [91, 92, 93, 98, 99]


def coords(fz, data, runs, fire):
    """Building positions (m from the grid's south-west corner, solver convention) in the table's row order."""
    if fz in CAL:
        d = np.load(os.path.join(runs, "a35_tables", f"{fz}.npz")); m = json.loads(str(d["meta"]))
        b = np.load(os.path.join(runs, m["run"], "buildings.npz"), allow_pickle=True)
        return b["x"].astype(float), b["y"].astype(float), d["label"].astype(float)
    import blind_score as BS, geopandas as gpd, shapely
    fd = os.path.join(data, fire.cfg["folder"])
    T = np.load(os.path.join(runs, "a39_tables", f"{fz}_all.npz"), allow_pickle=False); bx, by = T["x"], T["y"]
    fin = gpd.read_file(os.path.join(fd, "perimeters", "final.geojson")).to_crs(fire.crs)
    g, _ = BS.damage(fz, fire, fd, data, fin.geometry)
    gx = g.geometry.x.values - fire.left - 0.5 * fire.cell; gy = g.geometry.y.values - fire.bottom - 0.5 * fire.cell
    inbox = (gx > 0) & (gy > 0) & (gx < fire.nx30 * fire.res) & (gy < fire.ny30 * fire.res)
    g, gx, gy = g[inbox], gx[inbox], gy[inbox]; lab = g["y"].values.astype(float)
    ex = np.zeros(0, int)
    if BS.FIRES[fz]["record"] == "dins":
        fu = shapely.union_all(fin.geometry.values); ring = shapely.difference(shapely.buffer(fu, 2000.0), fu)
        inring = shapely.contains(ring, shapely.points(bx + fire.left + 0.5 * fire.cell, by + fire.bottom + 0.5 * fire.cell))
        dr, _ = cKDTree(np.c_[gx, gy]).query(np.c_[bx, by], distance_upper_bound=15.0)
        ex = np.where(inring & ~np.isfinite(dr))[0]
    return np.r_[gx, bx[ex]], np.r_[gy, by[ex]], np.r_[lab, np.zeros(len(ex))]


def path_shares(fire, x, y, ox, oy, masks, step=15.0, chunk=4000):
    L = np.hypot(x - ox, y - oy); n = np.maximum(np.ceil(L / step).astype(int), 1); out = [np.zeros(len(x)) for _ in masks]
    for s in range(0, len(x), chunk):
        sl = slice(s, s + chunk); nmax = int(n[sl].max()) + 1
        t = np.linspace(0, 1, nmax)[None, :]
        valid = np.arange(nmax)[None, :] <= n[sl][:, None]
        # resample each line at its own step: t_k = k / n_i for k <= n_i
        tk = np.minimum(np.arange(nmax)[None, :] / n[sl][:, None], 1.0)
        px = ox + (x[sl][:, None] - ox) * tk; py = oy + (y[sl][:, None] - oy) * tk
        r = np.clip(((py + 0.5 * fire.cell) // fire.res).astype(int), 0, fire.ny30 - 1); c = np.clip(((px + 0.5 * fire.cell) // fire.res).astype(int), 0, fire.nx30 - 1)
        for k, m in enumerate(masks):
            out[k][sl] = (m[r, c] & valid).sum(1) / valid.sum(1)
    return L, out


def one(fz, data, runs):
    cfg = os.path.join(REPO, "fires", "blind" if fz in BLIND else "", f"{fz}.json")
    fire = Fire(cfg, data, 10.0); fire.use_fuel_disturbance("ads", data); fire.use_hrrr(gust_share=0.0)
    fuel = np.asarray(fire.fuel)
    evt = _read(fire, U._evt_raster(fire)); names = U._names(data)
    m91 = fuel == 91; mu1 = U.town_mask(fuel, evt, names)
    x, y, lab = coords(fz, data, runs, fire)
    D = np.load(os.path.join(runs, "diag_tables", f"{fz}.npz"), allow_pickle=False)
    assert len(D["y"]) == len(x) and np.array_equal(D["y"].astype(float), lab), (fz, len(D["y"]), len(x))
    ox, oy = fire.xy(fire.cfg["ignition"]["lon"], fire.cfg["ignition"]["lat"])
    L, (s91, su1) = path_shares(fire, x, y, float(ox), float(oy), [m91, mu1])
    wild = ~np.isin(fuel, NB); wd = distance_transform_edt(~wild) * fire.res
    r = np.clip(((y + 0.5 * fire.cell) // fire.res).astype(int), 0, fire.ny30 - 1); c = np.clip(((x + 0.5 * fire.cell) // fire.res).astype(int), 0, fire.nx30 - 1)
    ir, ic = int((oy + 0.5 * fire.cell) // fire.res), int((ox + 0.5 * fire.cell) // fire.res)
    rates = []
    for h in range(12):
        sp, to = fire.wind(h); mo = fire.moist[h]
        F = fields(np.full((1, 1), 9), mo, sp[ir, ic], to[ir, ic], 0.0, 0.0, crown=False)
        rates.append(float(np.asarray(F["rate"]).ravel()[0]))
    r9 = float(np.mean(rates)); u1m = su1 * L
    cols = {k: D[k] for k in D.files}
    cols.update(path91=s91, pathU1=su1, path_m=L, u1_m=u1m, wild_d_check=wd[r, c], t9_min=u1m / max(r9, 1e-6), r9=np.full(len(x), r9))
    meta = json.loads(str(D["meta"])); meta.update(a43=dict(r9_m_per_min=r9, r9_hourly=rates, origin="ignition point" if fz != "east_troublesome_2020" else "start outline centroid (no ignition point)",
                                                            fm9_cells=int(mu1.sum()), fbfm91_cells=int(m91.sum()), evt_raster=os.path.basename(U._evt_raster(fire))))
    cols["meta"] = json.dumps(meta)
    os.makedirs(os.path.join(runs, "a43_tables"), exist_ok=True)
    np.savez_compressed(os.path.join(runs, "a43_tables", f"{fz}.npz"), **cols)
    agree = float(np.mean(np.abs(wd[r, c] - D["wild_d"]) < 1.0))
    print(fz, "rows", len(x), "r9", round(r9, 2), "path91 mean", round(float(s91.mean()), 3), "pathU1 mean", round(float(su1.mean()), 3),
          "t9 median min", round(float(np.median(u1m / max(r9, 1e-6))), 1), "wild_d agrees", round(agree, 4), flush=True)


if __name__ == "__main__":
    data, runs = sys.argv[1:3]
    for fz in (sys.argv[3:] or CAL + BLIND):
        one(fz, data, runs)
