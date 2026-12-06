"""Sandbox TG-S1 "garden town" of gridzip-lab PROTOCOL-FIRE A49 (answers fixed there before this ran, 6 Dec 2026).
TG1: a lit house lights burnable cells within veg_r of its edge. One spacing block per run.
python sandbox/tg.py [seeds] ; writes sandbox/results_tg.json
"""
import os, sys, json, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from firesim.landscape import fields
from firesim.levelset import arrival
from firesim.embers import Spot
from firesim.structures import Structures, FLAME, EMBER, NEIGHBOUR

D1L1 = (0.03, 0.04, 0.05, 0.30, 0.60); GR1, GR2, TL1, TOWN = 101, 102, 181, 91; cell = 10.0
AREA = 150.0; RAD = np.sqrt(AREA / np.pi); NY, NX, EDGE = 150, 300, 100
here = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(here, "results_tg.json")


def scene(spacing, g):
    fuel = np.full((NY, NX), TOWN); fuel[:, :EDGE] = GR2
    pitch = 2 * RAD + spacing
    xs = np.arange(EDGE * cell + 15 + RAD, NX * cell - RAD, pitch); ys = np.arange(RAD + 5, NY * cell - RAD, pitch)
    gx, gy = np.meshgrid(xs, ys); hx, hy = gx.ravel(), gy.ravel()
    rr, cc = np.mgrid[:NY, :NX]
    under = np.zeros((NY, NX), bool)
    from scipy.spatial import cKDTree
    d, _ = cKDTree(np.c_[hx, hy]).query(np.c_[cc.ravel() * cell, rr.ravel() * cell]); under = (d <= RAD).reshape(NY, NX)
    rng = np.random.default_rng(0); u = rng.random((NY, NX)); half = rng.random((NY, NX)) < 0.5
    town = (cc >= EDGE) & ~under
    gard = town & (u < g)
    fuel[gard & half] = GR1; fuel[gard & ~half] = TL1
    return fuel, hx, hy, xs


def run(spacing, seed, g=0.30, tg=True, embers=True, s=1.0, U=15.0, hours=4):
    fuel, hx, hy, xs = scene(spacing, g)
    F = fields(fuel, D1L1, U, 0.0, 0.0, 0.0)
    kw = dict(veg_r=15.0) if tg else {}
    if not embers: kw["brands"] = 0.0
    st = Structures(hx, hy, AREA, cell, seed=seed, s_ember=s, s_flame=s, **kw)
    sp = Spot(cell, F["fli"], U, 0.0, F["rate"] > 0, seed=seed, structures=st, **({} if embers else dict(gen=0.0)))
    arr, _ = arrival(F["rate"], F["heading"], F["lb"], cell, [(r, 1, 0.0, 0.0) for r in range(2, NY - 2)], hours * 60.0, spot=sp)
    x_in = hx - EDGE * cell; mid = (hy >= 250) & (hy <= 1250); t = st.t_ign
    a = mid & (x_in < 100); b = mid & (x_in >= 900) & (x_in < 1000)
    ta = float(np.median(t[a])); tb_lit = np.isfinite(t[b]).mean()
    if np.isfinite(ta) and tb_lit >= 0.5:
        tb = float(np.median(t[b])); pace = 900.0 / max(tb - ta, 1e-9); bound = False
    else:
        pace = 900.0 / (240.0 - ta) if np.isfinite(ta) and ta < 240 else 0.0; bound = True
    first = np.isclose(hx, xs[0]); lit = np.isfinite(t)
    return dict(houses=int(len(hx)), lost=int(lit.sum()), lost_beyond_first_share=float(lit[~first].mean()),
                pace_m_min=float(pace), pace_is_bound=bound, t_a=ta,
                cause={k: int((st.cause == v).sum()) for k, v in (("flame", FLAME), ("ember", EMBER), ("neighbour", NEIGHBOUR))},
                burned_town_cells=int(np.isfinite(arr[:, EDGE:]).sum()), spots=sp.n_spots), arr, t


def main(n=8):
    R = {}; t0 = time.time()
    for sp_m in (4, 10, 20, 40):
        R[f"tg_{sp_m}"] = [run(sp_m, s)[0] for s in range(n)]
        R[f"m5_{sp_m}"] = [run(sp_m, s, tg=False)[0] for s in range(n)]
        print(sp_m, round(time.time() - t0), "s", flush=True)
    R["tg_40_noembers"] = [run(40, s, embers=False)[0] for s in range(n)]
    R["tg_10_resistant"] = [run(10, s, s=0.1)[0] for s in range(n)]
    same = []
    for s in range(n):
        _, a1, t1 = run(10, s, g=0.0, tg=True); _, a0, t0_ = run(10, s, g=0.0, tg=False)
        same.append(bool(np.array_equal(np.nan_to_num(a1, posinf=-1), np.nan_to_num(a0, posinf=-1)) and np.array_equal(np.nan_to_num(t1, posinf=-1), np.nan_to_num(t0_, posinf=-1))))
    med = lambda k, f: float(np.median([r[f] for r in R[k]]))
    p4, p10 = med("tg_4", "pace_m_min"), med("tg_10", "pace_m_min")
    rule1 = 3 <= p4 <= 30 and 3 <= p10 <= 30
    rule2 = med("tg_40_noembers", "lost_beyond_first_share") <= 0.05
    l_ord, l_res = med("tg_10", "lost"), med("tg_10_resistant", "lost"); rule3 = l_res <= 0.5 * l_ord
    # rule 4b: TG1 off, default args, reproduces A44 U5 house counts
    import importlib.util
    spec = importlib.util.spec_from_file_location("u1b_u5", os.path.join(here, "town_u1b.py"))
    src = open(os.path.join(here, "town_u1b.py")).read().split("\nhere = ")[0]
    ns = {"__file__": os.path.join(here, "town_u1b.py")}; exec(compile(src, "town_u1b_defs", "exec"), ns)
    ref = json.load(open(os.path.join(here, "results_town_u1b.json")))["U5"]["runs"]
    u5 = [ns["u5_run"](s) for s in range(len(ref))]
    rule4b = [r["lost"] for r in u5] == [r["lost"] for r in ref]
    rule4 = all(same) and rule4b
    out = dict(runs=R, pace_med={k: med(k, "pace_m_min") for k in R}, lost_med={k: med(k, "lost") for k in R},
               beyond_first_med={k: med(k, "lost_beyond_first_share") for k in R},
               rule1=rule1, rule2=rule2, rule3=rule3, rule4=rule4, rule4_same=same, rule4_u5=[r["lost"] for r in u5],
               pass_=rule1 and rule2 and rule3 and rule4, seconds=round(time.time() - t0))
    json.dump(out, open(OUT, "w"), indent=1, default=float)
    print(json.dumps({k: v for k, v in out.items() if k != "runs"}, indent=1, default=float))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 8)
