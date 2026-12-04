"""PROTOCOL-FIRE A45 step 1: per-cell tables of where M5's spread went wrong, for the compressor (gridzip-lab physics/fire_a45.py).

python scripts/a45_cell_tables.py <data_root> <runs_root> <out_dir> [fire ...]

Runs: the saved M5 8-seed runs A41 scored against (calibration fires: the A35 M4 run, whose spread is M5's; blind
fires: runs/<fire>_M5_72h_ens). Outline and time: the ones A41 scored at (calibration: last in-window outline not from
GeoMAC, else the last; blind: blind_score's G3 outline, the last inside 24 h). Grid: the model's 30 m LANDFIRE grid, on
which the arrival grids are saved.

Labels, per seed (so a cell counts once per seed that burned it: its weight is its seed-mean burn probability):
- over side: every (cell, seed) the model burned by the outline's time; y = 1 over-burned (not mapped), 0 agreed;
- miss side: every (cell, seed) inside the mapped outline; y = 1 missed (the seed did not burn it), 0 agreed.
At most 10,000 rows per side per fire are drawn (numpy default_rng(45), without replacement); the counts before the draw
are in the meta. Readings per row (each term's formula and source are in gridzip-lab physlib/terms.py SPREAD_A45):
- lnU_arr: ln of the model's own 20-ft wind (HRRR 10 m brought to 20 ft, gust share 0, Fire.wind) at the cell in the
  hour the seed's fire arrived (over side only: a missed cell has no model arrival);
- lnU_win: ln of the same wind averaged over every hour from the start to the outline's time (both sides);
- lnz0: ln of the roughness length z0 (m) from the cell's LANDFIRE EVT lifeform through WRF's MODIS table
  (docs/sources/wind/wrf_vegparm_modis_z0.txt); dev = 1 where the EVT lifeform is Developed;
- cc: LANDFIRE canopy cover (fraction); tan: slope (rise over run); fuel group indicators from LANDFIRE FBFM40 as read
  (before any fuel-disturbance rule): grass (GR 101-109, GS 121-124), shrub (SH 141-149), timber (TU 161-165, TL 181-189),
  slash (SB 201-204), urban (91), other non-burnable (92-99) is the reference with any cell left;
- spot: 1 if the seed's cell lies in a basin of the arrival grid rooted at a cell lit more than 1 minute after the start,
  that is, reached from a spot or ember ignition rather than by continuous spread from the start (steepest descent
  on the arrival grid, 8 neighbours, equal times broken by cell order; over side only);
- rh_arr (over side) and rh_win (both): station relative humidity (%) at the cell, inverse-distance as the model reads
  its stations, at the arrival hour / averaged over the window;
- diurnal: cos(2 pi (h - 15) / 24), h = local solar hour of arrival (UTC + lon / 15): +1 at 3 pm, -1 at 3 am (over side);
- lndist: ln(1 + distance from the ignition point / 1 km) (East Troublesome: the start outline's centroid).
blk3: 3 km block id, for the block bootstrap. No coordinates are written.
"""
import csv, glob, json, os, re, sys
from datetime import timedelta
import numpy as np

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
from firesim.real import Fire  # noqa: E402
from firesim import weather as wx  # noqa: E402
from firesim.fuel_disturbance import _read, FRDB, EVT_LEGEND  # noqa: E402

CAL = ["marshall_2021", "east_troublesome_2020", "tubbs_2017", "camp_2018"]
BLIND = ["almeda_2020", "eaton_2025", "palisades_2025"]
ORDER = ["marshall_2021", "east_troublesome_2020", "almeda_2020", "tubbs_2017", "camp_2018", "eaton_2025", "palisades_2025"]
Z0 = {"Tree": 0.50, "Shrub": 0.05, "Herb": 0.12, "Agriculture": 0.15, "Developed": 0.50, "Sparse": 0.01, "Barren": 0.01,
      "Water": 0.0001, "Snow-Ice": 0.001}     # WRF v4.6.1 VEGPARM.TBL MODIFIED_IGBP_MODIS_NOAH Z0MAX (see the source file)
NMAX = 10000


def evt_lifeform(fire, data):
    from firesim.urban import _evt_raster
    leg = {}
    for r in csv.DictReader(open(os.path.join(data, *FRDB, EVT_LEGEND), newline="")):
        try:
            leg[int(float(r["VALUE"]))] = r["EVT_LF"].strip()
        except (ValueError, KeyError):
            pass
    path = _evt_raster(fire); evt = _read(fire, path)
    lf = np.vectorize(lambda v: leg.get(int(v), "NA"), otypes=[object])(evt)
    return lf, os.path.basename(path)


