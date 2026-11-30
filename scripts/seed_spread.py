"""Protocol A33: a candidate's scores per seed beside the ensemble, and A27-A32's keep rule against E0 per seed (scoring only).

python scripts/seed_spread.py <data_root> <out.json> <fire>=<E0 run dir>,<candidate run dir> [...]
  fire is one of camp_2018, tubbs_2017, marshall_2021, east_troublesome_2020 (fires/<fire>.json).

Each run needs result.json, arrival_seed*.npz, buildings.npz (the candidate's with lit_seed, A33) and result_a19.json
(scripts/rescore.py). Per seed, from that seed alone:
  every outline's area ratio (model / mapped) and overlap; A8 with its parts (building part from that seed's lit houses,
  p clipped to 0.005-0.995 as A8 does; area part from that seed's arrival); houses lit; AUC of lit vs destroyed;
  Tubbs: the share of modelled fire outside the final perimeter at the 5.5 h satellite pass.
The ensemble figures are the run's own (result_a19.json, result.json) and Tubbs' outside-share is the mean over seeds.
The rule (A27, kept through A32), against E0's recorded figures: on every fire the last mapped time's ratio moves toward
1 or not away by more than 0.1; East Troublesome's ratio moves toward 1 at every mapped time; the first mapped time's
overlap is not worse by more than 0.02 (Tubbs: the 5.5 h outside-share not higher by more than 0.02); A8 improves on at
least two fires and is worse by more than 0.1 on none. Applied to the ensemble and to each seed alone (seed i on every fire).
"""
import glob, json, os, re, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from firesim.real import Fire, overlap  # noqa: E402

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def auc(score, y):
    score = np.asarray(score, float); y = np.asarray(y, bool)
    if y.all() or not y.any():
        return None
    order = np.argsort(score, kind="mergesort"); s = score[order]
    ranks = np.empty(len(s)); i = 0
    while i < len(s):
        j = i
        while j + 1 < len(s) and s[j + 1] == s[i]:
            j += 1
        ranks[order[i:j + 1]] = 0.5 * (i + j) + 1; i = j + 1
    n1 = y.sum(); n0 = len(y) - n1
    return float((ranks[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def bits(y, p):
    p = np.clip(p, 0.005, 0.995)
    return float(-(y * np.log2(p) + (1 - y) * np.log2(1 - p)).mean())


def final_mask(fire):
    import geopandas as gpd
    from rasterio import features
    from rasterio.transform import from_origin
    g = gpd.read_file(os.path.join(fire.dir, "perimeters", "final.geojson")).to_crs(fire.crs)
    return features.rasterize([(q, 1) for q in g.geometry], out_shape=(fire.ny30, fire.nx30),
                              transform=from_origin(fire.left, fire.top, fire.res, fire.res), fill=0, dtype="uint8")[::-1].astype(bool)


def score_run(fz, run, data, fire=None):
    cfg = os.path.join(REPO, "fires", f"{fz}.json")
    res = json.load(open(os.path.join(run, "result.json"))); a19 = json.load(open(os.path.join(run, "result_a19.json")))
    fire = fire or Fire(cfg, data, res["cell"])
    files = sorted(glob.glob(os.path.join(run, "arrival_seed*.npz")), key=lambda p: int(re.findall(r"seed(\d+)", p)[0]))
    seeds = [int(re.findall(r"seed(\d+)", p)[0]) for p in files]; arrs = [np.load(p)["arrival_min"] for p in files]
    b = np.load(os.path.join(run, "buildings.npz")); label = b["label"]; known = label >= 0; y = label[known].astype(bool)
    pers = [dict(source=q["source"], hours=q["hours"], after_window=q["after_window"], observed_km2=q["observed_km2"],
                 ratio=[m / q["observed_km2"] for m in q["model_km2"]], overlap=list(q["jaccard"]),
                 ratio_ens=q["model_km2_mean"] / q["observed_km2"], overlap_ens=q["jaccard_mean"]) for q in a19["perimeters"]]
    fit = a19.get("fit"); bits0 = fit["bits_same_fire_rate"] if fit else None
    fitmask = None
    if fit:
        for mins, mask, name in fire.perimeters():
            if abs(mins / 60 - fit["hours"]) < 1e-6:
                fitmask = mask
        m = fitmask; fb = float(np.clip(m.mean(), 0.005, 0.995)); cell0 = float(-(m.mean() * np.log2(fb) + (1 - m.mean()) * np.log2(1 - fb)))
    out = dict(run=os.path.basename(os.path.normpath(run)), seeds=res["seeds"], arrival_seeds=seeds, perimeters=pers,
               a8_ens=None if not fit else dict(score=fit["score_a8"], building=fit["building_ratio"], area=fit["area_ratio"], fit_hours=fit["hours"]),
               houses_ens=dict(n=int(known.sum()), destroyed_observed=int(y.sum()), lit_mean=res["buildings"]["destroyed_model_mean"], auc=res["buildings"]["auc"]))
    lit = b["lit_seed"] if "lit_seed" in b.files else None
    per_seed = []
    for i, (s, A) in enumerate(zip(seeds, arrs)):
        d = dict(seed=s, ratio=[q["ratio"][i] for q in pers], overlap=[q["overlap"][i] for q in pers])
        if fit:
            q_ = np.clip((A <= fit["hours"] * 60).astype(float), 0.005, 0.995)
            area = float(-(np.log2(q_[fitmask]).sum() + np.log2(1 - q_[~fitmask]).sum())) / fitmask.size / cell0
            d["a8_area"] = area
            if lit is not None:
                d["a8_building"] = bits(y, lit[i][known].astype(float) * (res.get("house_survival") or 1.0)) / bits0; d["a8"] = d["a8_building"] + area   # A35 S1
        if lit is not None:
            d["houses_lit"] = int(lit[i].sum()); d["auc"] = auc(lit[i][known].astype(float), y)
        per_seed.append(d)
    if fz == "tubbs_2017":
        fin = final_mask(fire); t = [dd for dd in res["detections"] if abs(dd["hours"] - 5.5) < 0.05][0]["hours"] * 60
        sh = [float(((A <= t) & ~fin).sum() / max((A <= t).sum(), 1)) for A in arrs]
        for d, v in zip(per_seed, sh):
            d["outside_5h5"] = v
        out["outside_5h5_ens"] = float(np.mean(sh))
    out["per_seed"] = per_seed
    return out, fire


def first_metric(fz, r, d=None):
    if fz == "tubbs_2017":
        return r["outside_5h5_ens"] if d is None else d["outside_5h5"]
    return r["perimeters"][0]["overlap_ens"] if d is None else d["overlap"][0]


def clauses(fz, e0, c, d=None):
    """The rule's clauses for one fire: candidate c (ensemble, or seed row d) against E0's ensemble e0."""
    rc = [q["ratio_ens"] for q in c["perimeters"]] if d is None else d["ratio"]; re0 = [q["ratio_ens"] for q in e0["perimeters"]]
    last = abs(rc[-1] - 1) <= abs(re0[-1] - 1) + 0.1
    toward = all(abs(x - 1) < abs(z - 1) for x, z in zip(rc, re0)) if fz == "east_troublesome_2020" else True
    f0, f1 = first_metric(fz, e0), first_metric(fz, c, d)
    first = (f1 <= f0 + 0.02) if fz == "tubbs_2017" else (f1 >= f0 - 0.02)
    a0 = e0["a8_ens"]["score"]; a1 = c["a8_ens"]["score"] if d is None else d.get("a8")
    return dict(last_ratio=last, et_toward=toward, first_time=first, a8_better=None if a1 is None else a1 < a0,
                a8_not_worse_01=None if a1 is None else a1 <= a0 + 0.1)


def rule(cl):
    if any(v is None for c in cl.values() for v in c.values()):
        return None
    return (all(c["last_ratio"] and c["et_toward"] and c["first_time"] and c["a8_not_worse_01"] for c in cl.values())
            and sum(c["a8_better"] for c in cl.values()) >= 2)


def spread(v):
    v = [x for x in v if x is not None]
    return None if not v else dict(min=float(np.min(v)), median=float(np.median(v)), max=float(np.max(v)))


if __name__ == "__main__":
    data, outp = sys.argv[1], sys.argv[2]
    R = {}
    for arg in sys.argv[3:]:
        fz, runs = arg.split("="); e0d, cd = runs.split(",")
        e0, fire = score_run(fz, e0d, data); c, _ = score_run(fz, cd, data, fire)
        R[fz] = dict(e0=e0, cand=c)
    ens = {fz: clauses(fz, v["e0"], v["cand"]) for fz, v in R.items()}
    ns = min(len(v["cand"]["per_seed"]) for v in R.values())
    seeds = []
    for i in range(ns):
        cl = {fz: clauses(fz, v["e0"], v["cand"], v["cand"]["per_seed"][i]) for fz, v in R.items()}
        seeds.append(dict(seed=i, passes=rule(cl), clauses=cl))
    for fz, v in R.items():
        def spreads(run):
            ps = run["per_seed"]; n = len(run["perimeters"])
            return dict(ratio=[spread([d["ratio"][k] for d in ps]) for k in range(n)], overlap=[spread([d["overlap"][k] for d in ps]) for k in range(n)],
                        a8=spread([d.get("a8") for d in ps]), a8_building=spread([d.get("a8_building") for d in ps]),
                        a8_area=spread([d.get("a8_area") for d in ps]), houses_lit=spread([d.get("houses_lit") for d in ps]),
                        auc=spread([d.get("auc") for d in ps]), outside_5h5=spread([d.get("outside_5h5") for d in ps]))
        v["spread"] = spreads(v["cand"]); v["spread_e0"] = spreads(v["e0"])
        v["seeds_passing_fire_clauses"] = sum(all(s["clauses"][fz][k] for k in ("last_ratio", "et_toward", "first_time", "a8_not_worse_01")) for s in seeds)  # A8-better counts across fires
    out = dict(protocol="A33 seed spread and A27-A32 keep rule against E0", ensemble=dict(passes=rule(ens), clauses=ens),
               single_seeds=dict(n=ns, passing=sum(bool(s["passes"]) for s in seeds), seeds=seeds), fires=R)
    json.dump(out, open(outp, "w"), indent=1, default=float)
    f2 = lambda x: "-" if x is None else f"{x:.3f}"
    for fz, v in R.items():
        e0, c = v["e0"], v["cand"]
        print(f"== {fz}: E0 {e0['run']} ({e0['seeds']} seeds) -> {c['run']} ({c['seeds']} seeds)")
        for k, (q0, q1) in enumerate(zip(e0["perimeters"], c["perimeters"])):
            sr, so = v["spread"]["ratio"][k], v["spread"]["overlap"][k]
            print(f"  {q1['source']} {q1['hours']} h{' (after window)' if q1['after_window'] else ''}: ratio {q0['ratio_ens']:.2f} -> {q1['ratio_ens']:.2f} "
                  f"[{sr['min']:.2f} {sr['median']:.2f} {sr['max']:.2f}], overlap {q0['overlap_ens']:.3f} -> {q1['overlap_ens']:.3f} [{so['min']:.3f} {so['median']:.3f} {so['max']:.3f}]")
        a0, a1 = e0["a8_ens"], c["a8_ens"]; s = v["spread"]
        print(f"  A8 {a0['score']:.3f} (b {a0['building']:.3f}, a {a0['area']:.3f}) -> {a1['score']:.3f} (b {a1['building']:.3f}, a {a1['area']:.3f}); "
              f"single seeds A8 {s['a8'] and [round(x, 3) for x in s['a8'].values()]} b {s['a8_building'] and [round(x, 3) for x in s['a8_building'].values()]} a {s['a8_area'] and [round(x, 3) for x in s['a8_area'].values()]}")
        h0, h1 = e0["houses_ens"], c["houses_ens"]
        print(f"  houses n {h1['n']}, destroyed {h1['destroyed_observed']}: lit {h0['lit_mean']:.0f} -> {h1['lit_mean']:.0f} {s['houses_lit'] and [round(x) for x in s['houses_lit'].values()]}; "
              f"AUC {f2(h0['auc'])} -> {f2(h1['auc'])} {s['auc'] and [round(x, 3) for x in s['auc'].values()]}")
        if fz == "tubbs_2017":
            print(f"  5.5 h outside-share {e0['outside_5h5_ens']:.3f} -> {c['outside_5h5_ens']:.3f} {[round(x, 3) for x in s['outside_5h5'].values()]}")
        print("  clauses (ensemble)", ens[fz], "; seeds passing this fire's clauses", v["seeds_passing_fire_clauses"], "of", ns)
    print("RULE ensemble:", out["ensemble"]["passes"], "| single seeds passing the whole rule:", out["single_seeds"]["passing"], "of", ns)
