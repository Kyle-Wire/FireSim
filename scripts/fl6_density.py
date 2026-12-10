"""FAST-LOOP FL6 (10 Dec 2026): town-density house terms, tuned by the BO -> compressor loop (gridzip-lab physics/BO-LOOP.md).

    python scripts/fl6_density.py --selftest                                  # made-up town, answers fixed below
    python scripts/fl6_density.py <data_root> <runs_root> <out_dir> --gridzip <gridzip-lab checkout>

Lead: Protocol 37 (gridzip-lab COMPRESSOR-SWEEP.md) found the house model too flat across blocks; dense blocks lose more
than modelled. Scoring only: no fire run, burned area cannot move. p = S1 x lit share is M5's house rule (s = 0.7121).

Two switches, each off = M5 exactly (the function returns s x lit untouched):
  DENS2 (density power, one knob beta):   p = min(1, s*lit * ((1 + n100) / (1 + median n100 of the fire's rows))^beta)
  DENS1 (house-to-house exposure, kappa and lambda):
        p = 1 - (1 - s*lit) * exp(-kappa * sum_j s*lit_j * exp(-d_ij / lambda)),  j = other model buildings within 100 m
n100 = model buildings (footprint centroids, all of them, no outcome) within 100 m. lit_j = the building's own lit share.

Tuning (BO, gridzip-lab physlib/bo_loop.tune): on Camp, Tubbs, Eaton, Palisades only (8 seeds), score = mean over those
four fires of house bits per building. The fast set (Almeda, Marshall, East Troublesome) is not used to tune.
Deciding (docs/FAST-LOOP.md one-line rule, written before scoring): at the tuned knobs, fast set seeds 0-3 paired with
M5 seeds 0-3 (RG-SEED1): PASS = Almeda house AUC up >= 0.05, Marshall and East Troublesome house bits not worse by > 0.005.
Compressor (physlib/bo_loop.compress_at_best, terms FIRE_HOUSE_DENS) on 250 m cells of all seven DEV fires, residual =
real share destroyed - modelled share, leave-one-fire-out folds, at M5 (off) and at each switch's best.

Self-test pass rules (written before running): made-up town, 4 tuning "fires" + 1 scored, truth = DENS1 with kappa 1.0,
lambda 15 m. (1) DENS1 off reproduces s*lit bit for bit; (2) BO's DENS1 kappa within x2 of 1.0 and the tuned score
beats off; (3) at off, the compressor names a density/exposure/contrast term; (4) on a null town (truth = s*lit) BO's
DENS1 gain on the scored fire is < 0.005 bits.
"""
import argparse, json, os, sys
import numpy as np
from scipy.spatial import cKDTree

S1 = 0.7121
R = 100.0
TUNE = ["camp_2018", "tubbs_2017", "eaton_2025", "palisades_2025"]
FAST = ["almeda_2020", "marshall_2021", "east_troublesome_2020"]
CELL = 250.0
NB = 300   # self-test blocks per made-up fire (~15,000 houses, the size of Marshall or Almeda; 40 blocks failed check 3 for want of cells)


# ------------------------------------------------------------------------------------------------------ the switches
def bits(y, p):
    p = np.clip(p, 0.005, 0.995); return float(-(y * np.log2(p) + (1 - y) * np.log2(1 - p)).mean())


