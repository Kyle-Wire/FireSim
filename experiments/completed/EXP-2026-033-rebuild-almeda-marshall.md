# EXP-2026-033: Are rebuilt Almeda and Marshall inputs faithful to the lost ones?  (5-line proposal, T2)

Model / component: FireSim fast-loop inputs (no model change)   Owner: FireSim owner (cycle 6)   Date: 2026-12-16   Status: Done: Almeda FAITHFUL (weak: seed 0 dies at start); Marshall NOT RUN (LF2020 fuels behind a captcha)
Champion: M5 at c978737   Bucket: DEV (Almeda 2020, Marshall 2021, spent fast-loop fires).

**Seen before (disclosed).** The two input folders vanished on THE-COW around 14 Dec (not in the cleanup log). `data/MANIFEST.json`
(30 Nov) lists every file with source, bytes, sha256 and licence (Almeda 54 files, 135 MB; Marshall 62 files, 56 MB; public domain,
CC0, CC-BY-4.0, ODbL). The repo's fetch scripts rebuild them (`results/fastloop/EXP032/T0-almeda-marshall-rebuild.md`).

1. **Question.** After the rebuild (into $SPARC_DATA/archive/sources/firesim.fire-inputs.{almeda.2020,marshall.2021}, registered with
   catalog.py, linked back as data/almeda_2020 and data/marshall_2021), can the fast loop go on against the saved M5 runs, or does it
   need a new M5 baseline?
2. **Prediction.** Most files match the manifest sha256; LANDFIRE and Overture extracts may not (service-side reprojection, release
   rotation). Marshall M5 seed 0 bit-identical to the saved seed 0 if its LANDFIRE and building files match; Almeda the same.
   Confidence 50 that both are identical.
3. **Test.** T2, THE-COW CPU, one thread: per file sha256 against the manifest; then M5 seed 0 on each fire with the fast loop's FROZEN
   command, compared to the saved fast-loop M5 seed 0 (cells burned and every house probability), as EXP-030's off-switch check did.
4. **Pass line (fixed now).** "Faithful" = M5 seed 0 bit-identical on the fire. Otherwise that fire needs a new 4-seed M5 baseline before
   any fast-loop row uses it (a separate proposal), and the mismatched files are listed.
5. **Cost.** Download about 0.2 GB; two M5 seed-0 runs (Almeda seeds die early; Marshall is a 14 h run), under 1 core-hour. Standing
   approval (T0-T2, CPU, < 1 h, DEV).

## Result (append only), 17 Dec 2026
Approval CHI main 9d74923 (standing). Run FIRE-VDWESTER-20261217-0001, FROZEN M5, one thread, c978737. Files `results/fastloop/EXP033/`
(RESULT.md, sha256_table.tsv, offswitch_almeda_2020.json, rebuild scripts). Cost 0.09 core-hours. Data in WSL
~/sparc-data/archive/sources/firesim.fire-inputs.{almeda.2020,marshall.2021}, registered with catalog.py, symlinked as data/ (WSL only).

- **Almeda: FAITHFUL by the line.** 49 of 54 files match the manifest (all LANDFIRE, DEM, WRC, perimeters, stations, main Overture parquet);
  3 differ (A37 Overture points file at the same size, hrrr_f00.npz, HRRR_AVAILABILITY.json), 2 VERSION.md notes missing (not read by the
  model). M5 seed 0 identical: same cells, all 14,976 house probabilities. **Weak**: seed 0 dies in its start cell, so spread inputs
  (HRRR above all) are not exercised. The spreading seed (~100 min at 8 threads) did not fit the 1 core-h cap.
- **Marshall: NOT RUN.** 40 of 62 files match; 13 differ (LF2016 EVT/EVC/EVH, IEM weather, VIIRS meta, HRRR, box.json); 9 missing, among
  them the 5 LANDFIRE 2020 fuel layers (FBFM40, CC, CH, CBH, CBD): ScienceBase now serves them behind a captcha, which we do not pass.
  Kyle downloads the five CONUS zips by hand; then one clip command and the seed-0 check.
- **Prediction.** "Most files match" right; "LANDFIRE may not" wrong for Almeda (identical), unknowable for Marshall's LF2020.
- **Next.** A spreading Almeda seed (~1.5-2 core-h, coordinator) before any fast-loop row uses the rebuilt HRRR file; Marshall after Kyle's
  download.
