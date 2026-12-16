"""EXP-2026-015: why M5 stalls on the Jones Road first night (fuel moisture input or fuel map). Written fresh, 16 Dec 2026,
after the proposal was pushed (eb05401). No fire run: M5's own fields (Fire.coarse) on the EXP-014 inputs.

    python scripts/pine_night.py <data_root>
Writes results/pinelands/exp015_result.json and results/pinelands/60_jones_road_night.png.
"""
import json, os, sys
from collections import Counter
from datetime import timedelta
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
from firesim.real import Fire
from firesim import weather as wx
import pine_m5_score as S

OUT = ROOT / "results" / "pinelands"
HOURS = 16                                                  # 16:15Z to 08:15Z, past the 07:47Z pass (15.5 h)


def main(data):
    cfg = ROOT / "fires" / "pinelands" / "jones_road_2025.json"
    fire = Fire(str(cfg), data, 30.0)                       # 30 m: the fuel grid itself (coarse fields do not depend on the cell)
    obs, T = S.outlines()
    arrlike = dict(arrival_min=np.zeros((fire.ny30, fire.nx30)), res=fire.res, left=fire.left, bottom=fire.bottom, crs=str(fire.crs))
    o747 = S.on_model_grid(obs[("07:47Z 23 Apr", 375)][0], T, arrlike)
    burnable = o747 & ~((fire.fuel >= 91) & (fire.fuel <= 99))
    # T0 fuels
    codes = Counter(fire.fuel[o747].tolist()); n = o747.sum()
    fuels = dict(cells=int(n), km2=round(n * 9e-4, 1), fbfm40_share={int(k): round(v / n, 3) for k, v in codes.most_common(10)},
                 cc_median=float(np.median(fire.cc[o747])), ch_median_m=float(np.median(fire.ch[o747])),
                 cbh_median_m=float(np.median(fire.cbh[o747])), cbd_median=float(np.median(fire.cbd[o747])),
                 canopy_share=float((fire.cbd[o747] > 0).mean()))
    # T0 moisture: M5 (stations) vs HRRR at the ignition
    fire.use_hrrr()
    H = fire._hrrr; d = np.load(os.path.join(fire.dir, "weather", "hrrr_f00.npz"))
    lon, lat = d["lon"], d["lat"]; ig = fire.cfg["ignition"]
    j = np.unravel_index(np.argmin((lon - ig["lon"]) ** 2 + (lat - ig["lat"]) ** 2), lon.shape)
    first = str(d["first_hour_utc"]); off = int(round((fire.t0 - fire.t0.replace(minute=0)).total_seconds() / 3600))  # hours from the HRRR first hour
    import datetime as dt
    f0 = dt.datetime.strptime(first, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    moist_rows = []; m_hrrr = []
    for h in range(HOURS):
        t = fire.t0 + timedelta(hours=h); k = int(round((t - f0).total_seconds() / 3600 - 0.25))   # the HRRR hour the model hour mostly sits in (hour start + 15 min)
        k = max(0, min(k, len(d["rh"]) - 1))
        tf = (float(d["tmp_k"][k][j]) - 273.15) * 1.8 + 32; rh = float(d["rh"][k][j])
        mh = wx.dead_moisture(rh, tf, None); live = fire.cfg["live_moisture"]
        m_hrrr.append(mh + (live[0], live[1]))
        st_t, st_rh, _ = fire.met[h]
        moist_rows.append(dict(hour=h, utc=t.strftime("%d %H:%MZ"), station_temp_f=round(st_t, 1), station_rh=round(st_rh, 1), m5_1h=round(fire.moist[h][0] * 100, 1),
                               hrrr_temp_f=round(tf, 1), hrrr_rh=round(rh, 1), hrrr_1h=round(mh[0] * 100, 1)))
    # T2 head-fire reach under three input sets
    m5 = list(fire.moist)
    fast = None
    top = [c for c, _ in codes.most_common() if not (91 <= c <= 99)][:3]

    def run(moist, fuel_override=None):
        fire.moist = moist; fire._coarse = {}; fire._cache = {}
        f0_ = fire.fuel_road
        if fuel_override is not None:
            fire.fuel_road = np.where(burnable, fuel_override, fire.fuel_road)
        rows = []
        for h in range(HOURS):
            C = fire.coarse(h); r = C["rate"][burnable]; kd = C["kind"][burnable]
            rows.append(dict(hour=h, rate_med=round(float(np.median(r)), 2), rate_p90=round(float(np.percentile(r, 90)), 2),
                             passive=round(float((kd == 2).mean()), 3), active=round(float((kd == 3).mean()), 3), wind=round(float(np.median(C["wind"][burnable])), 2)))
        fire.fuel_road = f0_; fire._coarse = {}
        frac = (fire.t0.replace(minute=0) + timedelta(hours=1) - fire.t0).total_seconds() / 3600   # hours run 16:15Z on, all full hours
        reach = sum(r["rate_p90"] * 60 for r in rows[:15]) + rows[15]["rate_p90"] * 60 * 0.53
        return rows, reach / 1000.0
    out = {}
    out["i_m5"], ri = run(m5)
    out["ii_hrrr"], rii = run(m_hrrr)
    # (iii): fastest of the top-3 codes under HRRR moisture, by its median hour-6-to-12 rate
    best = None
    for c in top:
        rows, rr = run(m_hrrr, c)
        if best is None or rr > best[2]:
            best = (c, rows, rr)
    out["iii_hrrr_fastest_code"], riii = best[1], best[2]
    # observed reach: farthest 07:47Z outline cell from the ignition (30 m grid)
    ir, ic = fire.rowcol(ig["lon"], ig["lat"]); ir, ic = int(ir) // fire.k, int(ic) // fire.k
    rr_, cc_ = np.nonzero(o747); obs_reach = float(np.hypot(rr_ - ir, cc_ - ic).max() * fire.res / 1000)
    verdict = {}
    for name, r in (("i_m5", ri), ("ii_hrrr", rii), ("iii_hrrr_fastest_code", riii)):
        verdict[name] = dict(reach_km=round(r, 2), ratio_to_observed=round(r / obs_reach, 2), within_0p5_2=bool(0.5 <= r / obs_reach <= 2))
    w = {k: v["within_0p5_2"] for k, v in verdict.items()}         # the line as written in the proposal (section 4)
    if w["ii_hrrr"] and not w["i_m5"]:
        lever = "moisture (HRRR humidity)"
    elif w["iii_hrrr_fastest_code"] and not w["i_m5"] and not w["ii_hrrr"]:
        lever = "fuel map"
    elif not any(w.values()):
        lever = "physics (crown/spotting): compressor first"
    else:
        lever = "none shown: M5's own head-rate bound is already within 0.5-2x, so the measure cannot pick a lever"
    if verdict["ii_hrrr"]["reach_km"] / max(verdict["i_m5"]["reach_km"], 1e-9) < 1.5:
        drop = "moisture-first dropped (HRRR moves reach < 1.5x)"
    else:
        drop = "moisture-first kept"
    res = dict(experiment="FireSim/EXP-2026-015", fuels=fuels, top_codes=top, fastest_code=best[0], moisture=moist_rows, reach=verdict,
               observed_reach_km=round(obs_reach, 2), lever=lever, moisture_rule=drop, hourly=out,
               note="reach = sum over hours 0-15.5 of the 90th-percentile M5 head rate on burnable 07:47Z outline cells x 60 min: an upper bound for a straight head run, not a model run")
    (OUT / "exp015_result.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps({k: res[k] for k in ("fuels", "top_codes", "fastest_code", "reach", "observed_reach_km", "lever", "moisture_rule")}, indent=1))
    for r in moist_rows:
        print(r)
    chart(res)


def chart(res):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(17, 4.8))
    m = res["moisture"]; h = [r["hour"] for r in m]
    ax[0].plot(h, [r["m5_1h"] for r in m], "o-", label="M5 1-h moisture from stations (KMJX, KNEL, KWRI, KBLM)")
    ax[0].plot(h, [r["hrrr_1h"] for r in m], "s-", label="1-h moisture from HRRR 2 m T/RH at the ignition")
    ax[0].set_xlabel("hours after 16:15Z 22 Apr 2025"); ax[0].set_ylabel("dead 1-h fuel moisture, %"); ax[0].legend(fontsize=8); ax[0].grid(alpha=0.3)
    ax[0].set_title("Fuel moisture input (modelled from observed / analysed weather)", fontsize=10)
    for k, lab in (("i_m5", "(i) M5"), ("ii_hrrr", "(ii) HRRR moisture"), ("iii_hrrr_fastest_code", f"(iii) (ii) + all FBFM {res['fastest_code']}")):
        ax[1].plot([r["hour"] for r in res["hourly"][k]], [r["rate_p90"] for r in res["hourly"][k]], "o-", label=f"{lab}: reach {res['reach'][k]['reach_km']} km")
    ax[1].set_yscale("log"); ax[1].set_xlabel("hours after 16:15Z"); ax[1].set_ylabel("90th pct head rate, m/min (log)"); ax[1].grid(alpha=0.3)
    ax[1].set_title(f"M5 head-fire rate on the 07:47Z outline cells; observed reach {res['observed_reach_km']} km", fontsize=10); ax[1].legend(fontsize=8)
    f = res["fuels"]["fbfm40_share"]
    ax[2].bar([str(k) for k in f], list(f.values()), color="tab:green")
    ax[2].set_xlabel("LANDFIRE LF 2024 FBFM40 code"); ax[2].set_ylabel("share of 07:47Z outline cells")
    ax[2].set_title(f"Fuels inside the observed outline ({res['fuels']['km2']} km2); canopy on {res['fuels']['canopy_share']:.0%}", fontsize=10)
    fig.suptitle(f"EXP-2026-015: Jones Road first night, M5 inputs. Lever by the pass line: {res['lever']}. Diagnostic, DEV fire", fontsize=12)
    fig.text(0.01, 0.005, "Sources: LANDFIRE LF 2024, HRRR f00, IEM ASOS; outline = Sentinel-2 scar within 375 m of VIIRS detections to 07:47Z (observed). Rates are M5's (modelled).", fontsize=8)
    fig.tight_layout(rect=(0, 0.03, 1, 0.94)); fig.savefig(OUT / "60_jones_road_night.png", dpi=110)


if __name__ == "__main__":
    main(sys.argv[1])
