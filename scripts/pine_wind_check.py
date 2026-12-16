"""EXP-2026-021: is the wrong-side lobe the wind? HRRR vs ASOS vs observed vs modelled spread bearing on both DEV fires.
Written fresh, 16 Dec 2026, after the proposal (FireSim 3e3dc3d) and before reading any wind value.

    python scripts/pine_wind_check.py <data_root> <scratch_root>
Writes results/pinelands/exp021_result.json and results/pinelands/69_pinelands_wind_check.png.

Bearings are degrees clockwise from true north, measured in UTM 18N (grid convergence < 0.5 deg here). Wind is given as the
direction it blows TOWARD (downwind = meteorological "from" + 180), so it compares directly with a spread bearing.
"""
import csv, json, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
import numpy as np
from scipy import ndimage
from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "pinelands"
FIRES = {
    "jones": dict(cfg="jones_road_2025.json", scar="jones_scar_20m.npz", viirs="jones_viirs.csv", run="FIRE-NJC-20261216-0003",
                  persistent=True),
    "wharton22": dict(cfg="wharton_2022.json", scar="wharton22_scar_20m.npz", viirs="wharton22_viirs.csv", run="FIRE-BUR-20261216-0005",
                      persistent=False),
}
UTM = Transformer.from_crs(4326, 32618, always_xy=True)
MIN_NEW_KM2 = 0.5          # a pass interval counts only if at least this much new burned area appears (fixed before reading)


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")[:25]).replace(tzinfo=timezone.utc)


def bearing(dx, dy):
    return float(np.degrees(np.arctan2(dx, dy)) % 360)


def adiff(a, b):
    return float((a - b + 180) % 360 - 180)


def observed_series(f):
    z = np.load(OUT / f["scar"]); scar = z["scar"] > 0; T = z["transform"]
    det = list(csv.DictReader(open(OUT / f["viirs"])))
    if f["persistent"]:
        det = [r for r in det if int(r["persistent"]) <= 0]
    x, y = UTM.transform([float(r["lon"]) for r in det], [float(r["lat"]) for r in det])
    col = np.floor((np.array(x) - T[2]) / T[0]).astype(int); row = np.floor((np.array(y) - T[5]) / T[4]).astype(int)
    tt = np.array([ts(r["time"]) for r in det]); H, W = scar.shape
    ok = (row >= 0) & (row < H) & (col >= 0) & (col < W)
    passes = sorted({t.replace(second=0, microsecond=0) for t in tt})
    out, prev = [], None
    for p in passes:
        sel = ok & (tt <= p + timedelta(seconds=59))
        hit = np.zeros_like(scar); hit[row[sel], col[sel]] = True
        m = scar & (ndimage.distance_transform_edt(~hit) * T[0] <= 375)
        if prev is not None:
            new = m & ~prev
            if new.sum() * 4e-4 >= MIN_NEW_KM2:
                r0, c0 = np.nonzero(prev); r1, c1 = np.nonzero(new)
                cx0, cy0 = T[2] + (c0.mean() + .5) * T[0], T[5] + (r0.mean() + .5) * T[4]
                cx1, cy1 = T[2] + (c1.mean() + .5) * T[0], T[5] + (r1.mean() + .5) * T[4]
                out.append(dict(t0=t_prev.isoformat(), t1=p.isoformat(), new_km2=round(new.sum() * 4e-4, 2),
                                bearing=round(bearing(cx1 - cx0, cy1 - cy0), 1), dist_km=round(np.hypot(cx1 - cx0, cy1 - cy0) / 1e3, 2)))
        if m.sum():
            prev, t_prev = m, p
    return out


def model_series(f, root, obs, t_ign):
    a = np.load(Path(root) / f["run"] / "arrival_seed0.npz")
    arr = a["arrival_min"]; res = float(a["res"]); left, bottom = float(a["left"]), float(a["bottom"])
    tr = Transformer.from_crs(str(a["crs"]), 32618, always_xy=True)
    ny, nx = arr.shape
    out = []
    for o in obs:
        m0 = (ts(o["t0"]) - t_ign).total_seconds() / 60; m1 = (ts(o["t1"]) - t_ign).total_seconds() / 60
        prev = arr <= m0; new = (arr <= m1) & ~prev
        if prev.sum() == 0 or new.sum() == 0:
            out.append(None); continue
        r0, c0 = np.nonzero(prev); r1, c1 = np.nonzero(new)
        X0, Y0 = tr.transform(left + (c0.mean() + .5) * res, bottom + (r0.mean() + .5) * res)
        X1, Y1 = tr.transform(left + (c1.mean() + .5) * res, bottom + (r1.mean() + .5) * res)
        out.append(dict(new_km2=round(new.sum() * res * res / 1e6, 2), bearing=round(bearing(X1 - X0, Y1 - Y0), 1)))
    return out


