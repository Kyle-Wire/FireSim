"""Sandbox WD-S1 "wind downscaling over terrain" (sandbox/CASES.md, rules fixed 11 Dec 2026 02:15Z before coding).
python sandbox/winddown.py ; writes sandbox/results_winddown.json
"""
import os, sys, json, time, resource
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from firesim import winddown as W

here = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(here, "results_winddown.json")
CELL = 100.0; N = 300; U = 8.0
c = (np.arange(N) - (N - 1) / 2) * CELL                       # cell centres, km box centred on 0
X, Y = np.meshgrid(c, c)                                      # row = y (north), column = x


def gauss(x, s):
    return np.exp(-x ** 2 / (2 * s ** 2))


def ridge(h, s=850.0):
    return h * gauss(X, s)


def hill(h, s=850.0):
    return h * gauss(np.hypot(X, Y), s)


def valley(h=450.0, s=700.0, xc=2000.0, yfull=8000.0, sy=2000.0):
    ends = np.where(np.abs(Y) <= yfull, 1.0, gauss(np.abs(Y) - yfull, sy))
    return h * (gauss(X - xc, s) + gauss(X + xc, s)) * ends


def inflow(bearing_to):
    b = np.radians(bearing_to)                               # bearing clockwise from north (+y); toward
    return np.full((N, N), U * np.sin(b)), np.full((N, N), U * np.cos(b))


def col(x):
    return int(np.argmin(np.abs(c - x)))


mid = np.abs(c) <= 4000.0
floor = (np.abs(X) <= 300.0) & (np.abs(Y) <= 4000.0)


def run(method, z, bearing, **kw):
    u, v = inflow(bearing)
    t = time.time()
    a, b, info = W.downscale(z, CELL, u, v, method=method, return_info=True, **kw)
    info = {k: val for k, val in info.items() if k != "mu"}
    info["seconds"] = time.time() - t
    return a, b, info


def crest_dS(a, b, x=0.0):
    return float(np.hypot(a, b)[mid, col(x)].mean() / U - 1.0)


def floor_read(a, b, bearing):
    ua, va = a[floor].mean(), b[floor].mean()
    off = float(np.degrees(np.arctan2(ua, va)))              # degrees clockwise from the axis (+y)
    return dict(dir_off_axis_deg=off, speed_ratio=float(np.hypot(a, b)[floor].mean() / U),
                along_ratio=float(va / (U * np.cos(np.radians(bearing)))) if abs(np.cos(np.radians(bearing))) > 1e-9 else None)


