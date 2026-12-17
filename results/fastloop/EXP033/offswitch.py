"""EXP-2026-030 A1 off-switch check: <fire> seed 0 run with the frozen M5 command at c978737 against the saved fast-loop M5 seed 0
(fl_score.py's M5 run). Cells burned (arrival raster) and per-house probabilities must match exactly. Exit 0 = match, 1 = no match.
python results/fastloop/EXP030/offswitch.py <data_root> <runs_root> <check_run_dir> <fire>   (EXP-033 copy of EXP030/offswitch.py with the fire as an argument)
"""
import json, os, sys
import numpy as np

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
import a52_score as SC  # noqa: E402

data, runs, chk = sys.argv[1:4]
f = sys.argv[4]; ctx = SC.FireCtx(f, data); m5 = SC.m5_run(f, runs)
a0 = np.load(os.path.join(m5, "arrival_seed0.npz"))["arrival_min"]; a1 = np.load(os.path.join(chk, "arrival_seed0.npz"))["arrival_min"]
h0 = SC.variant(ctx, m5, data, {0})["_h"]; h1 = SC.variant(ctx, chk, data, {0})["_h"]
out = dict(saved_m5=m5, check=chk, arrival_identical=bool(np.array_equal(a0, a1)),
           cells_burned=[int((a0 <= ctx.T).sum()), int((a1 <= ctx.T).sum())],
           houses_n=[int(len(h0["lit"])), int(len(h1["lit"]))],
           house_p_identical=bool(len(h0["lit"]) == len(h1["lit"]) and np.array_equal(h0["lit"], h1["lit"])))
out["max_abs_house_p_diff"] = float(np.max(np.abs(h0["lit"] - h1["lit"]))) if out["houses_n"][0] == out["houses_n"][1] else None
out["PASS"] = out["arrival_identical"] and out["house_p_identical"]
print(json.dumps(out, indent=1))
json.dump(out, open(os.path.join(os.path.dirname(chk.rstrip("/")), f"offswitch_{f}.json"), "w"), indent=1)
sys.exit(0 if out["PASS"] else 1)