def basins_spot(A, t):
    """True where a burned cell's steepest-descent root on the arrival grid was lit more than 1 minute after the start."""
    ny, nx = A.shape; n = ny * nx
    a = np.where(np.isfinite(A) & (A <= t), A + 1e-7 * np.arange(n).reshape(ny, nx) / n, np.inf)   # ties broken by cell order
    P = np.pad(a, 1, constant_values=np.inf); idx = np.pad(np.arange(n).reshape(ny, nx), 1, constant_values=-1)
    best = a.copy(); par = np.arange(n).reshape(ny, nx)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy == 0 and dx == 0: continue
            v = P[1 + dy:1 + dy + ny, 1 + dx:1 + dx + nx]; j = idx[1 + dy:1 + dy + ny, 1 + dx:1 + dx + nx]
            m = v < best; best = np.where(m, v, best); par = np.where(m, j, par)
    par = par.ravel()
    while True:
        p2 = par[par]
        if np.array_equal(p2, par): break
        par = p2
    burned = np.isfinite(a).ravel()
    t0 = a.ravel()[burned].min() if burned.any() else 0.0
    return (burned & (a.ravel()[par] > t0 + 1.0)).reshape(ny, nx)


def setup(fz, data, runs):
    if fz in CAL:
        cfg = os.path.join(REPO, "fires", f"{fz}.json")
        m = json.loads(str(np.load(os.path.join(runs, "a35_tables", f"{fz}.npz"))["meta"])); run = os.path.join(runs, m["run"])
        old = json.load(open(os.path.join(run, "result.json"))); fire = Fire(cfg, data, old.get("cell", 10.0)); T = float(old["hours"]) * 60.0
        pers = fire.perimeters(); inside = [p for p in pers if p[0] <= T + 1e-6]
        sat = [p for p in inside if p[2] != "GeoMAC"] or inside; fit = max(sat, key=lambda p: p[0]); t, mask, src = fit[0], fit[1], fit[2]
    else:
        import blind_score as BS
        cfg = os.path.join(REPO, "fires", "blind", f"{fz}.json"); fire = Fire(cfg, data, 10.0); c = json.load(open(cfg))
        run = os.path.join(runs, f"{fz}_M5_72h_ens"); fd = os.path.join(data, c["folder"])
        outl, _ = BS.outlines(fire, fd, (c["ignition"]["lon"], c["ignition"]["lat"]))
        inside = [o for o in outl if o[0] <= 24 * 60]; window = inside if inside else [o for o in outl if o[0] <= 72 * 60][:1]
        t, mask, src = window[-1][0], window[-1][1], window[-1][2]
    files = sorted(glob.glob(os.path.join(run, "arrival_seed[0-9].npz")), key=lambda p: int(re.findall(r"seed(\d+)", p)[0]))
    A = [np.load(p)["arrival_min"].astype(np.float64) for p in files]
    assert len(A) == 8 and A[0].shape == mask.shape, (fz, len(A), A[0].shape, mask.shape)
    return fire, run, A, t, mask, src


