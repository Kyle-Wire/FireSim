"""FAST-LOOP: stream lines and primary roads for the DEV fire boxes (owner's yes, 8 Dec 2026, 12:45 PM ET). DEV fires only.

python scripts/fl_fetch_lines.py <data_root>

- USGS National Hydrography Dataset, Flowline - Large Scale (layer 6 of hydro.nationalmap.gov/arcgis/rest/services/nhd/MapServer),
  queried by each fire's box, GeoJSON, all features (paged). Public domain (USGS). -> <folder>/nhd/nhd_flowline.geojson
- US Census Bureau TIGER/Line 2023 Primary Roads (national file, interstates and US highways). Public domain.
  -> <data_root>/_national/tiger/tl_2023_us_primaryroads.zip, clipped per box to <folder>/roads/tiger_primaryroads.gpkg
Each file is recorded in <data_root>/prefire_downloads.jsonl. No address or parcel is read.
"""
import json, os, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(REPO, "scripts"))
import a52_score as SC  # noqa: E402

NHD = "https://hydro.nationalmap.gov/arcgis/rest/services/nhd/MapServer/6/query"
TIGER = "https://www2.census.gov/geo/tiger/TIGER2023/PRIMARYROADS/tl_2023_us_primaryroads.zip"


def get(url, tries=5):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "firesim-research"}), timeout=180) as r:
                return r.read()
        except Exception as e:
            print("retry", k, e, flush=True); time.sleep(10 * (k + 1))
    raise RuntimeError(url)


def record(data, fire, dataset, source, licence, path, note):
    with open(os.path.join(data, "prefire_downloads.jsonl"), "a") as f:
        f.write(json.dumps(dict(utc=datetime.now(timezone.utc).isoformat(timespec="seconds"), fire=fire, dataset=dataset, source=source,
                                licence=licence, file=os.path.relpath(path, data), note=note, prefire_ok=True)) + "\n")


def main():
    data = sys.argv[1]
    import geopandas as gpd
    tz = os.path.join(data, "_national", "tiger", os.path.basename(TIGER))
    if not os.path.exists(tz):
        os.makedirs(os.path.dirname(tz), exist_ok=True); open(tz, "wb").write(get(TIGER))
        record(data, "_national", "US Census Bureau TIGER/Line 2023 Primary Roads (national)", TIGER, "US Government work, public domain (US Census Bureau)",
               tz, "owner's yes 8 Dec 2026; DEV fire boxes are clipped from it")
    roads = gpd.read_file(tz)
    for fz in sorted(SC.DEV, key=lambda f: f != "almeda_2020"):
      try:
          cfg = json.load(open(SC.cfg_path(fz))); w, s, e, n = cfg["box"]; fd = os.path.join(data, cfg["folder"])
          out = os.path.join(fd, "nhd", "nhd_flowline.geojson")
          if not os.path.exists(out):
              feats, off = [], 0
              while True:
                  q = dict(geometry=f"{w},{s},{e},{n}", geometryType="esriGeometryEnvelope", inSR=4326, spatialRel="esriSpatialRelIntersects",
                           outFields="gnis_name,ftype,fcode,lengthkm", returnGeometry="true", outSR=4326, f="geojson", resultOffset=off, resultRecordCount=1000)
                  d = json.loads(get(NHD + "?" + urllib.parse.urlencode(q)))
                  feats += d.get("features", []); off += len(d.get("features", []))
                  if not d.get("features") or not (d.get("exceededTransferLimit") or d.get("properties", {}).get("exceededTransferLimit")):
                      break
              os.makedirs(os.path.dirname(out), exist_ok=True)
              json.dump(dict(type="FeatureCollection", features=feats), open(out, "w"))
              record(data, fz, "USGS National Hydrography Dataset, Flowline - Large Scale (nhd MapServer layer 6)", NHD + f" (envelope {w},{s},{e},{n})",
                     "US Government work, public domain (USGS)", out, f"{len(feats)} flowlines in the fire box; owner's yes 8 Dec 2026")
          ro = os.path.join(fd, "roads", "tiger_primaryroads.gpkg")
          if not os.path.exists(ro):
              os.makedirs(os.path.dirname(ro), exist_ok=True)
              r = roads.cx[w:e, s:n] if roads.crs.to_epsg() in (4269, 4326) else roads.to_crs(4326).cx[w:e, s:n]
              r.to_file(ro, driver="GPKG")
              record(data, fz, "US Census Bureau TIGER/Line 2023 Primary Roads, clipped to the fire box", TIGER, "US Government work, public domain (US Census Bureau)",
                     ro, f"{len(r)} road pieces; names {sorted(set(r['FULLNAME'].dropna()))[:8]}")
          print(fz, "nhd", len(gpd.read_file(out)), "roads", len(gpd.read_file(ro)), flush=True)
      except Exception as ex:
          print(fz, 'failed', ex, flush=True)


if __name__ == "__main__":
    main()
