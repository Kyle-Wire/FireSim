"""Sandbox LF-S1 and IG-S1 of gridzip-lab PROTOCOL-FIRE A47 (answers fixed there before this ran, 5 Dec 2026).
LF1: green live-fuel mask in landscape.fields. IG1: ignition drawn over burnable cells within r_ig.
python sandbox/lf_ig.py [lf|ig ...] ; writes sandbox/results_lf_ig.json
"""
import os, sys, json, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from firesim.landscape import fields
from firesim.levelset import arrival
from firesim.embers import Spot

D1L1 = (0.03, 0.04, 0.05, 0.30, 0.60); GR2, SH5, TL3, TOWN = 102, 145, 183, 91; cell = 10.0
here = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(here, "results_lf_ig.json")


def lf_scene():
    ny, nx = 400, 800
    fuel = np.full((ny, nx), GR2); strip = np.zeros((ny, nx), bool); strip[180:220, :] = True
    rng = np.random.default_rng(0); sh = strip & (rng.random((ny, nx)) < 0.30); fuel[sh] = SH5
    return fuel, strip


def lf_run(seed, green_on, all_off=False, U=12.0, hours=6, lf1b=None):
    fuel, strip = lf_scene(); wto = np.radians(20.0)
    green = None if not green_on else (np.zeros_like(strip) if all_off else ~strip)
    F = fields(fuel, D1L1, U, wto, 0.0, 0.0, green=green)
    sp = Spot(cell, F["fli"], U, wto, F["rate"] > 0, seed=seed, **({} if lf1b is None else dict(green=green, p_ign_green=lf1b)))
    arr, _ = arrival(F["rate"], F["heading"], F["lb"], cell, [(200, 100, 0.0, 15.0)], hours * 60.0, spot=sp)
    b = np.isfinite(arr)
    return arr, dict(strip_km2=float(b[strip].sum() * cell * cell / 1e6), outside_km2=float(b[~strip].sum() * cell * cell / 1e6),
                     head_5km_min=float(np.nanmin(np.where(np.isfinite(arr[180:220, 600]), arr[180:220, 600], np.nan))) if b[180:220, 600].any() else None)


def lf():
    on, off, same = [], [], []
    for s in range(8):
        t = time.time(); a_off, r_off = lf_run(s, False); _, r_on = lf_run(s, True); a_zero, _ = lf_run(s, True, all_off=True)
        on.append(r_on); off.append(r_off); same.append(bool(np.array_equal(np.nan_to_num(a_off, posinf=-1), np.nan_to_num(a_zero, posinf=-1))))
        print("LF seed", s, r_off, r_on, same[-1], round(time.time() - t), "s", flush=True)
    ratio_on = [r["outside_km2"] / max(r["strip_km2"], 1e-9) for r in on]; ratio_off = [r["outside_km2"] / max(r["strip_km2"], 1e-9) for r in off]
    h_on = np.median([r["head_5km_min"] if r["head_5km_min"] is not None else np.inf for r in on])
    h_off = np.median([r["head_5km_min"] if r["head_5km_min"] is not None else np.inf for r in off])
    p1 = sum(x <= 0.25 for x in ratio_on) >= 7; p2 = bool(np.isfinite(h_on) and np.isfinite(h_off) and abs(h_on / h_off - 1) <= 0.10); p3 = all(same)
    return dict(on=on, off=off, ratio_on=ratio_on, ratio_off=ratio_off, head_on_med_min=h_on, head_off_med_min=h_off,
                rule1=p1, rule2=p2, rule3=p3, pass_=p1 and p2 and p3)


def lf1b(p_green):
    """A51: LF-S1 with LF1 + LF1b (embers light green cells with chance p_green)."""
    on, off, same = [], [], []
    for s in range(8):
        a_off, r_off = lf_run(s, False); _, r_on = lf_run(s, True, lf1b=p_green); a_zero, _ = lf_run(s, True, all_off=True, lf1b=p_green)
        on.append(r_on); off.append(r_off); same.append(bool(np.array_equal(np.nan_to_num(a_off, posinf=-1), np.nan_to_num(a_zero, posinf=-1))))
        print("LF1b", p_green, "seed", s, r_on, same[-1], flush=True)
    ratio_on = [r["outside_km2"] / max(r["strip_km2"], 1e-9) for r in on]
    h_on = np.median([r["head_5km_min"] if r["head_5km_min"] is not None else np.inf for r in on])
    h_off = np.median([r["head_5km_min"] if r["head_5km_min"] is not None else np.inf for r in off])
    p1 = sum(x <= 0.25 for x in ratio_on) >= 7; p2 = bool(np.isfinite(h_on) and np.isfinite(h_off) and abs(h_on / h_off - 1) <= 0.10); p3 = all(same)
    return dict(p_ign_green=p_green, on=on, ratio_on=ratio_on, head_on_med_min=h_on, head_off_med_min=h_off,
                rule1=p1, rule2=p2, rule3=p3, pass_=p1 and p2 and p3)


def lf2_run(seed, field_curing, strip_curing=90.0, U=12.0, hours=6):
    """A52 F2: C1 curing map + LF1b (embers do not light cells with curing < 20 %)."""
    fuel, strip = lf_scene(); wto = np.radians(20.0)
    cur = np.where(strip, strip_curing, field_curing).astype(float)
    F = fields(fuel, D1L1, U, wto, 0.0, 0.0, curing=cur)
    sp = Spot(cell, F["fli"], U, wto, F["rate"] > 0, seed=seed, green=cur < 20.0, p_ign_green=0.0)
    arr, _ = arrival(F["rate"], F["heading"], F["lb"], cell, [(200, 100, 0.0, 15.0)], hours * 60.0, spot=sp)
    b = np.isfinite(arr)
    return arr, dict(strip_km2=float(b[strip].sum() * cell * cell / 1e6), outside_km2=float(b[~strip].sum() * cell * cell / 1e6),
                     head_5km_min=float(np.nanmin(np.where(np.isfinite(arr[180:220, 600]), arr[180:220, 600], np.nan))) if b[180:220, 600].any() else None)


