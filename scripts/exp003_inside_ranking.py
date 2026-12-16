"""EXP-2026-003 (experiments/proposed/EXP-2026-003-inside-ranking.md): what ranks house loss inside the burned area?

python scripts/exp003_inside_ranking.py <data_root> <runs_root> <out_dir> [--gridzip ~/firesim_ws/gridzip-resid]

Scoring only. Saved M5 runs (a52_score.m5_run, 8 seeds), A52 population B houses that lie inside each DEV fire's final
perimeter (data/<fire>/perimeters/final.geojson). Readings per house (missing = not on disk for that fire; nothing fetched):
  lit_share       model: share of seeds that light the house (the M5 house rule uses it: S1 p = 0.7121 x lit share)
  arrival_h       model: mean over seeds of the fire's arrival hour at the house's 30 m cell (unreached = run end)
  flame_kw_m      model: flame intensity at arrival -- not saved by the M5 runs: missing on every fire
  n100            model buildings (the run's buildings.npz) within 100 m, the house itself excluded
  edge_in_m       distance from the final perimeter edge, inward (m). Built from the observed outline, not from the damage.
  road_m          distance to the nearest TIGER primary road (data/<fire>/roads/tiger_primaryroads.gpkg)
  stream_m        distance to the nearest named NHD flowline (gnis_name set; data/<fire>/nhd/nhd_flowline.geojson)
  canopy30        LANDFIRE canopy cover (%) mean over the 3 x 3 30 m cells around the house (Fire.cc)
  burn90          burnable share (FBFM40 > 100) of the 30 m cells within 90 m, the house's own cell excluded
AUC (A41.auc) per fire: P(reading higher on a destroyed house). Pooled = mean of the 7 per-fire AUCs (fires weighted
equally); its sign is the side of 0.5 it sits on, and "same sign" counts the fires on that side. Oriented AUC = the
pooled AUC turned so that above 0.5 means it ranks. Leave-one-fire-out: the sign is taken from the other six fires and
the held-out fire is scored with it. Gate: physlib.residuals.gate (gridzip-lab, imported as a library) on the
inside-perimeter residual table, y = S1 p - destroyed, group = fire x 500 m map tile, bucket DEV.
"""
import json, math, os, sys
import numpy as np

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
import a52_score as A52  # noqa: E402
import a41_score as A41  # noqa: E402
import exp002_reach_split as E2  # noqa: E402  (final perimeter reader)

READ = ["lit_share", "arrival_h", "flame_kw_m", "n100", "edge_in_m", "road_m", "stream_m", "canopy30", "burn90"]
MODEL = {"lit_share", "arrival_h", "flame_kw_m"}
UNITS = dict(lit_share="share", arrival_h="h", flame_kw_m="kW/m", n100="buildings", edge_in_m="m", road_m="m", stream_m="m", canopy30="%", burn90="share")
SOURCE = dict(lit_share="M5 runs", arrival_h="M5 runs", flame_kw_m="not saved", n100="M5 buildings.npz", edge_in_m="final.geojson",
              road_m="TIGER primary roads", stream_m="NHD flowlines (named)", canopy30="LANDFIRE CC", burn90="LANDFIRE FBFM40")


def window_mean(a, r, c, k):
    ny, nx = a.shape; out = np.zeros(len(r)); cnt = np.zeros(len(r))
    for dr in range(-k, k + 1):
        for dc in range(-k, k + 1):
            rr, cc = r + dr, c + dc; ok = (rr >= 0) & (rr < ny) & (cc >= 0) & (cc < nx)
            out[ok] += a[rr[ok], cc[ok]]; cnt[ok] += 1
    return out, cnt


def line_dist(path, crs, px, py, named=False):
    import geopandas as gpd, shapely
    if not os.path.exists(path):
        return None, "file missing"
    g = gpd.read_file(path)
    if named:
        g = g[g["gnis_name"].notna() & (g["gnis_name"].astype(str).str.strip() != "")]
    if len(g) == 0:
        return None, "no features in the fire's box"
    u = shapely.union_all(g.to_crs(crs).geometry.values)
    return shapely.distance(shapely.points(px, py), u), None


