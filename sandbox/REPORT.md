# Sandbox report (running record; failures are results)

23 Nov 2026, first solver work. Cases S1 and S2 only; S3 to S7 not yet run.

| finding | what happened | what was done |
|---|---|---|
| F1 | Shortest path along a fixed set of directions (the minimum-travel-time method, `mtt.py`) passes S1 (circle within 1.3 %) but fails S2: a length-to-breadth 3 ellipse has 83 % of its true area with 32 directions and a length-to-breadth 6 ellipse 56 %. Finer cells do not help; the error is in the directions. Fast marching over pairs of directions lifts these to 94 % and 80 %, still failing the 5 % rule. | `mtt.py` kept for reference only. The level set (`levelset.py`) is the solver. |
| F2 | First level set: fire from a point ran late, 4 % at 400 m on 10 m cells, the lag growing with the log of distance. The field goes flat behind the front and bleeds into it. | Behind the front each cell keeps falling at the rate it crossed with. S1 then within 1.5 % at 10 m, 0.8 % at 5 m, 0.4 % at 2.5 m. |
| F3 | Upwind gradient with the front normal computed apart: ellipses 15 to 37 % too wide. The flank's information travels downwind, which that scheme ignores. | Roe upwinding with a local Lax-Friedrichs fix. Area error now falls with cell size. |

## Closed cases S1 to S5 (`python sandbox/run.py <cell>`), 23 Nov 2026

| case | 10 m cells | 5 m cells |
|---|---|---|
| S1 circle | PASS (max 1.0 %, mean 0.4 %) | PASS (0.5 %, 0.2 %) |
| S2 ellipse, LB 3 | **FAIL**: head 590 of 600 m, area 6.9 % over, flank 40 of 34.3 m, back 20 of 17.7 m | **FAIL**: head 595 m and area 4.2 % over pass; flank 40 m and back 20 m still 17 % and 13 % over |
| S3 strip with a gap | **FAIL**: strip never burns; one of five points 3.5 % late (rule 3 %) | PASS (worst 1.7 %) |
| S4 wind shift | **FAIL**: head reaches 300 m at 31.8 min (6 % late; rule 4 %); new head 2.0 % early | PASS (3.0 % late, 1.4 % early) |
| S5 fast to slow fuel | PASS (2.9 % late) | PASS (1.4 %) |

Reading: every error shrinks as cells shrink, so the scheme is consistent but only first-order near the ignition point
and at sharp corners. The S2 flank and back distances are 34 m and 18 m, a few cells, and the fire starts as a disc
half a cell in radius, so those two stay over at both sizes. On 30 m fuel cells the same errors will be larger: a
wind-driven run is drawn too wide and a few percent late. Open; candidates are a sub-cell ignition and a higher-order
scheme. S6 and S7 wait for the ember code. Area over exact at other shapes: LB 6 1.18 (10 m), 1.09 (5 m), 1.05 (2.5 m);
LB 8 1.27, 1.15, 1.07.

## Fire behaviour (Rothermel), 23 Nov 2026

Checked against numbers printed in the fuel model report (Scott and Burgan 2005), `tests/test_rothermel.py`:
- Characteristic SAV and packing ratio: 39 of 40 models match the value printed on the model's page. GS4 gives 1631 1/ft
  where the page prints 1674; the table's own loads and SAVs give 1631. Left as is.
- Adjective class for spread rate and flame length at D2L2, 5 mi/h, flat (31 models with a class sentence, 62 checks,
  15 % allowance at class edges): 61 agree. SH1 spreads at 2.5 ch/h where the guide says "very low" (under 2).
No worked numeric example was found in either report, so there is not yet a digit-for-digit check of spread rate. Open:
get one (BehavePlus output or the ELMFIRE verification set) before any real-fire run.

## Digit checks found (23 Nov 2026, later)

The open item above is closed. `tests/test_published.py`:
- Andrews 2018 Table 17 (three fuel beds, 5 mi/h): bulk density, characteristic SAV, optimum and relative packing ratio,
  wind factor and spread rate all match as printed (81.6, 40.2, 32.0 ft/min).
- Scott and Reinhardt 2001 Tables 5-6 (two forest stands, 40 km/h): surface intensity, initiation intensity, surface,
  initiation and active spread rates, crown fraction burned, final spread rate and intensity, and crowning index match
  within 2 % or the last printed digit (stand B crowning index 30.5 against 30). Fire type: passive and active, as printed.
