"""EXP-2026-014: build the Jones Road 2025 input folder for scripts/run_fire.py on THE-COW. Written fresh, 16 Dec 2026.

    python scripts/pine_inputs.py <data_root>            # data_root = $SPARC_DATA/archive/sources (rule 5)

Writes <data_root>/firesim.fire-inputs.jones-road.2025/ with:
  landfire/   LF 2024 FBFM40, CC, CH, CBH, CBD (disturbance through FY2024, i.e. to 30 Sep 2024, before the 22 Apr 2025
              fire) and LF 2020 Elev, from the LANDFIRE ImageServers on lfps.usgs.gov (exportImage, native 30 m grid,
              nearest neighbour; the same method as FireSim data/_scripts/fetch_landfire.py). US government work.
  weather/    IEM ASOS hourly for the four inland stations EXP-013 checked (KMJX, KNEL, KWRI, KBLM). Public domain.
  buildings/  Microsoft US Building Footprints v2 (New Jersey, ODbL) as centroids inside the box; label -1 (no loss
              record is scored: the Pinelands case scores spread, not houses).
  MANIFEST.jsonl  one line per file: url, licence, bytes, sha256, fetched_utc.
and fires/pinelands/jones_road_2025.json (the run config). HRRR is fetched after this by scripts/fetch_hrrr.py.

Box: the Sentinel-2 dNBR scar of EXP-012 (results/pinelands/jones_scar_20m.npz) plus 8 km on every side, so an
over-spread model is not cut by the box edge before the 1.6x area-ratio line is reached.
"""
import hashlib, io, json, math, os, sys, time, zipfile
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import requests

ROOT = Path(__file__).resolve().parents[1]
FOLDER = "firesim.fire-inputs.jones-road.2025"
LFPS = "https://lfps.usgs.gov/arcgis/rest/services"
LAYERS = {"fbfm40": "Landfire_LF2024/LF2024_FBFM40_CONUS", "cc": "Landfire_LF2024/LF2024_CC_CONUS",
          "ch": "Landfire_LF2024/LF2024_CH_CONUS", "cbh": "Landfire_LF2024/LF2024_CBH_CONUS",
          "cbd": "Landfire_LF2024/LF2024_CBD_CONUS", "elev": "Landfire_Topo/LF2020_Elev_CONUS"}
STATIONS = ["MJX", "NEL", "WRI", "BLM"]
MS_NJ = "https://minedbuildings.z5.web.core.windows.net/legacy/usbuildings-v2/NewJersey.geojson.zip"
MARGIN_M = 8000.0
S = requests.Session(); S.headers["User-Agent"] = "firesim-data-fetch/0.1"


def log(out, path, url, lic, note=""):
    b = Path(path).read_bytes()
    rec = dict(file=str(Path(path).relative_to(out)), url=url, licence=lic, bytes=len(b), sha256=hashlib.sha256(b).hexdigest(),
               fetched_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), note=note)
    with open(out / "MANIFEST.jsonl", "a") as fh:
        fh.write(json.dumps(rec) + "\n")


def get(url, params=None, raw=False, tries=5):
    for i in range(tries):
        try:
            r = S.get(url, params=params, timeout=300); r.raise_for_status()
            if not raw:
                return r.json()
            return r.content
        except Exception as e:                                   # noqa: BLE001
            print("  retry", i, e, flush=True); time.sleep(5 * (i + 1))
    raise RuntimeError("failed " + url)


def box():
    from pyproj import Transformer
    z = np.load(ROOT / "results" / "pinelands" / "jones_scar_20m.npz"); s = z["scar"] > 0; T = z["transform"]
    r, c = np.nonzero(s)
    x0, x1 = T[2] + c.min() * T[0] - MARGIN_M, T[2] + (c.max() + 1) * T[0] + MARGIN_M
    y1, y0 = T[5] + r.min() * T[4] + MARGIN_M, T[5] + (r.max() + 1) * T[4] - MARGIN_M
    tr = Transformer.from_crs(32618, 4326, always_xy=True)
    lo, la = tr.transform([x0, x1, x0, x1], [y0, y0, y1, y1])
    return [round(min(lo), 4), round(min(la), 4), round(max(lo), 4), round(max(la), 4)]


