"""PROTOCOL-FIRE A54 read 3b: yard trees from USFS Tree Canopy Cover (Science version) around each house (DEV fires).

python scripts/a54_tcc.py <data_root> <runs_root> [fire ...] [--clip-only]

Source: USDA Forest Service, USFS Percent Tree Canopy (Science Version) CONUS v2025-6 (2026), 30 m, public domain,
https://data.fs.usda.gov/geodata/rastergateway/treecanopycover/ ; the year before each fire's ignition year. Read by
window straight from the published zip (stored, tiled GeoTIFF; GDAL /vsizip/vsicurl/), so only each fire box is
fetched (downloaded with the owner's yes, 8 Dec 2026). Warped (nearest) onto the fire's 30 m LANDFIRE grid and kept as
<data_root>/<folder>/tcc/science_tcc_<year>_clip.tif (north-first, the grid's CRS); 255 = no value.
House readings on the A50 house tables (runs/a50_houses: A46 height tables + cc15), footprint as a disc of the outline's
area (A50), FBFM 91 cells only, 10 m sub-cells on the 30 m TCC grid:
- tcc15: mean TCC (%) over town sub-cells 0-15 m from the footprint edge; tcc30: 15-30 m from the edge;
- tcc100: mean TCC over town cells whose centre is 30-100 m from the house (A46 canopy_ring's annulus);
- a ring with no town cell or no TCC value takes the fire's median of that reading and tcc_none = 1 (a label).
Written to runs/a54_houses/<fire>.npz. No address field is read.
"""
import json, os, sys
import numpy as np

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
from firesim.real import Fire  # noqa: E402
from a43_terms_tables import coords, BLIND  # noqa: E402
from a46_tables import ORDER, outlines  # noqa: E402

URL = "https://data.fs.usda.gov/geodata/rastergateway/treecanopycover/docs/v2025-6/science_tcc_conus_{y}_v2025-6_wgs84.zip"
TIF = "science_tcc_conus_wgs84_v2025-6_{y}0101_{y}1231.tif"


def clip(fz, data):
    import rasterio
    from rasterio.vrt import WarpedVRT
    from rasterio.enums import Resampling
    from rasterio.transform import from_origin
    fire = Fire(os.path.join(REPO, "fires", "blind" if fz in BLIND else "", f"{fz}.json"), data, 10.0)
    y = fire.t0.year - 1
    out = os.path.join(data, fire.cfg["folder"], "tcc", f"science_tcc_{y}_clip.tif")
    if not os.path.exists(out):
        os.makedirs(os.path.dirname(out), exist_ok=True)
        src = f"/vsizip/vsicurl/{URL.format(y=y)}/{TIF.format(y=y)}"
        tf = from_origin(fire.left, fire.top, fire.res, fire.res)
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="5", GDAL_HTTP_RETRY_DELAY="5", CPL_VSIL_CURL_CHUNK_SIZE="1048576"):
            with rasterio.open(src) as r, WarpedVRT(r, crs=fire.crs, transform=tf, width=fire.nx30, height=fire.ny30, resampling=Resampling.nearest, nodata=255) as v:
                a = v.read(1)
        with rasterio.open(out, "w", driver="GTiff", width=fire.nx30, height=fire.ny30, count=1, dtype="uint8", crs=fire.crs, transform=tf,
                           nodata=255, compress="deflate", tiled=True) as w:
            w.write(a, 1)
    with rasterio.open(out) as r:
        a = r.read(1).astype(np.float64)
    a[a > 100] = np.nan
    return fire, y, out, a[::-1]                                                   # row 0 = south, as Fire


