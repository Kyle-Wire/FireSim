# EXP-2026-033 (16-17 Dec 2026): rebuilt Almeda and Marshall inputs

Data: I rebuilt both fires with the repo's own `data/_scripts` fetchers. `rebuild/only.py` limits each script to these two
fires; the scripts themselves are unchanged. Two scripts loop over a fixed list rather than `common.FIRES`, so I ran
two-fire copies of them (`rebuild/fetch_feds_two.py`, `rebuild/fetch_wrc_two.py`). `rebuild/fetch_landfire_sb_newuri.py`
is a copy that tries ScienceBase's new download link. HRRR comes from FireSim `scripts/fetch_hrrr.py` in the WSL `insar` env.

The rebuilt folders now live in `~/sparc-data/archive/sources/firesim.fire-inputs.{almeda.2020,marshall.2021}` on THE-COW
(WSL). They are linked back as `Desktop/FireSim/data/{almeda_2020,marshall_2021}`, so only WSL tools can read them. Both are
registered in SPARC Live `datasets/`.

The fetch records are in `rebuild/new_manifest_records.jsonl`, with a copy in each dataset folder as `_rebuild_records.jsonl`.
`data/_manifest/*.jsonl` is restored to how it was before the rebuild (backup in `Desktop/FireSim/_manifest_backup_2026-12-16`).

## sha256 against data/MANIFEST.json (per file: `sha256_table.tsv`)

| fire | match | mismatch | missing |
|---|---|---|---|
| Almeda | 49 | 3: A37 Overture points gpkg (same size), hrrr_f00.npz, HRRR_AVAILABILITY.json | 2: landfire/VERSION.md, wrc/VERSION.md (notes; write_versions.py stops on a fire not in the two-fire list) |
| Marshall | 40 | 13: box.json, LF2016 EVT/EVC/EVH, 3 ASOS + 1 RAWS csv, weather stations.json, viirs_meta.json, HRRR_AVAILABILITY.json, both HRRR npz | 9: **LF2020 FBFM40, CC, CH, CBH, CBD**, landfire + wrc VERSION.md, ignition SOURCE.md, ignition osm_marshall_mesa.json |

These match exactly: every LANDFIRE LFPS layer except Marshall's LF2016 vegetation, the DEM, the WRC layers, all
perimeters, the Almeda A38 station files, and Almeda's main Overture buildings parquet. Almeda's `box.json` lost two
fields; I put them back as the WFIGS discovery time, and it then matches.

Likely causes of the mismatches (not proven, because the originals are gone):
- The gpkg and npz files carry write timestamps.
- IEM and FIRMS data have been revised since November.
- LFPS may have re-served LF2016 EVT/EVC/EVH for the Marshall box.

Marshall's `box.json` ignition fields are reconstructed from `fires/marshall_2021.json` and marked as reconstructed.

**Marshall cannot run.** Its LF2020 fuels sit on USGS ScienceBase. The old `file/get?name=` link now returns 404, and the new
download is behind a captcha, which I did not try to get past. Someone has to download the five LF2020 CONUS zips (about
3.4 GB each) by hand, or another source has to be chosen.

## Model check (run FIRE-VDWESTER-20261217-0001, FROZEN M5, one thread, model code c978737)

- **Almeda seed 0: identical** to the saved fast-loop M5 seed 0: the same burned cells (1) and the same probability for all
  14,976 houses (max difference 0). `offswitch_almeda_2020.json`. 309 s, 0.09 core-hours.
- **This is a weak test.** Almeda seed 0 dies in its start cell in both runs. The check covers the fuels at the ignition, the
  building set and the house scoring, not spread. The saved M5 seed 1 is the seed that spreads, but it took about 5,900 s at
  8 threads, so it would not fit the 1 core-h cap.
- Marshall: not run (fuels missing).