def landfire(out, bb):
    import rasterio
    from rasterio.io import MemoryFile
    from rasterio.transform import from_origin
    from rasterio.warp import transform_bounds
    from pyproj import CRS
    d = out / "landfire"; d.mkdir(exist_ok=True); files = {}
    for key, svc in LAYERS.items():
        name = svc.split("/")[-1].replace("_CONUS", "") + ".tif"; dst = d / name; files[key] = f"landfire/{name}"
        if dst.exists():
            print("  have", name); continue
        url = f"{LFPS}/{svc}/ImageServer"; info = get(url, {"f": "json"})
        wkid = info["spatialReference"].get("latestWkid") or info["spatialReference"]["wkid"]
        crs = CRS.from_user_input(f"EPSG:{wkid}"); res = info["pixelSizeX"]; ox, oy = info["extent"]["xmin"], info["extent"]["ymax"]
        w, s_, e, n = transform_bounds("EPSG:4326", crs, *bb, densify_pts=51)
        x0 = ox + math.floor((w - ox) / res) * res; x1 = ox + math.ceil((e - ox) / res) * res
        y1 = oy - math.floor((oy - n) / res) * res; y0 = oy - math.ceil((oy - s_) / res) * res
        W, H = int(round((x1 - x0) / res)), int(round((y1 - y0) / res))
        assert W <= 4000 and H <= 4000, (W, H)
        nodata = info.get("noDataValue", -9999)
        dtype = {"S16": "int16", "U8": "uint8", "S32": "int32", "F32": "float32", "U16": "uint16"}[info["pixelType"]]
        content = get(url + "/exportImage", {"bbox": f"{x0},{y0},{x1},{y1}", "bboxSR": wkid, "imageSR": wkid, "size": f"{W},{H}",
                                             "format": "tiff", "pixelType": info["pixelType"], "noData": nodata,
                                             "interpolation": "RSP_NearestNeighbor", "f": "image"}, raw=True)
        with MemoryFile(content) as mf, mf.open() as ds:
            a = ds.read(1); t = ds.transform
            assert a.shape == (H, W) and abs(t.a - res) < 1e-6 and abs(t.c - x0) < 1e-3 and abs(t.f - y1) < 1e-3, (a.shape, t)
        prof = dict(driver="GTiff", width=W, height=H, count=1, dtype=dtype, crs=crs, transform=from_origin(x0, y1, res, res),
                    nodata=nodata, compress="DEFLATE", predictor=2, tiled=True, blockxsize=256, blockysize=256)
        with rasterio.open(dst, "w", **prof) as o:
            o.write(a.astype(dtype), 1); o.update_tags(source=url, layer=svc)
        v = a != nodata
        log(out, dst, url + "/exportImage", "USGS public domain (LANDFIRE, no licence named: N17)",
            f"{W}x{H} at {res} m, EPSG:{wkid}, valid {v.mean():.3f}, range {a[v].min()}..{a[v].max()}")
        print(" ", name, W, H, f"valid {v.mean():.3f}", flush=True)
    return files


def asos(out):
    import csv
    d = out / "weather"; d.mkdir(exist_ok=True); st = []
    for sid in STATIONS:
        dst = d / f"asos_{sid}_main.csv"
        url = "https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py"
        p = dict(station=sid, data="all", year1=2025, month1=4, day1=22, hour1=0, year2=2025, month2=4, day2=25, hour2=0,
                 tz="Etc/UTC", format="onlycomma", latlon="yes", elev="yes", missing="M", trace="T", direct="no",
                 report_type=["3", "4"])
        if not dst.exists():
            dst.write_bytes(get(url, p, raw=True)); log(out, dst, url + f"?station={sid}", "IEM / NWS ASOS, public domain")
            time.sleep(2)
        rows = list(csv.DictReader(open(dst)))
        assert rows, f"no rows for {sid}"
        st.append(dict(id="K" + sid, kind="asos", lat=float(rows[0]["lat"]), lon=float(rows[0]["lon"]), file=f"weather/asos_{sid}_main.csv"))
        print(" ", sid, len(rows), "rows", flush=True)
    return st


