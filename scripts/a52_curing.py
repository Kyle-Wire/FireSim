"""PROTOCOL-FIRE A52 fix F2: the curing map for run_fire.py --curing, from A47's pre-fire Landsat rasters.

python scripts/a52_curing.py <data_root> <runs_root> fire [fire ...]
Reads runs/a47_green/<fire>.npz (CWFIS curing as a fraction 0-1, rows north-first, label 0 = a clear land reading) and
writes runs/a52/curing_<fire>.npz with key "curing" in % on the fire's 30 m LANDFIRE grid, row 0 = south, NaN where
there is no reading (town, water, snow, cloud gap; Fire.use_curing reads NaN as fully cured, i.e. M5). Checked by
loading it through Fire(...).use_curing.
"""
import json, os, sys
import numpy as np

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
from firesim.real import Fire  # noqa: E402
from a43_terms_tables import BLIND  # noqa: E402

if __name__ == "__main__":
    data, runs = sys.argv[1:3]
    os.makedirs(os.path.join(runs, "a52"), exist_ok=True)
    for fz in sys.argv[3:]:
        z = np.load(os.path.join(runs, "a47_green", f"{fz}.npz"))
        c = z["curing"][::-1].astype(np.float64); lab = z["label"][::-1]
        c = np.where(np.isfinite(c) & (lab == 0), 100.0 * c, np.nan)
        out = os.path.join(runs, "a52", f"curing_{fz}.npz"); np.savez_compressed(out, curing=c.astype(np.float32))
        fire = Fire(os.path.join(REPO, "fires", "blind" if fz in BLIND else "", f"{fz}.json"), data, 10.0)
        fire.use_curing(out)
        f = fire.fuel; grass = ((f >= 101) & (f <= 109)) | ((f >= 121) & (f <= 124))
        r = dict(shape=list(c.shape), reading=float(np.isfinite(c).mean()), grass_cells=int(grass.sum()),
                 grass_with_reading=float(np.isfinite(c[grass]).mean()) if grass.any() else None,
                 grass_under_20=float((c[grass] < 20).mean()) if grass.any() else None,
                 grass_20_40=float(((c[grass] >= 20) & (c[grass] < 40)).mean()) if grass.any() else None,
                 grass_median=float(np.nanmedian(c[grass])) if grass.any() else None)
        print(fz, json.dumps(r), flush=True)
