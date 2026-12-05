"""PROTOCOL-FIRE A46 (gridzip-lab physics/PROTOCOL-FIRE.md): town-fire readings per building for the house-level
compressor (gridzip-lab physics/fire_a46.py, libraries physlib.terms URBAN_A46 and CA_A46).

python scripts/a46_tables.py <data_root> <runs_root> [fire ...]

Rows: the A43 house tables (runs/a43_tables/<fire>.npz: population B, row order of scripts/a39_tables.py, the A40
pre-fire outlines where they exist). Written: runs/a46_tables/<fire>.npz (all rows) and, for the four DINS fires,
runs/a46_tables_ca/<fire>.npz (only rows joined to a CAL FIRE DINS inspection within 15 m, so the California pass never
reads the population-B extras, which have no inspection and are all undamaged). Columns: y, off_m5 (= the A39 offset,
M5 log-odds clipped at 1e-4), blk3, meta and the readings below. No coordinates, addresses, parcels or values.

Model buildings and their lighting: the saved M5 runs as A39 (calibration fires: the A35 run's buildings.npz; blind
fires: runs/a39_tables/<fire>_all.npz). p_j = share of the 8 seeds that lit building j; its arrival hour = floor of its
mean lighting minute / 60. A row's own model building (the nearest within 15 m, as A39 joins it) is left out of every
neighbour sum. Wind: the model's own 20-ft wind (Fire.wind, HRRR, gust share 0; m/s and direction blown toward).
Outlines: runs/a40_footprints (pre-fire: Microsoft for Marshall, East Troublesome, Almeda; Overture 2024-12 for Eaton,
Palisades), runs/a39_footprints (post-fire Overture) for Tubbs and Camp, which have no pre-fire file. A building's
outline = the nearest outline centroid within 15 m; none: the fire's median outline area. s = sqrt(area).
Height: H = 6.0 m for every building (h_filled = 1 on every row): no pre-fire height source is on this machine
(results/urban/FILL.md); FEMA USA Structures waits on the owner's word.

Readings (formulas as A46 states them; constants named there):
- gap_close, gap_far: 1[ssd_m < 4.3], 1[ssd_m > 9.0] (ssd_m = A39/A40's edge gap to the nearest other outline).
- dens100: outlines with centroid within 100 m, per ha (pi ha).
- nlit18, nlit100: sum of p_j over model buildings within 18 m / 100 m (centroid distance).
- raddose: sum of p_j 0.35 x 10,000 kW / (4 pi R^2), R clipped at 3 m, R < 100 m (kW m^-2);
  raddose_wood: 1[(q - 10)^1.6 x 3600 >= 6390], q = raddose.
- hamada: 1[gap to the nearest model building with p_j >= 0.5 < 1.15 (5 + 0.5 v_j)], gap = centroid distance -
  (s_i + s_j)/2 clipped at 0, v_j = 20-ft wind at j's cell in j's arrival hour.
- downwind: sum p_j cos(theta_ij)/R^2 / sum p_j/R^2 over lit j within 100 m (0 if none), theta_ij = angle between the
  wind at j (its cell, its arrival hour) and the bearing from j to the house.
- embers46: sum over lit j within 2.5 km of p_j 306.77 e^(0.1879 v_j) A_j f(x) g(y), x = downwind distance (> 0 only),
  y = crosswind offset, f = lognormal pdf (mu = ln(30 v_j), sigma = 0.3, v_j floored at 0.5 m/s), g = normal pdf (sd
  4.85 m): per m^2.
- psicrit: 0.211 / ((v + 0.073)(4.111 - v)) g cm^-2, v = midflame wind at the house = WAF x the 20-ft wind at its cell
  averaged over the first 24 h of the run (or the whole run if shorter), clipped to [0.1, 4.0] m/s. WAF as the model's
  (firesim/landscape.py): sheltered (GTR-266 eq. 12, crown ratio 0.4) where crown ratio x cc / 3 > 0.05 and canopy
  height > 0, else unsheltered with fuel depth 0.2 ft (FM9, the fuel U1b gives towns; my choice).
- lnS: ln U(2 m) / U(10 m open). Within 100 m: lambda_p = sum area / (pi 100^2), lambda_f = sum H s / (pi 100^2).
  Macdonald 1998: zd/H = 1 + 4.43^(-lambda_p) (lambda_p - 1); z0/H = (1 - zd/H) exp(-(0.5 x 1.2 / 0.4^2 x (1 - zd/H)
  lambda_f)^(-0.5)). Log law from 60 m to H, then Belcher, Jerram and Hunt 2003 below H: U(z) = U_H exp((z - H) /
  (2 beta^2 L_c)), beta = 0.3, L_c = (1 - lambda_p) H / (1.2 lambda_f). Open ground z0 = 0.03 m. lambda_p < 0.005:
  open-ground ratio (no buildings to speak of).
- leecav: 1[the house centroid lies in the lee cavity of an upwind outline within 60 m at the window-mean wind
  direction], building as a square of side s (W = L = s), L_r = 1.8 W / ((L/H)^0.3 (1 + 0.24 L/H)); inside = 0 <
  downwind distance - s/2 < L_r and |crosswind offset| < W/2.
- cc_ring: mean LANDFIRE canopy cover (fraction) of 30 m cells whose centre is 30 to 100 m from the house's cell.
California (runs/a46_tables_ca, DINS fields as recorded; blank and 'Unknown' -> the _unk indicator; a field blank on a
whole fire is constant there):
- roof_wood: Wood or Combustible; vent_unscr: Unscreened; win_single: Single Pane; deck_wood: Wood on grade or elevated;
  fence_comb: Combustible; eaves_unenc: Unenclosed; built08: year built >= 2008 (0 or blank -> unknown). Tubbs records
  a year on 22 of 6,023 structures, so built08 and built08_unk are set to 0 there (A46: the term runs on three fires).
"""
import json, os, sys
import numpy as np
REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
from scipy.spatial import cKDTree  # noqa: E402
from firesim.real import Fire  # noqa: E402
from a43_terms_tables import coords, CAL, BLIND  # noqa: E402

