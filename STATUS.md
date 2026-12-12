# FireSim — Model Development Status

Last Updated: 11 Dec 2026 (standard put in place; fire is the one model Kyle left running on 11 Dec, so its thread keeps
this file current)
Current Champion Commit: M5 on `claude/project-thread-duioh2` (tip 10c464f; FireSim 0.1.0)
Current Model Version: 0.1.0
Active Experiment: none (EXP-2026-008 finished 12 Dec ~17:10Z: FAIL 5 of 8; Almeda town fuel map overall 0.82 by area, green/dry and Bear Creek strip pass, orchard and woody miss; town hard surface is the main error; map not used by any run)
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
| Real fire perimeters | Limited | Low | blind fires: median overlap 0.20 vs 0.51 needed |
| Which houses burn | Limited | Low | blind: no better than chance where the model reached them; Camp AUC 0.675 |
| Valley wind downscaling (masscons) | Experimental | Low | WD-S1 7 of 8 (turning misses 0.4 deg); does not speed up valley floors |

## 3. Known Errors

- **FR-E1 Fire reach and size**: the model starts small and ends big; Eaton over-burns ~2x in every ember setting (not embers).
- **FR-E2 House ranking**: Almeda's house ranking runs backwards; town ground missed on 6 of 7 fires (compressor A14).
- **FR-E3 Wind**: HRRR runs 10-15 deg clockwise of stations at Almeda and gusts are under-read; not a frame bug (checked 11 Dec).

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

1. Finish EC-R1 (confirmation seeds), record it here and in REGISTRY.csv under an EXP id.
2. WS-1 station check (CPU, no fire run) before any downscaled-wind fire row.
3. Almeda WUI fuel map on THE-COW, then an FL-WUI fast-loop row.
4. A42 exam only after one candidate clears the fast loop and an independent verifier.

## 11. Agent Instructions

Read this file before modifying the model. Update after meaningful findings. Do not overwrite another agent's
findings. Do not claim validation without evidence. Every THE-COW job shows on SPARC Live.
