"""EXP-2026-014: score M5 on Jones Road 2025 against the open-satellite outlines. Written fresh, 16 Dec 2026, before
the run finished (amendment A1); nothing here is tuned on the model output.

    python scripts/pine_m5_score.py <run_dir> [--seeds 0 1 2]

Observed outlines (fixed in EXP-2026-014 section 3): the Sentinel-2 dNBR scar of EXP-012 (results/pinelands/
jones_scar_20m.npz, 20 m UTM 18N) restricted to scar cells within D of any VIIRS 375 m detection up to the pass:
18:36:15Z 22 Apr (NOAA-20) and 07:47:09Z 23 Apr (NOAA-21); plus the whole final scar, scored at the run end (40 h).
D = 375 m is scored; D = 750 m is reported only. Scoring is on the model's 30 m grid: each 30 m cell centre is looked
up in the 20 m outline (nearest cell). Jaccard = |M and O| / |M or O|; area ratio = model km2 / observed km2.
Pass line: at 07:47Z the median of the seeds has Jaccard >= 0.45 and area ratio 0.6-1.6.
Writes <run_dir>/score.json, results/pinelands/exp014_result.json and results/pinelands/59_jones_road_m5.png.
"""
import argparse, csv, json, os
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "pinelands"
T0 = datetime(2025, 4, 22, 16, 15, tzinfo=timezone.utc)
PASSES = [("18:36Z 22 Apr", datetime(2025, 4, 22, 18, 36, 15, tzinfo=timezone.utc)),
          ("07:47Z 23 Apr", datetime(2025, 4, 23, 7, 47, 9, tzinfo=timezone.utc))]
REPORTED = [("2025-04-22T18:08", 150), ("2025-04-22T21:07", 1200), ("2025-04-23T00:10", 3200), ("2025-04-23T02:46", 8500),
            ("2025-04-23T11:51", 11500), ("2025-04-24T14:20", 15000)]   # NJFFS acres, UTC stamps as in scripts/pine_score.py
HA_PER_AC = 0.40468564
# EXP-2026-020: the same scorer for a second fire. Jones Road numbers are unchanged (checked by re-scoring EXP-018's run).
FIRES = {
    "jones": dict(T0=T0, PASSES=PASSES, REPORTED=REPORTED, scar="jones_scar_20m.npz", viirs="jones_viirs.csv",
                  cfg="jones_road_2025.json", title="Jones Road 2025", days="22-24 Apr 2025",
                  sources="LANDFIRE LF 2024 fuels, HRRR f00, IEM ASOS; observed outlines from Sentinel-2 dNBR (9/29 Apr) and VIIRS 375 m (EXP-2026-012); NJFFS acres as reported."),
    "wharton22": dict(T0=datetime(2022, 6, 19, 17, 34, tzinfo=timezone.utc),
                      PASSES=[("18:26Z 19 Jun", datetime(2022, 6, 19, 18, 26, 59, tzinfo=timezone.utc)),
                              ("05:54Z 20 Jun", datetime(2022, 6, 20, 5, 54, 59, tzinfo=timezone.utc))],
                      REPORTED=[], scar="wharton22_scar_20m.npz", viirs="wharton22_viirs.csv", cfg="wharton_2022.json",
                      title="Wharton State Forest 2022", days="19-21 Jun 2022",
                      sources="LANDFIRE LF 2020 fuels, HRRR f00, IEM ASOS; observed outlines from Sentinel-2 dNBR (6 Jun/11 Jul) and FIRMS VIIRS 375 m (EXP-2026-019)."),
}
FIRE = FIRES["jones"]


def use(fire):
    global T0, PASSES, REPORTED, FIRE
    FIRE = FIRES[fire]; T0, PASSES, REPORTED = FIRE["T0"], FIRE["PASSES"], FIRE["REPORTED"]


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def outlines():
    z = np.load(OUT / FIRE["scar"]); scar = z["scar"] > 0; T = z["transform"]
    det = list(csv.DictReader(open(OUT / FIRE["viirs"])))
    from pyproj import Transformer
    tr = Transformer.from_crs(4326, 32618, always_xy=True)
    x, y = tr.transform([float(r["lon"]) for r in det], [float(r["lat"]) for r in det])
    col = np.floor((np.array(x) - T[2]) / T[0]).astype(int); row = np.floor((np.array(y) - T[5]) / T[4]).astype(int)
    tt = np.array([ts(r["time"]) for r in det])
    H, W = scar.shape; ok = (row >= 0) & (row < H) & (col >= 0) & (col < W)
    out = {}
    for name, tp in PASSES:
        sel = ok & (tt <= tp)
        hit = np.zeros_like(scar); hit[row[sel], col[sel]] = True
        dist = ndimage.distance_transform_edt(~hit) * T[0]          # metres to the nearest detection pixel
        for D in (375, 750):
            out[(name, D)] = (scar & (dist <= D), (tp - T0).total_seconds() / 60.0)
    out[("final scar", 0)] = (scar, 40 * 60.0)
    return out, T


