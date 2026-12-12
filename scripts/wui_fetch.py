"""WUI fuel map, build step 1 (docs/research/WUI_FUEL_MAP.md section 7): fetch the public-domain / open core inputs for one
fire into data/<fire>/wui/, and keep data/<fire>/wui/MANIFEST.json (per file: source URL, fetched UTC, vintage, licence
as the source states it with its URL, sha256, bytes). Window reads only (COGs over HTTP): nothing CONUS-sized is stored.

python scripts/wui_fetch.py <data_root> <fire> <step> [--threads 2]
steps (run in this order): mask0, nlcd, mask, cdl, s2, naip, reuse, all
  mask0  town-mask seed from USA Structures on disk (>= 4 buildings/ha within 100 m, section 4.1), + 300 m
  nlcd   Annual NLCD C1V1 land cover and fractional impervious (CFG years), clipped to the fire's 30 m grid box
  mask   section 4.1 town mask: developed (21-24) in the NLCD of the year before the fire, or the building rule, + 300 m; inside the grid box
  cdl    USDA CDL of the fire year (NASS CropScape clip service) over the grid box
  s2     Sentinel-2 L2A scenes of CFG dates (Element84 Earth Search, AWS COGs): B02 B03 B04 B08 (10 m), B11 B12 SCL (20 m)
  naip   last NAIP before the fire (Planetary Computer, 0.6 m, 4 band) inside the town mask only (cells outside set to 0)
  tiger  US Census TIGER/Line roads of CFG's county, where named
  lidar  USGS 3DEP points (EPT nodes on AWS) that touch the town mask, where CFG names work units
  reuse  hash and list inputs already on disk that the map reuses (USA Structures, USFS TCC, NHD, LANDFIRE)
No OSM / Overture / Microsoft layer is fetched here (section 3.2/3.3: public-domain core). Almeda's lidar (DOGAMI 2009
Medford) is not fetched here: scripts/wui_build.py streams it and keeps only the 10 m measures.
"""
import hashlib, json, os, sys, time
from datetime import datetime, timezone
import numpy as np

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, REPO)

MRLC = "https://www.mrlc.gov/downloads/sciweb1/shared/mrlc/data-bundles/Annual_NLCD_{p}_{y}_CU_C1V1.zip"
LIC = {
    "nlcd": ("Public domain (usa.gov label 1.0), Annual NLCD Collection 1", "https://data.usgs.gov/datacatalog/data/USGS:66f5b26fd34e791ae5dfd2f7"),
    "cdl": ("'public domain and free to redistribute' (NASS CDL metadata)", "https://www.nass.usda.gov/Research_and_Science/Cropland/metadata/metadata_CDL24_FGDC-STD-001-1998.htm"),
    "s2": ("Copernicus Sentinel data licence: free reproduction, distribution, adaptation; attribution 'Contains modified Copernicus Sentinel data [year]'. "
           "Commercial use not named on the page read (WUI_FUEL_MAP N15); confirm against the legal notice before product use",
           "https://ads.atmosphere.copernicus.eu/licences/ec-sentinel"),
    "naip": ("Public domain (usa.gov label 1.0)", "https://catalog.data.gov/dataset/national-agriculture-imagery-program-naip-imagery"),
    "usast": ("US government works (FEMA USA Structures)", "https://catalog.data.gov/dataset/usa-structures"),
    "tcc": ("USFS Tree Canopy Cover: 'can be used without additional permissions or fees'", "https://data.fs.usda.gov/geodata/rastergateway/treecanopycover/"),
    "nhd": ("USGS federal product; no licence named on the catalogue page (WUI_FUEL_MAP N17)", "https://catalog.data.gov/dataset/national-hydrography-dataset-plus-high-resolution-nhdplus-hr-usgs-national-map-downloadabl"),
    "tiger": ("US Census Bureau TIGER/Line, US government work (17 U.S.C. 105). Use constraints are in the .shp.xml inside the zip, copied below; the Census asks to be named as the source",
              "https://www.census.gov/programs-surveys/geography/guidance/tiger-data-products-guide.html"),
    "landfire": ("USGS/USFS product, public domain (usa.gov label 1.0 for FCCS 2023; LF2016 as already used by FireSim)", "https://landfire.gov/"),
}


