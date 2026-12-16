"""Wharton State Forest (Mullica River) fire, Jun 2022: observed outlines for FireSim/EXP-2026-019 (method fixed in its A1).

VIIRS 375 m from the FIRMS yearly US files (S-NPP and NOAA-20), GOES-16 ABI FDC CONUS, Sentinel-2 L2A dNBR
(tiles 18SWJ + 18TWK mosaicked on the UTM 18N 20 m grid). Raw files go to SCRATCH (not kept); tables, the scar and
the chart go to results/pinelands/. Written fresh, 16 Dec 2026.

    python scripts/wharton22_outlines.py viirs|goes|s2|score [--scratch DIR]
"""
import argparse, concurrent.futures as cf, csv, datetime as dt, json, os, re
from pathlib import Path
import numpy as np
import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "pinelands"
CA = os.path.expanduser("~/.ccr/ca-bundle.crt") if os.path.exists(os.path.expanduser("~/.ccr/ca-bundle.crt")) else True
BBOX = (-74.95, 39.45, -74.35, 39.90)          # lon0, lat0, lon1, lat1 (fixed in A1)
D0, D1 = "2022-06-18", "2022-06-26"
FIRMS = {"snpp": "https://firms.modaps.eosdis.nasa.gov/data/country/viirs-snpp/2022/viirs-snpp_2022_United_States.csv",
         "n20": "https://firms.modaps.eosdis.nasa.gov/data/country/viirs-jpss1/2022/viirs-jpss1_2022_United_States.csv"}
STAC = "https://earth-search.aws.element84.com/v1/search"
TILES = ("18SWJ", "18TWK")
REPORTED_AC = 15000          # pool entry P06 (news-reported); the usability line is 0.7-1.3 of this
HA_PER_AC = 0.40468564
T0 = dt.datetime(2022, 6, 19, 12)


def inbox(lon, lat):
    return (lon >= BBOX[0]) & (lon <= BBOX[2]) & (lat >= BBOX[1]) & (lat <= BBOX[3])


