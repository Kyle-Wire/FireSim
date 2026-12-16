"""EXP-2026-002 (experiments/proposed/EXP-2026-002-reach-split.md): is M5's house error on the DEV fires reach or ranking?

python scripts/exp002_reach_split.py <data_root> <runs_root> <out_dir>

Scoring only, saved runs only, no fire run. For each of the 7 DEV fires, the M5 run a52_score.m5_run picks (calibration
fires: the A35 8-seed run in runs/a35_tables; Almeda, Eaton, Palisades: <fire>_M5_72h_ens, 8 seeds, the runs A41/A55 scored):
- houses: A52 population B (a52_score.FireCtx.houses), S1 p = 0.7121 x lit share, bits clipped 0.005-0.995 (A41/A52 bits);
  own-rate bits = bits of the fire's own destroyed share given to every house. excess = house bits - own-rate bits.
  Summed inside vs outside the final perimeter (data/<fire>/perimeters/final.geojson, the file blind_score.damage uses).
  reach share = outside excess / (inside + outside excess); the positive-only and negative parts are reported too.
- house AUC (A41.auc) inside the final perimeter only, and overall.
- model burned km2 outside the final perimeter at 3, 6, 12, 17 h and at the run's end (mean over seeds), and at the end
  which side of the run axis (ignition -> final-perimeter centroid) that outside burn lies on: km2 left / right of the axis.
Self-check: overall S1 bits, own-rate bits and AUC must equal A41's stored M5 numbers where A41 stored them.
"""
import json, math, os, sys
import numpy as np

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
import a52_score as A52  # noqa: E402
import a41_score as A41  # noqa: E402

HOURS = [3, 6, 12, 17]
SIDE_FIRES = ["eaton_2025", "almeda_2020", "palisades_2025"]


def bits_each(y, p):
    p = np.clip(p, 0.005, 0.995); return -(y * np.log2(p) + (1 - y) * np.log2(1 - p))


def final_geom(ctx, data):
    import geopandas as gpd, shapely
    g = gpd.read_file(os.path.join(data, ctx.cfg["folder"], "perimeters", "final.geojson")).to_crs(ctx.fire.crs)
    return shapely.union_all(g.geometry.values)


def final_mask(ctx, geom):
    from rasterio import features
    from rasterio.transform import from_origin
    f = ctx.fire
    m = features.rasterize([(geom, 1)], out_shape=(f.ny30, f.nx30), transform=from_origin(f.left, f.top, f.res, f.res), fill=0, dtype="uint8")
    return m[::-1].astype(bool)          # row 0 = south, as the arrival grids and Fire.perimeters()


def ignition_xy(ctx):
    from pyproj import Transformer
    ig = ctx.cfg["ignition"]
    return Transformer.from_crs("EPSG:4326", ctx.fire.crs, always_xy=True).transform(ig["lon"], ig["lat"])