CFG = {       # per fire; the mask year is the year before the fire (section 4.1)
    "almeda_2020": dict(tiger=(2020, "41029"), nlcd=(2019, 2020), mask=2019, cdl=2020, naip="2020-01-01/2020-09-07", s2=("2020-07-16", "2020-08-10", "2020-08-30"),
                        usast="OR file 13 Sep 2026", tcc=("tcc/science_tcc_2019_clip.tif", "2019 (USFS TCC Science v2025-6)"), fbfm=("landfire/LF2016_FBFM40.tif", "LF2016 Remap"),
                        skip={"lidar (DOGAMI/OLC 2022-23 Jackson County, CC0)": "post-fire (Nov 2022 - Jun 2023): vegetation after the fire, not the pre-fire fuel",
                              "lidar (USGS 3DEP)": "no 3DEP EPT project over Talent/Phoenix (WUI_FUEL_MAP 6.1)"}),
    # Marshall, 30 Dec 2021. NAIP: Colorado was flown in 2019 and again 26 Jul - 13 Aug 2021; the later one is still before the fire.
    # Sentinel-2: passes that cover tile 13TDE whole with the least cloud; Jul-Sep for irrigation, Nov-Dec for the dormant state.
    "marshall_2021": dict(nlcd=(2019, 2020, 2021), mask=2020, cdl=2021, naip="2021-01-01/2021-12-29",
                          s2=("2021-07-10", "2021-07-20", "2021-08-24", "2021-09-08", "2021-09-18", "2021-11-07", "2021-12-02", "2021-12-22"),
                          usast="CO file 13 Sep 2025", tcc=("tcc/science_tcc_2020_clip.tif", "2020 (USFS TCC Science)"), fbfm=("landfire/LF2020_FBFM40.tif", "LF 2020 (LF 2.2.0)"),
                          lidar=("CO_DRCOG_2020_B20", ("CO_DRCOG_1_2020", "CO_DRCOG_2_2020")), skip={}),
}


def now(): return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""): h.update(b)
    return h.hexdigest()


class Man:
    def __init__(self, d):
        self.p = os.path.join(d, "MANIFEST.json"); self.d = d
        self.m = json.load(open(self.p)) if os.path.exists(self.p) else dict(fire=None, note="WUI fuel map inputs (FireSim docs/research/WUI_FUEL_MAP.md)", files={}, skipped={})

    def add(self, path, **kw):
        rel = os.path.relpath(path, self.d).replace("\\", "/")
        self.m["files"][rel] = dict(kw, bytes=os.path.getsize(path), sha256=sha(path)); self.save()
        print(f"  recorded {rel} ({os.path.getsize(path) / 1e6:.1f} MB) from {kw.get('source_url', '')[:110]}", flush=True)

    def skip(self, key, why): self.m["skipped"][key] = why; self.save(); print("  skipped", key, ":", why, flush=True)

    def save(self): json.dump(self.m, open(self.p, "w"), indent=1)


def fire_box(fz, data):
    from firesim.real import Fire
    blind = os.path.exists(os.path.join(REPO, "fires", "blind", f"{fz}.json"))
    f = Fire(os.path.join(REPO, "fires", "blind" if blind else "", f"{fz}.json"), data, 30.0)
    return f, (f.left, f.bottom, f.left + f.nx30 * f.res, f.bottom + f.ny30 * f.res)


def write_tif(path, arr, prof):
    import rasterio
    prof = dict(prof, driver="GTiff", compress="deflate", tiled=True, blockxsize=512, blockysize=512, BIGTIFF="IF_SAFER")
    if arr.dtype != np.uint8 or arr.ndim == 3: prof["predictor"] = 2
    with rasterio.open(path, "w", **prof) as o:
        o.write(arr if arr.ndim == 3 else arr[None])


def clip_remote(url, bounds, crs, out, nodata=None):
    """Window of a remote COG covering bounds (in crs), written as-is in the source grid."""
    import rasterio
    from rasterio.windows import from_bounds
    from rasterio.warp import transform_bounds
    with rasterio.open(url) as s:
        b = transform_bounds(crs, s.crs, *bounds, densify_pts=21)
        w = from_bounds(*b, transform=s.transform).round_offsets().round_lengths()
        w = w.intersection(rasterio.windows.Window(0, 0, s.width, s.height))
        a = s.read(window=w); prof = s.profile.copy()
        prof.update(width=int(w.width), height=int(w.height), transform=s.window_transform(w), count=s.count)
        for k in ("blockxsize", "blockysize", "tiled", "compress", "interleave", "photometric", "layout"):
            prof.pop(k, None)
        try: cmap = s.colormap(1)
        except Exception: cmap = None
    write_tif(out, a, prof)
    if cmap:
        with rasterio.open(out, "r+") as o: o.write_colormap(1, cmap)
    return out