def scenes(method, **kw):
    R = {}; infos = {}
    a, b, infos["A"] = run(method, ridge(150.0), 90.0, **kw); R["A_dS"] = crest_dS(a, b)
    a, b, infos["A2"] = run(method, ridge(300.0), 90.0, **kw); R["A2_dS"] = crest_dS(a, b)
    R["A2_ratio"] = R["A2_dS"] / R["A_dS"] if R["A_dS"] != 0 else None
    a, b, infos["B"] = run(method, hill(150.0), 90.0, **kw)
    R["B_dS"] = float(np.hypot(a, b)[N // 2 - 1: N // 2 + 1, N // 2 - 1: N // 2 + 1].mean() / U - 1.0)
    zv = valley()
    a, b, infos["C0"] = run(method, zv, 0.0, **kw); R["C0"] = floor_read(a, b, 0.0)
    a, b, infos["C90"] = run(method, zv, 90.0, **kw); R["C90"] = floor_read(a, b, 90.0)
    R["C90"]["crest_ratio"] = float(np.hypot(a, b)[mid, col(-2000.0)].mean() / U)
    a, b, infos["C30"] = run(method, zv, 30.0, **kw); R["C30"] = floor_read(a, b, 30.0)
    R["valley_relief_m"] = float(zv[mid][:, col(-2000.0)].mean() - zv[floor].mean())
    return R, infos


def verdicts(R):
    v = {}
    v["A"] = 0.15 <= R["A_dS"] <= 0.375
    v["A2"] = R["A2_ratio"] is not None and 1.6 <= R["A2_ratio"] <= 2.4
    v["B"] = 0.12 <= R["B_dS"] <= 0.30
    v["C0"] = abs(R["C0"]["dir_off_axis_deg"]) <= 3.0 and 0.90 <= R["C0"]["speed_ratio"] <= 1.15
    v["C90"] = R["C90"]["speed_ratio"] <= 0.80 and R["C90"]["crest_ratio"] >= 1.20
    v["C30"] = abs(R["C30"]["dir_off_axis_deg"]) <= 20.0 and R["C30"]["along_ratio"] >= 0.85
    return v


def runtime():
    rng = np.random.default_rng(0)
    n = 600; cc = np.arange(n) * CELL; XX, YY = np.meshgrid(cc, cc)
    z = np.zeros((n, n))
    for _ in range(60):
        x0, y0 = rng.uniform(0, n * CELL, 2); s = rng.uniform(500, 3000); h = rng.uniform(100, 500)
        z += h * np.exp(-((XX - x0) ** 2 + (YY - y0) ** 2) / (2 * s ** 2))
    z = (z - z.min()) * (800.0 / (z.max() - z.min()))
    u = 8.0 + 2.0 * np.sin(2 * np.pi * YY / 60000.0); v = 3.0 + 1.5 * np.cos(2 * np.pi * XX / 60000.0)
    t = time.time(); a, b, i1 = W.masscons(z, CELL, u, v, return_info=True); cold = time.time() - t
    t = time.time(); a2, b2, i2 = W.masscons(z, CELL, 1.1 * u, 1.1 * v, mu0=i1["mu"], return_info=True); warm = time.time() - t
    sp = np.hypot(a, b) / np.hypot(u, v)
    return dict(cold_s=cold, warm_s=warm, cold_iters=i1["iters"], warm_iters=i2["iters"], div_rel=[i1["div_rel"], i2["div_rel"]],
                grid=i1["grid"], levels=i1["levels"], relief_m=float(z.max() - z.min()),
                speed_ratio_p01_p50_p99=[float(np.percentile(sp, q)) for q in (1, 50, 99)],
                peak_rss_gb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6)


if __name__ == "__main__":
    out = dict(case="WD-S1", cell_m=CELL, box_km=N * CELL / 1000, inflow_ms=U)
    R, infos = scenes("masscons"); out["masscons"] = dict(read=R, verdict=verdicts(R), solves=infos)
    flat_u, flat_v = inflow(30.0)
    fu, fv = W.masscons(np.zeros((N, N)), CELL, flat_u, flat_v)
    divs = [i["div_rel"] for i in infos.values()]
    out["D"] = dict(max_div_rel=max(divs), flat_exact=bool(np.array_equal(fu, flat_u) and np.array_equal(fv, flat_v)))
    out["D"]["pass"] = out["D"]["max_div_rel"] <= 1e-6 and out["D"]["flat_exact"]
    off = W.downscale(np.zeros((N, N)), CELL, flat_u, flat_v, method="off")
    out["off_identity"] = off[0] is flat_u and off[1] is flat_v
    R, infos = scenes("micromet"); out["micromet"] = dict(read=R, verdict=verdicts(R), solves=infos)
    out["stable_C30"] = {}
    for av in (3.0, 10.0):
        a, b, info = run("masscons", valley(), 30.0, alpha_v=av)
        out["stable_C30"][str(av)] = dict(floor_read(a, b, 30.0), iters=info["iters"], div_rel=info["div_rel"])
    E = runtime(); E["pass"] = E["cold_s"] <= 300 and E["warm_s"] <= 120; out["E"] = E
    json.dump(out, open(OUT, "w"), indent=1, default=float)
    print(json.dumps({k: out[k] for k in ("D", "E", "off_identity", "stable_C30")}, indent=1, default=float))
    for m in ("masscons", "micromet"):
        print(m, json.dumps(out[m]["read"], default=float)); print(m, out[m]["verdict"])