def one_fire(fz, data, runs):
    import shapely
    from scipy.spatial import cKDTree
    ctx = A52.FireCtx(fz, data); run = A52.m5_run(fz, runs); ks, A, idx = A52.arrivals(run)
    h = ctx.houses(run, idx, A, data); f = ctx.fire
    geom = E2.final_geom(ctx, data)
    px = h["bx"] + f.left + 0.5 * f.cell; py = h["by"] + f.bottom + 0.5 * f.cell
    ins = shapely.contains(geom, shapely.points(px, py))
    bx, by, px, py = h["bx"][ins], h["by"][ins], px[ins], py[ins]
    y = h["y"][ins]; lit = h["lit"][ins]
    r = np.clip(((by + 0.5 * f.cell) // f.res).astype(int), 0, f.ny30 - 1); c = np.clip(((bx + 0.5 * f.cell) // f.res).astype(int), 0, f.nx30 - 1)
    R = {}; miss = {}
    R["lit_share"] = lit
    arr = np.mean([np.where(X[r, c] <= ctx.T, X[r, c], ctx.T) for X in A], 0) / 60.0; R["arrival_h"] = arr
    miss["flame_kw_m"] = "flame intensity at arrival is not saved in the M5 runs"
    b = np.load(os.path.join(run, "buildings.npz"), allow_pickle=True)
    R["n100"] = np.array([len(v) for v in cKDTree(np.c_[b["x"], b["y"]]).query_ball_point(np.c_[bx, by], 100.0)], float)
    if fz in A52.CAL:                        # calibration fires: the house is itself one of the model's buildings
        R["n100"] -= 1
    else:                                    # record points: drop the joined model building (within 15 m) when there is one
        dd, _ = cKDTree(np.c_[b["x"], b["y"]]).query(np.c_[bx, by], distance_upper_bound=15.0); R["n100"] -= np.isfinite(dd)
    R["edge_in_m"] = shapely.distance(shapely.points(px, py), geom.boundary)
    for k, path, named in (("road_m", os.path.join(data, ctx.cfg["folder"], "roads", "tiger_primaryroads.gpkg"), False),
                           ("stream_m", os.path.join(data, ctx.cfg["folder"], "nhd", "nhd_flowline.geojson"), True)):
        v, why = line_dist(path, f.crs, px, py, named)
        if v is None: miss[k] = why
        else: R[k] = v
    s, n = window_mean(f.cc.astype(float), r, c, 1); R["canopy30"] = s / n
    burn = (f.fuel > 100).astype(float); s, n = window_mean(burn, r, c, 3); R["burn90"] = (s - burn[r, c]) / (n - 1)
    p = np.clip(A52.S * lit, 0.005, 0.995)
    auc = {k: (A41.auc(y, R[k]) if k in R and 0 < y.sum() < len(y) and np.std(R[k]) > 0 else None) for k in READ}
    tile = (np.floor(px / 500).astype(int).astype(str).astype(object) + "_" + np.floor(py / 500).astype(int).astype(str).astype(object))
    return dict(run=os.path.basename(run), n_inside=int(len(y)), destroyed=int(y.sum()), auc=auc, missing=miss,
                medians={k: float(np.median(R[k])) for k in R}), dict(R=R, y=y, p=p, tile=tile)


def main():
    a = sys.argv[1:]; data, runs, out = a[:3]; os.makedirs(out, exist_ok=True)
    gz = os.path.expanduser(a[a.index("--gridzip") + 1] if "--gridzip" in a else "~/firesim_ws/gridzip-resid")
    res = dict(experiment="FireSim/EXP-2026-003", fires={}, missing_runs=[]); rows = {}
    for fz in A52.DEV:
        if not os.path.isdir(A52.m5_run(fz, runs)):
            res["missing_runs"].append(fz); continue
        res["fires"][fz], rows[fz] = one_fire(fz, data, runs); print(fz, "inside", res["fires"][fz]["n_inside"], {k: (None if v is None else round(v, 3)) for k, v in res["fires"][fz]["auc"].items()}, flush=True)
    F = list(res["fires"])
    summ = {}
    for k in READ:
        v = {f: res["fires"][f]["auc"][k] for f in F if res["fires"][f]["auc"][k] is not None}
        if not v:
            summ[k] = dict(fires=0); continue
        m = float(np.mean(list(v.values()))); sgn = 1 if m >= 0.5 else -1
        same = sum(1 for x in v.values() if (x - 0.5) * sgn > 0)
        lofo = {}
        for f in v:
            o = [x for g, x in v.items() if g != f]; s_ = 1 if (np.mean(o) if o else 0.5) >= 0.5 else -1
            lofo[f] = v[f] if s_ > 0 else 1 - v[f]
        summ[k] = dict(fires=len(v), pooled_auc=m, oriented_auc=m if sgn > 0 else 1 - m, sign="+" if sgn > 0 else "-", same_sign=same,
                       lofo_auc=lofo, lofo_ge_060=sum(1 for x in lofo.values() if x >= 0.60))
    res["summary"] = summ
    # residual table and the gate (physlib from gridzip-lab, as a library)
    import pandas as pd
    D = []
    for f in F:
        q = rows[f]; d = pd.DataFrame({k: q["R"][k] for k in q["R"]}); d["fire"] = f; d["group"] = f + ":" + pd.Series(q["tile"]).astype(str)
        d["destroyed"] = q["y"]; d["p_s1"] = q["p"]; d["resid"] = q["p"] - q["y"]; D.append(d)
    D = pd.concat(D, ignore_index=True)
    sys.path.insert(0, gz); from physlib import residuals as RS
    import subprocess
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO, capture_output=True, text=True).stdout.strip()
    gate_cols = [k for k in READ if k in D.columns and k not in ("lit_share",) and D[k].notna().all()]
    part_cols = [k for k in READ if k in D.columns and k not in gate_cols and k != "lit_share"]
    meta = dict(engine="FireSim", commit=commit or "unknown", run="M5 saved runs (a52_score.m5_run), population B inside the final perimeter",
                bucket="DEV", y="resid", y_def="model minus observed: S1 p (0.7121 x lit share, clipped 0.005-0.995) minus destroyed (0/1)", unit="probability",
                obs="destroyed", pred="p_s1", groups="group",
                inputs={k: dict(unit=UNITS[k], meaning=SOURCE[k] + (" (observed outline; a forecast would need the model's own)" if k == "edge_in_m" else ""), uses_obs=False, cap=None)
                        for k in gate_cols})
    tp = os.path.join(out, "residuals_inside.csv"); D.to_csv(tp, index=False)
    json.dump(dict(schema=RS.SCHEMA, **meta), open(RS.meta_path(tp), "w"), indent=1)
    bad = RS.check(tp); res["residual_table"] = dict(path=os.path.basename(tp), check=bad or "ok", gate_inputs=gate_cols,
                                                    left_out_of_gate={k: "missing on some fires" for k in part_cols})
    g = RS.gate(RS.load(tp)) if not bad else None; res["gate"] = g
    if g:
        print("gate:", {k: (round(v["rho"], 3), round(v["fam_p"], 4), v["status"]) for k, v in g["inputs"].items()}, "planted", g.get("planted_power"), flush=True)
    # pass line (proposal item 4)
    leads = []
    for k, s in summ.items():
        if k in MODEL or not s.get("fires"):
            continue
        gk = (g or {}).get("inputs", {}).get(k)
        ok = dict(pooled=s["oriented_auc"] >= 0.65, sign=s["same_sign"] >= 5, gate=bool(gk and gk["fam_p"] <= 0.05) and bool(g and (g.get("planted_power") or 0) >= 0.6),
                  lofo=s["lofo_ge_060"] >= 5)
        s["pass"] = ok
        if all(ok.values()):
            leads.append(k)
    res["leads"] = leads
    res["verdict"] = ("lead(s): " + ", ".join(leads) + " -> short proposal for a house-rule switch") if leads else "no lead -> H4 dropped as the next lever; house rule waits for better inputs (town fuel map)"
    json.dump(res, open(os.path.join(out, "score.json"), "w"), indent=1, default=float)
    write_table(res, os.path.join(out, "TABLE.md")); chart(res, os.path.join(out, "inside_ranking.png"))
    print("verdict:", res["verdict"])


def write_table(res, path):
    F = list(res["fires"]); f2 = lambda v: "-" if v is None else f"{v:.3f}"
    L = ["# EXP-2026-003: what ranks house loss inside the final perimeter (DEV, saved M5 runs, population B)", "",
         "AUC = P(reading higher on a destroyed house), per fire; pooled = mean of the fires; '-' = layer missing.", "",
         "| reading | " + " | ".join(f.split("_")[0] for f in F) + " | pooled | oriented | same sign | LOFO >= 0.60 | gate p | gate |",
         "|---" * (len(F) + 7) + "|"]
    g = (res.get("gate") or {}).get("inputs", {})
    for k in READ:
        s = res["summary"][k]
        if not s.get("fires"):
            L.append(f"| {k} | " + " | ".join("-" for _ in F) + " | - | - | - | - | - | missing on every fire |"); continue
        gk = g.get(k)
        L.append(f"| {k} | " + " | ".join(f2(res["fires"][f]["auc"][k]) for f in F) + f" | {s['pooled_auc']:.3f} | {s['oriented_auc']:.3f} ({s['sign']}) | "
                 f"{s['same_sign']}/{s['fires']} | {s['lofo_ge_060']}/{s['fires']} | " + ("-" if not gk else f"{gk['fam_p']:.3f}") + " | " + ("-" if not gk else gk["status"]) + " |")
    G = res.get("gate") or {}
    L += ["", "Houses inside: " + ", ".join(f"{f.split('_')[0]} {res['fires'][f]['n_inside']} ({res['fires'][f]['destroyed']} destroyed)" for f in F),
          "", f"Gate: n {G.get('n')}, groups {G.get('groups')}, planted power {G.get('planted_power')}, bar {G.get('bar')}. {G.get('note') or ''}",
          "Missing layers: " + "; ".join(f"{f.split('_')[0]}: " + ", ".join(f"{k} ({v})" for k, v in res["fires"][f]["missing"].items()) for f in F), "",
          f"Pass line (proposal item 4): {res['verdict']}", ""]
    open(path, "w").write("\n".join(L))


def chart(res, path):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    F = list(res["fires"]); K = [k for k in READ if res["summary"][k].get("fires")]
    fig, ax = plt.subplots(figsize=(12, 6.4)); x = np.arange(len(K)); w = 0.8 / len(F)
    cols = plt.get_cmap("tab10")
    for i, f in enumerate(F):
        v = [res["fires"][f]["auc"][k] for k in K]
        ax.bar(x - 0.4 + (i + 0.5) * w, [np.nan if a is None else a for a in v], w, label=f.replace("_", " "), color=cols(i))
    ax.scatter(x, [res["summary"][k]["pooled_auc"] for k in K], marker="D", color="k", zorder=5, label="pooled (mean of fires)")
    ax.axhline(0.5, color="k", lw=0.9); ax.axhline(0.65, color="crimson", ls="--", lw=1); ax.axhline(0.35, color="crimson", ls="--", lw=1)
    ax.text(len(K) - 0.5, 0.655, "0.65 bar (or 0.35 if the reading runs the other way)", color="crimson", ha="right", fontsize=8)
    ax.set_ylim(0.2, 0.9); ax.set_xticks(x); ax.set_xticklabels(K, fontsize=9)
    ax.set_ylabel("house AUC inside the final perimeter\n(above 0.5: higher reading, more houses lost)")
    ax.set_title("EXP-2026-003: what ranks house loss inside the burned area (7 DEV fires, M5 saved runs, population B)", fontsize=10.5)
    ax.legend(ncol=4, fontsize=8, loc="upper left")
    miss = "; ".join(f"{f.split('_')[0]}: " + ", ".join(res["fires"][f]["missing"]) for f in F if set(res["fires"][f]["missing"]) - {"flame_kw_m"})
    fig.text(0.01, 0.01, "Sources: FireSim M5 runs (8 seeds), USGS/DINS damage records (population B), final perimeters, TIGER primary roads, NHD named flowlines, LANDFIRE CC and FBFM40.\n"
             "Gaps: flame intensity at arrival is not saved (left out on every fire)" + (f"; {miss}" if miss else "") + f". Verdict: {res['verdict']}", fontsize=7.5)
    fig.tight_layout(rect=(0, 0.06, 1, 1)); fig.savefig(path, dpi=150); plt.close(fig)


if __name__ == "__main__":
    main()
