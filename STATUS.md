# FireSim — Model Development Status

Last Updated: 11 Dec 2026 (standard put in place; fire is the one model Kyle left running on 11 Dec, so its thread keeps
this file current)
Current Champion Commit: M5 on `claude/project-thread-duioh2` (tip 10c464f; FireSim 0.1.0)
Current Model Version: 0.1.0
Active Experiment: EC-R1 ember tuning on real fires (CPU, THE-COW, pinned worktree at 7aec255; started 02:42Z 11 Dec)
Current Development Priority: Kyle's levers #1-3 (town fuel map, ember tuning, valley wind), then the A42 exam only when a candidate is ready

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

WUI fuel map (Bear Creek prototype tile; Almeda map to build on THE-COW: cloud blocks LANDFIRE/MRLC/NAIP); WS-1 station
check rule fixed, not run; licences: 2009 DOGAMI lidar licence unnamed, ODbL footprints would make a published fuel map share-alike (Kyle to rule).

## 5. Active Experiments

| ID | Hypothesis | Stage | Owner | Status |
|---|---|---|---|---|
| EC-R1 (pre-standard) | tuning ember generation, distance and fan on 4 tune fires beats M5 by ≥ 0.09 without worse area | T4 (CPU search) | fire thread | running; at 13 of 18 best 1.81 vs M5 1.91, confirmation on seeds 2-3 pending |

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
