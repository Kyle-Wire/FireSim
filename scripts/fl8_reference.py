"""FAST-LOOP FL8 reference check: do Almeda's scoring outlines include the reported origin, and is the WFIGS point right?

python scripts/fl8_reference.py <data_root> <out_dir>      (reads only; no reference, config or run is changed)

Outlines are the scorer's own (blind_score.outlines; a52_score.FireCtx window rule). Places: the WFIGS incident point the
runs start from; Almeda Drive and Ashland Dog Park (OpenStreetMap Nominatim, 11 Dec 2026, (c) OpenStreetMap contributors),
the public places the fire is reported to have started behind (Wikipedia, Almeda Drive Fire: 42.2120, -122.7141).
None of these is a surveyed origin.
"""
import json, math, os, sys
import numpy as np
REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
import a52_score as SC, blind_score as BS  # noqa: E402
import geopandas as gpd  # noqa: E402
from shapely.geometry import Point  # noqa: E402

PLACES = {"WFIGS point (runs start here)": (42.200561, -122.702236), "Almeda Drive (OSM street point)": (42.2118755, -122.7135716),
          "Wikipedia fire location": (42.2120, -122.7141), "Ashland Dog Park (OSM)": (42.2133971, -122.7124457)}


def main():
    data, out = sys.argv[1:3]
    ctx = SC.FireCtx("almeda_2020", data); f = ctx.fire; fd = os.path.join(data, "almeda_2020")
    fin = gpd.read_file(os.path.join(fd, "perimeters", "final.geojson")).to_crs(f.crs).geometry.iloc[0]
    G = {"WFIGS final (house rows, area, FL0/FL8 'inside')": fin}
    feds = gpd.read_file(os.path.join(fd, "perimeters", "progression_NASA_FEDS_archive.geojson"))
    ig = gpd.GeoSeries([Point(-122.702236, 42.200561)], crs=4326).to_crs(f.crs).iloc[0]
    fp, tf = BS.feds_pass_times(feds, fd, f, ig); fp = fp.to_crs(f.crs)
    import pandas as pd
    for _, r in fp.iterrows():
        if pd.isna(r[tf]): continue
        h = (pd.Timestamp(r[tf]).to_pydatetime() - f.t0).total_seconds() / 3600; G[f"NASA FEDS {h:.2f} h"] = r.geometry
    P = {k: gpd.GeoSeries([Point(b, a)], crs=4326).to_crs(f.crs).iloc[0] for k, (a, b) in PLACES.items()}
    res = dict(scorer_outlines=[{k: v for k, v in o.items() if k != "mask"} for o in ctx.outlines], distances={}, between={}, cell={})
    for gk, g in G.items():
        res["distances"][gk] = {"km2": g.area / 1e6, **{pk: dict(inside=bool(g.contains(p)), edge_m=float(g.boundary.distance(p))) for pk, p in P.items()}}
    w = P["WFIGS point (runs start here)"]; pts = None
    for pk, p in P.items():
        res["between"][pk] = dict(m_from_wfigs=w.distance(p), bearing_deg=(math.degrees(math.atan2(p.x - w.x, p.y - w.y)) + 360) % 360)
        c, r = int((p.x - f.left) // f.res), int((p.y - f.bottom) // f.res); b = f.fuel[r - 8:r + 9, c - 8:c + 9]
        res["cell"][pk] = dict(fbfm40=int(f.fuel[r, c]), burnable_share_500m_box=float((b > 100).mean()))
    json.dump(res, open(os.path.join(out, "reference_check.json"), "w"), indent=1, default=float); print(json.dumps(res, indent=1, default=float))
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9, 9))
    for (gk, g), col in zip(G.items(), ["#0097a7", "#f9a825", "#c62828"]):
        for i, q in enumerate(getattr(g, "geoms", [g])):
            x, y = q.exterior.xy; ax.plot((np.array(x) - w.x) / 1e3, (np.array(y) - w.y) / 1e3, c=col, lw=2, label=gk if i == 0 else None)
    for (pk, p), m in zip(P.items(), "*os^"):
        ax.plot((p.x - w.x) / 1e3, (p.y - w.y) / 1e3, m, ms=14 if m == "*" else 8, mec="k", label=pk)
    ax.set_xlim(-4, 2); ax.set_ylim(-1.5, 4.5); ax.set_aspect("equal"); ax.legend(fontsize=8, loc="upper right"); ax.set_xlabel("km east of the WFIGS point"); ax.set_ylabel("km north of the WFIGS point")
    ax.set_title("Almeda 2020: where the runs start, where the fire is reported\nto have started, and the scoring outlines' south-east end")
    fig.savefig(os.path.join(out, "reference_check.png"), dpi=120, bbox_inches="tight")


main()
