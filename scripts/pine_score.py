"""Score EXP-2026-012 (Jones Road timed outlines) from the files pine_outlines.py wrote. Written fresh, 16 Dec 2026.

    python scripts/pine_score.py [--scratch DIR]
Outputs results/pinelands/exp012_result.json and results/pinelands/57_jones_road_outlines.png.
"""
import argparse, csv, datetime as dt, json, os
from pathlib import Path
import numpy as np
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "pinelands"
PRE, POST, MID = "S2B_18TWK_20250409_0_L2A", "S2B_18TWK_20250429_0_L2A", "S2A_18TWK_20250423_0_L2A"
REPORTED = [("2025-04-22T18:08", 150), ("2025-04-22T21:07", 1200), ("2025-04-23T00:10", 3200),
            ("2025-04-23T02:46", 8500), ("2025-04-23T11:51", 11500), ("2025-04-24T14:20", 15000),
            ("2025-04-27T16:16", 15300)]
HA_PER_AC = 0.40468564


def t(s):
    return dt.datetime.fromisoformat(s.replace("Z", "")[:19])


def nbr(z):
    b8, b12 = z["b8a"].astype(float), z["b12"].astype(float)
    with np.errstate(invalid="ignore", divide="ignore"):
        return (b8 - b12) / (b8 + b12)


def main(scratch):
    from pyproj import Transformer
    tr = Transformer.from_crs(4326, 32618, always_xy=True)
    pre, post = np.load(scratch / f"{PRE}.npz"), np.load(scratch / f"{POST}.npz")
    T = pre["transform"]; ub = pre["ub"]          # affine a,b,c,d,e,f
    bad = np.isin(pre["scl"], [0, 1, 3, 8, 9, 10]) | np.isin(post["scl"], [0, 1, 3, 8, 9, 10])
    water = (pre["scl"] == 6) | (post["scl"] == 6)
    d = nbr(pre) - nbr(post)
    burnt = (d >= 0.10) & ~bad & ~water
    lab, n = ndimage.label(burnt, structure=np.ones((3, 3)))
    # detections
    det = list(csv.DictReader(open(OUT / "jones_viirs.csv")))
    det = [r for r in det if int(r["persistent"]) <= 0]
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
    # P2: detections within 400 m of the scar
    near = ndimage.binary_dilation(scar, iterations=20)
    p2 = float(np.mean([near[r, c] if ok else False for r, c, ok in zip(row, col, ins)]))
    # P4: night pass 05-08Z 23 Apr
    times = np.array([t(r["time"]) for r in det])
    night = [tt for tt in sorted(set(times)) if dt.datetime(2025, 4, 23, 5) <= tt <= dt.datetime(2025, 4, 23, 8)]
    p4 = {}
    xs = (np.arange(W) * T[0] + T[2])
    for tn in night:
        upto = times <= tn + dt.timedelta(minutes=3)
        xmin, xmax = np.min(np.array(x)[upto]), np.max(np.array(x)[upto])
        band = (xs >= xmin - 187) & (xs <= xmax + 187)
        a = scar[:, band].sum() * 0.04
        rep = np.interp((tn - dt.datetime(2025, 4, 22)).total_seconds(),
                        [(t(s) - dt.datetime(2025, 4, 22)).total_seconds() for s, _ in REPORTED],
                        [v * HA_PER_AC for _, v in REPORTED])
        p4[tn.isoformat() + "Z"] = {"scar_in_band_ha": a, "ratio_to_11500ac": a / (11500 * HA_PER_AC),
                                    "ratio_to_interp_reported": a / rep, "interp_reported_ha": rep,
                                    "n_det_so_far": int(upto.sum())}
    # P3: GOES first fire pixel near the scar
    goes = json.load(open(OUT / "jones_goes19.json"))
    gx0, gy0 = T[2] + np.min(np.nonzero(scar)[1]) * T[0], T[5] + np.max(np.nonzero(scar)[0]) * T[4]
    gx1, gy1 = T[2] + np.max(np.nonzero(scar)[1]) * T[0], T[5] + np.min(np.nonzero(scar)[0]) * T[4]
    first = None; series = []
    for g in goes:
        k = 0; frp = 0.0
        for la, lo, m, pw in g["pixels"]:
            px, py = tr.transform(lo, la)
            if gx0 - 3000 <= px <= gx1 + 3000 and gy0 - 3000 <= py <= gy1 + 3000:
                k += 1; frp += max(pw, 0)
        series.append((g["time"], k, frp))
        if k and first is None:
            first = g["time"]
    # mid-fire S2 look (23 Apr), report only
    mid = None
    if (scratch / f"{MID}.npz").exists():
        m = np.load(scratch / f"{MID}.npz")
        dm = nbr(pre) - nbr(m)
        clear = ~np.isin(m["scl"], [0, 1, 3, 8, 9, 10])
        mid = {"clear_share_of_final_scar": float(clear[scar].mean()),
               "burnt_in_clear_final_scar": float(((dm >= 0.10) & clear & scar).sum() / max((clear & scar).sum(), 1))}
    res = {
        "experiment": "FireSim/EXP-2026-012", "pre": PRE, "post": POST,
        "P1_scar_ha": area_ha, "P1_reported_ha": 15300 * HA_PER_AC, "P1_ratio": area_ha / (15300 * HA_PER_AC),
        "P1_pass": bool(5000 <= area_ha <= 7400),
        "P2_share_within_400m": p2, "P2_n": len(det), "P2_pass": bool(p2 >= 0.90),
        "P3_goes_first": first, "P3_in_window": bool(first and "2025-04-22T17:00" <= first[:16] <= "2025-04-22T18:30"),
        "P4_night_passes": p4,
        "P4_pass": bool(p4 and any(0.6 <= v["ratio_to_11500ac"] <= 1.4 for v in p4.values())),
        "mid_fire_s2_23apr": mid, "n_components_kept": int(len(keep)),
        "cloud_or_bad_share_in_box": float(bad.mean()),
        "goes_series": series,
    }
    (OUT / "exp012_result.json").write_text(json.dumps(res, indent=1, default=str))
    np.savez_compressed(OUT / "jones_scar_20m.npz", scar=scar.astype(np.uint8), transform=T, crs="EPSG:32618")
    chart(res, scar, d, T, x, y, times, series)
    print(json.dumps({k: v for k, v in res.items() if k != "goes_series"}, indent=1, default=str))