- Andrews 2012 Table 5: unsheltered wind adjustment 0.36, 0.44, 0.55, 0.28 for bed depths 1, 2.5, 6, 0.2 ft, as printed.
Flag: the crown fraction burned rule reproduces the table but the text of RP-29 equation 28 has not been read.

## Synthetic landscapes, first attempt (23 Nov 2026): one solver bug found

| finding | what happened | what was done |
|---|---|---|
| F4 | On the first patchy landscapes fire appeared on the far side of a 30 m firebreak with nothing burning between, at 10 m and 15 m cells but not at 5 m or 30 m (burned area differed by up to 3.9x between cell sizes). Cause: the upwinding checked only the corner states for a change of characteristic direction, so a cell cut off behind a firebreak could keep lowering its own value and cross zero by itself. S3 (strip with a gap) had not caught it. | A minimum principle in the time step: a cell cannot fall below its lowest burnable neighbour (corner contact between two firebreak cells does not count), and never rises. S1-S5 unchanged. On the landscape that showed it, areas are now 21.9, 21.5, 20.9, 19.7 ha at 5, 10, 15, 30 m. |

Also changed after that first look, before the scored run: the landscape generator. It cut one smooth field into bands,
which wrapped every patch in a closed ring of the next class, so fires stayed in one patch and the non-burnable class
formed rings. Patches are now irregular cells about 250 m across with independent fuels. The Y3-Y5 rules in CASES.md are
unchanged. The first attempt's partial numbers (4 of 12 landscapes) are not used.

## Synthetic landscapes, scored run (23 Nov 2026, FireSim after F4), `sandbox/results_synth.json`

| case | result |
|---|---|
| Y1 slope | PASS: 300 m upslope in 148.9 min, exact 149.1 (0.1 %) |
| Y2 wind across slope | PASS: farthest point at 8.5 degrees and 338.7 m; exact 8.2 degrees and 339.4 m |
| Y3 cell size (12 landscapes, 5 m reference) | PASS at 10 m: area median 2.1 % off, worst 10.7 %; arrival time median 3.0 % off. Reported: 15 m area median 2.1 %, worst 51 %; **30 m area median 6.2 %, worst 73 % under** (seeds 1 and 8: the fire fails to get through a gap one fuel block wide), arrival time off 4 to 37 % |
| Y4 more wind | PASS on 12 of 12: 8 m/s burns more than 4 m/s (by 1.2x to 74x); no non-burnable cell burned; reruns identical |
| Y5 wetter fuel | PASS on 12 of 12: dead fuel 4 points wetter burns 0.08x to 0.87x the area |

Reading: run the solver on cells finer than the fuel map. At the fuel map's own 30 m a fire can be stopped by a
passage one block wide that a finer solver burns through, and that is the difference between 3 and 11 hectares. The
real-fire runner therefore uses 10 m solver cells on 30 m fuels. Y4 also shows how sharply outcomes turn on wind when
a fire sits near a fuel boundary (0.5 ha at 4 m/s against 39 ha at 8 m/s on seed 1): single runs are not enough, and
the product must report an ensemble.

## Embers and houses, cases S6 to S13b (23 Nov 2026), `sandbox/results_wui.json`

Rules in `CASES.md`, fixed before `embers.py` and `structures.py` ran. `python sandbox/run_wui.py`.

| case | result | numbers |
|---|---|---|
| S6 embers on with count 0 = S1 | pass | bit-identical |
| S7 ember jump over a full strip | pass | strip never burns; first fire behind it 0.06 min after launch + flight delay |
| S8 house layer with no houses = S1 | pass | bit-identical |
| S9 house chain | pass | house n lights at exactly 5 n min; far row never lights |
| S10 neighbour odds | pass | 0.344 lit against 0.3635 expected, tolerance 0.023 |
| S11 flame reach | pass | 0.208 lit against the code's stated 0.207, tolerance 0.011; none with k_f = 0 |
| S12 hardening | pass, weakly | 134.8 of 144 houses lost at ember factor 1, 130.6 at 0.5; none at factor 0 with the other paths off. The block is so exposed that nearly every house is lost either way, so this case says little about how much hardening helps |
| S13 spot window against whole grid, random embers | **fail** | area differed by up to 8 to 12 % between the two rules |
| S13b the same with one recorded list of spot fires replayed under both rules | pass | area differs by 0.0 %, arrival by 0.0 % |