def step_mask0(fz, data, d, man):
    import geopandas as gpd, shapely
    from scipy.spatial import cKDTree
    f, bb = fire_box(fz, data)
    g = gpd.read_file(os.path.join(data, fz, "buildings_usast", "usa_structures.gpkg"), layer="fp").to_crs(f.crs)
    c = g.geometry.centroid; xy = np.c_[c.x.values, c.y.values]
    n = np.array([len(v) for v in cKDTree(xy).query_ball_point(xy, 100.0)]) / (np.pi * 100.0 ** 2 / 1e4)
    pts = shapely.points(xy[n >= 4.0])
    m = shapely.intersection(shapely.union_all(shapely.buffer(pts, 100.0 + 300.0, quad_segs=4)), shapely.box(*bb))
    out = os.path.join(d, "town_mask_buildings.geojson"); gpd.GeoSeries([m], crs=f.crs).to_file(out, driver="GeoJSON")
    man.add(out, source_url="derived: data/<fire>/buildings_usast/usa_structures.gpkg", fetched_utc=now(), vintage=f"USA Structures ({CFG[fz]['usast']})",
            licence=LIC["usast"][0], licence_url=LIC["usast"][1], method=">= 4 buildings/ha within 100 m of a centroid, disc 100 m + 300 m buffer, inside the 30 m grid box",
            area_km2=round(m.area / 1e6, 1))


def step_nlcd(fz, data, d, man):
    f, bb = fire_box(fz, data); os.makedirs(os.path.join(d, "nlcd"), exist_ok=True)
    for p in ("LndCov", "FctImp"):
        for y in CFG[fz]["nlcd"]:
            url = MRLC.format(p=p, y=y); tif = f"Annual_NLCD_{p}_{y}_CU_C1V1.tif"
            out = os.path.join(d, "nlcd", f"annual_nlcd_{p.lower()}_{y}_clip.tif")
            if os.path.exists(out) and f"nlcd/{os.path.basename(out)}" in man.m["files"]:
                continue
            # the TIF is a deflated zip member: window reads over HTTP fail (they stream the member from its start), so the
            # zip is downloaded to a temporary file, the window is cut, and the zip is deleted
            import subprocess
            tmp = os.path.join(d, "_tmp"); os.makedirs(tmp, exist_ok=True); z = os.path.join(tmp, os.path.basename(url))
            subprocess.run(["curl", "-sS", "--fail", "--retry", "4", "--retry-delay", "10", "-C", "-", "-o", z, url], check=True)
            clip_remote(f"/vsizip/{z}/{tif}", bb, f.crs, out)
            man.add(out, source_url=url + " (member " + tif + ")", fetched_utc=now(), vintage=str(y), licence=LIC["nlcd"][0], licence_url=LIC["nlcd"][1],
                    zip_bytes=os.path.getsize(z), method="CONUS zip downloaded to a temporary file, window over the fire's 30 m grid box cut (source grid EPSG:5070, 30 m), zip deleted")
            os.remove(z)


def step_mask(fz, data, d, man):
    import geopandas as gpd, shapely, rasterio
    from rasterio import features
    f, bb = fire_box(fz, data)
    with rasterio.open(os.path.join(d, "nlcd", f"annual_nlcd_lndcov_{CFG[fz]['mask']}_clip.tif")) as s:
        a = s.read(1); dev = np.isin(a, [21, 22, 23, 24]).astype(np.uint8)
        shapes = [shapely.geometry.shape(g) for g, v in features.shapes(dev, mask=dev.astype(bool), transform=s.transform)]
        crs = s.crs
    nl = gpd.GeoSeries(shapes, crs=crs).to_crs(f.crs)
    bm = gpd.read_file(os.path.join(d, "town_mask_buildings.geojson")).to_crs(f.crs).geometry[0]
    m = shapely.intersection(shapely.union_all([shapely.buffer(shapely.union_all(nl.values), 300.0, quad_segs=4), bm]), shapely.box(*bb))
    out = os.path.join(d, "town_mask.geojson"); gpd.GeoSeries([m], crs=f.crs).to_file(out, driver="GeoJSON")
    man.add(out, source_url=f"derived: nlcd/annual_nlcd_lndcov_{CFG[fz]['mask']}_clip.tif + town_mask_buildings.geojson", fetched_utc=now(), vintage=f"NLCD {CFG[fz]['mask']} (year before the fire)",
            licence="derived from public-domain inputs", licence_url=LIC["nlcd"][1], method="WUI_FUEL_MAP 4.1: NLCD developed 21-24 or >= 4 buildings/ha, + 300 m",
            area_km2=round(m.area / 1e6, 1))


