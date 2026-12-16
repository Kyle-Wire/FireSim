"""EXP-2026-028: where does C1 + CS1 put its Jones Road day-2 overrun? Written fresh, 16 Dec 2026, after the proposal and
before the arrival grids were reopened. No model run; nothing here reaches the model.

    python scripts/pine_day2_model.py export <data_root> <run_dir>    # THE-COW: copy arrivals, write LF fuels on the 30 m grid
    python scripts/pine_day2_model.py score [--scratch DIR]            # any host: barrier split, hours, fuels, chart 77

Barrier lines are the EXP-027 Overture layers (major roads, base water) rasterised on the model's 30 m grid (EPSG:5070, row 0 = south).
"Crossed" = model-only day-2 cells outside every connected non-barrier component that holds the model's 07:47Z fire.
"""
import argparse, json, os, shutil, sys
from pathlib import Path
import numpy as np
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "pinelands"
RUN = "FIRE-NJC-20261216-0006"
DST = OUT / "exp026_runs" / RUN
sys.path.insert(0, str(ROOT / "scripts"))
T747 = 15.54 * 60          # minutes from ignition to the 07:47:09Z pass (EXP-014)
END = 40 * 60
SEEDS = (0, 1, 2)
# hours from ignition (16:15Z 22 Apr): NW-N morning to 23Z (6.75 h), sea breeze 15Z-23Z 23 Apr, south-wind night after
PHASES = [("07:47-15Z NW-N wind", 15.54, 22.75), ("15-23Z sea breeze", 22.75, 30.75), ("23-08Z S wind, night 2", 30.75, 40.0)]
SH8 = 148  # FBFM40 code for SH8


def export(data_root, run_dir):
    sys.path.insert(0, str(ROOT))
    from firesim.real import Fire
    DST.mkdir(parents=True, exist_ok=True)
    for s in SEEDS:
        shutil.copy2(Path(run_dir) / f"arrival_seed{s}.npz", DST / f"arrival_seed{s}.npz")
    shutil.copy2(Path(run_dir) / "buildings.npz", DST / "buildings.npz")
    f = Fire(str(ROOT / "fires" / "pinelands" / "jones_road_2025.json"), data_root, 30.0)
    np.savez_compressed(DST / "exp028_fuels.npz", fbfm40=f.fuel.astype(np.int16), cbd=np.round(f.cbd * 100).astype(np.int16),
                        left=f.left, bottom=f.bottom, res=f.res, crs=str(f.crs), note="LANDFIRE LF 2024 FBFM40, CBD x100 kg/m3; row 0 = south")
    print("exported", sorted(p.name for p in DST.iterdir()))


def grids(a, scratch):
    """Observed final scar and Overture barriers on the model grid."""
    import shapely, pyarrow.parquet as pq
    from pyproj import Transformer
    from rasterio import features
    from rasterio.transform import Affine
    import pine_m5_score as S
    import pine_day2_stop as D
    S.use("jones"); outl, T = S.outlines()
    final = S.on_model_grid(outl[("final scar", 0)][0], T, a)
    o747 = S.on_model_grid(outl[("07:47Z 23 Apr", 375)][0], T, a)
    ny, nx = a["arrival_min"].shape; res = float(a["res"])
    aff = Affine(res, 0, float(a["left"]), 0, -res, float(a["bottom"]) + ny * res)     # north-up for rasterio, flipped after
    tr = Transformer.from_crs(4326, str(a["crs"]), always_xy=True)
    proj = lambda g: shapely.transform(g, lambda xy: np.column_stack(tr.transform(xy[:, 0], xy[:, 1])))
    seg = pq.read_table(scratch / "overture_segment.parquet").to_pydict()
    roads = [proj(shapely.from_wkb(g)) for g, c in zip(seg["geometry"], seg["class"]) if c in D.MAJOR]
    wat = pq.read_table(scratch / "overture_water.parquet").to_pydict()
    wg = [proj(shapely.from_wkb(g)) for g in wat["geometry"]]
    road = features.rasterize([(g, 1) for g in roads], out_shape=(ny, nx), transform=aff, all_touched=True, dtype="uint8")[::-1] > 0
    water = features.rasterize([(g, 1) for g in wg], out_shape=(ny, nx), transform=aff, all_touched=True, dtype="uint8")[::-1] > 0
    return final, o747, road, water


