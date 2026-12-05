"""A46 heights, step 1 (Windows FireSim env): the outlines whose height the A46 readings use, per fire.

python scripts/a46_height_targets.py <data_root> <runs_root> [fire ...]
Targets = every outline of the A46 source (runs/a40_footprints, or runs/a39_footprints for Tubbs and Camp) whose
centroid lies within 160 m of an A46 house row (100 m windows plus the 60 m lee-cavity reach). Written to
runs/a46_heights/<fire>_targets.gpkg, layer 'fp', EPSG:3857 (the USGS EPT lidar frame), column oid = row index in
the outline file. No addresses; the outline files hold geometry only.
"""
import os, sys
import numpy as np
REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
from scipy.spatial import cKDTree  # noqa: E402
from firesim.real import Fire  # noqa: E402
from a43_terms_tables import coords, BLIND  # noqa: E402
from a46_tables import ORDER, PRE  # noqa: E402

if __name__ == "__main__":
    import geopandas as gpd
    data, runs = sys.argv[1:3]; out = os.path.join(runs, "a46_heights"); os.makedirs(out, exist_ok=True)
    for fz in (sys.argv[3:] or ORDER):
        fire = Fire(os.path.join(REPO, "fires", "blind" if fz in BLIND else "", f"{fz}.json"), data, 10.0)
        hx, hy, _ = coords(fz, data, runs, fire)
        g = gpd.read_file(os.path.join(runs, "a40_footprints" if fz in PRE else "a39_footprints", f"{fz}.gpkg"), layer="fp").to_crs(fire.crs)
        c = g.geometry.centroid; ox = c.x.values - fire.left - 0.5 * fire.cell; oy = c.y.values - fire.bottom - 0.5 * fire.cell
        d, _ = cKDTree(np.c_[hx, hy]).query(np.c_[ox, oy], distance_upper_bound=160.0)
        t = g[np.isfinite(d)].copy(); t["oid"] = np.where(np.isfinite(d))[0]
        t[["oid", "geometry"]].to_crs(3857).to_file(os.path.join(out, f"{fz}_targets.gpkg"), layer="fp", driver="GPKG")
        print(fz, "outlines", len(g), "targets", len(t), "t0", fire.t0.isoformat(), flush=True)