def hrrr_toward(root, cfg, t0, t1, ilat, ilon):
    z = np.load(Path(root) / cfg["folder"] / "weather" / "hrrr_f00.npz")
    first = ts(str(z["first_hour_utc"]))
    gx, gy = UTM.transform(z["lon"], z["lat"]); ix, iy = UTM.transform(ilon, ilat)
    near = np.hypot(gx - ix, gy - iy) <= 5000
    hrs = [first + timedelta(hours=k) for k in range(z["ue"].shape[0])]
    ks = [k for k, h in enumerate(hrs) if t0 <= h + timedelta(minutes=30) and h - timedelta(minutes=30) <= t1]
    if not ks:
        return None, None
    u = np.mean([z["ue"][k][near].mean() for k in ks]); v = np.mean([z["vn"][k][near].mean() for k in ks])
    return round(bearing(u, v), 1), round(float(np.hypot(u, v)), 2)


def hrrr_hourly(root, cfg, ilat, ilon):
    z = np.load(Path(root) / cfg["folder"] / "weather" / "hrrr_f00.npz")
    first = ts(str(z["first_hour_utc"]))
    gx, gy = UTM.transform(z["lon"], z["lat"]); ix, iy = UTM.transform(ilon, ilat)
    near = np.hypot(gx - ix, gy - iy) <= 5000
    out = {}
    for k in range(z["ue"].shape[0]):
        u, v = z["ue"][k][near].mean(), z["vn"][k][near].mean()
        out[(first + timedelta(hours=k)).strftime("%Y-%m-%dT%H")] = (bearing(u, v), float(np.hypot(u, v)))
    return out


def asos_hourly(root, cfg):
    """Vector-mean downwind bearing over the config's stations, per UTC hour (calm and variable reports left out)."""
    acc = {}
    for s in cfg["stations"]:
        for r in csv.DictReader(open(Path(root) / cfg["folder"] / s["file"])):
            if r["drct"] in ("M", "") or r["sknt"] in ("M", "") or float(r["sknt"]) <= 0:
                continue
            to = np.radians(float(r["drct"]) + 180); spd = float(r["sknt"]) * 0.5144
            h = r["valid"][:13].replace(" ", "T")
            acc.setdefault(h, []).append((spd * np.sin(to), spd * np.cos(to)))
    return {h: (bearing(np.mean([a for a, _ in v]), np.mean([b for _, b in v])), float(np.hypot(np.mean([a for a, _ in v]), np.mean([b for _, b in v]))))
            for h, v in acc.items()}


