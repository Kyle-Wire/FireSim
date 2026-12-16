"""Read LANDFIRE fuel model, CC, CH, CBH and CBD along spread paths from a fire's ignition (read-only, EXP-2026-026 side read).

Usage: python scripts/pine_path_fuels.py fires/pinelands/wharton_2022.json <sources_root> <out.json>
Paths are fans of rays from the ignition (compass bearings, toward), sampled every 30 m from 0.2 to 5 km (observed overnight
reach to the 05:54Z centroid was 4.5 km, EXP-020). Fuel model is categorical: reported as shares, not a median.
"""
import json, sys, os, collections
import numpy as np
import rasterio
from pyproj import Transformer

FBFM_NAMES = {91: "NB1 urban", 92: "NB2 snow", 93: "NB3 agri", 98: "NB8 water", 99: "NB9 bare",
              101: "GR1", 102: "GR2", 103: "GR3", 104: "GR4", 105: "GR5", 106: "GR6", 107: "GR7", 108: "GR8", 109: "GR9", 124: "GS4", 121: "GS1", 122: "GS2", 123: "GS3", 141: "SH1", 142: "SH2", 143: "SH3",
              144: "SH4", 145: "SH5", 146: "SH6", 147: "SH7", 148: "SH8", 149: "SH9", 161: "TU1", 162: "TU2", 163: "TU3",
              164: "TU4", 165: "TU5", 181: "TL1", 182: "TL2", 183: "TL3", 184: "TL4", 185: "TL5", 186: "TL6", 187: "TL7",
              188: "TL8", 189: "TL9", 201: "SB1", 202: "SB2", 203: "SB3", 204: "SB4"}

PATHS = {"C1 path 76-110 deg": (76, 110), "observed 141 deg (136-146)": (136, 146), "observed 141 deg ray": (141, 141),
         "C1 centre ray 93 deg": (93, 93)}


def main(fire_json, root, out):
    f = json.load(open(fire_json))
    d = os.path.join(root, f["folder"])
    lat0, lon0 = f["ignition"]["lat"], f["ignition"]["lon"]
    units = f["landfire"]["units"]
    layers = {k: os.path.join(d, f["landfire"][k]) for k in ("fbfm40", "cc", "ch", "cbh", "cbd")}
    with rasterio.open(layers["fbfm40"]) as src:
        crs = src.crs
    tr = Transformer.from_crs("EPSG:4326", crs, always_xy=True)
    x0, y0 = tr.transform(lon0, lat0)
    dists = np.arange(200.0, 5000.0 + 1, 30.0)
    res = dict(fire=f["name"], ignition=[lat0, lon0], dist_m=[200, 5000], step_m=30, layers=layers,
               units=units, source="LANDFIRE LF 2020 (ScienceBase), as staged for EXP-2026-020", paths={})
    for name, (b0, b1) in PATHS.items():
        bearings = np.arange(b0, b1 + 1, 2.0) if b1 > b0 else np.array([float(b0)])
        pts = [(x0 + r * np.sin(np.radians(b)), y0 + r * np.cos(np.radians(b))) for b in bearings for r in dists]
        vals = {}
        for k, p in layers.items():
            with rasterio.open(p) as src:
                v = np.array([s[0] for s in src.sample(pts)], dtype=float)
                if src.nodata is not None:
                    v[v == src.nodata] = np.nan
            vals[k] = v
        fb = vals["fbfm40"]
        burnable = (fb > 100) & np.isfinite(fb)
        cnt = collections.Counter(int(x) for x in fb[np.isfinite(fb)])
        n = sum(cnt.values())
        row = dict(bearings=[float(bearings[0]), float(bearings[-1])], n_samples=int(n),
                   fuel_shares={FBFM_NAMES.get(c, str(c)): round(m / n, 3) for c, m in cnt.most_common(6)},
                   fuel_mode=FBFM_NAMES.get(cnt.most_common(1)[0][0], "?"))
        for k in ("cc", "ch", "cbh", "cbd"):
            v = vals[k] * units[k]
            v = v[burnable & np.isfinite(v) & (vals[k] >= 0)]
            canopy = v[v > 0] if k != "cc" else v
            row[k] = dict(median_burnable=round(float(np.median(v)), 3) if v.size else None,
                          median_where_canopy=round(float(np.median(canopy)), 3) if canopy.size else None,
                          share_zero=round(float(np.mean(v == 0)), 3) if v.size else None)
        res["paths"][name] = row
    json.dump(res, open(out, "w"), indent=1)
    print(json.dumps(res["paths"], indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:4])
