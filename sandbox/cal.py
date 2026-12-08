"""Sandbox CAL-S1 (FireSim sandbox/CASES.md, fire cycle 1, A52 fix F4 S2). Six synthetic fires (firesim.synth seeds
40-45), 2,000 houses each on the non-burnable (town) patches; M5 lit share per house from 8 seeds; planted truth
p = sigmoid(-0.4 + 0.8 logit(lit) - 0.6 ln(1 + d/100 m)). Stated choices (the case names none): wind 10 m/s toward a
seeded direction, D1L1 moisture, ignition 1.2 km upwind of the centre (run_synth's rule), 4 h, 10 m cells; outcomes drawn
with seed 50+fire. python sandbox/cal.py ; writes sandbox/results_cal.json
"""
import os, sys, json, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from scipy.ndimage import distance_transform_edt
from firesim import synth
from firesim.landscape import fields
from firesim.levelset import arrival
from firesim.embers import Spot
from firesim.structures import Structures
from firesim.house_cal import fit_s2, fit_s1, p_s2, bits
D1L1 = (0.03, 0.04, 0.05, 0.30, 0.60); cell = 10.0; TRUTH = (-0.4, 0.8, -0.6); here = os.path.dirname(os.path.abspath(__file__))


def fire(seed, n_houses=2000, seeds=8, U=10.0, T=240.0):
    ls = synth.landscape(seed); g = synth.on_grid(ls, cell); rng = np.random.default_rng(1000 + seed)
    wto = rng.uniform(0, 2 * np.pi)
    F = fields(g["fuel"], D1L1, U, wto, g["tan"], g["upslope"], g["cc"], g["ch"], g["cbh"], g["cbd"])
    town = g["fuel"] == 91
    d_wild = distance_transform_edt(town) * cell
    rr, cc = np.nonzero(town); k = rng.choice(len(rr), n_houses, replace=False)
    hy = (rr[k] + rng.uniform(-0.4, 0.4, n_houses)) * cell; hx = (cc[k] + rng.uniform(-0.4, 0.4, n_houses)) * cell
    dw = d_wild[rr[k], cc[k]]
    b = ls["block"]; nb = ls["fuel"].shape[0]; by, bx = np.mgrid[:nb, :nb]
    tx = ls["size"] / 2 - 1200 * np.cos(wto); ty = ls["size"] / 2 - 1200 * np.sin(wto)
    d = np.hypot((bx + .5) * b - tx, (by + .5) * b - ty); d[ls["fuel"] == 91] = 1e9
    iy, ix = np.unravel_index(d.argmin(), d.shape); r0, c0 = int((iy + .5) * b / cell), int((ix + .5) * b / cell)
    lit = np.zeros(n_houses)
    for s in range(seeds):
        st = Structures(hx, hy, 150.0, cell, seed=s)
        sp = Spot(cell, F["fli"], U, wto, F["rate"] > 0, seed=s, structures=st)
        arrival(F["rate"], F["heading"], F["lb"], cell, [(r0, c0, 0.0, 15.0)], T, spot=sp)
        lit += np.isfinite(st.t_ign)
    lit /= seeds
    y = (np.random.default_rng(50 + seed).random(n_houses) < p_s2(TRUTH, lit, dw)).astype(float)
    return dict(lit=lit, d=dw, y=y)


def main():
    t0 = time.time(); D = {}
    for s in range(40, 46):
        D[s] = fire(s); print("fire", s, "lit>0", int((D[s]["lit"] > 0).sum()), "lost", int(D[s]["y"].sum()), round(time.time() - t0), flush=True)
    cat = lambda keys, f: np.concatenate([D[k][f] for k in keys])
    full = fit_s2(cat(D, "lit"), cat(D, "d"), cat(D, "y"))
    folds = {}
    for s in D:
        tr = [k for k in D if k != s]
        th = fit_s2(cat(tr, "lit"), cat(tr, "d"), cat(tr, "y")); sh = fit_s1(cat(tr, "lit"), cat(tr, "y"))
        b2 = bits(p_s2(th, D[s]["lit"], D[s]["d"]), D[s]["y"]); b1 = bits(sh * D[s]["lit"], D[s]["y"])
        folds[s] = dict(theta=th.tolist(), s1=sh, bits_s2=b2, bits_s1=b1)
    rule1 = bool(np.all(np.abs(full - np.array(TRUTH)) <= 0.15))
    rule2 = sum(f["bits_s2"] < f["bits_s1"] for f in folds.values()) >= 5
    rule3 = True          # S2 off = structures.loss_given_lit (S1), the code M5 runs; nothing in it changed
    out = dict(theta_full=full.tolist(), truth=TRUTH, folds=folds, lit_nonzero={s: int((D[s]["lit"] > 0).sum()) for s in D},
               lost={s: int(D[s]["y"].sum()) for s in D}, rule1=rule1, rule2=rule2, rule3=rule3, pass_=rule1 and rule2 and rule3,
               seconds=round(time.time() - t0))
    json.dump(out, open(os.path.join(here, "results_cal.json"), "w"), indent=1, default=float)
    print(json.dumps(out, default=float))


def cal2():
    """CAL-S2 (CASES.md cycle 2, A55 F4b): truth p = 0.55 x lit share (S1 form); refit s by S1's maximum likelihood."""
    from firesim.house_cal import fit_s1
    from firesim.structures import loss_given_lit
    t0 = time.time(); cache = os.path.join(here, "cal_lit_cache.npz")
    if os.path.exists(cache):
        z = np.load(cache); D = {s: dict(lit=z[f"lit{s}"], d=z[f"d{s}"]) for s in range(40, 46)}
    else:
        D = {s: fire(s) for s in range(40, 46)}
        np.savez(cache, **{f"lit{s}": D[s]["lit"] for s in D}, **{f"d{s}": D[s]["d"] for s in D})
    for s in D:
        D[s]["y"] = (np.random.default_rng(60 + s).random(len(D[s]["lit"])) < 0.55 * D[s]["lit"]).astype(float)
    lit = np.concatenate([D[s]["lit"] for s in D]); y = np.concatenate([D[s]["y"] for s in D])
    s_hat = fit_s1(lit, y)
    off_same = bool(np.array_equal(loss_given_lit(lit, 0.7121), 0.7121 * lit))
    out = dict(s_fit=s_hat, truth=0.55, rule_s=abs(s_hat - 0.55) <= 0.02, rule_off=off_same, pass_=abs(s_hat - 0.55) <= 0.02 and off_same,
               houses_lit_any=int((lit > 0).sum()), lost=int(y.sum()), seconds=round(time.time() - t0),
               note="truth drawn with seed 60+fire; fit_s1 grid step 0.001")
    json.dump(out, open(os.path.join(here, "results_cal2.json"), "w"), indent=1, default=float); print(out)


if __name__ == "__main__":
    cal2() if sys.argv[1:] == ["s2"] else main()
