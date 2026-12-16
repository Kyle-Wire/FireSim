# EXP-2026-033: Are rebuilt Almeda and Marshall inputs faithful to the lost ones?  (5-line proposal, T2)

Model / component: FireSim fast-loop inputs (no model change)   Owner: FireSim owner (cycle 6)   Date: 2026-12-16   Status: Approved (standing, CHI main 9d74923, cap 1 core-h); running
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