def chart(res, scar, d, T, x, y, times, series):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(15, 6.5), gridspec_kw={"width_ratios": [1.15, 1]})
    H, W = scar.shape
    ext = [T[2] / 1e3, (T[2] + W * T[0]) / 1e3, (T[5] + H * T[4]) / 1e3, T[5] / 1e3]
    rows, cols = np.nonzero(scar)
    pad = 150
    r0, r1, c0, c1 = max(rows.min() - pad, 0), min(rows.max() + pad, H), max(cols.min() - pad, 0), min(cols.max() + pad, W)
    a = ax[0]
    a.imshow(np.clip(d, -0.2, 0.8), cmap="Greys", extent=ext, vmin=-0.2, vmax=0.8)
    a.contour(np.arange(W) * T[0] / 1e3 + T[2] / 1e3, np.arange(H) * T[4] / 1e3 + T[5] / 1e3, scar, levels=[0.5],
              colors="#d62728", linewidths=1.2)
    hrs = np.array([(tt - dt.datetime(2025, 4, 22, 17, 30)).total_seconds() / 3600 for tt in times])
    sc = a.scatter(np.array(x) / 1e3, np.array(y) / 1e3, c=hrs, s=9, cmap="viridis", vmin=0, vmax=48)
    a.set_xlim(ext[0] + c0 * T[0] / 1e3, ext[0] + c1 * T[0] / 1e3)
    a.set_ylim(ext[3] + r1 * T[4] / 1e3, ext[3] + r0 * T[4] / 1e3)
    a.set_xlabel("UTM 18N easting (km)"); a.set_ylabel("northing (km)")
    a.set_title("Jones Road fire, Apr 2025 (observed)\nred: Sentinel-2 burn scar dNBR >= 0.10 (9 -> 29 Apr), "
                f"{res['P1_scar_ha']:.0f} ha vs 6,192 reported\ndots: VIIRS 375 m detections, colour = hours after 1:30 PM EDT 22 Apr",
                fontsize=9.5)
    cb = fig.colorbar(sc, ax=a, shrink=0.7); cb.set_label("hours after reported start")
    b = ax[1]
    tt = [dt.datetime.fromisoformat(s[:19]) for s, _, _ in series]
    b.plot(tt, [k for _, k, _ in series], color="#ff7f0e", lw=1, label="GOES-19 fire pixels (2 km, 5 min), observed")
    b.set_ylabel("GOES-19 fire pixels near the scar"); b.tick_params(axis="x", rotation=30)
    b2 = b.twinx()
    b2.plot([dt.datetime.fromisoformat(s) for s, _ in REPORTED], [v for _, v in REPORTED], "o-", color="#1f77b4",
            label="reported acres (NJ Forest Fire Service posts)")
    b2.set_ylabel("reported acres burned"); b2.set_ylim(0, 17000)
    b2.set_xlim(dt.datetime(2025, 4, 22, 16), dt.datetime(2025, 4, 23, 13))
    prog = OUT / "jones_progress.json"
    if prog.exists():
        pr = json.load(open(prog))
        b2.plot([dt.datetime.fromisoformat(k[:19]) for k in pr], [v["acres"] for v in pr.values()], "s", color="#2ca02c",
                ms=6, label="scar within 750 m of VIIRS detections so far, acres\n(exploratory; the buffer inflates early, small fires)")
    b.axvspan(dt.datetime(2025, 4, 22, 22), dt.datetime(2025, 4, 23, 3), color="#999999", alpha=0.18)
    b.text(dt.datetime(2025, 4, 22, 22, 15), 5.5, "GOES blind: smoke plume\nflagged as cloud", fontsize=8, color="#555")
    b.axvline(dt.datetime(2025, 4, 22, 16, 16), color="#ff7f0e", ls=":", lw=1)
    b.text(dt.datetime(2025, 4, 22, 16, 20), 9.4, "GOES first sees it\n16:16Z", fontsize=8, color="#ff7f0e")
    h1, l1 = b.get_legend_handles_labels(); h2, l2 = b2.get_legend_handles_labels()
    b.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=8.5)
    b.set_title("Timeline, UTC (reported start 17:30Z = 1:30 PM EDT)", fontsize=10)
    fig.text(0.01, 0.01, "Sources: NOAA NESDIS VIIRS EFIRE (NOAA-20, S-NPP, NOAA-21), NOAA GOES-19 ABI FDC, Contains modified "
             "Copernicus Sentinel data 2025, NJFFS acreage via Wikipedia. FireSim EXP-2026-012, no model output.", fontsize=7.5)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(OUT / "57_jones_road_outlines.png", dpi=130)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--scratch", default=os.path.expanduser("~/scratch/pinelands"))
    main(Path(ap.parse_args().scratch))
