# EXP-2026-022: does the held edge (H2) pull the model off a light wind?  (5-line proposal, T2 sandbox, standing approval 12 Dec)

Model / component: FireSim spread (M5; switches C1, H2) in made-up scenes   Owner: FireSim owner (Pinelands cycle 3)   Date: 2026-12-16   Status: Proposed
Champion: M5 (tip of the default branch, no model code changed)   Bucket: none (synthetic scenes; no real fire is read). Cloud CPU, run id region-neutral.

**Seen before this proposal (disclosed).** EXP-021: at Wharton overnight (HRRR 3.5 m/s toward 142 deg) the real fire went 141 deg and
C1 + H2 went 76 deg; the model follows HRRR only at 4.5-5.5 m/s. Burnout check asked for by EXP-021 (news reports, opened 16 Dec):
the NJ Forest Fire Service said backfiring operations would continue all day on Monday 20 Jun 2022 (WHYY; Firehouse.com, quoting
NJFFS; Yahoo/Courier-Post), inside a planned containment area of 15,175 ac (Firehouse.com, 21 Jun). No location or time of the
burns is given. So Wharton's day-2 (20 Jun) growth is not scored as free spread from here on; the night of 19-20 Jun (before
the first reported backfiring day) still is. Reading the code (no run): H2 sets the whole cell's rate to 0 when its head-fire
flame is under 2.44 m (`real.py coarse`), whatever direction the front enters it from.

1. **Question.** Does the held-edge rule make the fire follow the patches hot enough to pass 2.44 m (a percolation through
   torching cells) instead of the wind, once the wind is light? If C1 alone (no hold) leaves a light wind just as much, the
   hold is not the cause and the fuel patchwork is; if neither leaves it, the drift needs the real fuels (EXP-023, THE-COW).
2. **Prediction.** (a) Uniform control (SH8 under 45 % canopy everywhere): every row spreads within 5 deg of downwind at every
   speed. (b) Pinelands patchwork, 10 m wind 3.5 m/s: C1 + H2 median |bearing error| >= 30 deg over 8 scenes, C1 <= 15 deg.
   (c) At 7 m/s both <= 15 deg. (d) The share of burnable cells passing 2.44 m is 20-45 % at 3.5 m/s and > 60 % at 7 m/s.
   (e) Embers off moves C1 + H2's median bearing by < 20 deg (embers are thrown downwind; they are not the pull).
   Confidence 55.
3. **Test.** T2, `sandbox/light_wind_drift.py` (written after this file is pushed). 10 km x 10 km, 30 m fuel and solver cells.
   - Scenes: 8 seeded patchworks with the burned-ground fuel shares of Jones Road (EXP-015: SH8 66 %, GR5 11 %, SH9 9 %, SH4 6 %,
     TL6 3 %, SH3 2 %, GR2/GR3 2 %, the rest SH8), patches about 250 m across (nearest-seed cells as `firesim/synth.py`);
     canopy on 70 % of cells by a smooth field (scale ~300 m) with CC 0.45, CH 11 m, CBH 1.5 m, CBD 0.09 (EXP-015 medians);
     flat ground. One uniform control scene (all SH8 under the same canopy).
   - Weather fixed for 12 h: night dead moisture 8/9/10 % (1/10/100 h), live L3 0.9/1.2 (Wharton config); 10 m wind toward
     142 deg (compass) at 2.0, 3.5, 5.0, 7.0 m/s, brought to 20 ft as `real.py` (/1.15, no gust share).
   - Rows: R91 (M5 surface + crown, no hold), R91 + H2, C1, C1 + H2 (hold 2.44 m from the start), each with embers on (M5
     priors, intensity source E0); plus C1 + H2 with embers off. Ignition: one 150 m disc 3 km upwind of the scene centre,
     along the wind.
   - Measures: burned area at 12 h; bearing from the ignition to the burned centroid minus the downwind bearing (signed, deg);
     share of burnable cells with head flame >= 2.44 m. Rows that burn < 0.05 km2 are reported as "died", not given a bearing.
4. **Pass line (fixed now).** Engine check: (a) must hold or the result is a solver finding and nothing else is read.
   "H2 drives the drift": at 3.5 m/s C1 + H2 median |error| >= 30 deg and C1 <= 15 deg, and at 7 m/s C1 + H2 <= 15 deg.
   "Patchwork alone": C1 >= 30 deg at 3.5 m/s. "Embers carry it": embers on vs off differ by > 20 deg in median bearing.
   None of these: no lead in the sandbox; the drift needs Wharton's real fuels (EXP-023 on THE-COW).
   A lead here is not a fix: any change to H2 goes to a real-fire row (T3) on both DEV fires before anything is kept.
5. **Cost.** About 165 runs of 12 h on a 333 x 333 grid; estimate 20-40 CPU min in the cloud; no GPU, no TEST/SEALED, no real
   fire data. Chart: bearing error vs wind speed per row, plus two scenes' burned shapes with the hot cells marked.
