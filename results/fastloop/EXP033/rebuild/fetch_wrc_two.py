# COPY of data/_scripts/fetch_wrc.py for the 16 Dec 2026 Almeda/Marshall rebuild; changes marked "rebuild 16 Dec".
"""USFS Wildfire Risk to Communities 2nd ed. (RDS-2020-0016-2): BP, CFL, RPS clipped
to each fire box.

The archive offers only per-state zips (CA 11 GB, TX 19 GB). No national download:
each needed member (e.g. CA/BP_CA.tif) is streamed out of the remote zip with one HTTP
range request, inflated to a temporary file, CRC-checked, clipped, and deleted. The
IIPP ImageServers carry integer-reclassed versions, so they are not used.
"""
import sys, zlib, struct, json, time, os, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import sys as _s; _s.path.insert(0, "C:/Users/kylew/Desktop/FireSim/data/_scripts")
from common import FIRES, bbox, fire_dir, record, DATA
from httpzip import HTTPRangeFile
import zipfile, requests
import numpy as np
import rasterio
import rasterio.transform
from rasterio.windows import from_bounds, Window
from rasterio.warp import transform_bounds
from rasterio.merge import merge

LIC = "USFS-RDS-CC-BY"
BOX = "https://usfs-public.box.com/shared/static/"
ZIPS = {  # state code -> (catalog file name, Box link id)
    "CA": ("RDS-2020-0016-2_California.zip", "et4mghz8sq0kxsk2ag6fpey5uec4f8fn"),
    "OR": ("RDS-2020-0016-2_Oregon.zip", "bqotzr1k53et252mf6k82gwz1904kbhl"),
    "CO": ("RDS-2020-0016-2_Colorado.zip", "g3lr7dgb6jivvk2267ure83dgjmd0kha"),
    "TN": ("RDS-2020-0016-2_Tennessee.zip", "ods2qiz9ab8tqeh1matb58aqpeelan9m"),
    "NC": ("RDS-2020-0016-2_NorthCarolina.zip", "d80581t1zjol4a1nu3ndq51tg6s0xtwg"),
    "TX": ("RDS-2020-0016-2_Texas.zip", "8qztn7vbnyguzgtnmbsf367uzc6at4jn"),
    "OK": ("RDS-2020-0016-2_Oklahoma.zip", "c9skxlqnejzc671m1fk33816puk3up64"),
    "HI": ("RDS-2020-0016-2_Hawaii.zip", "fyv3pecykr26juimm2h1th4own1ehdj7"),
}
STATES = {
    "camp_2018": ["CA"], "tubbs_2017": ["CA"], "eaton_2025": ["CA"], "palisades_2025": ["CA"],
    "almeda_2020": ["OR"], "marshall_2021": ["CO"], "east_troublesome_2020": ["CO"],
    "chimney_tops_2_2016": ["TN", "NC"], "smokehouse_creek_2024": ["TX", "OK"],
    "lahaina_2023": ["HI"],
}
STATES = {k: v for k, v in STATES.items() if k in ("almeda_2020", "marshall_2021")}  # rebuild 16 Dec: these two fires only
LAYERS = ["BP", "CFL", "RPS"]
ONLY = sys.argv[1:]
TMP = DATA / "_tmp_wrc"
CATALOG = "https://www.fs.usda.gov/rds/archive/catalog/RDS-2020-0016-2"


def stream_member(url, info, out):
    f = HTTPRangeFile(url)
    f.seek(info.header_offset)
    h = f.read(30)
    sig, *_r = struct.unpack("<IHHHHHIIIHH", h)
    assert sig == 0x04034B50
    nlen, xlen = struct.unpack("<HH", h[26:30])
    start = info.header_offset + 30 + nlen + xlen
    end = start + info.compress_size - 1
    d = zlib.decompressobj(-15)
    crc, n = 0, 0
    t0 = time.time()
    with requests.get(f.url, headers={"Range": f"bytes={start}-{end}"}, stream=True, timeout=600) as r, open(out, "wb") as fo:
        assert r.status_code == 206, r.status_code
        for chunk in r.iter_content(1 << 22):
            b = d.decompress(chunk)
            crc = zlib.crc32(b, crc); n += len(b); fo.write(b)
        b = d.flush(); crc = zlib.crc32(b, crc); n += len(b); fo.write(b)
    assert n == info.file_size and crc == info.CRC, ("bad member", n, info.file_size, crc, info.CRC)
    print(f"    streamed {info.filename} {info.compress_size/1e6:.0f} MB in {time.time()-t0:.0f} s")


def clip(src_path, slug):
    with rasterio.open(src_path) as src:
        b = transform_bounds("EPSG:4326", src.crs, *bbox(slug), densify_pts=51)
        w = from_bounds(*b, transform=src.transform)
        c0, r0 = math.floor(w.col_off), math.floor(w.row_off)
        c1, r1 = math.ceil(w.col_off + w.width), math.ceil(w.row_off + w.height)
        c0, r0, c1, r1 = max(c0, 0), max(r0, 0), min(c1, src.width), min(r1, src.height)
        win = Window(c0, r0, c1 - c0, r1 - r0)
        a = src.read(1, window=win)
        return a, src.window_transform(win), src.crs, src.nodata, src.dtypes[0]


