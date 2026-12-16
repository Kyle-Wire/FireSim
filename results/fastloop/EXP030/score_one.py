"""EXP-2026-030: score one fire's H3o row against the saved fast-loop M5 seeds 0-3 with fl_score.py's own one() (same scorer,
S1 s = 0.7121). Written because fl_score.py main() needs all three fast-loop fires' inputs and the Almeda and Marshall inputs
are missing from FireSim/data on THE-COW (16 Dec 2026). Not model code.
python results/fastloop/EXP030/score_one.py <data_root> <runs_root> <fix_dir> <fire> [<fire> ...]
"""
import json, os, sys

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
import a52_score as SC  # noqa: E402
import fl_score as FL  # noqa: E402

data, runs, fixdir = sys.argv[1:4]
res = dict(id="EXP030", seeds=sorted(FL.SEEDS), fires={})
for f in sys.argv[4:]:
    ctx = SC.FireCtx(f, data)
    M5 = FL.one(ctx, SC.m5_run(f, runs), data); fx = FL.one(ctx, os.path.join(fixdir, f, "fix", "ens"), data)
    res["fires"][f] = dict(M5=M5, fix=fx, bits_worse_by=fx["bits"] - M5["bits"], area_factor=fx["area_ratio"] / M5["area_ratio"],
                           auc_change=fx["auc"] - M5["auc"])
    print(f, json.dumps(res["fires"][f], default=float), flush=True)
out = os.path.join(REPO, "results", "fastloop", "EXP030"); os.makedirs(out, exist_ok=True)
json.dump(res, open(os.path.join(out, "score.json"), "w"), indent=1, default=float)