def build(fz, data, runs, out):
    fire, run, A, t, mask, src = setup(fz, data, runs)
    fire.use_hrrr(gust_share=0.0)
    if not hasattr(fire, "H"): fire._weather()
    ny, nx = mask.shape; km2 = fire.res ** 2 / 1e6
    B = [np.isfinite(a) & (a <= t) for a in A]; P = np.mean(B, 0)
    spot = [basins_spot(a, t) for a in A]
    # per-seed (cell, seed) pairs
    over = np.concatenate([np.c_[np.flatnonzero(b.ravel()), np.full(int(b.sum()), s)] for s, b in enumerate(B)])
    mi = np.flatnonzero(mask.ravel()); miss = np.concatenate([np.c_[mi, np.full(len(mi), s)] for s in range(8)])
    rng = np.random.default_rng(45)
    pick = lambda Q: Q[np.sort(rng.choice(len(Q), min(NMAX, len(Q)), replace=False))] if len(Q) else Q
    so, sm = pick(over), pick(miss)
    lf, evt_name = evt_lifeform(fire, data); lfr = lf.ravel()
    z0 = np.array([Z0.get(v, np.nan) for v in lfr]); z0 = np.where(np.isfinite(z0), z0, np.nanmedian(z0))
    fuel = fire.fuel.ravel(); cc = fire.cc.ravel() / (100.0 if fire.cc.max() > 1.5 else 1.0); tan = fire.tan.ravel()
    c = fire.cfg; ix, iy = fire.xy(c["ignition"]["lon"], c["ignition"]["lat"])
    YY, XX = np.divmod(np.arange(ny * nx), nx); X = (XX + 0.5) * fire.res; Y = (YY + 0.5) * fire.res
    blk = (YY * fire.res // 3000).astype(np.int64) * 100000 + (XX * fire.res // 3000).astype(np.int64)
    H = int(np.floor(t / 60.0)); hours = range(min(H, fire.hours - 1) + 1)
    need = np.unique(np.r_[so[:, 0], sm[:, 0]]); pos = {k: i for i, k in enumerate(need)}
    win_u = np.zeros(len(need)); win_rh = np.zeros(len(need))
    arr_h = np.array([int(min(np.floor(A[s].ravel()[k] / 60.0), fire.hours - 1)) for k, s in so]) if len(so) else np.zeros(0, int)
    u_arr = np.full(len(so), np.nan); rh_arr = np.full(len(so), np.nan)
    for h in hours:
        sp, _ = fire.wind(h); sp = sp.ravel()
        win_u += sp[need]; rh = wx.idw(fire.H[:, h, 3], fire.sx, fire.sy, X[need], Y[need]); win_rh += rh
        j = np.where(arr_h == h)[0]
        if len(j):
            u_arr[j] = sp[so[j, 0]]; rh_arr[j] = rh[[pos[k] for k in so[j, 0]]]
    win_u /= len(hours); win_rh /= len(hours)
    def common(S):
        k = S[:, 0]; f = fuel[k]
        return dict(lnU_win=np.log(np.maximum(win_u[[pos[q] for q in k]], 0.1)), rh_win=win_rh[[pos[q] for q in k]], lnz0=np.log(z0[k]),
                    dev=(lfr[k] == "Developed").astype(float), cc=cc[k], tan=tan[k],
                    g_grass=(((f >= 101) & (f <= 109)) | ((f >= 121) & (f <= 124))).astype(float), g_shrub=((f >= 141) & (f <= 149)).astype(float),
                    g_timber=(((f >= 161) & (f <= 165)) | ((f >= 181) & (f <= 189))).astype(float), g_slash=((f >= 201) & (f <= 204)).astype(float),
                    g_urban=(f == 91).astype(float), lndist=np.log1p(np.hypot(X[k] - ix, Y[k] - iy) / 1000.0), blk3=blk[k], seed=S[:, 1])
    lon = c["ignition"]["lon"]
    o = common(so); o.update(y=(~mask.ravel()[so[:, 0]]).astype(float), lnU_arr=np.log(np.maximum(u_arr, 0.1)), rh_arr=rh_arr,
                             spot=np.array([spot[s].ravel()[k] for k, s in so], float),
                             diurnal=np.cos(2 * np.pi * ((np.array([(fire.t0 + timedelta(minutes=float(A[s].ravel()[k]))).hour + (fire.t0 + timedelta(minutes=float(A[s].ravel()[k]))).minute / 60.0
                                                                  for k, s in so]) + lon / 15.0) % 24 - 15.0) / 24.0))
    m = common(sm); m.update(y=np.array([0.0 if B[s].ravel()[k] else 1.0 for k, s in sm]))
    model = P >= 0.5
    meta = dict(fire=fz, run=os.path.basename(run), outline=src, hours=round(t / 60, 2), evt=evt_name, km2_cell=km2,
                seed_mean_P_ge_half=dict(over_km2=float((model & ~mask).sum() * km2), missed_km2=float((mask & ~model).sum() * km2),
                                          agreed_km2=float((model & mask).sum() * km2), mapped_km2=float(mask.sum() * km2), model_km2=float(model.sum() * km2)),
                per_seed=dict(over_share=float(np.mean([(b & ~mask).sum() / max(b.sum(), 1) for b in B])),
                              missed_share=float(np.mean([(mask & ~b).sum() / max(mask.sum(), 1) for b in B])),
                              spot_share_of_burned=float(np.mean([(sp_ & b).sum() / max(b.sum(), 1) for sp_, b in zip(spot, B)]))),
                pairs=dict(over=int(len(over)), miss=int(len(miss))), rows=dict(over=int(len(so)), miss=int(len(sm))),
                over_y_mean=float(o["y"].mean()) if len(so) else None, miss_y_mean=float(m["y"].mean()) if len(sm) else None,
                lifeform_share_in_union={k: float(np.mean(lfr[np.flatnonzero((model | mask).ravel())] == k)) for k in sorted(set(lfr[np.flatnonzero((model | mask).ravel())]))})
    os.makedirs(out, exist_ok=True)
    for side, d in (("over", o), ("miss", m)):
        np.savez_compressed(os.path.join(out, f"{fz}_{side}.npz"), meta=json.dumps(meta), **{k: np.asarray(v) for k, v in d.items()})
    print(fz, json.dumps({k: meta[k] for k in ("outline", "hours", "seed_mean_P_ge_half", "per_seed", "rows")}), flush=True)
    return meta


if __name__ == "__main__":
    data, runs, out = sys.argv[1:4]
    for fz in (sys.argv[4:] or ORDER):
        build(fz, data, runs, out)