def on_model_grid(mask20, T, arr):
    """The 20 m outline sampled at the 30 m model cell centres (EPSG:5070; arrival rows run south-first)."""
    from pyproj import Transformer
    a = arr["arrival_min"]; ny, nx = a.shape; res = float(arr["res"]); left, bottom = float(arr["left"]), float(arr["bottom"])
    X = left + (np.arange(nx) + 0.5) * res; Y = bottom + (np.arange(ny) + 0.5) * res
    XX, YY = np.meshgrid(X, Y)
    tr = Transformer.from_crs(str(arr["crs"]), 32618, always_xy=True)
    ux, uy = tr.transform(XX, YY)
    c = np.floor((ux - T[2]) / T[0]).astype(int); r = np.floor((uy - T[5]) / T[4]).astype(int)
    H, W = mask20.shape; ok = (r >= 0) & (r < H) & (c >= 0) & (c < W)
    m = np.zeros(a.shape, bool); m[ok] = mask20[r[ok], c[ok]]
    return m


def main(run, seeds, exp="014", label="M5", png="59_jones_road_m5.png"):
    run = Path(run); obs, T = outlines(); rows = []; grids = {}
    arrs = {s: np.load(run / f"arrival_seed{s}.npz") for s in seeds}
    for (name, D), (m20, mins) in obs.items():
        mo = on_model_grid(m20, T, arrs[seeds[0]]); grids[(name, D)] = mo
        for s in seeds:
            b = arrs[s]["arrival_min"] <= mins
            inter, uni = (b & mo).sum(), (b | mo).sum()
            rows.append(dict(outline=name, D_m=D, seed=s, hours=round(mins / 60, 2), observed_km2=round(mo.sum() * 9e-4, 2),
                             model_km2=round(b.sum() * 9e-4, 2), area_ratio=round(b.sum() / max(mo.sum(), 1), 3),
                             jaccard=round(inter / max(uni, 1), 3), hit_share=round(inter / max(mo.sum(), 1), 3)))
    med = {}
    for (name, D) in obs:
        rr = [r for r in rows if r["outline"] == name and r["D_m"] == D]
        med[f"{name} D{D}"] = dict(jaccard=float(np.median([r["jaccard"] for r in rr])), area_ratio=float(np.median([r["area_ratio"] for r in rr])),
                                   observed_km2=rr[0]["observed_km2"], model_km2=float(np.median([r["model_km2"] for r in rr])))
    key = med[f"{PASSES[1][0]} D375"]
    verdict = "PASS" if key["jaccard"] >= 0.45 and 0.6 <= key["area_ratio"] <= 1.6 else "FAIL"
    # direction: bearing from the ignition to the burned-area centroid at 07:47Z, model vs observed
    res = float(arrs[seeds[0]]["res"]); ny, nx = arrs[seeds[0]]["arrival_min"].shape
    cfg = json.load(open(ROOT / "fires" / "pinelands" / FIRE["cfg"]))
    from pyproj import Transformer
    ix, iy = Transformer.from_crs(4326, str(arrs[seeds[0]]["crs"]), always_xy=True).transform(cfg["ignition"]["lon"], cfg["ignition"]["lat"])
    ix = (ix - float(arrs[seeds[0]]["left"])) / res; iy = (iy - float(arrs[seeds[0]]["bottom"])) / res

    def bearing(mask):
        r, c = np.nonzero(mask)
        return float(np.degrees(np.arctan2(c.mean() - ix, r.mean() - iy)) % 360) if len(r) else None, float(np.hypot(c.mean() - ix, r.mean() - iy) * res / 1e3) if len(r) else None
    m747 = PASSES[1][1]; mins747 = (m747 - T0).total_seconds() / 60
    direction = dict(observed=bearing(grids[(PASSES[1][0], 375)]),
                     model={s: bearing(arrs[s]["arrival_min"] <= mins747) for s in seeds},
                     note=f"bearing (deg from grid north, clockwise) and distance (km) from the ignition to the burned-area centroid at {PASSES[1][0]}")
    hourly = {s: [round(float((arrs[s]["arrival_min"] <= h * 60).sum() * 9e-4), 2) for h in range(0, 41)] for s in seeds}
    result = dict(experiment=f"FireSim/EXP-2026-{exp}", label=label, run_dir=str(run), seeds=seeds, verdict=verdict,
                  pass_line=f"{PASSES[1][0]}, D375, median Jaccard >= 0.45 and area ratio 0.6-1.6", fire=FIRE["title"], medians=med, rows=rows, direction=direction,
                  hourly_km2=hourly, reported_acres=REPORTED)
    for p in (run / "score.json", OUT / f"exp{exp}_result.json"):
        p.write_text(json.dumps(result, indent=1, default=str) + "\n")
    print(json.dumps(dict(verdict=verdict, medians=med, direction=direction), indent=1, default=str))
    chart(arrs, seeds, grids, hourly, med, verdict, exp, label, png)