def main(root, scratch):
    res = {"experiment": "FireSim/EXP-2026-021", "fires": {}}
    for name, f in FIRES.items():
        cfg = json.load(open(ROOT / "fires" / "pinelands" / f["cfg"]))
        t_ign = ts(cfg["ignition_utc"]); il, io = cfg["ignition"]["lat"], cfg["ignition"]["lon"]
        obs = observed_series(f)
        mod = model_series(f, scratch, obs, t_ign)
        hh = hrrr_hourly(root, cfg, il, io); aa = asos_hourly(root, cfg)
        rows = []
        for o, m in zip(obs, mod):
            hb, hs = hrrr_toward(root, cfg, ts(o["t0"]), ts(o["t1"]), il, io)
            rows.append(dict(**o, hrrr_toward=hb, hrrr_ms=hs, model=m,
                             obs_minus_hrrr=None if hb is None else round(adiff(o["bearing"], hb), 1),
                             model_minus_hrrr=None if (hb is None or m is None) else round(adiff(m["bearing"], hb), 1)))
        common = sorted(set(hh) & set(aa))
        hrs_window = [h for h in common if t_ign.strftime("%Y-%m-%dT%H") <= h <= (t_ign + timedelta(hours=40)).strftime("%Y-%m-%dT%H")]
        d_ha = [adiff(aa[h][0], hh[h][0]) for h in hrs_window if aa[h][1] >= 1.0 and hh[h][1] >= 1.0]
        res["fires"][name] = dict(intervals=rows,
                                  hrrr_vs_asos=dict(n_hours=len(d_ha), median_abs_deg=round(float(np.median(np.abs(d_ha))), 1) if d_ha else None,
                                                    median_signed_deg=round(float(np.median(d_ha)), 1) if d_ha else None),
                                  hourly_hrrr={h: [round(b, 1), round(s, 2)] for h, (b, s) in hh.items()},
                                  hourly_asos={h: [round(b, 1), round(s, 2)] for h, (b, s) in aa.items() if h in hrs_window})
    # pass line (fixed in the proposal)
    verdict = {}
    for name, r in res["fires"].items():
        iv = [x for x in r["intervals"] if x["hrrr_toward"] is not None]
        a_ok = all(abs(x["model_minus_hrrr"]) <= 20 for x in iv if x["model_minus_hrrr"] is not None)
        b_ok = any(abs(x["obs_minus_hrrr"]) > 30 for x in iv)
        not_wind = all(abs(x["obs_minus_hrrr"]) <= 30 for x in iv)
        c_ok = r["hrrr_vs_asos"]["median_abs_deg"] is not None and r["hrrr_vs_asos"]["median_abs_deg"] <= 30
        verdict[name] = dict(a_model_follows_hrrr=a_ok, b_obs_departs_hrrr=b_ok, c_asos_agrees_hrrr=c_ok, not_wind=not_wind)
    if all(v["a_model_follows_hrrr"] and v["b_obs_departs_hrrr"] for v in verdict.values()):
        res["verdict"] = "WIND IS THE LEAD"
    elif all(v["not_wind"] for v in verdict.values()):
        res["verdict"] = "NOT THE WIND"
    else:
        res["verdict"] = "MIXED"
    res["by_fire"] = verdict
    (OUT / "exp021_result.json").write_text(json.dumps(res, indent=1, default=str) + "\n")
    print(json.dumps({k: res[k] for k in ("verdict", "by_fire")}, indent=1))
    for name, r in res["fires"].items():
        print(name, "HRRR vs ASOS", r["hrrr_vs_asos"])
        for x in r["intervals"]:
            print("  ", x["t0"][5:16], "->", x["t1"][5:16], "new", x["new_km2"], "obs", x["bearing"], "hrrr", x["hrrr_toward"], x["hrrr_ms"],
                  "model", (x["model"] or {}).get("bearing"), "obs-hrrr", x["obs_minus_hrrr"], "model-hrrr", x["model_minus_hrrr"])
    chart(res)


def chart(res):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(15, 5.5))
    for a, (name, r) in zip(ax, res["fires"].items()):
        hh = r["hourly_hrrr"]; aa = r["hourly_asos"]
        th = sorted(h for h in hh if h in aa or True)
        hs = [h for h in sorted(aa)]
        a.plot([datetime.fromisoformat(h) for h in hs], [hh[h][0] if h in hh else np.nan for h in hs], ".-", color="tab:orange", label="HRRR 10 m wind, toward (modelled analysis)")
        a.plot([datetime.fromisoformat(h) for h in hs], [aa[h][0] for h in hs], "x", color="tab:green", label="ASOS stations, toward (observed)")
        for x in r["intervals"]:
            t0, t1 = datetime.fromisoformat(x["t0"][:19]), datetime.fromisoformat(x["t1"][:19])
            a.hlines(x["bearing"], t0, t1, color="tab:blue", lw=3, label="observed spread bearing, VIIRS pass to pass" if x is r["intervals"][0] else None)
            if x["model"]:
                a.hlines(x["model"]["bearing"], t0, t1, color="tab:red", lw=2, ls="--", label="FireSim C1+H2 seed 0 spread bearing (modelled)" if x is r["intervals"][0] else None)
        a.set_ylim(0, 360); a.set_yticks(range(0, 361, 45)); a.set_ylabel("bearing, deg from north (direction travelled)")
        a.set_title(f"{name}: HRRR vs ASOS median |diff| {r['hrrr_vs_asos']['median_abs_deg']} deg", fontsize=10)
        a.grid(alpha=0.3); a.tick_params(axis="x", labelrotation=30, labelsize=8); a.legend(fontsize=7.5, loc="lower left")
    fig.suptitle(f"EXP-2026-021: wind direction vs spread direction, two Pinelands DEV fires. Verdict: {res['verdict']}", fontsize=12)
    fig.text(0.01, 0.01, "Sources: NOAA HRRR f00 (5 km around the ignition), IEM ASOS, NASA FIRMS / NOAA VIIRS 375 m, Sentinel-2 dNBR scars; FireSim runs FIRE-NJC-20261216-0003, FIRE-BUR-20261216-0005.", fontsize=7.5)
    fig.tight_layout(rect=(0, 0.04, 1, 0.94)); fig.savefig(OUT / "69_pinelands_wind_check.png", dpi=120)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