def step_cdl(fz, data, d, man):
    import requests, re
    from pyproj import Transformer
    f, bb = fire_box(fz, data); os.makedirs(os.path.join(d, "cdl"), exist_ok=True)
    t = Transformer.from_crs(f.crs, 5070, always_xy=True); xs, ys = zip(*[t.transform(x, y) for x in (bb[0], bb[2]) for y in (bb[1], bb[3])])
    q = f"https://nassgeodata.gmu.edu/axis2/services/CDLService/GetCDLFile?year={CFG[fz]['cdl']}&bbox={min(xs):.0f},{min(ys):.0f},{max(xs):.0f},{max(ys):.0f}"
    r = requests.get(q, timeout=300); u = re.search(r"<returnURL>([^<]+)</returnURL>", r.text).group(1)
    out = os.path.join(d, "cdl", f"cdl_{CFG[fz]['cdl']}_clip.tif")
    with requests.get(u, stream=True, timeout=600) as g, open(out, "wb") as o:
        g.raise_for_status(); [o.write(b) for b in g.iter_content(1 << 20)]
    man.add(out, source_url=q, fetched_utc=now(), vintage=str(CFG[fz]["cdl"]), licence=LIC["cdl"][0], licence_url=LIC["cdl"][1], method="CropScape GetCDLFile clip over the grid box (EPSG:5070, 30 m)")


S2_BANDS = ["blue", "green", "red", "nir", "swir16", "swir22", "scl"]


def step_s2(fz, data, d, man):
    import requests
    f, bb = fire_box(fz, data); os.makedirs(os.path.join(d, "s2"), exist_ok=True)
    from rasterio.warp import transform_bounds
    ll = transform_bounds(f.crs, "EPSG:4326", *bb)
    for day in CFG[fz]["s2"]:
        r = requests.post("https://earth-search.aws.element84.com/v1/search", json={"collections": ["sentinel-2-l2a"], "bbox": list(ll),
                          "datetime": f"{day}T00:00:00Z/{day}T23:59:59Z", "limit": 50}, timeout=120).json()
        best = {}
        for it in r["features"]:
            tile = it["properties"].get("grid:code", it["id"]); cc = it["properties"].get("eo:cloud_cover", 100)
            if tile not in best or cc < best[tile]["properties"]["eo:cloud_cover"]: best[tile] = it
        for tile, it in sorted(best.items()):
            for band in S2_BANDS:
                url = it["assets"][band]["href"]; out = os.path.join(d, "s2", f"s2l2a_{day}_{tile.replace('MGRS-', '')}_{band}.tif")
                if "s2/" + os.path.basename(out) in man.m["files"] and os.path.exists(out): continue
                clip_remote(url, bb, f.crs, out)
                man.add(out, source_url=url, fetched_utc=now(), vintage=it["properties"]["datetime"], licence=LIC["s2"][0], licence_url=LIC["s2"][1],
                        method=f"window over the grid box, native UTM grid; item {it['id']}, cloud {it['properties'].get('eo:cloud_cover')} %, BOA offset applied: {it['properties'].get('earthsearch:boa_offset_applied')}")


