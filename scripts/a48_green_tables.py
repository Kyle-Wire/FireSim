"""PROTOCOL-FIRE A48 (gridzip-lab physics/PROTOCOL-FIRE.md): pre-fire greenness readings per A45 cell and per A46 house.

python scripts/a48_green_tables.py <data_root> <runs_root> [fire ...]
Reads runs/a47_green/<fire>.npz (scripts/a47_green.py: rows north-first on the fire's 30 m LANDFIRE window; flipped
here to FireSim's south-first rows) and writes
- runs/a48_cells/<fire>_{over,miss}.npz: the A45 table's columns plus ndmi_anom, ndvi_anom, curing, rg, dline_global,
  dline_type, g_none. Rows are found again by redoing A45's draw (a45_cell_tables: same arrival grids, outline and
  default_rng(45)); the redone y and fuel groups must equal the saved table's on every row.
- runs/a48_houses/<fire>.npz: the A46 height table's columns plus ring_* readings: the mean over valid cells whose
  centre is 30 to 100 m from the house (A46's canopy_ring annulus), and g_none where the ring has no valid cell.
Missing values (town, water, cloud gap, never green) take 0 for anomalies and the dline shares, the fire's median for
curing and rg, and g_none = 1. dline_global = 1[curing >= 0.20] on any vegetated cell; dline_type = the same on
FBFM40 GR/GS cells only (101-124), 0 on shrub and timber (no live-fuel-moisture reading for the chamise line yet).
No outcome is read except the A45 self-check of y.
"""
import json, os, sys
import numpy as np

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
import a45_cell_tables as A45  # noqa: E402
from a46_tables import ORDER, cell  # noqa: E402
from a43_terms_tables import coords, BLIND  # noqa: E402
from firesim.real import Fire  # noqa: E402

KEYS = ("ndmi_anom", "ndvi_anom", "curing", "rg")


def green_grid(fz, runs, fire):
    z = np.load(os.path.join(runs, "a47_green", f"{fz}.npz"))
    G = {k: z[k][::-1].astype(np.float64) for k in KEYS}                     # row 0 = south, as Fire
    lab = z["label"][::-1]
    assert G["curing"].shape == fire.fuel.shape, (fz, G["curing"].shape, fire.fuel.shape)
    valid = {k: np.isfinite(G[k]) & (lab == 0) for k in KEYS}
    G = {k: np.where(valid[k], G[k], np.nan) for k in KEYS}                   # town, water, snow, gap: no reading (A48)
    veg = valid["curing"]; f = fire.fuel
    G["dline_global"] = np.where(veg, (G["curing"] >= 0.20).astype(float), np.nan)
    grass = ((f >= 101) & (f <= 109)) | ((f >= 121) & (f <= 124))
    G["dline_type"] = np.where(veg, ((G["curing"] >= 0.20) & grass).astype(float), np.nan)
    return G


def fill(vals, G):
    out = {}; none = np.zeros(len(next(iter(vals.values()))), bool)
    for k, v in vals.items():
        bad = ~np.isfinite(v); none |= bad if k in ("ndmi_anom", "curing") else False
        med = np.nanmedian(G[k]) if k in ("curing", "rg") else 0.0
        out[k] = np.where(bad, med, v)
    out["g_none"] = none.astype(float); return out


def cells(fz, data, runs):
    fire, run, A, t, mask, src = A45.setup(fz, data, runs)
    G = green_grid(fz, runs, fire)
    B = [np.isfinite(a) & (a <= t) for a in A]
    over = np.concatenate([np.c_[np.flatnonzero(b.ravel()), np.full(int(b.sum()), s)] for s, b in enumerate(B)])
    mi = np.flatnonzero(mask.ravel()); miss = np.concatenate([np.c_[mi, np.full(len(mi), s)] for s in range(8)])
    rng = np.random.default_rng(45)
    pick = lambda Q: Q[np.sort(rng.choice(len(Q), min(A45.NMAX, len(Q)), replace=False))] if len(Q) else Q
    so, sm = pick(over), pick(miss)
    os.makedirs(os.path.join(runs, "a48_cells"), exist_ok=True); rep = {}
    for side, S, y in (("over", so, (~mask.ravel()[so[:, 0]]).astype(float)),
                       ("miss", sm, np.array([0.0 if B[s].ravel()[k] else 1.0 for k, s in sm]))):
        z = np.load(os.path.join(runs, "a45_tables", f"{fz}_{side}.npz"), allow_pickle=False)
        f = fire.fuel.ravel()[S[:, 0]]
        assert np.array_equal(z["y"], y) and np.array_equal(z["g_urban"], (f == 91).astype(float)) and np.array_equal(z["seed"], S[:, 1]), (fz, side, "A45 rows not found again")
        v = fill({k: G[k].ravel()[S[:, 0]] for k in G}, G)
        cols = {k: z[k] for k in z.files}; cols.update(v)
        meta = json.loads(str(z["meta"])); meta["a48"] = dict(g_none=float(v["g_none"].mean()), source="runs/a47_green", rows_found_again=True)
        cols["meta"] = json.dumps(meta)
        np.savez_compressed(os.path.join(runs, "a48_cells", f"{fz}_{side}.npz"), **cols); rep[side] = meta["a48"]
    return rep


def houses(fz, data, runs):
    cfg = os.path.join(REPO, "fires", "blind" if fz in BLIND else "", f"{fz}.json")
    fire = Fire(cfg, data, 10.0); fire.use_fuel_disturbance("ads", data)
    G = green_grid(fz, runs, fire)
    hx, hy, lab = coords(fz, data, runs, fire)
    z = np.load(os.path.join(runs, "a46h_tables", f"{fz}.npz"), allow_pickle=False)
    assert len(z["y"]) == len(hx) and np.array_equal(z["y"].astype(float), np.asarray(lab, float)), fz
    from scipy.ndimage import convolve
    k = int(np.ceil(100.0 / fire.res)); yy, xx = np.mgrid[-k:k + 1, -k:k + 1] * fire.res
    ker = ((np.hypot(yy, xx) >= 30.0) & (np.hypot(yy, xx) <= 100.0)).astype(float)
    r, c = cell(fire, hx, hy); vals = {}
    for key, g in G.items():
        ok = np.isfinite(g); num = convolve(np.where(ok, g, 0.0), ker, mode="constant"); den = convolve(ok.astype(float), ker, mode="constant")
        vals[key] = np.where(den[r, c] > 0, num[r, c] / np.maximum(den[r, c], 1), np.nan)
    v = fill(vals, G)
    cols = {kk: z[kk] for kk in z.files}; cols.update({("ring_" + kk if kk != "g_none" else kk): vv for kk, vv in v.items()})
    meta = json.loads(str(z["meta"])); meta["a48"] = dict(g_none=float(v["g_none"].mean()), ring_m=[30, 100], source="runs/a47_green")
    cols["meta"] = json.dumps(meta)
    os.makedirs(os.path.join(runs, "a48_houses"), exist_ok=True)
    np.savez_compressed(os.path.join(runs, "a48_houses", f"{fz}.npz"), **cols)
    return meta["a48"]


if __name__ == "__main__":
    data, runs = sys.argv[1:3]
    for fz in (sys.argv[3:] or ORDER):
        print(fz, "cells", json.dumps(cells(fz, data, runs)), flush=True)
        print(fz, "houses", json.dumps(houses(fz, data, runs)), flush=True)
