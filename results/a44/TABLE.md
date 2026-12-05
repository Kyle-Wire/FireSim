# A44: M5 + U1b (town cells burn as FM9, no embers onto them) against M5 on the seven fires

PROTOCOL-FIRE A43 step 5 / A44 (gridzip-lab `physics/PROTOCOL-FIRE.md`). **Exploration**: all seven fires were seen before; nothing here is a blind score.
Runs: the FREEZE command (model code 52a2c69) plus `--urban-fuel fm9n`, 8 seeds, one seed per run, CPU, 115-minute cap (`run.sh`). U1b: FBFM 91 cells whose LANDFIRE EVT is Developed-Low, -Medium or -Open Space burn as Anderson FM9 (hardwood litter, Moran et al. 2025's nearest stock model); embers cannot light those cells (FlamMap's convention). No fitted number. Scorer: `scripts/a44_score.py` (a copy of A41's).

## Keep rule (A43 step 5, fixed before any run; A44: unchanged)

- Median Jaccard at each fire's scored outline rises by at least 0.03: 0.407 -> 0.411 (+0.005). **not met** (median of per-fire changes: +0.010)
- Almeda burns more than 0 km2 in at least 6 of 8 seeds, median area ratio 0.33-3 at its scored outline: 8 of 8 seeds, ratio 15.87 (seed mean; per-seed areas are not saved for blind fires, but all 8 seeds' Jaccard is 0.05-0.06, so they burn alike). **not met**
- House part of A8 better on at least 4 of 7 fires: 3 of 7 (east_troublesome_2020, camp_2018, palisades_2025). **not met**
- Beside it (not in the rule): median house AUC 0.621 -> 0.761 (+0.140; median of per-fire changes +0.042).

**U1b is not kept.**

## Per fire

House part = bits per house / bits at the fire's own loss rate (lower is better; 1 = no better than the rate). Calibration fires: every labelled USGS point, fit outline = last in-window outline not from GeoMAC. Blind fires: population B, G3 outline.

| Fire | Kind | Houses (lost) | House part M5 | U1b | Change | AUC M5 | U1b | Change | Outline | Jaccard M5 | U1b | Change | Houses expected lost M5 / U1b | U1b seeds rerun / M5 seeds capped |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| marshall_2021 | calibration | 14194 (1196) | 0.671 | 1.130 | +0.459 | 0.879 | 0.878 | -0.001 | NASA FEDS 2.95 h | 0.445 | 0.511 | +0.066 | 1239 / 3232 | none / M5: none capped |
| east_troublesome_2020 | calibration | 5648 (618) | 1.622 | 1.544 | -0.078 | 0.530 | 0.571 | +0.041 | NASA FEDS 36.83 h | 0.407 | 0.411 | +0.005 | 73 / 80 | none / M5: none capped |
| almeda_2020 | blind | 14976 (2402) | 1.272 | 2.550 | +1.278 | 0.428 | 0.470 | +0.042 | NASA_FEDS_archive 17.25 h | 0.013 | 0.058 | +0.044 | 2126 / 10375 | none / M5: none capped |
| tubbs_2017 | calibration | 32832 (5185) | 0.911 | 1.037 | +0.127 | 0.811 | 0.857 | +0.046 | GeoMAC 42.98 h | 0.544 | 0.554 | +0.010 | 7408 / 11696 | none / M5: none capped |
| camp_2018 | calibration | 29948 (16493) | 1.140 | 0.982 | -0.159 | 0.765 | 0.773 | +0.008 | NASA FEDS 20.08 h | 0.432 | 0.442 | +0.010 | 10130 / 11236 | none / M5: none capped |
| eaton_2025 | blind | 65285 (9419) | 2.449 | 2.580 | +0.131 | 0.413 | 0.481 | +0.068 | Operational_Data_Archive_2025 4.8 h | 0.201 | 0.124 | -0.077 | 39168 / 44415 | none / M5: none capped |
| palisades_2025 | blind | 28700 (6845) | 1.430 | 1.137 | -0.294 | 0.621 | 0.761 | +0.140 | WFIGS_Daily_Perimeters_Public 20.03 h | 0.325 | 0.394 | +0.069 | 7344 / 12533 | none / M5: none capped |

## Burned area and houses lost, model against record

Area: model burned area at the scored outline's time (seed mean) over the mapped area of that outline (1 = right size; it says nothing about place, which Jaccard measures). Houses: the model's expected houses lost (sum of p) against the record's destroyed count, on the scored population (every labelled USGS point on calibration fires, population B on blind fires).

| Fire | Outline | Mapped km2 | Model km2 M5 / U1b | Area ratio M5 | U1b | Houses scored | Recorded lost | Expected lost M5 | U1b | Ratio M5 | U1b |
|---|---|---|---|---|---|---|---|---|---|---|---|
| marshall_2021 | NASA FEDS 2.95 h | 19.9 | 14.1 / 18.8 | 0.71 | 0.94 | 14194 | 1196 | 1239 | 3232 | 1.04 | 2.70 |
| east_troublesome_2020 | NASA FEDS 36.83 h | 741.1 | 374.3 / 378.6 | 0.51 | 0.51 | 5648 | 618 | 73 | 80 | 0.12 | 0.13 |
| almeda_2020 | NASA_FEDS_archive 17.25 h | 23.1 | 71.4 / 366.0 | 3.10 | 15.87 | 14976 | 2402 | 2126 | 10375 | 0.88 | 4.32 |
| tubbs_2017 | GeoMAC 42.98 h | 125.3 | 176.7 / 194.3 | 1.41 | 1.55 | 32832 | 5185 | 7408 | 11696 | 1.43 | 2.26 |
| camp_2018 | NASA FEDS 20.08 h | 331.1 | 448.5 / 459.9 | 1.35 | 1.39 | 29948 | 16493 | 10130 | 11236 | 0.61 | 0.68 |
| eaton_2025 | Operational_Data_Archive_2025 4.8 h | 5.3 | 16.7 / 28.4 | 3.17 | 5.39 | 65285 | 9419 | 39168 | 44415 | 4.16 | 4.72 |
| palisades_2025 | WFIGS_Daily_Perimeters_Public 20.03 h | 96.1 | 31.7 / 40.1 | 0.33 | 0.42 | 28700 | 6845 | 7344 | 12533 | 1.07 | 1.83 |

## Neighbours-lost, model against record (calibration fires; A40-correction diagnostic, untimed)

Share of buildings within 30 m the model lit (seed mean) against the share the record lost; Pearson over labelled buildings with a neighbour. Not computed on the blind fires (model buildings and records are different point sets there).

| Fire | M5 vs record | U1b vs record | M5 vs loss | U1b vs loss |
|---|---|---|---|---|
| marshall_2021 | +0.573 | +0.423 | +0.565 | +0.416 |
| east_troublesome_2020 | +0.040 | +0.066 | +0.040 | +0.064 |
| tubbs_2017 | +0.392 | +0.446 | +0.388 | +0.442 |
| camp_2018 | +0.565 | +0.617 | +0.553 | +0.605 |

## Disclosures

- Calibration M5 is the A35 M4 8-seed run with p = 0.7121 x lit share (as A35-A40); U1b runs were made with `--house-survival 0.7121`, so their p already holds S1.
- Blind M5 numbers are A38's stored scores; the U1b blind numbers come from the same `blind_score.score` with only the run folder changed and the seal check widened to allow the U1/U1b option files (firesim/urban.py, real.py, rothermel.py, data/urban_fuels.csv) and firesim/structures.py, checked and logged in `RUNLOG.md`.
- Area columns were added to the A44 scorer after the first scoring pass (the same lines A41's scorer has); the files were rescored whole and the other numbers did not change.
- "Median Jaccard rises" is read as the change between the two medians; the median of per-fire changes is shown beside them.
- Tubbs and Camp have no pre-fire outlines (A40); U1b runs on the model's buildings as M5 does (USGS points on calibration fires, Overture 2026 points on blind fires).
- run.sh reruns a seed whole when it ends without a result (the 115-minute cap included); the M5 runs kept a capped seed as a partial result. A rerun uses the same seed number and so the same random draws; only wall time differs. Every rerun and every capped M5 seed is in `RUNLOG.md` and in the last column above.
- No address, parcel or value in any output.