def buildings(out, bb):
    import geopandas as gpd
    from shapely.geometry import box as sbox
    d = out / "buildings"; d.mkdir(exist_ok=True); dst = d / "ms_v2_centroids.gpkg"
    if dst.exists():
        return "buildings/ms_v2_centroids.gpkg"
    raw = d / "NewJersey.geojson.zip"
    if not raw.exists():
        raw.write_bytes(get(MS_NJ, raw=True)); log(out, raw, MS_NJ, "ODbL 1.0 (Microsoft US Building Footprints)")
    with zipfile.ZipFile(raw) as z:
        name = [n for n in z.namelist() if n.endswith(".geojson")][0]
        g = gpd.read_file(io.BytesIO(z.read(name)), bbox=tuple(bb))
    g = g[g.intersects(sbox(*bb))].to_crs(5070)
    pts = gpd.GeoDataFrame(dict(area_m2=g.geometry.area.round(1).values), geometry=g.geometry.centroid.values, crs=5070)
    pts.to_file(dst, layer="buildings", driver="GPKG")
    log(out, dst, MS_NJ, "ODbL 1.0 (derived centroids)", f"{len(pts)} buildings inside the box")
    print("  buildings", len(pts), flush=True)
    return "buildings/ms_v2_centroids.gpkg"


def main(data_root):
    out = Path(data_root).expanduser() / FOLDER; out.mkdir(parents=True, exist_ok=True)
    bb = box(); print("box", bb, flush=True)
    lf = landfire(out, bb); st = asos(out); bfile = buildings(out, bb)
    cfg = {
        "name": "Jones Road 2025", "role": "DEV (Pinelands, EXP-2026-011 bucket)", "folder": FOLDER, "region_id": "coastal-nj",
        "ignition_utc": "2025-04-22T16:15:00Z",
        "ignition_source": "EXP-2026-012: GOES-19 first fire pixel 16:16Z at 39.821 N, 74.326 W; EXP-2026-014 fixes 16:15Z at the centroid of the 16:56Z VIIRS detections",
        "ignition": None, "hours": 40, "box": bb,
        "box_note": "Sentinel-2 dNBR scar (EXP-012) bounding box plus 8 km",
        "landfire": {**lf, "units": {"cc": 0.01, "ch": 0.1, "cbh": 0.1, "cbd": 0.01},
                     "units_source": "LANDFIRE LF 2024 encodings as in FireSim data/eaton_2025/landfire/VERSION.md: CC %, CH m x 10, CBH m x 10, CBD kg/m3 x 100"},
        "live_moisture": [0.60, 0.90],
        "live_moisture_note": "Scott and Burgan 2005 (RMRS-GTR-153) live scenario L2 (herbaceous 60 %, woody 90 %): an assumption, not a measurement, for a pre-green-up April in a drought (deciduous scrub oak and huckleberry not leafed out; pitch pine old foliage). Fixed before any run (EXP-2026-014 A1).",
        "stations": st,
        "buildings": {"file": bfile, "layer": "buildings", "area_m2": 150.0,
                      "note": "Microsoft US Building Footprints v2 centroids (ODbL); no loss labels: houses are not scored in the Pinelands case"},
        "perimeters": [],
        "perimeters_note": "scored by scripts/pine_m5_score.py on the EXP-2026-014 VIIRS-pass outlines, not here",
    }
    # the ignition point: centroid of the 16:56Z VIIRS detections (EXP-014 3.)
    import csv
    det = [r for r in csv.DictReader(open(ROOT / "results" / "pinelands" / "jones_viirs.csv")) if r["time"].startswith("2025-04-22T16:56")]
    cfg["ignition"] = {"lat": round(float(np.mean([float(r["lat"]) for r in det])), 5), "lon": round(float(np.mean([float(r["lon"]) for r in det])), 5),
                       "radius_m": 150.0, "source": f"centroid of the {len(det)} NOAA-20 VIIRS detections at 16:56:41Z 22 Apr 2025 (results/pinelands/jones_viirs.csv)"}
    p = ROOT / "fires" / "pinelands" / "jones_road_2025.json"
    p.write_text(json.dumps(cfg, indent=1) + "\n")
    print("config", p, flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
