"""Jones Road 2025 timed outlines from open satellites (FireSim/EXP-2026-012). Written fresh, 16 Dec 2026.

VIIRS 375 m active fire (NOAA Enterprise EFIRE-VIIRSI, NOAA-20 / S-NPP / NOAA-21), GOES-19 ABI FDC CONUS (5 min, 2 km)
and Sentinel-2 L2A (tile 18TWK) dNBR. Raw files go to SCRATCH (not kept); tables and the chart go to results/pinelands/.

    python scripts/pine_outlines.py viirs|goes|s2|score [--scratch DIR]
"""
import argparse, concurrent.futures as cf, datetime as dt, json, os, re, sys
from pathlib import Path
import numpy as np
import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "pinelands"
CA = os.path.expanduser("~/.ccr/ca-bundle.crt") if os.path.exists(os.path.expanduser("~/.ccr/ca-bundle.crt")) else True
BBOX = (-74.60, 39.60, -74.00, 40.00)          # lon0, lat0, lon1, lat1 (fixed in the proposal)
DAYS = ["2025-04-22", "2025-04-23", "2025-04-24", "2025-04-25", "2025-04-26"]
SATS = {"n20": "noaa-nesdis-n20-pds", "snpp": "noaa-nesdis-snpp-pds", "n21": "noaa-nesdis-n21-pds"}
REPORTED = [("2025-04-22T18:08Z", 150), ("2025-04-22T21:07Z", 1200), ("2025-04-23T00:10Z", 3200),
            ("2025-04-23T02:46Z", 8500), ("2025-04-23T11:51Z", 11500), ("2025-04-24T14:20Z", 15000),
            ("2025-04-27T16:16Z", 15300)]  # NJ Forest Fire Service posts via Wikipedia "Jones Road Fire" (EDT->UTC)


def s3_list(bucket, prefix):
    out, tok = [], None
    while True:
        p = {"list-type": "2", "prefix": prefix}
        if tok:
            p["continuation-token"] = tok
        r = requests.get(f"https://{bucket}.s3.amazonaws.com/", params=p, verify=CA, timeout=60).text
        out += re.findall(r"<Key>([^<]+)</Key>", r)
        m = re.search(r"<NextContinuationToken>([^<]+)", r)
        if not m:
            return out
        tok = m.group(1)


def fetch(bucket, key, dest):
    dest = Path(dest)
    import time
    for attempt in range(5):
        if dest.exists():
            return dest
        try:
            r = requests.get(f"https://{bucket}.s3.amazonaws.com/{key}", verify=CA, timeout=120)
            r.raise_for_status()
            tmp = dest.with_suffix(".part"); tmp.write_bytes(r.content); tmp.rename(dest)
        except requests.RequestException:
            time.sleep(2 * (attempt + 1))
    return dest


def inbox(lon, lat):
    return (lon >= BBOX[0]) & (lon <= BBOX[2]) & (lat >= BBOX[1]) & (lat <= BBOX[3])


