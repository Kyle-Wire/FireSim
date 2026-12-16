"""EXP-2026-013: HRRR (analysis hours) against stations during the Jones Road run. Written fresh, 16 Dec 2026.

Stations fixed by distance from the fire before any value was read: the four nearest inland NOAA Global Hourly
airports (KMJX 12.6 km, KNEL 24.9, KWRI 35.3, KBLM 43.3) plus the coastal Jacques Cousteau Reserve (99800299999, 34.8 km).
HRRR 10 m winds are grid-relative on the Lambert grid and are rotated to earth (angle = sin(38.5 deg) x (lon + 97.5 deg)).

    python scripts/pine_weather.py [--scratch DIR]
"""
import argparse, csv, datetime as dt, io, json, math, os, re
from pathlib import Path
import numpy as np
import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "pinelands"
CA = os.path.expanduser("~/.ccr/ca-bundle.crt")
STATIONS = {"KMJX": "72040700462", "KNEL": "72409014780", "KWRI": "72409614706", "KBLM": "72408454760",
            "JCNERR (coast)": "99800299999"}
INLAND = ["KMJX", "KNEL", "KWRI", "KBLM"]
T0, T1 = dt.datetime(2025, 4, 22, 16), dt.datetime(2025, 4, 23, 12)
FIELDS = [":UGRD:10 m above ground:", ":VGRD:10 m above ground:", ":RH:2 m above ground:", ":GUST:surface:"]


def get(url, **kw):
    for i in range(5):
        try:
            r = requests.get(url, verify=CA, timeout=120, **kw); r.raise_for_status(); return r
        except requests.RequestException:
            if i == 4: raise


def isd(sid):
    txt = get(f"https://noaa-global-hourly-pds.s3.amazonaws.com/2025/{sid}.csv").text
    out = []
    for r in csv.DictReader(io.StringIO(txt)):
        t = dt.datetime.fromisoformat(r["DATE"])
        if not (T0 - dt.timedelta(minutes=30) <= t <= T1 + dt.timedelta(minutes=30)):
            continue
        w = r["WND"].split(",")
        d, sp = int(w[0]), int(w[3])
        if w[1] not in "01459" or sp == 9999:
            continue
        sp = sp / 10
        tm, dp = r["TMP"].split(","), r["DEW"].split(",")
        rh = None
        if tm[0] != "+9999" and dp[0] != "+9999":
            T, D = int(tm[0]) / 10, int(dp[0]) / 10
            rh = 100 * math.exp(17.625 * D / (243.04 + D)) / math.exp(17.625 * T / (243.04 + T))
        gust = None
        if r.get("OC1"):
            g = r["OC1"].split(",")
            if g[0] != "9999": gust = int(g[0]) / 10
        out.append({"t": t, "dir": None if d == 999 else d, "spd": sp, "rh": rh, "gust": gust,
                    "type": r.get("REPORT_TYPE", "")})
    return out


def hrrr_hour(t, scratch, pts):
    import cfgrib, eccodes
    base = f"https://noaa-hrrr-bdp-pds.s3.amazonaws.com/hrrr.{t:%Y%m%d}/conus/hrrr.t{t:%H}z.wrfsfcf00.grib2"
    idx = get(base + ".idx").text.splitlines()
    res = {}
    for f in FIELDS:
        for i, line in enumerate(idx):
            if f in line:
                start = int(line.split(":")[1]); end = int(idx[i + 1].split(":")[1]) - 1
                b = get(base, headers={"Range": f"bytes={start}-{end}"}).content
                gid = eccodes.codes_new_from_message(b)
                vals = eccodes.codes_get_values(gid)
                ni, nj = eccodes.codes_get(gid, "Nx"), eccodes.codes_get(gid, "Ny")
                rel = eccodes.codes_get(gid, "uvRelativeToGrid") if "GRD" in f else 0
                if "lat" not in res:
                    la = eccodes.codes_get_array(gid, "latitudes").reshape(nj, ni)
                    lo = eccodes.codes_get_array(gid, "longitudes").reshape(nj, ni)
                    res["lat"], res["lon"] = la, lo
                res[f] = vals.reshape(nj, ni); res["rel"] = rel
                eccodes.codes_release(gid)
                break
    out = {}
    for name, (la, lo) in pts.items():
        lo360 = lo % 360
        d2 = (res["lat"] - la) ** 2 + ((res["lon"] % 360 - lo360) * math.cos(math.radians(la))) ** 2
        j, i = np.unravel_index(np.argmin(d2), d2.shape)
        ug, vg = res[FIELDS[0]][j, i], res[FIELDS[1]][j, i]
        if res["rel"]:
            a = math.radians(math.sin(math.radians(38.5)) * (((lo + 97.5 + 180) % 360) - 180))
            u = math.cos(a) * ug + math.sin(a) * vg; v = -math.sin(a) * ug + math.cos(a) * vg
        else:
            u, v = ug, vg
        out[name] = {"u": float(u), "v": float(v), "spd": float(math.hypot(u, v)),
                     "dir": float((math.degrees(math.atan2(-u, -v)) + 360) % 360),
                     "rh": float(res[FIELDS[2]][j, i]), "gust": float(res[FIELDS[3]][j, i])}
    return out