# ---------------------------------------------------------------- VIIRS (FIRMS archive)
def viirs(scratch):
    rows = []
    for sat, url in FIRMS.items():
        f = scratch / Path(url).name
        if not f.exists():
            with requests.get(url, stream=True, verify=CA, timeout=300) as r:
                r.raise_for_status()
                with open(f.with_suffix(".part"), "wb") as fh:
                    for ch in r.iter_content(1 << 20):
                        fh.write(ch)
            f.with_suffix(".part").rename(f)
        for r in csv.DictReader(open(f)):
            if not (D0 <= r["acq_date"] <= D1):
                continue
            lo, la = float(r["longitude"]), float(r["latitude"])
            if not inbox(lo, la):
                continue
            hhmm = r["acq_time"].zfill(4)
            rows.append({"sat": sat, "time": f"{r['acq_date']}T{hhmm[:2]}:{hhmm[2:]}:00Z", "lat": la, "lon": lo,
                         "conf": r["confidence"], "frp": float(r["frp"]), "daynight": r["daynight"], "type": r.get("type", "")})
        print(sat, "kept so far", len(rows), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "wharton22_viirs.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(sorted(rows, key=lambda r: r["time"]))


# ---------------------------------------------------------------- GOES-16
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


def goes(scratch):
    import netCDF4
    from pine_outlines import goes_latlon
    keys = []
    for doy, hours in ((170, range(12, 24)), (171, range(0, 6))):
        for h in hours:
            keys += [k for k in s3_list("noaa-goes16", f"ABI-L2-FDCC/2022/{doy:03d}/{h:02d}/") if k.endswith(".nc")]
    (scratch / "goes").mkdir(parents=True, exist_ok=True)
    with cf.ThreadPoolExecutor(16) as ex:
        files = list(ex.map(lambda k: fetch("noaa-goes16", k, scratch / "goes" / Path(k).name), keys))
    win = None; series = []
    for f in sorted(files):
        ds = netCDF4.Dataset(f)
        if win is None:
            lat, lon = goes_latlon(ds)
            ok = inbox(np.nan_to_num(lon, nan=999), np.nan_to_num(lat, nan=999))
            jj, ii = np.nonzero(ok)
            win = (jj.min(), jj.max() + 1, ii.min(), ii.max() + 1)
            glat, glon = lat[win[0]:win[1], win[2]:win[3]], lon[win[0]:win[1], win[2]:win[3]]
        mask = np.ma.filled(ds.variables["Mask"][win[0]:win[1], win[2]:win[3]], 0)
        fire = np.isin(mask, [10, 11, 12, 13, 14, 15, 30, 31, 32, 33, 34, 35])
        pw = np.ma.filled(ds.variables["Power"][win[0]:win[1], win[2]:win[3]], 0)
        t = re.search(r"_s(\d{4})(\d{3})(\d{2})(\d{2})", f.name)
        tt = dt.datetime(int(t.group(1)), 1, 1) + dt.timedelta(days=int(t.group(2)) - 1, hours=int(t.group(3)), minutes=int(t.group(4)))
        pts = [(float(glat[j, i]), float(glon[j, i]), int(mask[j, i]), float(pw[j, i])) for j, i in zip(*np.nonzero(fire))]
        series.append({"time": tt.isoformat() + "Z", "n_fire": int(fire.sum()), "frp_mw": float(np.sum(pw[fire])), "pixels": pts})
        ds.close(); f.unlink()
    (OUT / "wharton22_goes16.json").write_text(json.dumps(series))
    print(len(series), "GOES scans")


# ---------------------------------------------------------------- Sentinel-2 (two tiles, one grid)
def utm_box():
    from pyproj import Transformer
    tr = Transformer.from_crs(4326, 32618, always_xy=True)
    xs, ys = tr.transform([BBOX[0], BBOX[2], BBOX[0], BBOX[2]], [BBOX[1], BBOX[1], BBOX[3], BBOX[3]])
    return (np.floor(min(xs) / 100) * 100, np.floor(min(ys) / 100) * 100, np.ceil(max(xs) / 100) * 100, np.ceil(max(ys) / 100) * 100)


def stac_items():
    r = requests.get(STAC, params={"collections": "sentinel-2-l2a", "bbox": ",".join(map(str, BBOX)),
                                   "datetime": "2022-05-20T00:00:00Z/2022-07-22T00:00:00Z", "limit": 200}, verify=CA, timeout=60)
    return [f for f in r.json()["features"] if any(t in f["id"] for t in TILES)]


def read_band(href, ub):
    import rasterio
    from rasterio.windows import from_bounds
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_CURL_CA_BUNDLE=CA if isinstance(CA, str) else None):
        with rasterio.open("/vsicurl/" + href) as src:
            # every band read on the 20 m grid over the box
            w = from_bounds(*ub, src.transform)
            from rasterio.enums import Resampling
            H, W = int(round((ub[3] - ub[1]) / 20)), int(round((ub[2] - ub[0]) / 20))
            return src.read(1, window=w, boundless=True, fill_value=0, out_shape=(H, W), resampling=Resampling.nearest)


def s2_date(items, date, ub):
    """Mosaic the two tiles of one date: first tile wins where it has data."""
    out = {}
    for f in sorted([i for i in items if f"_{date}_" in i["id"]], key=lambda i: i["id"]):
        for band, key in (("scl", "scl"), ("b8a", "nir08"), ("b12", "swir22")):
            a = read_band(f["assets"][key]["href"], ub)
            out[band] = a if band not in out else np.where(out[band] > 0, out[band], a)
    return out


def s2(scratch):
    ub = utm_box()
    items = stac_items()
    dates = sorted({i["id"].split("_")[2] for i in items})
    info = {}
    for d in dates:
        if not ("20220520" <= d <= "20220618" or "20220623" <= d <= "20220721"):
            continue
        z = s2_date(items, d, ub)
        valid = z["scl"] > 0
        cloud = np.isin(z["scl"], [3, 8, 9, 10])
        info[d] = {"valid": float(valid.mean()), "cloud_of_valid": float(cloud[valid].mean()) if valid.any() else 1.0}
        print(d, info[d], flush=True)
        np.savez_compressed(scratch / f"s2_{d}.npz", ub=np.array(ub), **z)
    pre = [d for d in info if d <= "20220618" and info[d]["valid"] > 0.98]
    post = [d for d in info if d >= "20220623" and info[d]["valid"] > 0.98]
    choice = {"pre": min(pre, key=lambda d: (info[d]["cloud_of_valid"], -int(d))),
              "post": min(post, key=lambda d: (info[d]["cloud_of_valid"], int(d)))}
    (OUT / "wharton22_s2_scenes.json").write_text(json.dumps({"scenes": info, "choice": choice, "utm_box": ub}, indent=1))
    print("choice", choice)