# ---------------------------------------------------------------- VIIRS
def viirs(scratch):
    import netCDF4
    from shapely import wkt
    from shapely.geometry import box
    sbox = box(*BBOX)
    rows, passes = [], []
    for sat, bucket in SATS.items():
        for day in DAYS:
            y, m, d = day.split("-")
            keys = s3_list(bucket, f"VIIRS_EFIRE_VIIRSI_EDR/{y}/{m}/{d}/")
            keep = []
            for k in keys:
                t = re.search(r"_s(\d{8})(\d{2})(\d{2})", k)
                h = int(t.group(2)) + int(t.group(3)) / 60
                if 4.5 <= h <= 9.0 or 15.5 <= h <= 20.0:
                    keep.append(k)
            (scratch / sat).mkdir(parents=True, exist_ok=True)
            with cf.ThreadPoolExecutor(16) as ex:
                files = list(ex.map(lambda k: fetch(bucket, k, scratch / sat / Path(k).name), keep))
            for f in files:
                ds = netCDF4.Dataset(f)
                try:
                    g = wkt.loads(ds.getncattr("geospatial_bounds"))
                except Exception:
                    ds.close(); f.unlink(); continue
                if not g.intersects(sbox):
                    ds.close(); f.unlink(); continue
                t0 = ds.getncattr("time_coverage_start")
                passes.append({"sat": sat, "start": t0})
                n = ds.variables["FP_Latitude"].shape[0]
                if n:
                    la = ds.variables["FP_Latitude"][:]; lo = ds.variables["FP_Longitude"][:]
                    sel = inbox(lo, la)
                    def v(name, i, cast):
                        x = ds.variables[name][i]
                        return -1 if np.ma.is_masked(x) else cast(x)
                    for i in np.nonzero(sel)[0]:
                        rows.append({"sat": sat, "time": t0, "lat": float(la[i]), "lon": float(lo[i]),
                                     "conf": v("FP_Confidence", i, int),
                                     "frp": v("FP_FireRadiativePower", i, float),
                                     "day": v("FP_Day", i, int),
                                     "persistent": v("FP_PersistentAnomalyCategory", i, int)})
                ds.close()
            print(sat, day, len(keep), "granules read;", len(rows), "detections so far", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    import csv
    with open(OUT / "jones_viirs.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["sat", "time", "lat", "lon", "conf", "frp", "day", "persistent"])
        w.writeheader(); w.writerows(rows)
    (OUT / "jones_viirs_passes.json").write_text(json.dumps(sorted(passes, key=lambda p: p["start"]), indent=0))


# ---------------------------------------------------------------- GOES-19
def goes_latlon(ds):
    p = ds.variables["goes_imager_projection"]
    x = ds.variables["x"][:]; y = ds.variables["y"][:]
    X, Y = np.meshgrid(x, y)
    req, rpol, H = p.semi_major_axis, p.semi_minor_axis, p.perspective_point_height + p.semi_major_axis
    l0 = np.deg2rad(p.longitude_of_projection_origin)
    a = np.sin(X) ** 2 + np.cos(X) ** 2 * (np.cos(Y) ** 2 + (req / rpol) ** 2 * np.sin(Y) ** 2)
    b = -2 * H * np.cos(X) * np.cos(Y)
    c = H ** 2 - req ** 2
    with np.errstate(invalid="ignore"):
        rs = (-b - np.sqrt(b ** 2 - 4 * a * c)) / (2 * a)
    sx = rs * np.cos(X) * np.cos(Y); sy = -rs * np.sin(X); sz = rs * np.cos(X) * np.sin(Y)
    lat = np.rad2deg(np.arctan((req / rpol) ** 2 * sz / np.sqrt((H - sx) ** 2 + sy ** 2)))
    lon = np.rad2deg(l0 - np.arctan(sy / (H - sx)))
    return lat, lon


def goes(scratch):
    import netCDF4
    keys = []
    for doy, hours in ((112, range(16, 24)), (113, range(0, 13))):
        for h in hours:
            keys += [k for k in s3_list("noaa-goes19", f"ABI-L2-FDCC/2025/{doy:03d}/{h:02d}/") if k.endswith(".nc")]
    (scratch / "goes").mkdir(parents=True, exist_ok=True)
    with cf.ThreadPoolExecutor(16) as ex:
        files = list(ex.map(lambda k: fetch("noaa-goes19", k, scratch / "goes" / Path(k).name), keys))
    win = None; series = []
    for f in sorted(files):
        ds = netCDF4.Dataset(f)
        if win is None:
            lat, lon = goes_latlon(ds)
            ok = inbox(np.nan_to_num(lon, nan=999), np.nan_to_num(lat, nan=999))
            jj, ii = np.nonzero(ok)
            win = (jj.min(), jj.max() + 1, ii.min(), ii.max() + 1)
            glat, glon = lat[win[0]:win[1], win[2]:win[3]], lon[win[0]:win[1], win[2]:win[3]]
        mask = ds.variables["Mask"][win[0]:win[1], win[2]:win[3]]
        mask = np.ma.filled(mask, 0)
        fire = np.isin(mask, [10, 11, 12, 13, 14, 15, 30, 31, 32, 33, 34, 35])
        pw = np.ma.filled(ds.variables["Power"][win[0]:win[1], win[2]:win[3]], 0)
        t = re.search(r"_s(\d{4})(\d{3})(\d{2})(\d{2})", f.name)
        tt = dt.datetime(int(t.group(1)), 1, 1) + dt.timedelta(days=int(t.group(2)) - 1, hours=int(t.group(3)), minutes=int(t.group(4)))
        pts = [(float(glat[j, i]), float(glon[j, i]), int(mask[j, i]), float(pw[j, i])) for j, i in zip(*np.nonzero(fire))]
        series.append({"time": tt.isoformat() + "Z", "n_fire": int(fire.sum()), "frp_mw": float(np.sum(pw[fire])), "pixels": pts})
        ds.close(); f.unlink()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "jones_goes19.json").write_text(json.dumps(series))
    print(len(series), "GOES scans")


# ---------------------------------------------------------------- Sentinel-2
S2 = "https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/18/T/WK/2025/{m}/{scene}/{band}.tif"


def s2_read(scene, band, utm_box):
    import rasterio
    from rasterio.windows import from_bounds
    m = int(scene.split("_")[2][4:6])
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_CURL_CA_BUNDLE=CA if isinstance(CA, str) else None):
        with rasterio.open("/vsicurl/" + S2.format(m=m, scene=scene, band=band)) as src:
            w = from_bounds(*utm_box, src.transform)
            a = src.read(1, window=w, boundless=True, fill_value=0)
            return a, src.window_transform(w)


