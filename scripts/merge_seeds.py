"""Protocol A33: score two runs of one setting with different seeds (run_fire --seed-start) as one ensemble.

python scripts/merge_seeds.py fires/<fire>.json <data_root> <out_dir> <run_a> <run_b>

Copies every arrival_seed*.npz into out_dir, joins buildings.npz (lit_seed stacked, p_model = the share of all seeds that
lit each house, t_mean weighted by seeds lit), and writes result.json from run_a's with seeds, runs, seconds, the
building scores and the A8 fit recomputed over all seeds (cause shares weighted by houses lit). Both runs must carry the
same flags and commit (checked). Then run scripts/rescore.py on out_dir as for any run. Scoring only; no model run.
"""
import glob, json, os, re, shutil, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from firesim.real import Fire  # noqa: E402

cfg, data, out, ra, rb = sys.argv[1:6]
A = json.load(open(os.path.join(ra, "result.json"))); B = json.load(open(os.path.join(rb, "result.json")))
SAME = ("fire", "candidate", "commit", "house_survival", "cell", "wind_source", "gust_share", "road_cross", "hold_flame", "hold_from", "crown_rate",
        "fuel_disturbance", "ember_source", "ember_cut", "r_ref", "ember_wind", "hours")
bad = [k for k in SAME if A.get(k) != B.get(k)]
if bad == ["commit"]:                       # the chain pushes results between the halves; the model code must be the same
    import subprocess
    here = os.path.dirname(os.path.abspath(__file__))
    d = subprocess.run(["git", "diff", "--quiet", A["commit"], B["commit"], "--", "firesim", "scripts/run_fire.py", "scripts/wind_event.py"], cwd=here)
    assert d.returncode == 0, f"model code differs between {A['commit'][:7]} and {B['commit'][:7]}"
    bad = []
assert not bad, f"runs differ in {bad}"
os.makedirs(out, exist_ok=True)
seeds = []
for r in (ra, rb):
    for p in glob.glob(os.path.join(r, "arrival_seed*.npz")):
        if "partial" in p:
            continue
        s = int(re.findall(r"seed(\d+)", p)[0]); assert s not in seeds, f"seed {s} in both runs"; seeds.append(s)
        shutil.copy(p, out)
ba, bb = np.load(os.path.join(ra, "buildings.npz"), allow_pickle=True), np.load(os.path.join(rb, "buildings.npz"), allow_pickle=True)
assert np.array_equal(ba["label"], bb["label"])
lit = np.concatenate([ba["lit_seed"], bb["lit_seed"]]); n_s = len(lit)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from firesim.structures import loss_given_lit  # noqa: E402
p_model = loss_given_lit(lit.mean(0), A.get("house_survival"))   # A35 S1
cnt_a, cnt_b = ba["lit_seed"].sum(0), bb["lit_seed"].sum(0)
tsum = np.nan_to_num(ba["t_mean"]) * cnt_a + np.nan_to_num(bb["t_mean"]) * cnt_b
t_mean = np.where(cnt_a + cnt_b > 0, tsum / np.maximum(cnt_a + cnt_b, 1), np.nan)
extra = {k: ba[k] for k in ba.files if k not in ("x", "y", "p_model", "label", "lit_seed", "t_mean")}
np.savez_compressed(os.path.join(out, "buildings.npz"), x=ba["x"], y=ba["y"], p_model=p_model, label=ba["label"], lit_seed=lit, t_mean=t_mean, **extra)
res = dict(A); res.update(seeds=n_s, seed_start=0, runs=A["runs"] + B["runs"], seconds=A["seconds"] + B["seconds"],
                          stopped_early=(A.get("stopped_early") or B.get("stopped_early")) and f"{A.get('stopped_early')} | {B.get('stopped_early')}",
                          merged_from=[os.path.basename(os.path.normpath(ra)), os.path.basename(os.path.normpath(rb))])
label = ba["label"]; known = label >= 0
if known.any():
    y = label[known]; p = np.clip(p_model[known], 0.005, 0.995)
    bits = float(-(y * np.log2(p) + (1 - y) * np.log2(1 - p)).mean())
    pb = float(np.clip(y.mean(), 0.005, 0.995)); bits0 = float(-(y * np.log2(pb) + (1 - y) * np.log2(1 - pb)).mean())
    pm = p_model[known]; o = np.argsort(pm, kind="stable"); r = np.empty(len(o)); r[o] = np.arange(1, len(o) + 1)
    u, inv = np.unique(pm, return_inverse=True); r = (np.bincount(inv, r) / np.bincount(inv))[inv]
    n1 = int(y.sum()); n0 = len(y) - n1
    auc = float((r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)) if n1 and n0 else None
    wa, wb = A["buildings"]["destroyed_model_mean"] * A["seeds"], B["buildings"]["destroyed_model_mean"] * B["seeds"]
    cs = {k: (A["buildings"]["cause_share"][k] * wa + B["buildings"]["cause_share"][k] * wb) / max(wa + wb, 1e-9) for k in A["buildings"]["cause_share"]}
    res["buildings"] = dict(A["buildings"], destroyed_model_mean=float(pm.sum()), bits_per_building=bits, bits_same_fire_rate=bits0, auc=auc, cause_share=cs)
    if A.get("fit"):
        fire = Fire(cfg, data, A["cell"])
        fp = [q for q in fire.perimeters() if abs(q[0] / 60 - A["fit"]["hours"]) < 1e-6][0]
        arrs = [np.load(os.path.join(out, f"arrival_seed{s}.npz"))["arrival_min"] for s in sorted(seeds)]
        q = np.clip(np.mean([X <= fp[0] for X in arrs], 0), 0.005, 0.995); m = fp[1]
        area_bits = float(-(np.log2(q[m]).sum() + np.log2(1 - q[~m]).sum()))
        fb = float(np.clip(m.mean(), 0.005, 0.995)); cell0 = float(-(m.mean() * np.log2(fb) + (1 - m.mean()) * np.log2(1 - fb)))
        res["fit"] = dict(A["fit"], area_bits_per_building=area_bits / int(known.sum()), score=bits + area_bits / int(known.sum()),
                          bits_per_cell=area_bits / m.size, bits_per_cell_no_skill=cell0, building_ratio=bits / bits0,
                          area_ratio=area_bits / m.size / cell0, score_a8=bits / bits0 + area_bits / m.size / cell0)
json.dump(res, open(os.path.join(out, "result.json"), "w"), indent=1, default=float)
for f in ("map.png", "stdout.txt"):
    if os.path.exists(os.path.join(ra, f)):
        shutil.copy(os.path.join(ra, f), os.path.join(out, f))
print("merged", res["merged_from"], "seeds", sorted(seeds), "A8", res.get("fit", {}).get("score_a8"), "AUC", res.get("buildings", {}).get("auc"))