def write(out, a, tr, crs, nodata, dtype, tags):
    prof = dict(driver="GTiff", width=a.shape[1], height=a.shape[0], count=1, dtype=dtype, crs=crs,
                transform=tr, nodata=nodata, compress="DEFLATE", tiled=True, blockxsize=256, blockysize=256,
                predictor=3 if dtype.startswith("float") else 2)
    with rasterio.open(out, "w", **prof) as dst:
        dst.write(a, 1); dst.update_tags(**tags)


def main():
    TMP.mkdir(exist_ok=True)
    need = {}  # (state, layer) -> slugs
    for slug, sts in STATES.items():
        if ONLY and not set(sts) & set(ONLY): continue
        for st in sts:
            for L in LAYERS:
                need.setdefault((st, L), []).append(slug)
    parts = {}  # (slug, layer) -> list of part files
    order = [x for x in ["HI", "TN", "NC", "OK", "OR", "CO", "CA", "TX"] if not ONLY or x in ONLY]
    for st in order:
        zname, lid = ZIPS[st]
        url = BOX + lid + ".zip"
        z = zipfile.ZipFile(HTTPRangeFile(url))
        for L in LAYERS:
            slugs = need[(st, L)]
            outs = {s: fire_dir(s) / "wrc" / f"_part_{L}_{st}.tif" for s in slugs}
            for s in slugs: (fire_dir(s) / "wrc").mkdir(exist_ok=True)
            final_done = all((fire_dir(s) / "wrc" / f"{L}.tif").exists() for s in slugs)
            if final_done or all(o.exists() for o in outs.values()):
                for s in slugs: parts.setdefault((s, L), []).append(outs[s])
                continue
            info = [i for i in z.infolist() if i.filename.endswith(f"/{L}_{st}.tif")][0]
            tmp = TMP / Path(info.filename).name
            print(st, L, "->", slugs)
            stream_member(url, info, tmp)
            for s in slugs:
                a, tr, crs, nd, dt = clip(tmp, s)
                write(outs[s], a, tr, crs, nd, dt, {"zip": zname, "member": info.filename})
                parts.setdefault((s, L), []).append(outs[s])
            tmp.unlink()
    for (s, L), plist in parts.items():
        out = fire_dir(s) / "wrc" / f"{L}.tif"
        if out.exists():
            continue
        zips = [ZIPS[p.stem.split("_")[-1]][0] for p in plist]
        if len(plist) == 1:
            plist[0].rename(out)
        else:
            srcs = [rasterio.open(p) for p in plist]
            res = srcs[0].res[0]
            crs, nd, dt = srcs[0].crs, srcs[0].nodata, srcs[0].dtypes[0]
            L_ = min(x.bounds.left for x in srcs); T_ = max(x.bounds.top for x in srcs)
            R_ = max(x.bounds.right for x in srcs); B_ = min(x.bounds.bottom for x in srcs)
            W_, H_ = int(round((R_ - L_) / res)), int(round((T_ - B_) / res))
            a = np.full((H_, W_), nd, dtype=dt)
            for x in srcs:
                assert x.crs == crs and x.res[0] == res
                c0 = int(round((x.bounds.left - L_) / res)); r0 = int(round((T_ - x.bounds.top) / res))
                b_ = x.read(1)
                ok = np.isfinite(b_) & (b_ > -1e30)
                sub = a[r0:r0 + x.height, c0:c0 + x.width]
                empty = ~(np.isfinite(sub) & (sub > -1e30))
                take = ok & (empty | (b_ > sub))
                sub[take] = b_[take]
                x.close()
            tr = rasterio.transform.from_origin(L_, T_, res, res)
            write(out, a, tr, crs, nd, dt, {"zips": ",".join(zips)})
            with rasterio.open(out) as chk:
                v = chk.read(1); assert (v[v > -1e30] > 0).any(), "merged raster has no positive values"
            for p in plist: p.unlink()
        with rasterio.open(out) as ds:
            a = ds.read(1, masked=True)
            note = (f"RDS-2020-0016-2 {L} from {'+'.join(zips)} (member streamed by HTTP range, CRC checked, clipped, temp deleted); "
                    f"CRS {ds.crs.to_string()[:40]}; {ds.width}x{ds.height} px @ {ds.res[0]} m; dtype {ds.dtypes[0]}; "
                    f"valid {1 - a.mask.mean() if a.mask.any() else 1.0:.3f}; range {a.min()}..{a.max()}")
        src_url = "; ".join(BOX + v[1] + ".zip" for z_ in zips for v in ZIPS.values() if v[0] == z_)
        record("wrc", out, f"{CATALOG} -> {src_url}", LIC, note)
        print(" ", s, L, note)


if __name__ == "__main__":
    main()
