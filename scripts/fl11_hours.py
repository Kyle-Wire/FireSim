"""FAST-LOOP FL11: Almeda runs scored at a chosen hour as well as at 72 h (no new run). Also reused by FL10's report.

python scripts/fl11_hours.py <data_root> <runs_root> <out.json> <label>=<folder with seed0..seed3> ...

A house counts as lit at hour h when its own ignition time (each seed's buildings.npz t_mean, exact for one seed) is <= h;
a record with no model building within 15 m uses the spread arrival at its cell, as a52_score does. p = S1 (0.7121) x share
of seeds lit. The house record is the final damage at every hour. Checks: 72 h equals a52_score's own numbers; a seed folder
must match the saved M5 when the label is M5.
"""
import json, os, sys
import numpy as np
REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
import a52_score as SC  # noqa: E402
from a41_score import auc  # noqa: E402
HOURS = (6.0, 12.0, 17.25, 72.0)


def main():
    data, runs, out = sys.argv[1:4]; ctx = SC.FireCtx("almeda_2020", data); f = ctx.fire
    import geopandas as gpd
    from rasterio.features import rasterize
    from rasterio.transform import from_origin
    from scipy.spatial import cKDTree
    fin = gpd.read_file(os.path.join(f.dir, "perimeters", "final.geojson")).to_crs(f.crs)
    wf = rasterize(((g, 1) for g in fin.geometry), out_shape=f.fuel.shape, transform=from_origin(f.left, f.top, f.res, f.res), dtype="uint8")[::-1].astype(bool)
    fe = next(o["mask"] for o in ctx.outlines if abs(o["hours"] - 17.25) < 0.05); res = dict(outlines_km2=dict(WFIGS_final=float(wf.sum() * ctx.km2), FEDS_17h=float(fe.sum() * ctx.km2)), runs={})
    for arg in sys.argv[4:]:
        lab, d = arg.split("=", 1); X, TI, B = [], [], None
        for k in range(4):
            s = os.path.join(d, f"seed{k}"); _, a, _ = SC.arrivals(s); X.append(a[0]); b = np.load(os.path.join(s, "buildings.npz"), allow_pickle=True)
            TI.append(np.where(b["lit_seed"][0], b["t_mean"], np.inf).astype(float)); B = b
        if lab == "M5":
            e = SC.m5_run("almeda_2020", runs); _, E, _ = SC.arrivals(e, {0, 1, 2, 3}); le = np.load(os.path.join(e, "buildings.npz"), allow_pickle=True)["lit_seed"][:4]
            same = all(np.array_equal(p, q) for p, q in zip(X, E)) and np.array_equal(le, np.isfinite(TI)); print("M5 seed folders equal the saved M5 (arrival and lit houses):", same); assert same
        v = SC.variant(ctx, d + "/seed0", data); gx, gy, y, _ = ctx._rec
        dd, ii = cKDTree(np.c_[B["x"], B["y"]]).query(np.c_[gx, gy], distance_upper_bound=15.0); j = np.isfinite(dd); ii = np.minimum(ii, len(B["x"]) - 1)
        r = np.clip(((gy + .5 * f.cell) // f.res).astype(int), 0, f.ny30 - 1); c = np.clip(((gx + .5 * f.cell) // f.res).astype(int), 0, f.nx30 - 1)
        R = dict(seeds_alive=int(sum((a <= 4320).sum() > 10 for a in X)), hours={})
        for h in HOURS:
            m = h * 60; lit = np.where(j, np.mean([t[ii] <= m for t in TI], 0), np.mean([a[r, c] <= m for a in X], 0)); p = SC.S * lit
            A = [float((a <= m).sum() * ctx.km2) for a in X]; am = float(np.mean(A))
            R["hours"][str(h)] = dict(auc=auc(y, p), bits=SC.bits(y, p), expected_lost=float(p.sum()), lit_share=float(lit.mean()), area_km2=A, area_mean_km2=am, ratio_WFIGS_final=am / res["outlines_km2"]["WFIGS_final"], ratio_FEDS_17h=am / res["outlines_km2"]["FEDS_17h"])
        g = [np.mean([(a <= o["mins"]).sum() * ctx.km2 for a in X]) / o["observed_km2"] for o in ctx.outlines if o["usable"]]
        R["scorer_area_ratio"] = dict(value=float(np.exp(np.mean(np.log(g)))), outlines_h=[o["hours"] for o in ctx.outlines if o["usable"]])
        res["runs"][lab] = R; print(lab, json.dumps(R, indent=1))
    res["n_houses"] = int(len(y)); res["destroyed"] = int(y.sum()); res["bits_if_every_house_gets_the_mean_rate"] = SC.bits(y, np.full(len(y), y.mean()))
    json.dump(res, open(out, "w"), indent=1); print({k: v for k, v in res.items() if k != "runs"})


main()
