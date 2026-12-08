"""FAST-LOOP FL4 (A56 menu, scoring only, no new run): lit-share smoothing.

python scripts/fl4_score.py <data_root> <runs_root> <out_dir>

Saved M5 runs, seeds 0-3 (and all 8 beside it, not deciding). Each house row's lit share is replaced by the mean lit share of
the scored house rows within 50 m of it (itself included); p = S1 x that. Against raw lit share, same seeds.
Rows and scorer as scripts/a52_score.py (population B; Marshall and East Troublesome: model buildings with a label; Almeda:
the USGS record joined within 15 m). Pass rule (docs/FAST-LOOP.md, written before scoring): Almeda house AUC up >= 0.05,
Marshall and East Troublesome house bits not worse by > 0.005; spread is unchanged by construction.
"""
import json, os, sys
import numpy as np
from scipy.spatial import cKDTree

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
import a52_score as SC  # noqa: E402
from a41_score import auc  # noqa: E402

FIRES = ["marshall_2021", "east_troublesome_2020", "almeda_2020"]; R = 50.0


def coords(ctx, run):
    if ctx.fz in SC.CAL:
        b = np.load(os.path.join(run, "buildings.npz"), allow_pickle=True); k = b["label"] >= 0
        return b["x"][k], b["y"][k]
    gx, gy, _, _ = ctx._rec
    return gx, gy


def sc(y, lit):
    p = SC.S * lit; return dict(bits=SC.bits(y, p), auc=auc(y, p), sum_p=float(p.sum()))


def main():
    data, runs, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
    res = dict(fix="lit share = mean over scored house rows within 50 m", fires={})
    for f in FIRES:
        ctx = SC.FireCtx(f, data); run = SC.m5_run(f, runs); e = {}
        for nm, seeds in (("seeds0to3", {0, 1, 2, 3}), ("all8", None)):
            ks, A, idx = SC.arrivals(run, seeds); h = ctx.houses(run, idx, A, data)
            x, y = coords(ctx, run); assert len(x) == len(h["y"]), (f, len(x), len(h["y"]))
            nb = cKDTree(np.c_[x, y]).query_ball_point(np.c_[x, y], R)
            sm = np.array([h["lit"][j].mean() for j in nb])
            e[nm] = dict(seeds=ks, raw=sc(h["y"], h["lit"]), smooth=sc(h["y"], sm), n=int(len(y)), median_rows_within_50m=float(np.median([len(j) for j in nb])))
        res["fires"][f] = e; print(f, json.dumps(e, default=float), flush=True)
    F = {f: res["fires"][f]["seeds0to3"] for f in FIRES}
    up = F["almeda_2020"]["smooth"]["auc"] - F["almeda_2020"]["raw"]["auc"]
    worse = {f: F[f]["smooth"]["bits"] - F[f]["raw"]["bits"] for f in ("marshall_2021", "east_troublesome_2020")}
    res["rule"] = dict(almeda_auc_up=up, control_bits_worse_by=worse, PASS=bool(up >= 0.05 and all(v <= 0.005 for v in worse.values())))
    json.dump(res, open(os.path.join(out, "score.json"), "w"), indent=1, default=float)
    print(json.dumps(res["rule"], indent=1, default=float))


if __name__ == "__main__":
    main()