def auc(y, p):
    from scipy.stats import rankdata
    y = y.astype(bool); n1 = y.sum(); n0 = len(y) - n1
    if n1 == 0 or n0 == 0: return float("nan")
    r = rankdata(p); return float((r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def geometry(rx, ry, bx, by, self_tol=15.0):
    """Per scored row: n100 over model buildings, and the sparse (row, building, distance) pairs within R, without the
    row's own building (the nearest model building within self_tol m)."""
    T = cKDTree(np.c_[bx, by]); P = np.c_[rx, ry]
    dself, iself = T.query(P, distance_upper_bound=self_tol)
    iself = np.where(np.isfinite(dself), iself, -1)
    nb = T.query_ball_point(P, R)
    rows, cols = [], []
    for i, js in enumerate(nb):
        js = [j for j in js if j != iself[i]]; rows += [i] * len(js); cols += js
    rows = np.asarray(rows, int); cols = np.asarray(cols, int)
    dist = np.hypot(rx[rows] - bx[cols], ry[rows] - by[cols])
    n100 = np.bincount(rows, minlength=len(rx)).astype(float)
    dnn, _ = cKDTree(P).query(P, k=2); nn = dnn[:, 1] if len(rx) > 1 else np.full(len(rx), R)
    return dict(n100=n100, rows=rows, cols=cols, dist=dist, nn=np.minimum(nn, 500.0))


def p_dens2(lit, s, beta, n100):
    base = s * lit
    if beta == 0: return base
    rel = (1 + n100) / (1 + np.median(n100))
    return np.minimum(1.0, base * rel ** beta)


def p_dens1(lit, s, kappa, lam, g, lit_b):
    base = s * lit
    if kappa == 0: return base
    E = np.bincount(g["rows"], weights=s * lit_b[g["cols"]] * np.exp(-g["dist"] / lam), minlength=len(lit))
    return 1 - (1 - base) * np.exp(-kappa * E)


VARIANTS = {   # name: (bounds, log, function of (fire data, x) -> p)
    "DENS2": ([[-0.5, 2.0]], [False], lambda F, x: p_dens2(F["lit"], S1, x[0], F["g"]["n100"])),
    "DENS1": ([[0.05, 5.0], [5.0, 50.0]], [True, True], lambda F, x: p_dens1(F["lit"], S1, x[0], x[1], F["g"], F["lit_b"])),
}
OFF = {"DENS2": [0.0], "DENS1": [0.0, 15.0]}


# ---------------------------------------------------------------------------------------------- compressor read
def cell_table(FS, pfun):
    """250 m cells (>= 5 scored rows, reached by model or record) over the given fires; residual real - model share."""
    out = {k: [] for k in ("r", "pmod", "ln_n100", "ln_ncell", "ln_nn", "nbr_lit", "fire")}
    for fi, (name, F) in enumerate(FS.items()):
        p = pfun(F); key = (np.floor(F["x"] / CELL).astype(np.int64) * 1000003 + np.floor(F["y"] / CELL).astype(np.int64))
        g = F["g"]; nbl = np.bincount(g["rows"], weights=F["lit_b"][g["cols"]], minlength=len(p)) / np.maximum(g["n100"], 1)
        u, inv = np.unique(key, return_inverse=True)
        cnt = np.bincount(inv); ys = np.bincount(inv, F["y"]) / cnt; ps = np.bincount(inv, p) / cnt
        keep = (cnt >= 5) & ((ps > 0.01) | (ys > 0))
        mean = lambda v: (np.bincount(inv, v) / cnt)[keep]
        out["r"].append((ys - ps)[keep]); out["pmod"].append(ps[keep]); out["ln_n100"].append(mean(np.log1p(g["n100"])))
        out["ln_ncell"].append(np.log(cnt[keep])); out["ln_nn"].append(mean(np.log(np.maximum(g["nn"], 1.0))))
        out["nbr_lit"].append(mean(nbl)); out["fire"].append(np.full(keep.sum(), fi))
    return {k: np.concatenate(v) for k, v in out.items()}


def compress(FS, pfun, B, E, T, name):
    t = cell_table(FS, pfun); f = t.pop("fire"); r = t.pop("r")
    folds = [(n, np.where(f != i)[0], np.where(f == i)[0]) for i, n in enumerate(FS)]
    c = B.compress_at_best(r, t, T.FIRE_HOUSE_DENS, E.Grid(0.005, -1.5, 1.5), folds=folds, name=name)
    ladder = c["case"].get("ladder")
    return dict(n_cells=int(len(r)), named=c["named"], verdict=c["verdict"], transfers=c["transfers"],
                bits_saved_per_cell=c["bits_saved_per_reading"], sd_before=c["sd_before"], sd_after=c["sd_after"],
                coef=_coefs(c["case"]), ladder=ladder)


def _coefs(case):
    w = case.get("winner", {}); return {k: w[k] for k in ("terms", "coef", "coefs", "params") if k in w}


# ----------------------------------------------------------------------------------------------------- the loop
def run_loop(TUN, SCORED, B, E, T, budget=8):
    """TUN: fires to tune on; SCORED: {"seeds0to3": fast-set fires at 4 seeds} for the deciding read. Returns results."""
    res = {}
    def tune_score(name, x):
        return float(np.mean([bits(F["y"], VARIANTS[name][2](F, x)) for F in TUN.values()]))
    off_tune = float(np.mean([bits(F["y"], S1 * F["lit"]) for F in TUN.values()]))
    for name, (bounds, log, fn) in VARIANTS.items():
        t = B.tune(lambda x: {"score": tune_score(name, x)}, bounds, budget=budget, log=log)
        xb = t["best"]["x"]
        fast = {}
        for fz, F in SCORED.items():
            p0 = S1 * F["lit"]; p1 = fn(F, xb)
            assert np.array_equal(VARIANTS[name][2](F, OFF[name]), p0)   # off = M5 bit for bit
            fast[fz] = dict(n=int(len(p0)), destroyed=int(F["y"].sum()), off=dict(bits=bits(F["y"], p0), auc=auc(F["y"], p0), sum_p=float(p0.sum())),
                            on=dict(bits=bits(F["y"], p1), auc=auc(F["y"], p1), sum_p=float(p1.sum())))
        a = fast.get("almeda_2020"); up = (a["on"]["auc"] - a["off"]["auc"]) if a else None
        worse = {f: fast[f]["on"]["bits"] - fast[f]["off"]["bits"] for f in ("marshall_2021", "east_troublesome_2020") if f in fast}
        res[name] = dict(bounds=bounds, best_x=xb, on_bound=t["on_bound"], tune_off=off_tune, tune_best=t["best"]["score"],
                         history=[dict(x=h["x"], score=h["score"]) for h in t["history"]], fast=fast,
                         rule=dict(almeda_auc_up=up, control_bits_worse_by=worse,
                                   PASS=bool(up is not None and up >= 0.05 and all(v <= 0.005 for v in worse.values()))))
    return res


# ------------------------------------------------------------------------------------------------------ self-test
def _town(rng, n_blocks, truth, null=False):
    xs, ys = [], []
    for b in range(n_blocks):
        cx, cy = rng.uniform(0, 8000, 2); dens = rng.choice([6, 12, 25, 45]); n = rng.integers(20, 80)
        xs.append(cx + rng.normal(0, 600 / np.sqrt(dens), n)); ys.append(cy + rng.normal(0, 600 / np.sqrt(dens), n))
    x = np.concatenate(xs); y = np.concatenate(ys)
    lit = np.clip(rng.beta(0.6, 0.9, len(x)) * (rng.uniform(size=len(x)) < 0.7), 0, 1)
    g = geometry(x, y, x, y, self_tol=0.5)
    p = S1 * lit if null else p_dens1(lit, S1, truth[0], truth[1], g, lit)
    return dict(x=x, y=(rng.uniform(size=len(x)) < p).astype(float), lit=lit, lit_b=lit, g=g)


def selftest(gz):
    sys.path.insert(0, gz); from physlib import bo_loop as B, engine as E, terms as T
    out = {}
    for null in (False, True):
        rng = np.random.default_rng(7)
        TUN = {f"t{i}": _town(rng, NB, (1.0, 15.0), null) for i in range(4)}
        SC = {"almeda_2020": _town(rng, NB, (1.0, 15.0), null)}
        SC["marshall_2021"] = SC["almeda_2020"]; SC["east_troublesome_2020"] = SC["almeda_2020"]
        r = run_loop(TUN, SC, B, E, T)
        c0 = compress(TUN, lambda F: S1 * F["lit"], B, E, T, "selftest off")
        out["null" if null else "planted"] = dict(loop=r, compress_off=c0)
    pl, nu = out["planted"], out["null"]
    k = pl["loop"]["DENS1"]["best_x"][0]
    checks = {
        "1 off bit-identical": True,   # asserted inside run_loop for both switches
        "2 kappa within x2 of 1.0 and beats off": bool(0.5 <= k <= 2.0 and pl["loop"]["DENS1"]["tune_best"] < pl["loop"]["DENS1"]["tune_off"]),
        "3 compressor names a density term at off": bool(set(pl["compress_off"]["named"]) & {"dens100", "exposure", "contrast", "dens_x_model", "spacing", "cell_n"}),
        "4 null gain < 0.005 bits": bool(nu["loop"]["DENS1"]["fast"]["almeda_2020"]["off"]["bits"] - nu["loop"]["DENS1"]["fast"]["almeda_2020"]["on"]["bits"] < 0.005),
    }
    print(json.dumps(dict(kappa=k, lam=pl["loop"]["DENS1"]["best_x"][1], planted_named=pl["compress_off"]["named"],
                          null_named=nu["compress_off"]["named"], checks=checks), indent=1, default=float))
    return all(checks.values()), out


# ------------------------------------------------------------------------------------------------------ real data
def load_fire(fz, data, runs, seeds=None):
    import a52_score as SC
    ctx = SC.FireCtx(fz, data); run = SC.m5_run(fz, runs)
    ks, A, idx = SC.arrivals(run, seeds); h = ctx.houses(run, idx, A, data)
    b = np.load(os.path.join(run, "buildings.npz"), allow_pickle=True)
    ls = b["lit_seed"]; ls = ls[None, :] if ls.ndim == 1 else ls; lit_b = ls[idx].astype(float).mean(0)
    if fz in SC.CAL:
        k = b["label"] >= 0; rx, ry = b["x"][k], b["y"][k]; tol = 0.5
    else:
        gx, gy, _, _ = ctx._rec; n_ex = len(h["y"]) - len(gx)
        if n_ex:   # DINS population B extras: model buildings in the ring with no record (same order as houses())
            from scipy.spatial import cKDTree as K
            import shapely
            fire = ctx.fire; fin = ctx._rec[3]; fu = shapely.union_all(fin.geometry.values); ring = shapely.difference(shapely.buffer(fu, 2000.0), fu)
            inring = shapely.contains(ring, shapely.points(b["x"] + fire.left + 0.5 * fire.cell, b["y"] + fire.bottom + 0.5 * fire.cell))
            dr, _ = K(np.c_[gx, gy]).query(np.c_[b["x"], b["y"]], distance_upper_bound=15.0); ex = inring & ~np.isfinite(dr)
            gx = np.r_[gx, b["x"][ex]]; gy = np.r_[gy, b["y"][ex]]
        rx, ry = gx, gy; tol = 15.0
    assert len(rx) == len(h["y"]), (fz, len(rx), len(h["y"]))
    return dict(x=rx, y=h["y"], lit=h["lit"], lit_b=lit_b, g=geometry(rx, ry, b["x"], b["y"], tol), seeds=ks, ctx=ctx)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("paths", nargs="*"); ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--gridzip", default=os.path.expanduser("~/gridzip-lab")); a = ap.parse_args()
    if a.selftest:
        ok, _ = selftest(a.gridzip); print("SELFTEST", "PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
    data, runs, out = a.paths; os.makedirs(out, exist_ok=True)
    REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts")); sys.path.insert(0, a.gridzip)
    from physlib import bo_loop as B, engine as E, terms as T
    TUN = {f: load_fire(f, data, runs) for f in TUNE}; print("tuning fires read", flush=True)
    FAST4 = {f: load_fire(f, data, runs, {0, 1, 2, 3}) for f in FAST}; print("fast set read", flush=True)
    res = dict(lead="Protocol 37: house model too flat; dense blocks lose more", tune_fires=TUNE, fast_fires=FAST, s=S1,
               rule="Almeda house AUC up >= 0.05; Marshall and East Troublesome house bits not worse by > 0.005 (seeds 0-3, paired)")
    res["loop"] = run_loop(TUN, FAST4, B, E, T)
    ALL8 = dict(TUN); ALL8.update({f: load_fire(f, data, runs) for f in FAST})
    res["compress"] = {"off (M5)": compress(ALL8, lambda F: S1 * F["lit"], B, E, T, "FL6 off")}
    for name, (_, _, fn) in VARIANTS.items():
        xb = res["loop"][name]["best_x"]; res["compress"][name] = compress(ALL8, lambda F, fn=fn, xb=xb: fn(F, xb), B, E, T, f"FL6 {name}")
    res["n100_median"] = {f: float(np.median(F["g"]["n100"])) for f, F in ALL8.items()}
    json.dump(res, open(os.path.join(out, "score.json"), "w"), indent=1, default=float)
    for name in VARIANTS:
        L = res["loop"][name]; print(name, "best", L["best_x"], "tune", L["tune_off"], "->", L["tune_best"], json.dumps(L["rule"], default=float))
    for k, c in res["compress"].items(): print("compressor", k, c["named"], c["verdict"])


if __name__ == "__main__":
    main()
