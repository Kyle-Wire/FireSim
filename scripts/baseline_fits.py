"""PROTOCOL-FIRE section 3, baselines B0, B1, B2: fitted on the four calibration fires only (no blind outcome read).

python scripts/baseline_fits.py <data_root> <out.json>

Buildings and labels: each calibration config's building file (USGS CC0 release points in the fire's box, bldg_cond
"B" = destroyed), all exposure types (population B as A3 defines it for these fires).
- B0: every building gets the calibration fires' pooled destroyed fraction.
- B1: USFS Wildfire Risk to Communities "Risk to Potential Structures" (data/<fire>/wrc/RPS.tif) at the building,
  x = ln(1 + RPS / m) with m the median positive RPS over the calibration buildings (RPS 0 or no data -> x = 0),
  p = logistic(a + b x).
- B2: metres from the building to the nearest burnable wildland fuel cell (LANDFIRE FBFM40 code above 100, from the
  fuels version the fire used; urban, agricultural, water and barren codes 91-99 are not wildland fuel),
  x = ln(1 + d / 30 m), p = logistic(a + b x).
Fits: maximum likelihood, each calibration fire's buildings weighted equally (as A35's S1 fit). Writes the parameters
and, per fire, n, destroyed and the in-sample bits per building.
"""
import json, os, sys
import numpy as np
import geopandas as gpd, rasterio
from scipy.ndimage import distance_transform_edt
from scipy.optimize import minimize

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CAL = ["marshall_2021", "tubbs_2017", "east_troublesome_2020", "camp_2018"]


def buildings(cfg, data):
    b = cfg["buildings"]; path = os.path.join(data, b["file"].replace("!", "!/") if False else b["file"])
    if "!" in path:
        z, inner = path.split("!"); path = f"zip://{z}!{inner}"
    g = gpd.read_file(path, where=b.get("where"))
    w, s, e, n = cfg["box"]; g = g.to_crs(4326).cx[w:e, s:n]
    y = np.isin(g[b["label_field"]].astype(str).values, b["destroyed"]).astype(float)
    return g, y


def sample(tif, g):
    with rasterio.open(tif) as r:
        pts = g.to_crs(r.crs).geometry; v = np.array([x[0] for x in r.sample(zip(pts.x, pts.y))], float)
        nd = r.nodata
    if nd is not None:
        v[v == nd] = np.nan
    return v


def wild_distance(tif, g):
    with rasterio.open(tif) as r:
        a = r.read(1); tf = r.transform; crs = r.crs
    wild = a > 100
    d = distance_transform_edt(~wild) * abs(tf.a)
    pts = g.to_crs(crs).geometry; rows, cols = rasterio.transform.rowcol(tf, pts.x.values, pts.y.values)
    rows = np.clip(np.asarray(rows), 0, a.shape[0] - 1); cols = np.clip(np.asarray(cols), 0, a.shape[1] - 1)
    return d[rows, cols]


def bits(y, p):
    p = np.clip(p, 0.005, 0.995); return float(-(y * np.log2(p) + (1 - y) * np.log2(1 - p)).mean())


def fit(xs, ys):
    def nll(t):
        return sum(-np.mean(y * np.log(np.clip(1 / (1 + np.exp(-(t[0] + t[1] * x))), 1e-9, 1)) +
                            (1 - y) * np.log(np.clip(1 - 1 / (1 + np.exp(-(t[0] + t[1] * x))), 1e-9, 1))) for x, y in zip(xs, ys))
    r = minimize(nll, [0.0, 0.0], method="Nelder-Mead", options=dict(xatol=1e-7, fatol=1e-10, maxiter=4000))
    return [float(r.x[0]), float(r.x[1])]


if __name__ == "__main__":
    data, outp = sys.argv[1], sys.argv[2]
    rows = {}
    for fz in CAL:
        cfg = json.load(open(os.path.join(REPO, "fires", f"{fz}.json"))); fd = os.path.join(data, cfg["folder"])
        g, y = buildings(cfg, data)
        rps = sample(os.path.join(fd, "wrc", "RPS.tif"), g)
        dist = wild_distance(os.path.join(fd, cfg["landfire"]["fbfm40"]), g)
        rows[fz] = dict(y=y, rps=rps, dist=dist)
        print(fz, len(y), int(y.sum()), flush=True)
    b0 = float(sum(r["y"].sum() for r in rows.values()) / sum(len(r["y"]) for r in rows.values()))
    allr = np.concatenate([r["rps"] for r in rows.values()]); m = float(np.median(allr[np.isfinite(allr) & (allr > 0)]))
    x1 = {k: np.log1p(np.nan_to_num(np.clip(r["rps"], 0, None), nan=0.0) / m) for k, r in rows.items()}
    x2 = {k: np.log1p(r["dist"] / 30.0) for k, r in rows.items()}
    t1 = fit(list(x1.values()), [r["y"] for r in rows.values()]); t2 = fit(list(x2.values()), [r["y"] for r in rows.values()])
    sig = lambda t, x: 1 / (1 + np.exp(-(t[0] + t[1] * x)))
    out = dict(protocol="PROTOCOL-FIRE section 3 baselines, fitted on the calibration fires only", fires=CAL,
               B0=dict(p=b0, note="pooled destroyed fraction of the calibration buildings (USGS points in each box)"),
               B1=dict(a=t1[0], b=t1[1], rps_median=m, x="ln(1 + RPS / rps_median); RPS 0 or no data -> 0", source="data/<fire>/wrc/RPS.tif (WRC 2nd edition, RDS-2020-0016-2)",
                       note="A1: built on LANDFIRE 2020 fuels; scored on blind fires of 2021 or later only"),
               B2=dict(a=t2[0], b=t2[1], x="ln(1 + d / 30), d = metres to the nearest FBFM40 cell with code > 100", source="the fire's own pre-fire LANDFIRE FBFM40"),
               per_fire={k: dict(n=int(len(r["y"])), destroyed=int(r["y"].sum()), rps_missing=int((~np.isfinite(r["rps"])).sum()),
                                 bits_B0=bits(r["y"], np.full(len(r["y"]), b0)), bits_B1=bits(r["y"], sig(t1, x1[k])), bits_B2=bits(r["y"], sig(t2, x2[k])),
                                 bits_own_rate=bits(r["y"], np.full(len(r["y"]), r["y"].mean()))) for k, r in rows.items()},
               fit="maximum likelihood, each fire's buildings weighted equally (mean log-likelihood per fire, summed)")
    json.dump(out, open(outp, "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "per_fire"}, indent=1)); print(json.dumps(out["per_fire"], indent=1))
