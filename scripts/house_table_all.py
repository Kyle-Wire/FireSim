"""Protocol A39: scripts/house_table.py (A35, pinned in FREEZE, unchanged) for runs whose buildings carry no label: every
building is written, with its solver x, y (for the A39 join to damage records; scoring/exploration only, never published).

python scripts/house_table_all.py <fire cfg> <data_root> <run dir> --out <table.npz> [--embers-per-hour 300000]

No fire run. The run's own fields are rebuilt as scripts/error_table.py does (fuel disturbance, HRRR, roads, crown
rate, hold), and these are written for every house with a label (label >= 0):
- label, p_model, lit_seed (seeds x houses), t_mean (mean minute the house lit over the seeds that lit it);
- bld100: buildings within about 100 m (the 7 x 7 box of 30 m cells, as error_table.py);
- cc30: canopy cover (fraction) of the 3 x 3 cells of 30 m around the house (within about 30 to 45 m);
- flame: the model's largest head-fire flame length (m) over those 3 x 3 cells in the hour the house lit (t_mean);
- embers: the model's expected effective embers landing in the house's 30 m cell in that hour, rebuilt from its
  ember law (firesim/embers.py: count gen * I_n * area per burned cell, I_n >= fli_min; lognormal throw on the 20 ft
  wind) with the cells each seed burned in that hour (from arrival_seed*.npz), averaged over the seeds, by Monte Carlo
  (embers-per-hour samples, weights scaled to the expected count), plus the brands burning houses throw
  (firesim/structures.py: `brands` per lit house at intensity `i_b`), each house's share of seeds lit, placed in the
  hour of its t_mean (per-seed lighting times are not saved);
- wild_d: distance (m) from the house's 30 m cell to the nearest burnable wildland cell (FBFM40 not 91-99; 0 inside
  one): the edge between unburnable land and wildland fuel;
- blk: 300 m block id, blk3: 3 km block id (no coordinates are written).
"""
import argparse, json, os, re, glob, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from firesim.real import Fire  # noqa: E402
from firesim.embers import PRIORS as EP  # noqa: E402
from firesim.structures import PRIORS as HP  # noqa: E402
from scipy.ndimage import uniform_filter, maximum_filter, distance_transform_edt  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("cfg"); ap.add_argument("data"); ap.add_argument("run"); ap.add_argument("--out", required=True)
ap.add_argument("--embers-per-hour", type=int, default=300000)
a = ap.parse_args()
res = json.load(open(os.path.join(a.run, "result.json")))
fire = Fire(a.cfg, a.data, res["cell"])
if res.get("fuel_disturbance"):
    fire.use_fuel_disturbance(res["fuel_disturbance"], a.data)
if res["wind_source"] == "hrrr":
    fire.use_hrrr(gust_share=res["gust_share"])
if res.get("ember_wind", "surface") != "surface":
    raise SystemExit("only --ember-wind surface runs are handled")
if res.get("road_cross") is not None:
    fire.use_roads(res["road_cross"])
if res.get("crown_rate", "r91") != "r91":
    fire.use_crown_rate(res["crown_rate"])
if res.get("hold_flame") is not None:
    fire.use_hold(res["hold_flame"], res.get("hold_from") or 0)
ws = res.get("wind_scale", 1.0); cut = res.get("ember_cut"); src = res.get("ember_source") or "fli"
if src not in ("fli", "fuel-after-event", None):
    raise SystemExit(f"ember source {src} not handled")
ny, nx, R30 = fire.ny30, fire.nx30, fire.res

b = np.load(os.path.join(a.run, "buildings.npz"), allow_pickle=True)
bx, by, label, p, lit, tm = b["x"], b["y"], b["label"], b["p_model"], b["lit_seed"], b["t_mean"]
br = np.clip(np.floor((by + 0.5 * fire.cell) / R30).astype(int), 0, ny - 1)
bc = np.clip(np.floor((bx + 0.5 * fire.cell) / R30).astype(int), 0, nx - 1)
cnt = np.zeros((ny, nx)); np.add.at(cnt, (br, bc), 1.0)
bld100 = (uniform_filter(cnt, size=7, mode="constant") * 49.0)[br, bc]
cc = np.asarray(fire.cc, float); cc = cc / 100.0 if np.nanmax(cc) > 1.5 else cc
cc30 = uniform_filter(cc, size=3, mode="nearest")[br, bc]
fuel = np.asarray(fire.fuel)
wild = ~((fuel >= 91) & (fuel <= 99))
wild_d = distance_transform_edt(~wild) * R30
wild_d = wild_d[br, bc]

