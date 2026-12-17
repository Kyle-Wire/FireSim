"""EXP-2026-031: does the Jones Road water-edge lead (EXP-2026-027) repeat on Wharton State Forest 2022? Written fresh, 16 Dec 2026,
after the proposal (fda85ff) and before any Wharton edge, road or water value was read. No model run; nothing here reaches the model.

EXP-027's edge method exactly, on Wharton's run box, its scored night pass (05:54Z 20 Jun, D375 outline, EXP-020 scorer) and its final
Sentinel-2 scar. `pine_day2_stop.py`'s functions are reused unchanged (Jones numbers are not touched). The day-2 weather and downwind
reads of EXP-027 are not part of this question and are left out.

    python scripts/pine_water_lead.py fetch [--scratch DIR]    # Overture roads, buildings, water for the Wharton box
    python scripts/pine_water_lead.py score [--scratch DIR]    # edge table + physlib sidecar, gate (gridzip-lab physlib), chart

The gate is gridzip-lab's `physlib.residuals.gate`, called as a tool (GRIDZIP env var or ../gridzip-lab); no code is copied from it.
Sources: Overture Maps release 2026-12-16.0 (ODbL / CDLA-Permissive-2.0 by theme; only counts and distances kept); VIIRS + Sentinel-2
outlines of EXP-2026-019/020.
"""
import argparse, json, os, sys
from pathlib import Path
import numpy as np
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "pinelands"
sys.path.insert(0, str(ROOT / "scripts"))
import pine_m5_score as S
import pine_day2_stop as D

CFG = json.loads((ROOT / "fires" / "pinelands" / "wharton_2022.json").read_text())
D.BB = tuple(CFG["box"])                                  # overture() reads the module's box
IGN = (CFG["ignition"]["lat"], CFG["ignition"]["lon"])
PASS = ("05:54Z 20 Jun", 375)                             # the scored night pass (EXP-020)
RUN = "FIRE-BUR-20261216-5001"


def fetch(scratch):
    import pyarrow.compute as pc
    scratch.mkdir(parents=True, exist_ok=True)
    D.overture("transportation", "segment", ["id", "class", "subtype", "geometry"], scratch, pc.field("subtype") == "road")
    D.overture("buildings", "building", ["id", "bbox"], scratch)
    D.overture("base", "water", ["id", "subtype", "class", "geometry"], scratch)