def step_naip(fz, data, d, man):
    import requests, rasterio, geopandas as gpd, shapely
    from rasterio import features
    from rasterio.windows import from_bounds
    f, bb = fire_box(fz, data); os.makedirs(os.path.join(d, "naip"), exist_ok=True)
    mask = gpd.read_file(os.path.join(d, "town_mask.geojson"))
    bx = json.load(open(os.path.join(data, fz, "box.json")))["bbox_with_margin"]      # the fire's towns: perimeter + 10 km, not the whole model box
    near = gpd.GeoSeries([shapely.box(bx["west"], bx["south"], bx["east"], bx["north"])], crs=4326).to_crs(mask.crs)
    mask = gpd.GeoDataFrame(geometry=[mask.geometry[0].intersection(near[0])], crs=mask.crs)
    print(f"  NAIP area: town mask inside box.json bbox_with_margin, {mask.geometry[0].area / 1e6:.0f} km2", flush=True)
    ll = mask.to_crs(4326).total_bounds
    r = requests.post("https://planetarycomputer.microsoft.com/api/stac/v1/search", json={"collections": ["naip"], "bbox": list(ll),
                      "datetime": CFG[fz]["naip"], "limit": 1000}, timeout=120).json()
    m4326 = mask.to_crs(4326).geometry[0]
    items = [i for i in r["features"] if shapely.geometry.shape(i["geometry"]).intersects(m4326)]     # only quads the town mask touches
    tokens = {}

    def sign(u):                                   # one SAS token per storage account/container, renewed every 20 min; waits out 429s
        acct = u.split("//")[1].split(".")[0]; cont = u.split("/")[3]; k = (acct, cont)
        if k not in tokens or time.time() - tokens[k][1] > 1200:
            for _ in range(20):
                r = requests.get(f"https://planetarycomputer.microsoft.com/api/sas/v1/token/{acct}/{cont}", timeout=60)
                if r.status_code == 200: tokens[k] = (r.json()["token"], time.time()); break
                time.sleep(35)
            else:
                raise RuntimeError(f"no SAS token for {acct}/{cont}")
        return u + "?" + tokens[k][0]
    print(f"  NAIP items over the mask box: {len(items)}", flush=True)
    seen = set()
    for k, it in enumerate(sorted(items, key=lambda i: i["properties"]["datetime"], reverse=True)):     # newest first; one per quarter-quad
        qq = it["id"].split("_")[1] + "_" + it["id"].split("_")[2] if it["id"].count("_") >= 3 else it["id"]
        url = it["assets"]["image"]["href"]; name = url.split("/")[-1]; quad = "_".join(name.split("_")[1:4])
        if quad in seen: continue
        out = os.path.join(d, "naip", name)
        if "naip/" + name in man.m["files"]:
            seen.add(quad); continue
        for attempt in range(4):
            try:
                got = read_naip(sign(url), mask)
                break
            except Exception as e:
                print(f"  {name}: read failed ({str(e)[:80]}), retry {attempt + 1} in 60 s", flush=True); tokens.clear(); time.sleep(60)
        else:
            man.skip("naip/" + name, "read failed 4 times (Planetary Computer)"); continue
        if got is None: continue
        a, prof = got
        write_tif(out, a, prof); seen.add(quad)
        man.add(out, source_url=url, fetched_utc=now(), vintage=it["properties"]["datetime"][:10], licence=LIC["naip"][0], licence_url=LIC["naip"][1],
                method="Planetary Computer COG, window over the town mask, cells outside the mask set to 0 (nodata); 4 bands RGBN")


def read_naip(href, mask):
    import rasterio, shapely
    from rasterio import features
    from rasterio.windows import from_bounds
    if True:
        with rasterio.open(href) as s:
            mm = mask.to_crs(s.crs).geometry[0]; ib = shapely.box(*s.bounds)
            if not mm.intersects(ib): return None
            cut = mm.intersection(ib); w = from_bounds(*cut.bounds, transform=s.transform).round_offsets().round_lengths()
            w = w.intersection(rasterio.windows.Window(0, 0, s.width, s.height)); a = s.read(window=w); tr = s.window_transform(w)
            inside = features.geometry_mask([cut], out_shape=a.shape[1:], transform=tr, invert=True); a[:, ~inside] = 0
            prof = s.profile.copy(); prof.update(width=int(w.width), height=int(w.height), transform=tr, nodata=0)
            for kk in ("blockxsize", "blockysize", "tiled", "compress", "interleave", "photometric", "layout"): prof.pop(kk, None)
        return a, prof


DRCOG = ("No licence named; metadata: 'No restrictions apply to these data.' Use: 'None. However, users should be aware that temporal changes may have occurred ...'; "
         "'Acknowledgement of the U.S. Geological Survey would be appreciated for products derived from these data.'")
