"""Exploratory (not pre-registered in EXP-2026-012): burned area reached by each VIIRS pass = final scar cells within
750 m of any detection up to that pass. Written fresh 16 Dec 2026. Output results/pinelands/jones_progress.json."""
import csv, datetime as dt, json
from pathlib import Path
import numpy as np
from scipy import ndimage
from pyproj import Transformer
OUT = Path(__file__).resolve().parents[1] / "results" / "pinelands"
z = np.load(OUT / "jones_scar_20m.npz"); scar = z["scar"].astype(bool); T = z["transform"]
tr = Transformer.from_crs(4326, 32618, always_xy=True)
det = [r for r in csv.DictReader(open(OUT / "jones_viirs.csv")) if int(r["persistent"]) <= 0]
x, y = tr.transform([float(r["lon"]) for r in det], [float(r["lat"]) for r in det])
col = ((np.array(x) - T[2]) / T[0]).astype(int); row = ((np.array(y) - T[5]) / T[4]).astype(int)
tt = np.array([dt.datetime.fromisoformat(r["time"][:19]) for r in det])
H, W = scar.shape; ok = (row >= 0) & (row < H) & (col >= 0) & (col < W)
yy, xx = np.mgrid[0:H, 0:W]
out = {}
for p in sorted(set(tt)):
    m = (tt <= p) & ok
    seed = np.zeros_like(scar); seed[row[m], col[m]] = True
    dist = ndimage.distance_transform_edt(~seed) * 20
    a = (scar & (dist <= 750)).sum() * 0.04
    out[p.isoformat() + "Z"] = {"ha": round(a, 1), "acres": round(a / 0.40468564), "n_det": int(m.sum())}
json.dump(out, open(OUT / "jones_progress.json", "w"), indent=1)
for k, v in out.items(): print(k, v)
