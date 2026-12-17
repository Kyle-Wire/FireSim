# COPY of data/_scripts/fetch_landfire_sb.py for the 16 Dec 2026 Almeda/Marshall rebuild; changes marked "rebuild 16 Dec".
"""LANDFIRE 2020 (LF 2.2.0) fuels for marshall_2021. LF 2020 is archived: served only as
national zips on USGS ScienceBase (no range requests). Each zip is streamed once and
unzipped on the fly; only the .tif member is written to a temporary file, which is
clipped to the box and deleted. The zip itself never touches disk."""
import sys, zlib, struct, time, math
from pathlib import Path
sys.path.insert(0, "C:/Users/kylew/Desktop/FireSim/data/_scripts")
from common import bbox, fire_dir, record, DATA
import requests, rasterio, numpy as np
from rasterio.windows import from_bounds, Window
from rasterio.warp import transform_bounds

LIC = "USGS-PD"
ITEMS = {  # layer -> (ScienceBase item id, zip file name)
    "FBFM40": ("6a1602c7b66b013d45990b82", "LF2020_FBFM40_CONUS_20260522.zip"),
    "CC": ("6a15f914b66b01e66c9c2f39", "LF2020_CC_CONUS_20260522.zip"),
    "CH": ("6a16003fb66b013d45990b4b", "LF2020_CH_CONUS_20260522.zip"),
    "CBH": ("6a15f8e4b66b01e66c9c2ef7", "LF2020_CBH_CONUS_20260522.zip"),
    "CBD": ("6a15f874b66b01e66c9c2e6e", "LF2020_CBD_CONUS_20260522.zip"),
}
TMP = DATA / "_tmp_lf2020"


class Stream:
    def __init__(self, it):
        self.it, self.buf = it, b""

    def need(self, n):
        while len(self.buf) < n:
            c = next(self.it, None)
            if c is None: break
            self.buf += c
        return len(self.buf) >= n

    def take(self, n):
        self.need(n); b, self.buf = self.buf[:n], self.buf[n:]; return b


def stream_tif(url, tmpdir):
    """Walk the zip's local headers in a single pass; write .tif members; return their paths."""
    got = []
    with requests.get(url, stream=True, timeout=600) as r:
        r.raise_for_status()
        s = Stream(r.iter_content(1 << 22))
        while s.need(4) and s.buf[:4] == b"PK\x03\x04":
            h = s.take(30)
            ver, flag, meth, _t, _d, crc, csz, usz, nl, xl = struct.unpack("<HHHHHIIIHH", h[4:30])
            name = s.take(nl).decode("utf8", "replace"); s.take(xl)
            want = name.lower().endswith(".tif")
            fo = open(tmpdir / Path(name).name, "wb") if want else None
            n, c = 0, 0
            if meth == 8:
                d = zlib.decompressobj(-15)
                while not d.eof:
                    if not s.buf and not s.need(1): raise RuntimeError("truncated")
                    out = d.decompress(s.buf); s.buf = d.unused_data
                    n += len(out); c = zlib.crc32(out, c)
                    if fo: fo.write(out)
            elif meth == 0 and not (flag & 8):
                left = csz
                while left:
                    s.need(min(left, 1 << 22)); b = s.take(min(left, len(s.buf)))
                    left -= len(b); n += len(b); c = zlib.crc32(b, c)
                    if fo: fo.write(b)
            else:
                raise RuntimeError(f"cannot stream {name}: method {meth} flag {flag}")
            if flag & 8:  # data descriptor: optional signature, crc, sizes (4 or 8 bytes)
                s.need(24)
                off = 4 if s.buf[:4] == b"PK\x07\x08" else 0
                dcrc = struct.unpack("<I", s.buf[off:off + 4])[0]
                usz32 = struct.unpack("<I", s.buf[off + 8:off + 12])[0]
                z64 = usz32 != (n & 0xFFFFFFFF) or (n > 0xFFFFFFFF)
                s.take(off + (20 if z64 else 12))
                crc = dcrc
            if fo:
                fo.close()
                assert c == crc, (name, c, crc)
                got.append(tmpdir / Path(name).name)
                print("    member", name, n, "bytes, CRC ok")
    return got


def main(slug="marshall_2021"):
    TMP.mkdir(exist_ok=True)
    d = fire_dir(slug) / "landfire"; d.mkdir(exist_ok=True)
    for L, (iid, zname) in ITEMS.items():
        out = d / f"LF2020_{L}.tif"
        if out.exists():
            print("have", out.name); continue
        # rebuild 16 Dec: the old file/get?name= URL now returns 404; the item JSON gives the file's downloadUri
        url = next(f["downloadUri"] for f in requests.get(f"https://www.sciencebase.gov/catalog/item/{iid}?format=json", timeout=120).json()["files"] if f["name"] == zname)
        t0 = time.time()
        tifs = stream_tif(url, TMP)
        print(L, f"streamed in {time.time()-t0:.0f} s", [t.name for t in tifs])
        src_path = [t for t in tifs if t.name.lower().endswith(f"_{L.lower()}_conus.tif") or L.lower() in t.name.lower()][0]
        with rasterio.open(src_path) as src:
            b = transform_bounds("EPSG:4326", src.crs, *bbox(slug), densify_pts=51)
            w = from_bounds(*b, transform=src.transform)
            c0, r0 = math.floor(w.col_off), math.floor(w.row_off)
            c1, r1 = math.ceil(w.col_off + w.width), math.ceil(w.row_off + w.height)
            win = Window(c0, r0, c1 - c0, r1 - r0)
            a = src.read(1, window=win); tr = src.window_transform(win)
            prof = dict(driver="GTiff", width=a.shape[1], height=a.shape[0], count=1, dtype=a.dtype.name,
                        crs=src.crs, transform=tr, nodata=src.nodata, compress="DEFLATE", predictor=2,
                        tiled=True, blockxsize=256, blockysize=256)
            crs_s = src.crs.to_string()
        with rasterio.open(out, "w", **prof) as dst:
            dst.write(a, 1); dst.update_tags(source=url, member=src_path.name)
        for t in tifs: t.unlink()
        v = a[a != prof["nodata"]] if prof["nodata"] is not None else a
        note = (f"LANDFIRE 2020 (LF 2.2.0) {L} CONUS, ScienceBase item {iid}, zip streamed and unzipped in memory, "
                f"member {src_path.name} clipped then deleted; CRS {crs_s[:40]}; {a.shape[1]}x{a.shape[0]} px @ 30 m; "
                f"valid {v.size / a.size:.3f}; range {v.min()}..{v.max()}")
        record("landfire", out, url, LIC, note)
        print(" ", note)


if __name__ == "__main__":
    main()