F5 (a test that tested the wrong thing). S13 failed because once two runs differ by a single cell they draw different
embers, so it compared two random fires. S13b, added with that reason written down before it ran, replays one list
of spot fires under both rules and they agree. The spot window is kept.

## Narrow band (23 Nov 2026)

A town-sized fire at 10 m cells is tens of millions of cells, and the first solver updated all of them every step
with the time step set by the fastest cell anywhere. The solver now works only on cells within 8 cells of the front,
rebuilds that band every 6 steps and takes its time step from the fastest cell in the band (`levelset._band`).
A cell entering the band continues the slope of its neighbours already in it. Two wrong turns on the way, both
caught by cases already in this sandbox: lowering new cells through non-burnable cells let fire through the S3 strip
16 % early; lowering every band cell to "neighbour plus distance" made the synthetic fires 5 to 9 % larger.

Against the whole-grid solver (`band=None`): S1 to S5 agree to the third digit; on the 12 synthetic landscapes burned
area is 1 % larger at the median (range -1 to +5 %). Y1 to Y5 pass with the band (10 m against 5 m: area median 1.9 %,
worst 10.9 %; arrival 2.7 %). `results_synth.json` is now the band run.

Two things learned about running it: two FireSim runs at once on the same cores slow each other about twentyfold
(thread contention), so runs go one at a time or with `NUMBA_NUM_THREADS` set; and rebuilding the band costs about
as much as ten steps, which is the next thing to speed up when embers light a spot fire nearly every step.

## Incremental band (24 Nov 2026)

The first Camp runs with embers took 53 to 131 minutes, and profiling a spot-heavy case showed three quarters of
the time in rebuilding the band, which every new spot fire forced. The band is now kept and grown: each cell that
catches fire adds the unburned cells within 8 cells of it (`_grow`), and every 16 steps burned cells with nothing
unburned within two cells are dropped (`_prune`). The spot-heavy benchmark went from 75 s to 19 s.
Rechecked: S1 to S5 the same to the third digit; S6 to S12 and S13b pass, S13 fails as before; Y1 to Y5 pass
(10 m against 5 m: area median 1.8 %, worst 11.2 %); against the whole-grid solver the burned area ratio is 1.01 at
the median, 0.99 to 1.05. `scripts/run_fire.py` now prints progress each simulated hour and stops itself at
`--max-minutes` (default 110), after a run on THE-COW overran a two-hour limit that an outside watcher failed to enforce.

## Road rule R1 (24 Nov 2026, protocol A8)

S14 passes (tests/test_roads.py): with the rule off the result is bit-identical to the old code; with L_cross = 0
the fire passes a one-cell road line exactly as if it were grass; a two-cell line and a high L_cross stop it.
The rule is off by default (`run_fire.py --road-cross <m>` turns it on). L_cross has no source: it is a number to
fit on the calibration fires.


## House-to-house sandbox H1-H6 (1 Dec 2026)

Cases and answers fixed in `CASES.md` (commits 0ed4a7e, abe3779) before `sandbox/houses.py` ran. Results:
`sandbox/results_houses.json`; chart `/mnt/project-files/wildfire/26_house_sandbox.png`.
- **H1 code check: pass.** Lit share at every gap within 3 standard errors of 1 - exp(-k_s exp(-d/d_s)).
- **H2 research reach: fail, as predicted.** M5 lights a neighbour 0.70 of the time at 2 m and 0.55 at 6 m (NIST IR
  8436 says a burning wall reaches 9.6 m), but still 0.28 at 15 m and 0.07 at 30 m with no embers: too weak up close and
  too far-reaching.
- **H3 wind: fail, as predicted.** M5 runs with u_ref 0, so the neighbour step has no wind term.
- **H4 block cascade: research pass; the prediction for 20 m was wrong.** One house lit in a 15 x 15 block: 0.99 of
  the block lost at 5 m gaps, 0.89 at 10 m, 0.017 at 20 m, 0.005 at 40 m. The far tail does not carry a cascade.