ORDER = ["marshall_2021", "east_troublesome_2020", "almeda_2020", "tubbs_2017", "camp_2018", "eaton_2025", "palisades_2025"]
DINS = ["tubbs_2017", "camp_2018", "eaton_2025", "palisades_2025"]
PRE = ["marshall_2021", "east_troublesome_2020", "almeda_2020", "eaton_2025", "palisades_2025"]
H = 6.0; FT = 0.3048


def model_buildings(fz, runs):
    if fz in CAL:
        m = json.loads(str(np.load(os.path.join(runs, "a35_tables", f"{fz}.npz"))["meta"]))
        b = np.load(os.path.join(runs, m["run"], "buildings.npz"), allow_pickle=True); run = m["run"]
    else:
        b = np.load(os.path.join(runs, "a39_tables", f"{fz}_all.npz"), allow_pickle=False); run = f"{fz}_M5_72h_ens"
    lit = b["lit_seed"].astype(bool)
    return b["x"].astype(float), b["y"].astype(float), lit.mean(0), b["t_mean"].astype(float), run


def outlines(fz, runs, fire):
    import geopandas as gpd
    src = "a40_footprints" if fz in PRE else "a39_footprints"
    g = gpd.read_file(os.path.join(runs, src, f"{fz}.gpkg"), layer="fp").to_crs(fire.crs)
    c = g.geometry.centroid
    return c.x.values - fire.left - 0.5 * fire.cell, c.y.values - fire.bottom - 0.5 * fire.cell, g.geometry.area.values, src


