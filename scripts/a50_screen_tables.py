"""PROTOCOL-FIRE A50 (gridzip-lab physics/PROTOCOL-FIRE.md): batch screen readings per A45 cell and per A46 house.

python scripts/a50_screen_tables.py <data_root> <runs_root> [fire ...]
Writes runs/a50_cells/<fire>_{over,miss}.npz (A45 columns + gust_factor, wind_bias, aspect_sw, sun_inc (over side),
road_dist [, burned_10y, treated_10y when runs/a50_history/<fire>.npz exists]) and runs/a50_houses/<fire>.npz (A46 height
table columns + veg15, cc15, ln_area, nonres, occ_none, gust_factor, wind_bias, aspect_sw, road_dist).
Formulas and sources: A50 in PROTOCOL-FIRE. No outcome is read except A45's row self-check.
"""
import json, math, os, sys
from datetime import timedelta
import numpy as np

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
import a45_cell_tables as A45  # noqa: E402
from a46_tables import ORDER, cell, outlines  # noqa: E402
from a43_terms_tables import coords, BLIND  # noqa: E402
from firesim.real import Fire  # noqa: E402
from firesim import weather as wx  # noqa: E402
from firesim.landscape import thin_barriers  # noqa: E402
from scipy.ndimage import distance_transform_edt  # noqa: E402


def wind_fields(fire, hours):
    """Window means on the 30 m grid: gust factor (HRRR 10 m gust / speed) and ln(HRRR / station) 20-ft speed."""
    if not hasattr(fire, "H"): fire._weather()
    ny, nx = fire.ny30, fire.nx30; gsum = np.zeros((ny, nx)); bsum = np.zeros((ny, nx)); n = 0
    step = 20                                                                   # station IDW on Fire.wind's 600 m lattice
    X, Y = np.meshgrid((np.arange(0, nx, step) + 0.5 * step) * fire.res, (np.arange(0, ny, step) + 0.5 * step) * fire.res)
    fac = np.array([1.0 / 1.15 if s["kind"] == "asos" else 1.0 for s in fire.cfg["stations"]])
    up = lambda a: np.repeat(np.repeat(a, step, 0), step, 1)[:ny, :nx]
    for h in hours:
        g0 = fire._hrrr["g"]; fire._hrrr["g"] = 0.0; u0, _ = fire.wind(h); fire._hrrr["g"] = 1.0; u1, _ = fire.wind(h); fire._hrrr["g"] = g0
        gsum += u1 / np.maximum(u0, 0.1)
        sp = np.hypot(fire.H[:, h, 0], fire.H[:, h, 1]) * fac; ok = np.isfinite(sp)
        if ok.sum() == 0: continue
        st = wx.idw(sp[ok], fire.sx[ok], fire.sy[ok], X, Y)
        bsum += np.log(np.maximum(u0, 0.1) / np.maximum(up(st), 0.1)); n += 1
    return gsum / max(len(hours), 1), bsum / max(n, 1)


def terrain(fire):
    z = fire.elev; gy, gx = np.gradient(z, fire.res)                            # rows south-first: gy is d/dnorth
    aspect = np.degrees(np.arctan2(-gx, -gy)) % 360.0                           # compass direction the slope faces (grid north)
    slope = np.arctan(np.hypot(gx, gy))
    return aspect, slope, np.cos(np.radians(aspect - 225.0)) * np.sin(slope)


def road_dist(fire):
    thin, _ = thin_barriers(fire.fuel)
    return np.log1p(distance_transform_edt(~thin) * fire.res / 100.0)


def sun(t, lon, lat):
    """NOAA low-accuracy solar position: zenith and azimuth (deg) at UTC datetime t."""
    doy = t.timetuple().tm_yday; hr = t.hour + t.minute / 60.0
    g = 2 * math.pi / 365 * (doy - 1 + (hr - 12) / 24)
    eqt = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g) - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    dec = 0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g) + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g)
    ha = math.radians((hr * 60 + eqt + 4 * lon) / 4 - 180); la = math.radians(lat)
    cz = math.sin(la) * math.sin(dec) + math.cos(la) * math.cos(dec) * math.cos(ha); zen = math.acos(max(-1, min(1, cz)))
    az = math.degrees(math.atan2(math.sin(ha), math.cos(ha) * math.sin(la) - math.tan(dec) * math.cos(la))) + 180.0
    return math.degrees(zen), az % 360.0