def houses(fz, data, runs):
    from scipy.spatial import cKDTree
    from scipy.ndimage import convolve
    fire, year, path, T = clip(fz, data)
    hx, hy, lab = coords(fz, data, runs, fire)
    z = np.load(os.path.join(runs, "a50_houses", f"{fz}.npz"), allow_pickle=False)
    assert len(z["y"]) == len(hx) and np.array_equal(z["y"].astype(float), np.asarray(lab, float)), fz
    ox, oy, oa, _ = outlines(fz, runs, fire); dh, jh = cKDTree(np.c_[ox, oy]).query(np.c_[hx, hy])
    area = np.where(dh <= 15.0, oa[jh], float(np.median(oa))); rad = np.sqrt(area / np.pi)
    town = (fire.fuel == 91) & np.isfinite(T); Tz = np.where(town, T, 0.0)
    sub = (np.arange(-12, 13) + 0.5) * fire.cell; DX, DY = np.meshgrid(sub, sub); D = np.hypot(DX, DY).ravel(); DX = DX.ravel(); DY = DY.ravel()
    t15 = np.full(len(hx), np.nan); t30 = np.full(len(hx), np.nan)
    for i in range(len(hx)):
        rr = np.clip(((hy[i] + DY + 0.5 * fire.cell) // fire.res).astype(int), 0, fire.ny30 - 1)
        cc = np.clip(((hx[i] + DX + 0.5 * fire.cell) // fire.res).astype(int), 0, fire.nx30 - 1)
        tw = town[rr, cc]; tv = Tz[rr, cc]
        for lo_, hi_, o in ((rad[i], rad[i] + 15.0, t15), (rad[i] + 15.0, rad[i] + 30.0, t30)):
            m = (D > lo_) & (D <= hi_) & tw
            if m.any():
                o[i] = tv[m].mean()
    k = int(np.ceil(100.0 / fire.res)); yy, xx = np.mgrid[-k:k + 1, -k:k + 1] * fire.res
    ker = ((np.hypot(yy, xx) >= 30.0) & (np.hypot(yy, xx) <= 100.0)).astype(float)
    num = convolve(Tz, ker, mode="constant"); den = convolve(town.astype(float), ker, mode="constant")
    r = np.clip(((hy + 0.5 * fire.cell) // fire.res).astype(int), 0, fire.ny30 - 1); c = np.clip(((hx + 0.5 * fire.cell) // fire.res).astype(int), 0, fire.nx30 - 1)
    t100 = np.where(den[r, c] > 0, num[r, c] / np.maximum(den[r, c], 1), np.nan)
    none = ~np.isfinite(t15) | ~np.isfinite(t30) | ~np.isfinite(t100)
    v = {}
    for name, a in (("tcc15", t15), ("tcc30", t30), ("tcc100", t100)):
        v[name] = np.where(np.isfinite(a), a, np.nanmedian(a) if np.isfinite(a).any() else 0.0) / 100.0
    v["tcc_none"] = none.astype(float)
    cols = {kk: z[kk] for kk in z.files}; cols.update(v)
    meta = json.loads(str(z["meta"]))
    meta["a54"] = dict(source=f"USFS Science TCC v2025-6, {year}", clip=os.path.relpath(path, data), means={kk: float(np.mean(vv)) for kk, vv in v.items()},
                       town_share_of_box=float(town.mean()), corr_tcc15_cc15=float(np.corrcoef(v["tcc15"], z["cc15"])[0, 1]))
    cols["meta"] = json.dumps(meta)
    os.makedirs(os.path.join(runs, "a54_houses"), exist_ok=True)
    np.savez_compressed(os.path.join(runs, "a54_houses", f"{fz}.npz"), **cols)
    return meta["a54"]


if __name__ == "__main__":
    data, runs = sys.argv[1:3]; only = [a for a in sys.argv[3:] if not a.startswith("--")]
    for fz in (only or ORDER):
        if "--clip-only" in sys.argv:
            f, y, p, T = clip(fz, data); print(fz, y, p, "valid", float(np.isfinite(T).mean()), "median", float(np.nanmedian(T)), flush=True)
        else:
            print(fz, json.dumps(houses(fz, data, runs)), flush=True)