def one_fire(fz, data, runs):
    import shapely
    ctx = A52.FireCtx(fz, data); run = A52.m5_run(fz, runs); ks, A, idx = A52.arrivals(run)
    h = ctx.houses(run, idx, A, data); f = ctx.fire
    geom = final_geom(ctx, data); fm = final_mask(ctx, geom)
    hx = h["bx"] + f.left + 0.5 * f.cell; hy = h["by"] + f.bottom + 0.5 * f.cell
    inside = shapely.contains(geom, shapely.points(hx, hy))
    y = h["y"]; p = A52.S * h["lit"]; n = len(y)
    b = bits_each(y, p); own = float(np.clip(y.mean(), 0.005, 0.995)); ob = bits_each(y, np.full(n, own)); ex = b - ob
    part = lambda m: dict(n=int(m.sum()), destroyed=int(y[m].sum()), excess_bits_sum=float(ex[m].sum()),
                          excess_pos_sum=float(ex[m][ex[m] > 0].sum()), excess_neg_sum=float(ex[m][ex[m] < 0].sum()),
                          bits_mean=float(b[m].mean()) if m.any() else None, mean_p=float(np.clip(p[m], .005, .995).mean()) if m.any() else None,
                          auc=A41.auc(y[m], p[m]) if 0 < y[m].sum() < m.sum() else None)
    ins, out = part(inside), part(~inside)
    tot = ins["excess_bits_sum"] + out["excess_bits_sum"]; pos = ins["excess_pos_sum"] + out["excess_pos_sum"]
    houses = dict(n=n, destroyed=int(y.sum()), S1_bits=float(b.mean()), own_rate_bits=float(ob.mean()), auc=A41.auc(y, p),
                  excess_bits_sum=float(ex.sum()), excess_per_building=float(ex.mean()), inside=ins, outside=out,
                  reach_share=out["excess_bits_sum"] / tot if tot != 0 else None,
                  reach_share_pos_only=out["excess_pos_sum"] / pos if pos > 0 else None)
    # burned area outside the final perimeter
    T = ctx.T; km2 = ctx.km2; burn = {}
    for hr in HOURS + ["end"]:
        t = T if hr == "end" else hr * 60.0
        if hr != "end" and t > T + 1e-6:
            burn[str(hr)] = None; continue
        ms = [X <= t for X in A]
        burn[str(hr)] = dict(outside_km2=float(np.mean([(m & ~fm).sum() for m in ms]) * km2),
                             inside_km2=float(np.mean([(m & fm).sum() for m in ms]) * km2))
    final_km2 = float(fm.sum() * km2)
    # side of the run axis (at the end): axis from ignition to the final perimeter's centroid
    ix, iy = ignition_xy(ctx); cx, cy = geom.centroid.x, geom.centroid.y; vx, vy = cx - ix, cy - iy
    rr, cc = np.mgrid[0:f.ny30, 0:f.nx30]
    gx = f.left + (cc + 0.5) * f.res; gy = f.bottom + (rr + 0.5) * f.res
    left = (vx * (gy - iy) - vy * (gx - ix)) > 0
    outs = [(X <= T) & ~fm for X in A]
    side = dict(axis_bearing_deg=float((math.degrees(math.atan2(vx, vy)) + 360) % 360), axis_km=float(math.hypot(vx, vy) / 1000),
                left_km2=float(np.mean([(o & left).sum() for o in outs]) * km2), right_km2=float(np.mean([(o & ~left).sum() for o in outs]) * km2))
    return dict(run=os.path.basename(run), seeds=ks, run_hours=T / 60.0, final_km2=final_km2, houses=houses, burned_by_hour=burn, side_at_end=side)


def self_check(fz, r):
    p = os.path.join(REPO, "results", "a41", "score", f"{fz}.json")
    if not os.path.exists(p):
        return None
    s = json.load(open(p)).get("M5")
    if not s:
        return None
    h = r["houses"]; pairs = dict(n=(h["n"], s["n"]), house_bits=(h["S1_bits"], s["house_bits"]), own_rate_bits=(h["own_rate_bits"], s["own_rate_bits"]), auc=(h["auc"], s["auc"]))
    return {k: dict(here=a, a41=b, equal=bool(abs(a - b) <= 1e-9 * max(1.0, abs(b)))) for k, (a, b) in pairs.items()}


def table(res):
    L = ["# EXP-2026-002: reach vs ranking split of M5's house error (DEV fires, saved runs, S1, population B)", "",
         "Excess = house bits minus the fire's own-rate bits, summed per house (bits). Reach share = outside / (inside + outside) excess.",
         "Outside = houses and burned area outside the final perimeter. AUC from A41.auc. Burned km2 are 8-seed means.", "",
         "| fire | houses (in / out) | destroyed (in / out) | excess in | excess out | reach share | reach share (pos. only) | AUC in | AUC all |",
         "|---|---|---|---|---|---|---|---|---|"]
    fmt = lambda v, d=3: "n/a" if v is None else f"{v:.{d}f}"
    for fz, r in res["fires"].items():
        h = r["houses"]; i, o = h["inside"], h["outside"]
        L.append(f"| {fz} | {i['n']} / {o['n']} | {i['destroyed']} / {o['destroyed']} | {i['excess_bits_sum']:.0f} | {o['excess_bits_sum']:.0f} | "
                 f"{fmt(h['reach_share'], 2)} | {fmt(h['reach_share_pos_only'], 2)} | {fmt(i['auc'])} | {fmt(h['auc'])} |")
    L += ["", "Model burned km2 outside the final perimeter (inside in brackets); final perimeter km2; n/a = after the run ends.", "",
          "| fire | run h | final km2 | 3 h | 6 h | 12 h | 17 h | end | left of axis (end) | right of axis (end) |", "|---|---|---|---|---|---|---|---|---|---|"]
    for fz, r in res["fires"].items():
        cells = [("n/a" if r["burned_by_hour"][k] is None else f"{r['burned_by_hour'][k]['outside_km2']:.1f} ({r['burned_by_hour'][k]['inside_km2']:.1f})") for k in ["3", "6", "12", "17", "end"]]
        s = r["side_at_end"]
        L.append(f"| {fz} | {r['run_hours']:.0f} | {r['final_km2']:.1f} | " + " | ".join(cells) + f" | {s['left_km2']:.1f} | {s['right_km2']:.1f} |")
    L += ["", f"Pass line (proposal item 4): {res['verdict']}", "", f"A41 self-check: {res['self_check_summary']}", ""]
    return "\n".join(L)