- **H5 own neighbour signal: prediction wrong, and the metric is at fault.** With a wind-driven fire into a 10 m
  block (88 % lost), the model's own neighbour signal as defined in A39 (for a lit house, share of neighbours lit
  *earlier*; for a standing house, share lit at all) anti-correlates with its losses (-0.26, median of 100 seeds). H8
  later showed 88 % of these houses are lit by a neighbour, so this is not a missing cascade: the timed definition gives
  standing houses ringed by burned ones a high signal and the first houses of a cascade a low one. With the same
  untimed definition the real data use (share of neighbours lost at all), the model's own correlation is +0.62
  (30 seeds, computed after seeing H5 and H8; post hoc). A39's model-against-record diagnostic (0.04 to 0.53) mixed the
  two definitions and must be recomputed untimed before it is read. [Corrected 1 Dec 2026 after H8; the first text
  said M5 lit town houses "mostly straight from the front and embers", which H8's cause shares contradict.]
- **H6 footprint artifact: not confirmed by the rule.** Deleting destroyed houses' outlines weakens the spacing slope
  (true -1.0; -0.71, -0.46, -0.23 at 20, 40, 60 % deleted) and flips it only near 80 %. So post-fire outlines can explain
  A39's positive sign only where most destroyed houses were never rebuilt (Camp, where 41 % of records have no outline,
  is the likeliest); A40's pre-fire outlines decide it.
- Lead for the next model amendment (not applied): a NIST-shaped neighbour step (near-certain within about 6 to 8 m,
  close to zero past about 12 m without wind, longer downwind with wind), so that town losses come from the cascade.

## N1 house step sandbox H7, H8, H4b (1 Dec 2026, under PROTOCOL-FIRE A41)

Cases fixed in `CASES.md` (44e2f7c) before `sandbox/houses_n1.py` ran. Results: `sandbox/results_houses_n1.json`.
- **H7 N1 reach: code pass and research pass.** Shares within 3 SE of 0.95 exp(-(d/d_r)^4) everywhere; >= 0.8 within
  6 m and <= 0.05 from 15 m in calm and 4 m/s; downwind reach grows at 10 m/s; upwind unchanged.
- **H4b N1 blocks: pass.** Share lost 0.999 at 5 m gaps, 0.025 at 10 m, 0.004 (the first house only) at 20 and 40 m.
  M5 lost 0.89 of the 10 m block; N1 makes 10 m gaps a near-firebreak in calm air.
- **H8 N1 town: prediction failed (metric).** Timed own-neighbour correlation -0.30 (M5 -0.26); share of lit houses
  lit by a neighbour 0.88 under both; mean lost 0.90 (M5 0.88). Untimed correlation (post hoc, 30 seeds): N1 0.43, M5
  0.62. So the sandbox does not show N1 tracking neighbours better; its case rests on H7's reach, and the fires decide.

## TG-S1 "garden town" (gridzip-lab PROTOCOL-FIRE A49, 6 Dec 2026): PASS

TG1 = a lit house lights burnable cells within 15 m of its edge (p 0.5 x s_flame, 10 min delay). `sandbox/tg.py`,
results `results_tg.json`, chart `a49_garden_town.png`. 8 seeds, 4 h, wind 15 m/s, gardens 30 % (GR1/TL1).

- Rule 1 PASS: pace 14.6 m/min (4 m gaps), 11.2 (10 m); M5 14.0 and 10.6.
- Rule 2 PASS: embers off, 40 m block: 0.0 % lost beyond the first row.
- Rule 3 PASS: fire-resistant houses (s 0.1), 10 m block: 12 vs 5,092 houses lost.
- Rule 4 PASS: no gardens, TG1 on = off bit-identical on 8 seeds; TG1 off reproduces A44 U5 house counts exactly.
- Beside it: TG1 changes little where houses already carry the fire (4 and 10 m: 100 % and 97 % lost either way). The
  difference is at 20 m: 415 vs 289 houses lost (+44 %). 40 m: 24 vs 26. The rules show TG1 is safe, not that it is
  right; whether it helps is for the seven fires under a keep rule written first.

## LF-S1 re-test with LF1b (gridzip-lab PROTOCOL-FIRE A51, 6 Dec 2026): FAIL on rule 1

LF1b = embers that land on green cells light them with chance p_ign_green (default off, bit-identical). `sandbox/lf_ig.py lf1b lf1b01`.
- p = 0: outside/strip 0.31-0.35 (A47 LF1 alone 0.52-0.63; LF1 off 6.3-6.7), rule 1 (<= 0.25 in 7 of 8) FAIL; head 95 vs
  94 min PASS; all-false mask bit-identical PASS.