# ---------------------------------------------------------------- score (usability, A1)
def nbr(z):
    b8, b12 = z["b8a"].astype(float), z["b12"].astype(float)
    with np.errstate(invalid="ignore", divide="ignore"):
        return (b8 - b12) / (b8 + b12)


def score(scratch):
    from scipy import ndimage
    from pyproj import Transformer
    tr = Transformer.from_crs(4326, 32618, always_xy=True)
    sc = json.load(open(OUT / "wharton22_s2_scenes.json"))
    pre, post = np.load(scratch / f"s2_{sc['choice']['pre']}.npz"), np.load(scratch / f"s2_{sc['choice']['post']}.npz")
    ub = sc["utm_box"]
    T = np.array([20.0, 0, ub[0], 0, -20.0, ub[3]])
    bad = np.isin(pre["scl"], [0, 1, 3, 8, 9, 10]) | np.isin(post["scl"], [0, 1, 3, 8, 9, 10])
    water = (pre["scl"] == 6) | (post["scl"] == 6)
    d = nbr(pre) - nbr(post)
    burnt = (d >= 0.10) & ~bad & ~water
    lab, n = ndimage.label(burnt, structure=np.ones((3, 3)))
    det = [r for r in csv.DictReader(open(OUT / "wharton22_viirs.csv")) if r["type"] in ("0", "")]
    x, y = tr.transform([float(r["lon"]) for r in det], [float(r["lat"]) for r in det])
    col = ((np.array(x) - T[2]) / T[0]).astype(int); row = ((np.array(y) - T[5]) / T[4]).astype(int)
    H, W = burnt.shape
    ins = (row >= 0) & (row < H) & (col >= 0) & (col < W)
    hit = np.zeros_like(burnt)
    hit[row[ins], col[ins]] = True
    hit = ndimage.binary_dilation(hit, iterations=20)       # 400 m at 20 m
    keep = np.unique(lab[hit & burnt]); keep = keep[keep > 0]
    scar = np.isin(lab, keep)
    area_ha = scar.sum() * 0.04
    near = ndimage.binary_dilation(scar, iterations=20)
    p2 = float(np.mean([near[r, c] if ok else False for r, c, ok in zip(row, col, ins)]))
    times = np.array([dt.datetime.fromisoformat(r["time"][:19]) for r in det])
    # GOES first fire pixel within 3 km of the scar box on 19 Jun
    goes = json.load(open(OUT / "wharton22_goes16.json"))
    rr, cc = np.nonzero(scar)
    gx0, gx1 = T[2] + cc.min() * 20 - 3000, T[2] + cc.max() * 20 + 3000
    gy0, gy1 = T[5] - rr.max() * 20 - 3000, T[5] - rr.min() * 20 + 3000
    first = None; series = []
    for g in goes:
        k = 0; frp = 0.0
        for la, lo, m, pw in g["pixels"]:
            px, py = tr.transform(lo, la)
            if gx0 <= px <= gx1 and gy0 <= py <= gy1:
                k += 1; frp += max(pw, 0)
        series.append((g["time"], k, frp))
        if k and first is None:
            first = g["time"]
    passes = sorted(set(times))
    usable = bool(0.7 <= area_ha / (REPORTED_AC * HA_PER_AC) <= 1.3 and p2 >= 0.90)
    res = {"experiment": "FireSim/EXP-2026-019 (Wharton 2022 outlines)", "pre": sc["choice"]["pre"], "post": sc["choice"]["post"],
           "scar_ha": area_ha, "reported_ha": REPORTED_AC * HA_PER_AC, "scar_ratio": area_ha / (REPORTED_AC * HA_PER_AC),
           "share_det_within_400m": p2, "n_det": len(det), "usable": usable, "goes_first": first,
           "viirs_passes": [{"time": p.isoformat() + "Z", "n": int((times == p).sum()),
                             "daynight": next(r["daynight"] for r, tt in zip(det, times) if tt == p)} for p in passes],
           "n_components_kept": int(len(keep)), "bad_share_in_box": float(bad.mean()), "goes_series": series}
    (OUT / "wharton22_outlines.json").write_text(json.dumps(res, indent=1, default=str))
    np.savez_compressed(OUT / "wharton22_scar_20m.npz", scar=scar.astype(np.uint8), transform=T, crs="EPSG:32618")
    chart(res, scar, d, T, x, y, times, series)
    print(json.dumps({k: v for k, v in res.items() if k != "goes_series"}, indent=1, default=str))