def main(scratch):
    hist = {r["USAF"] + r["WBAN"]: (float(r["LAT"]), float(r["LON"]))
            for r in csv.DictReader(open(scratch / "isd-history.csv")) if r["LAT"] and r["LON"]}
    pts = {k: hist[v] for k, v in STATIONS.items()}
    pts["fire centre"] = (39.815, -74.28)
    obs = {k: isd(v) for k, v in STATIONS.items()}
    hours = []
    t = T0
    while t <= T1:
        hours.append((t, hrrr_hour(t, scratch, pts))); print(t, flush=True); t += dt.timedelta(hours=1)
    rows = []
    for t, h in hours:
        for k in STATIONS:
            near = [o for o in obs[k] if abs((o["t"] - t).total_seconds()) <= 20 * 60]
            if not near: continue
            o = min(near, key=lambda o: (o["type"].strip() not in ("FM-15",), abs((o["t"] - t).total_seconds())))
            rows.append({"time": t.isoformat() + "Z", "station": k, "obs_dir": o["dir"], "obs_spd": o["spd"],
                         "obs_rh": o["rh"], "obs_gust": o["gust"], "hrrr_dir": h[k]["dir"], "hrrr_spd": h[k]["spd"],
                         "hrrr_rh": h[k]["rh"], "hrrr_gust": h[k]["gust"], "hrrr_u": h[k]["u"], "hrrr_v": h[k]["v"]})
    summ = {}
    for k in STATIONS:
        rr = [r for r in rows if r["station"] == k and r["obs_spd"] >= 2 and r["obs_dir"] is not None]
        if not rr: continue
        ou = np.array([-r["obs_spd"] * math.sin(math.radians(r["obs_dir"])) for r in rr])
        ov = np.array([-r["obs_spd"] * math.cos(math.radians(r["obs_dir"])) for r in rr])
        hu = np.array([r["hrrr_u"] for r in rr]); hv = np.array([r["hrrr_v"] for r in rr])
        od = (math.degrees(math.atan2(-ou.mean(), -ov.mean())) + 360) % 360
        hd = (math.degrees(math.atan2(-hu.mean(), -hv.mean())) + 360) % 360
        ddir = (hd - od + 180) % 360 - 180
        sb = np.mean([r["hrrr_spd"] for r in rr]) / np.mean([r["obs_spd"] for r in rr]) - 1
        rhp = [(r["hrrr_rh"] - r["obs_rh"]) for r in rows if r["station"] == k and r["obs_rh"] is not None]
        gp = [(r["hrrr_gust"], r["obs_gust"]) for r in rows if r["station"] == k and r["obs_gust"]]
        summ[k] = {"n_hours": len(rr), "obs_vec_dir": od, "hrrr_vec_dir": hd, "dir_diff_deg_clockwise": ddir,
                   "obs_mean_spd": float(np.mean([r["obs_spd"] for r in rr])),
                   "hrrr_mean_spd": float(np.mean([r["hrrr_spd"] for r in rr])),
                   "speed_bias": float(sb), "rh_bias_points": float(np.mean(rhp)) if rhp else None,
                   "gust_ratio_hrrr_over_obs": float(np.mean([a for a, b in gp]) / np.mean([b for a, b in gp])) if gp else None,
                   "n_gust_reports": len(gp),
                   "dir_pass": abs(ddir) <= 20, "spd_pass": abs(sb) <= 0.30}
    npass = sum(summ[k]["dir_pass"] and summ[k]["spd_pass"] for k in INLAND if k in summ)
    res = {"experiment": "FireSim/EXP-2026-013", "window": [T0.isoformat() + "Z", T1.isoformat() + "Z"],
           "stations": summ, "inland_pass_count": npass, "pass": npass >= 3,
           "fire_centre_hrrr": [{"time": t.isoformat() + "Z", **h["fire centre"]} for t, h in hours]}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "exp013_result.json").write_text(json.dumps(res, indent=1, default=str))
    with open(OUT / "exp013_hours.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(json.dumps({k: v for k, v in res.items() if k != "fire_centre_hrrr"}, indent=1, default=str))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--scratch", default=os.path.expanduser("~/scratch"))
    main(Path(ap.parse_args().scratch))
