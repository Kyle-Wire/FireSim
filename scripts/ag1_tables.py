"""AG1 compressor step (gridzip-lab PROTOCOL-FIRE A58): green irrigated farmland on M5's over-burned cells.

python scripts/ag1_tables.py <data_root> <runs_root> [fire ...]

Reads runs/a48_cells/<fire>_over.npz (A45 rows plus A48 greenness; M5 saved runs, 8 seeds) and finds each row's 30 m cell
again by redoing A45's draw exactly as scripts/a48_green_tables.cells does (same arrival grids, outline and
default_rng(45); y, g_urban and seed must equal the saved table's on every row). Adds, with no outcome read:
- ag:            1[EVT physiognomy of the cell is Agricultural] (LANDFIRE 2016 EVT, LF16_EVT_200.csv EVT_PHYS)
- ag_green:      1[ag and pre-fire curing < 0.20] (A47 curing, CSIRO 20 % line; no reading counts as not green)
- ring_ag_green: share of the 5 x 5 cells (150 m) around the cell that are ag and green
- path_ag_green: share of 30 m steps on the straight line from the ignition cell to the cell that are ag and green
- path_ag:       the same for ag of any greenness (so a green-specific effect can be told from farmland itself)
Writes runs/ag1_cells/<fire>_over.npz (every saved column plus these five). Over side only: AG1 is about over-burn.
"""
import csv, json, os, sys
import numpy as np

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
import a45_cell_tables as A45  # noqa: E402
from a48_green_tables import green_grid  # noqa: E402
from fl0_almeda import evt_grid  # noqa: E402
from a46_tables import ORDER  # noqa: E402


def rows_again(fz, data, runs):
    fire, run, A, t, mask, src = A45.setup(fz, data, runs)
    B = [np.isfinite(a) & (a <= t) for a in A]
    over = np.concatenate([np.c_[np.flatnonzero(b.ravel()), np.full(int(b.sum()), s)] for s, b in enumerate(B)])
    mi = np.flatnonzero(mask.ravel()); miss = np.concatenate([np.c_[mi, np.full(len(mi), s)] for s in range(8)])
    rng = np.random.default_rng(45)
    pick = lambda Q: Q[np.sort(rng.choice(len(Q), min(A45.NMAX, len(Q)), replace=False))] if len(Q) else Q
    so = pick(over); pick(miss)   # same draw order as a48 (over, then miss)
    y = (~mask.ravel()[so[:, 0]]).astype(float)
    return fire, so, y


def path_share(grid, r0, c0, rr, cc, chunk=2000):
    out = np.zeros(len(rr)); ny, nx = grid.shape
    for a in range(0, len(rr), chunk):
        r = rr[a:a + chunk].astype(float); c = cc[a:a + chunk].astype(float)
        n = np.maximum(np.ceil(np.hypot(r - r0, c - c0)).astype(int), 1); m = int(n.max())
        t = (np.arange(m) + 0.5)[None, :] / n[:, None]; ok = t < 1.0
        R = np.clip(np.rint(r0 + t * (r - r0)[:, None]).astype(int), 0, ny - 1); C = np.clip(np.rint(c0 + t * (c - c0)[:, None]).astype(int), 0, nx - 1)
        out[a:a + chunk] = (grid[R, C] * ok).sum(1) / ok.sum(1)
    return out


def main():
    data, runs = sys.argv[1:3]; fires = sys.argv[3:] or ORDER
    from scipy.ndimage import uniform_filter
    phys = {int(r["VALUE"]): r["EVT_PHYS"] for r in csv.DictReader(open(os.path.join(data, "_national", "landfire_frdb", "LF16_EVT_200.csv")))}
    os.makedirs(os.path.join(runs, "ag1_cells"), exist_ok=True); rep = {}
    for fz in fires:
        fire, so, y = rows_again(fz, data, runs)
        z = np.load(os.path.join(runs, "a48_cells", f"{fz}_over.npz"), allow_pickle=False)
        assert np.array_equal(z["y"], y) and np.array_equal(z["seed"], so[:, 1]), (fz, "A45 rows not found again")
        evt = evt_grid(fire); ag = np.vectorize(lambda v: phys.get(int(v), "") == "Agricultural")(evt).astype(float)
        G = green_grid(fz, runs, fire); green = np.isfinite(G["curing"]) & (G["curing"] < 0.20)
        agg = ag * green
        ny, nx = ag.shape; k = so[:, 0]; rr, cc = k // nx, k % nx
        ix, iy = fire.xy(fire.cfg["ignition"]["lon"], fire.cfg["ignition"]["lat"]); r0, c0 = float(iy) / fire.res, float(ix) / fire.res   # 30 m grid, south-first
        add = dict(ag=ag.ravel()[k], ag_green=agg.ravel()[k], ring_ag_green=uniform_filter(agg, 5, mode="nearest").ravel()[k],
                   path_ag_green=path_share(agg, float(r0), float(c0), rr, cc), path_ag=path_share(ag, float(r0), float(c0), rr, cc),
                   cx=(cc + 0.5) * fire.res, cy=(rr + 0.5) * fire.res)   # cell centre (m), for the tiled check only
        cols = {kk: z[kk] for kk in z.files}; cols.update(add)
        meta = json.loads(str(z["meta"])); meta["ag1"] = {kk: float(v.mean()) for kk, v in add.items() if kk not in ("cx", "cy")}; cols["meta"] = json.dumps(meta)
        np.savez_compressed(os.path.join(runs, "ag1_cells", f"{fz}_over.npz"), **cols); rep[fz] = dict(rows=int(len(y)), **meta["ag1"])
        print(fz, json.dumps(rep[fz]), flush=True)
    json.dump(rep, open(os.path.join(runs, "ag1_cells", "_summary.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