def lf2():
    """Sandbox LF-S2 (FireSim sandbox/CASES.md cycle 1, A52 F2, amended f7bcff8). C1-off runs are A47's LF-S1 'off' runs
    (same seeds, same M5 code path; seed 0 re-run here and checked equal). Side readings (not gating): fields 30 % and
    60 % at seeds 0-3, the 100 % map at seed 0."""
    prev = json.load(open(OUT))["LF-S1"]["off"]
    res = {"fields_10": [], "fields_30": [], "fields_60": []}
    _, r0 = lf_run(0, False); same = r0 == prev[0]
    a100, r100 = lf2_run(0, 100.0, strip_curing=100.0); a_m5, _ = lf_run(0, False)
    d100 = dict(r100, cells_differ=int((np.nan_to_num(a100, posinf=-1) != np.nan_to_num(a_m5, posinf=-1)).sum()))
    for s in range(8):
        res["fields_10"].append(lf2_run(s, 10.0)[1])
        if s < 4:
            res["fields_30"].append(lf2_run(s, 30.0)[1]); res["fields_60"].append(lf2_run(s, 60.0)[1])
        print("LF-S2 seed", s, {k: v[-1] for k, v in res.items() if v}, flush=True)
    ratio = lambda rows: [r["outside_km2"] / max(r["strip_km2"], 1e-9) for r in rows]
    hmed = lambda rows: float(np.median([r["head_5km_min"] if r["head_5km_min"] is not None else np.inf for r in rows]))
    r10 = ratio(res["fields_10"])
    p1 = sum(x <= 0.25 for x in r10) >= 7; h_on, h_off = hmed(res["fields_10"]), hmed(prev)
    p2 = bool(np.isfinite(h_on) and np.isfinite(h_off) and abs(h_on / h_off - 1) <= 0.10); p3 = bool(same)
    return dict(runs=res, ratio_fields10=r10, ratio_fields30=ratio(res["fields_30"]), ratio_fields60=ratio(res["fields_60"]),
                ratio_off=ratio(prev), head_on_med_min=h_on, head_off_med_min=h_off, map100_vs_m5_seed0=d100,
                rule1=p1, rule2=p2, rule3=p3, pass_=p1 and p2 and p3)


def ig_scene(continuous=False):
    n = 200; fuel = np.full((n, n), GR2 if continuous else TOWN)
    if not continuous:
        fuel[:, 120:] = GR2; fuel[:80, :80] = GR2
    fuel[100, 100:102] = TL3
    return fuel


def ig_run(seed, r_ig, continuous=False, U=10.0, hours=3):
    fuel = ig_scene(continuous); F = fields(fuel, D1L1, U, 0.0, 0.0, 0.0); burn = F["rate"] > 0
    r0, c0 = 100, 100
    if r_ig > 0:
        rr, cc = np.nonzero(burn); d = np.hypot((rr - r0) * cell, (cc - c0) * cell); k = np.nonzero(d <= r_ig)[0]
        j = np.random.default_rng(10_000 + seed).choice(k); r0, c0 = int(rr[j]), int(cc[j])
    sp = Spot(cell, F["fli"], U, 0.0, burn, seed=seed)
    arr, _ = arrival(F["rate"], F["heading"], F["lb"], cell, [(r0, c0, 0.0, 15.0)], hours * 60.0, spot=sp)
    return float(np.isfinite(arr).sum() * cell * cell / 1e4)          # ha


def ig():
    res = {}
    for key, r, cont in (("r0", 0, False), ("r250", 250, False), ("cont_r0", 0, True), ("cont_r250", 250, True)):
        t = time.time(); res[key] = [ig_run(s, r, cont) for s in range(32)]; print("IG", key, round(time.time() - t), "s", flush=True)
    surv = lambda a: float(np.mean(np.array(a) > 5.0))
    s0, s250 = surv(res["r0"]), surv(res["r250"]); m0, m250 = np.median(res["cont_r0"]), np.median(res["cont_r250"])
    return dict(area_ha=res, survival_r0=s0, survival_r250=s250, cont_median_r0_ha=m0, cont_median_r250_ha=m250,
                rule1=0.10 <= s0 <= 0.60, rule2=s250 >= 0.90, rule3=bool(abs(m250 / m0 - 1) <= 0.05), pass_=None)


if __name__ == "__main__":
    which = sys.argv[1:] or ["ig", "lf"]; out = json.load(open(OUT)) if os.path.exists(OUT) else {}
    for w in which:
        key = {"ig": "IG-S1", "lf": "LF-S1", "lf1b": "LF-S1 A51 LF1b p0", "lf1b01": "LF-S1 A51 LF1b p0.1 (not gating)", "lf2": "LF-S2 A52 F2"}[w]
        out[key] = r = {"ig": ig, "lf": lf, "lf1b": lambda: lf1b(0.0), "lf1b01": lambda: lf1b(0.1), "lf2": lf2}[w]()
        if w == "ig": r["pass_"] = r["rule1"] and r["rule2"] and r["rule3"]
        json.dump(out, open(OUT, "w"), indent=1, default=float)
        print(w, json.dumps({k: v for k, v in r.items() if k not in ("on", "off", "area_ha")}, default=float), flush=True)