ROCKY = "https://rockyweb.usgs.gov/vdelivery/Datasets/Staged/Elevation"      # metadata and LAZ tiles; about 75 KB/s and 429s on 12 Dec 2026
EPTS = "https://s3-us-west-2.amazonaws.com/usgs-lidar-public"                 # the same points as USGS's EPT copy on AWS: over 10 times faster


def ept_nodes(base, o, mask):
    """[(key, points)] of the EPT nodes whose footprint touches mask (EPSG:3857). ept.json and the hierarchy files are kept under o."""
    import requests, shapely
    S = requests.Session()

    def get(rel):
        p = os.path.join(o, *rel.split("/")); os.makedirs(os.path.dirname(p), exist_ok=True)
        if not os.path.exists(p): r = S.get(f"{base}/{rel}", timeout=120); r.raise_for_status(); open(p, "wb").write(r.content)
        return json.load(open(p))
    b = get("ept.json")["bounds"]; shapely.prepare(mask); out = []; todo = ["0-0-0-0"]

    def hit(k):
        d, x, y, _ = map(int, k.split("-")); w = (b[3] - b[0]) / 2 ** d
        return mask.intersects(shapely.box(b[0] + x * w, b[1] + y * w, b[0] + (x + 1) * w, b[1] + (y + 1) * w))
    while todo:
        nxt = []
        for k in todo:
            for a, v in get(f"ept-hierarchy/{k}.json").items():
                if v == 0 or not hit(a): continue
                (nxt if v == -1 else out).append(a if v == -1 else (a, v))
        todo = nxt
    return sorted(set(out), key=lambda t: tuple(map(int, t[0].split("-"))))


def step_lidar(fz, data, d, man):
    """Whole EPT nodes that touch the town mask, unchanged, in EPT's own folder layout, two at a time. nodes_<unit>.csv lists points, bytes, sha256."""
    import requests, shutil, threading, geopandas as gpd
    from concurrent.futures import ThreadPoolExecutor
    m = gpd.read_file(os.path.join(d, "town_mask.geojson")).to_crs(3857).geometry[0]; proj, units = CFG[fz]["lidar"]
    N = {u: ept_nodes(f"{EPTS}/{u}", os.path.join(d, "lidar", u), m) for u in units}; tot = sum(v for n in N.values() for _, v in n)
    print(f"  lidar: {sum(map(len, N.values()))} nodes, {tot / 1e9:.2f} G points, about {tot * 10.5 / 1e9:.0f} GB", flush=True)
    if "--list-only" in sys.argv: return
    i = 0; t0 = time.time(); new = 0; n_all = sum(map(len, N.values())); lock = threading.Lock(); loc = threading.local()
    for u in units:
        o = os.path.join(d, "lidar", u, "ept-data"); os.makedirs(o, exist_ok=True); c = os.path.join(d, "lidar", f"nodes_{u}.csv")
        have = {r.split(",")[0]: r for r in open(c).read().split("\n")[1:] if r.count(",") == 3} if os.path.exists(c) else {}
        if not os.path.exists(c): open(c, "w").write("node,points,bytes,sha256\n")

        def one(kv):
            nonlocal i, new
            k, pts = kv; p = os.path.join(o, k + ".laz")
            if not (k in have and os.path.exists(p) and os.path.getsize(p) == int(have[k].split(",")[2])):
                if not hasattr(loc, "s"): loc.s = requests.Session()
                for a in range(8):
                    try:
                        r = loc.s.get(f"{EPTS}/{u}/ept-data/{k}.laz", timeout=120); r.raise_for_status()
                        assert r.content[:4] == b"LASF" and len(r.content) == int(r.headers["Content-Length"]); break
                    except Exception:
                        if a == 7: raise
                        time.sleep(10 * (a + 1))
                open(p, "wb").write(r.content)
                with lock: open(c, "a").write(f"{k},{pts},{len(r.content)},{hashlib.sha256(r.content).hexdigest()}\n"); new += len(r.content)
            with lock:
                i += 1
                if i % 200 == 0:
                    if shutil.disk_usage(o).free < 100e9: raise RuntimeError("under 100 GB free on the disk: stopped")
                    print(f"  {now()[11:]} lidar node [{i}/{n_all}], {new / 1e9:.2f} GB in {(time.time() - t0) / 60:.0f} min", flush=True)
        with ThreadPoolExecutor(2) as ex: list(ex.map(one, N[u]))
        rows = {r.split(",")[0]: r.split(",") for r in open(c).read().split("\n")[1:] if r.count(",") == 3}
        man.add(c, source_url=f"{EPTS}/{u}/ept.json", fetched_utc=now(), vintage={"CO_DRCOG_1_2020": "2020-05-29 to 2020-08-03 (QL1)", "CO_DRCOG_2_2020": "2020-05-26 to 2020-06-12 (QL2)"}[u],
                licence=DRCOG, licence_url=f"{ROCKY}/metadata/CO_DRCOG_2020_B20/{u}/reports/vendor_provided_xml/", credit="U.S. Geological Survey, 3D Elevation Program (CO_DRCOG_2020_B20)",
                nodes=len(rows), points=sum(int(r[1]) for r in rows.values()), nodes_bytes=sum(int(r[2]) for r in rows.values()),
                method="whole EPT nodes (EPSG:3857) that touch the town mask, unchanged, under lidar/<unit>/ept-data; this list holds each node's sha256")