def chart(res, path):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    F = list(res["fires"]); x = np.arange(len(F)); w = 0.38
    ins = [res["fires"][f]["houses"]["inside"]["excess_bits_sum"] / 1000 for f in F]; out = [res["fires"][f]["houses"]["outside"]["excess_bits_sum"] / 1000 for f in F]
    fig, ax = plt.subplots(figsize=(11, 6.2))
    ax.bar(x - w / 2, ins, w, label="houses inside the final perimeter (ranking)", color="#3b6ea5")
    ax.bar(x + w / 2, out, w, label="houses outside the final perimeter (reach)", color="#d9822b")
    ax.axhline(0, color="k", lw=0.8); lo_, hi_ = ax.get_ylim(); ax.set_ylim(lo_, hi_ + 0.15 * (hi_ - lo_))
    for i, f in enumerate(F):
        rs = res["fires"][f]["houses"]["reach_share"]
        ax.text(i, max(ins[i], out[i], 0) + 0.02 * max(max(ins), max(out)), "reach share\n" + ("n/a" if rs is None else f"{rs:.2f}"), ha="center", fontsize=8.5)
    ax.set_xticks(x); ax.set_xticklabels([f.replace("_", " ") for f in F], fontsize=9)
    ax.set_ylabel("excess house bits, thousands\n(model minus own-rate bits, summed over houses)")
    ax.set_title("EXP-2026-002: where M5's house error sits on the 7 DEV fires (above 0 = worse than guessing the fire's own loss rate)", fontsize=10.5)
    ax.legend(loc="upper left", fontsize=9)
    gaps = [f for f in F if res["fires"][f]["houses"]["outside"]["n"] == 0]
    fig.text(0.01, 0.01, "Source: FireSim saved M5 runs (a52_score.m5_run; 8 seeds), A52 population B houses, S1 p = 0.7121 x lit share, bits clipped 0.005-0.995; "
             "final perimeters data/<fire>/perimeters/final.geojson.\nScoring only, no new fire runs. DEV fires only (exploration). "
             + "A reach share outside 0-1 means the two parts have opposite signs (one side beats the own rate). "
             + ("Data gaps: no houses outside the perimeter on " + ", ".join(gaps) + "." if gaps else "Data gaps: none; all 7 fires' saved runs present."), fontsize=7.5)
    fig.tight_layout(rect=(0, 0.06, 1, 1)); fig.savefig(path, dpi=150); plt.close(fig)


def main():
    data, runs, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
    res = dict(experiment="FireSim/EXP-2026-002", fires={}, missing=[])
    for fz in A52.DEV:
        run = A52.m5_run(fz, runs)
        if not os.path.isdir(run):
            res["missing"].append(fz); print(fz, "saved run missing:", run, flush=True); continue
        r = one_fire(fz, data, runs); r["a41_self_check"] = self_check(fz, r); res["fires"][fz] = r
        print(f"{fz}: reach share {r['houses']['reach_share']}, AUC in {r['houses']['inside']['auc']}", flush=True)
    chk = [(f, k) for f, r in res["fires"].items() if r["a41_self_check"] for k, v in r["a41_self_check"].items() if not v["equal"]]
    nchk = sum(1 for r in res["fires"].values() if r["a41_self_check"])
    res["self_check_summary"] = f"{nchk} fires checked, " + ("all equal" if not chk else f"MISMATCH {chk}")
    over = [f for f in SIDE_FIRES if f in res["fires"]]; rs = [res["fires"][f]["houses"]["reach_share"] for f in over]
    hi = sum(1 for v in rs if v is not None and v >= 2 / 3); lo = sum(1 for v in rs if v is not None and v < 1 / 3)
    v = "reach (spread location first)" if hi >= 2 else "ranking (house rule first)" if lo >= 2 else "both (in between)"
    if all(v_ is not None and v_ < 0.2 for v_ in rs):
        v += "; drop the reach framing (under 20 % outside on all three)"
    res["verdict"] = f"{v}: reach share Eaton/Almeda/Palisades = " + ", ".join(f"{f.split('_')[0]} {x:.2f}" if x is not None else f"{f} n/a" for f, x in zip(over, rs))
    json.dump(res, open(os.path.join(out, "score.json"), "w"), indent=1)
    open(os.path.join(out, "TABLE.md"), "w").write(table(res)); chart(res, os.path.join(out, "reach_split.png"))
    print("self-check:", res["self_check_summary"]); print("verdict:", res["verdict"])


if __name__ == "__main__":
    main()
