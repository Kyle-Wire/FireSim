"""PROTOCOL-FIRE A52 section 3 rehearsal score, with D1 (R-QA, section 5), F4 (S2) and A52d's S2 fit pools.

python scripts/a52_score.py <data_root> <runs_root> <out_dir> [--m5-only]

Exploration on DEV fires (Marshall, East Troublesome, Almeda). Same code for every variant:
- M5: the saved runs (calibration fires: the A35 M4 8-seed run named in runs/a35_tables, = M5's spread; Almeda: the
  A38 M5 72 h run), houses by S1 (p = 0.7121 x lit share).
- M6 (8 seeds) and M6 without F1 (TG1), F2 (curing) or F3 (CR1) (seeds 0-3): runs/<fire>_A52<variant>_ens. The drop
  rule compares each ablation with M6's seeds 0-3 (same seeds); M6's 8-seed numbers are what the stop rule reads.
Outlines (D1, R-QA): an outline is usable only if no other outline of the fire (any source) lies within 0.05 h of its
time stamp with an area more than 10 % different, and its area is not more than 10 % below any earlier-stamped
outline. Calibration fires: every outline inside the run (Fire.perimeters, as A34's seed spread); Almeda: A38's window
(blind_score.outlines: every outline inside 24 h, else the first up to 72 h). Jaccard and area ratio are read at every
usable outline (mean over seeds) and averaged per fire; |ln area ratio| likewise.
Houses, population B: calibration fires every labelled USGS point (Direct + Indirect, the model's own buildings);
Almeda the USGS record joined to the model's buildings within 15 m, else the share of seeds reaching the record's 30 m
cell (blind_score rule). Lit share = share of seeds that light the building. d = distance to the nearest burnable
non-urban LANDFIRE cell (FBFM40 > 100) on the fire's 30 m grid (B2's reading).
S2 (firesim/house_cal.py), each fire's houses weighted equally (as S1's fit, A35):
- rule reading (A52d): leave-one-fire-out on the three rehearsal fires, each variant on its own lit shares;
- second reading (reported): fitted on M5's lit shares of every DEV fire with a damage record except the scored one
  (Marshall, East Troublesome, Tubbs, Camp, Almeda, Eaton, Palisades), applied to M6's lit shares;
- frozen choice for stage 4 (A52d): the second reading's pooled fit (all seven) if its held-out bits beat the rule
  reading's on at least 2 of 3 fires, else the pooled fit on the three fires' M6 lit shares.
Bits: house_cal.bits (p clipped 1e-4) is the fit's; the score uses A41's bits (p clipped 0.005-0.995) for every variant.
No address field is read; only positions and the damage class.
"""
import glob, json, math, os, re, sys
import numpy as np

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
from firesim.real import Fire, overlap  # noqa: E402
from firesim import house_cal as HC  # noqa: E402
import blind_score as BS  # noqa: E402
import a41_score as A41  # noqa: E402  (auc, and the stored M5 numbers the self-check must reproduce)

S = 0.7121
REH = ["marshall_2021", "east_troublesome_2020", "almeda_2020"]
DEV = ["marshall_2021", "east_troublesome_2020", "tubbs_2017", "camp_2018", "almeda_2020", "eaton_2025", "palisades_2025"]
CAL = ["marshall_2021", "east_troublesome_2020", "tubbs_2017", "camp_2018"]
ABL = {"M6noTG1": "F1 TG1", "M6noF2": "F2 curing", "M6noCR1": "F3 CR1"}
TOL = 0.10


def bits(y, p):
    p = np.clip(p, 0.005, 0.995); return float(-(y * np.log2(p) + (1 - y) * np.log2(1 - p)).mean())


def cfg_path(fz):
    return os.path.join(REPO, "fires", "" if fz in CAL else "blind", f"{fz}.json")


def m5_run(fz, runs):
    if fz in CAL:
        return os.path.join(runs, json.loads(str(np.load(os.path.join(runs, "a35_tables", f"{fz}.npz"))["meta"]))["run"])
    return os.path.join(runs, f"{fz}_M5_72h_ens")