def heights(fz, data, runs, fire, ox, oy):
    """--heights: per outline, pre-fire height (m) and whether it was filled. Order: USGS 3DEP lidar
    (runs/a46_heights/<fire>_lidar.csv, scripts/lidar_heights.py), then FEMA USA Structures HEIGHT > 0 (NGA, 2012 imagery,
    data/<fire>/buildings_usast, scripts/usa_structures_clip.py; nearest centroid within 10 m), else 6.0 m filled."""
    import csv as _csv, geopandas as gpd
    n = len(ox); h = np.full(n, np.nan); src = np.full(n, "fill", dtype=object)
    p = os.path.join(runs, "a46_heights", f"{fz}_lidar.csv")
    if os.path.exists(p):
        for r in _csv.DictReader(open(p)):
            h[int(r["oid"])] = float(r["height_m"]); src[int(r["oid"])] = "lidar"
    q = os.path.join(data, fz, "buildings_usast", "usa_structures.gpkg")
    if os.path.exists(q):
        g = gpd.read_file(q, layer="fp", columns=["HEIGHT"]).to_crs(fire.crs); hv = np.asarray(g["HEIGHT"], float); g = g[hv > 0]
        if len(g):
            c = g.geometry.centroid; d, j = cKDTree(np.c_[c.x.values - fire.left - 0.5 * fire.cell, c.y.values - fire.bottom - 0.5 * fire.cell]).query(np.c_[ox, oy])
            m = np.isnan(h) & (d <= 10.0); h[m] = np.asarray(g["HEIGHT"], float)[j[m]]; src[m] = "usa_structures"
    fill = np.isnan(h); h[fill] = H
    share = {k: float(np.mean(src == k)) for k in ("lidar", "usa_structures", "fill")}
    print(fz, "heights", share, "median", float(np.median(h[~fill])) if (~fill).any() else None, flush=True)
    return np.clip(h, 2.0, 60.0), fill, dict(share_all_outlines=share, src=src)


def u1b_offset(fz, runs, fire, bx, by, hx, hy, jself, D):
    """A46 pass 2 offset: M5+U1b's log-odds per row from runs/<fire>_M5U1b_ens/buildings.npz (U1b runs were made with
    --house-survival 0.7121, so p_model holds S1). Calibration fires: the row's own model building's p_model. Blind fires:
    blind_score's rule as A39 applies it to M5: the model building within 15 m, else 0.7121 x the share of seeds reaching
    the row's 30 m cell within 72 h. Self-check: the same rule on the M5 run gives the table's M5 offset."""
    lo = lambda q: np.log(np.clip(q, 1e-4, 1 - 1e-4) / (1 - np.clip(q, 1e-4, 1 - 1e-4)))
    U = np.load(os.path.join(runs, f"{fz}_M5U1b_ens", "buildings.npz"), allow_pickle=True)
    assert len(U["x"]) == len(bx) and np.allclose(U["x"], bx) and np.allclose(U["y"], by), fz
    pu = U["p_model"].astype(float)
    if fz in CAL:
        assert np.all(jself >= 0)
        return lo(pu[jself]), dict(rule="own model building", m5_rows_matched=None)
    r30, c30 = cell(fire, hx, hy)
    def p_of(pb, run):
        A = [np.load(os.path.join(runs, run, f"arrival_seed{k}.npz"))["arrival_min"].astype(np.float64) for k in range(8)]
        reach = np.mean([X[r30, c30] <= 72 * 60 for X in A], 0)
        return np.where(jself >= 0, pb[np.maximum(jself, 0)], 0.7121 * reach)
    T = np.load(os.path.join(runs, "a39_tables", f"{fz}_all.npz"), allow_pickle=False)
    chk = float(np.mean(np.abs(lo(p_of(T["p"].astype(float), f"{fz}_M5_72h_ens")) - D["offset"]) < 1e-6))
    return lo(p_of(pu, f"{fz}_M5U1b_ens")), dict(rule="blind_score join (15 m, else 0.7121 x reach)", m5_rows_matched=chk)


