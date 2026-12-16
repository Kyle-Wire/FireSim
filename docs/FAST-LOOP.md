# Fire fast loop (project rule 10, two-speed testing; Kyle 8 Dec 2026)

Small, quick, many. Each fix sits behind a switch (off = M5 bit-identical) and is scored in hours on spent DEV fires only.
Keep a fix only on a positive signal. A modest held-out check comes only when a candidate clearly wins; the full final
exam (A42 TEST 10 + SEALED) comes only when we are ready to pin a model. CPU (THE-COW) or AWS only; the GPU stays with flood.

## Fast set
Almeda 2020 (target: house AUC 0.41-0.45, backwards in every variant so far), with Marshall 2021 and East Troublesome 2020
as controls. 4 seeds (0-3), paired with M5's own seeds 0-3, A41 scorer + R-QA, S1 (s = 0.7121). Almeda ~6 min CPU per seed.

## One-line pass rule (written before each fix runs)
PASS = Almeda house AUC up >= 0.05 on M5 (same seeds), and Marshall and East Troublesome house bits not worse by > 0.005,
and no fire's area ratio moves by more than x1.25.

## Log (one line per fix, newest last)
| id | date | fix (switch) | Almeda AUC (M5 -> fix) | controls | verdict |
|---|---|---|---|---|---|
| FL0 | 8 Dec | diagnostic only: why Almeda ranks backwards (saved runs, no new runs) | - | - | - |
| FL1 | 8 Dec | --wind-scale 1/0.85 (HRRR runs 0.85x MFR ASOS at Almeda) | 0.437 -> 0.417 (seeds alive 1 -> 1; area x2.16) | Marshall bits +0.045 (worse, area x1.29); ET bits -0.258, AUC 0.52 -> 0.71 (better, area x1.31) | **FAIL** (but ET's under-spread improves a lot) |
| FL4 | 8 Dec | scoring only (A56 menu): each house's lit share = mean over scored house rows within 50 m; M5 seeds 0-3 vs raw. Rule: the one-line rule (area cannot move) | 0.437 -> 0.356 | Marshall bits -0.022 (better), ET -0.0001 | **FAIL** (house bits better: Almeda -0.098) |
| FL2 | 8 Dec | --ign-snap 500: when the ignition cell is non-burnable (FBFM40 < 101) or its 8-connected burnable patch has < 20 cells (1.8 ha; Almeda: an FBFM 183 cell in a 2-cell patch inside town), start at the nearest 30 m cell within 500 m whose patch has >= 20 cells (ties: first in row order); else unchanged. Perimeter not used. Also logged: seeds leaving the start cell. Rule: the one-line rule | 0.437 -> 0.439 (seeds alive 1 -> 4; area x4.18, all 4 seeds 557-591 km2 vs 11 km2 final) | Marshall, ET unchanged (ignition not moved; bit-identical) | **FAIL** (start fixed, runaway remains: Almeda bits 0.857 -> 1.504) |
| FL3 | 8 Dec | --creek-fuel 30: FBFM 91 (NB1 urban; not 98 water or 99 barren) cells within 30 m of a named NHD stream/river flowline (FType 460 with a GNIS name; switched from FL0's DEM channels when the NHD download landed, before any FL3 run; --creek-lines dem keeps the DEM rule) burn as SH5 (145) where EVT in the cell or its 8 neighbours is riparian or shrub, TU5 (165) where that EVT is tree (EVT_LF Tree), else unchanged; cells changed printed per fire. Rule: the one-line rule | 0.437 -> 0.435 (seeds alive 1 -> 1; area x1.12; cells changed: Almeda 4,036, Marshall 651, ET 761) | Marshall bits -0.018 (AUC 0.855 -> 0.865), ET -0.015 (AUC 0.516 -> 0.531): both better | **FAIL** on Almeda; a positive signal on both controls |
| FL2+3 | 8 Dec | both switches, only if FL2 passes or raises Almeda's seeds alive. Rule: the one-line rule | 0.437 -> 0.464 (seeds alive 1 -> 4; area ratio 1.65 -> 7.40, x4.48; seeds 566-700 km2 vs 11 km2 final; bits 0.857 -> 1.491) | same as FL3 (ignition not moved): Marshall -0.018, ET -0.015 | **FAIL** (AUC up 0.026 < 0.05; the start lives but the runaway is not held to the corridor) |
| FL7 | 10 Dec | compressor step of the corridor lead (no build, scoring only): gridzip-lab PROTOCOL-FIRE A57/A57a, `scripts/fl7_corridor.py`, corridor terms vs density on 250 m cells of all seven DEV fires; self-test PASS 4/4. Rule: A57 lead rule (named pooled, transfers, same sign on >= 5 of 7 fires) | not a run | noise twin FAILED (named contrast, valley_floor); HRRR wind blank on all fires (coordinate bug) | **NOT VALID**; no lead |
| FL7b | 10 Dec | FL7 again under A57b (HRRR point fixed, searched within fire), gridzip-lab 0d667f1, `results/fl7_corridor_b/`; self-test PASS. Rule: A57 lead rule | not a run; Almeda alone names no term | checks PASS (planted found; noise twin names only contrast, which the real read also names). Pooled names: contrast, valley_floor (negative on 7 of 7 fires); does not transfer held out | **NO LEAD**: valley_floor keeps its sign but fails transfer |
| FL9 | 10 Dec | --ag-green runs/a47_green/<fire>.npz (AG1, sandbox COR-S2 PASS 3/3, lead FL8): cells whose LANDFIRE 2016 EVT has EVT_PHYS "Agricultural" (LF16_EVT_200.csv; all 46 codes of that group, aquaculture included; present on these fires: 7960 orchard, 7961 vineyard, 7964 row crop, 7965 close-grown crop, 7966 fallow/idle, 7967 pasture and hayland, 7968 wheat (Western Cool Temperate); Camp also 7980-7987 (Western Warm Temperate)) and that A47's pre-fire Landsat map reads as green (curing < 20 %, A52 F2's cutoff, read the same way: rows flipped, clear land readings only; chosen before any house or perimeter was read) carry A47's live-green moisture (green_moist 1.2/1.2) and take no ember ignitions (LF1b, p_ign_green 0). Green ag: Almeda 31.4 of 349.5 km2, Camp 56.0 of 350.6, Marshall 0.0 of 50.1, ET 0.0 of 70.6. Off = M5 bit for bit. Rule: the one-line rule | no AG1 run yet | off-switch check: Marshall seed 0 bit-identical to M5. Compressor A58 (`results/ag1/`): planted ag_green NOT recovered, so the read is not valid; no lead; tiled check finds no green-farmland term (family p >= 0.88) | **WAITING** (no 4-seed runs). By mistake the runner also ran 12 seeds with no switch (an empty FIRES falls back to all three fires); kept as runs/fastloop/FL9/<fire>/M5_noswitch_reruns, not AG1 results |
| FL10 | 11 Dec | Almeda only: start at the reported place, not the WFIGS point (`results/fl8_almeda_runaway/REFERENCE_CHECK.md`: WFIGS lies about 1.6 km from it). A test copy of the config, `results/fastloop/FL10/almeda_2020_origin.json` (42.2120, -122.7141, street level, source inside; Jackson County after-action review 1 Jun 2021 p. B-1 logs the first report, 11:04 AM, on Almeda Dr); the default config is unchanged; start time stays 18:00Z. The cell is FBFM 91 (not burnable), so both variants use FL2's `--ign-snap 500`: 60 m to the nearest patch of >= 20 burnable cells (FBFM 121). FL10a = M5 + snap; FL10b = M5 + snap + `--creek-fuel 30 --creek-lines nhd`. Seeds 0-3, paired with M5 seeds 0-3; FL10a against FL2 and FL10b against FL2+3 isolate the start, since M5's own start mostly dies. Report: seeds alive, AUC, house bits, area ratio against WFIGS final (11.1 km2) and FEDS 17.25 h (23.1 km2), burned km2 at 6 h and 12 h (real fire about 4 km2 at 5.5 h per press reports in sandbox/CASES.md; FEDS shows 15.5 km2 at 4.15 h, from 375 m pixels, so the two disagree). Rule, per variant: the one-line rule's Almeda parts (AUC up >= 0.05 on M5; area ratio against FEDS 17.25 h within x1.25 of M5's). Controls do not move: their start and fuels are untouched by the config, and the creek-fuel control numbers are FL3's | | | **PAUSED** 11 Dec 02:05Z on Kyle's word ("pause any runs"): no seed finished. FL10a seed 0 was stopped at about hour 14 of 72 and is kept as `seed0_unfinished_paused` (log only, not a result); FL10b not started. To go on, remove ~/firesim_ws/fastloop_pause and run runs/fl10.sh. Before the pause: started on Kyle's yes 01:50Z ("okay go for it, but check on the ideas first before running and integrate those if they help"). Ideas checked: fire shape (LB1) failed its sandbox LB-S1, AG1 has no valid lead, FL5 would feed the runaway; none added. Area clause as amended, against FEDS 17.25 h (M5: 2.70) |
| FL12 | 11 Dec | `--ag-mask`: every cell whose LANDFIRE 2016 EVT is in EVT_PHYS "Agricultural" (FL9's 46 codes) becomes FBFM 93, non-burnable, green or not, so it neither spreads fire nor takes embers; houses on it can still light. Applied after creek fuel, before the snap. Burnable farmland masked: Almeda 337.5 km2, Camp 196.7, East Troublesome 69.9, Marshall 29.9. Runs, 4 seeds each: Almeda from FL10's start with creek fuel (against FL10b); Marshall and East Troublesome with creek fuel (against FL3); Camp, mask only (against M5), reported, not in the rule. Known side effect, seen before any run: on Almeda the mask cuts the start's patch below 20 cells, so the snap goes 216 m instead of 60 m. A blunt mask: irrigated or not, real farmland can burn. Rule: the one-line rule with the amended Almeda area clause | | | **CANCELLED for now** (Kyle's pause, 11 Dec); never run. Code is on a local side branch, not in this one; a restart needs Kyle's yes (about 3 to 4 h CPU) |
| EC-R1 | 11 Dec | Ember tuning on real fires (gen, d_med, sig_theta, brands; p_ign held), rule in the section EC-R1 below | | | **STARTED** 02:42Z at 7aec255, CPU, pinned worktree. Evaluation 1 = M5: score 1.910 (Camp 2.631, Tubbs 0.665, Eaton 2.425, Palisades 1.918), 41 min; its Eaton and Palisades seeds equal the saved M5 seeds to hour 16.7. Record: results/ember_cal/run1/tried.json |
| EXP-2026-006 | 12 Dec | EC-R1 #17 embers (gen 2.76e-5, d_med 397, sig_theta 0.063, p_ign 0.3, brands 56.5) via --params, seeds 0-3, 7aec255. Rule: the one-line rule, ET area may move toward 1 (amendment in the proposal) | 0.437 -> 0.440 (seeds alive 1 -> 1; area 1.65 -> 3.37, x2.04) | Marshall bits +0.184 (worse; AUC 0.855 -> 0.786, area x1.37); ET bits -0.271, AUC 0.52 -> 0.70 (better; area 0.45 -> 0.60) | **FAIL** (`results/fastloop/EXP006/score.json`); #17 not kept |
| FL6a | 10 Dec | scoring only, Protocol 37 lead (house model too flat, dense blocks lose more): DENS2 `p = min(1, S1·lit·((1+n100)/(1+median n100))^β)`, n100 = model buildings within 100 m; β tuned by BO (8 tries, [-0.5, 2]) on Camp, Tubbs, Eaton, Palisades (8 seeds), never on the fast set; off (β=0) = M5 bit for bit. `scripts/fl6_density.py`, self-test PASS 4/4. Rule: the one-line rule (area cannot move) | 0.437 -> 0.504 (β = 0.062; tuning fires 1.0741 -> 1.0723 bits) | Marshall bits -0.0011, ET -0.0021 (both better) | **PASS** by the rule; Almeda still a coin flip; tuning gain tiny |
| FL6b | 10 Dec | scoring only, same lead: DENS1 house-to-house exposure `p = 1-(1-S1·lit)·exp(-κ·Σ S1·lit_j·e^(-d/λ))` over model buildings within 100 m; κ [0.05, 5], λ [5, 50] m tuned the same way; compressor (gridzip-lab FIRE_HOUSE_DENS) on 250 m cells at off and at each best. Rule: the one-line rule | 0.437 -> 0.519 (κ = 0.050 at the range floor, λ = 28.9 m) | Marshall bits -0.0029 (AUC 0.855 -> 0.883), ET +0.0002 | **PASS** by the rule, but the tuning fires got worse (1.0741 -> 1.1085 bits): BO sat on κ's floor, so the tuning set prefers off. Compressor at off names contrast, dens100, cell_n; no transfer across folds |
| EXP-2026-030 | 16 Dec | H3o `--hold-op 6` on M5 (held edge from the first 06:00 local mean solar >= 12 h after ignition), seeds 0-3, c978737, one thread. Rule: the one-line rule, ET area ratio >= 0.35 | not run (Almeda inputs missing on THE-COW) | ET bits +0.021 (0.8245 -> 0.8451), AUC 0.516 -> 0.500, area 0.447 -> 0.362; Marshall not run (inputs missing; unchanged by construction) | **FAIL** (ET); H3o dropped |