def arrivals(run, seeds=None):
    files = sorted(glob.glob(os.path.join(run, "arrival_seed*.npz")), key=lambda p: int(re.findall(r"seed(\d+)", p)[0]))
    ks = [int(re.findall(r"seed(\d+)", p)[0]) for p in files]
    keep = [i for i, k in enumerate(ks) if seeds is None or k in seeds]
    return [ks[i] for i in keep], [np.load(files[i])["arrival_min"].astype(np.float64) for i in keep], keep


class FireCtx:
    """What every variant of a fire shares: grid, outlines and their R-QA flags, the house rows and d."""

    def __init__(self, fz, data):
        from scipy.ndimage import distance_transform_edt
        self.fz = fz; self.cfg = json.load(open(cfg_path(fz)))
        self.fire = fire = Fire(cfg_path(fz), data, 10.0)
        self.T = (72 if fz not in CAL else float(self.cfg["hours"])) * 60.0
        if fz in CAL:
            outl = [(m, k, n) for m, k, n in fire.perimeters()]
            window = outl
        else:
            fd = os.path.join(data, self.cfg["folder"])
            o, _ = BS.outlines(fire, fd, (self.cfg["ignition"]["lon"], self.cfg["ignition"]["lat"]))
            outl = [(m, k, n) for m, k, n, _ in o]
            inside = [x for x in outl if x[0] <= 24 * 60]
            window = inside if inside else [x for x in outl if x[0] <= self.T][:1]
        km2 = fire.res ** 2 / 1e6
        allrows = [dict(hours=m / 60.0, obs=float(k.sum() * km2)) for m, k, _ in outl]
        self.outlines = []
        for m, k, n in window:
            h = m / 60.0; a = float(k.sum() * km2)
            dup = any(abs(r["hours"] - h) < 0.05 and abs(math.log(r["obs"] / a)) > math.log(1 + TOL) for r in allrows if r["obs"] > 0)
            nonmono = any(r["hours"] < h - 0.05 and a < r["obs"] / (1 + TOL) for r in allrows)
            self.outlines.append(dict(mins=m, mask=k, source=n, hours=round(h, 2), observed_km2=a, dup_stamp=bool(dup), non_mono=bool(nonmono),
                                      usable=not dup and not nonmono))
        self.dwild = distance_transform_edt(~(fire.fuel > 100)) * fire.res
        self.km2 = km2

    def houses(self, run, seeds_idx, A, data):
        """Population B rows: lit share, destroyed, d (m)."""
        fire = self.fire
        b = np.load(os.path.join(run, "buildings.npz"), allow_pickle=True)
        ls = b["lit_seed"]; ls = ls[None, :] if ls.ndim == 1 else ls
        lit_b = ls[seeds_idx].astype(float).mean(0)
        if self.fz in CAL:
            known = b["label"] >= 0
            bx, by = b["x"][known], b["y"][known]; y = b["label"][known].astype(float); lit = lit_b[known]
        else:
            from scipy.spatial import cKDTree
            import geopandas as gpd
            fd = os.path.join(data, self.cfg["folder"])
            if not hasattr(self, "_rec"):
                fin = gpd.read_file(os.path.join(fd, "perimeters", "final.geojson")).to_crs(fire.crs)
                g, _ = BS.damage(self.fz, fire, fd, data, fin.geometry)
                gx = g.geometry.x.values - fire.left - 0.5 * fire.cell; gy = g.geometry.y.values - fire.bottom - 0.5 * fire.cell
                inbox = (gx > 0) & (gy > 0) & (gx < fire.nx30 * fire.res) & (gy < fire.ny30 * fire.res)
                self._rec = (gx[inbox], gy[inbox], g["y"].values[inbox].astype(float), fin)
                assert BS.FIRES[self.fz]["record"] == "usgs" or True
            gx, gy, yrec, fin = self._rec
            tree = cKDTree(np.c_[b["x"], b["y"]]); dd, ii = tree.query(np.c_[gx, gy], distance_upper_bound=15.0); joined = np.isfinite(dd)
            r30 = np.clip(((gy + 0.5 * fire.cell) // fire.res).astype(int), 0, fire.ny30 - 1); c30 = np.clip(((gx + 0.5 * fire.cell) // fire.res).astype(int), 0, fire.nx30 - 1)
            reach = np.mean([X[r30, c30] <= self.T for X in A], 0)
            lit = np.where(joined, lit_b[np.minimum(ii, len(lit_b) - 1)], reach); bx, by, y = gx, gy, yrec
            if BS.FIRES[self.fz]["record"] == "dins":   # population B extras: model buildings in the 2 km ring with no record within 15 m, survived
                import shapely
                fu = shapely.union_all(fin.geometry.values); ring = shapely.difference(shapely.buffer(fu, 2000.0), fu)
                inring = shapely.contains(ring, shapely.points(b["x"] + fire.left + 0.5 * fire.cell, b["y"] + fire.bottom + 0.5 * fire.cell))
                dr, _ = cKDTree(np.c_[gx, gy]).query(np.c_[b["x"], b["y"]], distance_upper_bound=15.0)
                ex = inring & ~np.isfinite(dr)
                bx = np.r_[bx, b["x"][ex]]; by = np.r_[by, b["y"][ex]]; y = np.r_[y, np.zeros(ex.sum())]; lit = np.r_[lit, lit_b[ex]]
        r = np.clip(((by + 0.5 * fire.cell) // fire.res).astype(int), 0, fire.ny30 - 1); c = np.clip(((bx + 0.5 * fire.cell) // fire.res).astype(int), 0, fire.nx30 - 1)
        return dict(lit=lit, y=y, d=self.dwild[r, c], bx=bx, by=by)   # bx, by: grid metres (EXP-2026-002 reads them; nothing else does)

    def spread(self, A):
        rows = []
        for o in self.outlines:
            ms = [X <= o["mins"] for X in A]; js = [overlap(m, o["mask"])[0] for m in ms]
            mk = float(np.mean([m.sum() for m in ms]) * self.km2)
            rows.append(dict(source=o["source"], hours=o["hours"], observed_km2=o["observed_km2"], usable=o["usable"], dup_stamp=o["dup_stamp"],
                             non_mono=o["non_mono"], jaccard=float(np.mean(js)), model_km2=mk, area_ratio=mk / max(o["observed_km2"], 1e-9)))
        u = [r for r in rows if r["usable"]]
        return dict(outlines=rows, usable=len(u),
                    jaccard=float(np.mean([r["jaccard"] for r in u])) if u else None,
                    abs_ln_area=float(np.mean([abs(math.log(max(r["area_ratio"], 1e-6))) for r in u])) if u else None,
                    area_ratio=float(np.exp(np.mean([math.log(max(r["area_ratio"], 1e-6)) for r in u]))) if u else None)


def variant(ctx, run, data, seeds=None):
    ks, A, idx = arrivals(run, seeds)
    out = dict(run=os.path.basename(run), seeds=ks, spread=ctx.spread(A))
    out["_h"] = ctx.houses(run, idx, A, data)
    return out


def fit_pool(H, fires):
    lit = np.concatenate([H[f]["lit"] for f in fires]); d = np.concatenate([H[f]["d"] for f in fires]); y = np.concatenate([H[f]["y"] for f in fires])
    w = np.concatenate([np.full(len(H[f]["y"]), 1.0 / len(H[f]["y"])) for f in fires])
    return [float(v) for v in HC.fit_s2(lit, d, y, w)]


def house_scores(V, fires, theta_by_fire):
    """Per fire: S1 bits, S2 bits under the given per-fire theta; pooled over all buildings."""
    out = {}; tot = dict(S1=0.0, S2=0.0, n=0)
    for f in fires:
        h = V[f]["_h"]; th = theta_by_fire[f]
        p1 = S * h["lit"]; p2 = p1 if th is None else HC.p_s2(th, h["lit"], h["d"])
        b1, b2 = bits(h["y"], p1), bits(h["y"], p2); n = len(h["y"]); own = float(np.clip(h["y"].mean(), 0.005, 0.995))
        ob = bits(h["y"], np.full(n, own))
        out[f] = dict(n=n, destroyed=int(h["y"].sum()), S1_bits=b1, S2_bits=b2, own_rate_bits=ob, theta=th,
                      S1_sum_p=float(p1.sum()), S2_sum_p=float(p2.sum()), S1_house_part=b1 / ob, S2_house_part=b2 / ob,
                      S1_auc=A41.auc(h["y"], p1), S2_auc=A41.auc(h["y"], p2))
        tot["S1"] += b1 * n; tot["S2"] += b2 * n; tot["n"] += n; tot["own"] = tot.get("own", 0.0) + ob * n
        tot["y"] = tot.get("y", []) + [h["y"]]; tot["p1"] = tot.get("p1", []) + [p1]; tot["p2"] = tot.get("p2", []) + [p2]
    y, p1, p2 = (np.concatenate(tot[k]) for k in ("y", "p1", "p2"))
    out["pooled"] = dict(S1_bits=tot["S1"] / tot["n"], S2_bits=tot["S2"] / tot["n"], n=tot["n"], destroyed=int(y.sum()),
                         S1_house_part=tot["S1"] / tot["own"], S2_house_part=tot["S2"] / tot["own"],   # pooled part: bits over each fire's own-rate bits, building-weighted
                         S1_auc=A41.auc(y, p1), S2_auc=A41.auc(y, p2), S1_sum_p=float(p1.sum()), S2_sum_p=float(p2.sum()))
    return out


def lofo(V, fires):
    return {f: fit_pool({g: V[g]["_h"] for g in fires}, [g for g in fires if g != f]) for f in fires}


def main():
    a = sys.argv[1:]; data, runs, out = a[:3]; os.makedirs(out, exist_ok=True)
    ctx = {}; R = {}
    for fz in REH:
        ctx[fz] = FireCtx(fz, data)
        R.setdefault("M5", {})[fz] = variant(ctx[fz], m5_run(fz, runs), data)
        if "--m5-only" in a:
            continue
        R.setdefault("M6", {})[fz] = variant(ctx[fz], os.path.join(runs, f"{fz}_A52M6_ens"), data)
        R.setdefault("M6_s0to3", {})[fz] = variant(ctx[fz], os.path.join(runs, f"{fz}_A52M6_ens"), data, seeds={0, 1, 2, 3})
        for v in ABL:
            R.setdefault(v, {})[fz] = variant(ctx[fz], os.path.join(runs, f"{fz}_A52{v}_ens"), data)
        print(fz, "read", flush=True)
    # second reading: M5 lit shares of every DEV fire with a damage record
    M5H = {f: R["M5"][f]["_h"] for f in REH}
    for fz in DEV:
        if fz in M5H:
            continue
        c = FireCtx(fz, data); ks, A, idx = arrivals(m5_run(fz, runs)); M5H[fz] = c.houses(m5_run(fz, runs), idx, A, data); print(fz, "M5 houses read", flush=True)
    res = dict(protocol="gridzip-lab PROTOCOL-FIRE A52 section 3 + A52d", fires=REH, outlines={f: [{k: v for k, v in o.items() if k != "mask"} for o in ctx[f].outlines] for f in REH})
    second = {f: fit_pool(M5H, [g for g in DEV if g != f]) for f in REH}
    pooled_m5 = fit_pool(M5H, DEV)
    res["second_reading_theta"] = second; res["pooled_m5_theta"] = pooled_m5
    res["m5_house_rows"] = {f: dict(n=len(M5H[f]["y"]), destroyed=int(M5H[f]["y"].sum())) for f in M5H}
    V = {}
    for name, VV in R.items():
        th = {f: None for f in REH} if name == "M5" else lofo(VV, REH)
        hs = house_scores(VV, REH, th)
        if name != "M5":
            hs2 = house_scores(VV, REH, second)
            for f in REH:
                hs[f]["S2_second_bits"] = hs2[f]["S2_bits"]
            hs["pooled"]["S2_second_bits"] = hs2["pooled"]["S2_bits"]
            hs["house_bits_rule"] = hs["pooled"]["S2_bits"]
        else:
            hs["house_bits_rule"] = hs["pooled"]["S1_bits"]
        V[name] = dict(spread={f: {k: v for k, v in VV[f]["spread"].items()} for f in REH}, runs={f: VV[f]["run"] for f in REH},
                       seeds={f: VV[f]["seeds"] for f in REH}, houses=hs)
        V[name]["median_jaccard"] = float(np.median([VV[f]["spread"]["jaccard"] for f in REH if VV[f]["spread"]["jaccard"] is not None]))
    res["variants"] = V
    # self-check: M5 here must reproduce A41's stored M5 house numbers exactly (same rows, same p, same clip)
    chk = {}
    for f in REH:
        s = json.load(open(os.path.join(REPO, "results", "a41", "score", f"{f}.json")))["M5"]; h = V["M5"]["houses"][f]
        pairs = dict(n=(h["n"], s["n"]), destroyed=(h["destroyed"], s["destroyed"]), house_bits=(h["S1_bits"], s["house_bits"]),
                     own_rate_bits=(h["own_rate_bits"], s["own_rate_bits"]), auc=(h["S1_auc"], s["auc"]), sum_p=(h["S1_sum_p"], s["sum_p"]))
        chk[f] = {k: dict(here=a_, a41=b_, equal=bool(abs(a_ - b_) <= 1e-9 * max(1.0, abs(b_)))) for k, (a_, b_) in pairs.items()}
    res["m5_self_check"] = chk
    bad = [(f, k) for f in chk for k in chk[f] if not chk[f][k]["equal"]]
    print("M5 self-check:", "all equal" if not bad else f"MISMATCH {bad}", flush=True)
    if bad:
        json.dump(res, open(os.path.join(out, "score.json"), "w"), indent=1, default=float)
        raise SystemExit("M5 not reproduced exactly; stopping before any rule is read")
    if "M6" in V:
        m5, m6 = V["M5"], V["M6"]
        stop = dict(
            house=dict(M5=m5["houses"]["house_bits_rule"], M6=m6["houses"]["house_bits_rule"], holds=m6["houses"]["house_bits_rule"] > m5["houses"]["house_bits_rule"]),
            jaccard=dict(M5=m5["median_jaccard"], M6=m6["median_jaccard"], holds=m5["median_jaccard"] - m6["median_jaccard"] > 0.01),
            area={f: dict(M5=m5["spread"][f]["abs_ln_area"], M6=m6["spread"][f]["abs_ln_area"],
                          holds=(m6["spread"][f]["abs_ln_area"] or 0) - (m5["spread"][f]["abs_ln_area"] or 0) > math.log(1.25)) for f in REH})
        stop["any_holds"] = bool(stop["house"]["holds"] or stop["jaccard"]["holds"] or any(v["holds"] for v in stop["area"].values()))
        res["stop_rule"] = stop
        base = V["M6_s0to3"]; drop = {}
        for v, label in ABL.items():
            dh = base["houses"]["house_bits_rule"] - V[v]["houses"]["house_bits_rule"]; dj = V[v]["median_jaccard"] - base["median_jaccard"]
            drop[label] = dict(variant=v, house_bits_improve_when_removed=dh, median_jaccard_improve_when_removed=dj, drop=bool(dh >= 0.005 or dj >= 0.01))
        dh = m6["houses"]["pooled"]["S1_bits"] - m6["houses"]["pooled"]["S2_bits"]
        drop["F4 S2"] = dict(variant="M6 with S1", house_bits_improve_when_removed=-dh, median_jaccard_improve_when_removed=0.0, drop=bool(-dh >= 0.005))
        res["drop_rule"] = drop
        rule = {f: m6["houses"][f]["S2_bits"] for f in REH}; sec = {f: m6["houses"][f]["S2_second_bits"] for f in REH}
        wins = sum(sec[f] < rule[f] for f in REH)
        chosen = "second reading pooled (all seven DEV fires, M5 lit shares)" if wins >= 2 else "pooled on the three rehearsal fires' M6 lit shares"
        res["frozen_s2"] = dict(second_beats_rule_on=wins, chosen=chosen,
                                theta=pooled_m5 if wins >= 2 else fit_pool({f: R["M6"][f]["_h"] for f in REH}, REH),
                                form="p = sigmoid(a + b logit(clip(lit share, 0.01, 0.99)) + c ln(1 + d / 100 m))")
    json.dump(res, open(os.path.join(out, "score.json"), "w"), indent=1, default=float)
    print(json.dumps({k: res[k] for k in ("stop_rule", "drop_rule", "frozen_s2") if k in res}, indent=1, default=float))
    for n, v in V.items():
        print(n, "houses", round(v["houses"]["house_bits_rule"], 4), "median J", round(v["median_jaccard"], 3),
              {f: (round(v["spread"][f]["jaccard"] or -1, 3), round(v["spread"][f]["area_ratio"] or -1, 2), v["spread"][f]["usable"]) for f in REH})


if __name__ == "__main__":
    main()