def chart(arrs, seeds, grids, hourly, med, verdict, exp="014", label="M5", png="59_jones_road_m5.png"):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    from datetime import timedelta
    a = arrs[seeds[0]]["arrival_min"]
    fig, ax = plt.subplots(1, 4, figsize=(19, 5.2), gridspec_kw=dict(width_ratios=[1, 1, 1, 1.25]))
    for k, (name, D, mins) in enumerate([(PASSES[0][0], 375, (PASSES[0][1] - T0).total_seconds() / 60),
                                          (PASSES[1][0], 375, (PASSES[1][1] - T0).total_seconds() / 60), ("final scar", 0, 2400.0)]):
        o = grids[(name, D)]; m = a <= mins
        img = np.zeros(a.shape + (3,)) + 1.0
        img[o & ~m] = (0.20, 0.45, 0.85); img[m & ~o] = (0.90, 0.45, 0.10); img[m & o] = (0.35, 0.35, 0.35)
        ax[k].imshow(img[::-1], interpolation="nearest"); ax[k].set_xticks([]); ax[k].set_yticks([])
        kk = f"{name} D{D}"
        ax[k].set_title(f"{name} ({mins / 60:.1f} h)\nJaccard {med[kk]['jaccard']:.2f}, area ratio {med[kk]['area_ratio']:.2f} (median of {len(seeds)})", fontsize=10)
    ax[0].text(0.01, 0.01, "blue = observed only, orange = model (seed 0) only, grey = both\n30 m grid, scar + 8 km box", transform=ax[0].transAxes, fontsize=8, va="bottom")
    t = [T0 + timedelta(hours=h) for h in range(41)]
    for s in seeds:
        ax[3].plot(t, hourly[s], color="tab:orange", alpha=0.8, label=f"{label} model (modelled), seeds 0-2" if s == seeds[0] else None)
    if REPORTED:
        rt = [datetime.fromisoformat(d).replace(tzinfo=timezone.utc) for d, _ in REPORTED]
        ax[3].plot(rt, [v * HA_PER_AC / 100 for _, v in REPORTED], "ks--", label="NJFFS reported acres (observed, incident)")
    for name, tp in PASSES:
        ax[3].plot([tp], [med[f"{name} D375"]["observed_km2"]], "o", color="tab:blue", ms=8, label="VIIRS-pass outline, D 375 m (observed)" if name == PASSES[0][0] else None)
    ax[3].axhline(med["final scar D0"]["observed_km2"], color="tab:blue", ls=":", label=f"Sentinel-2 final scar {med['final scar D0']['observed_km2']:.1f} km2 (observed)")
    ax[3].set_ylabel("burned area, km2"); ax[3].set_xlabel(f"UTC, {FIRE['days']}"); ax[3].legend(fontsize=8, loc="upper left"); ax[3].grid(alpha=0.3)
    ax[3].tick_params(axis="x", labelrotation=30, labelsize=8)
    fig.suptitle(f"EXP-2026-{exp}: FireSim {label} on {FIRE['title']}, Pinelands NJ. Exploratory, DEV fire. Verdict at {PASSES[1][0]}: {verdict}", fontsize=12)
    fig.text(0.01, 0.005, "Sources: " + FIRE["sources"] + " Model = modelled, outlines = observed.", fontsize=8)
    fig.tight_layout(rect=(0, 0.03, 1, 0.95)); fig.savefig(OUT / png, dpi=110); print("chart", OUT / png)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2]); ap.add_argument("--exp", default="014"); ap.add_argument("--label", default="M5 (0.1.0, unchanged)"); ap.add_argument("--png", default="59_jones_road_m5.png"); ap.add_argument("--fire", default="jones", choices=list(FIRES))
    a = ap.parse_args(); use(a.fire); main(a.run, a.seeds, a.exp, a.label, a.png)