## Queue ideas (not yet run)
- FL5 fire-induced indraft (idea from Coen's CAWFE work: Clark, Coen and Latham 2004, IJWF 13:49-64; Coen 2013 NCAR/TN-500+STR; Coen, Schroeder and Quayle 2018, Atmosphere, Tubbs). Boost the head-fire wind by an amount that grows with fireline intensity, behind a switch. Ideas only: no code taken, and the licence is unchecked. Run it after FL2/FL3, because it may feed Almeda's runaway seeds.

## Order for every new fix (Kyle, 10 Dec 2026)
Research -> compressor terms (gridzip-lab physlib) -> sandbox case with the answer fixed first -> only then real-fire runs.
Test places are picked for the problem being fixed, not the same three fires every time.

Next lead: keeping the fire in the valley/road corridor. Burned Almeda houses sit along I-5 and Bear Creek, and
I-5 distance alone ranks them at AUC 0.865.
1. Research: how the Almeda, Tubbs (Coffey Park across US-101) and Camp fires ran along road and creek corridors (official
   reports, NIST/IBHS case studies), and how other models treat linear corridor fuels and down-valley wind.
2. Compressor: corridor terms (distance to primary road, to a named stream, valley-floor height, down-valley wind alignment)
   searched against Almeda's house misses and the cell misses, held out across fires.
3. Sandbox: a valley-corridor scene (town on a valley floor with a brushy creek strip and a highway verge, wind down-valley),
   with the expected answer written first.
4. Real fires: corridor fires only. Almeda plus Tubbs (Coffey Park), 4 seeds paired, with the one-line rule.

### Rule amendment (10 Dec 2026, 9:10 PM ET, before any LB arm, FL10 or FL11 is scored)
For Almeda, the over-spread target, the area ratio may move toward 1 freely. It fails only if it moves away from 1 by
more than x1.25, or if it falls below 1/1.25. The controls (Marshall, East Troublesome) keep the x1.25 band either way.
This applies to FL10's area clause against FEDS 17.25 h as well.

### FL11 (diagnostic only, no pass/fail; written 10 Dec 2026, 9:10 PM ET, before reading)
On the saved M5 and FL2+3 Almeda seeds 0-3, score AUC, house bits and burned area at FEDS 17.25 h (roughly when the real
fire stopped running) as well as at the final hour. No new runs. The scoring hour was chosen after FL8 showed 69 % of the
over-burn arrives after hour 12, so this read only measures how much of the miss comes from the fire refusing to stop.

**FL11 result (11 Dec 2026).** `scripts/fl11_hours.py`, `results/fastloop/FL11/score.json`. House times are each seed's own
ignition times. The 72 h column equals the saved scores exactly. M5's per-seed times come from the FL9 no-switch reruns, which
equal the saved M5 seeds 0-3 (arrival and lit houses).

| | M5, 17.25 h | M5, 72 h | FL2+3, 17.25 h | FL2+3, 72 h |
|---|---|---|---|---|
| House AUC | 0.482 | 0.437 | 0.482 | 0.464 |
| House bits (mean-rate guess: 0.635) | 0.836 | 0.857 | 1.446 | 1.491 |
| Expected houses lost (2,402 recorded) | 1,889 | 2,091 | 8,188 | 8,430 |
| Burned km2, mean of 4 seeds | 62 | 137 | 298 | 635 |
| Area against FEDS 17.25 h (23.1 km2) | 2.70 | 5.96 | 12.9 | 27.5 |
| Area against WFIGS final (11.1 km2) | 5.62 | 12.4 | 26.8 | 57.2 |

Reading: refusing to stop explains about half of FL2+3's burned area, but almost none of its house miss: 97 % of the expected
house loss is already there at 17.25 h, and AUC stays a coin flip at every hour read (6, 12, 17.25, 72). M5 has one live seed
of four, so its means are a quarter of one fire. The scorer's own area ratio (1.65 and 7.40) is the geometric mean over the
4.15 h and 17.25 h outlines, so it is not the same number as the rows above; FL10's clause uses the 17.25 h row (M5: 2.70).

### Wind frame check (11 Dec, cloud, code read only)
The THE-COW read said the Almeda model fire sits about 16 degrees right of FEDS and that the LANDFIRE grid is turned
16 degrees from true north there. Checked whether the 16 degrees is a wind-frame bug. It is not, in the model code:
scripts/fetch_hrrr.py turns HRRR grid-relative u/v to true east/north with conv = atan2(-dx, dy) from the file's own
CRS (algebra checked: a grid wind along true north comes out (0, 1), along true east (1, 0)); firesim/real.py turns
true east/north back to the LANDFIRE grid with weather.to_grid, the exact inverse. Open point: the read scripts
(fl8_almeda_runaway.py line 75, fl8_reference.py line 39) take compass bearings in LANDFIRE grid coordinates
("rows run north"), which there differ from true bearings by about 16 degrees. Before treating the lean as real,
recompute it with every bearing turned to true north (or every bearing left in grid coordinates, FEDS included).

### EC-R1: ember tuning on real fires (rule fixed 11 Dec 2026, 02:50Z, before any evaluation)
Kyle, 02:40Z: "Go for it" (to the coordinator's ask to start the tuning, 13 to 20 h). `scripts/ember_cal.py`, p_ign held at 0.3 (EC-S1). Seen before: M5 and
U1b on all four tune fires, and `results/ember_cal/check.json`. FL10 and FL12 stay paused.
- **Search:** 18 settings of gen, d_med, sig_theta and brands, M5's first; Camp, Tubbs, Eaton, Palisades, seeds 0-1, first 17 h.
- **Pick** (`ember_cal.py best`): among settings with no capped fire and a mean |ln area ratio| at most ln 1.25 above M5's, the lowest score by the
  optimiser's smoothed mean. The area clause is there because burning everything scores well on Camp.
- **Candidate** only if its own score beats M5's by at least 0.09 (about two standard deviations of seed luck).
- **Confirmation:** M5 and the pick once more on seeds 2-3 (the last 2 of the 20 evaluations). It must beat M5 there too, by at least 0.045, with the same area
  clause; otherwise the gain is called seed luck and dropped.
- A confirmed pick is still only fitted on fires we had seen. It then goes to the fast loop's own fires (Marshall, East Troublesome, Almeda) under the
  one-line rule, on Kyle's separate yes. M5 does not change before that.
- A best value on the edge of its range is reported as a sign the number is making up for something else (fuel near towns or wind).

Wind direction against stations (saved runs, whole-run means, 11 Dec): no 16 degree rotation bug. With a grid turn of 13 to 16 degrees, the model's direction is within 4
degrees of BUR, VNY, LAX and STS. On Almeda it is 10 to 15 degrees to the right of four of five stations (MFR 15, 3S8 15, ARFO3 15, BUCO3 10; SQFO3 18 to the left).
The pace read's lean was taken in one frame throughout (grid: model burn 344-345, FEDS 328), so the frame note above does not explain it.

### WS-1 station check for downscaled wind (lever 3; rule fixed 11 Dec 03:58Z, before any scoring)
No fire run. Stations already in the configs of Almeda (MFR, 3S8, ARFO3, BUCO3, SQFO3 and other RAWS in the box), Marshall
and East Troublesome; every hour of each fire window. Arms: HRRR; HRRR x 1.175 (FL1); MicroMet; masscons with stability
weight alpha_v in {1, 2, 3}. RAWS (6.1 m) and ASOS (10 m) scored apart, never pooled into one number.
Measures per station, the station as the unit: speed bias, vector RMSE, mean direction error (signed).
alpha_v is picked on these DEV stations (lowest pooled vector RMSE) and fixed before any fire score.
Pass (masscons at the picked alpha_v vs HRRR): pooled vector RMSE down >= 10 % in each station type, no station type
worse, and Almeda's signed direction error (HRRR now 10-15 deg clockwise at 4 of 5 stations) shrinks by >= 5 deg at 3 of
those 4. Compressor first: terrain-exposure terms (crest 2h/L, Sx, curvature, valley-axis alignment) go to gridzip-lab
and are run on the HRRR residuals before alpha_v is chosen. Then, on Kyle's word, a fast-loop row with --wind-down masscons.
