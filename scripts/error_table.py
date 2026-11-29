"""Error tables of one finished run, for the compressor (gridzip-lab physics/PROTOCOL-FIRE.md, amendment A14).

python scripts/error_table.py <fire.json> <data root> <run folder> --out <table.npz>

Reads the run's result.json, arrival_seed0.npz and buildings.npz, the fire's outlines and satellite passes, and the
same inputs the model read. Writes one npz with three tables on a 300 m lattice:
  t12_*  points the record or the model shows burned by the last outline (T1 arrival and T2 reach)
  t3_*   300 m blocks with at least 5 scored buildings (no coordinates, addresses or parcel facts; a 3 km block id only)
For a fire that starts from an outline (config key "start", A18) distance, bearing and the straight-line columns are
measured from the outline's nearest edge cell, and points and blocks inside the start outline are left out.
Provenance: written fresh. Scoring only: nothing here feeds back into the model.
"""
import argparse
import json
import os
import sys
from datetime import timedelta

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from firesim.landscape import thin_barriers  # noqa: E402
from firesim.real import Fire  # noqa: E402

EMBER_L = (100.0, 300.0, 1000.0, 3000.0)
EMBER_FAR = (1000.0, 3000.0, 6000.0, 10000.0)             # A31: far-reach weights (m)


def solar_elevation(lat, lon, t_utc):
    """Sun elevation (deg, no refraction) from the NOAA GML "General Solar Position Calculations" equations
    (fractional year, equation of time, declination, true solar time, hour angle). t_utc: aware datetime in UTC."""
    import math
    doy = t_utc.timetuple().tm_yday; hr = t_utc.hour + t_utc.minute / 60.0 + t_utc.second / 3600.0
    leap = 366 if (t_utc.year % 4 == 0 and (t_utc.year % 100 != 0 or t_utc.year % 400 == 0)) else 365
    g = 2 * math.pi / leap * (doy - 1 + (hr - 12) / 24)
    eqt = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g) - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    dec = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g) + 0.000907 * math.sin(2 * g)
           - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    tst = hr * 60 + eqt + 4 * lon                             # minutes, UTC so no time-zone term
    ha = math.radians(tst / 4 - 180); la = math.radians(lat)
    cz = math.sin(la) * math.sin(dec) + math.cos(la) * math.cos(dec) * math.cos(ha)
    return 90.0 - math.degrees(math.acos(max(-1.0, min(1.0, cz))))
GAP_D = (3.0, 5.0, 7.5, 10.0, 15.0, 20.0, 30.0)
GROUPS = {"grass": (101, 109), "shrub": (121, 149), "timber": (161, 204), "nonburn": (91, 99)}   # Scott and Burgan 2005 fuel model numbers


def observed_arrival(fire, T):
    """Earliest time (min) each 30 m cell is shown burned by an outline or a satellite pass (detection within 190 m)."""
    from scipy.ndimage import maximum_filter
    obs = np.full((fire.ny30, fire.nx30), np.inf); t_end = 0.0
    for mins, m, _ in fire.perimeters():
        if mins <= T + 1e-6:
            obs = np.minimum(obs, np.where(m, mins, np.inf)); t_end = max(t_end, mins)
    for mins, dr, dc in fire.detections():
        m = np.zeros(obs.shape, bool); m[dr, dc] = True
        obs = np.minimum(obs, np.where(maximum_filter(m, size=13), mins, np.inf))
    return obs, (t_end or T)


def hourly(fire, rows, cols, n_hours, has850, has700=False):
    """Per hour and point: 10 m speed (m/s), wind angle (solver frame, blown toward), 850 hPa speed and angle, and
    (A24) the 700 hPa speed."""
    u = np.zeros((n_hours, len(rows))); to = np.zeros_like(u); ua = np.full_like(u, np.nan); toa = np.full_like(u, np.nan); u7 = np.full_like(u, np.nan)
    for h in range(n_hours):
        sp, a = fire.wind(h); u[h] = sp[rows, cols] * 1.15; to[h] = a[rows, cols]          # 20 ft back to 10 m
        if has850:
            sp, a = fire.wind(h, level="850"); ua[h] = sp[rows, cols]; toa[h] = a[rows, cols]
        if has700:
            u7[h] = fire.wind(h, level="700")[0][rows, cols]
    return u, to, ua, toa, u7


