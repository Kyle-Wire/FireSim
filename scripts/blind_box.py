"""Protocol A37: the blind-fire domain box, drawn without any perimeter.

python scripts/blind_box.py <out.json> <fire>=<lon>,<lat>,<ignition_utc>[,stations:<data folder>] [...]

The mean 10 m wind over the first 12 hours at the ignition point (the vector mean of the hourly HRRR f00 analyses
hrrr.tHHz.wrfsfcf00, or wrfprsf00 for an hour whose surface file is not in the archive; or, with `stations:`, the
inverse-distance (power 2) mean of the fire folder's station winds, for fires outside HRRR CONUS) gives a direction.
The box is a square of side 50 km plus 5 km on every side (60 km), centred 10 km downwind of the ignition point along
that direction (distances on the WGS84 ellipsoid). Writes per fire: the box [west, south, east, north], the mean wind
(speed m/s, direction blown toward, degrees clockwise from true north), the hours used and the source of each hour.
"""
import json, math, os, sys
from datetime import datetime, timedelta, timezone
import numpy as np
from pyproj import Geod
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_hrrr as FH  # noqa: E402

G = Geod(ellps="WGS84")
SIDE_KM, MARGIN_KM, DOWN_KM, HOURS = 50.0, 5.0, 10.0, 12


def hrrr_point(lon, lat, d):
    box = [lon - 0.1, lat - 0.1, lon + 0.1, lat + 0.1]
    for kind in ("wrfsfcf00", "wrfprsf00"):
        FH.BASE = "https://noaa-hrrr-bdp-pds.s3.amazonaws.com/hrrr.{d:%Y%m%d}/conus/hrrr.t{d:%H}z." + kind + ".grib2"
        try:
            r = FH.hour(d, box)
        except Exception as e:  # noqa: BLE001 - a missing archive file is an HTTP error
            last = f"{kind}: {type(e).__name__}"; continue
        LON, LAT, ue, vn = r[0], r[1], r[2], r[3]
        j = np.unravel_index(np.argmin((LON - lon) ** 2 + (LAT - lat) ** 2), LON.shape)
        return float(ue[j]), float(vn[j]), kind
    return None, None, last


def station_mean(folder, lon, lat, t0, t1):
    """IDW (power 2) mean east/north wind of the folder's stations over [t0, t1), each station's hourly means first."""
    import pandas as pd
    st = json.load(open(os.path.join(folder, "weather", "stations.json")))["stations"]   # only each station's id, place and file are read
    U = V = W = 0.0; used = []
    for s in st:
        f = os.path.join(folder, "weather", s["windows"]["main"]["file"])
        if not os.path.exists(f):
            continue
        df = pd.read_csv(f, low_memory=False)
        tcol = "valid" if "valid" in df.columns else "utc_valid"
        sc, dc = ("sknt", "drct") if "sknt" in df.columns else ("USIRGZZ", "UDIRGZZ")
        if sc not in df.columns or dc not in df.columns:
            continue
        t = pd.to_datetime(df[tcol], utc=True, errors="coerce")
        k = (t >= t0) & (t < t1)
        sp = pd.to_numeric(df[sc], errors="coerce")[k]; dr = pd.to_numeric(df[dc], errors="coerce")[k]
        sp = sp * (0.514444 if sc == "sknt" else 0.44704)                      # knots (ASOS) or mph (RAWS SHEF US)
        ok = sp.notna() & dr.notna()
        if not ok.any():
            continue
        # wind FROM dr: blowing toward dr + 180
        ue = float((-sp[ok] * np.sin(np.radians(dr[ok]))).mean()); vn = float((-sp[ok] * np.cos(np.radians(dr[ok]))).mean())
        _, _, dist = G.inv(lon, lat, float(s["lon"]), float(s["lat"])); w = 1.0 / max(dist, 100.0) ** 2
        U += w * ue; V += w * vn; W += w; used.append(dict(id=s.get("id"), km=round(dist / 1000, 1), hours=int(ok.sum()), columns=[tcol, sc, dc]))
    return U / W, V / W, used


def box(lon, lat, ue, vn):
    to = math.degrees(math.atan2(ue, vn)) % 360.0
    clon, clat, _ = G.fwd(lon, lat, to, DOWN_KM * 1000)
    h = (SIDE_KM / 2 + MARGIN_KM) * 1000
    _, n, _ = G.fwd(clon, clat, 0, h); _, s, _ = G.fwd(clon, clat, 180, h)
    e, _, _ = G.fwd(clon, clat, 90, h); w, _, _ = G.fwd(clon, clat, 270, h)
    return [round(w, 5), round(s, 5), round(e, 5), round(n, 5)], [round(clon, 5), round(clat, 5)], round(to, 1)


if __name__ == "__main__":
    out = json.load(open(sys.argv[1])) if os.path.exists(sys.argv[1]) else {}
    for arg in sys.argv[2:]:
        name, v = arg.split("=", 1); p = v.split(",")
        lon, lat = float(p[0]), float(p[1]); t0 = datetime.fromisoformat(p[2].replace("Z", "+00:00"))
        first = t0.replace(minute=0, second=0, microsecond=0)
        if len(p) > 3 and p[3].startswith("stations:"):
            ue, vn, used = station_mean(p[3].split(":", 1)[1], lon, lat, t0, t0 + timedelta(hours=HOURS)); src = dict(stations=used)
        else:
            us, vs, kinds = [], [], []
            for k in range(HOURS):
                u, w_, kind = hrrr_point(lon, lat, first + timedelta(hours=k)); kinds.append(kind)
                if u is not None:
                    us.append(u); vs.append(w_)
                print(name, first + timedelta(hours=k), kind, u, w_, flush=True)
            ue, vn = float(np.mean(us)), float(np.mean(vs)); src = dict(hrrr_hours=len(us), hour_files=kinds)
        b, c, to = box(lon, lat, ue, vn)
        out[name] = dict(ignition=[lon, lat], ignition_utc=p[2], first_hours=HOURS, mean_wind_ms=round(math.hypot(ue, vn), 2), blowing_to_deg=to,
                         centre=c, box=b, side_km=SIDE_KM + 2 * MARGIN_KM, rule="PROTOCOL-FIRE A37", source=src)
        print(name, out[name], flush=True)
        json.dump(out, open(sys.argv[1], "w"), indent=1)
