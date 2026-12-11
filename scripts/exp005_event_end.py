"""EXP-2026-005 (experiments/proposed/EXP-2026-005-event-end.md): does M5's wind-event end come too late?

python scripts/exp005_event_end.py <data_root> <runs_root> <out_dir>

Scoring only, nothing fetched. Per fire:
(a) cut hours. "M5": wind_event.cut_hour (imported) on the HRRR 20-ft box mean, as run_fire.py computes it (the run's own
    hold_from from result.json is shown beside it). "HRRR >=6h": same running mean, first hour after the peak from which it
    stays under half the peak for at least 6 hours (or to the window's end if fewer remain). "station <id>": cut_hour on
    that station's hourly speed (firesim.weather.read_station + hourly, as Fire reads the config's stations); "station
    median": cut_hour on the hourly median over the stations. Station hours with no reading are filled by hourly() from the
    nearest reading; each station's share of hours with a real reading is reported.
(b) from the saved M5 arrival maps (8 seeds): km2 outside / inside the final perimeter first burned in [alt cut, M5 cut).
    An upper bound on what an earlier hold could save, not a model run. Late outside burn = outside, burned from 17 h.
"""
import json, os, sys
from datetime import timedelta
import numpy as np

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
import a52_score as A52  # noqa: E402
import exp002_reach_split as E2  # noqa: E402
from wind_event import cut_hour  # noqa: E402
from firesim.real import Fire  # noqa: E402
from firesim import weather as wx  # noqa: E402

FIRES = ["eaton_2025", "almeda_2020", "palisades_2025", "marshall_2021", "tubbs_2017", "east_troublesome_2020", "camp_2018"]
TARGET = ["eaton_2025", "almeda_2020", "palisades_2025"]; CONTROL = ["marshall_2021", "tubbs_2017", "east_troublesome_2020"]


def cut6(series, k=6):
    _, run, pk = cut_hour(series); half = 0.5 * run[pk]; n = len(run)
    for h in range(pk + 1, n):
        if np.all(run[h:min(n, h + k)] < half):
            return h
    return n


def one_fire(fz, data, runs):
    cfgp = A52.cfg_path(fz); fire = Fire(cfgp, data, 30.0); fire.use_hrrr(gust_share=0.0)
    box = [float(fire.wind(h)[0].mean()) for h in range(fire.hours)]
    m5, run3, pk = cut_hour(box)
    cuts = {"M5 (HRRR box)": m5, "HRRR box >=6h": cut6(box)}
    st = {}; series = []
    for s in fire.cfg.get("stations", []):
        name = os.path.basename(s["file"]).split("_")[1].split(".")[0] if "_" in os.path.basename(s["file"]) else s["file"]
        p = os.path.join(fire.dir, s["file"])
        if not os.path.exists(p):
            st[name] = dict(missing=True); continue
        rows = wx.read_station(p, s["kind"])
        have = {int((r[0] - fire.t0) / timedelta(hours=1)) for r in rows if r[0] >= fire.t0 and np.isfinite(r[1])}
        cov = len([h for h in have if 0 <= h < fire.hours]) / fire.hours
        H = wx.hourly(rows, fire.t0, fire.hours); sp = np.hypot(H[:, 0], H[:, 1])
        if not np.isfinite(sp).all() or cov == 0:
            st[name] = dict(missing=False, coverage=cov, cut=None, note="no usable speed"); continue
        c, _, spk = cut_hour(sp); st[name] = dict(missing=False, coverage=round(cov, 2), cut=int(c), peak_hour=int(spk)); cuts[f"station {name}"] = int(c)
        if cov >= 0.5:
            series.append(sp)
    if series:
        cuts["station median"] = int(cut_hour(np.median(np.array(series), 0))[0]); med = np.median(np.array(series), 0)
    else:
        med = None
    # gap burn from the saved M5 runs
    ctx = A52.FireCtx(fz, data); run = A52.m5_run(fz, runs); ks, A, idx = A52.arrivals(run)
    fm = E2.final_mask(ctx, E2.final_geom(ctx, data)); km2 = ctx.km2; T = ctx.T
    res = json.load(open(os.path.join(run, "result.json")))
    late_out = float(np.mean([((X >= 17 * 60) & (X <= T) & ~fm).sum() for X in A]) * km2)
    inside_all = float(np.mean([((X <= T) & fm).sum() for X in A]) * km2)
    gaps = {}
    for k, c in cuts.items():
        if c >= m5:
            gaps[k] = dict(cut=int(c), earlier_h=int(m5 - c), outside_km2=0.0, inside_km2=0.0); continue
        lo, hi = c * 60.0, m5 * 60.0
        o = float(np.mean([((X >= lo) & (X < hi) & ~fm).sum() for X in A]) * km2); i = float(np.mean([((X >= lo) & (X < hi) & fm).sum() for X in A]) * km2)
        gaps[k] = dict(cut=int(c), earlier_h=int(m5 - c), outside_km2=o, inside_km2=i,
                       outside_share_of_late=o / late_out if late_out > 0 else None, inside_share_of_inside=i / inside_all if inside_all > 0 else None)
    return dict(run=os.path.basename(run), hours=fire.hours, hold_from_run=res.get("hold_from"), m5_cut=int(m5), peak_hour=int(pk),
                box_mean_20ft=[round(v, 2) for v in box], running3=[round(float(v), 2) for v in run3], station_median=None if med is None else [round(float(v), 2) for v in med],
                stations=st, late_outside_km2=late_out, inside_km2=inside_all, alternatives=gaps)


