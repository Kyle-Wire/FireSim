# EXP-2026-022: does the held edge (H2) pull the model off a light wind?  (5-line proposal, T2 sandbox, standing approval 12 Dec)

Model / component: FireSim spread (M5; switches C1, H2) in made-up scenes   Owner: FireSim owner (Pinelands cycle 3)   Date: 2026-12-16   Status: Done: H2 DRIVES THE DRIFT (in the sandbox)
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

## Result (append only), 16 Dec 2026
Approval: coordinator inbox file on CHI main d5a07e2 (standing approval 12 Dec), imported with `exp.py approve --from-inbox`
(cloud SPARC_LIVE_DIR). Run FIRE-NEUTRAL-20261216-0001 through CHI `tools/os/launch.sh` in the cloud container (manifest cloud-local,
not in THE-COW's catalog). 180 runs, rc=0, about 45 CPU min on 4 cores. Script `sandbox/light_wind_drift.py` (commit after the
proposal), scorer `sandbox/light_wind_drift_score.py`, output `results/exp022/` (`runs.json`, `exp022_result.json`), chart
`results/pinelands/70_light_wind_drift.png`.

**Deviation (disclosed):** the proposal called a row "died" under 0.05 km2, which is below the 150 m ignition disc (0.071 km2), so a
row that never left its disc would get a bearing from cell rounding. Rows under 0.10 km2 are reported as died. No verdict depends on it.

| row | median abs bearing error, deg (died of 8) at 2.0 / 3.5 / 5.0 / 7.0 m/s | median area at 3.5 m/s |
|---|---|---|
| R91 | 3.9 / 3.5 / 1.8 / 1.9 (0) | 2.0 km2 |
| R91 + H2 | 19 / 35 / 35 / 36 (7, 6, 6, 3 died) | 0.07 km2 (dies) |
| C1 | 9.9 / **3.8** / 1.4 / 1.3 (0) | 24.7 km2 |
| C1 + H2 | 35 (6 died) / **36** / 33 / **1.7** | 6.9 km2 |
| C1 + H2, embers off | 35 (6 died) / 41 / 38 / 1.1 | 6.2 km2 |

- (a) Engine check PASS: on the uniform scene every row that spreads is within 1.8 deg of downwind at every speed.
- (b) PASS: at 3.5 m/s C1 + H2 36 deg, C1 3.8 deg. (c) PASS: at 7 m/s C1 + H2 1.7, C1 1.3.
- (d) WRONG: 56.5 % of burnable cells pass 2.44 m at 3.5 m/s (I said 20-45 %); 84.7 % at 7 m/s (> 60 % as said). With C1 the share
  is the same at 3.5 and 5 m/s: what passes is set by which cells torch, which wind barely changes in that range.
- (e) PASS: embers on vs off moves C1 + H2's bearing by a median 2.7 deg. Embers are not the pull.
- **Verdict by the pass line: "H2 drives the drift".** The same fuels with C1 and no hold follow a light wind within 4 deg; with
  the hold the fire percolates through the torching patches (56 % of cells, near the connection threshold), so its direction is
  set by where the connected hot cells run, not by the wind. Signs are mixed (6 of 8 left, 2 right; two scenes ran 100-157 deg off,
  that is upwind), so this is not a grid-axis effect. At 7 m/s 85 % of cells pass and the fire follows the wind again: the same
  crossover EXP-021 saw on the real fires (follows HRRR at 4.5-5.5 m/s, leaves it below).
- Why: H2 (A22) holds a whole cell when its head-fire flame is under 2.44 m, whatever direction the front enters from, so a held
  cell is a non-burnable cell. It was written to stop weak flanks and day-2 creep (EXP-018: it removed most of C1's day-2 overrun).
- Limits: made-up scenes, steady wind, one moisture; Jones Road's fuel shares, not Wharton's (LANDFIRE is THE-COW only). A sandbox
  lead is not a fix: nothing is kept until a real-fire row on both DEV fires.
- Also logged here: NJFFS backfiring all day 20 Jun 2022 at Wharton, so its day-2 shape is not scored as free spread.

**Next (EXP-2026-023, T0):** the real-fire counterpart from saved runs: does C1 without the hold (EXP-017 run -0002, EXP-020 run -0004,
seed 0) follow HRRR in the light-wind intervals where C1 + H2 left it (Wharton 18:26Z -> 05:54Z; Jones Road 06-08Z)?
Then a hold form that brakes weak flanks without blocking the head (sandbox first).
