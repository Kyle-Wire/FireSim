"""Clip FEMA USA Structures (public domain; gis.fema.gov/USA_STRUCTURES/Zipped/, files of 13 Sep 2025 for CA and CO,
13 Sep 2026 for OR) to each fire's model box, keeping only height, footprint, occupancy class and date/source fields.
Address, city, ZIP, county, coordinates, population and ID fields are never read.

python scripts/usa_structures_clip.py <data_root> [fire ...]
Writes <data_root>/<fire>/buildings_usast/usa_structures.gpkg (layer 'fp', the fire's CRS) and prints the fill:
share with a height, share whose image date is before the fire's start, and the sources.
"""
import json, os, sys
import numpy as np
REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, REPO)
from firesim.real import Fire  # noqa: E402

KEEP = ["HEIGHT", "SQMETERS", "OCC_CLS", "OUTBLDG", "SOURCE", "IMAGE_NAME", "IMAGE_DATE", "VAL_METHOD", "PROD_DATE"]
ST = {"marshall_2021": "CO", "east_troublesome_2020": "CO", "almeda_2020": "OR", "tubbs_2017": "CA", "camp_2018": "CA", "eaton_2025": "CA", "palisades_2025": "CA"}
BLIND = ["almeda_2020", "eaton_2025", "palisades_2025"]

if __name__ == "__main__":
    import pyogrio, geopandas as gpd
    from shapely.geometry import box
    data = sys.argv[1]; out = {}
    for fz in (sys.argv[2:] or list(ST)):
        cfg = os.path.join(REPO, "fires", "blind" if fz in BLIND else "", f"{fz}.json"); fire = Fire(cfg, data, 10.0)
        bb = gpd.GeoSeries([box(fire.left, fire.bottom, fire.left + fire.nx30 * fire.res, fire.bottom + fire.ny30 * fire.res)], crs=fire.crs).to_crs(4326).total_bounds
        g = pyogrio.read_dataframe(os.path.join(data, "_usa_structures", "gdb", f"{ST[fz]}_Structures.gdb"), columns=KEEP, bbox=tuple(bb)).to_crs(fire.crs)
        os.makedirs(os.path.join(data, fz, "buildings_usast"), exist_ok=True)
        g.to_file(os.path.join(data, fz, "buildings_usast", "usa_structures.gpkg"), layer="fp", driver="GPKG")
        t0 = fire.t0.replace(tzinfo=None) if getattr(fire.t0, "tzinfo", None) else fire.t0
        dt = gpd.pd.to_datetime(g["IMAGE_DATE"], errors="coerce")
        try: dt = dt.dt.tz_localize(None)
        except (TypeError, AttributeError): pass
        h = gpd.pd.to_numeric(g["HEIGHT"], errors="coerce")
        out[fz] = dict(n=int(len(g)), height_filled=float((h > 0).mean()), height_median=float(h[h > 0].median()) if (h > 0).any() else None,
                       image_date_known=float(dt.notna().mean()), image_before_fire=float((dt < t0).mean()),
                       image_year=dt.dt.year.value_counts().sort_index().to_dict(), source=g["SOURCE"].value_counts().head(6).to_dict(),
                       val_method=g["VAL_METHOD"].value_counts().head(6).to_dict(), occ=g["OCC_CLS"].value_counts().head(6).to_dict())
        print(fz, json.dumps(out[fz], default=str), flush=True)
    os.makedirs(os.path.join(REPO, "results", "urban"), exist_ok=True)
    json.dump(out, open(os.path.join(REPO, "results", "urban", "usa_structures_fill.json"), "w"), indent=1, default=str)
