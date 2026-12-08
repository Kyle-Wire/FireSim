"""PROTOCOL-FIRE A54 (gridzip-lab physics/PROTOCOL-FIRE.md): cycle-2 triage reads 2 and 4 on saved M5 runs (DEV only).

python scripts/a54_reads.py <data_root> <runs_root> <out_dir> [--read2] [--read4]

Read 2, S2 on all DEV fires: population B house rows (scripts/a52_score.py rules: lit share from the saved M5 8-seed
run, d to the nearest burnable non-urban LANDFIRE cell) for every DEV fire with a damage record (Marshall, East
Troublesome, Tubbs, Camp, Almeda, Eaton, Palisades; Lahaina and Smokehouse Creek have no open record, A1/A2, so they
are out). Leave-one-fire-out: S2 (a, b, c) and S1 (s) refitted on the training fires, each fire's houses weighted
equally; held-out bits (p clipped 0.005-0.995, A41) and AUC per fire. Learning curve: pooled S2 fit on every subset of
3, 5 and 7 fires; median and range of c. Lead rule (A54): S2 beats S1 on >= 2/3 of the fires, no fire's S2 AUC more
than 0.05 below S1's (RG-CAL1), c has one sign in every fold.

Read 4, growth rate: every R-QA-usable outline (A52 section 5) of every DEV fire inside its saved M5 run (calibration
fires: the run's hours; blind fires: 72 h; Lahaina AM + PM union as blind_score), y = ln(M5 8-seed median model area /
mapped area), x = ln(hours since ignition). Per-fire OLS slope (fires with >= 2 usable outlines at different times);
pooled slope with fire intercepts; fire-cluster bootstrap SE (2,000 resamples of fires, numpy default_rng(54)).
Lead rule (A54): |pooled| > 2 SE and the per-fire slope has the pooled sign on >= 2/3 of the fires with a slope.
"""
import itertools, json, math, os, sys
from datetime import timedelta
import numpy as np

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
import a52_score as SC  # noqa: E402
import blind_score as BS  # noqa: E402
from a41_score import auc  # noqa: E402
from firesim import house_cal as HC  # noqa: E402
from firesim.real import Fire  # noqa: E402

DEV7 = SC.DEV
GROW = ["marshall_2021", "east_troublesome_2020", "tubbs_2017", "camp_2018", "almeda_2020", "eaton_2025", "palisades_2025",
        "lahaina_2023", "smokehouse_creek_2024"]
TOL = 0.10


def w_of(H, fires):
    return np.concatenate([np.full(len(H[f]["y"]), 1.0 / len(H[f]["y"])) for f in fires])


def cat(H, fires, k):
    return np.concatenate([H[f][k] for f in fires])


def read2(data, runs):
    H = {}
    for fz in DEV7:
        c = SC.FireCtx(fz, data); run = SC.m5_run(fz, runs); ks, A, idx = SC.arrivals(run)
        assert len(ks) == 8, (fz, ks)
        H[fz] = c.houses(run, idx, A, data); print(fz, "houses", len(H[fz]["y"]), flush=True)
    folds = {}
    for f in DEV7:
        tr = [g for g in DEV7 if g != f]
        th = HC.fit_s2(cat(H, tr, "lit"), cat(H, tr, "d"), cat(H, tr, "y"), w_of(H, tr))
        s = HC.fit_s1(cat(H, tr, "lit"), cat(H, tr, "y"), w_of(H, tr))
        h = H[f]; p2 = HC.p_s2(th, h["lit"], h["d"]); p1 = s * h["lit"]
        own = float(np.clip(h["y"].mean(), 0.005, 0.995))
        folds[f] = dict(n=int(len(h["y"])), destroyed=int(h["y"].sum()), a=float(th[0]), b=float(th[1]), c=float(th[2]), s=s,
                        S2_bits=SC.bits(h["y"], p2), S1_bits=SC.bits(h["y"], p1), own_rate_bits=SC.bits(h["y"], np.full(len(h["y"]), own)),
                        S2_auc=auc(h["y"], p2), S1_auc=auc(h["y"], p1), S2_sum_p=float(p2.sum()), S1_sum_p=float(p1.sum()))
        print(f, json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in folds[f].items()}), flush=True)
    curve = {}
    for k in (3, 5, 7):
        cs = []
        for sub in itertools.combinations(DEV7, k):
            th = HC.fit_s2(cat(H, sub, "lit"), cat(H, sub, "d"), cat(H, sub, "y"), w_of(H, sub)); cs.append(float(th[2]))
        curve[k] = dict(subsets=len(cs), c_median=float(np.median(cs)), c_min=float(min(cs)), c_max=float(max(cs)))
    wins = sum(folds[f]["S2_bits"] < folds[f]["S1_bits"] for f in DEV7)
    auc_ok = all(folds[f]["S2_auc"] >= folds[f]["S1_auc"] - 0.05 for f in DEV7)
    signs = {int(np.sign(folds[f]["c"])) for f in DEV7}
    pooled = [float(v) for v in HC.fit_s2(cat(H, DEV7, "lit"), cat(H, DEV7, "d"), cat(H, DEV7, "y"), w_of(H, DEV7))]
    tot = lambda k: sum(folds[f][k] * folds[f]["n"] for f in DEV7) / sum(folds[f]["n"] for f in DEV7)
    rule = dict(S2_beats_S1_on=wins, of=len(DEV7), need=math.ceil(2 * len(DEV7) / 3), auc_rg_cal1=auc_ok, c_one_sign=len(signs) == 1,
                c_sign=(signs.pop() if len(signs) == 1 else None))
    rule["lead"] = bool(wins >= rule["need"] and auc_ok and rule["c_one_sign"])
    return dict(folds=folds, pooled_heldout=dict(S2_bits=tot("S2_bits"), S1_bits=tot("S1_bits")), learning_curve=curve,
                pooled_all7_theta=pooled, rule=rule,
                excluded=dict(lahaina_2023="no open damage record (A1/A2)", smokehouse_creek_2024="no open damage record (A1/A2)"))


