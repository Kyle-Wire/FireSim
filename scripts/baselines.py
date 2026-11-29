"""Protocol A34: the three no-model baselines on the scores M4 and E0 are given (scoring only; no model run).

python scripts/baselines.py <data_root> <out.json> <fire>=<a scored run dir, for the fit outline time> [...]

(a) no spread: only the start outline (East Troublesome) or the ignition cell burns, at every time; every house p = 0.005.
(b) climatology houses: every house in the scored box p = the fire's own observed destroyed share (building part of A8
    = 1 by construction; AUC 0.5).
(c) circle: a disc centred on the ignition point (East Troublesome: the start outline's centre), its area growing
    linearly in time from the start area (0 for an ignition point; East Troublesome's start outline area) at the start
    to the fire's observed final area (perimeters/final.geojson) at the end of the run window ("hours" in the config).
    The end-of-window choice is the run session's (A34 does not say when the circle reaches the final area).
    Houses for (c): the climatology of (b), so (c)'s A8 = 1 + its area part.
Every outline: area ratio and overlap. A8 parts at the run's own fit outline (result_a19.json), the area part with the
baseline's cells at probability 0.995 and the rest 0.005 (as a single deterministic map). Houses lit = the expected count
(sum of p). Tubbs: the share of the baseline's burned cells outside the final perimeter at the 5.5 h satellite pass.
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from firesim.real import Fire, overlap  # noqa: E402
from seed_spread import final_mask, bits  # noqa: E402

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def area_part(burn, m):
    q = np.where(burn, 0.995, 0.005)
    ab = float(-(np.log2(q[m]).sum() + np.log2(1 - q[~m]).sum()))
    fb = float(np.clip(m.mean(), 0.005, 0.995)); cell0 = float(-(m.mean() * np.log2(fb) + (1 - m.mean()) * np.log2(1 - fb)))
    return ab / m.size / cell0


def run(fz, rdir, data):
    cfg = os.path.join(REPO, "fires", f"{fz}.json")
    res = json.load(open(os.path.join(rdir, "result.json"))); a19 = json.load(open(os.path.join(rdir, "result_a19.json")))
    fire = Fire(cfg, data, res["cell"])
    pers = fire.perimeters(); T = fire.hours * 60.0
    rr, cc = np.mgrid[0:fire.ny30, 0:fire.nx30]
    start = fire.start_mask() if fire.cfg.get("start") else None
    if start is not None:
        r0, c0 = np.nonzero(start); r0, c0 = r0.mean(), c0.mean(); A0 = float(start.sum())
    else:
        r0, c0 = fire.rowcol(fire.cfg["ignition"]["lon"], fire.cfg["ignition"]["lat"]); r0, c0 = r0 / fire.k, c0 / fire.k; A0 = 0.0
        start = np.zeros((fire.ny30, fire.nx30), bool); start[int(r0), int(c0)] = True
    fin = final_mask(fire); Af = float(fin.sum())
    d2 = (rr - r0) ** 2 + (cc - c0) ** 2

    def circle(mins):
        A = A0 + (Af - A0) * min(max(mins / T, 0.0), 1.0)
        return d2 <= A / np.pi
    b = fire.buildings(); label = b[3]; known = label >= 0; y = label[known]
    pb = float(np.clip(y.mean(), 0.005, 0.995)); bits0 = float(-(y * np.log2(pb) + (1 - y) * np.log2(1 - pb)).mean())
    fit = a19.get("fit"); fm = [p for p in pers if fit and abs(p[0] / 60 - fit["hours"]) < 1e-6]
    out = dict(fire=fz, fit_hours=fit and fit["hours"], start_cells=int(start.sum()), final_km2=Af * fire.res ** 2 / 1e6, run_window_h=T / 60, baselines={})
    for name, burn_at in (("a_no_spread", lambda t: start), ("c_circle", circle)):
        rows = []
        for mins, mask, src in pers:
            t = min(mins, T); B = burn_at(t)
            rows.append(dict(source=src, hours=round(mins / 60, 2), ratio=float(B.sum() / mask.sum()), overlap=overlap(B, mask)[0]))
        d = dict(perimeters=rows)
        if fm:
            d["a8_area"] = area_part(burn_at(fm[0][0]), fm[0][1])
        if fz == "tubbs_2017":
            t = [x for x in res["detections"] if abs(x["hours"] - 5.5) < 0.05][0]["hours"] * 60
            B = burn_at(t); d["outside_5h5"] = float((B & ~fin).sum() / max(B.sum(), 1))
        out["baselines"][name] = d
    a = out["baselines"]["a_no_spread"]; c = out["baselines"]["c_circle"]
    a["a8_building"] = bits(y, np.full(len(y), 0.005)) / bits0; a["houses_lit"] = 0.005 * int(known.sum()); a["auc"] = 0.5
    out["baselines"]["b_climatology_houses"] = dict(a8_building=1.0, houses_lit=float(y.mean() * known.sum()), auc=0.5)
    c["a8_building"] = 1.0; c["houses_lit"] = float(y.mean() * known.sum()); c["auc"] = 0.5
    for d in (a, c):
        if "a8_area" in d:
            d["a8"] = d["a8_building"] + d["a8_area"]
    out["houses"] = dict(n=int(known.sum()), destroyed_observed=int(y.sum()))
    return out


if __name__ == "__main__":
    data, outp = sys.argv[1], sys.argv[2]
    R = {}
    for arg in sys.argv[3:]:
        fz, rd = arg.split("=")
        R[fz] = run(fz, rd, data)
        v = R[fz]; print("==", fz, "final", round(v["final_km2"], 1), "km2; fit", v["fit_hours"], "h")
        for k, d in v["baselines"].items():
            print("  ", k, {x: (round(y, 3) if isinstance(y, float) else y) for x, y in d.items() if x != "perimeters"})
            for p in d.get("perimeters", []):
                print("      ", p["source"], p["hours"], "h ratio", round(p["ratio"], 3), "overlap", round(p["overlap"], 3))
    json.dump(R, open(outp, "w"), indent=1, default=float)
