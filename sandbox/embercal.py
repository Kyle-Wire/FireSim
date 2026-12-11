"""Sandbox EC-S1 planted recovery of ember settings (sandbox/CASES.md, rules fixed before coding)."""
import os, sys, json, time
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(here)); sys.path.insert(0, "/home/user/gridzip-lab")
import numpy as np
from firesim.levelset import arrival
from firesim.landscape import fields
from firesim.embers import Spot
from firesim.structures import Structures
from firesim import synth
from physlib import bo_loop as B

cell = 10.0; T = 150.0; wind = 10.0
g = synth.on_grid(synth.landscape(4), cell); n = g["n"]; fuel = g["fuel"].copy()
yy, xx = np.mgrid[:n, :n]; fuel[:, :60][fuel[:, :60] == 91] = 102
town = (xx * cell > 2300) & (xx * cell < 3200) & (yy * cell > 1500) & (yy * cell < 2500); fuel[town] = 91
rng = np.random.default_rng(0)
hx, hy = np.meshgrid(np.arange(2320, 3190, 28.0), np.arange(1520, 2490, 36.0)); hx = hx.ravel() + rng.uniform(-4, 4, hx.size); hy = hy.ravel() + rng.uniform(-4, 4, hy.size)
area = rng.uniform(110, 220, hx.size)
F = fields(fuel, (.04, .05, .07, .40, .70), wind, 0.0, g["tan"], g["upslope"], g["cc"], g["ch"], g["cbh"], g["cbd"])
ign = [(r, 3, 0, 0) for r in range(150, 250)]
TRUTH = dict(gen=6e-5, sig_theta=0.35, p_ign=0.15, brands=8.0); PRI = dict(gen=2e-5, sig_theta=0.2, p_ign=0.3, brands=20.0)


def sim(x, seeds):
    L = []; Bn = []
    for s in seeds:
        st = Structures(hx, hy, area, cell, seed=s, brands=x["brands"])
        sp = Spot(cell, F["fli"], wind, 0.0, F["rate"] > 0, seed=s, structures=st, gen=x["gen"], sig_theta=x["sig_theta"], p_ign=x["p_ign"])
        a, _ = arrival(F["rate"], F["heading"], F["lb"], cell, ign, T, spot=sp)
        L.append(np.isfinite(st.t_ign)); Bn.append(np.isfinite(a))
    return np.mean(L, 0), np.mean(Bn, 0)


t0 = time.time(); lt, bt = sim(TRUTH, range(100, 108)); btm = bt >= 0.5


def score(x):
    lp, bp = sim(x, range(4)); p = np.clip(lp, 0.02, 0.98)
    bits = float(-np.mean(lt * np.log2(p) + (1 - lt) * np.log2(1 - p)))
    m = bp >= 0.5; jac = (m & btm).sum() / max((m | btm).sum(), 1)
    return bits + (1 - jac)


names = ["gen", "sig_theta", "p_ign", "brands"]; bounds = [[5e-6, 2e-4], [0.05, 0.6], [0.05, 0.6], [2, 60]]; logs = [True, False, False, True]
def to_x(v): return dict(zip(names, v))
s_truth, s_pri = score(TRUTH), score(PRI); print("truth", s_truth, "priors", s_pri, round(time.time() - t0), flush=True)
tried = []; U = []; Y = []; rngb = np.random.default_rng(0)
def unit_to(u):
    v = []
    for (lo, hi), lg, z in zip(bounds, logs, u):
        v.append(float(np.exp(np.log(lo) + z * (np.log(hi) - np.log(lo)))) if lg else float(lo + z * (hi - lo)))
    return v
for k in range(24):
    u = B.suggest(U, Y, 4, rngb); nxt = unit_to(u)
    sc = score(to_x(nxt)); U.append(np.asarray(u, float)); Y.append(sc); tried.append(dict(x=nxt, score=sc))
    print(k, [round(v, 6) for v in nxt], round(sc, 4), round(time.time() - t0), flush=True)
best = min(tried, key=lambda r: r["score"]); bx = to_x(best["x"])
r1 = s_pri - s_truth >= 0.03; r2 = best["score"] <= s_truth + 0.02
r3 = 1 / 1.6 <= (bx["gen"] * bx["p_ign"]) / (TRUTH["gen"] * TRUTH["p_ign"]) <= 1.6; r4 = abs(bx["sig_theta"] - 0.35) <= 0.12
out = dict(score_truth=s_truth, score_priors=s_pri, best=best, tried=tried,
           rule1=bool(r1), rule2=bool(r2), rule3=bool(r3), rule4=bool(r4), pass_=bool(r1 and r2 and r3 and r4), seconds=round(time.time() - t0))
json.dump(out, open(os.path.join(here, "results_embercal.json"), "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "tried"}, indent=1))