def verdict(R):
    kinds = sorted({k for f in R["fires"].values() for k in f["alternatives"] if not k.startswith("M5")})
    out = {}
    for k in kinds:
        ok = {}
        for f in TARGET:
            g = R["fires"].get(f, {}).get("alternatives", {}).get(k)
            ok[f] = bool(g and g["earlier_h"] >= 8 and (g.get("outside_share_of_late") or 0) >= 0.40 and (g.get("inside_share_of_inside") if g.get("inside_share_of_inside") is not None else 1) <= 0.10)
        ctrl = {f: (R["fires"][f]["alternatives"][k]["earlier_h"] if k in R["fires"].get(f, {}).get("alternatives", {}) else None) for f in CONTROL}
        cok = all(v is not None and abs(v) <= 3 for v in ctrl.values())
        out[k] = dict(target=ok, control_shift_h=ctrl, controls_ok=cok, lead=bool(ok["eaton_2025"] and (ok["almeda_2020"] or ok["palisades_2025"]) and cok))
    leads = [k for k, v in out.items() if v["lead"]]
    return out, ("lead: " + ", ".join(leads) + " -> sandbox case, then a 4-seed fast-loop row (own short proposal)") if leads else \
        "no lead -> drop the event-end framing; the late over-burn points at fuel moisture/curing or suppression (no data in this model)"


def main():
    data, runs, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
    R = dict(experiment="FireSim/EXP-2026-005", fires={})
    for fz in FIRES:
        R["fires"][fz] = x = one_fire(fz, data, runs)
        print(fz, "M5 cut", x["m5_cut"], "run hold_from", x["hold_from_run"], {k: (v["cut"], round(v["outside_km2"], 1), round(v["inside_km2"], 1)) for k, v in x["alternatives"].items()}, flush=True)
    R["by_alternative"], R["verdict"] = verdict(R)
    json.dump(R, open(os.path.join(out, "score.json"), "w"), indent=1)
    table(R, os.path.join(out, "TABLE.md")); chart(R, os.path.join(out, "event_end.png")); print("verdict:", R["verdict"])


def table(R, path):
    pc = lambda v: "-" if v is None else f"{100 * v:.0f} %"
    L = ["# EXP-2026-005: is M5's wind-event end (held-edge start) too late? (saved runs, HRRR and station records on disk)", "",
         "Gap = first burned between the alternative cut and M5's cut (8-seed mean, km2): an upper bound on what an earlier hold saves.", "",
         "| fire | M5 cut h (run's hold_from) | alternative | its cut h | earlier by h | gap km2 outside | % of late outside burn | gap km2 inside | % of inside burned |",
         "|---|---|---|---|---|---|---|---|---|"]
    for f, x in R["fires"].items():
        for k, g in x["alternatives"].items():
            if k.startswith("M5"):
                continue
            L.append(f"| {f} | {x['m5_cut']} ({x['hold_from_run']}) | {k} | {g['cut']} | {g['earlier_h']} | {g['outside_km2']:.1f} | {pc(g.get('outside_share_of_late'))} | "
                     f"{g['inside_km2']:.1f} | {pc(g.get('inside_share_of_inside'))} |")
    L += ["", "Late outside burn (from 17 h) and inside area burned, km2: " + "; ".join(f"{f.split('_')[0]} {x['late_outside_km2']:.1f} / {x['inside_km2']:.1f}" for f, x in R["fires"].items()), "",
          "Station coverage (share of run hours with a real reading): " + "; ".join(f"{f.split('_')[0]}: " + ", ".join(f"{s} {v.get('coverage')}" for s, v in x["stations"].items()) for f, x in R["fires"].items()), "",
          "| alternative | Eaton | Almeda | Palisades | controls shift h (Marshall, Tubbs, ET) | lead |", "|---|---|---|---|---|---|"]
    for k, v in R["by_alternative"].items():
        L.append(f"| {k} | {v['target']['eaton_2025']} | {v['target']['almeda_2020']} | {v['target']['palisades_2025']} | {v['control_shift_h']} | {v['lead']} |")
    L += ["", f"Pass line (proposal item 4): {R['verdict']}", ""]
    open(path, "w").write("\n".join(L))