def s2(scratch):
    from pyproj import Transformer
    tr = Transformer.from_crs(4326, 32618, always_xy=True)
    x0, y0 = tr.transform(BBOX[0], BBOX[1]); x1, y1 = tr.transform(BBOX[2], BBOX[3])
    ub = (round(x0, -2), round(y0, -2), round(x1, -2), round(y1, -2))
    scenes = ["S2C_18TWK_20250401_0_L2A", "S2A_18TWK_20250403_0_L2A", "S2C_18TWK_20250404_0_L2A",
              "S2B_18TWK_20250406_0_L2A", "S2B_18TWK_20250409_0_L2A", "S2C_18TWK_20250411_0_L2A",
              "S2C_18TWK_20250421_0_L2A", "S2B_18TWK_20250419_0_L2A", "S2B_18TWK_20250416_0_L2A",
              "S2A_18TWK_20250423_0_L2A", "S2C_18TWK_20250424_0_L2A", "S2B_18TWK_20250426_0_L2A",
              "S2B_18TWK_20250429_0_L2A", "S2C_18TWK_20250501_0_L2A", "S2C_18TWK_20250504_0_L2A",
              "S2B_18TWK_20250506_0_L2A", "S2B_18TWK_20250509_0_L2A"]
    info = {}
    for sc in scenes:
        try:
            scl, T = s2_read(sc, "SCL", ub)
        except Exception as e:
            print(sc, "SCL failed", e); continue
        # statistics on the core fire box only (the outer box runs off the tile to the south)
        fx0, fy0 = tr.transform(-74.45, 39.76); fx1, fy1 = tr.transform(-74.12, 39.90)
        c0 = int((fx0 - ub[0]) / 20); c1 = int((fx1 - ub[0]) / 20); r0 = int((ub[3] - fy1) / 20); r1 = int((ub[3] - fy0) / 20)
        core = scl[r0:r1, c0:c1]
        valid = core > 0
        cloud = np.isin(core, [3, 8, 9, 10])
        info[sc] = {"valid": float(valid.mean()), "cloud_of_valid": float(cloud[valid].mean()) if valid.any() else 1.0}
        print(sc, info[sc], flush=True)
        if (info[sc]["valid"] > 0.98 and info[sc]["cloud_of_valid"] < 0.3) or "20250423" in sc or "20250424" in sc:
            b8, T = s2_read(sc, "B8A", ub); b12, _ = s2_read(sc, "B12", ub)
            np.savez_compressed(scratch / f"{sc}.npz", b8a=b8, b12=b12, scl=scl,
                                transform=np.array(T)[:6], ub=np.array(ub))
    (OUT / "jones_s2_scenes.json").write_text(json.dumps(info, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["viirs", "goes", "s2"])
    ap.add_argument("--scratch", default=os.path.expanduser("~/scratch/pinelands"))
    a = ap.parse_args()
    sc = Path(a.scratch); sc.mkdir(parents=True, exist_ok=True)
    {"viirs": viirs, "goes": goes, "s2": s2}[a.step](sc)
