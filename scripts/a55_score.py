"""PROTOCOL-FIRE A55 (+ addendum) cycle-2 rehearsal score: M6c = M5 + TG1 + CR1 + F4b against M5 with S1 (DEV only).

python scripts/a55_score.py <data_root> <runs_root> <out_dir>

Same scorer as the A52 rehearsal (scripts/a52_score.py: R-QA outlines, population B, A41 bits clipped 0.005-0.995).
Variants: M5 (saved runs, S1 s = 0.7121); M6c (runs/a55/<fire>/M6c/ens, 8 seeds); M6c seeds 0-3; TG1 off
(runs/a55/<fire>/noTG1/ens) and CR1 off (noCR1), seeds 0-3.
F4b (A55): one loss share s, maximum likelihood on all seven DEV fires with a damage record, each fire's houses weighted
equally (firesim/house_cal.fit_s1, A35's method), on the saved M5 8-seed lit shares (the only runs that exist on all
seven); p = s x lit share. Reported beside it, not deciding: s refitted leave-one-fire-out (the scored fire left out).
Rules (A52 section 3, A55):
- Stop (no A42 look if any holds): M6c's pooled house bits (F4b) above M5's (S1); median Jaccard falls by more than
  0.01; any fire's mean |ln area ratio| grows by more than ln 1.25.
- Drop: a fix whose removal improves house bits by >= 0.005 per building or median Jaccard by >= 0.01 (TG1, CR1:
  ablation against M6c seeds 0-3; F4b: M6c with S1 against M6c with F4b, 8 seeds).
- RG-ET1, RG-ALM1: East Troublesome's and Almeda's area ratio (geometric mean over usable outlines) within x1.25 of M5's.
- RG-CAL1: no fire's house AUC more than 0.05 below M5's (S1).
"""
import json, math, os, sys
import numpy as np

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
import a52_score as SC  # noqa: E402
from a41_score import auc  # noqa: E402
from firesim import house_cal as HC  # noqa: E402

REH = SC.REH; DEV = SC.DEV; S1 = SC.S
VARS = {"M6c": ("M6c", None), "M6c_s0to3": ("M6c", {0, 1, 2, 3}), "noTG1": ("noTG1", None), "noCR1": ("noCR1", None)}


def fit_s(H, fires):
    w = np.concatenate([np.full(len(H[f]["y"]), 1.0 / len(H[f]["y"])) for f in fires])
    return HC.fit_s1(np.concatenate([H[f]["lit"] for f in fires]), np.concatenate([H[f]["y"] for f in fires]), w)


def scores(h, s):
    p = s * h["lit"]; y = h["y"]
    return dict(n=int(len(y)), destroyed=int(y.sum()), bits=SC.bits(y, p), auc=auc(y, p), sum_p=float(p.sum()))


