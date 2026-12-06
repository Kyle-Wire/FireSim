"""PROTOCOL-FIRE A50 burn history: burned_10y and treated_10y on each fire's 30 m LANDFIRE grid.

python scripts/a50_history.py <data_root> <runs_root> [fire ...]
Sources (downloaded with the owner's yes, 6 Dec 2026), under <data_root>/_national/burn_history/:
- mtbs/mtbs_perimeter_data.zip: MTBS burned-area boundaries (USGS/USFS, public domain), field ig_date.
- facts/S_USA.Activity_HazFuelTrt_PL.gdb.zip: USFS FACTS hazardous fuel treatment polygons (public domain),
  field DATE_COMPLETED; rows with no completion date are dropped.
A record counts when its date is strictly before the ignition day and no more than 10 years before it (the fire's
own MTBS perimeter starts on the ignition day and so never counts). Clipped records go to
<data_root>/<folder>/burn_history/{mtbs,facts}.gpkg (no addresses in either source); the grids, row 0 = south as
Fire, go to <runs_root>/a50_history/<fire>.npz.
"""
import json, os, sys
from datetime import timedelta
import numpy as np
import pandas as pd

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
from firesim.real import Fire  # noqa: E402
from a46_tables import ORDER  # noqa: E402
from a43_terms_tables import BLIND  # noqa: E402

IGN_OVERRIDE = {"east_troublesome_2020": "2020-10-14"}
SRC = {"mtbs": ("mtbs/mtbs_perimeter_data.zip", "mtbs_perims_DD.shp", "ig_date", ["event_id", "incid_name", "incid_type", "ig_date"]),
       "facts": ("facts/S_USA.Activity_HazFuelTrt_PL.gdb.zip", "S_USA.Activity_HazFuelTrt_PL.gdb", "DATE_COMPLETED",
                 ["SUID", "ACTIVITY_CODE", "ACTIVITY", "DATE_COMPLETED", "GIS_ACRES"])}


def run(fz, data, runs):
    import pyogrio, geopandas as gpd
    from rasterio import features
    from rasterio.transform import from_origin
    fire = Fire(os.path.join(REPO, "fires", "blind" if fz in BLIND else "", f"{fz}.json"), data, 30.0)
    t0 = pd.Timestamp(fire.t0).tz_convert("UTC").tz_localize(None).normalize()    # ignition day
    t0 = pd.Timestamp(IGN_OVERRIDE.get(fz, t0))
    lo = t0 - pd.DateOffset(years=10)
    b = fire.cfg["box"]; pad = 0.05
    tf = from_origin(fire.left, fire.top, fire.res, fire.res)
    out, rep = {}, {}
    hd = os.path.join(data, fire.cfg["folder"], "burn_history"); os.makedirs(hd, exist_ok=True)
    for key, (z, inner, dcol, cols) in SRC.items():
        path = f"/vsizip/{os.path.join(data, '_national', 'burn_history', z)}/{inner}".replace("\\", "/")
        g = pyogrio.read_dataframe(path, columns=cols, bbox=(b[0] - pad, b[1] - pad, b[2] + pad, b[3] + pad))
        d = pd.to_datetime(g[dcol], errors="coerce", utc=True).dt.tz_localize(None)
        g = g[d.notna() & (d < t0) & (d >= lo)].copy()
        g[dcol] = pd.to_datetime(g[dcol], errors="coerce", utc=True).dt.strftime("%Y-%m-%d")
        g.to_file(os.path.join(hd, f"{key}.gpkg"), driver="GPKG")
        gg = g.to_crs(fire.crs)
        shapes = [(s, 1) for s in gg.geometry if s is not None and not s.is_empty]
        m = features.rasterize(shapes, out_shape=(fire.ny30, fire.nx30), transform=tf, fill=0, dtype="uint8")[::-1] if shapes else np.zeros((fire.ny30, fire.nx30), np.uint8)
        name = "burned_10y" if key == "mtbs" else "treated_10y"
        out[name] = m.astype(np.float32)
        rep[name] = dict(records=int(len(g)), share=float(m.mean()), window=[str(lo.date()), str(t0.date())])
    os.makedirs(os.path.join(runs, "a50_history"), exist_ok=True)
    np.savez_compressed(os.path.join(runs, "a50_history", f"{fz}.npz"), meta=json.dumps(rep), **out)
    return rep


if __name__ == "__main__":
    data, runs = sys.argv[1:3]
    for fz in (sys.argv[3:] or ORDER):
        print(fz, json.dumps(run(fz, data, runs)), flush=True)
