"""Protocol A34 follow-up: house-level calibration of scored ensemble runs (scoring only; no model run).

python scripts/houses_calibration.py <data_root> <out_stem> <fire>=<run dir> [...]
Writes <out_stem>.json and <out_stem>.md.

Per fire, on the houses with a label (label >= 0):
- 10 equal-width bins of the ensemble probability p_model (the share of seeds that lit the house; with 8 seeds it takes
  the values k/8): count, mean predicted, observed loss share, and each bin's share of the building bits.
- Brier score of p_model and of the constant reference (every house at the fire's own observed loss share), the Brier
  skill score, and Murphy's decomposition over the distinct p values (reliability, resolution, uncertainty).
- Building bits (the A8 building part's numerator; p clipped to 0.005/0.995) split three ways: houses at p = 0 that
  were destroyed (missed), houses at p = 1 that survived (sure but wrong), everything else.
- Shrink check (leave one fire out): p' = a + (b - a) p with a, b fitted (least bits) on the other three fires pooled,
  applied to the held-out fire; reports its A8 building part. An exploration of what a calibrated house layer could buy,
  not a change to M4.
- Where: houses inside and outside the observed final perimeter (perimeters/final.geojson): count, observed losses,
  expected lit (sum of p).
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from firesim.real import Fire  # noqa: E402
from seed_spread import final_mask, bits  # noqa: E402

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def lb(y, p):
    p = np.clip(p, 0.005, 0.995)
    return -(y * np.log2(p) + (1 - y) * np.log2(1 - p))


def run(fz, rdir, data):
    res = json.load(open(os.path.join(rdir, "result.json")))
    fire = Fire(os.path.join(REPO, "fires", f"{fz}.json"), data, res["cell"])
    b = np.load(os.path.join(rdir, "buildings.npz"), allow_pickle=True)
    known = b["label"] >= 0
    y = b["label"][known].astype(float); p = b["p_model"][known].astype(float)
    x, yy = b["x"][known], b["y"][known]
    seeds = int(b["lit_seed"].shape[0]); n = len(y); rate = float(y.mean())
    # bins
    edges = np.linspace(0, 1, 11); k = np.clip(np.digitize(p, edges[1:-1]), 0, 9)
    e = lb(y, p); tot_bits = float(e.sum()); bits0 = float(lb(y, np.full(n, rate)).mean())
    bins = []
    for i in range(10):
        s = k == i
        bins.append(dict(lo=float(edges[i]), hi=float(edges[i + 1]), n=int(s.sum()), p_mean=float(p[s].mean()) if s.any() else None,
                         observed=float(y[s].mean()) if s.any() else None, bits_share=float(e[s].sum() / tot_bits)))
    # Brier and Murphy decomposition over the distinct p values
    bs = float(((p - y) ** 2).mean()); bs0 = float(((rate - y) ** 2).mean())
    rel = res_ = 0.0
    for v in np.unique(p):
        s = p == v; o = y[s].mean(); w = s.mean()
        rel += w * (v - o) ** 2; res_ += w * (o - rate) ** 2
    # bits split
    miss = (p == 0) & (y == 1); sure = (p == 1) & (y == 0); rest = ~(miss | sure)
    split = {nm: dict(n=int(s.sum()), bits_share=float(e[s].sum() / tot_bits), part_of_a8_building=float(e[s].sum() / n / bits0))
             for nm, s in (("p0_destroyed", miss), ("p1_survived", sure), ("rest", rest))}
    # inside / outside the final perimeter (30 m grid of final_mask)
    fin = final_mask(fire)                                   # row 0 = south, like the solver grid
    col = np.floor((x + 0.5 * fire.cell) / fire.res).astype(int)
    row = np.floor((yy + 0.5 * fire.cell) / fire.res).astype(int)
    ok = (row >= 0) & (row < fin.shape[0]) & (col >= 0) & (col < fin.shape[1])
    inside = np.zeros(n, bool); inside[ok] = fin[row[ok], col[ok]]
    where = {nm: dict(n=int(s.sum()), destroyed_observed=int(y[s].sum()), lit_expected=float(p[s].sum()),
                      p0_destroyed=int((miss & s).sum()), p1_survived=int((sure & s).sum()), bits_share=float(e[s].sum() / tot_bits))
             for nm, s in (("inside_final", inside), ("outside_final", ~inside))}
    return dict(_y=y, _p=p, _bits0=bits0, fire=fz, run=os.path.basename(os.path.normpath(rdir)), seeds=seeds, n=n, destroyed_observed=int(y.sum()), observed_rate=rate,
                lit_expected=float(p.sum()), a8_building=float(bits(y, p) / bits0), auc=res["buildings"]["auc"],
                brier=bs, brier_constant_rate=bs0, brier_skill=1 - bs / bs0,
                murphy=dict(reliability=rel, resolution=res_, uncertainty=rate * (1 - rate), note="brier = reliability - resolution + uncertainty"),
                p_at_0=float((p == 0).mean()), p_at_1=float((p == 1).mean()), bins=bins, bits_split=split, where=where)


def md(R):
    f3 = lambda v: "-" if v is None else f"{v:.3f}"
    L = ["# A34 follow-up: house calibration of M4 (8 seeds)", "",
         "Scoring only, no model run. p = share of the 8 seeds that lit the house. Constant reference = every house at the fire's",
         "own observed loss share (A34 baseline (b)). Bits are the A8 building part's (p clipped to 0.005/0.995).", ""]
    L += ["| Fire | houses | lost (obs) | lit (sum p) | A8 building | Brier | Brier const | skill | reliability | resolution | p=0 | p=1 | AUC |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for v in R.values():
        L.append(f"| {v['fire']} | {v['n']} | {v['destroyed_observed']} | {v['lit_expected']:.0f} | {f3(v['a8_building'])} | {f3(v['brier'])} | {f3(v['brier_constant_rate'])} | "
                 f"{v['brier_skill']:+.3f} | {f3(v['murphy']['reliability'])} | {f3(v['murphy']['resolution'])} | {v['p_at_0']:.2f} | {v['p_at_1']:.2f} | {f3(v['auc'])} |")
    L += ["", "Shrink check, leave one fire out (p' = a + (b - a) p fitted on the other three fires; exploration, not a change to M4):", "",
          "| Fire | a | b | A8 building, M4 | A8 building, shrunk |", "|---|---|---|---|---|"]
    for v in R.values():
        s = v["shrink_lofo"]; L.append(f"| {v['fire']} | {s['a']:.3f} | {s['b']:.3f} | {v['a8_building']:.3f} | {s['a8_building']:.3f} |")
    L.append("")
    for v in R.values():
        L += [f"## {v['fire']}", "", "| p bin | houses | mean p | observed loss share | share of building bits |", "|---|---|---|---|---|"]
        for q in v["bins"]:
            L.append(f"| {q['lo']:.1f}-{q['hi']:.1f} | {q['n']} | {f3(q['p_mean'])} | {f3(q['observed'])} | {q['bits_share']:.2f} |")
        s = v["bits_split"]
        L += ["", "| Building bits from | houses | share of bits | part of A8 building |", "|---|---|---|---|"]
        for nm, lab in (("p0_destroyed", "p = 0, destroyed"), ("p1_survived", "p = 1, survived"), ("rest", "all others")):
            L.append(f"| {lab} | {s[nm]['n']} | {s[nm]['bits_share']:.2f} | {s[nm]['part_of_a8_building']:.3f} |")
        L += ["", "| Houses | n | lost (obs) | lit (sum p) | p=0 lost | p=1 survived | share of bits |", "|---|---|---|---|---|---|---|"]
        for nm, lab in (("inside_final", "inside final perimeter"), ("outside_final", "outside final perimeter")):
            w = v["where"][nm]
            L.append(f"| {lab} | {w['n']} | {w['destroyed_observed']} | {w['lit_expected']:.0f} | {w['p0_destroyed']} | {w['p1_survived']} | {w['bits_share']:.2f} |")
        L.append("")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    data, stem = sys.argv[1], sys.argv[2]
    R = {}
    for arg in sys.argv[3:]:
        fz, rd = arg.split("=")
        R[fz] = run(fz, rd, data)
    from scipy.optimize import minimize
    for fz in R:
        oy = np.concatenate([R[g]["_y"] for g in R if g != fz]); op = np.concatenate([R[g]["_p"] for g in R if g != fz])
        f = lambda ab: lb(oy, ab[0] + (ab[1] - ab[0]) * op).mean()
        a_, b_ = minimize(f, [0.05, 0.8], method="Nelder-Mead").x
        v = R[fz]; R[fz]["shrink_lofo"] = dict(a=float(a_), b=float(b_), a8_building=float(lb(v["_y"], a_ + (b_ - a_) * v["_p"]).mean() / v["_bits0"]))
    for v in R.values():
        for k in ("_y", "_p", "_bits0"):
            v.pop(k)
    json.dump(R, open(stem + ".json", "w"), indent=1, default=float)
    open(stem + ".md", "w").write(md(R)); print(md(R))
