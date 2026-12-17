"""P14 Pasadena Road fire (Brendan T. Byrne State Forest, 26 Jun 2022): observed outline for FireSim/EXP-2026-035.

Sentinel-2 L2A dNBR straight from the sentinel-cogs bucket (tile 18TWK, the only tile listed over the box), GOES-16 ABI FDC CONUS.
Method and pass line fixed in experiments/active/EXP-2026-035-pasadena-outline.md before any scene was read. Raw files go to
SCRATCH; the scar, tables and chart go to results/pinelands/. Written fresh, 17 Dec 2026 (helpers from wharton22_outlines.py).

    python scripts/p14_outlines.py s2|goes|score [--scratch DIR]
"""
import argparse, concurrent.futures as cf, datetime as dt, json, os, re, sys
from pathlib import Path
import numpy as np
import requests

sys.path.insert(0, str(Path(__file__).parent))
import wharton22_outlines as W  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "pinelands"
CA = W.CA
BBOX = (-74.65, 39.82, -74.30, 40.02)
REPORTED_AC = 315
HA_PER_AC = W.HA_PER_AC
BUCKET = "https://sentinel-cogs.s3.us-west-2.amazonaws.com"


def items():
    out = []
    for m in (6, 7):
        r = requests.get(BUCKET + "/", params={"list-type": "2", "prefix": f"sentinel-s2-l2a-cogs/18/T/WK/2022/{m}/", "delimiter": "/"},
                         verify=CA, timeout=60).text
        out += [p.rstrip("/") for p in re.findall(r"<Prefix>([^<]+/)</Prefix>", r) if p.count("/") == 7]
    return out


def utm_box():
    W.BBOX = BBOX
    return W.utm_box()


def s2(scratch):
    ub = utm_box()
    info = {}
    for p in items():
        name = p.split("/")[-1]; d = name.split("_")[2]
        if not ("20220606" <= d <= "20220625" or "20220628" <= d <= "20220727"):
            continue
        z = {b: W.read_band(f"{BUCKET}/{p}/{k}.tif", ub) for b, k in (("scl", "SCL"), ("b8a", "B8A"), ("b12", "B12"))}
        valid = z["scl"] > 0
        cloud = np.isin(z["scl"], [3, 8, 9, 10])
        key = d + ("" if name.endswith("_0_L2A") else "_" + name.split("_")[3])
        info[key] = {"valid": float(valid.mean()), "cloud_of_valid": float(cloud[valid].mean()) if valid.any() else 1.0}
        print(key, info[key], flush=True)
        np.savez_compressed(scratch / f"s2_{key}.npz", ub=np.array(ub), **z)
    pre = [d for d in info if d[:8] <= "20220625" and info[d]["valid"] > 0.98]
    post = [d for d in info if d[:8] >= "20220628" and info[d]["valid"] > 0.98]
    choice = {"pre": min(pre, key=lambda d: (info[d]["cloud_of_valid"], -int(d[:8]))),
              "post": min(post, key=lambda d: (info[d]["cloud_of_valid"], int(d[:8])))}
    (OUT / "p14_s2_scenes.json").write_text(json.dumps({"scenes": info, "choice": choice, "utm_box": ub}, indent=1))
    print("choice", choice)