def step_tiger(fz, data, d, man):
    """All roads of the county in the TIGER/Line year before the fire (boundaries and roads as of 1 January of that year). The zip is read in place."""
    import re, zipfile
    import requests
    y, fips = CFG[fz]["tiger"]; n = f"tl_{y}_{fips}_roads.zip"; url = f"https://www2.census.gov/geo/tiger/TIGER{y}/ROADS/{n}"; out = os.path.join(d, "tiger", n); os.makedirs(os.path.dirname(out), exist_ok=True)
    if not os.path.exists(out):
        q = requests.get(url, timeout=300); q.raise_for_status(); open(out + ".part", "wb").write(q.content); os.replace(out + ".part", out)
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None; x = " ".join(z.read(k).decode("utf8", "replace") for k in z.namelist() if k.endswith(".xml"))
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", " ".join(re.findall(r"<(?:useconst|gmd:useLimitation|gmd:otherConstraints)>.*?</(?:useconst|gmd:useLimitation|gmd:otherConstraints)>", x, re.S)))).strip()
    man.add(out, source_url=url, fetched_utc=now(), vintage=f"TIGER/Line {y}, all roads, county {fips}", licence=LIC["tiger"][0], licence_url=LIC["tiger"][1], use_constraints=text[:1500], method="whole county file, unchanged")
    print("  use constraints:", text[:1500], flush=True)


def step_reuse(fz, data, d, man):
    for rel, key, vint in (("buildings_usast/usa_structures.gpkg", "usast", f"FEMA USA Structures, {CFG[fz]['usast']} (per-footprint IMAGE_DATE)"),
                           (CFG[fz]["tcc"][0], "tcc", CFG[fz]["tcc"][1]), ("nhd/nhd_flowline.geojson", "nhd", "on disk since 8 Dec 2026"),
                           (CFG[fz]["fbfm"][0], "landfire", CFG[fz]["fbfm"][1]), ("landfire/LF2016_EVT.tif", "landfire", "LF2016 Remap")):
        p = os.path.join(data, fz, rel)
        if not os.path.exists(p): man.skip(rel, "not on disk"); continue
        man.m["files"]["../" + rel] = dict(reused=True, source_url="already on disk (see FireSim scripts that fetched it)", vintage=vint, licence=LIC[key][0],
                                            licence_url=LIC[key][1], bytes=os.path.getsize(p), sha256=sha(p), recorded_utc=now())
        man.save(); print("  reused", rel, flush=True)


def main():
    a = sys.argv[1:]; data, fz, step = a[0], a[1], a[2]
    d = os.path.join(data, fz, "wui"); os.makedirs(d, exist_ok=True); man = Man(d); man.m["fire"] = fz
    for k, v in CFG[fz]["skip"].items(): man.skip(k, v)
    man.skip("OSM / Overture / Microsoft footprints", "ODbL: kept out of the public-domain core (WUI_FUEL_MAP 3.3)")
    steps = ["mask0", "nlcd", "mask", "cdl", "s2", "naip", "reuse"] + [k for k in ("tiger", "lidar") if k in CFG[fz]] if step == "all" else [step]
    for i, s in enumerate(steps, 1):
        t0 = time.time(); print(f"{now()} job {i} of {len(steps)}: {s}", flush=True)
        globals()[f"step_{s}"](fz, data, d, man)
        print(f"{now()} job {i} done in {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
