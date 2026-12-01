"""N1 house-step sandbox, cases H7, H8, H4b of sandbox/CASES.md (fixed before N1 ran; gridzip-lab PROTOCOL-FIRE A41).

Provenance: written fresh for FireSim. python sandbox/houses_n1.py <out_dir>; writes sandbox/results_houses_n1.json and
<out_dir>/28_n1_sandbox.png.
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from scipy.spatial import cKDTree
from firesim.structures import Structures, PRIORS, NEIGHBOUR

out = sys.argv[1] if len(sys.argv) > 1 else "."
E0 = np.zeros(0, int); F0 = np.zeros(0)
AREA = 150.0; RAD = np.sqrt(AREA / np.pi); NP = 4000
D = [2, 4, 6, 8, 10, 12, 15, 20, 30, 40]
res = {}


def pair_share(d, u, side):
    """side +1: second house downwind (+x, wind to +x); -1: upwind."""
    x = np.repeat(np.arange(NP) * 500.0, 2); x[1::2] += side * (2 * RAD + d); y = np.zeros(2 * NP)
    st = Structures(x, y, AREA, 10.0, seed=3, lit=[(2 * i, 0.0) for i in range(NP)], kernel="nist", u_nb=u, to_nb=0.0)
    st.step(0.0, 1440.0, E0, E0, F0)
    return float(np.isfinite(st.t_ign[1::2]).mean())


def expect(d, u, side):
    dr = PRIORS["d_r"] * (1 + max(u - PRIORS["u0"], 0) / PRIORS["u0"]) if side > 0 else PRIORS["d_r"]
    return PRIORS["p0"] * np.exp(-(d / dr) ** PRIORS["n_exp"]) if d <= 3 * dr else 0.0


rows = []
for u, side in ((0, 1), (4, 1), (10, 1), (10, -1)):
    for d in D:
        s = pair_share(d, u, side); p = expect(d, u, side); se = max(np.sqrt(p * (1 - p) / NP), 1e-12)
        rows.append(dict(u=u, side=side, d=d, share=s, expected=p, z=(s - p) / se if p > 0 else (0.0 if s == 0 else 99.0)))
code = all(abs(r["z"]) <= 3 for r in rows)
g = lambda u, side, d: [r["share"] for r in rows if r["u"] == u and r["side"] == side and r["d"] == d][0]
calm = [r for r in rows if r["u"] <= 4 and r["side"] > 0]
research = (min(r["share"] for r in calm if r["d"] <= 6) >= 0.8 and max(r["share"] for r in calm if r["d"] >= 15) <= 0.05
            and g(10, 1, 15) > g(4, 1, 15) and all(abs(g(10, -1, d) - g(0, 1, d)) <= 3 * np.sqrt(0.25 / NP) for d in D))
res["H7"] = dict(rows=rows, code_pass=code, research_pass=research)

# H4b blocks
h4 = {}
for s in (5, 10, 20, 40):
    pitch = 2 * RAD + s
    gx, gy = np.meshgrid(np.arange(15) * pitch, np.arange(15) * pitch); x, y = gx.ravel(), gy.ravel()
    sh = []
    for seed in range(200):
        st = Structures(x, y, AREA, 10.0, seed=seed, lit=[(112, 0.0)], kernel="nist"); st.step(0.0, 1440.0, E0, E0, F0)
        sh.append(np.isfinite(st.t_ign).mean())
    h4[s] = dict(mean=float(np.mean(sh)), beyond_first=float(np.mean(sh) - 1 / 225))
res["H4b"] = dict(blocks=h4, pass_=h4[5]["mean"] >= 0.9 and h4[20]["beyond_first"] <= 0.05 and h4[40]["beyond_first"] <= 0.01)


# H8 town fire, same scene and seeds as H5
def nbr_signal(x, y, t):
    tr = cKDTree(np.c_[x, y]); lit = np.isfinite(t); sig = np.zeros(len(x))
    for i, nb in enumerate(tr.query_ball_point(np.c_[x, y], 30 + 2 * RAD)):
        nb = [j for j in nb if j != i]
        if nb:
            tj = t[nb]; sig[i] = np.mean(tj < t[i]) if lit[i] else np.mean(np.isfinite(tj))
    return sig, lit


from firesim.levelset import arrival
from firesim.landscape import fields
from firesim.embers import Spot
cell = 10.0; nx, ny = 140, 80
fuel = np.full((ny, nx), 102); pitch = 2 * RAD + 10
gx, gy = np.meshgrid(450 + np.arange(15) * pitch, 250 + np.arange(13) * pitch); hx, hy = gx.ravel(), gy.ravel()
yy, xx = np.mgrid[:ny, :nx]; fuel[(xx * cell > 430) & (xx * cell < hx.max() + 40)] = 91
F = fields(fuel, (.04, .05, .07, .40, .70), 8.0, 0.0, 0.0, 0.0)
ign = [(r, 2, 0, 0) for r in range(5, ny - 5)]
h8 = {}
for k in ("exp", "nist"):
    cors, lost, nshare = [], [], []
    for seed in range(100):
        st = Structures(hx, hy, AREA, cell, seed=seed, kernel=k)
        sp = Spot(cell, F["fli"], 8.0, 0.0, F["rate"] > 0, seed=seed, structures=st)
        arrival(F["rate"], F["heading"], F["lb"], cell, ign, 180.0, spot=sp)
        sig, lit = nbr_signal(hx, hy, st.t_ign); lost.append(lit.mean())
        nshare.append(float((st.cause[lit] == NEIGHBOUR).mean()) if lit.any() else 0.0)
        if 0 < lit.sum() < len(lit):
            cors.append(float(np.corrcoef(sig, lit)[0, 1]))
    h8[k] = dict(median_r=float(np.median(cors)) if cors else None, mean_lost=float(np.mean(lost)), neighbour_share=float(np.mean(nshare)))
res["H8"] = dict(**h8, predicted_ge_0p3=h8["nist"]["median_r"] is not None and h8["nist"]["median_r"] >= 0.3)

json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results_houses_n1.json"), "w"), indent=1, default=float)
print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "rows"} for k, v in res.items()}, indent=1, default=float))
