"""FAST-LOOP FL1 score: M5 + --wind-scale 1.175 against M5, both seeds 0-3, paired (docs/FAST-LOOP.md pass rule).

python scripts/fl1_score.py <data_root> <runs_root> <out_dir>

Same scorer as A52/A55 (scripts/a52_score.py: population B, A41 bits clipped 0.005-0.995, R-QA outlines), S1 (s = 0.7121).
M5 = the saved M5 8-seed run restricted to seeds 0-3 (pairing checked: M5 Marshall seed 0 rerun bit-identical, runs/fl1).
PASS = Almeda house AUC up >= 0.05, Marshall and East Troublesome house bits not worse by > 0.005, and no fire's area ratio
moves by more than x1.25 (written in docs/FAST-LOOP.md before the run).
"""
import json, math, os, sys

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
import a52_score as SC  # noqa: E402
from a41_score import auc  # noqa: E402

FIRES = ["marshall_2021", "east_troublesome_2020", "almeda_2020"]; SEEDS = {0, 1, 2, 3}


def one(ctx, run, data):
    v = SC.variant(ctx, run, data, SEEDS); h = v["_h"]; p = SC.S * h["lit"]
    return dict(run=run.replace("\\", "/").split("/runs/")[-1], seeds=v["seeds"], n=int(len(h["y"])), destroyed=int(h["y"].sum()),
                bits=SC.bits(h["y"], p), auc=auc(h["y"], p), sum_p=float(p.sum()),
                jaccard=v["spread"]["jaccard"], area_ratio=v["spread"]["area_ratio"], abs_ln_area=v["spread"]["abs_ln_area"])


def main():
    data, runs, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
    res = dict(fix="M5 + --wind-scale 1.175", seeds=sorted(SEEDS), fires={})
    for f in FIRES:
        ctx = SC.FireCtx(f, data)
        res["fires"][f] = dict(M5=one(ctx, SC.m5_run(f, runs), data), FL1=one(ctx, os.path.join(runs, "fl1", f, "WS1175", "ens"), data))
        print(f, json.dumps(res["fires"][f], default=float), flush=True)
    F = res["fires"]
    a = F["almeda_2020"]; c1 = a["FL1"]["auc"] - a["M5"]["auc"] >= 0.05
    c2 = {f: F[f]["FL1"]["bits"] - F[f]["M5"]["bits"] for f in ("marshall_2021", "east_troublesome_2020")}
    c3 = {f: F[f]["FL1"]["area_ratio"] / F[f]["M5"]["area_ratio"] for f in FIRES}
    rule = dict(almeda_auc=dict(M5=a["M5"]["auc"], FL1=a["FL1"]["auc"], up=a["FL1"]["auc"] - a["M5"]["auc"], ok=bool(c1)),
                control_bits_worse_by=c2, controls_ok=all(v <= 0.005 for v in c2.values()),
                area_factor=c3, area_ok=all(abs(math.log(v)) <= math.log(1.25) for v in c3.values()))
    rule["PASS"] = bool(rule["almeda_auc"]["ok"] and rule["controls_ok"] and rule["area_ok"])
    res["rule"] = rule
    json.dump(res, open(os.path.join(out, "score.json"), "w"), indent=1, default=float)
    print(json.dumps(rule, indent=1, default=float))


if __name__ == "__main__":
    main()