files = sorted(glob.glob(os.path.join(a.run, "arrival_seed*.npz")), key=lambda q: int(re.findall(r"seed(\d+)", q)[0]))
arrs = [np.load(q)["arrival_min"].astype(np.float64) for q in files]
assert len(arrs) == lit.shape[0], (len(arrs), lit.shape)
hl = np.where(np.isfinite(tm), np.floor(np.where(np.isfinite(tm), tm, 0) / 60.0), -1).astype(int)
hl = np.minimum(hl, fire.hours - 1)
flame = np.full(len(bx), np.nan); emb = np.full(len(bx), np.nan)
rng = np.random.default_rng(35)
for h in np.unique(hl[hl >= 0]):
    ii = hl == h
    F = fire.coarse(int(h), wind_scale=ws)
    flame[ii] = maximum_filter(np.asarray(F["flame"], float), size=3, mode="nearest")[br[ii], bc[ii]]
    i_d = np.asarray(F["fli"], float) / 1000.0                                  # MW/m: sets the throw distance
    i_n = np.asarray(F["fli_ember"] if (src == "fuel-after-event" and cut is not None and h >= cut) else F["fli"], float) / 1000.0
    lam = np.where(i_n * 1000.0 >= EP["fli_min"], EP["gen"] * i_n * R30 ** 2, 0.0)  # per 30 m cell (9 solver cells)
    burn = np.mean([(A >= 60.0 * h) & (A < 60.0 * (h + 1)) for A in arrs], 0)       # share of seeds burning the cell in hour h
    S = burn * lam
    Hs = np.zeros((ny, nx)); hh = hl == h                                       # brands thrown by houses that lit in hour h
    np.add.at(Hs, (br[hh], bc[hh]), HP["brands"] * p[hh])                       # (expected per seed; t_mean's hour stands for each seed's)
    dens = np.zeros((ny, nx)); tot = 0.0
    for S_, i_src in ((S, None), (Hs, HP["i_b"])):
        t_ = S_.sum()
        if t_ <= 0:
            continue
        tot += t_; M = max(int(a.embers_per_hour * t_ / (S.sum() + Hs.sum())), 1000)
        k = rng.choice(S_.size, size=M, p=S_.ravel() / t_); r, c = np.divmod(k, nx)
        u = np.maximum(np.asarray(F["ewind"], float)[r, c], 0.5); th = np.asarray(F["ewind_to"], float)[r, c]
        i = np.maximum(i_d[r, c], 1e-6) if i_src is None else np.full(M, float(i_src))
        d = EP["d_med"] * (i / 10.0) ** EP["a_i"] * (u / 10.0) ** EP["b_u"] * np.exp(EP["sigma"] * rng.standard_normal(M))
        th = th + EP["sig_theta"] * rng.standard_normal(M)
        lr = np.floor(r + 0.5 + d * np.sin(th) / R30).astype(int); lc = np.floor(c + 0.5 + d * np.cos(th) / R30).astype(int)
        ok = (lr >= 0) & (lr < ny) & (lc >= 0) & (lc < nx)
        np.add.at(dens, (lr[ok], lc[ok]), t_ / M)
    emb[ii] = dens[br[ii], bc[ii]]
    print("hour", h, "houses", int(ii.sum()), "embers thrown (expected)", round(float(tot), 1), flush=True)

known = np.ones(len(label), bool)                          # A39: every building (blind runs have no labels)
blk = (br // 10) * 100000 + bc // 10; blk3 = (br // 100) * 1000 + bc // 100
out = dict(x=bx[known], y=by[known], label=label[known], p=p[known], lit_seed=lit[:, known], t_mean=tm[known], bld100=bld100[known], cc30=cc30[known],
           flame=flame[known], embers=emb[known], wild_d=wild_d[known], blk=blk[known], blk3=blk3[known])
meta = dict(fire=fire.cfg["name"], run=os.path.basename(os.path.normpath(a.run)), firesim_commit=res.get("commit"), seeds=int(lit.shape[0]),
            ember_source=src, ember_cut=cut, embers_per_hour=a.embers_per_hour, houses=int(known.sum()))
os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
np.savez_compressed(a.out, meta=json.dumps(meta), **out)
r_ = out["p"] > 0
print("wrote", a.out, meta, "reached", int(r_.sum()), "lost among reached", round(float(out["label"][r_].mean()), 3), flush=True)
