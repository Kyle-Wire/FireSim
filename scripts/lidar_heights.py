"""A46 heights, step 2 (WSL conda env 'lidar': PDAL 2.10, python-pdal, rasterio): pre-fire building heights from USGS
3DEP lidar, read from the public EPT copy (s3 usgs-lidar-public, US public domain) only inside 750 m tiles that hold
target outlines; no tile is downloaded whole.

python scripts/lidar_heights.py <runs_root> <fire> [--dry]
Per fire, the 3DEP projects listed in RES (from the EPT index, usgs.entwine.io/boundaries/resources.geojson, read 5 Dec
2026) are tried in order. Points: EPT resolution 2.0 (EPSG:3857 units, about 1.5 m on the ground at 40 N), gridded at 2.0 units; 4 tiles are read at
once (the read is network-bound). Where a
project stores adjusted standard GPS time (values above 1e8 s), only points flown before the fire's ignition are kept;
older projects store GPS week seconds, and their year (in the name, all before the fire) is the check.
Z is in metres except where VUNIT says feet: the Sonoma County 2013 projects (their first heights had median 19.4 to
20.2 against 5.6 to 7.9 on every other project, 3.28x: US survey feet; EPT metadata states no vertical unit).
Per cell: DSM = highest first return (noise classes 7 and 18 dropped), DTM = lowest ground (class 2), holes in the
DTM filled from the nearest ground cell. Height of an outline = 90th percentile of DSM - DTM over its cells; kept if it
has at least 3 cells with both surfaces and the height is 2.0 to 60 m, else left for the next project or the fill.
Writes runs/a46_heights/<fire>_lidar.csv: oid, height_m, project, cells, first_point_date, last_point_date.
"""
import csv, datetime, json, math, os, sys
import numpy as np

RES = {"marshall_2021": ["CO_DRCOG_1_2020", "CO_DRCOG_2_2020", "USGS_LPC_CO_SoPlatteRiver_Lot5_2013_LAS_2015"],
       "east_troublesome_2020": ["CO_NWCO_2_2020", "ARRA-CO_GrandCo_2010", "CO_DRCOG_3_2020"],
       "tubbs_2017": ["USGS_LPC_CA_Sonoma_A2_2013_LAS_2017", "USGS_LPC_CA_Sonoma_A4_2013_LAS_2017", "USGS_LPC_CA_Sonoma_A3_2013_LAS_2017",
                      "USGS_LPC_CA_LakeCounty_2015_LAS_2017"],
       "eaton_2025": ["USGS_LPC_CA_LosAngeles_2016_LAS_2018", "USGS_LPC_CA_SoCal_Wildfires_B1_2018_LAS_2019"],
       "palisades_2025": ["USGS_LPC_CA_LosAngeles_2016_LAS_2018", "USGS_LPC_CA_SoCal_Wildfires_B3_2018_LAS_2019"],
       "camp_2018": [], "almeda_2020": []}           # Camp: every EPT project is post-fire; Almeda: no Oregon project in EPT
VUNIT = {"USGS_LPC_CA_Sonoma_A2_2013_LAS_2017": 0.3048006, "USGS_LPC_CA_Sonoma_A3_2013_LAS_2017": 0.3048006, "USGS_LPC_CA_Sonoma_A4_2013_LAS_2017": 0.3048006}
IGN = {"marshall_2021": "2021-12-30", "east_troublesome_2020": "2020-10-14", "tubbs_2017": "2017-10-08", "camp_2018": "2018-11-08",
       "eaton_2025": "2025-01-07", "palisades_2025": "2025-01-07", "almeda_2020": "2020-09-08"}
URL = "https://s3-us-west-2.amazonaws.com/usgs-lidar-public/{}/ept.json"
TILE = 1000.0; PAD = 40.0; CELL = 2.0; WORKERS = 4
G0 = datetime.datetime(1980, 1, 6)
gps = lambda t: G0 + datetime.timedelta(seconds=float(t) + 1e9 - 18)
ign_gps = lambda d: (datetime.datetime.fromisoformat(d) - G0).total_seconds() + 18 - 1e9


def ept_bounds(name):
    import pdal
    p = pdal.Pipeline(json.dumps([{"type": "readers.ept", "filename": URL.format(name)}]))
    q = p.quickinfo["readers.ept"]["bounds"]
    return q["minx"], q["miny"], q["maxx"], q["maxy"]


