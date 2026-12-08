"""FAST-LOOP score for one fix (docs/FAST-LOOP.md): the fix's runs (runs/fastloop/<ID>/<fire>/fix/ens, seeds 0-3) against the
saved M5 run's seeds 0-3, paired (RG-SEED1). Same scorer as A52/A55 (scripts/a52_score.py), S1 (s = 0.7121).

python scripts/fl_score.py <data_root> <runs_root> <ID> [<fix_dir>]     (fix_dir default runs/fastloop/<ID>; FL1 used runs/fl1, WS1175)

Also: the off-switch check (M5 Marshall seed 0 rerun with the new code = saved M5 seed 0, bit for bit), and per fire the seeds
whose fire leaves its start cell (more than 10 cells burned in 72 h).
PASS = Almeda house AUC up >= 0.05, Marshall and East Troublesome house bits not worse by > 0.005, no fire's area ratio moves by
more than x1.25.
"""
import json, math, os, sys
import numpy as np

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
import a52_score as SC  # noqa: E402
from a41_score import auc  # noqa: E402

FIRES = ["marshall_2021", "east_troublesome_2020", "almeda_2020"]; SEEDS = {0, 1, 2, 3}


def one(ctx, run, data):
    ks, A, idx = SC.arrivals(run, SEEDS)
    v = SC.variant(ctx, run, data, SEEDS); h = v["_h"]; p = SC.S * h["lit"]
    burned = [int((X <= ctx.T).sum()) for X in A]
    return dict(run=run.replace("\\", "/").split("/runs/")[-1], seeds=v["seeds"], n=int(len(h["y"])), destroyed=int(h["y"].sum()),
                bits=SC.bits(h["y"], p), auc=auc(h["y"], p), sum_p=float(p.sum()), cells_burned_72h=burned,
                seeds_alive=int(sum(b > 10 for b in burned)), area_km2_72h=[b * ctx.km2 for b in burned],
                jaccard=v["spread"]["jaccard"], area_ratio=v["spread"]["area_ratio"], abs_ln_area=v["spread"]["abs_ln_area"])


def main():
    data, runs, ID = sys.argv[1:4]
    fixdir = sys.argv[4] if len(sys.argv) > 4 else os.path.join(runs, "fastloop", ID); sub = sys.argv[5] if len(sys.argv) > 5 else "fix"
    out = os.path.join(REPO, "results", "fastloop", ID); os.makedirs(out, exist_ok=True)
    res = dict(id=ID, seeds=sorted(SEEDS), fires={})
    chk = os.path.join(fixdir, "marshall_2021", "M5chk", "seed0", "arrival_seed0.npz")
    if os.path.exists(chk):
        a = np.load(os.path.join(SC.m5_run("marshall_2021", runs), "arrival_seed0.npz"))["arrival_min"]
        res["off_switch_bit_identical"] = bool(np.array_equal(a, np.load(chk)["arrival_min"]))
    for f in FIRES:
        ctx = SC.FireCtx(f, data); fx = os.path.join(fixdir, f, sub, "ens")
        st = json.load(open(os.path.join(fixdir, f, sub, "seed0", "result.json")))
        res["fires"][f] = dict(M5=one(ctx, SC.m5_run(f, runs), data), fix=one(ctx, fx, data),
                               switches={k: st.get(k) for k in ("wind_scale", "creek_fuel", "ign_snap")})
        print(f, json.dumps(res["fires"][f], default=float), flush=True)
    F = res["fires"]; a = F["almeda_2020"]
    c2 = {f: F[f]["fix"]["bits"] - F[f]["M5"]["bits"] for f in ("marshall_2021", "east_troublesome_2020")}
    c3 = {f: F[f]["fix"]["area_ratio"] / F[f]["M5"]["area_ratio"] for f in FIRES}
    rule = dict(almeda_auc=dict(M5=a["M5"]["auc"], fix=a["fix"]["auc"], up=a["fix"]["auc"] - a["M5"]["auc"]),
                control_bits_worse_by=c2, area_factor=c3,
                almeda_seeds_alive=dict(M5=a["M5"]["seeds_alive"], fix=a["fix"]["seeds_alive"]))
    rule["PASS"] = bool(rule["almeda_auc"]["up"] >= 0.05 and all(v <= 0.005 for v in c2.values()) and all(abs(math.log(v)) <= math.log(1.25) for v in c3.values()))
    res["rule"] = rule
    json.dump(res, open(os.path.join(out, "score.json"), "w"), indent=1, default=float)
    print(json.dumps(rule, indent=1, default=float))


if __name__ == "__main__":
    main()