def goes(scratch):
    import netCDF4
    from pine_outlines import goes_latlon
    W.BBOX = BBOX
    keys = []
    for doy, hours in ((177, range(12, 24)), (178, range(0, 24))):
        for h in hours:
            keys += [k for k in W.s3_list("noaa-goes16", f"ABI-L2-FDCC/2022/{doy:03d}/{h:02d}/") if k.endswith(".nc")]
    (scratch / "goes").mkdir(parents=True, exist_ok=True)
    with cf.ThreadPoolExecutor(16) as ex:
        files = list(ex.map(lambda k: W.fetch("noaa-goes16", k, scratch / "goes" / Path(k).name), keys))
    win = None; series = []
    for f in sorted(files):
        ds = netCDF4.Dataset(f)
        if win is None:
            lat, lon = goes_latlon(ds)
            ok = W.inbox(np.nan_to_num(lon, nan=999), np.nan_to_num(lat, nan=999))
            jj, ii = np.nonzero(ok)
            win = (jj.min(), jj.max() + 1, ii.min(), ii.max() + 1)
            glat, glon = lat[win[0]:win[1], win[2]:win[3]], lon[win[0]:win[1], win[2]:win[3]]
        mask = np.ma.filled(ds.variables["Mask"][win[0]:win[1], win[2]:win[3]], 0)
        fire = np.isin(mask, [10, 11, 12, 13, 14, 15, 30, 31, 32, 33, 34, 35])
        pw = np.ma.filled(ds.variables["Power"][win[0]:win[1], win[2]:win[3]], 0)
        t = re.search(r"_s(\d{4})(\d{3})(\d{2})(\d{2})", f.name)
        tt = dt.datetime(int(t.group(1)), 1, 1) + dt.timedelta(days=int(t.group(2)) - 1, hours=int(t.group(3)), minutes=int(t.group(4)))
        pts = [(float(glat[j, i]), float(glon[j, i]), int(mask[j, i]), float(pw[j, i])) for j, i in zip(*np.nonzero(fire))]
        series.append({"time": tt.isoformat() + "Z", "n_fire": int(fire.sum()), "pixels": pts})
        ds.close(); f.unlink()
    (OUT / "p14_goes16.json").write_text(json.dumps(series))
    print(len(series), "GOES scans,", sum(s["n_fire"] > 0 for s in series), "with fire pixels")


def score(scratch):
    from scipy import ndimage
    from pyproj import Transformer
    tr = Transformer.from_crs(4326, 32618, always_xy=True)
    sc = json.load(open(OUT / "p14_s2_scenes.json"))
    pre, post = np.load(scratch / f"s2_{sc['choice']['pre']}.npz"), np.load(scratch / f"s2_{sc['choice']['post']}.npz")
    ub = sc["utm_box"]
    T = np.array([20.0, 0, ub[0], 0, -20.0, ub[3]])
    bad = np.isin(pre["scl"], [0, 1, 3, 8, 9, 10]) | np.isin(post["scl"], [0, 1, 3, 8, 9, 10])
    water = (pre["scl"] == 6) | (post["scl"] == 6)
    d = W.nbr(pre) - W.nbr(post)
    burnt = (d >= 0.10) & ~bad & ~water
    lab, n = ndimage.label(burnt, structure=np.ones((3, 3)))
    sizes = ndimage.sum(np.ones_like(lab), lab, index=np.arange(1, n + 1)) * 0.04   # ha
    goes = json.load(open(OUT / "p14_goes16.json"))
    gp = [(la, lo, g["time"]) for g in goes for la, lo, m, pw in g["pixels"]]
    H, Wd = burnt.shape
    first = min((t for _, _, t in gp), default=None)
    if gp:
        x, y = tr.transform([p[1] for p in gp], [p[0] for p in gp])
        hit = np.zeros_like(burnt)
        col = ((np.array(x) - T[2]) / T[0]).astype(int); row = ((np.array(y) - T[5]) / T[4]).astype(int)
        ins = (row >= 0) & (row < H) & (col >= 0) & (col < Wd)
        hit[row[ins], col[ins]] = True
        hit = ndimage.binary_dilation(hit, iterations=150)    # 3 km at 20 m
        keep = np.unique(lab[hit & burnt]); keep = keep[keep > 0]
        keep = keep[sizes[keep - 1] >= 1.0]
        tie = "GOES-16"
    else:
        big = np.argmax(sizes) + 1
        keep = np.array([big]) if sizes[big - 1] >= 20 else np.array([], int)
        tie = "none (no satellite time tie)"
    scar = np.isin(lab, keep)
    # one fire: every kept component within 500 m of the largest one
    comp_ha = sorted([float(sizes[k - 1]) for k in keep], reverse=True)
    one = True
    if len(keep) > 1:
        bigk = keep[np.argmax(sizes[keep - 1])]
        near = ndimage.binary_dilation(lab == bigk, iterations=25)
        one = all((near & (lab == k)).any() for k in keep)
    area_ha = float(scar.sum() * 0.04)
    ratio = area_ha / (REPORTED_AC * HA_PER_AC)
    usable = bool(0.7 <= ratio <= 1.3 and one)
    # top 10 burned components in the box, for the record (prescribed burns and other fires)
    top = sorted([(float(s), int(i + 1)) for i, s in enumerate(sizes)], reverse=True)[:10]
    cen = []
    for s, k in top:
        rr, cc = np.nonzero(lab == k)
        lo, la = Transformer.from_crs(32618, 4326, always_xy=True).transform(T[2] + cc.mean() * 20, T[5] - rr.mean() * 20)
        cen.append({"ha": round(s, 1), "lat": round(la, 4), "lon": round(lo, 4), "kept": bool(k in keep)})
    res = {"experiment": "FireSim/EXP-2026-035", "pre": sc["choice"]["pre"], "post": sc["choice"]["post"], "tie": tie,
           "goes_first": first, "goes_scans_with_fire": sum(g["n_fire"] > 0 for g in goes), "goes_pixels": len(gp),
           "scar_ha": area_ha, "reported_ha": REPORTED_AC * HA_PER_AC, "scar_ratio": ratio, "components_kept_ha": comp_ha,
           "one_fire": one, "usable": usable, "largest_components_in_box": cen, "bad_share_in_box": float(bad.mean())}
    (OUT / "p14_outlines.json").write_text(json.dumps(res, indent=1))
    np.savez_compressed(OUT / "p14_scar_20m.npz", scar=scar.astype(np.uint8), transform=T, crs="EPSG:32618")
    chart(res, scar, d, T, gp, tr)
    print(json.dumps(res, indent=1))


