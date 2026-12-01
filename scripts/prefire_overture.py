"""PROTOCOL-FIRE A40: Overture buildings from the latest release before a fire's ignition, for the fire's box.

python scripts/prefire_overture.py <data_root> <release> <fire> [<fire> ...]      (Windows Python: needs pyarrow)

Overture keeps only about two months of releases on its own buckets, so older releases are read from the Fused mirror
on Source Cooperative (s3://fused/overture/<release with dashes>/ at data.source.coop, anonymous), which carries the
Overture GeoParquet files re-partitioned by place, with a `_metadata` file giving each row group's bbox statistics.
Selection: features whose bbox intersects the extent of the fire's existing Overture file (the A37 rule: fire box +
10 km), so the pre-fire set covers the same ground. Written: <data_root>/<folder>/buildings_prefire/
overture_buildings_<release>.parquet (id, geometry WKB, bbox, version, sources) and RELEASE.md (source, counts,
source datasets, licences, update_time range). Every download is appended to <data_root>/prefire_downloads.jsonl.
"""
import json, os, sys, time
from datetime import datetime, timezone
import pyarrow as pa, pyarrow.compute as pc, pyarrow.fs as pf, pyarrow.parquet as pq

data, release = sys.argv[1], sys.argv[2]; fires = sys.argv[3:]
fs = pf.S3FileSystem(anonymous=True, endpoint_override="data.source.coop", scheme="https", region="us-west-2")
base = f"fused/overture/{release.replace('.', '-')}/theme=buildings/type=building"
COLS = ["id", "geometry", "bbox", "version", "sources"]
IGNITION = {"eaton_2025": "2025-01-07", "palisades_2025": "2025-01-07"}


def extent(fz):
    t = pq.read_table(os.path.join(data, fz, "buildings", "overture_buildings_2026-11-18.0.parquet"), columns=["bbox"]).column("bbox").combine_chunks()
    return [pc.min(t.field("xmin")).as_py(), pc.min(t.field("ymin")).as_py(), pc.max(t.field("xmax")).as_py(), pc.max(t.field("ymax")).as_py()]


def index():
    """(part, file, row group in file, xmin, xmax, ymin, ymax) for every row group of the release."""
    out = []; parts = [i.path for i in fs.get_file_info(pf.FileSelector(base)) if i.type == pf.FileType.Directory]
    for p in sorted(parts):
        m = pq.ParquetFile(fs.open_input_file(p + "/_metadata")).metadata; names = [m.row_group(0).column(j).path_in_schema for j in range(m.num_columns)]
        jx = {k: names.index(f"bbox.{k}") for k in ("xmin", "xmax", "ymin", "ymax")}; seen = {}
        for i in range(m.num_row_groups):
            rg = m.row_group(i); f = rg.column(0).file_path; k = seen.get(f, 0); seen[f] = k + 1
            s = {a: rg.column(j).statistics for a, j in jx.items()}
            out.append((p, f, k, s["xmin"].min, s["xmax"].max, s["ymin"].min, s["ymax"].max))
    return out


def main():
    t0 = time.time(); idx = index(); print("row groups indexed", len(idx), round(time.time() - t0), "s", flush=True)
    for fz in fires:
        w, s, e, n = extent(fz); hits = [r for r in idx if r[3] <= e and r[4] >= w and r[5] <= n and r[6] >= s]
        parts = []; nbytes = 0
        for p, f, k, *_ in hits:
            pf_ = pq.ParquetFile(fs.open_input_file(f"{p}/{f}")); t = pf_.read_row_group(k, columns=COLS)
            nbytes += pf_.metadata.row_group(k).total_byte_size
            b = t.column("bbox")
            keep = pc.and_(pc.and_(pc.less_equal(pc.struct_field(b, "xmin"), e), pc.greater_equal(pc.struct_field(b, "xmax"), w)),
                           pc.and_(pc.less_equal(pc.struct_field(b, "ymin"), n), pc.greater_equal(pc.struct_field(b, "ymax"), s)))
            parts.append(t.filter(keep))
        tab = pa.concat_tables(parts).combine_chunks()
        _, ix = __import__("numpy").unique(tab.column("id").to_numpy(zero_copy_only=False), return_index=True); tab = tab.take(pa.array(sorted(ix)))
        od = os.path.join(data, fz, "buildings_prefire"); os.makedirs(od, exist_ok=True)
        out = os.path.join(od, f"overture_buildings_{release}.parquet"); pq.write_table(tab, out)
        src = tab.column("sources").to_pylist(); ds = {}; lic = set(); ut = []
        for row in src:
            for x in row or []:
                if not x.get("property"):
                    ds[x["dataset"]] = ds.get(x["dataset"], 0) + 1
                if x.get("update_time"): ut.append(x["update_time"])
        lic_note = "Overture buildings theme: ODbL-1.0 (includes OpenStreetMap, Microsoft ML Buildings, Esri Community Maps); per-source licences are not carried in this release's schema"
        ut.sort(); ign = IGNITION.get(fz)
        L = [f"# Pre-fire Overture buildings for {fz} (PROTOCOL-FIRE A40)", "",
             f"- Release: `{release}` (published {release[:10]}), the latest Overture release before the ignition ({ign}). Predates the fire: **{'yes' if ign and release[:10] < ign else 'check'}**.",
             f"- Source: Fused mirror on Source Cooperative, `s3://{base}/` (endpoint data.source.coop, anonymous), re-partitioned Overture GeoParquet; Overture's own buckets no longer hold this release (two-month retention).",
             f"- Selection: features whose bbox intersects [{w:.5f}, {s:.5f}, {e:.5f}, {n:.5f}] (EPSG:4326), the extent of the fire's 2026-11-18.0 file (fire box + 10 km).",
             f"- Features: {tab.num_rows}. Row groups read: {len(hits)} ({nbytes / 1e6:.0f} MB uncompressed). File bytes: {os.path.getsize(out)}.",
             f"- Source update_time range: {ut[0] if ut else '-'} to {ut[-1] if ut else '-'} ({len(ut)} stamped sources).",
             f"- Licence: {lic_note}.", "", "| source_dataset | features |", "|---|---|"] + [f"| {k} | {v} |" for k, v in sorted(ds.items(), key=lambda kv: -kv[1])]
        open(os.path.join(od, "RELEASE.md"), "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
        rec = dict(utc=datetime.now(timezone.utc).isoformat(timespec="seconds"), fire=fz, dataset=f"Overture Maps buildings {release}", source=f"https://data.source.coop/{base}/",
                   licence="ODbL-1.0", file=os.path.relpath(out, data), features=tab.num_rows, bytes=os.path.getsize(out), update_time_max=ut[-1] if ut else None)
        open(os.path.join(data, "prefire_downloads.jsonl"), "a", encoding="utf-8", newline="\n").write(json.dumps(rec) + "\n")
        print(fz, tab.num_rows, "features; update_time max", ut[-1] if ut else None, flush=True)


if __name__ == "__main__":
    main()
