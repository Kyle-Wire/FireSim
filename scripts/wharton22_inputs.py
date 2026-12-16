"""EXP-2026-020: build the Wharton State Forest 2022 input folder for scripts/run_fire.py on THE-COW. Written fresh, 16 Dec 2026.

    python scripts/wharton22_inputs.py <data_root>            # data_root = $SPARC_DATA/archive/sources (rule 5)

Writes <data_root>/firesim.fire-inputs.wharton.2022/ with:
  landfire/   LF 2020 (LF 2.2.0, disturbance through 2020, before the 19 Jun 2022 fire) FBFM40, CC, CH, CBH, CBD from the
              ScienceBase national zips, streamed and clipped (the zip never touches disk; the national .tif member is
              written to a temporary file, clipped and deleted), and LF 2020 Elev from lfps. US government work.
  weather/    IEM ASOS hourly, the 4 nearest NJ ASOS stations within 50 km of the scar centre that return rows. Public domain.
  buildings/  Microsoft US Building Footprints v2 centroids (ODbL); not scored.
  MANIFEST.jsonl
and fires/pinelands/wharton_2022.json. HRRR is fetched after this by scripts/fetch_hrrr.py.
Box: the EXP-019 Sentinel-2 scar (results/pinelands/wharton22_scar_20m.npz) plus 8 km. Ignition fixed in EXP-020 3.
"""
import csv, json, math, sys, tempfile, time
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pine_inputs as P                                              # noqa: E402

ROOT = P.ROOT
FOLDER = "firesim.fire-inputs.wharton.2022"
SB = {"fbfm40": ("6a1602c7b66b013d45990b82", "LF2020_FBFM40_CONUS_20260522.zip"),
      "cc": ("6a15f914b66b01e66c9c2f39", "LF2020_CC_CONUS_20260522.zip"),
      "ch": ("6a16003fb66b013d45990b4b", "LF2020_CH_CONUS_20260522.zip"),
      "cbh": ("6a15f8e4b66b01e66c9c2ef7", "LF2020_CBH_CONUS_20260522.zip"),
      "cbd": ("6a15f874b66b01e66c9c2e6e", "LF2020_CBD_CONUS_20260522.zip")}
WINDOW = ((2022, 6, 19), (2022, 6, 22))
IGN_TIME = "2022-06-19T17:34:00Z"
IGN_PASS = "2022-06-19T17:35"


def stream_tif(url, tmpdir):
    src = Path("/mnt/c/Users/kylew/Desktop/FireSim/data/_scripts/fetch_landfire_sb.py")
    # the streaming unzip is reused verbatim from FireSim's own fetcher; its module imports a sibling `common`,
    # so load only the two pieces needed
    code = src.read_text()
    ns = {}
    start = code.index("class Stream"); end = code.index("def main(")
    exec("import zlib, struct\nfrom pathlib import Path\nimport requests\n" + code[start:end], ns)
    for i in range(5):                       # ScienceBase gives a transient 502 now and then (seen 16 Dec)
        try:
            return ns["stream_tif"](url, tmpdir)
        except Exception as e:               # noqa: BLE001
            print("  stream retry", i, e, flush=True); time.sleep(30 * (i + 1))
            for t in tmpdir.glob("*"):
                t.unlink()
    raise RuntimeError("ScienceBase stream failed 5 times: " + url)


def landfire(out, bb):
    import rasterio
    from rasterio.warp import transform_bounds
    from rasterio.windows import Window, from_bounds
    d = out / "landfire"; d.mkdir(exist_ok=True); files = {}
    tmp = Path(tempfile.mkdtemp(prefix="lf2020_", dir=str(Path.home() / "sparc-data" / "scratch")))
    for L, (iid, zname) in SB.items():
        dst = d / f"LF2020_{L.upper()}.tif"; files[L] = f"landfire/{dst.name}"
        if dst.exists():
            print("  have", dst.name); continue
        url = f"https://www.sciencebase.gov/catalog/file/get/{iid}?name={zname}"
        t0 = time.time(); tifs = stream_tif(url, tmp)
        print(" ", L, f"streamed in {time.time() - t0:.0f} s", [t.name for t in tifs], flush=True)
        sp = [t for t in tifs if f"_{L}_" in t.name.lower() or t.name.lower().endswith(f"{L}_conus.tif") or L in t.name.lower()][0]
        with rasterio.open(sp) as src:
            b = transform_bounds("EPSG:4326", src.crs, *bb, densify_pts=51)
            w = from_bounds(*b, transform=src.transform)
            c0, r0 = math.floor(w.col_off), math.floor(w.row_off)
            win = Window(c0, r0, math.ceil(w.col_off + w.width) - c0, math.ceil(w.row_off + w.height) - r0)
            a = src.read(1, window=win)
            prof = dict(driver="GTiff", width=a.shape[1], height=a.shape[0], count=1, dtype=a.dtype.name, crs=src.crs,
                        transform=src.window_transform(win), nodata=src.nodata, compress="DEFLATE", predictor=2,
                        tiled=True, blockxsize=256, blockysize=256)
        with rasterio.open(dst, "w", **prof) as o:
            o.write(a, 1); o.update_tags(source=url, member=sp.name)
        for t in tifs:
            t.unlink()
        v = a != prof["nodata"] if prof["nodata"] is not None else np.ones_like(a, bool)
        P.log(out, dst, url, "USGS public domain (LANDFIRE, no licence named: N17)",
              f"LF 2020 {L} member {sp.name} clipped; {a.shape[1]}x{a.shape[0]} @ 30 m; valid {v.mean():.3f}; range {a[v].min()}..{a[v].max()}")
        print("  ", dst.name, a.shape, f"valid {v.mean():.3f}", flush=True)
    tmp.rmdir()
    # elevation from lfps, same grid method as Jones Road
    P.LAYERS = {"elev": "Landfire_Topo/LF2020_Elev_CONUS"}
    files.update(P.landfire(out, bb))
    return files


