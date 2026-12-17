# FireSim — Model Development Status

Last Updated: 17 Dec 2026 (cycle 8 closed for Kyle's 17 Dec pause: EXP-2026-037, 038)
Current Champion Commit: M5 on `claude/project-thread-duioh2` (tip 10c464f; FireSim 0.1.0)
Current Model Version: 0.1.0
Active Experiment: none running (cycle 8 closed 17 Dec; model work PAUSED by Kyle 17 Dec 03:04Z to reorganize). Candidates: C1 + CS1 stays a Pinelands-only night candidate behind its options; H3o DROPPED (EXP-030), code kept behind `--hold-op`
Current Development Priority: (EXP-002/003: ranking inside the burned area, and no house-rule lead on open layers) Kyle's levers #1-3 (town fuel map, ember tuning, valley wind), then the A42 exam only when a candidate is ready

Rules: `MODEL_SPECIFIC_RULES.md`, `README.md`, `docs/FAST-LOOP.md`, climate-home-inspection `docs/standards/MODEL-DEV-STANDARD.md`.
Evidence: `sandbox/REPORT.md`, `docs/FAST-LOOP.md`, `docs/research/`, gridzip-lab `physics/PROTOCOL-FIRE.md` (A1-A55),
the CHI test ledger (`fire/...`).

## 1. Model Overview

Fire spread (level set over Scott and Burgan fuels with Rothermel and crown fire), embers and house ignition at property
level. Research engine: the report's wildfire section does not use a FireSim score.

## 2. Component Status

| Component | Status | Confidence | Known Limitations |
|---|---|---|---|
| Rothermel surface spread | Numerically Verified | High | matches GTR-371 Table 17 digit for digit |
| Crown fire | Numerically Verified | High | within 2 % of the published case |
| Level-set solver, closed cases | Experimental | Medium | 2 of 5 pass at default resolution (first-order error), 4 of 5 at 5 m |
| Synthetic landscapes | Numerically Verified | Medium | area median 2.1 % from the 5 m reference |
| Ember and house ignition, closed cases | Numerically Verified | Medium | all pass; real houses below |
| Town (burnable WUI) fuel front | Physically Benchmarked (one comparison) | Low-medium | 93 min/km vs 37-111 published; fire survives 8 of 8 |
| Real fire perimeters | Limited | Low | blind fires: median overlap 0.20 vs 0.51 needed; Jones Road (Pinelands) 0.12 at 15.5 h, area 0.12x (EXP-014) |
| Which houses burn | Limited | Low | blind: no better than chance where the model reached them; Camp AUC 0.675 |
| Valley wind downscaling (masscons) | Experimental | Low | WD-S1 7 of 8 (turning misses 0.4 deg); does not speed up valley floors |

## 3. Known Errors

- **FR-E1 Fire reach and size**: the model starts small and ends big; Eaton over-burns ~2x in every ember setting (not embers).
- **FR-E2 House ranking**: Almeda's house ranking runs backwards; town ground missed on 6 of 7 fires (compressor A14).
- **FR-E4 Pinelands spread**: on Jones Road M5 burns 0.12 of the area by 07:47Z and 0.37 by 40 h; the crown rate (R91) is 4-7 m/min against about 27 m/min observed, no cell goes active (EXP-014 to 016). With Cruz C1 it overruns 1.9x by 07:47Z and 4.6x by 40 h (EXP-017); C1 + H2 gets the size (1.07, 1.84) but not the shape (Jaccard 0.38, EXP-018).
- **FR-E5 Light-wind drift (cycle 3)**: below about 5 m/s C1 + H2 spreads 35-70 deg off the wind. In made-up scenes H2 alone causes it (whole cells held under 2.44 m, so the fire percolates through torching cells; EXP-022). On Wharton C1 without the hold also drifts (-34 deg overnight, EXP-023): the real fuel layout adds to it. Held flanks (H2f) fix the direction but remove the brake (EXP-024, dropped).
- **FR-E5 update (cycle 4)**: with the crown-fire shape CS1 the light-wind drift is gone on Wharton (+3.4 deg, C1 -34) and the night size is inside 0.6-1.6 on both fires (EXP-026). What is left: day 2 (Jones 3.1x over by 40 h; Wharton stalls from 00Z) and the first-evening growth (Wharton model 18 km2 by 01Z vs 11.6 km2 observed at 05:54Z).
- **FR-E6 Day 2 (cycle 5)**: on Jones Road the real fire stopped on open fuel after 07:47Z 23 Apr with unchanged wind speed and drought humidity; a sea breeze turned the wind 267 -> 112 deg; barriers are a quarter of the edge (EXP-027). 87 % of the model's day-2 overrun is connected open fuel, mostly the west flank under the sea breeze; the hold H3 starts only at hour 35 (EXP-028). H3o (hold also from the next 06:00 solar, hour 19) gives final 1.79 / J 0.435 (was 3.13 / 0.31), night identical (EXP-029, 2 seeds). What is left is SH8 flame over 2.44 m under the sea breeze. Wharton's cut is hour 8, so its day-2 stall is the hold itself.
- **FR-E3 Wind**: HRRR runs 10-15 deg clockwise of stations at Almeda and gusts are under-read; not a frame bug (checked 11 Dec).

## Cycle 1 under the standard (11-16 Dec 2026), closed
- M5 stays champion. No candidate was kept.
- **Embers.** Ember setting #17 passed the seed re-test (EXP-001), then failed the fast loop (EXP-006). One global ember setting (H5) is dropped.
- **House error.** It is ranking inside the burned area, coin-flip on 6 of 7 fires (EXP-002). No open layer ranks it (EXP-003).
- **Eaton late over-burn.** Neither low-wind no-stop nor strong wind explains it (EXP-004). The event-end idea moves only Eaton (EXP-005).
- **Town fuel map (lever #1).**
  - Almeda map built (2009 lidar). Two blind label checks failed: EXP-007, and EXP-008 at 5 of 8. Overall 0.82 by area, green/dry 0.78, Bear Creek strip 0.75; orchard, woody and town hard surface missed.
  - The pavement fix was withdrawn before labelling (EXP-009). Town cells are flagged "hard share uncertain" (amendment 5, rules frozen ab81c29).
  - Marshall map built with frozen rules (43d9832). Its blind check, EXP-010, is paused (data folders missing).
- **Spent labels.** The 007 and 008 points (690) are spent.
- **Next (new fire agent).** A NJ Pinelands case under the company operating system (first release region PA/NJ/NY, Kyle 16 Dec). Reuse the frozen WUI rules (ab81c29) and the blind-label method with the lessons from EXP-007 to 009. The Marshall and Almeda map data were deleted on THE-COW; their tables, pictures and scripts stay in git. Valley wind (lever #3, WS-1) is still unrun.

## NJ Pinelands case (from 16 Dec 2026; thread "Build the NJ Pinelands fire case")
Region coastal-nj (Jones Road, Ocean County), burlington-nj, camden-nj (P03). Task contract, data inventory and limits: `docs/research/PINELANDS_CASE.md`.
- **Pool and buckets (EXP-011).** Eight large Pinelands fires since 2014 (`fires/pinelands/pool.json`), drawn with seed 7011 (`buckets.json`).
  - DEV: Jones Road 2025, Berkeley 2014, Wharton 2022.
  - TEST: Wharton 2014, Woodmansie 2015, Route 539 2023.
  - SEALED: Waterford 2014 (Camden County), Penn State Forest 2019.
  - The test-size check FAILS (3 TEST fires): grow the pool (A1, fires of 300-1,000 acres, from lists, not detections) before any TEST look.
- **Jones Road observed outlines (EXP-012), from open satellites only.**
  - Sentinel-2 dNBR scar: 5,525 ha (0.89 of the 6,192 reported). 97 % of 657 VIIRS detections (NOAA-20, S-NPP, NOAA-21) lie on it.
  - GOES-19 saw the fire at 16:16Z, 75 min before the reported 1:30 PM EDT start.
  - Most growth was in the first night (about 12,200 of 13,650 ac by 07:47Z on 23 Apr, exploratory).
  - GOES is blind under the smoke plume 22Z-03Z.
  - The final scar is usable; timed outlines are pre-registered in EXP-014.
- **Weather input (EXP-013).** HRRR passes 4 of 4 inland stations.
  - Direction is within 3-17°; speed runs 4-25 % slow.
  - At night HRRR runs 10-25 RH points drier than Miller Air Park.
  - The run was moderate wind (4-7 m/s) in a drought: a fuel fire, not a wind-event fire.
  - Valley wind (WS-1) does not apply to the flat Pinelands.
- **M5 regional baseline (EXP-014, run FIRE-NJC-20261216-0001, THE-COW, 200 s).** LANDFIRE LF 2024 fuels, HRRR, 4 ASOS stations, 54,736 building centroids.
  - **FAIL.** At 07:47Z 23 Apr: area ratio 0.12, Jaccard 0.12 (line 0.6-1.6 and 0.45). Final scar: ratio 0.37, Jaccard 0.28. Seeds agree within 3 %.
  - Direction is right (77 vs 61 deg) but the fire stops 0.8 km out instead of 4.3 km. It diverges from the reported acres by hour 3-6.
  - The early VIIRS outline (18:36Z) is inflated by the 375 m pixel buffer; only the 07:47Z outline and the final scar are scored.
- **Why (EXP-015, 016; no new run).**
  - Burned ground is shrub, not timber: SH8 66 %, GR5 11 %, SH9 9 %; canopy on 70 % (CBD 0.09, CBH 1.5 m).
  - Moisture is not the lever: HRRR humidity moves the head-fire bound by 1.00x. Swapping the fuel code moves it 1.10x.
  - Active crown fire 0 % in every hour. M5's crown rate (Rothermel 1991) is 4-7 m/min at the observed wind; the crowning index at CBD 0.09 is 14 m/s against 2-4 m/s.
  - So the rate is the block, not the threshold. The Cruz 2005 rate is in M5 as C1 (A25, not kept: East Troublesome overran outside its fitted range).
- **Cruz crown rate C1 (EXP-017, run FIRE-NJC-20261216-0002, 16 min).** FAIL the other way: 07:47Z ratio 1.94, Jaccard 0.41; final 4.57 (touches the box edge).
  - The two crown rates bracket the fire: R91 about 8x too slow, Cruz about 2x too fast by morning and far too fast on day 2.
  - 26 % of C1's torching cell-hours are inside Cruz's fitted range; it lights about 1,100 building points (real: 1 building).
  - The compressor read was deferred before the run: one fire's reach residual cannot meet its 5-of-7 lead rule.
- **C1 + H2 (EXP-018, runs FIRE-NJC-20261216-0003/-0004).** FAIL narrowly: 07:47Z ratio 1.07 but Jaccard 0.38 (line 0.45); final 1.84 (passes <= 2.0).
  - Right size, wrong place: west and south instead of the north-east lobe; too fast the first evening, then a day-2 run. R91 + H2 dies (0.17 km2).
- **EXP-019 (16 Dec): no verdict.** Berkeley 2014 withdrawn before any data (LANDFIRE starts at LF 2016, after the fire; no HRRR before Jul 2014). Wharton 2022 scar is clean (4,148 ha, every VIIRS detection on it) but is 0.68 of the 15,000 ac fixed beforehand (line 0.7-1.3), and GOES-16 sees it two hours after VIIRS, so by the pre-set rule no model rows were run.\n- **EXP-020 (16 Dec): the Jones Road order holds on Wharton 2022.** At the night pass M5 0.19, C1 2.79, C1 + H2 1.33 (Jaccard 0.25). C1 rows stall after 6 h while the real fire tripled on day 2, and on both fires the model's second lobe is on the wrong side.
- **EXP-021 (16 Dec): the wind input is fine, the model leaves light wind.** HRRR matches the ASOS stations within 11-12 deg on both fires. At Wharton overnight the real fire went with HRRR (141 vs 142 deg) and the model went 76 deg. Cycle 2 closed (MIXED is a stop).
- **Next (cycle 2's plan).** EXP-022: fuels and embers on the off-wind path; burnout check first. Done in cycle 3 below.

## Pinelands cycle 3 (16 Dec 2026; thread "Fix fire spread drifting off light wind"), closed
- **Burnouts.** NJ Forest Fire Service reported backfiring operations all day on 20 Jun 2022 inside a 15,175 ac containment area
  (WHYY; Firehouse.com; Courier-Post via Yahoo). Wharton's day-2 shape is no longer scored as free spread; the first night still is.
- **EXP-022 (T2 sandbox, cloud, FIRE-NEUTRAL-20261216-0001): H2 DRIVES THE DRIFT in made-up scenes.** Same Pinelands-like fuels, 3.5 m/s:
  C1 follows the wind within 4 deg, C1 + H2 36 deg off (two scenes upwind); both follow at 7 m/s; embers move it 3 deg; uniform control
  within 2 deg (no solver fault). 56 % of cells pass 2.44 m at 3.5 m/s, so H2 turns the fuel into a percolation network. Chart 70.
- **EXP-023 (T0, THE-COW, FIRE-BUR-20261216-0006): NOT ONLY THE HOLD on the real fires.** Wharton overnight (HRRR 3.5 m/s to 142 deg):
  M5 +0.4 deg (but 0.19x size), C1 -34, C1 + H2 -67; day 2 C1 -110. Jones Road no verdict (one interval). Chart 71.
- **EXP-024 (T2 sandbox, cloud, FIRE-NEUTRAL-20261216-0002): held flanks H2f DROPPED.** A held cell keeps its head and loses flanks
  and back (lb 1e6, no solver change). Direction fixed (4.8 deg at 3.5 m/s) but it burns 0.92 of C1's area (line <= 0.7): no brake.
  Kept in code behind `--hold-form flank` (default `cell` = M5). Chart 72.
- **Learned.** A flame-line hold cannot both brake and steer here. The night size error is C1's crown rate in thin canopy (CBD 0.09,
  below Cruz's fitted 0.12); the direction error is H2's blocking plus how C1 runs through Wharton's real canopy pattern.
- **Next (cycle 4).** (1) T0 on THE-COW: LF 2020 fuel, CC, CBH, CBD along C1's 76-110 deg path and the observed 141 deg path at Wharton,
  with C1's torching cells marked. (2) Sandbox first, then both DEV fires: a crown rate between R91 and C1 for thin canopy, no hold, scored
  on the two night outlines. (3) Grow the Pinelands pool (EXP-011 A1) before any TEST look.
- **Limits.** There is no house-loss test in the region: Jones Road destroyed one commercial building, and Warren Grove 2007 destroyed 5 homes. The Pinelands case scores spread, reach and arrival time, not which houses burn.
- **Reachable from the cloud.** VIIRS, GOES-19, HRRR, Global Hourly stations, Sentinel-2, 3DEP lidar (`NJ_South_Jersey_FEMA_2018`), Overture.
- **THE-COW only.** LANDFIRE, WFIGS, MTBS and NJ state GIS (the NJ licence is unchecked: quarantine).

## Pinelands cycle 4 (16 Dec 2026; thread "Tune the crown fire rate for Pinelands canopy"), closed
- **EXP-025 (T2 sandbox, cloud, FIRE-NEUTRAL-20261216-0001, cloud-local id): the middle is crown SHAPE, not crown rate.** One-cell
  values first: C1's head in thin canopy (CBD 0.09) is 10-12 m/min (passive branch), near the observed pace, but a torching cell kept the
  surface length-to-breadth from the sheltered midflame wind (lb 1.3-1.5: near-circles). CS1 gives torching cells lb = max(surface,
  1 + 0.125 V), V = 20-ft wind mi/h (Rothermel 1991 INT-RP-438 eq. 10). In 8 scenes it burns 0.54 / 0.52 of C1 at 3.5 / 5 m/s with
  the same forward reach and on the wind: PASS. The Anderson et al. 2015 shrubland rate (AS) burns 2.8x C1: DROPPED. Chart 73.
  Cost 4.7 core-h (cap amended to 5; I had first written the cost as wall time).
- **EXP-026 (T3, THE-COW, FIRE-NJC-20261216-0006, FIRE-BUR-20261216-0009): PARTIAL.** C1 + CS1, seeds 0-2: Jones 07:47Z ratio 1.10,
  Jaccard 0.446 (line 0.45, not rounded up), final 3.14 (C1 4.57); Wharton night 1.54, Jaccard 0.42 (C1 2.79 / 0.28), overnight
  bearing +3.4 deg (C1 -34), second lobe now south-east along the river. Prediction (written before the sandbox) right on every line.
  Charts 74, 75. Side read (LF 2020): C1 ran along a denser SH8 band (CBD 0.11) while the real fire went through SH8/SH3/water (CBD 0.08).
- **Learned.** The Pinelands night error was the shape of crown cells: round crown runs made the fire wide and let it wander along the
  denser canopy band. With CS1, C1's own head rate is about right at night. Day 2 is now the biggest error on both fires.
- **Code.** `landscape.fields(crown_lb="surface"|"r91c", shrub_rate=None|"anderson15")`, `Fire.use_thin_canopy`, `run_fire.py
  --crown-lb/--shrub-rate`; defaults are M5 bit for bit (`tests/test_thin_canopy.py`). CS1 is a candidate behind its option, not kept.
- **Next (cycle 5).** (1) Day 2 on Jones Road: why C1 + CS1 doubles again on the second afternoon (hours 20-30) when the real fire was
  held; the H3 hold starts only at 35 h there. (2) First-evening growth at Wharton (model 18 km2 by 01Z). (3) Grow the pool (EXP-011 A1)
  before any TEST look, and run C1 + CS1 on a third DEV fire once one exists (do not tune on two). (4) CS1 on the western DEV fires
  (A25 C1 overran East Troublesome) as a cross-check before it could become a champion change.

## Pinelands cycle 5 (16 Dec 2026; thread "Fix fire day-2 growth in the Pinelands"), closed
- **EXP-027 (T0, cloud, FIRE-NJC-20261216-5001): S.** Why the real Jones fire stopped on day 2. Wind day-2 afternoon / night 1 = 1.00 (3.0 m/s), min RH 34 %: not weather.
  Major road or water within 150 m on 24 % of the 07:47Z edge; open edges grew past more often (+0.14, line 0.15): not barriers. 85 % of later
  VIIRS detections inside the 07:47Z outline. NJFFS 30 -> 50 % contained that day: suppression is the working cause. Sea breeze turned the wind
  267 -> 112 deg (coastal ASOS agree). Gate: distance to water/streams is a LEAD on this one fire (gain 0.106, bar 0.10, 29 tiles). Chart 76.
- **EXP-028 (T0, saved EXP-026 arrivals, export FIRE-NJC-20261216-0007): suppression residual.** Model-only day-2 area 111 km2: 0.87 connected open
  fuel, 0.13 across a road/water line; 70 km2 under the sea-breeze afternoon (west flank becomes a head). H3 on from hour 35 stops all growth. Chart 77.
- **EXP-029 (T3, THE-COW, FIRE-NJC-20261216-0008): H3o PASS on 2 seeds** (seed 2 cut by the 55 min wall budget on a loaded box). Held edge
  (flame < 2.44 m = 8 ft, Andrews and Rothermel 1982 Table 1) also from the first 06:00 local mean solar time >= 12 h after ignition
  (`firesim/suppression.py`, `--hold-op 6`; default M5 bit for bit). Jones final 1.79 / J 0.435 (C1 + CS1 3.13 / 0.31), 07:47Z identical per seed.
  It is a suppression proxy, not physics. Chart 78.
- **Next (cycle 6).** (1) EXP-030: H3o on the western fast-loop fires (ET is the risk case; Marshall and Camp unchanged by construction), proposal in
  `experiments/proposed/`. (2) Repeat the water-edge gate lead on a second fire before any stream/wet-fuel change. (3) A 3rd Jones seed for EXP-029
  when the box is quiet. (4) Grow the Pinelands pool (EXP-011 A1) before any TEST look. (5) First-evening growth at Wharton (model 18 km2 by 01Z).

## Cycle 6 (16 Dec 2026; thread "Check the fire crew brake on western fires")
- **EXP-030 (T3, THE-COW, FIRE-VDWESTER-20261216-0001): H3o FAIL on East Troublesome.** Off-switch identical. ET seeds 0-3: house bits
  0.8245 -> 0.8451 (+0.021, rule 0.005), AUC 0.516 -> 0.500, area 0.447 -> 0.362, J 0.382 -> 0.327; hold from hour 16 vs cut 27. H3o dropped;
  Pinelands day 2 scored report-only. Almeda not run: its and Marshall's inputs are missing on THE-COW. Chart 80.
- **EXP-031 (T0, cloud, FIRE-BUR-20261216-5001): water lead SIGN ONLY on Wharton 2022.** 55 % of the 05:54Z edge within 150 m of water; stop
  0.71 there vs 0.40 open; `d_water_m` gain 0.048 < bar; the 150 m indicator is a LEAD (0.148). A step, not a slope; outer-edge-only
  sensitivity shows the step on both fires (post hoc). No water-edge term; register the step form before a third fire. Chart 79.
- **EXP-032 (T3, THE-COW, FIRE-VDWESTER-20261216-0002): C1 + CS1 on ET NO VERDICT.** Seed 0 cut by the wall cap at hour 23.9 of 43: area
  1.44 and +55 km2/h (ceiling 1.6). A full test is ~80 core-h: not proposed. CS1 and C1 stay Pinelands-only.
- **Learned.** Both Pinelands fixes (crown shape, crew brake) are regional: they fit a moderate-wind thin-canopy fire and break or overrun a
  western wind-event fire. A switch by fire type would be tuned on one fire per type, so nothing is kept.
- **EXP-033 (T2, THE-COW, FIRE-VDWESTER-20261217-0001): rebuilt inputs.** Almeda 49/54 files match, M5 seed 0 identical (weak: it dies at
  the start); Marshall 40/62, its LF2020 fuels are behind a ScienceBase captcha (Kyle downloads 5 zips), not run. Data in $SPARC_DATA, catalogued.
- **Next.** (1) A spreading Almeda seed check (~2 core-h), and Marshall's seed-0 check after Kyle's LF2020 download. (2) Grow the Pinelands pool
  (EXP-011 A1) so a third DEV fire exists; then test the water step form and C1 + CS1 there. (3) A crown rate by canopy density or wind
  range, sandbox first.

## Pinelands cycle 7 (17 Dec 2026; thread "Improve Pinelands fire, cycle 7"), closed
- **EXP-034 (T0, cloud): pool A1 PASS.** 13 Pinelands fires of 315-5,475 ac (2016-2024) from news lists only, rule pushed before the search
  (dfbb166). Seed 7111: DEV **P14 Pasadena Road 2022** (315 ac); TEST P09, P10, P11, P13, P17, P19, P20; SEALED P12, P15, P16, P18, P21.
  Totals DEV 4 / TEST 10 / SEALED 7: the test-size check passes (line 5), so a regional TEST look is now possible (Kyle's call).
- **EXP-035 (T0, cloud): P14 NOT USABLE.** Sentinel-2 scar 163 ha (ratio 1.28) tied by GOES-16 (first pixel 22:26Z 26 Jun) but in two patches
  about 600 m apart, over the 500 m one-fire line. No model row on P14; C1 + CS1 stays at two fires. Chart 81.
- **EXP-036 (T1, cloud): wind-range crown rate DROPPED.** Against the observed-fire 10 % wind rule (Cruz and Alexander 2019, dry fuel,
  U10 30-80 km/h) C1's head is 1.22 (agrees, line 0.74-1.35), R91 0.35, C1 held at its fitted wind 0.69. CBD moves C1 1.4x through the
  active switch. Chart 82.
- **Learned.** The East Troublesome overrun is not C1's head rate. Small Pinelands fires split into pieces at 20 m; a one-fire rule for small
  fires has to be written before the next small DEV case.
- **Next.** (1) T0 on THE-COW: split the saved EXP-032 C1 + CS1 ET partial run's area growth into head reach, flank width and spot-started area
  vs M5 (no new run). (2) Pool amendment A2: one-fire rule for small fires (pieces tied by VIIRS or GOES within 1 km), before any other small
  DEV case. (3) Marshall's seed-0 check and P14-style LF2020 inputs both wait on Kyle's LANDFIRE 2020 download. (4) A Pinelands TEST look
  (C1 + CS1 vs M5 on the 10 TEST fires) needs a frozen candidate and Kyle's OK; the water step form is still unregistered.

## Cycle 8 (17 Dec 2026; thread "Find why fire overruns East Troublesome"), closed for the pause
- **EXP-037 (T0, THE-COW, FIRE-VDWESTER-20261217-0002, 0.02 core-h): SPOT-LED.** New `firesim/growth_split.py` (origin of each burned
  cell by steepest descent on the arrival grid; head/flank/back from the gradient vs the model heading), passed a planted test first
  (spot IoU 0.995-0.999, no false spot area). On EXP-032's C1 + CS1 ET seed 0: 518 of 552 km2 outside the 23.7 h FEDS outline is
  spot-started (94 %); main head 0.7 %, flank + back 5.5 % (both dropped as levers). 19,378 spot roots vs M5's 799. Chart 83.
- **EXP-038 (T2 sandbox, cloud, 0.33 core-h): FAIL by its line, cause found.** Western timber scenes, 6 and 9 m/s, 3 h: C1 + CS1 with
  C1-intensity embers burns 5x (6 m/s) to over 28x (9 m/s) the no-ember area. Ember count and throw from the R91 intensity (EC1) or the
  count from fli_ember (E1, existing A27 form) bring area to 1.0-1.25x no embers. The pass line also asked for main-front reach >= 0.9
  of no embers; EC1 (0.35) and E1 (0.77) miss it at 9 m/s because spots carry the head (whole-fire reach 1.13x / 1.01x). Chart 84.
- **Learned.** The ET overrun is the ember coupling to C1's crown intensity (priors set with R91 intensities), not C1's head rate
  (EXP-036) or its flanks (EXP-037). Nothing kept; no model code changed.
- **Blockers by kind (for the reorganization).** Model structure: ember intensity coupling (sandbox-confirmed). Inputs: Marshall and the
  2021-22 Pinelands fires wait on Kyle's LANDFIRE 2020 download; crew actions (suppression) have no input. Data: only 2 usable Pinelands DEV
  fires; TEST 10 exists but needs a frozen candidate and Kyle's OK. Transfer: every fix so far fit one regime (Pinelands) and failed or
  overran the other (ET).
- **Next when work resumes (none started).** (1) Fresh-scene re-test of EC1/E1 with reach on the whole fire, registered first. (2) On a pass,
  one ET T3 row (C1 + CS1 + EC1/E1, seed 0 to 23.7 h) and the Jones Road night check: a fix must pass both regimes before it is kept.
  (3) Marshall seed-0 check after the LF2020 download.

## 4. Active Research

Stages 1-4 under the standard (11 Dec): `docs/STANDARD-STAGES-1-4.md`, chart `results/standard/46_m5_scorecard.png`.

WUI fuel map (Bear Creek prototype tile; Almeda map to build on THE-COW: cloud blocks LANDFIRE/MRLC/NAIP); WS-1 station
check rule fixed, not run; licences: 2009 DOGAMI lidar licence unnamed, ODbL footprints would make a published fuel map share-alike (Kyle to rule).

## 5. Active Experiments

| ID | Hypothesis | Stage | Owner | Status |
|---|---|---|---|---|
| EXP-2026-001 (EC-R1) | tuning ember generation, distance and fan on 4 tune fires beats M5 by ≥ 0.09 without worse area | T4 (CPU search) | fire standard thread | PASS on seeds 2-3: #17 1.757 vs M5 1.941 (by 0.184, line 0.045), area better; brands/d_med near upper bounds; fast-loop row = EXP-2026-006 |
| EXP-2026-002 | house error on over-spread fires is mostly reach (outside the real perimeter), not ranking | T0 (saved runs) | fire standard thread | done: ranking first (Almeda, Palisades); Eaton is reach, its over-burn after 17 h (H3) |
| EXP-2026-003 | a reading not in the house rule ranks inside-perimeter loss at AUC >= 0.65 | T0 (saved runs) | fire standard thread | done: no lead (best density 0.601); H4 dropped, house rule waits for the town fuel map |
| EXP-2026-004 | Eaton's late over-burn is under light wind (no stop, H3) or strong wind (H2) | T0 (saved runs + HRRR) | fire standard thread | done: neither (38 % <5 m/s, 8 % >=10); late burn is moderate wind in very dry air, mostly before M5's hold rule starts (56 h) |
| EXP-2026-005 | M5's wind-event end (held-edge start) comes too late | T0 (saved runs + HRRR + stations) | fire standard thread | done: no lead (Eaton alone: a second weak HRRR bump holds its cut at 56 h; a >=6h form gives 22 h and covers 80 % of its late over-burn; Almeda, Palisades unchanged) |
| EXP-2026-006 | #17 holds on the fast-loop fires (one-line rule, ET amendment) | T3 (CPU, 12 seeds) | fire standard thread | done: FAIL. Almeda AUC +0.002; Marshall bits +0.184 worse (area x1.37); ET better (bits -0.271, area 0.45->0.60); Almeda area x2.04. M5 stays |

## 6. Approved Experiment Queue

A confirmed EC-R1 pick goes to the fast loop (Marshall, East Troublesome, Almeda) only on Kyle's separate yes.
FL10/FL12 paused unfinished (11 Dec).

## 7. Recent Decisions

- 11 Dec, Kyle: pause fire runs, build levers #1-3; then fire was the one model left running in the 11 Dec pause.
- 10 Dec, Kyle ("Go for it"): EC-R1 on THE-COW CPU.
- 6 Dec: seven calibration fires are DEV; A42 (10 fresh fires) is TEST.

## 8. Accepted Improvements

None kept since M5 (cycle 1 rehearsal A52 and cycle 2 A55 both stopped; garden and canopy-ember rules retired).

## 9. Known Regressions

None recorded.

## 10. Next Priorities

1. PAUSED (Kyle, 17 Dec). When resumed: cycle 8 next steps above (EC1/E1 re-test, then ET + Jones Road rows), pool A2 one-fire rule, Marshall after Kyle's LF2020 download.
2. EXP-011 A1 done (EXP-034, TEST 10): a regional TEST look needs a frozen candidate and Kyle's OK.
3. Inputs still unchecked (lower after EXP-015): live fuel moisture (L2 assumed), and the Pinelands fuel check: LANDFIRE fuel vs 2018 lidar canopy/shrub and prescribed-burn history (frozen WUI rules ab81c29 and the blind-label method for the towns at the fire edge: Waretown, Barnegat).
4. Western levers stay open as vd-western-fires: WS-1 (valley wind) unrun; A42 exam only after a candidate clears the fast loop and an independent verifier.

## 11. Agent Instructions

Read this file before modifying the model. Update after meaningful findings. Do not overwrite another agent's
findings. Do not claim validation without evidence. Every THE-COW job shows on SPARC Live.
