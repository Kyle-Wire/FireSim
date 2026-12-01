"""PROTOCOL-FIRE A40: Microsoft US Building Footprints outlines that predate each 2017-2021 fire, for the fire's box.

python scripts/prefire_microsoft.py <data_root>      (Windows Python: needs geopandas)

Source: Microsoft US Building Footprints, ODbL 1.0, per-state GeoJSON (legacy release 2 files at
minedbuildings.z5.web.core.windows.net/legacy/usbuildings-v2/, which also carry the release 1 (June 2018) outlines).
The 2018 release-1 files themselves are no longer public (their storage account refuses public access, checked
1 Dec 2026). Each outline carries `release` (1 or 2) and `capture_dates_range` (release 2 only, "M/D/YYYY-M/D/YYYY").
Rule per fire (ignition date I):
- release 1 outline: kept if the June 2018 release predates I (its imagery dates are not given);
- release 2 outline: kept if the end of its capture range is before I;
- otherwise dropped, and counted.
A fire whose kept outlines cover less than 90 % of the outlines in its box (by count against everything Microsoft has
there) is flagged; A40 then reports it "no pre-fire outlines" (the decision is made from the counts, before SSD).
Selection: outlines whose first vertex lies inside the extent of the fire's 2026-11-18.0 Overture file (fire box +
10 km). Written: <data_root>/<fire>/buildings_prefire/ms_buildings_prefire.gpkg (layer fp) and MS_RELEASE.md; every
file is appended to <data_root>/prefire_downloads.jsonl.
"""
import json, os, sys, zipfile
from datetime import date, datetime, timezone
import pyarrow.parquet as pq, pyarrow.compute as pc

data = sys.argv[1]
FIRES = {"tubbs_2017": ("California", date(2017, 10, 8)), "camp_2018": ("California", date(2018, 11, 8)), "almeda_2020": ("Oregon", date(2020, 9, 8)),
         "east_troublesome_2020": ("Colorado", date(2020, 10, 14)), "marshall_2021": ("Colorado", date(2021, 12, 30))}
REL1 = date(2018, 6, 28)                         # Microsoft US Building Footprints first release
URL = "https://minedbuildings.z5.web.core.windows.net/legacy/usbuildings-v2/{}.geojson.zip"


def extent(fz):
    t = pq.read_table(os.path.join(data, fz, "buildings", "overture_buildings_2026-11-18.0.parquet"), columns=["bbox"]).column("bbox").combine_chunks()
    return [pc.min(t.field("xmin")).as_py(), pc.min(t.field("ymin")).as_py(), pc.max(t.field("xmax")).as_py(), pc.max(t.field("ymax")).as_py()]


def end_date(s):
    if not s: return None
    m, d, y = s.split("-")[-1].split("/"); return date(int(y), int(m), int(d))


def main():
    import geopandas as gpd
    from shapely.geometry import shape
    ext = {fz: extent(fz) for fz in FIRES}; got = {fz: [] for fz in FIRES}; cnt = {fz: dict(rel1=0, rel2_before=0, rel2_after=0, rel2_nodate=0) for fz in FIRES}
    dates = {fz: [] for fz in FIRES}
    for state in sorted({v[0] for v in FIRES.values()}):
        fs = [fz for fz in FIRES if FIRES[fz][0] == state]
        with zipfile.ZipFile(os.path.join(data, "ms_buildings_v2", f"{state}.geojson.zip")) as z, z.open(z.namelist()[0]) as f:
            for raw in f:
                line = raw.decode("utf-8").strip().rstrip(",")
                if not line.startswith('{"type":"Feature"'): continue
                i = line.find('"coordinates":[[[') + 17; j = line.find("]", i); x, y = map(float, line[i:j].split(",")[:2])
                for fz in fs:
                    w, s, e, n = ext[fz]
                    if not (w <= x <= e and s <= y <= n): continue
                    ft = json.loads(line); pr = ft["properties"]; ign = FIRES[fz][1]
                    if pr.get("release") == 1:
                        keep = REL1 < ign; cnt[fz]["rel1"] += 1
                    else:
                        ed = end_date(pr.get("capture_dates_range"))
                        if ed is None: cnt[fz]["rel2_nodate"] += 1; keep = False
                        elif ed < ign: cnt[fz]["rel2_before"] += 1; keep = True; dates[fz].append(ed)
                        else: cnt[fz]["rel2_after"] += 1; keep = False; dates[fz].append(ed)
                    if keep: got[fz].append(shape(ft["geometry"]))
        print(state, "read", {fz: cnt[fz] for fz in fs}, flush=True)
    summary = {}
    for fz, (state, ign) in FIRES.items():
        c = cnt[fz]; tot = sum(c.values()); kept = len(got[fz]); share = kept / tot if tot else 0.0
        ok = share >= 0.90; od = os.path.join(data, fz, "buildings_prefire"); os.makedirs(od, exist_ok=True)
        out = os.path.join(od, "ms_buildings_prefire.gpkg")
        if kept: gpd.GeoDataFrame(geometry=got[fz], crs=4326).to_file(out, layer="fp", driver="GPKG")
        ds = sorted(dates[fz])
        summary[fz] = dict(state=state, ignition=str(ign), outlines_in_box=tot, kept=kept, kept_share=share, counts=c, prefire_ok=ok,
                           rel2_capture_end_range=[str(ds[0]), str(ds[-1])] if ds else None)
        L = [f"# Pre-fire Microsoft building outlines for {fz} (PROTOCOL-FIRE A40)", "",
             f"- Source: Microsoft US Building Footprints, ODbL 1.0, {URL.format(state)} (legacy release 2 file, which holds release 1 and 2 outlines). The June 2018 release-1 files are no longer public.",
             f"- Ignition {ign}. Kept: release-1 outlines (released {REL1}, {'before' if REL1 < ign else 'AFTER'} the fire; imagery dates not given) and release-2 outlines whose capture range ends before the ignition.",
             f"- In the box: {tot} outlines; release 1 {c['rel1']}, release 2 captured before the fire {c['rel2_before']}, after {c['rel2_after']}, no date {c['rel2_nodate']}.",
             f"- Kept {kept} ({share:.1%}). Release-2 capture end dates in the box: {summary[fz]['rel2_capture_end_range']}.",
             f"- Pre-fire outline set for A40: **{'yes' if ok else 'no pre-fire outlines (kept share under 90 %)'}**."]
        open(os.path.join(od, "MS_RELEASE.md"), "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
        rec = dict(utc=datetime.now(timezone.utc).isoformat(timespec="seconds"), fire=fz, dataset="Microsoft US Building Footprints (legacy v2 file, release 1 + 2)",
                   source=URL.format(state), licence="ODbL-1.0", file=os.path.relpath(out, data) if kept else None, features=kept, prefire_ok=ok)
        open(os.path.join(data, "prefire_downloads.jsonl"), "a", encoding="utf-8", newline="\n").write(json.dumps(rec) + "\n")
    json.dump(summary, open(os.path.join(data, "ms_buildings_v2", "prefire_summary.json"), "w"), indent=1)
    for fz, v in summary.items(): print(fz, v, flush=True)


if __name__ == "__main__":
    main()