def stations(lat0, lon0):
    net = P.get("https://mesonet.agron.iastate.edu/geojson/network/NJ_ASOS.geojson")
    out = []
    for f in net["features"]:
        lo, la = f["geometry"]["coordinates"][:2]
        dkm = 6371 * math.acos(min(1, math.sin(math.radians(la)) * math.sin(math.radians(lat0)) +
                                   math.cos(math.radians(la)) * math.cos(math.radians(lat0)) * math.cos(math.radians(lo - lon0))))
        if dkm <= 50:
            out.append((dkm, f["properties"]["sid"]))
    return [s for _, s in sorted(out)]


def asos(out, cands):
    d = out / "weather"; d.mkdir(exist_ok=True); st = []
    (y1, m1, d1), (y2, m2, d2) = WINDOW
    url = "https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py"
    for sid in cands:
        if len(st) == 4:
            break
        dst = d / f"asos_{sid}_main.csv"
        if not dst.exists():
            p = dict(station=sid, data="all", year1=y1, month1=m1, day1=d1, hour1=0, year2=y2, month2=m2, day2=d2, hour2=0,
                     tz="Etc/UTC", format="onlycomma", latlon="yes", elev="yes", missing="M", trace="T", direct="no", report_type=["3", "4"])
            b = P.get(url, p, raw=True); time.sleep(2)
            if b.count(b"\n") < 20:
                print("  skip", sid, "(no rows)"); continue
            dst.write_bytes(b); P.log(out, dst, url + f"?station={sid}", "IEM / NWS ASOS, public domain")
        rows = list(csv.DictReader(open(dst)))
        st.append(dict(id="K" + sid if len(sid) == 3 else sid, kind="asos", lat=float(rows[0]["lat"]), lon=float(rows[0]["lon"]),
                       file=f"weather/asos_{sid}_main.csv"))
        print(" ", sid, len(rows), "rows", flush=True)
    assert len(st) == 4, st
    return st


def main(data_root):
    from pyproj import Transformer
    out = Path(data_root).expanduser() / FOLDER; out.mkdir(parents=True, exist_ok=True)
    z = np.load(ROOT / "results" / "pinelands" / "wharton22_scar_20m.npz"); s = z["scar"] > 0; T = z["transform"]
    r, c = np.nonzero(s)
    x0, x1 = T[2] + c.min() * T[0] - P.MARGIN_M, T[2] + (c.max() + 1) * T[0] + P.MARGIN_M
    y1, y0 = T[5] + r.min() * T[4] + P.MARGIN_M, T[5] + (r.max() + 1) * T[4] - P.MARGIN_M
    tr = Transformer.from_crs(32618, 4326, always_xy=True)
    lo, la = tr.transform([x0, x1, x0, x1], [y0, y0, y1, y1])
    bb = [round(min(lo), 4), round(min(la), 4), round(max(lo), 4), round(max(la), 4)]
    clo, cla = tr.transform(T[2] + c.mean() * T[0], T[5] + r.mean() * T[4])
    print("box", bb, "centre", round(cla, 4), round(clo, 4), flush=True)
    lf = landfire(out, bb)
    st = asos(out, stations(cla, clo))
    bfile = P.buildings(out, bb)
    det = [q for q in csv.DictReader(open(ROOT / "results" / "pinelands" / "wharton22_viirs.csv")) if q["time"].startswith(IGN_PASS)]
    cfg = {
        "name": "Wharton State Forest 2022 (Mullica River)", "role": "DEV (Pinelands pool P06)", "folder": FOLDER, "region_id": "burlington-nj",
        "ignition_utc": IGN_TIME,
        "ignition_source": "EXP-2026-020 3.: first VIIRS or GOES fire pixel on the scar (VIIRS 17:35Z 19 Jun 2022) minus 1 min; GOES-16 first sees it at 19:56Z",
        "ignition": {"lat": round(float(np.mean([float(q["lat"]) for q in det])), 5), "lon": round(float(np.mean([float(q["lon"]) for q in det])), 5),
                     "radius_m": 150.0, "source": f"centroid of the {len(det)} VIIRS detections at {IGN_PASS}Z (results/pinelands/wharton22_viirs.csv)"},
        "hours": 40, "box": bb, "box_note": "Sentinel-2 dNBR scar (EXP-019) bounding box plus 8 km",
        "landfire": {**lf, "units": {"cc": 0.01, "ch": 0.1, "cbh": 0.1, "cbd": 0.01},
                     "units_source": "LANDFIRE LF 2020 encodings, as LF 2024: CC %, CH m x 10, CBH m x 10, CBD kg/m3 x 100 (FireSim data/marshall_2021)"},
        "live_moisture": [0.90, 1.20],
        "live_moisture_note": "Scott and Burgan 2005 (RMRS-GTR-153) live scenario L3 (herbaceous 90 %, woody 120 %): an assumption for a leafed-out June, not a measurement. Fixed before any run (EXP-2026-020 3.).",
        "stations": st,
        "buildings": {"file": bfile, "layer": "buildings", "area_m2": 150.0, "note": "Microsoft US Building Footprints v2 centroids (ODbL); not scored"},
        "perimeters": [], "perimeters_note": "scored on the EXP-019 VIIRS-pass outlines by scripts/pine_m5_score.py --fire wharton22",
    }
    p = ROOT / "fires" / "pinelands" / "wharton_2022.json"
    p.write_text(json.dumps(cfg, indent=1) + "\n")
    print("config", p, flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