- p = 0.1 (not gating): 0.39-0.51.
- Where the rest burns (seed 0, p = 0): 0.42 km2 within 50 m of the strip, 0.36 at 50-100 m, 0.18 at 100-300 m, none
  beyond 300 m. Distant spot fires are gone; what is left is the fire creeping sideways into green grass, pushed by the
  wind's 20-degree cross component. Green GR2 (herb 120 %) still carries fire slowly in 12 m/s wind. Whether that is
  wrong is a question for real fires, not a reason to move the rule.

## Fire cycle 1 sandboxes (A52), CR-S1 and CC-S1 (6 Dec 2026)

CR-S1 (F3 CR1, `sandbox/cr.py`, `results_cr.json`): **PASS** 3/3 as written. (a)/(b) houses lost median 1.70 (rule
1.2-4); CR1 off is the M5 path; ring at 150-220 m: on = off exactly. Beside it: with CR1 off the ratio is already 1.47
(the torching TU5 ring alone, via M5's flame and ember steps). CR1 itself adds about 8 % (median 472 vs 438 houses lost
in (a)). Canopy CC 50 % and height 10 m are stated choices.

CC-S1 (F5 CC15, `sandbox/cc.py`, `results_cc.json`): **FAIL** rule 1. (a)/(b) median 5.04, above the 1.2-4 band; rule 2
and 3 pass (CBH 20 m: on = off exactly). With CC15 off the ratio is 5.17: the burning TU5 patch 3-13 m from the house
already lights it through M5's flame exposure (r_f 40 m), so nearly every patched-column house is lost either way and
CC15 changes nothing measurable (median 1,158 vs 1,157). In this scene CC15 duplicates M5's flame path. On real fires,
the A50 lead (canopy within 15 m) is mostly yard trees that LANDFIRE maps as town (FBFM 91, no CBD), so neither CC15 nor
M5 sees them; the lever is a map of yard trees as fuel, not a new ignition rule.

## LF-S2 and CAL-S1 (A52, 6 Dec 2026)