def cell(fire, x, y):
    r = np.clip(((y + 0.5 * fire.cell) // fire.res).astype(int), 0, fire.ny30 - 1)
    c = np.clip(((x + 0.5 * fire.cell) // fire.res).astype(int), 0, fire.nx30 - 1)
    return r, c


def ln_shelter(lp, lf, Hm):
    """ln U(2 m)/U(10 m open), Macdonald 1998 + log law from 60 m + Belcher et al. 2003 below H (formulas in the doc)."""
    z0o = 0.03; open10 = np.log(10 / z0o) / np.log(60 / z0o); open2 = np.log(2 / z0o) / np.log(60 / z0o)
    out = np.full(len(lp), np.log(open2 / open10))
    k = lp >= 0.005
    if k.any():
        p, f, H = np.clip(lp[k], 0.005, 0.9), np.maximum(lf[k], 1e-4), Hm[k]
        zd = H * (1 + 4.43 ** (-p) * (p - 1)); z0 = H * (1 - zd / H) * np.exp(-(0.5 * 1.2 / 0.16 * (1 - zd / H) * f) ** -0.5)
        z0 = np.maximum(z0, 1e-4)
        UH = np.log(np.maximum(H - zd, 1e-3) / z0 + 1) / np.log((60 - zd) / z0 + 1)          # U_H / U_60 (+1: stays finite at H - zd ~ z0)
        Lc = (1 - p) * H / (1.2 * f); U2 = UH * np.exp((2.0 - H) / (2 * 0.09 * Lc))
        out[k] = np.log(np.maximum(U2, 1e-6) / open10)
    return out


def dins_join(fz, data, fire, hx, hy):
    import pyogrio
    cols = ["ROOFCONSTRUCTION", "VENTSCREEN", "WINDOWPANE", "DECKPORCHONGRADE", "DECKPORCHELEVATED", "FENCEATTACHEDTOSTRUCTURE", "EAVES", "YEARBUILT"]
    g = pyogrio.read_dataframe(os.path.join(data, fz, "damage", f"dins_{fz}.geojson"), columns=cols).to_crs(fire.crs)
    gx = g.geometry.x.values - fire.left - 0.5 * fire.cell; gy = g.geometry.y.values - fire.bottom - 0.5 * fire.cell
    d, j = cKDTree(np.c_[gx, gy]).query(np.c_[hx, hy]); ok = d <= 15.0
    s = lambda c: np.array([str(v).strip() for v in g[c].values], dtype=object)[j]
    unk = lambda v: np.isin(v, ["", "Unknown", "None", "nan"])
    roof, vent, win, d1, d2, fen, eav = (s(c) for c in cols[:7])
    yb = np.nan_to_num(np.asarray(g["YEARBUILT"].values, float), nan=0.0)[j]
    F = dict(roof_wood=np.isin(roof, ["Wood", "Combustible"]), roof_wood_unk=unk(roof), vent_unscr=vent == "Unscreened", vent_unscr_unk=unk(vent),
             win_single=win == "Single Pane", win_single_unk=unk(win), deck_wood=(d1 == "Wood") | (d2 == "Wood"), deck_wood_unk=unk(d1) & unk(d2),
             fence_comb=fen == "Combustible", fence_comb_unk=unk(fen), eaves_unenc=eav == "Unenclosed", eaves_unenc_unk=unk(eav),
             built08=yb >= 2008, built08_unk=yb < 1800)
    F = {k: v.astype(float) for k, v in F.items()}
    if np.mean(yb[ok] >= 1800) < 0.05:
        F["built08"][:] = 0.0; F["built08_unk"][:] = 0.0
    return ok, F, int(len(g))


def one(fz, data, runs):
    cfg = os.path.join(REPO, "fires", "blind" if fz in BLIND else "", f"{fz}.json")
    fire = Fire(cfg, data, 10.0); fire.use_fuel_disturbance("ads", data); fire.use_hrrr(gust_share=0.0)
    hx, hy, lab = coords(fz, data, runs, fire)
    D = np.load(os.path.join(runs, "a43_tables", f"{fz}.npz"), allow_pickle=False)
    assert len(D["y"]) == len(hx) and np.array_equal(D["y"].astype(float), lab), fz
    n = len(hx)
    bx, by, p, tm, run = model_buildings(fz, runs)
    ox, oy, oa, src = outlines(fz, runs, fire); otree = cKDTree(np.c_[ox, oy]); amed = float(np.median(oa))
    area_of = lambda x, y: (lambda d, j: np.where(d <= 15.0, oa[j], amed))(*otree.query(np.c_[x, y]))
    ha = area_of(hx, hy); hs = np.sqrt(ha)
    # self = nearest model building within 15 m
    btree = cKDTree(np.c_[bx, by]); dself, jself = btree.query(np.c_[hx, hy]); jself = np.where(dself <= 15.0, jself, -1)
    off_u1b, u1b_check = u1b_offset(fz, runs, fire, bx, by, hx, hy, jself, D)
    L = np.where(p > 0)[0]; lx, ly, lp = bx[L], by[L], p[L]; la = area_of(lx, ly); ls = np.sqrt(la)
    hours = int(fire.hours); lh = np.clip(np.floor(np.nan_to_num(tm[L], nan=0.0) / 60.0).astype(int), 0, hours - 1)
    lr, lc = cell(fire, lx, ly); hr, hc = cell(fire, hx, hy)
    lv = np.zeros(len(L)); lphi = np.zeros(len(L)); W = min(24, hours); ue = np.zeros(n); vn = np.zeros(n); usp = np.zeros(n)
    for h in range(hours):
        sp, to = fire.wind(h)
        k = lh == h
        if k.any(): lv[k] = sp[lr[k], lc[k]]; lphi[k] = to[lr[k], lc[k]]
        if h < W:
            s_ = sp[hr, hc]; a_ = to[hr, hc]; ue += s_ * np.cos(a_); vn += s_ * np.sin(a_); usp += s_
    usp /= W; hphi = np.arctan2(vn, ue)
    ltree = cKDTree(np.c_[lx, ly]); selfL = {int(j): i for i, j in enumerate(L)}
    sl = np.array([selfL.get(int(j), -1) for j in jself])                          # row's own model building, as an index into L
    nlit18 = np.zeros(n); nlit100 = np.zeros(n); rad = np.zeros(n); dwn = np.zeros(n); emb = np.zeros(n)
    hot = lp >= 0.5; hidx = np.where(hot)[0]; htree = cKDTree(np.c_[lx[hot], ly[hot]]) if hot.any() else None
    ham = np.zeros(n)
    if htree is not None:
        d2, j2 = htree.query(np.c_[hx, hy], k=2)
        jj = np.where(hidx[j2[:, 0]] == sl, j2[:, 1], j2[:, 0]); dd = np.where(hidx[j2[:, 0]] == sl, d2[:, 1], d2[:, 0])
        jj = np.minimum(jj, len(hidx) - 1); J = hidx[jj]
        gap = np.maximum(dd - 0.5 * (hs + ls[J]), 0.0); ham = (np.isfinite(dd) & (gap < 1.15 * (5 + 0.5 * lv[J]))).astype(float)
    C = 400
    for s0 in range(0, n, C):
        ii = np.arange(s0, min(s0 + C, n))
        nb = ltree.query_ball_point(np.c_[hx[ii], hy[ii]], 2500.0)
        cnt = np.array([len(v) for v in nb]); rows = np.repeat(ii, cnt); J = np.concatenate([np.asarray(v, int) for v in nb]) if cnt.sum() else np.zeros(0, int)
        keep = J != sl[rows]; rows, J = rows[keep], J[keep]
        dx = hx[rows] - lx[J]; dy = hy[rows] - ly[J]; R = np.hypot(dx, dy)
        c1, s1 = np.cos(lphi[J]), np.sin(lphi[J]); xd = dx * c1 + dy * s1; yc = -dx * s1 + dy * c1
        v = np.maximum(lv[J], 0.5); mu = np.log(30 * v); sg = 0.3
        f = np.where(xd > 0, np.exp(-(np.log(np.maximum(xd, 1e-3)) - mu) ** 2 / (2 * sg * sg)) / (np.maximum(xd, 1e-3) * sg * np.sqrt(2 * np.pi)), 0.0)
        g = np.exp(-yc ** 2 / (2 * 4.85 ** 2)) / (4.85 * np.sqrt(2 * np.pi))
        np.add.at(emb, rows, lp[J] * 306.77 * np.exp(0.1879 * lv[J]) * la[J] * f * g)
        m = R < 100.0; r_, J_, R_ = rows[m], J[m], R[m]
        np.add.at(nlit100, r_, lp[J_]); np.add.at(nlit18, r_[R_ < 18.0], lp[J_[R_ < 18.0]])
        Rc = np.maximum(R_, 3.0); np.add.at(rad, r_, lp[J_] * 0.35 * 10000.0 / (4 * np.pi * Rc ** 2))
        cos = np.where(R_ > 0, xd[m] / np.maximum(R_, 1e-6), 0.0); w = lp[J_] / Rc ** 2
        num = np.zeros(n); den = np.zeros(n); np.add.at(num, r_, w * cos); np.add.at(den, r_, w)
        dwn[ii] = np.where(den[ii] > 0, num[ii] / np.maximum(den[ii], 1e-30), 0.0)
    # outlines within 100 m: density, lambda_p, lambda_f; lee cavity within 60 m
    disc = np.pi * 100.0 ** 2; dens = np.zeros(n); lpn = np.zeros(n); lfn = np.zeros(n); lee = np.zeros(n)
    os_ = np.sqrt(oa); oh, ofill, hsrc = heights(fz, data, runs, fire, ox, oy) if HEIGHTS else (np.full(len(oa), H), np.ones(len(oa), bool), dict(src=np.full(len(oa), "fill", dtype=object)))
    lhn = np.zeros(n)
    for s0 in range(0, n, 2000):
        ii = np.arange(s0, min(s0 + 2000, n)); nb = otree.query_ball_point(np.c_[hx[ii], hy[ii]], 100.0)
        cnt = np.array([len(v) for v in nb]); rows = np.repeat(ii, cnt); J = np.concatenate([np.asarray(v, int) for v in nb]) if cnt.sum() else np.zeros(0, int)
        np.add.at(dens, rows, 1.0); np.add.at(lpn, rows, oa[J]); np.add.at(lfn, rows, oh[J] * os_[J]); np.add.at(lhn, rows, oh[J] * oa[J])
        dx = hx[rows] - ox[J]; dy = hy[rows] - oy[J]; R = np.hypot(dx, dy)
        c1, s1 = np.cos(hphi[rows]), np.sin(hphi[rows]); xd = dx * c1 + dy * s1; yc = -dx * s1 + dy * c1
        sj = os_[J]; hj = oh[J]; Lr = 1.8 * sj / ((sj / hj) ** 0.3 * (1 + 0.24 * sj / hj))
        inside = (R < 60.0) & (R > 1.0) & (xd - sj / 2 > 0) & (xd - sj / 2 < Lr) & (np.abs(yc) < sj / 2)
        np.maximum.at(lee, rows[inside], 1.0)
    Hm = np.where(lpn > 0, lhn / np.maximum(lpn, 1e-9), H)                                  # plan-area-weighted mean height within 100 m
    dens /= disc / 1e4; lpn /= disc; lfn /= disc
    lnS = ln_shelter(lpn, lfn, Hm)
    dh, jh = otree.query(np.c_[hx, hy]); hfill = np.where(dh <= 15.0, ofill[jh], True).astype(float)
    rsrc = np.where(dh <= 15.0, hsrc["src"][jh], "fill"); hown = np.where(dh <= 15.0, oh[jh], np.nan)
    hsrc = dict(share_all_outlines=hsrc.get("share_all_outlines"), house_rows={k: float(np.mean(rsrc == k)) for k in ("lidar", "usa_structures", "fill")},
                house_rows_real_height=dict(median=float(np.nanmedian(np.where(hfill == 0, hown, np.nan))) if (hfill == 0).any() else None,
                                            under_2m=float(np.mean(hown[hfill == 0] < 2.0)) if (hfill == 0).any() else None,
                                            over_30m=float(np.mean(hown[hfill == 0] > 30.0)) if (hfill == 0).any() else None))
    # midflame wind and psi_crit
    cc = np.asarray(fire.cc, float); cc = cc / (100.0 if cc.max() > 1.5 else 1.0); ch = np.asarray(fire.ch, float)
    ccv, chv = cc[hr, hc], ch[hr, hc]; ff = 0.4 * ccv / 3.0; hft = np.maximum(chv / FT, 1e-6)
    waf = np.where((ff > 0.05) & (chv > 0), 0.555 / (np.sqrt(np.maximum(ff * hft, 1e-12)) * np.log((20 + 0.36 * hft) / (0.13 * hft))),
                   1.83 / np.log((20 + 0.36 * 0.2) / (0.13 * 0.2)))
    vm = np.clip(usp * waf, 0.1, 4.0); psi = 0.211 / ((vm + 0.073) * (4.111 - vm))
    # canopy ring 30-100 m
    k = int(np.ceil(100 / fire.res)); oyy, oxx = np.mgrid[-k:k + 1, -k:k + 1]; rr = np.hypot(oyy, oxx) * fire.res; ring = (rr >= 30) & (rr <= 100)
    dr, dc = oyy[ring], oxx[ring]; R2 = hr[:, None] + dr[None, :]; C2 = hc[:, None] + dc[None, :]
    ok = (R2 >= 0) & (R2 < fire.ny30) & (C2 >= 0) & (C2 < fire.nx30)
    ccr = np.where(ok, cc[np.clip(R2, 0, fire.ny30 - 1), np.clip(C2, 0, fire.nx30 - 1)], 0.0).sum(1) / np.maximum(ok.sum(1), 1)
    cols = dict(y=D["y"].astype(float), off_m5=D["offset"].astype(float), blk3=D["blk3"], h_filled=hfill, h_src=np.select([rsrc == "lidar", rsrc == "usa_structures"], [0.0, 1.0], 2.0), h_mean100=Hm, off_u1b=off_u1b,
                gap_close=(D["ssd_m"] < 4.3).astype(float), gap_far=(D["ssd_m"] > 9.0).astype(float), dens100=dens, nlit18=nlit18, nlit100=nlit100,
                raddose=rad, raddose_wood=((np.maximum(rad - 10, 0) ** 1.6) * 3600 >= 6390).astype(float), hamada=ham, downwind=dwn, embers46=emb,
                psicrit=psi, lnS=lnS, leecav=lee, cc_ring=ccr)
    meta = dict(fire=fz, run=run, outlines=src, rows=n, destroyed=int(lab.sum()), model_buildings=int(len(bx)), lit_model_buildings=int(len(L)),
                height=(dict(source_share=hsrc, house_outline_filled=float(hfill.mean())) if HEIGHTS else "6.0 m assumed on every building (h_filled = 1)"), own_building_found=float(np.mean(jself >= 0)),
                house_outline_within_15m=float(np.mean(otree.query(np.c_[hx, hy])[0] <= 15.0)), wind_hours=hours, u1b_offset=u1b_check,
                means={k: float(np.mean(v)) for k, v in cols.items() if k not in ("y", "off_m5", "blk3")})
    os.makedirs(os.path.join(runs, OUT), exist_ok=True)
    np.savez_compressed(os.path.join(runs, OUT, f"{fz}.npz"), meta=json.dumps(meta), **cols)
    print(fz, json.dumps(meta), flush=True)
    if fz in DINS:
        okd, F, nd = dins_join(fz, data, fire, hx, hy)
        ca = {k: v[okd] for k, v in cols.items()}; ca.update({k: v[okd] for k, v in F.items()})
        mc = dict(meta, rows=int(okd.sum()), destroyed=int(lab[okd].sum()), dins_records=nd,
                  dins_fill={k: float(np.mean(v[okd])) for k, v in F.items()})
        os.makedirs(os.path.join(runs, OUT + "_ca"), exist_ok=True)
        np.savez_compressed(os.path.join(runs, OUT + "_ca", f"{fz}.npz"), meta=json.dumps(mc), **ca)
        print(fz, "CA rows", int(okd.sum()), "of", n, "destroyed", int(lab[okd].sum()), json.dumps(mc["dins_fill"]), flush=True)


HEIGHTS = "--heights" in sys.argv; OUT = "a46h_tables" if HEIGHTS else "a46_tables"

if __name__ == "__main__":
    argv = [a for a in sys.argv[1:] if not a.startswith("--")]; data, runs = argv[:2]
    for fz in (argv[2:] or ORDER):
        one(fz, data, runs)