def outlines_all(fz, data, runs):
    """(hours, mapped km2, M5 8-seed median model km2, source) for every outline inside the run, with R-QA flags."""
    if fz in SC.CAL:
        fire = Fire(SC.cfg_path(fz), data, 10.0); run = SC.m5_run(fz, runs); _, A, _ = SC.arrivals(run)
        T = float(json.load(open(SC.cfg_path(fz)))["hours"]) * 60.0
        outl = [(m, k, n) for m, k, n in fire.perimeters()]
    else:
        F = BS.FIRES[fz]; keys = F["runs"]
        cfgs = [os.path.join(REPO, "fires", "blind", f"{k}.json") for k in keys]; fires = [Fire(c, data, 10.0) for c in cfgs]
        fire = fires[0]; cfg = json.load(open(cfgs[0])); T = 72 * 60.0
        ens = [BS.arrivals(runs, k) for k in keys]; A = [z["arrival_min"].astype(np.float64) for z in ens[0][1]]
        if len(keys) == 2:
            lag = (fires[1].t0 - fires[0].t0) / timedelta(minutes=1)
            A = BS.burned_lahaina(fires[0], fires[1], A, [z["arrival_min"].astype(np.float64) for z in ens[1][1]], lag)
        o, _ = BS.outlines(fire, os.path.join(data, cfg["folder"]), (cfg["ignition"]["lon"], cfg["ignition"]["lat"]))
        outl = [(m, k, n) for m, k, n, _ in o]
    assert len(A) == 8, (fz, len(A))
    km2 = fire.res ** 2 / 1e6
    rows = [dict(hours=m / 60.0, obs=float(k.sum() * km2), source=n, model=float(np.median([(X <= m).sum() for X in A]) * km2), inside=m <= T + 1e-6)
            for m, k, n in outl if k.sum() > 0]
    for r in rows:
        r["dup_stamp"] = any(q is not r and abs(q["hours"] - r["hours"]) < 0.05 and abs(math.log(q["obs"] / r["obs"])) > math.log(1 + TOL) for q in rows)
        r["non_mono"] = any(q["hours"] < r["hours"] - 0.05 and r["obs"] < q["obs"] / (1 + TOL) for q in rows)
        r["usable"] = not r["dup_stamp"] and not r["non_mono"]
    return rows


def ols(X, y):
    b, *_ = np.linalg.lstsq(np.asarray(X, float), np.asarray(y, float), rcond=None); return b


def pooled_slope(R, fires):
    rows = [(f, r) for f in fires for r in R[f]]
    X = [[1.0 if g == f else 0.0 for g in fires] + [math.log(r["hours"])] for f, r in rows]
    y = [math.log(max(r["model"], 1e-6) / r["obs"]) for f, r in rows]
    return float(ols(X, y)[-1])


def read4(data, runs):
    R, per = {}, {}
    for fz in GROW:
        rows = outlines_all(fz, data, runs)
        R[fz] = [r for r in rows if r["usable"] and r["inside"] and r["model"] > 0]
        u = R[fz]; xs = [math.log(r["hours"]) for r in u]
        slope = float(ols(np.c_[np.ones(len(u)), xs], [math.log(r["model"] / r["obs"]) for r in u])[1]) if len({round(x, 3) for x in xs}) >= 2 else None
        per[fz] = dict(outlines=len(rows), inside=sum(r["inside"] for r in rows), usable_inside=len(u), slope=slope,
                       rows=[dict(source=r["source"], hours=round(r["hours"], 2), mapped_km2=round(r["obs"], 2), model_km2=round(r["model"], 2),
                                  ratio=round(r["model"] / r["obs"], 3), usable=r["usable"], dup_stamp=r["dup_stamp"], non_mono=r["non_mono"], inside=r["inside"]) for r in rows])
        print(fz, "usable", len(u), "slope", slope, flush=True)
    fires = [f for f in GROW if R[f]]
    b = pooled_slope(R, fires)
    rng = np.random.default_rng(54); boot = []
    for _ in range(2000):
        pick = list(rng.choice(len(fires), len(fires), replace=True))
        if len({fires[i] for i in pick}) < 2:
            continue
        RR = {f"{fires[i]}#{j}": R[fires[i]] for j, i in enumerate(pick)}
        boot.append(pooled_slope(RR, list(RR)))
    se = float(np.std(boot, ddof=1))
    sl = {f: per[f]["slope"] for f in GROW if per[f]["slope"] is not None}
    same = sum(np.sign(v) == np.sign(b) for v in sl.values())
    rule = dict(pooled_slope=b, cluster_boot_se=se, boot_n=len(boot), beyond_2se=abs(b) > 2 * se,
                fires_with_slope=len(sl), same_sign_on=int(same), need=math.ceil(2 * len(sl) / 3))
    rule["lead"] = bool(rule["beyond_2se"] and same >= rule["need"])
    return dict(per_fire=per, rule=rule, growth_exponent=1 + b)


if __name__ == "__main__":
    data, runs, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
    if "--read2" in sys.argv:
        r = read2(data, runs); json.dump(r, open(os.path.join(out, "read2_s2.json"), "w"), indent=1, default=float)
        print("READ2", json.dumps(r["rule"]), json.dumps(r["learning_curve"]), flush=True)
    if "--read4" in sys.argv:
        r = read4(data, runs); json.dump(r, open(os.path.join(out, "read4_growth.json"), "w"), indent=1, default=float)
        print("READ4", json.dumps(r["rule"]), flush=True)