def tile_heights(name, x0, y0, geoms, oids, cut):
    import pdal
    from rasterio import features, transform
    from scipy.ndimage import distance_transform_edt
    b = f"([{x0 - PAD},{x0 + TILE + PAD}],[{y0 - PAD},{y0 + TILE + PAD}])"
    p = pdal.Pipeline(json.dumps([{"type": "readers.ept", "filename": URL.format(name), "bounds": b, "resolution": CELL, "threads": 2}]))
    p.execute(); a = p.arrays[0]
    if len(a) == 0: return {}, None
    t = a["GpsTime"]; dated = float(np.median(t)) > 1e8
    if dated:
        a = a[t < cut]
        if len(a) == 0: return {}, (None, None)
    span = (gps(a["GpsTime"].min()).date().isoformat(), gps(a["GpsTime"].max()).date().isoformat()) if dated else ("undated", "undated")
    n = int((TILE + 2 * PAD) / CELL); X0, Y1 = x0 - PAD, y0 + TILE + PAD
    c = ((a["X"] - X0) // CELL).astype(int); r = ((Y1 - a["Y"]) // CELL).astype(int); ok = (c >= 0) & (c < n) & (r >= 0) & (r < n)
    a, r, c = a[ok], r[ok], c[ok]; k = r * n + c
    first = (a["ReturnNumber"] == 1) & ~np.isin(a["Classification"], [7, 18]); grd = a["Classification"] == 2
    dsm = np.full(n * n, -np.inf); np.maximum.at(dsm, k[first], a["Z"][first])
    dtm = np.full(n * n, np.inf); np.minimum.at(dtm, k[grd], a["Z"][grd])
    dsm = dsm.reshape(n, n); dtm = dtm.reshape(n, n); have = np.isfinite(dtm)
    if not have.any(): return {}, span
    _, (ir, ic) = distance_transform_edt(~have, return_indices=True); dtm = dtm[ir, ic]
    tr = transform.from_origin(X0, Y1, CELL, CELL)
    lab = features.rasterize(zip(geoms, range(1, len(geoms) + 1)), out_shape=(n, n), transform=tr, fill=0, dtype="int32")
    m = (lab > 0) & np.isfinite(dsm); h = (dsm - dtm)[m]; L = lab[m] - 1
    out = {}
    if len(L):
        o = np.lexsort((h, L)); L, h = L[o], h[o]; s = np.r_[0, np.flatnonzero(np.diff(L)) + 1, len(L)]
        for i in range(len(s) - 1):
            v = h[s[i]:s[i + 1]]
            if len(v) >= 3:
                q = float(np.percentile(v, 90)) * VUNIT.get(name, 1.0)
                if 2.0 <= q <= 60.0: out[int(oids[L[s[i]]])] = (q, len(v))
    return out, span


def _worker_init():
    import tempfile
    d = tempfile.mkdtemp(prefix=f"lidar_{os.getpid()}_"); os.environ["TMPDIR"] = d; tempfile.tempdir = d


def run_tile(job):
    for tryn in range(3):
        try:
            return tile_heights(*job)
        except Exception as e:                                                  # network hiccup: retry the tile
            print("  retry", job[0], job[1], job[2], repr(e)[:120], flush=True)
    return {}, None


def main():
    import geopandas as gpd
    runs, fz = sys.argv[1:3]; dry = "--dry" in sys.argv
    T = gpd.read_file(os.path.join(runs, "a46_heights", f"{fz}_targets.gpkg"), layer="fp")
    cx, cy = T.geometry.centroid.x.values, T.geometry.centroid.y.values
    tx, ty = np.floor(cx / TILE).astype(np.int64), np.floor(cy / TILE).astype(np.int64)
    tiles = sorted(set(zip(tx.tolist(), ty.tolist()))); cut = ign_gps(IGN[fz]); done = {}
    outp = os.path.join(runs, "a46_heights", f"{fz}_lidar.csv"); log = []
    print(fz, "targets", len(T), "tiles", len(tiles), "projects", RES[fz], flush=True)
    for name in RES[fz]:
        bx = ept_bounds(name); t0 = datetime.datetime.now(); jobs = []
        for (i, j) in tiles:
            x0, y0 = i * TILE, j * TILE
            if x0 > bx[2] or x0 + TILE < bx[0] or y0 > bx[3] or y0 + TILE < bx[1]: continue
            sel = np.where((tx == i) & (ty == j))[0]; sel = [s for s in sel if int(T["oid"].iat[s]) not in done]
            if sel: jobs.append((name, x0, y0, list(T.geometry.values[sel]), T["oid"].values[sel], cut))
        k = len(jobs)
        if dry: log.append(dict(project=name, tiles=k)); print(fz, log[-1], flush=True); continue
        import multiprocessing as mp
        from concurrent.futures import ProcessPoolExecutor, as_completed
        from concurrent.futures.process import BrokenProcessPool
        # spawn, own TMPDIR: forked PDAL readers drew the same temp names. An executor, not mp.Pool: a PDAL worker that
        # dies (Tubbs, 5 Dec) left mp.Pool waiting forever on its lost tile; here the pool breaks, and the tiles not
        # finished go to a fresh pool, up to 4 rounds; tiles still unread after that are counted as lost.
        todo, m, lost = list(range(k)), 0, 0
        for rnd in range(4):
            if not todo: break
            left = []
            with ProcessPoolExecutor(WORKERS, mp_context=mp.get_context("spawn"), initializer=_worker_init) as P:
                fut = {P.submit(run_tile, jobs[i]): i for i in todo}
                for f in as_completed(fut):
                    try: res, span = f.result()
                    except BrokenProcessPool: left.append(fut[f]); continue
                    m += 1
                    for o, (h, nc) in res.items(): done.setdefault(o, (h, name, nc, span))
                    if m % 20 == 0: print(f"  {name} tile {m} of {k}, heights {len(done)} of {len(T)} ({(datetime.datetime.now() - t0).seconds} s)", flush=True)
            if left: print(f"  {name} pool broke, round {rnd + 1}: {len(left)} tiles to a fresh pool", flush=True)
            todo = left
        lost = len(todo)
        log.append(dict(project=name, tiles=k, tiles_lost=lost, seconds=(datetime.datetime.now() - t0).seconds, heights_so_far=len(done)))
        print(fz, log[-1], flush=True)
    if dry: return
    with open(outp, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["oid", "height_m", "project", "cells", "first_point_date", "last_point_date"])
        for o, (h, name, nc, span) in sorted(done.items()): w.writerow([o, round(h, 2), name, nc, *(span or ("", ""))])
    json.dump(dict(fire=fz, targets=len(T), with_height=len(done), share=len(done) / max(len(T), 1), projects=log),
              open(outp.replace(".csv", ".json"), "w"), indent=1)
    print(fz, "wrote", outp, len(done), "of", len(T), flush=True)


if __name__ == "__main__":
    main()