def score(scratch):
    arr = {s: np.load(DST / f"arrival_seed{s}.npz") for s in SEEDS}
    a0 = arr[0]; final, o747, road, water = grids(a0, scratch)
    fu = np.load(DST / "exp028_fuels.npz"); fb = fu["fbfm40"]; cell_km2 = float(a0["res"]) ** 2 / 1e6
    barrier = road | water
    lab, n = ndimage.label(~barrier)
    rows = []
    for s in SEEDS:
        t = arr[s]["arrival_min"]
        m747 = t <= T747; m_end = t <= END
        day2 = m_end & ~m747; only = day2 & ~final
        home = set(np.unique(lab[m747 & ~barrier])) - {0}
        connected = np.isin(lab, list(home)) & ~barrier
        crossed = only & ~connected            # barrier cells themselves count as crossed ground
        hours = {}
        for name, h0, h1 in PHASES:
            hours[name] = float((only & (t > h0 * 60) & (t <= h1 * 60)).sum() * cell_km2)
        rate = lambda h0, h1: float(((t > h0 * 60) & (t <= h1 * 60)).sum() * cell_km2 / (h1 - h0))
        real_day2 = final & ~o747
        sh8 = lambda m: float((fb[m] == SH8).mean()) if m.any() else None
        rows.append(dict(seed=s, model_day2_km2=float(day2.sum() * cell_km2), model_only_day2_km2=float(only.sum() * cell_km2),
                         crossed_share=float(crossed.sum() / max(only.sum(), 1)), connected_open_share=float((only & connected).sum() / max(only.sum(), 1)),
                         by_phase_km2=hours, rate_20_35_km2_per_h=rate(20, 35), rate_35_40_km2_per_h=rate(35, 40),
                         sh8_model_only=sh8(only), sh8_real_day2=sh8(real_day2),
                         fuel_top_model_only=top(fb[only]), fuel_top_real_day2=top(fb[real_day2])))
    med = lambda k: float(np.median([r[k] for r in rows]))
    res = dict(experiment="FireSim/EXP-2026-028", run=RUN, seeds=list(SEEDS), rows=rows,
               median=dict(crossed_share=med("crossed_share"), connected_open_share=med("connected_open_share"),
                           model_only_day2_km2=med("model_only_day2_km2"), rate_20_35=med("rate_20_35_km2_per_h"), rate_35_40=med("rate_35_40_km2_per_h"),
                           pre_seabreeze_share=float(np.median([r["by_phase_km2"][PHASES[0][0]] / max(r["model_only_day2_km2"], 1e-9) for r in rows])),
                           sh8_gap_points=float(np.median([100 * (r["sh8_model_only"] - r["sh8_real_day2"]) for r in rows]))),
               barrier_cells=int(barrier.sum()), components=int(n))
    m = res["median"]
    res["verdict"] = "barrier lever" if m["crossed_share"] >= 0.40 else ("suppression residual" if m["connected_open_share"] >= 0.60 else "mixed")
    (OUT / "exp028_result.json").write_text(json.dumps(res, indent=1))
    chart(arr[0], final, o747, barrier, res)
    print(json.dumps(res, indent=1))


def top(v, k=4):
    u, c = np.unique(v, return_counts=True); o = np.argsort(-c)[:k]
    return {int(u[i]): round(float(c[i] / max(len(v), 1)), 3) for i in o}


def chart(a, final, o747, barrier, res):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    t = a["arrival_min"]; fig, ax = plt.subplots(1, 2, figsize=(15, 7), dpi=110, gridspec_kw=dict(width_ratios=[1.25, 1]))
    img = np.ones(t.shape + (3,), np.float32)
    img[barrier] = (0.2, 0.2, 0.2)
    img[final] = (0.75, 0.85, 1.0)
    for (name, h0, h1), c in zip(PHASES, [(1.0, 0.55, 0.1), (0.85, 0.2, 0.2), (0.5, 0.1, 0.5)]):
        img[(t > h0 * 60) & (t <= h1 * 60) & ~final] = c
    img[(t <= T747) & ~final] = (1.0, 0.85, 0.4)
    ax[0].imshow(img, origin="lower"); ax[0].set_xticks([]); ax[0].set_yticks([])
    ax[0].set_title("C1 + CS1 seed 0 (modelled) burning outside the real final scar (light blue), by when\n"
                    "yellow: before 07:47Z; orange: 07:47-15Z; red: sea-breeze afternoon; purple: night 2. Dark = major roads + water", fontsize=9)
    m = res["median"]; r = res["rows"]
    names = [p[0] for p in PHASES]
    ax[1].bar(range(3), [np.median([x["by_phase_km2"][n] for x in r]) for n in names], color=["#ff8c1a", "#d93333", "#801a80"])
    ax[1].set_xticks(range(3)); ax[1].set_xticklabels(names, fontsize=8); ax[1].set_ylabel("model-only day-2 area, km2 (median of 3 seeds)")
    ax[1].set_title(f"verdict {res['verdict']}: crossed a road/water line {m['crossed_share']:.2f}, connected open fuel {m['connected_open_share']:.2f}", fontsize=10)
    fig.text(0.5, 0.01, "FireSim EXP-2026-028 (T0, saved EXP-026 run FIRE-NJC-20261216-0006). Observed scar: Sentinel-2 dNBR (EXP-012). Roads/water: Overture 2026-12-16.0. Fuels LANDFIRE LF 2024.", ha="center", fontsize=8)
    fig.savefig(OUT / "77_jones_day2_model_split.png")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("step", choices=["export", "score"]); ap.add_argument("args", nargs="*")
    ap.add_argument("--scratch", default=os.path.expanduser("~/sparc-data/scratch/FIRE-NJC-20261216-5001"))
    a = ap.parse_args()
    export(*a.args) if a.step == "export" else score(Path(a.scratch))
