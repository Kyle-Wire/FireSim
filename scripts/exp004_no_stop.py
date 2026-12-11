"""EXP-2026-004 (experiments/proposed/EXP-2026-004-no-stop.md): is the model's late over-burn after the wind event (no stop)
or under strong modelled wind (wind input)?

python scripts/exp004_no_stop.py <data_root> <runs_root> <out_dir>

Scoring only. Saved M5 runs (a52_score.m5_run, 8 seeds) of Eaton, Almeda, Palisades and the controls Marshall, East
Troublesome, Camp (Tubbs too, as a seventh). Each run's own forcing: data/<fire>/weather/hrrr_f00.npz, read through
Fire.use_hrrr / Fire._hrrr_at exactly as run_fire.py reads it (gust share 0, the runs' setting), interpolated in space
(LinearNDInterpolator on the HRRR points) and to the middle of the fire hour. Reported speed is the HRRR 10 m speed (the
model's 20-ft wind x 1.15, the factor _hrrr_at divides by); RH is HRRR 2 m RH interpolated the same way.
For every 30 m cell outside the final perimeter (data/<fire>/perimeters/final.geojson) that a seed burns: its burn hour
(arrival), the 10 m speed and RH at that cell and hour. Area = mean over seeds (km2). Bands: hour <= 17 / > 17;
wind < 5, 5-10, >= 10 m/s; RH < 20, 20-40, > 40 %. Flame intensity at burn: not saved by the M5 runs (missing).
Also read from each run's result.json: hold_from, the hour M5's own held-edge rule (A24 H3) starts.
"""
import json, os, sys
import numpy as np

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
import a52_score as A52  # noqa: E402
import exp002_reach_split as E2  # noqa: E402

FIRES = ["eaton_2025", "almeda_2020", "palisades_2025", "marshall_2021", "east_troublesome_2020", "camp_2018", "tubbs_2017"]
WB = [(0, 5, "<5"), (5, 10, "5-10"), (10, 1e9, ">=10")]
RB = [(0, 20, "<20"), (20, 40, "20-40"), (40, 1e9, ">40")]
HB = ["<=17h", ">17h"]


def one_fire(fz, data, runs):
    from scipy.interpolate import LinearNDInterpolator  # noqa: F401  (used inside Fire.use_hrrr)
    ctx = A52.FireCtx(fz, data); run = A52.m5_run(fz, runs); ks, A, idx = A52.arrivals(run); f = ctx.fire
    f.use_hrrr(gust_share=0.0); H = f._hrrr
    rh = np.load(os.path.join(f.dir, "weather", "hrrr_f00.npz"))["rh"]
    fm = E2.final_mask(ctx, E2.final_geom(ctx, data)); T = ctx.T; km2 = ctx.km2; ns = len(A)
    rr = {}; cell = {}
    for s, X in enumerate(A):                                  # burned outside the perimeter, per hour
        m = (X <= T) & ~fm; r, c = np.nonzero(m); hr = np.floor(X[r, c] / 60.0).astype(int)
        for h in np.unique(hr):
            k = hr == h; rr.setdefault(int(h), []).append((r[k], c[k]))
    wind_h, rh_h = {}, {}
    cube = np.zeros((2, 3, 3)); total = 0.0; byhour = {}
    for h, parts in sorted(rr.items()):
        r = np.concatenate([p[0] for p in parts]); c = np.concatenate([p[1] for p in parts])
        GX = c * f.res + 0.5 * (f.res - f.cell); GY = r * f.res + 0.5 * (f.res - f.cell)       # 30 m cell centre in solver x, y
        ue, vn = f._hrrr_at(h, GX, GY); sp = np.hypot(ue, vn) * 1.15                           # 20 ft -> 10 m (gust share 0)
        t = H["lead"] + h + 0.5; k = int(np.clip(np.floor(t), 0, len(rh) - 2)); w = float(np.clip(t - k, 0.0, 1.0))
        H["tri"].values = ((1 - w) * rh[k] + w * rh[k + 1]).ravel()[:, None].astype(np.float64); q = H["tri"](GX, GY)
        a = km2 / ns; hb = 0 if h < 17 else 1                 # burn hour h means arrival in [h, h+1): <= 17 h is h < 17
        for i, (lo, hi, _) in enumerate(WB):
            for j, (lo2, hi2, _) in enumerate(RB):
                cube[hb, i, j] += float(((sp >= lo) & (sp < hi) & (q >= lo2) & (q < hi2)).sum() * a)
        total += len(r) * a; byhour[h] = dict(km2=len(r) * a, wind_med=float(np.nanmedian(sp)), rh_med=float(np.nanmedian(q)))
    res = json.load(open(os.path.join(run, "result.json")))
    late = cube[1].sum(); early = cube[0].sum()
    sh = lambda C, i: float(C[i].sum() / C.sum()) if C.sum() > 0 else None
    return dict(run=os.path.basename(run), seeds=ks, run_hours=T / 60.0, hold_from_h=res.get("hold_from"), outside_km2=total,
                early_km2=float(early), late_km2=float(late),
                late_wind_share={b[2]: sh(cube[1].sum(1), i) for i, b in enumerate(WB)}, early_wind_share={b[2]: sh(cube[0].sum(1), i) for i, b in enumerate(WB)},
                late_rh_share={b[2]: sh(cube[1].sum(0), j) for j, b in enumerate(RB)}, early_rh_share={b[2]: sh(cube[0].sum(0), j) for j, b in enumerate(RB)},
                cube_km2={HB[a]: {WB[i][2]: {RB[j][2]: float(cube[a, i, j]) for j in range(3)} for i in range(3)} for a in range(2)},
                by_hour=byhour, flame="not saved by the M5 runs: missing")


