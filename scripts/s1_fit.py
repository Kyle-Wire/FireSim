"""Protocol A35 setting S1 (house survival given arrival), fitted on saved M4 runs; scoring only, no fire run.

python scripts/s1_fit.py <compressor result json> <out_stem> <fire>=<house table.npz> [...]

S1: a house the model lights in a seed is lost with probability q = sigma(a + sum b_k z_k), z_k the terms the compressor
named that transfer in at least 3 of 4 leave-one-out folds (gridzip-lab results/physics/fire_a35.json, "rules"), each
standardised by the fitting fires' houses; with no such term q = s, one survival share (1 - s survive). A35 writes
P(loss | reached) = s * g(terms) with g logistic: here s * g is written as one logistic, sigma(a) being the share at the
terms' fitting mean (s and an intercept in g are the same parameter). The house's loss probability is p * q, p = the
share of seeds that lit it (the house layer's priors untouched). Fitted by maximum likelihood (bits, p * q clipped to
0.005 / 0.995 as in A8) with each fire's houses weighted equally (each fire's mean bits). Scores: each fire with the
values fitted on the other three (leave one fire out): A8 house part (bits / own-rate bits), AUC, Brier; beside M4
(q = 1) and the constant-rate reference (house part 1, AUC 0.5). Then the fit on all four fires.
"""
import json, os, sys
import numpy as np
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seed_spread import auc  # noqa: E402

TRANSFORM = {"building_density": ("bld100", lambda d: d["bld100"]), "house_canopy": ("cc30", lambda d: d["cc30"]),
             "house_flame": ("lnflame", lambda d: np.log(np.maximum(np.nan_to_num(d["flame"], nan=0.0), 0.1))),
             "house_embers": ("lnember", lambda d: np.log1p(np.nan_to_num(d["embers"], nan=0.0))),
             "wildland_edge": ("lnwild", lambda d: np.log(30.0 + d["wild_d"]))}


def lb(y, P):
    P = np.clip(P, 0.005, 0.995)
    return -(y * np.log2(P) + (1 - y) * np.log2(1 - P))


def load(path, terms):
    d = np.load(path, allow_pickle=False)
    X = np.column_stack([TRANSFORM[t][1](d) for t in terms]) if terms else np.zeros((len(d["label"]), 0))
    y = d["label"].astype(float); rate = y.mean()
    return dict(y=y, p=d["p"].astype(float), X=X, bits0=float(lb(y, np.full(len(y), rate)).mean()), rate=float(rate))


def q_of(th, F, mu, sd):
    z = (F["X"] - mu) / sd if F["X"].shape[1] else F["X"]
    return 1.0 / (1.0 + np.exp(-(th[0] + z @ th[1:])))


def fit(train):
    k = train[0]["X"].shape[1]
    R = [F["p"] > 0 for F in train]
    allX = np.concatenate([F["X"][r] for F, r in zip(train, R)]) if k else np.zeros((1, 0))
    mu = allX.mean(0) if k else np.zeros(0); sd = (allX.std(0) + 1e-12) if k else np.ones(0)
    f = lambda th: sum(lb(F["y"], F["p"] * q_of(th, F, mu, sd)).mean() for F in train) / len(train)
    best = min((minimize(f, np.r_[a0, np.zeros(k)], method="Nelder-Mead" if k == 0 else "BFGS") for a0 in (-1.0, 0.0, 1.0)), key=lambda r: r.fun)
    return best.x, mu, sd


def score(F, P):
    return dict(house_part=float(lb(F["y"], P).mean() / F["bits0"]), auc=auc(P, F["y"]), brier=float(((P - F["y"]) ** 2).mean()),
                lit_expected=float(P.sum()))


if __name__ == "__main__":
    comp, stem = json.load(open(sys.argv[1])), sys.argv[2]
    fires = dict(a.split("=", 1) for a in sys.argv[3:])
    terms = [t for t, r in comp.get("rules", {}).items() if r.get("named") and r.get("transfers_3_of_4")]
    terms = [t for t in terms if t in TRANSFORM]
    D = {fz: load(p, terms) for fz, p in fires.items()}
    out = dict(protocol="gridzip-lab PROTOCOL-FIRE A35", setting="S1", terms=terms, compressor=sys.argv[1], form="q = sigma(a + b . z)" if terms else "q = s", fires={})
    for fz, F in D.items():
        th, mu, sd = fit([D[g] for g in D if g != fz]); q = q_of(th, F, mu, sd)
        m4 = score(F, F["p"]); s1 = score(F, F["p"] * q)
        const = dict(house_part=1.0, auc=0.5, brier=float(((F["rate"] - F["y"]) ** 2).mean()), lit_expected=float(F["rate"] * len(F["y"])))
        out["fires"][fz] = dict(n=int(len(F["y"])), lost=int(F["y"].sum()), lofo_fit=dict(a=float(th[0]), b=[float(v) for v in th[1:]], s_at_mean=float(1 / (1 + np.exp(-th[0])))),
                                M4=m4, S1_lofo=s1, constant_rate=const)
    th, mu, sd = fit(list(D.values()))
    out["all_four_fit"] = dict(a=float(th[0]), b=[float(v) for v in th[1:]], s_at_mean=float(1 / (1 + np.exp(-th[0]))),
                               z_mean=[float(v) for v in mu], z_sd=[float(v) for v in sd],
                               in_sample={fz: score(F, F["p"] * q_of(th, F, mu, sd)) for fz, F in D.items()})
    json.dump(out, open(stem + ".json", "w"), indent=1)
    f3 = lambda v: "-" if v is None else f"{v:.3f}"
    L = ["# A35: S1 (house survival given arrival), leave one fire out", "",
         f"S1 form: {out['form']}; terms: {', '.join(terms) if terms else 'none (no term named and transferring in 3 of 4 folds): one share s lost once lit (1 - s survive)'}.",
         "Each fire scored with the values fitted on the other three. House part = A8 building part (lower is better; 1 = constant rate).", "",
         "| Fire | house part M4 | house part S1 | AUC M4 | AUC S1 | Brier M4 | Brier S1 | Brier const | lit M4 | lit S1 | lost | s, loss once lit (fit on others) |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for fz, v in out["fires"].items():
        m, s, c = v["M4"], v["S1_lofo"], v["constant_rate"]
        L.append(f"| {fz} | {f3(m['house_part'])} | {f3(s['house_part'])} | {f3(m['auc'])} | {f3(s['auc'])} | {f3(m['brier'])} | {f3(s['brier'])} | {f3(c['brier'])} | "
                 f"{m['lit_expected']:.0f} | {s['lit_expected']:.0f} | {v['lost']} | {v['lofo_fit']['s_at_mean']:.3f} |")
    A = out["all_four_fit"]
    L += ["", f"All-four-fire fit: a = {A['a']:.4f} (s at the terms' mean = {A['s_at_mean']:.4f})" + (f", b = {[round(x, 4) for x in A['b']]} on z of {terms}" if terms else ""), "",
          "| Fire (in sample, all-four fit) | house part | AUC | Brier |", "|---|---|---|---|"]
    for fz, s in A["in_sample"].items():
        L.append(f"| {fz} | {f3(s['house_part'])} | {f3(s['auc'])} | {f3(s['brier'])} |")
    open(stem + ".md", "w").write("\n".join(L) + "\n"); print("\n".join(L))