def score(scratch):
    import pandas as pd
    S.use("wharton22")
    outl, T = S.outlines()
    night = outl[PASS][0]; final = outl[("final scar", 0)][0]
    R = D.rasters(scratch, T, night.shape)
    edge = night & ~ndimage.binary_erosion(night)
    rr, cc = np.nonzero(edge)
    keep = ((rr + cc) % 2) == 0; rr, cc = rr[keep], cc[keep]
    X = T[2] + (cc + 0.5) * T[0]; Y = T[5] + (rr + 0.5) * T[4]
    from pyproj import Transformer
    ix, iy = Transformer.from_crs(4326, 32618, always_xy=True).transform(IGN[1], IGN[0])
    bearing = (np.degrees(np.arctan2(X - ix, Y - iy)) + 360) % 360
    rad = int(D.GROW_R / T[0]); yy, xx = np.mgrid[-rad:rad + 1, -rad:rad + 1]; disk = (xx ** 2 + yy ** 2 <= rad ** 2).astype(np.float32)
    n_out = ndimage.convolve((~night).astype(np.float32), disk, mode="constant")
    n_gr = ndimage.convolve((final & ~night).astype(np.float32), disk, mode="constant")
    gshare = np.where(n_out > 0, n_gr / np.maximum(n_out, 1), 0.0)[rr, cc]
    d_road = R["d_road"][rr, cc]; d_water = R["d_water"][rr, cc]; built = R["built"][rr, cc]
    kind = np.where(d_water <= D.BARRIER_M, "water", np.where(d_road <= D.BARRIER_M, "road", np.where(built >= D.BUILT_PER_HA, "built", "open")))
    barrier = kind != "open"; grew = gshare >= D.GROW_SHARE
    tile = [f"t{int(a // D.TILE_M)}_{int(b // D.TILE_M)}" for a, b in zip(X, Y)]
    df = pd.DataFrame(dict(x_utm18=X.round(1), y_utm18=Y.round(1), tile=tile, kind=kind, barrier=barrier.astype(int),
                           bearing_deg=bearing.round(1), d_road_m=d_road.round(0), d_water_m=d_water.round(0),
                           built_per_ha=built.round(2), grown_share=gshare.round(3), grew=grew.astype(int), stop_resid=(1 - grew.astype(int))))
    tab = OUT / "exp031_edge.csv"; df.to_csv(tab, index=False)
    meta = {"schema": "physlib-residual-table/1", "engine": "FireSim", "commit": os.popen(f"git -C {ROOT} rev-parse --short HEAD").read().strip(),
            "run": f"{RUN} (EXP-2026-031, no model run)", "bucket": "DEV",
            "y": "stop_resid", "y_def": "free-spread null minus observed: 1 where the real fire did NOT grow past this 05:54Z 20 Jun edge point by the final scar (a free-spread model predicts growth everywhere), 0 where it grew",
            "unit": "indicator (0/1)", "groups": "tile", "coords": ["x_utm18", "y_utm18"],
            "inputs": {"barrier": {"unit": "0/1", "meaning": f"major road or water within {D.BARRIER_M:.0f} m, or >= {D.BUILT_PER_HA:.0f} buildings/ha within {D.BARRIER_M:.0f} m (Overture {D.RELEASE})", "uses_obs": False, "cap": None},
                       "d_road_m": {"unit": "m", "meaning": "distance to Overture motorway/trunk/primary/secondary", "uses_obs": False, "cap": None},
                       "d_water_m": {"unit": "m", "meaning": "distance to Overture base water", "uses_obs": False, "cap": None},
                       "built_per_ha": {"unit": "buildings/ha", "meaning": "Overture building count within 150 m", "uses_obs": False, "cap": None},
                       "bearing_deg": {"unit": "deg", "meaning": "bearing of the edge point from the ignition; the outline itself comes from the observation", "uses_obs": True, "cap": None}},
            "notes": "EXP-027's method on Wharton 2022. Edge points every ~40 m along the D375 05:54Z 20 Jun outline (EXP-020 scorer). Group = 2 km map tile. Day-2 growth includes NJFFS backfiring (cycle 3): deliberate growth out to control lines."}
    (OUT / "exp031_edge.meta.json").write_text(json.dumps(meta, indent=1))
    gz = Path(os.environ.get("GRIDZIP", ROOT.parent / "gridzip-lab")); sys.path.insert(0, str(gz))
    from physlib import residuals as PR
    bad = PR.check(tab)
    g = PR.gate(PR.load(tab))
    (OUT / "exp031_gate.json").write_text(json.dumps(g, indent=1, default=float))
    gp = lambda m: float(grew[m].mean()) if m.any() else None
    w = g["inputs"]["d_water_m"]
    if g.get("planted_power") is not None and g["planted_power"] < 0.6:
        verdict = "no verdict (planted power < 0.6)"
    elif w["status"] == "LEAD" and w["rho"] < 0:
        verdict = "repeats"
    elif w["rho"] < 0 and w["fam_p"] <= 0.05:
        verdict = "sign only"
    else:
        verdict = "does not repeat"
    # distance bands, for the chart and the record
    bands = [(0, 150), (150, 500), (500, 1000), (1000, 2000), (2000, 1e9)]
    band = [dict(lo=a, hi=b, n=int(((d_water >= a) & (d_water < b)).sum()),
                 stop=float(1 - grew[(d_water >= a) & (d_water < b)].mean()) if ((d_water >= a) & (d_water < b)).any() else None) for a, b in bands]
    res = dict(experiment="FireSim/EXP-2026-031", run=RUN, verdict=verdict, sidecar_check=bad,
               edge=dict(n_points=int(len(grew)), n_tiles=int(len(set(tile))),
                         share_by_kind={k: float((kind == k).mean()) for k in ("road", "water", "built", "open")},
                         grew_share_all=float(grew.mean()), grew_share_by_kind={k: gp(kind == k) for k in ("road", "water", "built", "open")},
                         stop_by_water_band=band),
               area=dict(night_km2=float(night.sum() * T[0] ** 2 / 1e6), final_km2=float(final.sum() * T[0] ** 2 / 1e6),
                         grown_after_km2=float((final & ~night).sum() * T[0] ** 2 / 1e6)),
               layers=dict(roads=R["n_roads"], buildings=R["n_bld"], water=R["n_water"], release=D.RELEASE),
               gate=g, jones=json.loads((OUT / "exp027_gate.json").read_text())["inputs"]["d_water_m"])
    (OUT / "exp031_result.json").write_text(json.dumps(res, indent=1, default=float))
    chart(res, night, final, R, df, T)
    print(json.dumps({k: v for k, v in res.items() if k != "gate"}, indent=1, default=float))
    print(json.dumps(g, indent=1, default=float))


