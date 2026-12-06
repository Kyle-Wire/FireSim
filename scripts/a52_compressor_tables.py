"""PROTOCOL-FIRE A52 section 3, last step: the compressor's tables on M6's errors (exploration).

python scripts/a52_compressor_tables.py <data_root> <runs_root> <score.json> [--cells] [--houses]
- Cells: A45's tables (scripts/a45_cell_tables.build) with the arrival grids of runs/<fire>_A52M6_ens in place of M5's,
  same outline and time, same draw rule (default_rng(45)); written to runs/a52_cells_m6/<fire>_{over,miss}.npz. M5's
  tables for the same fires are runs/a45_tables.
- Houses: the A46 height tables (runs/a46h_tables) plus off_m6 = logit of M6's house probability per row: lit share from
  runs/<fire>_A52M6_ens (the row's model building within 15 m, else the share of seeds reaching the row's 30 m cell,
  blind_score's rule), through S2 with the rule reading's leave-one-fire-out fit for that fire (score.json), d as the
  scorer reads it. Self-check: the same rule on M5's run with S1 must give the table's off_m5 on every row. Written to
  runs/a52_houses/<fire>.npz.
"""
import json, os, sys
import numpy as np
from scipy.spatial import cKDTree

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
import a45_cell_tables as A45  # noqa: E402
import a52_score as SC  # noqa: E402
from a43_terms_tables import coords  # noqa: E402
from firesim import house_cal as HC  # noqa: E402

REH = SC.REH


def lo(q):
    q = np.clip(q, 1e-4, 1 - 1e-4); return np.log(q / (1 - q))


def cells(data, runs):
    orig = A45.setup

    def setup_m6(fz, data_, runs_):
        fire, run, A, t, mask, src = orig(fz, data_, runs_)
        run = os.path.join(runs_, f"{fz}_A52M6_ens")
        _, A, _ = SC.arrivals(run)
        assert len(A) == 8 and A[0].shape == mask.shape
        return fire, run, A, t, mask, src
    A45.setup = setup_m6
    out = os.path.join(runs, "a52_cells_m6"); os.makedirs(out, exist_ok=True)
    for fz in REH:
        A45.build(fz, data, runs, out); print(fz, "cells", flush=True)
    A45.setup = orig


def houses(data, runs, score):
    S = json.load(open(score)); th = {f: S["variants"]["M6"]["houses"][f]["theta"] for f in REH}
    os.makedirs(os.path.join(runs, "a52_houses"), exist_ok=True)
    for fz in REH:
        ctx = SC.FireCtx(fz, data); fire = ctx.fire
        hx, hy, lab = coords(fz, data, runs, fire)
        z = np.load(os.path.join(runs, "a46h_tables", f"{fz}.npz"), allow_pickle=False)
        assert len(z["y"]) == len(hx), fz
        r30 = np.clip(((hy + 0.5 * fire.cell) // fire.res).astype(int), 0, fire.ny30 - 1); c30 = np.clip(((hx + 0.5 * fire.cell) // fire.res).astype(int), 0, fire.nx30 - 1)
        d = ctx.dwild[r30, c30]

        def lit_of(run):
            b = np.load(os.path.join(run, "buildings.npz"), allow_pickle=True); _, A, idx = SC.arrivals(run)
            lb = b["lit_seed"][idx].astype(float).mean(0)
            dd, ii = cKDTree(np.c_[b["x"], b["y"]]).query(np.c_[hx, hy], distance_upper_bound=15.0)
            reach = np.mean([X[r30, c30] <= ctx.T for X in A], 0)
            return np.where(np.isfinite(dd), lb[np.minimum(ii, len(lb) - 1)], reach)
        chk = float(np.mean(np.abs(lo(SC.S * lit_of(SC.m5_run(fz, runs))) - z["off_m5"]) < 1e-6))
        lit6 = lit_of(os.path.join(runs, f"{fz}_A52M6_ens"))
        cols = {k: z[k] for k in z.files}
        cols["off_m6"] = lo(HC.p_s2(th[fz], lit6, d)); cols["off_m6s1"] = lo(SC.S * lit6)
        meta = json.loads(str(z["meta"])); meta["a52"] = dict(off_m5_rows_matched=chk, theta=th[fz], rule="M6 lit share, S2 rule reading (LOFO)")
        cols["meta"] = json.dumps(meta)
        np.savez_compressed(os.path.join(runs, "a52_houses", f"{fz}.npz"), **cols)
        print(fz, "houses", json.dumps(meta["a52"]), flush=True)


if __name__ == "__main__":
    data, runs, score = sys.argv[1:4]
    if "--cells" in sys.argv:
        cells(data, runs)
    if "--houses" in sys.argv:
        houses(data, runs, score)