def chart(res, scar, d, T, x, y, times, series):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(15, 6.5), gridspec_kw={"width_ratios": [1.15, 1]})
    H, W = scar.shape
    ext = [T[2] / 1e3, (T[2] + W * T[0]) / 1e3, (T[5] + H * T[4]) / 1e3, T[5] / 1e3]
    rows, cols = np.nonzero(scar); pad = 150
    r0, r1, c0, c1 = max(rows.min() - pad, 0), min(rows.max() + pad, H), max(cols.min() - pad, 0), min(cols.max() + pad, W)
    a = ax[0]
    a.imshow(np.clip(d, -0.2, 0.8), cmap="Greys", extent=ext, vmin=-0.2, vmax=0.8)
    a.contour(np.arange(W) * T[0] / 1e3 + T[2] / 1e3, np.arange(H) * T[4] / 1e3 + T[5] / 1e3, scar, levels=[0.5], colors="#d62728", linewidths=1.2)
    t0 = dt.datetime.fromisoformat(res["goes_first"][:19]) if res["goes_first"] else T0
    hrs = np.array([(tt - t0).total_seconds() / 3600 for tt in times])
    s = a.scatter(np.array(x) / 1e3, np.array(y) / 1e3, c=hrs, s=9, cmap="viridis", vmin=0, vmax=72)
    a.set_xlim(ext[0] + c0 * T[0] / 1e3, ext[0] + c1 * T[0] / 1e3); a.set_ylim(ext[3] + r1 * T[4] / 1e3, ext[3] + r0 * T[4] / 1e3)
    a.set_xlabel("UTM 18N easting (km)"); a.set_ylabel("northing (km)")
    a.set_title(f"Wharton State Forest fire, Jun 2022 (observed)\nred: Sentinel-2 dNBR >= 0.10 ({res['pre']} -> {res['post']}), "
                f"{res['scar_ha']:.0f} ha vs {res['reported_ha']:.0f} reported\ndots: VIIRS 375 m detections, colour = hours after GOES first sees it", fontsize=9.5)
    fig.colorbar(s, ax=a, shrink=0.7).set_label("hours after GOES-16 first fire pixel")
    b = ax[1]
    tt = [dt.datetime.fromisoformat(s_[:19]) for s_, _, _ in series]
    b.plot(tt, [k for _, k, _ in series], color="#ff7f0e", lw=1, label="GOES-16 fire pixels near the scar (2 km, 5 min), observed")
    for p in res["viirs_passes"]:
        b.axvline(dt.datetime.fromisoformat(p["time"][:19]), color="#2ca02c", lw=0.8, ls="--")
    b.set_xlim(dt.datetime(2022, 6, 19, 12), dt.datetime(2022, 6, 21, 6)); b.tick_params(axis="x", rotation=30)
    b.set_ylabel("GOES-16 fire pixels"); b.legend(loc="upper left", fontsize=8.5)
    b.set_title("Timeline, UTC; green dashes = VIIRS passes with detections", fontsize=10)
    fig.text(0.01, 0.01, "Sources: NASA FIRMS VIIRS 375 m (S-NPP, NOAA-20), NOAA GOES-16 ABI FDC, Contains modified Copernicus Sentinel "
             "data 2022. Reported acres: news reports (pool P06). FireSim EXP-2026-019 A1, no model output.", fontsize=7.5)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(OUT / "65_wharton22_outlines.png", dpi=130)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["viirs", "goes", "s2", "score"])
    ap.add_argument("--scratch", default=os.path.expanduser("~/scratch/wharton22"))
    a = ap.parse_args()
    sc = Path(a.scratch); sc.mkdir(parents=True, exist_ok=True)
    import sys; sys.path.insert(0, str(Path(__file__).parent))
    {"viirs": viirs, "goes": goes, "s2": s2, "score": score}[a.step](sc)