def chart(res, scar, d, T, gp, tr):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    H, Wd = scar.shape
    ext = [T[2] / 1e3, (T[2] + Wd * T[0]) / 1e3, (T[5] + H * T[4]) / 1e3, T[5] / 1e3]
    fig, a = plt.subplots(figsize=(9, 7.5))
    a.imshow(np.clip(d, -0.2, 0.8), cmap="Greys", extent=ext, vmin=-0.2, vmax=0.8)
    if scar.any():
        a.contour(np.arange(Wd) * T[0] / 1e3 + T[2] / 1e3, np.arange(H) * T[4] / 1e3 + T[5] / 1e3, scar, levels=[0.5], colors="#d62728", linewidths=1.4)
        rr, cc = np.nonzero(scar); pad = 250
        a.set_xlim(ext[0] + max(cc.min() - pad, 0) * 0.02, ext[0] + min(cc.max() + pad, Wd) * 0.02)
        a.set_ylim(ext[3] - min(rr.max() + pad, H) * 0.02, ext[3] - max(rr.min() - pad, 0) * 0.02)
    if gp:
        x, y = tr.transform([p[1] for p in gp], [p[0] for p in gp])
        a.scatter(np.array(x) / 1e3, np.array(y) / 1e3, s=60, facecolors="none", edgecolors="#ff7f0e", label="GOES-16 fire pixel centres (2 km)")
        a.legend(loc="lower left", fontsize=8.5)
    a.set_xlabel("UTM 18N easting (km)"); a.set_ylabel("northing (km)")
    a.set_title(f"Pasadena Road fire, Brendan T. Byrne State Forest, 26 Jun 2022 (OBSERVED)\nred: Sentinel-2 dNBR >= 0.10 "
                f"({res['pre']} -> {res['post']}): {res['scar_ha']:.0f} ha vs {res['reported_ha']:.0f} ha reported "
                f"(ratio {res['scar_ratio']:.2f}); time tie: {res['tie']}", fontsize=9.5)
    fig.text(0.01, 0.01, "Grey: dNBR (darker = more burned). Sources: Contains modified Copernicus Sentinel data 2022 (sentinel-cogs, AWS), "
             "NOAA GOES-16 ABI FDC. Reported acres: CBS Philadelphia 27 Jun 2022. FireSim EXP-2026-035, no model output.", fontsize=7)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(OUT / "81_p14_pasadena_outline.png", dpi=130)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["s2", "goes", "score"])
    ap.add_argument("--scratch", default=os.path.expanduser("~/scratch/p14"))
    a = ap.parse_args()
    sc = Path(a.scratch); sc.mkdir(parents=True, exist_ok=True)
    {"s2": s2, "goes": goes, "score": score}[a.step](sc)