def history(fz, runs):
    p = os.path.join(runs, "a50_history", f"{fz}.npz")
    if not os.path.exists(p): return None
    z = np.load(p); return {k: z[k] for k in ("burned_10y", "treated_10y")}


def cells(fz, data, runs):
    fire, run, A, t, mask, src = A45.setup(fz, data, runs)
    fire.use_hrrr(gust_share=0.0)
    B = [np.isfinite(a) & (a <= t) for a in A]
    over = np.concatenate([np.c_[np.flatnonzero(b.ravel()), np.full(int(b.sum()), s)] for s, b in enumerate(B)])
    mi = np.flatnonzero(mask.ravel()); miss = np.concatenate([np.c_[mi, np.full(len(mi), s)] for s in range(8)])
    rng = np.random.default_rng(45)
    pick = lambda Q: Q[np.sort(rng.choice(len(Q), min(A45.NMAX, len(Q)), replace=False))] if len(Q) else Q
    so, sm = pick(over), pick(miss)
    H = int(np.floor(t / 60.0)); hours = list(range(min(H, fire.hours - 1) + 1))
    gf, wb = wind_fields(fire, hours); aspect, slope, asw = terrain(fire); rd = road_dist(fire); hist = history(fz, runs)
    lon, lat = fire.cfg["ignition"]["lon"], fire.cfg["ignition"]["lat"]
    os.makedirs(os.path.join(runs, "a50_cells"), exist_ok=True); rep = {}
    for side, S, y in (("over", so, (~mask.ravel()[so[:, 0]]).astype(float)),
                       ("miss", sm, np.array([0.0 if B[s].ravel()[k] else 1.0 for k, s in sm]))):
        z = np.load(os.path.join(runs, "a45_tables", f"{fz}_{side}.npz"), allow_pickle=False)
        f = fire.fuel.ravel()[S[:, 0]]
        assert np.array_equal(z["y"], y) and np.array_equal(z["g_urban"], (f == 91).astype(float)) and np.array_equal(z["seed"], S[:, 1]), (fz, side)
        k = S[:, 0]; v = dict(gust_factor=gf.ravel()[k], wind_bias=wb.ravel()[k], aspect_sw=asw.ravel()[k], road_dist=rd.ravel()[k])
        if side == "over":
            si = np.zeros(len(S)); cache = {}
            for j, (q, s) in enumerate(S):
                tm = fire.t0 + timedelta(minutes=float(A[s].ravel()[q])); key = (tm.year, tm.month, tm.day, tm.hour, tm.minute // 10)
                if key not in cache: cache[key] = sun(tm, lon, lat)
                zen, az = cache[key]
                if zen >= 90: continue
                sl = slope.ravel()[q]; ci = math.cos(math.radians(zen)) * math.cos(sl) + math.sin(math.radians(zen)) * math.sin(sl) * math.cos(math.radians(az - aspect.ravel()[q]))
                si[j] = max(ci, 0.0)
            v["sun_inc"] = si
        if hist is not None:
            for kk in ("burned_10y", "treated_10y"): v[kk] = hist[kk].ravel()[k].astype(float)
        cols = {kk: z[kk] for kk in z.files}; cols.update(v)
        meta = json.loads(str(z["meta"])); meta["a50"] = dict(rows_found_again=True, history=hist is not None,
                                                             means={kk: float(np.mean(vv)) for kk, vv in v.items()})
        cols["meta"] = json.dumps(meta)
        np.savez_compressed(os.path.join(runs, "a50_cells", f"{fz}_{side}.npz"), **cols); rep[side] = meta["a50"]["means"]
    return rep


def houses(fz, data, runs):
    import geopandas as gpd
    from scipy.spatial import cKDTree
    cfg = os.path.join(REPO, "fires", "blind" if fz in BLIND else "", f"{fz}.json")
    fire = Fire(cfg, data, 10.0); fire.use_fuel_disturbance("ads", data); fire.use_hrrr(gust_share=0.0)
    hx, hy, lab = coords(fz, data, runs, fire)
    z = np.load(os.path.join(runs, "a46h_tables", f"{fz}.npz"), allow_pickle=False); meta = json.loads(str(z["meta"]))
    assert len(z["y"]) == len(hx) and np.array_equal(z["y"].astype(float), np.asarray(lab, float)), fz
    ox, oy, oa, _ = outlines(fz, runs, fire); dh, jh = cKDTree(np.c_[ox, oy]).query(np.c_[hx, hy])
    area = np.where(dh <= 15.0, oa[jh], float(np.median(oa))); rad = np.sqrt(area / np.pi)
    from firesim.landscape import BY_NUMBER
    burn = np.isin(fire.fuel, list(BY_NUMBER)) & (fire.fuel != 91); cc = fire.cc / (100.0 if fire.cc.max() > 1.5 else 1.0)
    k = fire.k; sub = (np.arange(-4, 5) + 0.5) * fire.cell                       # 10 m sub-cells out to about 45 m
    DX, DY = np.meshgrid(sub, sub); veg = np.zeros(len(hx)); ccm = np.zeros(len(hx))
    for i in range(len(hx)):
        m = np.hypot(DX, DY) <= rad[i] + 15.0
        px = hx[i] + DX[m]; py = hy[i] + DY[m]
        r = np.clip(((py + 0.5 * fire.cell) // fire.res).astype(int), 0, fire.ny30 - 1); c = np.clip(((px + 0.5 * fire.cell) // fire.res).astype(int), 0, fire.nx30 - 1)
        veg[i] = burn[r, c].mean(); ccm[i] = cc[r, c].mean()
    us = gpd.read_file(os.path.join(data, fire.cfg["folder"], "buildings_usast", "usa_structures.gpkg"), columns=["OCC_CLS"]).to_crs(fire.crs)
    ux = us.geometry.centroid.x.values - fire.left - 0.5 * fire.cell; uy = us.geometry.centroid.y.values - fire.bottom - 0.5 * fire.cell
    du, ju = cKDTree(np.c_[ux, uy]).query(np.c_[hx, hy]); hit = du <= 10.0
    occ = us["OCC_CLS"].astype(str).values[ju]
    hours = list(range(min(int(meta.get("wind_hours", 24)), fire.hours)))
    gf, wb = wind_fields(fire, hours); _, _, asw = terrain(fire); rd = road_dist(fire); r, c = cell(fire, hx, hy)
    v = dict(veg15=veg, cc15=ccm, ln_area=np.log(area), nonres=(hit & (occ != "Residential")).astype(float), occ_none=(~hit).astype(float),
             gust_factor=gf[r, c], wind_bias=wb[r, c], aspect_sw=asw[r, c], road_dist=rd[r, c])
    cols = {kk: z[kk] for kk in z.files}; cols.update(v)
    meta["a50"] = dict(means={kk: float(np.mean(vv)) for kk, vv in v.items()}, outline_within_15m=float(np.mean(dh <= 15.0)), usa_structures_within_10m=float(hit.mean()))
    cols["meta"] = json.dumps(meta)
    os.makedirs(os.path.join(runs, "a50_houses"), exist_ok=True)
    np.savez_compressed(os.path.join(runs, "a50_houses", f"{fz}.npz"), **cols)
    return meta["a50"]


if __name__ == "__main__":
    data, runs = sys.argv[1:3]; only = [a for a in sys.argv[3:] if not a.startswith("--")]
    for fz in (only or ORDER):
        if "--houses-only" not in sys.argv: print(fz, "cells", json.dumps(cells(fz, data, runs)), flush=True)
        if "--cells-only" not in sys.argv: print(fz, "houses", json.dumps(houses(fz, data, runs)), flush=True)