LF-S2 (F2 = C1 curing coefficient + LF1b on curing < 20 %, `sandbox/lf_ig.py lf2`): **PASS** 3/3. Fields at 10 % curing:
0.0 km2 burned outside the strip in 8 of 8 seeds (rule <= 0.25); head 97.3 vs 93.9 min median (3.6 %, rule 10 %); no
curing map = M5 (seed 0 equal to A47's stored off run). Beside it (not gating): fields at 30 % curing 0.79-1.02 of the
strip (predicted under 0.25: wrong); at 60 % 4.5 (predicted above 0.25: right); M5 6.3-6.7. A 100 % map (phi_C 0.99998)
changes 226,033 cells on seed 0 and the head 111 vs 94 min: the tiny rate change moves the spot-fire draws, so seed-level
results are not comparable across switches; only seed medians are.

CAL-S1 (F4 = S2, `sandbox/cal.py`, `firesim/house_cal.py`): **PASS** 3/3. Full fit (-0.446, 0.812, -0.456) vs truth
(-0.4, 0.8, -0.6): all within 0.15 (c by 0.144, narrowly). Held-out bits per house S2 below S1 on 6 of 6 fires
(0.147-0.446 vs 0.196-0.506). S2 off = S1. Wind 10 m/s, D1L1, 4 h, synth seeds 40-45 are stated choices.

## M6 regression (A52 section 3 stage 2, 6 Dec 2026): all off = M5; all on recorded

`sandbox/regress_m6.py` (results_regress_m6.json) plus reruns of the older runners in a scratch copy (stored JSON
compared field by field).
- **All off = M5, exactly:** A44 U5 house counts (8 seeds); TG-S1 M5 10 m runs (8 seeds); LF-S1 off seed 0;
  results_wui.json (S6-S13b), results_houses.json (H1-H6), results_synth.json (Y1-Y5): 0 differing fields. S1-S5
  (run.py, no stored JSON) print as in the REPORT's history: S1, S5 pass; S2-S4 fail at 10 m as recorded on 23 Nov
  (they pass at 5 m); S13 fails as recorded (F5, a test of the wrong thing).
- **All on (TG1 + CR1; F2 needs a curing map and F4 acts at scoring, so neither enters these scenes):**
  TG-S1 10 and 20 m with CR1 added equals TG1 alone (no canopy: CR1 inert, checked). CR-S1 with TG1 + CR1, 4 seeds:
  (a)/(b) median 1.32 (CR1 alone 1.70; still inside 1.2-4). U5/U6 with TG1: unchanged (town is FM9 there and fully
  burnt either way). H5 (houses with embers): mean lost 0.876 -> 0.872, median r -0.264 -> -0.258, p10 r -0.408 ->
  -0.422; H1-H4, H6 unchanged (no burnable cells near the houses).
- Not run, with reasons: LF-S2 with TG1 + CR1 (no houses in that scene; both act only through a Structures object, so
  it equals curing alone by construction); CC-S1 (F5 dropped from cycle 1); closed cases with curing on (no map in them).
- Note for the real-fire curing map (triage thread): LF-S2's 30 % fields still carried fire (0.79-1.02 of the strip),
  so the Landsat curing estimate between 20 and 40 % matters most; error there moves fire most.

## Fire cycle 2 sandboxes (A55, 8 Dec 2026)

CAL-S2 (F4b, `sandbox/cal.py s2`, `results_cal2.json`): **PASS**. Fitted s 0.555 vs truth 0.55 (rule within 0.02); F4b
off = S1 at 0.7121 exactly. Lit shares cached in `sandbox/cal_lit_cache.npz` (CAL-S1's six synth fires).

CC-S2 (F5b CC30, `sandbox/cc2.py`, `results_cc2.json`): rule 1 reads 1.00, so it "passes" (< 1.2), but the scene is
saturated: every house in both canopy and grass columns is lost on all 8 seeds (1,276 of 1,276 each), because the GR1
column beside each grass-column house carries the fire to it just as the torching TU5 column does. Rule 2 (CC30 on:
ratio 1.2-4) cannot be met in this scene, and CC30 is not a change from M5 in any scene: the flame step reads
`fields()` `fli`, which is already the final fireline intensity including the crown fraction (`i_final`), and on real
fires the 30 m value is used as is (`Fire.lookup("fli")`). So "crown intensity instead of surface intensity" is what M5
already does. **F5b is out; CC30 not coded.** cc15 stays an unexplained house lead (triage thread: possibly standing in
for defensible space or suppression at the wildland edge, which M5 does not model).

## COR-S1 valley corridor (10 Dec 2026; rules in CASES.md, fixed before coding)
Ran sandbox/corridor.py with 8 seeds in the cloud in 36 s. **PASS, 4 of 4.**
(a) Strip as SH7 with the FL2 snap:
- The strip burns 4 km downwind in a median 29 min.
- Houses lost by distance from the strip: within 200 m 97.5 %, 200-500 m 77 %, 500-1000 m 4.7 %, beyond 1 km 0.05 %.
(b) Strip coded as town (the LANDFIRE case): nothing burns.
(c) Strip as SH7 with no snap: 0 of 8 seeds escape the in-town start, because embers never reach the strip.

Reading:
- The corridor physics works once two things hold together: the strip is fuel, and the fire can reach it. Either fix alone does nothing. That matches FL2 (snap only: the fire escapes but runs off-axis on real terrain) and FL3 (strip only: the fire stays stuck at the start).
- House-to-house spread carries the loss out to about 500 m from the strip. Almeda burned 35 % within about 200 m and 1 % beyond 1 km, so the sandbox town is more flammable than Talent and Phoenix. That is reported only, not a rule.

## COR-S2 irrigated valley fields (10 Dec 2026; rules in CASES.md, fixed before coding)
Ran sandbox/corridor2.py with 8 seeds in the cloud in 75 s. **PASS, 3 of 3.**
- (a) Dry fields (M5): the fire spreads sideways out of the corridor, burning 6.3 km2 more than 500 m from the strip (8.5 km2 in total).
- (b) Green fields under AG1: 0.0 km2 burns beyond 500 m, and only the strip itself burns (0.25 km2).
- In (b) the strip still burns 4 km in 29 min, and 97 % of the houses within 200 m are lost.
- Reading: green irrigated fields alone are enough to hold a corridor fire on the strip in this scene. The real-fire test is AG1 on Almeda, limited to LANDFIRE agricultural EVT cells that the A47 Landsat map shows green.

## LB-S1 fire shape at high wind (10 Dec 2026; rules in CASES.md, plus the units amendment made before reading)
Cloud run, 8 seeds, 222 s. **FAIL for every arm. No shape switch goes into FL10.**

| arm | L/B formula / measured (open field) | far burn vs M5 (rule ≤ 0.7) | strip 4 km time vs M5 (rule within 10 %) |
|---|---|---|---|
| M5 (r91) | 4.04 / 3.65 | 1 (6.34 km²) | 32.3 min |
| anderson (U m/s, published) | 3.57 / 3.25 | 1.03 | 31.0 min |
| anderson_mph (diagnostic only) | 8.0 / 7.18 | 0.81 | 30.3 min |
| fbp_grass (published, open wind) | 7.47 / 6.73 | 0.85 | 28.0 min (−13 %, fails) |

- Rule 1 passes for every arm. Caveat: the open-field fire reached the domain edge within 2 h, so the measured length is cut short and the measured L/B reads low. All arms are still within 20 %.
- Rule 4 passes: off is bit-identical.
- Reading: even halving the ellipse's width (L/B 4 to 7-8) removes only 15-19 % of the burn far from the strip. Most of the sideways escape in this scene does not come from the ellipse. It comes from embers and house-to-house spread lighting the dry fields beside the corridor. This matches the triage thread's note that the real fire's L/B of about 30 is beyond any published ellipse. The next lever for sideways spread is ember landing and ignition beside a corridor, not the shape.

## EM-S1 ember fan width (10 Dec 2026; rule in CASES.md, fixed before coding)
Cloud run, 8 seeds, 141 s. **FAIL.**
- Far burn: M5 (sig_theta 0.2) 6.34 km2, sig_theta 0.1 5.72 km2 (0.90x), sig_theta 0.05 4.85 km2 (0.76x).
- Strip 4 km time: 32.3, 25.3 and 21.6 min. A tighter fan speeds the head (-22 % and -33 %), which breaks the 10 % clause.

Reading: the shape (LB-S1) and the ember fan width each remove only 10-25 % of the sideways escape in this scene. Most of it
is ordinary flanking into continuous dry fuel beside the burning town. Once the fields are dry and continuous, no spread
parameter holds the fire. Only the fuel itself does: green fields (COR-S2, far burn 0) or non-burnable fields (FL12).
This points at the fuel map near towns as the lever, not the spread constants. FL13 (sig_theta tune) is not supported by
this sandbox.

## WD-S1 wind downscaling over terrain (11 Dec 2026; rules in CASES.md, fixed 02:15Z before coding)
`python sandbox/winddown.py` (results_winddown.json), local CPU (4 cores), 63 s for the whole case. 100 m cells, 30 km box,
inflow 8 m/s, 20 terrain-following levels to 3 km above the top. **masscons (alpha_v = 1): PASS 7 of 8 parts; FAIL C30 by
0.4°. MicroMet: FAIL 4 of 6.**

| part | rule | masscons | MicroMet |
|---|---|---|---|
| A ridge, h/L 0.15 (guideline ΔS 0.30) | ΔS in [0.15, 0.375] | 0.217 PASS | 0.274 PASS |
| A2 ridge height doubled | ΔS ratio in [1.6, 2.4] | 2.03 PASS | **1.00 FAIL** |
| B 3-D hill (guideline 0.24) | ΔS in [0.12, 0.30] | 0.171 PASS | 0.250 PASS |
| C0 valley, inflow along the axis | dir ≤ 3°, speed 0.90-1.15 | 0.0°, 1.00 PASS | 0.0°, **0.88 FAIL** |
| C90 valley, across | floor ≤ 0.80, windward crest ≥ 1.20 | 0.64, 1.78 PASS | **0.88**, 1.26 **FAIL** |
| C30 valley, 30° off the axis | floor ≤ 20° off axis, along component ≥ 0.85 | **20.4° FAIL**, 1.00 | **30.0° FAIL**, 0.88 |
| D mass | divergence ≤ 1e-6 of initial; flat exact | max 6.3e-7, flat exact PASS | n/a |
| E runtime, 60 km at 100 m (600 × 600 × 20) | cold ≤ 300 s, warm ≤ 120 s | 20.3 s (6 CG its), 14.9 s (5) PASS; peak RSS 2.2 GB | n/a |

Reported only (rule-free): masscons C30 at alpha_v = 3: floor 1.7° off the axis (fully channelled); alpha_v = 10: −40°
(turned past the axis, speed 1.20 ×: the near-2-D "flow around" limit sends the cross flow round the ridge ends and reverses
it on the floor, not a physical answer). Off (`method="off"`) returns the same arrays.

Post-hoc sweep, after the verdicts were read (scratch script, not a rule; valley of C, floor direction off the axis for a 30°
inflow): alpha_v 1: 23.7° / 20.4° / 16.8° for relief 300 / 450 / 600 m; alpha_v 1.5: 20.8 / 15.7 / 10.4; alpha_v 2: 17.8 /
11.0 / 3.9; alpha_v 3: 11.9 / 1.7 / −8.6; alpha_v 5: 0.6 / −14.9 / −28.3. Narrower valley at alpha_v 1 (crests ±1, ±1.5,
±2 km, ridge width scaled): 11.7°, 17.4°, 20.4°.

Reading:
- Speed-up behaves as linear theory says: masscons gives 0.72 × Taylor and Lee on the 2-D ridge and 0.71 × on the 3-D hill,
  and doubles with hill height. The shortfall is the expected one (a mass-consistent field has no inner-layer boost;
  Forthofer et al. 2014 report under-read hilltops). Crest and floor contrasts (1.78 vs 0.64 across the valley) are large.
- Channelling is weak at neutral (alpha_v = 1): a 30° off-axis inflow turns about 10° on a floor 430 m deep and 4 km crest to
  crest. The turning is set almost entirely by alpha_v (stability), which the method does not know; alpha_v 2-3 aligns the
  flow, above about 3 it overshoots. So alpha_v must come from stations (or a Froude number from HRRR's profile), not from fires.
- MicroMet's speed weights are scaled to the domain's extremes, so its crest speed-up does not depend on hill height (A2 ratio
  1.00), its curvature slows every valley floor by the same 12 % whichever way the wind blows (C0, C90), and its diverting
  angle needs a slope, so a flat valley floor is never turned (C30: 30.0°). Not a candidate for valley fires; at most a
  baseline arm.
- Neither method can make a valley floor faster than the inflow at neutral, so neither can close Almeda's speed gap (MFR gusts
  34 kt against HRRR about 5 m/s, FAST-LOOP "Wind frame check"). That gap needs stratified or gust physics, not terrain weights.

## EC-S1 planted ember recovery (11 Dec): PASS 4/4
Synthetic town, planted embers gen 6e-5, sig_theta 0.35, p_ign 0.15, brands 8; start from the M5 priors; 24 BO tries
(gridzip bo_loop). Score (house bits + 1 - Jaccard): truth 0.3835, priors 0.5114 (rule 1 margin 0.128). Best try 12
scored 0.385 (rule 2: within 0.02 of truth) at gen 2.5e-5, sig_theta 0.384, p_ign 0.306, brands 10.7.
gen x p_ign = 0.85 x truth (rule 3, x1.6), sig_theta off by 0.034 (rule 4, 0.12).
Reading: the search finds the ember strength and fan width. It cannot split gen from p_ign (only their product), and
brands per house lands at 10.7 against 8, so the real-fire fit should tune the product and keep p_ign fixed.
The script's JSON write failed on a numpy bool after the run; results_embercal.json was rebuilt from the run log and
the write is fixed. Next: real-fire tuning with scripts/ember_cal.py (Camp, Tubbs, Eaton, Palisades), on Kyle's word.

## WUI-S1 town fuel map at 10 m (11 Dec): FAIL on (c); (a) and (b) pass
sandbox/wui.py, 8 seeds, 95 s. Strip 4 km time (median): SH5 20.6 min, SH7 31.3 (COR-S1 29.2, within 10 %: (a) passes),
SH9 24.7. Green turf/pasture fields: far burn 0 in every arm ((b) passes). 40 m meandering SH7 strip: 42.6 min at 10 m,
57.3 min when the same map is made blocky at 30 m (34 % slower), but the blocky strip never breaks (0 pieces lost, edge
or corner), so (c) fails: a 30 m grid slows a 40 m creek strip, it does not cut it. Strips narrower than a 30 m cell are
the ones a 30 m map can lose; not tested here.
Choice rule: Almeda strip fuel = SH7 (all arms are far faster than Almeda's whole-fire average, SH7 is the closest).
Two scene fixes before the full run, both from a one-seed smoke run, stated here: the ignition snaps to the nearest strip
cell (with the meander the nearest burnable cell was a green field), and continuity is counted as strip pieces (breaks4,
breaks8) because column coverage cannot see a corner-only staircase. Neither changed a pass line.
Reading for lever 1: the map's value is in which fuel sits where (green fields stop the far burn; the strip carries the
head), not in 10 m vs 30 m continuity for strips this wide. Next: build the Almeda map (needs LANDFIRE, NAIP/Sentinel
greenness and CDL from THE-COW, since the cloud is blocked), then a fast-loop row FL-WUI.