def main():
    data, runs, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
    R = dict(experiment="FireSim/EXP-2026-004", fires={}, missing=[])
    for fz in FIRES:
        if not os.path.isdir(A52.m5_run(fz, runs)) or not os.path.exists(os.path.join(data, fz, "weather", "hrrr_f00.npz")):
            R["missing"].append(fz); continue
        R["fires"][fz] = one_fire(fz, data, runs); x = R["fires"][fz]
        print(fz, f"outside {x['outside_km2']:.1f} km2 (late {x['late_km2']:.1f}), late wind {x['late_wind_share']}, hold_from {x['hold_from_h']}", flush=True)
    e = R["fires"]["eaton_2025"]["late_wind_share"]; o = [R["fires"][f]["late_wind_share"]["<5"] for f in ("almeda_2020", "palisades_2025")]
    h3 = (e["<5"] or 0) >= 0.60 and any((v or 0) >= 0.50 for v in o); h2 = (e[">=10"] or 0) >= 0.50
    R["verdict"] = ("H3 lead (stop process)" if h3 else "H2 lead (wind input)" if h2 else "neither: report the split, drop both framings for Eaton") + \
        f" -- Eaton late <5 m/s {e['<5']:.2f}, >=10 m/s {e['>=10']:.2f}; Almeda late <5 {o[0]:.2f}; Palisades late <5 {o[1]:.2f}"
    json.dump(R, open(os.path.join(out, "score.json"), "w"), indent=1)
    table(R, os.path.join(out, "TABLE.md")); chart(R, os.path.join(out, "no_stop.png")); print("verdict:", R["verdict"])


def table(R, path):
    p = lambda v: "-" if v is None else f"{100 * v:.0f} %"
    L = ["# EXP-2026-004: wind and humidity under M5's burn outside the final perimeter (saved runs, own HRRR forcing)", "",
         "Area = mean over 8 seeds. Wind = HRRR 10 m speed at the cell and hour; RH = HRRR 2 m RH. Late = burned after 17 h.", "",
         "| fire | run h | hold_from h (M5 H3 rule) | outside km2 <=17 h | outside km2 >17 h | late <5 m/s | late 5-10 | late >=10 | late RH <20 | late RH 20-40 | late RH >40 | early <5 m/s | early >=10 |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for f, x in R["fires"].items():
        lw, lr, ew = x["late_wind_share"], x["late_rh_share"], x["early_wind_share"]
        L.append(f"| {f} | {x['run_hours']:.0f} | {x['hold_from_h']} | {x['early_km2']:.1f} | {x['late_km2']:.1f} | {p(lw['<5'])} | {p(lw['5-10'])} | {p(lw['>=10'])} | "
                 f"{p(lr['<20'])} | {p(lr['20-40'])} | {p(lr['>40'])} | {p(ew['<5'])} | {p(ew['>=10'])} |")
    L += ["", "Flame intensity at burn: not saved by the M5 runs (missing on every fire). Missing fires: " + (", ".join(R["missing"]) or "none"), "",
          f"Pass line (proposal item 4): {R['verdict']}", ""]
    open(path, "w").write("\n".join(L))


def chart(R, path):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    F = list(R["fires"]); fig, axs = plt.subplots(1, len(F), figsize=(16, 6.2), sharey=False)
    wc = {"<5": "#9ecae1", "5-10": "#4292c6", ">=10": "#08306b"}; hatch = {"<20": "", "20-40": "//", ">40": ".."}
    for ax, f in zip(axs, F):
        x = R["fires"][f]; base = np.zeros(2)
        for wl in ["<5", "5-10", ">=10"]:
            for rl in ["<20", "20-40", ">40"]:
                v = np.array([x["cube_km2"][hb][wl][rl] for hb in HB])
                ax.bar([0, 1], v, bottom=base, color=wc[wl], hatch=hatch[rl], edgecolor="white", lw=0.4); base += v
        ax.set_xticks([0, 1]); ax.set_xticklabels(["<= 17 h", "> 17 h"], fontsize=8)
        hf = f"held-edge rule from {x['hold_from_h']} h" if x["hold_from_h"] is not None else "no held-edge rule in this run"
        ax.set_title(f"{f.replace('_', ' ')}\n{hf}", fontsize=8.5); ax.tick_params(labelsize=7.5)
    axs[0].set_ylabel("model km2 burned outside the real final perimeter\n(mean of 8 seeds)")
    from matplotlib.patches import Patch
    hl = [Patch(facecolor=wc[k], label=f"10 m wind {k} m/s") for k in wc] + [Patch(facecolor="white", edgecolor="grey", hatch=hatch[k], label=f"RH {k} %") for k in hatch]
    fig.legend(handles=hl, loc="upper center", ncol=6, fontsize=8, bbox_to_anchor=(0.5, 0.94))
    fig.suptitle("EXP-2026-004: under what wind and humidity does M5 burn outside the real perimeter, before and after 17 h?", fontsize=11)
    fig.text(0.01, 0.01, "Sources: FireSim saved M5 runs (8 seeds); each run's own HRRR analysis (data/<fire>/weather/hrrr_f00.npz, 10 m wind, 2 m RH, read as the model reads it); "
             "final perimeters data/<fire>/perimeters/final.geojson.\nGaps: flame intensity at burn not saved. Runs end at 14 h (Marshall), 24 h (Camp), 43-44 h (ET, Tubbs), 72 h (Eaton, Almeda, Palisades). "
             f"Verdict: {R['verdict']}", fontsize=7.3)
    fig.tight_layout(rect=(0, 0.07, 1, 0.9)); fig.savefig(path, dpi=150); plt.close(fig)


if __name__ == "__main__":
    main()