def columns(fire, rows, cols, t_obs, t_end, hrrr_path):
    """Term inputs at 30 m cells (rows, cols). Suffix _to: over the hours before the observed arrival (the whole
    window where there is none); _all: over the whole window to the last outline."""
    from scipy.ndimage import distance_transform_edt
    res = fire.res; n = len(rows); out = {}
    n_all = int(np.clip(np.ceil(t_end / 60.0), 1, fire.hours))
    n_to = np.where(np.isfinite(t_obs), np.clip(np.ceil(t_obs / 60.0), 1, n_all), n_all).astype(int)
    has850 = "ue850" in getattr(fire, "_hrrr", {}); has700 = "ue700" in getattr(fire, "_hrrr", {})
    u, to, ua, toa, u7 = hourly(fire, rows, cols, n_all, has850, has700)
    hh = np.arange(n_all)[:, None]
    lon0 = fire.cfg["ignition"]["lon"]
    solar = (fire.t0.hour + fire.t0.minute / 60.0 + np.arange(n_all) + 0.5 + lon0 / 15.0) % 24.0
    night = ((solar < 6.0) | (solar >= 18.0)).astype(float)[:, None] * np.ones((1, n))
    crew = ((np.arange(n_all) >= 9)[:, None] & (night < 0.5)).astype(float)
    ig_r, ig_c = [v // fire.k for v in fire.ignitions()[0][:2]]
    if fire.cfg.get("start"):                                   # A18 outline start: measure from the outline's nearest edge cell
        sm = fire.start_mask()
        _, (er, ec) = distance_transform_edt(~sm, return_indices=True)
        ig_r, ig_c = er[rows, cols], ec[rows, cols]
    ig_r = np.broadcast_to(ig_r, rows.shape); ig_c = np.broadcast_to(ig_c, rows.shape)
    dy = (rows - ig_r) * res; dx = (cols - ig_c) * res
    dist = np.maximum(np.hypot(dx, dy), res); bearing = np.arctan2(dy, dx)
    moist = np.array([fire.moist[h][0] for h in range(n_all)])[:, None] * np.ones((1, n))
    rh = np.array([fire.met[h][1] for h in range(n_all)])[:, None] * np.ones((1, n))

    def descent(D):                                             # fall of the ground along the 850 hPa wind over D metres
        z0 = fire.elev[rows, cols]; d = np.zeros((n_all, n))
        for h in range(n_all):
            r2 = np.clip(np.rint(rows - D * np.sin(toa[h]) / res), 0, fire.ny30 - 1).astype(int)
            c2 = np.clip(np.rint(cols - D * np.cos(toa[h]) / res), 0, fire.nx30 - 1).astype(int)
            d[h] = fire.elev[r2, c2] - z0
        return d

    series = dict(u10=u, calm=(u < 2.0).astype(float), night=night, crew=crew, moist=moist, rh=rh,
                  run=u * np.cos(to - bearing[None, :]))
    if has850:
        series.update(u850=ua, lee1=descent(1000.0), lee5=descent(5000.0))
    if has700:                                                  # A24: 700 hPa, above the ground at every fire here
        series.update(u700=u7)
    for suf, nn in (("_to", n_to), ("_all", np.full(n, n_all))):
        w = (hh < nn[None, :]).astype(float); ws = w.sum(0)
        for k, v in series.items():
            out[k + suf] = (v * w).sum(0) * (1.0 if k == "crew" else 1.0 / ws)
        out["run" + suf] = out["run" + suf] / np.maximum(out["u10" + suf], 0.1)
    out["dist"] = dist
    # ---- along the straight line from the ignition
    cls = {k: (fire.fuel >= lo) & (fire.fuel <= hi) for k, (lo, hi) in GROUPS.items()}; cls["developed"] = fire.fuel == 91
    t2 = fire.tan ** 2
    line = {k: np.zeros(n) for k in list(cls) + ["canopy", "slope_run", "slope_any"]}
    for i in range(n):
        m = int(max(abs(rows[i] - ig_r[i]), abs(cols[i] - ig_c[i]))) + 1
        yy = np.rint(np.linspace(ig_r[i], rows[i], m)).astype(int); xx = np.rint(np.linspace(ig_c[i], cols[i], m)).astype(int)
        for k in cls:
            line[k][i] = cls[k][yy, xx].mean()
        line["canopy"][i] = fire.cc[yy, xx].mean()
        line["slope_run"][i] = (t2[yy, xx] * np.cos(fire.upslope[yy, xx] - bearing[i])).mean()
        line["slope_any"][i] = t2[yy, xx].mean()
    out.update({"line_" + k: v for k, v in line.items()})
    # ---- embers: canopy fuel upwind (whole-window mean 10 m wind) weighted exp(-x / L)
    ux = (u * np.cos(to)).mean(0); uy = (u * np.sin(to)).mean(0); ang = np.arctan2(uy, ux)
    canopy = (fire.cbd > 0).astype(float)
    xs = np.arange(res, 3 * max(EMBER_L) + res, res)
    rr = np.clip(np.rint(rows[:, None] - xs[None, :] * np.sin(ang)[:, None] / res), 0, fire.ny30 - 1).astype(int)
    cc = np.clip(np.rint(cols[:, None] - xs[None, :] * np.cos(ang)[:, None] / res), 0, fire.nx30 - 1).astype(int)
    up = canopy[rr, cc]
    out["ember"] = np.stack([(up * np.exp(-xs / L)).sum(1) / np.exp(-xs / L).sum() for L in EMBER_L], 1)
    # ---- roads, terrain against the weather model's terrain
    thin = thin_barriers(fire.fuel)[0]
    out["road_dist"] = distance_transform_edt(~thin)[rows, cols] * res if thin.any() else np.full(n, np.nan)
    out["elev"] = fire.elev[rows, cols]
    d = np.load(hrrr_path) if hrrr_path and os.path.exists(hrrr_path) else None
    if d is not None and "hgt_m" in d.files and getattr(fire, "_hrrr", None):
        hg = d["hgt_m"]; hg = hg[0] if hg.ndim == 3 else hg
        fire._hrrr["tri"].values = hg.ravel()[:, None].astype(np.float64)
        out["dz_model"] = out["elev"] - fire._hrrr["tri"]((cols + 0.5) * res, (rows + 0.5) * res)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cfg"); ap.add_argument("data"); ap.add_argument("run"); ap.add_argument("--out", required=True)
    ap.add_argument("--step", type=int, default=10, help="lattice step in 30 m cells (10 = 300 m)")
    ap.add_argument("--r-ref", type=float, help="protocol A28: R_ref (m/min); adds t12_ember_mass = upwind ln(I_n,E2 / I_n,E1)")
    a = ap.parse_args()
    res = json.load(open(os.path.join(a.run, "result.json")))
    fire = Fire(a.cfg, a.data, res["cell"])
    if res.get("fuel_disturbance"):                              # A32: the run's own fuels
        fire.use_fuel_disturbance(res["fuel_disturbance"], a.data)
    hrrr_path = os.path.join(fire.dir, "weather", "hrrr_f00.npz")
    if res["wind_source"] == "hrrr":
        fire.use_hrrr(gust_share=res["gust_share"])
    if res.get("crown_rate", "r91") != "r91":                   # A27: tables from runs with another crown rate or the hold use the run's own fields
        fire.use_crown_rate(res["crown_rate"])
    if res.get("hold_flame") is not None:
        fire.use_hold(res["hold_flame"], res.get("hold_from") or 0)
    T = res["hours"] * 60.0
    a30 = np.load(os.path.join(a.run, "arrival_seed0.npz"))["arrival_min"].astype(np.float64)
    obs, t_end = observed_arrival(fire, T)
    s = a.step
    R, C = np.meshgrid(np.arange(s // 2, fire.ny30, s), np.arange(s // 2, fire.nx30, s), indexing="ij")
    R, C = R.ravel(), C.ravel()
    keep = ((obs[R, C] <= t_end) | (a30[R, C] <= t_end)) & (fire.fuel[R, C] != 98)
    start = fire.start_mask() if fire.cfg.get("start") else None   # A18: points inside the start outline are left out
    if start is not None:
        keep &= ~start[R, C]
    R, C = R[keep], C[keep]
    out = {"t12_" + k: v for k, v in columns(fire, R, C, obs[R, C], t_end, hrrr_path).items()}
    bx, by, p_model, label = (np.load(os.path.join(a.run, "buildings.npz"))[k] for k in ("x", "y", "p_model", "label"))
    b30r = np.clip(np.rint(by / fire.res - 0.5 + 0.5 * fire.cell / fire.res), 0, fire.ny30 - 1).astype(int)
    b30c = np.clip(np.rint(bx / fire.res - 0.5 + 0.5 * fire.cell / fire.res), 0, fire.nx30 - 1).astype(int)
    from scipy.ndimage import uniform_filter
    cnt = np.zeros((fire.ny30, fire.nx30)); np.add.at(cnt, (b30r, b30c), 1.0)
    near = uniform_filter(cnt, size=7, mode="constant") * 49.0   # buildings within about 100 m (a 210 m box)
    fl = np.full(len(R), np.nan); tm = a30[R, C]                # A22: the model's head-fire flame length (m) in the hour it arrived
    for h in np.unique(np.floor(tm[np.isfinite(tm)] / 60.0).astype(int)):
        ii = np.isfinite(tm) & (np.floor(np.where(np.isfinite(tm), tm, 0) / 60.0).astype(int) == h)
        fl[ii] = fire.coarse(int(h), wind_scale=res.get("wind_scale", 1.0))["flame"][R[ii], C[ii]]
    out["t12_flame_arr"] = fl
    from wind_event import cut_hour                              # A24: box 10 m wind in the hour the model arrived, and the wind event's end
    box10 = np.array([float(fire.wind(h)[0].mean()) * 1.15 for h in range(fire.hours)])
    cut, _, _ = cut_hour(box10)
    hm = np.where(np.isfinite(tm), np.clip(np.floor(np.where(np.isfinite(tm), tm, 0) / 60.0), 0, fire.hours - 1), -1).astype(int)
    out["t12_u10_marr"] = np.where(hm >= 0, box10[np.maximum(hm, 0)], np.nan)
    fmax = np.zeros(len(R))                                     # A23: largest head-fire surface intensity in the window (kW/m), and the canopy there
    for h in range(int(np.clip(np.ceil(t_end / 60.0), 1, fire.hours))):
        fmax = np.maximum(fmax, fire.coarse(h, wind_scale=res.get("wind_scale", 1.0), crown=False)["fli"][R, C])
    out.update(t12_fli_max=fmax, t12_cbh=np.asarray(fire.cbh)[R, C], t12_cbd=np.asarray(fire.cbd)[R, C])
    out["t12_fbfm"] = np.asarray(fire.fuel)[R, C].astype(np.int16)      # A26: Scott and Burgan fuel model at each point
    # A27: how many more embers the model threw upwind of each point because the crown rate, not the fuel burned, set the
    # number: per 30 m cell ln(fli / fli_ember) in the hour the model arrived there (0 where it did not crown), summed upwind
    # along the window-mean 20 ft wind with weight exp(-x / L), as the ember column
    xg = np.zeros((fire.ny30, fire.nx30)); ok_ = np.isfinite(a30) & (a30 <= t_end); hh = np.floor(np.where(ok_, a30, 0.0) / 60.0).astype(int)
    xm = np.zeros((fire.ny30, fire.nx30))                       # A28: ln(I_n,E2 / I_n,E1) = ln(R_ref / R_surface), 0 under fli_min
    xcr = np.zeros((fire.ny30, fire.nx30))                      # A31: 1 where the model torched the cell (kind >= 2) in the hour it arrived
    for h in np.unique(hh[ok_]):
        F_ = fire.coarse(int(min(h, fire.hours - 1)), wind_scale=res.get("wind_scale", 1.0)); m_ = ok_ & (hh == h)
        xcr[m_] = (F_["kind"] >= 2)[m_]
        with np.errstate(divide="ignore", invalid="ignore"):
            v_ = np.where((F_["fli"] > 0) & (F_["fli_ember"] > 0), np.log(np.maximum(F_["fli"], 1e-9) / np.maximum(F_["fli_ember"], 1e-9)), 0.0)
            if a.r_ref:
                w_ = np.where((F_["fli"] >= 500.0) & (F_["fli_ember"] > 0) & (F_["hpa_ember"] > 0),
                              np.log(np.maximum(F_["hpa_ember"], 1e-9) * a.r_ref / 60.0 / np.maximum(F_["fli_ember"], 1e-9)), 0.0)
                xm[m_] = w_[m_]
        xg[m_] = v_[m_]
    ux = np.zeros(len(R)); uy = np.zeros(len(R))
    for h in range(fire.hours):
        sp_, a_ = fire.wind(h); ux += sp_[R, C] * np.cos(a_[R, C]); uy += sp_[R, C] * np.sin(a_[R, C])
    ang = np.arctan2(uy, ux)
    xs = np.arange(fire.res, 3 * max(EMBER_L) + fire.res, fire.res)
    rr = np.clip(np.rint(R[:, None] - xs[None, :] * np.sin(ang)[:, None] / fire.res), 0, fire.ny30 - 1).astype(int)
    cc = np.clip(np.rint(C[:, None] - xs[None, :] * np.cos(ang)[:, None] / fire.res), 0, fire.nx30 - 1).astype(int)
    up = xg[rr, cc]
    out["t12_ember_xs"] = np.stack([(up * np.exp(-xs / L)).sum(1) / np.exp(-xs / L).sum() for L in EMBER_L], 1)
    out["t12_ember_xs_here"] = xg[R, C]
    # A31: far reach. Canopy upwind (as `ember`) and the share of cells the model torched upwind, both along the same
    # window-mean wind with weight exp(-x / L), L = 1, 3, 6, 10 km (EMBER_FAR, in meta as ember_far_L)
    xf = np.arange(fire.res, 3 * max(EMBER_FAR) + fire.res, fire.res); out_f = {}
    for name, grid in (("t12_ember_far", (np.asarray(fire.cbd) > 0).astype(float)), ("t12_crown_far", xcr)):
        acc = np.zeros((len(R), len(EMBER_FAR))); wsum = np.array([np.exp(-xf / L).sum() for L in EMBER_FAR])
        for k0 in range(0, len(xf), 200):                       # in blocks of 200 steps to keep memory small
            xk = xf[k0:k0 + 200]
            r_ = np.clip(np.rint(R[:, None] - xk[None, :] * np.sin(ang)[:, None] / fire.res), 0, fire.ny30 - 1).astype(int)
            c_ = np.clip(np.rint(C[:, None] - xk[None, :] * np.cos(ang)[:, None] / fire.res), 0, fire.nx30 - 1).astype(int)
            v = grid[r_, c_]
            acc += np.stack([(v * np.exp(-xk / L)).sum(1) for L in EMBER_FAR], 1)
        out_f[name] = acc / wsum
    out.update(out_f)
    if a.r_ref:
        upm = xm[rr, cc]
        out["t12_ember_mass"] = np.stack([(upm * np.exp(-xs / L)).sum(1) / np.exp(-xs / L).sum() for L in EMBER_L], 1)
        out["t12_ember_mass_here"] = xm[R, C]
    # A29: at each point in the model's arrival hour (0 where the model did not arrive): c2 = the C2 rate set the spread
    # (a torching conifer-timber cell, A26, whose rate is above its surface rate); cbd_lift = 0.19 ln(clip(CBD, 0.12, 0.48) / CBD)
    # there; night = sun below -0.833 deg at the hour's midpoint at the box centre (NOAA GML "General Solar Position
    # Calculations" equations, solar_elevation below); u850_ratio = ln(U850 / U10) at the point.
    from firesim.landscape import CONIFER_TIMBER
    lon_c, lat_c = 0.5 * (fire.cfg["box"][0] + fire.cfg["box"][2]), 0.5 * (fire.cfg["box"][1] + fire.cfg["box"][3])
    c2c = np.zeros(len(R)); lift = np.zeros(len(R)); night = np.zeros(len(R)); u85 = np.zeros(len(R))
    conif = np.isin(np.asarray(fire.fuel)[R, C], CONIFER_TIMBER); cbd_p = np.asarray(fire.cbd)[R, C]
    for h in np.unique(hm[hm >= 0]):
        ii = hm == h; F_ = fire.coarse(int(h), wind_scale=res.get("wind_scale", 1.0))
        with np.errstate(divide="ignore", invalid="ignore"):
            rs_ = np.where(F_["hpa_ember"] > 0, 60.0 * F_["fli_ember"] / F_["hpa_ember"], 0.0)
        on = (res.get("crown_rate") == "cruz05c") & (F_["kind"][R[ii], C[ii]] >= 2) & conif[ii] & (F_["rate"][R[ii], C[ii]] > rs_[R[ii], C[ii]] * (1 + 1e-6))
        c2c[ii] = on
        with np.errstate(divide="ignore", invalid="ignore"):
            lift[ii] = np.where(on & (cbd_p[ii] > 0), 0.19 * np.log(np.clip(cbd_p[ii], 0.12, 0.48) / np.maximum(cbd_p[ii], 1e-9)), 0.0)
        night[ii] = float(solar_elevation(lat_c, lon_c, fire.t0 + timedelta(hours=float(h) + 0.5)) < -0.833)
        if "t12_u850_all" in out:
            u8 = fire.wind(int(h), level="850")[0][R[ii], C[ii]]; u1 = fire.wind(int(h))[0][R[ii], C[ii]] * 1.15
            u85[ii] = np.log(np.maximum(u8, 0.1) / np.maximum(u1, 0.1))
    out.update(t12_c2=c2c, t12_cbd_lift=lift, t12_night=night, t12_u850_ratio=u85, t12_cc_pt=np.asarray(fire.cc, float)[R, C])
    out.update(t12_row=R, t12_col=C, t12_t_obs=obs[R, C], t12_t_mod=a30[R, C], t12_bld100=near[R, C])
    # ---- T3: 300 m blocks with at least 5 scored buildings
    from scipy.spatial import cKDTree
    nn = cKDTree(np.c_[bx, by]).query(np.c_[bx, by], k=2)[0][:, 1] if len(bx) > 1 else np.full(len(bx), np.inf)
    known = label >= 0
    blk = (b30r // s) * 100000 + (b30c // s)
    ids, inv = np.unique(blk[known], return_inverse=True)
    nb = np.bincount(inv); ok = nb >= 5
    if start is not None:                                       # blocks whose centre lies inside the start outline too
        cr = np.minimum((ids // 100000) * s + s // 2, fire.ny30 - 1); cc_ = np.minimum((ids % 100000) * s + s // 2, fire.nx30 - 1)
        ok &= ~start[cr, cc_]
    mean = lambda v: (np.bincount(inv, v[known]) / nb)[ok]
    br = (ids[ok] // 100000) * s + s // 2; bc = (ids[ok] % 100000) * s + s // 2
    br = np.minimum(br, fire.ny30 - 1); bc = np.minimum(bc, fire.nx30 - 1)
    cols3 = columns(fire, br, bc, obs[br, bc], t_end, hrrr_path)
    out.update({"t3_" + k: v for k, v in cols3.items()})
    out.update(t3_n=nb[ok], t3_obs=mean(label.astype(float)), t3_mod=mean(p_model), t3_bld100=mean(near[b30r, b30c]),
               t3_gap=np.stack([mean((nn < d).astype(float)) for d in GAP_D], 1), t3_block3km=(br // 100) * 1000 + bc // 100)
    meta = dict(fire=fire.cfg["name"], run=os.path.basename(os.path.normpath(a.run)), firesim_commit=res.get("commit"), hours=res["hours"],
                t_end_min=t_end, step_m=s * fire.res, points=int(len(R)), blocks=int(ok.sum()), ember_L=EMBER_L, ember_far_L=EMBER_FAR, gap_d=GAP_D,
                outlines=[p[0] for p in fire.perimeters() if p[0] <= T + 1e-6], passes=[d[0] for d in fire.detections()],
                has_850="t12_u850_all" in out, has_700="t12_u700_all" in out, has_model_terrain="t12_dz_model" in out,
                wind_event_cut_hour=int(cut), box_u10=[round(float(v), 2) for v in box10])
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    np.savez_compressed(a.out, meta=json.dumps(meta), **out)
    both = np.isfinite(out["t12_t_obs"]) & (out["t12_t_obs"] <= t_end) & (out["t12_t_mod"] <= t_end)
    over = (out["t12_t_mod"] <= t_end) & ~(out["t12_t_obs"] <= t_end)
    print(json.dumps(meta)); print(f"points {len(R)}: both {int(both.sum())}, model only {int(over.sum())}, record only {int((~both & ~over).sum())}; blocks {int(ok.sum())}", flush=True)
    print("ALL_DONE rc=0", flush=True)


if __name__ == "__main__":
    main()
