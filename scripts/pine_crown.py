"""EXP-2026-016: can M5's crown fire reach the Jones Road pace, and what stops it going active. Written fresh,
16 Dec 2026, after the proposal was pushed (08c4b8f). Sandbox on the EXP-014 inputs; no fire run.

    python scripts/pine_crown.py
Reads results/pinelands/exp015_result.json (M5 and HRRR moisture, M5 wind on the outline cells) and
results/pinelands/exp013_result.json (station mean winds). Writes results/pinelands/exp016_result.json and 61_jones_road_crown.png.
"""
import json, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from firesim import crown
from firesim import weather as wx

OUT = ROOT / "results" / "pinelands"
CBDS = [0.05, 0.09, 0.15, 0.20]
OBS_PACE = 10.66 * 1000 / (6.5 * 60)                       # m/min: EXP-015 observed reach, 16:15Z to about 22:45Z (EXP-012)


def main():
    e15 = json.loads((OUT / "exp015_result.json").read_text()); e13 = json.loads((OUT / "exp013_result.json").read_text())
    st_wind20 = float(np.mean([v["obs_mean_spd"] for v in e13["stations"].values()])) / 1.15   # 10 m to 20 ft (GTR-266 p. 16, as crown.py)
    live = [0.60, 0.90]
    rows = []
    for h in range(10):
        mrow = e15["moisture"][h]
        for src, rh, tf in (("M5 stations", mrow["station_rh"], mrow["station_temp_f"]), ("HRRR", mrow["hrrr_rh"], mrow["hrrr_temp_f"])):
            m = wx.dead_moisture(rh, tf, None) + tuple(live)
            hr = e15["hourly"]["i_m5" if src.startswith("M5") else "ii_hrrr"][h]
            for wname, w in (("M5 median", hr["wind"]), ("station mean", st_wind20)):
                rows.append(dict(hour=h, moisture=src, wind=wname, wind20_m_s=round(w, 2), r_active=round(crown.active_rate(m, w, 0.0), 2),
                                 crowning_index_m_s={str(c): round(crown.crowning_index(m, 0.0, c), 2) for c in CBDS}))
    # the 90th-percentile wind is not stored per cell in EXP-015; use M5's wind field again for it
    p90 = wind_p90()
    for h in range(10):
        mrow = e15["moisture"][h]
        for src, rh, tf in (("M5 stations", mrow["station_rh"], mrow["station_temp_f"]), ("HRRR", mrow["hrrr_rh"], mrow["hrrr_temp_f"])):
            m = wx.dead_moisture(rh, tf, None) + tuple(live)
            w = p90[h]
            rows.append(dict(hour=h, moisture=src, wind="M5 p90", wind20_m_s=round(w, 2), r_active=round(crown.active_rate(m, w, 0.0), 2),
                             crowning_index_m_s={str(c): round(crown.crowning_index(m, 0.0, c), 2) for c in CBDS}))
    sel = [r for r in rows if r["wind"] == "M5 p90" and r["moisture"] == "M5 stations" and r["hour"] <= 6]
    ra = [r["r_active"] for r in sel]
    block = "threshold" if min(ra) >= 20 and max(ra) < 3.0 / 0.09 else "rate"
    res = dict(experiment="FireSim/EXP-2026-016", observed_mean_head_pace_m_min=round(OBS_PACE, 1), r_active_crit_at_cbd={str(c): round(3.0 / c, 1) for c in CBDS},
               station_wind20_m_s=round(st_wind20, 2), hours_0_6_r_active_p90wind=ra, block=block, rows=rows,
               note="r_active = Rothermel 1991 crown rate (3.34 x FM10 at 0.4 x 20-ft wind, RP-29 eq. 7) as M5 computes it; crowning index = 20-ft wind for 3.0/CBD")
    (OUT / "exp016_result.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps({k: v for k, v in res.items() if k != "rows"}, indent=1))
    for r in rows:
        if r["moisture"] == "M5 stations" and r["hour"] in (0, 3, 6, 9):
            print(r)
    chart(res)


def wind_p90():
    sys.path.insert(0, str(ROOT / "scripts"))
    import os
    from firesim.real import Fire
    import pine_m5_score as S
    data = os.path.expanduser("~/sparc-data/archive/sources")
    fire = Fire(str(ROOT / "fires" / "pinelands" / "jones_road_2025.json"), data, 30.0); fire.use_hrrr()
    obs, T = S.outlines()
    o = S.on_model_grid(obs[("07:47Z 23 Apr", 375)][0], T, dict(arrival_min=np.zeros((fire.ny30, fire.nx30)), res=fire.res, left=fire.left, bottom=fire.bottom, crs=str(fire.crs)))
    o &= ~((fire.fuel >= 91) & (fire.fuel <= 99))
    return [float(np.percentile(fire.wind(h)[0][o], 90)) for h in range(10)]


def chart(res):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(14, 4.8))
    for (m, w), st in ((("M5 stations", "M5 median"), "o-"), (("M5 stations", "M5 p90"), "s-"), (("M5 stations", "station mean"), "^-"), (("HRRR", "M5 p90"), "s--")):
        rr = [r for r in res["rows"] if r["moisture"] == m and r["wind"] == w]
        ax[0].plot([r["hour"] for r in rr], [r["r_active"] for r in rr], st, label=f"active crown rate, {m} moisture, {w} wind")
    ax[0].axhline(res["observed_mean_head_pace_m_min"], color="k", ls=":", label=f"observed mean head pace {res['observed_mean_head_pace_m_min']} m/min (16:15-22:45Z)")
    ax[0].axhline(3.0 / 0.09, color="tab:red", ls="--", label="active threshold 3.0/CBD at CBD 0.09 (33 m/min)")
    ax[0].set_xlabel("hours after 16:15Z 22 Apr 2025"); ax[0].set_ylabel("m/min"); ax[0].legend(fontsize=7); ax[0].grid(alpha=0.3)
    ax[0].set_title("M5 crown fire rate (modelled) vs the observed pace", fontsize=10)
    rr = [r for r in res["rows"] if r["moisture"] == "M5 stations" and r["wind"] == "M5 p90"]
    for c in CBDS:
        ax[1].plot([r["hour"] for r in rr], [min(r["crowning_index_m_s"][str(c)], 40) for r in rr], "o-", label=f"CBD {c} kg/m3")
    ax[1].plot([r["hour"] for r in rr], [r["wind20_m_s"] for r in rr], "k^--", label="M5 p90 20-ft wind on the outline")
    ax[1].set_xlabel("hours after 16:15Z"); ax[1].set_ylabel("20-ft wind, m/s (40 = never)"); ax[1].legend(fontsize=8); ax[1].grid(alpha=0.3)
    ax[1].set_title("Crowning index: wind needed for an active crown fire", fontsize=10)
    fig.suptitle(f"EXP-2026-016: Jones Road, M5 crown fire sandbox. Block by the pass line: {res['block']}. Diagnostic, DEV fire", fontsize=12)
    fig.text(0.01, 0.005, "Sources: M5 crown model (Scott and Reinhardt 2001; Rothermel 1991), HRRR f00, IEM ASOS; observed pace from EXP-012/015 outlines (observed).", fontsize=8)
    fig.tight_layout(rect=(0, 0.03, 1, 0.94)); fig.savefig(OUT / "61_jones_road_crown.png", dpi=110)


if __name__ == "__main__":
    main()