def main():
    data, runs, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
    ctx = {f: SC.FireCtx(f, data) for f in REH}
    V = {"M5": {f: SC.variant(ctx[f], SC.m5_run(f, runs), data) for f in REH}}
    for name, (d, seeds) in VARS.items():
        V[name] = {f: SC.variant(ctx[f], os.path.join(runs, "a55", f, d, "ens"), data, seeds) for f in REH}
        print(name, "read", flush=True)
    M5H = {f: V["M5"][f]["_h"] for f in REH}
    for f in DEV:
        if f not in M5H:
            c = SC.FireCtx(f, data); run = SC.m5_run(f, runs); ks, A, idx = SC.arrivals(run); M5H[f] = c.houses(run, idx, A, data)
    s_f4b = fit_s(M5H, DEV); s_lofo = {f: fit_s(M5H, [g for g in DEV if g != f]) for f in REH}
    print("F4b s", s_f4b, "LOFO", s_lofo, flush=True)
    res = dict(protocol="gridzip-lab PROTOCOL-FIRE A55 + addendum (M6c), A52 section 3 rules", fires=REH,
               f4b=dict(s=s_f4b, fit="fit_s1 on the saved M5 lit shares of all seven DEV fires, each fire weighted equally",
                        s_lofo=s_lofo, fires={f: dict(n=int(len(M5H[f]["y"])), destroyed=int(M5H[f]["y"].sum())) for f in DEV}),
               outlines={f: [{k: v for k, v in o.items() if k != "mask"} for o in ctx[f].outlines] for f in REH})
    out_v = {}
    for name, VV in V.items():
        e = dict(runs={f: VV[f]["run"] for f in REH}, seeds={f: VV[f]["seeds"] for f in REH},
                 spread={f: VV[f]["spread"] for f in REH},
                 median_jaccard=float(np.median([VV[f]["spread"]["jaccard"] for f in REH])))
        hs = {f: dict(S1=scores(VV[f]["_h"], S1), F4b=scores(VV[f]["_h"], s_f4b), F4b_lofo=scores(VV[f]["_h"], s_lofo[f])) for f in REH}
        N = sum(hs[f]["S1"]["n"] for f in REH)
        pooled = {k: sum(hs[f][k]["bits"] * hs[f][k]["n"] for f in REH) / N for k in ("S1", "F4b", "F4b_lofo")}
        e["houses"] = dict(per_fire=hs, pooled=pooled, rule=pooled["S1"] if name == "M5" else pooled["F4b"])
        out_v[name] = e
    res["variants"] = out_v
    m5, m6 = out_v["M5"], out_v["M6c"]
    stop = dict(house=dict(M5_S1=m5["houses"]["rule"], M6c_F4b=m6["houses"]["rule"], holds=m6["houses"]["rule"] > m5["houses"]["rule"]),
                jaccard=dict(M5=m5["median_jaccard"], M6c=m6["median_jaccard"], holds=m5["median_jaccard"] - m6["median_jaccard"] > 0.01),
                area={f: dict(M5=m5["spread"][f]["abs_ln_area"], M6c=m6["spread"][f]["abs_ln_area"],
                              holds=m6["spread"][f]["abs_ln_area"] - m5["spread"][f]["abs_ln_area"] > math.log(1.25)) for f in REH})
    stop["any_holds"] = bool(stop["house"]["holds"] or stop["jaccard"]["holds"] or any(v["holds"] for v in stop["area"].values()))
    base = out_v["M6c_s0to3"]; drop = {}
    for v, label in (("noTG1", "F1 TG1"), ("noCR1", "F3 CR1")):
        dh = base["houses"]["rule"] - out_v[v]["houses"]["rule"]; dj = out_v[v]["median_jaccard"] - base["median_jaccard"]
        drop[label] = dict(variant=v, house_bits_improve_when_removed=dh, median_jaccard_improve_when_removed=dj, drop=bool(dh >= 0.005 or dj >= 0.01))
    dh = m6["houses"]["pooled"]["F4b"] - m6["houses"]["pooled"]["S1"]
    drop["F4b"] = dict(variant="M6c with S1 (s 0.7121)", house_bits_improve_when_removed=dh, median_jaccard_improve_when_removed=0.0, drop=bool(dh >= 0.005))
    rg = {}
    for f, key in (("east_troublesome_2020", "RG-ET1"), ("almeda_2020", "RG-ALM1")):
        r5, r6 = m5["spread"][f]["area_ratio"], m6["spread"][f]["area_ratio"]
        rg[key] = dict(M5=r5, M6c=r6, factor=r6 / r5, passes=abs(math.log(r6 / r5)) <= math.log(1.25))
    rg["RG-CAL1"] = dict(per_fire={f: dict(M5_S1=m5["houses"]["per_fire"][f]["S1"]["auc"], M6c_F4b=m6["houses"]["per_fire"][f]["F4b"]["auc"]) for f in REH})
    rg["RG-CAL1"]["passes"] = all(v["M6c_F4b"] >= v["M5_S1"] - 0.05 for v in rg["RG-CAL1"]["per_fire"].values())
    res.update(stop_rule=stop, drop_rule=drop, regression=rg)
    res["verdict"] = "STOP: no A42 look" if stop["any_holds"] else ("regression case fails" if not all(v["passes"] for v in rg.values()) else "go to the A42 look (keep rule K1/K2)")
    json.dump(res, open(os.path.join(out, "score.json"), "w"), indent=1, default=float)
    print(json.dumps({k: res[k] for k in ("f4b", "stop_rule", "drop_rule", "regression", "verdict")}, indent=1, default=float))
    for n, v in out_v.items():
        print(n, "house rule", round(v["houses"]["rule"], 4), "S1", round(v["houses"]["pooled"]["S1"], 4), "median J", round(v["median_jaccard"], 3),
              {f: (round(v["spread"][f]["jaccard"], 3), round(v["spread"][f]["area_ratio"], 2)) for f in REH})


if __name__ == "__main__":
    main()
