"""A52 section 3 stage 2: regression with M6 switches all off (must equal stored M5 answers) and all on.
Off checks: A44 U5 house counts (8 seeds), TG-S1 M5 runs at 10 m (8 seeds, results_tg.json), LF-S1 off seed 0.
On runs (reported): TG-S1 10 and 20 m blocks with TG1 + CR1 (no canopy in the scene, so CR1 must be inert: checked);
CR-S1 ring (a) with TG1 + CR1, 4 seeds. F2 has no houses or curing in these scenes; F4 acts at scoring only.
python sandbox/regress_m6.py ; writes sandbox/results_regress_m6.json
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import tg, cr, lf_ig
from firesim.landscape import fields
from firesim.levelset import arrival
from firesim.embers import Spot
from firesim.structures import Structures
here = os.path.dirname(os.path.abspath(__file__)); out = {}
# OFF
src = open(os.path.join(here, "town_u1b.py")).read().split("\nhere = ")[0]
ns = {"__file__": os.path.join(here, "town_u1b.py")}; exec(compile(src, "u1b", "exec"), ns)
ref = json.load(open(os.path.join(here, "results_town_u1b.json")))["U5"]["runs"]
u5 = [ns["u5_run"](s)["lost"] for s in range(len(ref))]; out["off_u5"] = dict(got=u5, ok=u5 == [r["lost"] for r in ref])
tgref = json.load(open(tg.OUT))["runs"]["m5_10"]
t10 = [tg.run(10, s, tg=False)[0]["lost"] for s in range(8)]; out["off_tg_m5_10"] = dict(got=t10, ok=t10 == [r["lost"] for r in tgref])
_, r0 = lf_ig.lf_run(0, False); out["off_lf_s1_seed0"] = dict(ok=r0 == json.load(open(lf_ig.OUT))["LF-S1"]["off"][0])
print(out, flush=True)
# ON
def tg_on(spacing, seed):
    fuel, hx, hy, xs = tg.scene(spacing, 0.30); F = fields(fuel, tg.D1L1, 15.0, 0.0, 0.0, 0.0)
    st = Structures(hx, hy, tg.AREA, tg.cell, seed=seed, veg_r=15.0)
    sp = Spot(tg.cell, F["fli"], 15.0, 0.0, F["rate"] > 0, seed=seed, structures=st, cr1=dict(kind=F["kind"], cbd=np.zeros(fuel.shape)))
    arrival(F["rate"], F["heading"], F["lb"], tg.cell, [(r, 1, 0.0, 0.0) for r in range(2, tg.NY - 2)], 240.0, spot=sp)
    return int(np.isfinite(st.t_ign).sum())
tgr = json.load(open(tg.OUT))["runs"]
for sp_m in (10, 20):
    got = [tg_on(sp_m, s) for s in range(4)]
    out[f"on_tg_{sp_m}"] = dict(got=got, tg1_only=[r["lost"] for r in tgr[f"tg_{sp_m}"][:4]], cr1_inert=got == [r["lost"] for r in tgr[f"tg_{sp_m}"][:4]])
    print(out[f"on_tg_{sp_m}"], flush=True)
import firesim.structures as S
orig = S.Structures.__init__
def init_tg1(self, *a, **k):
    k.setdefault("veg_r", 15.0); orig(self, *a, **k)
S.Structures.__init__ = init_tg1
cr_on = [cr.run(s, "tu5")[0] for s in range(4)]; cr_b = [cr.run(s, "gr1")[0] for s in range(4)]
S.Structures.__init__ = orig
ref = json.load(open(os.path.join(here, "results_cr.json")))["lost"]
out["on_cr_tg1_cr1"] = dict(a=cr_on, b=cr_b, ratio_med=float(np.median(np.array(cr_on) / np.maximum(cr_b, 1))), cr1_only_a=ref["a_on"][:4], cr1_only_b=ref["b_on"][:4])
out["off_all_ok"] = out["off_u5"]["ok"] and out["off_tg_m5_10"]["ok"] and out["off_lf_s1_seed0"]["ok"]
json.dump(out, open(os.path.join(here, "results_regress_m6.json"), "w"), indent=1, default=float)
print(json.dumps(out, default=float))