def chart(R, path):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    F = list(R["fires"]); fig, axs = plt.subplots(2, 4, figsize=(17, 8.2)); axs = axs.ravel()
    for ax, f in zip(axs, F):
        x = R["fires"][f]; h = np.arange(len(x["running3"]))
        ax.plot(h, x["running3"], color="k", lw=1.6, label="HRRR box 3-h mean (20 ft)")
        if x["station_median"]:
            sm = np.array(x["station_median"]); r3 = np.array([sm[max(0, i - 2):i + 1].mean() for i in range(len(sm))])
            ax.plot(h, r3, color="tab:green", lw=1.2, label="station median 3-h mean")
        ax.axvline(x["m5_cut"], color="crimson", lw=2, label="M5 cut")
        ax.axvline(17, color="grey", ls=":", lw=1)
        g = x["alternatives"]
        if "HRRR box >=6h" in g: ax.axvline(g["HRRR box >=6h"]["cut"], color="tab:blue", ls="--", lw=1.3, label="HRRR >=6h cut")
        if "station median" in g: ax.axvline(g["station median"]["cut"], color="tab:green", ls="--", lw=1.3, label="station median cut")
        for k, v in g.items():
            if k.startswith("station ") and k != "station median": ax.axvline(v["cut"], color="tab:green", ls=":", lw=0.7, alpha=0.6)
        best = min((v for k, v in g.items() if not k.startswith("M5")), key=lambda v: v["cut"], default=None)
        txt = f"late outside {x['late_outside_km2']:.0f} km2, inside {x['inside_km2']:.0f} km2"
        for k in ("station median", "HRRR box >=6h"):
            if k in g: txt += f"\n{k} gap: out {g[k]['outside_km2']:.0f} / in {g[k]['inside_km2']:.0f} km2"
        ax.text(0.98, 0.97, txt, transform=ax.transAxes, ha="right", va="top", fontsize=7.2, bbox=dict(fc="white", ec="0.7", alpha=0.85))
        ax.set_title(f"{f.replace('_', ' ')}: M5 cut {x['m5_cut']} h", fontsize=9); ax.set_xlabel("hour after ignition", fontsize=8); ax.tick_params(labelsize=7.5)
        ax.set_ylabel("wind m/s", fontsize=8)
    axs[0].legend(fontsize=7, loc="center right")
    axs[-1].axis("off")
    axs[-1].text(0, 0.95, "Thin green dotted lines: each station's own cut.\nGrey dotted line: 17 h.\n\n" + "Verdict:\n" + R["verdict"].replace(" -> ", "\n-> "), fontsize=8.5, va="top", wrap=True)
    fig.suptitle("EXP-2026-005: where does the wind event end? M5's cut (HRRR box) against a looser HRRR test and the stations; burn in the gap from the saved runs", fontsize=11)
    fig.text(0.01, 0.01, "Sources: FireSim saved M5 runs (8 seeds); HRRR analysis data/<fire>/weather/hrrr_f00.npz (20-ft box mean as run_fire.py); ASOS/RAWS station files named in each fire config (already on disk; "
             "nothing fetched); final perimeters.\nGaps: station hours without a reading are filled from the nearest reading (coverage in TABLE.md). Gap km2 is an upper bound, not a model run.", fontsize=7.3)
    fig.tight_layout(rect=(0, 0.05, 1, 0.95)); fig.savefig(path, dpi=140); plt.close(fig)


if __name__ == "__main__":
    main()