def chart(res, night, final, R, df, T):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(15, 7.5), dpi=110)
    ax = fig.add_axes([0.03, 0.08, 0.5, 0.82])
    r0, r1 = np.nonzero(final.any(1))[0][[0, -1]]; c0, c1 = np.nonzero(final.any(0))[0][[0, -1]]
    pad = 150; sl = (slice(max(r0 - pad, 0), r1 + pad), slice(max(c0 - pad, 0), c1 + pad))
    img = np.full(night.shape + (3,), 255, np.uint8)
    img[R["built"] >= D.BUILT_PER_HA] = (217, 217, 217); img[R["water"]] = (191, 222, 255)
    img[final & ~night] = (255, 153, 51); img[night] = (140, 38, 26); img[R["road"]] = (25, 25, 25)
    sub = img[sl]; x0 = T[2] + sl[1].start * T[0]; y0 = T[5] + sl[0].start * T[4]
    ax.imshow(sub, extent=[x0, x0 + sub.shape[1] * T[0], y0 + sub.shape[0] * T[4], y0])
    col = {"road": "#000000", "water": "#1f6fd1", "built": "#7a7a7a", "open": "#2ca02c"}
    for k, c in col.items():
        d = df[df.kind == k]; ax.scatter(d.x_utm18, d.y_utm18, s=3, c=c, label=f"edge: {k}")
    ax.set_title("Wharton State Forest 2022: observed fire at 05:54Z 20 Jun (dark red) and what burned after (orange)\nedge points by what lies within 150 m", fontsize=10)
    ax.set_xticks([]); ax.set_yticks([]); ax.legend(loc="lower left", fontsize=8, markerscale=4)
    ax.text(0.99, 0.01, "Observed (Sentinel-2 dNBR + VIIRS, EXP-019/020). Roads/buildings/water: Overture 2026-12-16.0.\nOrange includes NJFFS backfiring on 20 Jun (deliberate growth to control lines).",
            transform=ax.transAxes, ha="right", va="bottom", fontsize=7, bbox=dict(fc="white", ec="none", alpha=0.8))
    a2 = fig.add_axes([0.6, 0.56, 0.37, 0.33]); b = res["edge"]["stop_by_water_band"]
    lab = [f"{int(x['lo'])}-{int(x['hi'])}" if x["hi"] < 1e8 else f">{int(x['lo'])}" for x in b]
    a2.bar(range(len(b)), [x["stop"] or 0 for x in b], color="#1f6fd1")
    for i, x in enumerate(b): a2.text(i, (x["stop"] or 0) + 0.02, f"n={x['n']}", ha="center", fontsize=7)
    a2.set_xticks(range(len(b))); a2.set_xticklabels(lab, fontsize=8); a2.set_ylim(0, 1.1); a2.set_xlabel("distance from edge point to water (m)")
    a2.set_ylabel("share of edge that stopped"); a2.set_title("Wharton night edge: where did the real fire stop? (observed)", fontsize=9)
    a3 = fig.add_axes([0.56, 0.1, 0.42, 0.32]); a3.axis("off")
    w, j = res["gate"]["inputs"]["d_water_m"], res["jones"]
    txt = ["Gate (gridzip-lab physlib.residuals.gate, 2 km tiles), input d_water_m:",
           f"  Jones Road 2025 (EXP-027): rho {j['rho']:+.3f}, family p {j['fam_p']:.3f}, gain {j.get("gain", float("nan")):.3f}, {j["status"].replace(": fixing it buys less than the bar", "")}",
           f"  Wharton 2022 (this):       rho {w['rho']:+.3f}, family p {w['fam_p']:.3f}, gain {w.get('gain', float('nan')):.3f}, {w["status"].replace(": fixing it buys less than the bar", "")}",
           f"  bar {res['gate']['bar']:.3f}, tiles {res['gate']['groups']}, planted power {res['gate'].get('planted_power')}",
           "", f"Verdict (line fixed in the proposal): {res['verdict'].upper()}",
           "rho < 0 means nearer water, the edge stopped more."]
    a3.text(0, 1, "\n".join(txt), va="top", fontsize=8, family="monospace")
    fig.text(0.5, 0.005, "FireSim EXP-2026-031 (T0, no model run, DEV). Observed outlines and open map layers only.", ha="center", fontsize=9)
    fig.savefig(OUT / "79_wharton_water_lead.png")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("step", choices=["fetch", "score"])
    ap.add_argument("--scratch", default=os.path.expanduser(f"~/sparc-data/scratch/{RUN}"))
    a = ap.parse_args(); sc = Path(a.scratch)
    fetch(sc) if a.step == "fetch" else score(sc)
