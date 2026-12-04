# A41: M5 + N1 (research-shaped house-to-house step) against M5 on the seven fires

PROTOCOL-FIRE A41 (gridzip-lab `physics/PROTOCOL-FIRE.md`). **Exploration**: all seven fires were seen before; nothing here is a blind score.
Runs: the FREEZE command (model code 52a2c69) plus `--neighbour-kernel nist`, 8 seeds, one seed per run, CPU, 115-minute cap (`run.sh`). N1: an unlit house at edge distance d lights with chance 0.95 exp(-(d/9.6 m)^4), with the reach growing downwind above 4 m/s; the exponent 4 and the downwind growth are stated choices, not sourced constants. Scorer: `scripts/a41_score.py` (self-check: M5 scored through it equals A38's M5 exactly).

## Keep rule (fixed in A41 before any run)

- House part of A8 better with N1 on at least 5 of 7 fires: 3 of 7 (marshall_2021, eaton_2025, palisades_2025). **not met**
- Median house AUC rises by at least 0.05: 0.621 -> 0.688 (+0.067). **met** (median of per-fire changes: +0.002)
- Median Jaccard at each fire's scored outline falls by no more than 0.02: 0.407 -> 0.407 (+0.000). **met** (median of per-fire changes: +0.000)

**N1 is not kept.**

## Per fire

House part = bits per house / bits at the fire's own loss rate (lower is better; 1 = no better than the rate). Calibration fires: every labelled USGS point, fit outline = last in-window outline not from GeoMAC. Blind fires: population B, G3 outline.

| Fire | Kind | Houses (lost) | House part M5 | N1 | Change | AUC M5 | N1 | Change | Outline | Jaccard M5 | N1 | Change | Houses expected lost M5 / N1 | N1 seeds rerun / M5 seeds capped |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| marshall_2021 | calibration | 14194 (1196) | 0.671 | 0.657 | -0.014 | 0.879 | 0.890 | +0.012 | NASA FEDS 2.95 h | 0.445 | 0.430 | -0.016 | 1239 / 1457 | none / M5: none capped |
| east_troublesome_2020 | calibration | 5648 (618) | 1.622 | 1.641 | +0.019 | 0.530 | 0.524 | -0.007 | NASA FEDS 36.83 h | 0.407 | 0.407 | +0.000 | 73 / 66 | none / M5: none capped |
| almeda_2020 | blind | 14976 (2402) | 1.272 | 1.316 | +0.044 | 0.428 | 0.430 | +0.002 | NASA_FEDS_archive 17.25 h | 0.013 | 0.011 | -0.003 | 2126 / 1908 | none / M5: none capped |
| tubbs_2017 | calibration | 32832 (5185) | 0.911 | 1.023 | +0.113 | 0.811 | 0.756 | -0.055 | GeoMAC 42.98 h | 0.544 | 0.539 | -0.005 | 7408 / 6787 | none / M5: none capped |
| camp_2018 | calibration | 29948 (16493) | 1.140 | 1.276 | +0.135 | 0.765 | 0.756 | -0.010 | NASA FEDS 20.08 h | 0.432 | 0.449 | +0.016 | 10130 / 9556 | none / M5: none capped |
| eaton_2025 | blind | 65285 (9419) | 2.449 | 2.251 | -0.198 | 0.413 | 0.459 | +0.046 | Operational_Data_Archive_2025 4.8 h | 0.201 | 0.202 | +0.001 | 39168 / 35308 | s2 capped at h63.7, rerun, s6 failed, rerun / M5: none capped |
| palisades_2025 | blind | 28700 (6845) | 1.430 | 1.298 | -0.133 | 0.621 | 0.688 | +0.067 | WFIGS_Daily_Perimeters_Public 20.03 h | 0.325 | 0.327 | +0.002 | 7344 / 5259 | none / M5: none capped |

## Burned area and houses lost, model against record

Area: model burned area at the scored outline's time (seed mean) over the mapped area of that outline (1 = right size; it says nothing about place, which Jaccard measures). Houses: the model's expected houses lost (sum of p) against the record's destroyed count, on the scored population (every labelled USGS point on calibration fires, population B on blind fires).

| Fire | Outline | Mapped km2 | Model km2 M5 / N1 | Area ratio M5 | N1 | Houses scored | Recorded lost | Expected lost M5 | N1 | Ratio M5 | N1 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| marshall_2021 | NASA FEDS 2.95 h | 19.9 | 14.1 / 16.0 | 0.71 | 0.81 | 14194 | 1196 | 1239 | 1457 | 1.04 | 1.22 |
| east_troublesome_2020 | NASA FEDS 36.83 h | 741.1 | 374.3 / 373.4 | 0.51 | 0.50 | 5648 | 618 | 73 | 66 | 0.12 | 0.11 |
| almeda_2020 | NASA_FEDS_archive 17.25 h | 23.1 | 71.4 / 89.1 | 3.10 | 3.86 | 14976 | 2402 | 2126 | 1908 | 0.88 | 0.79 |
| tubbs_2017 | GeoMAC 42.98 h | 125.3 | 176.7 / 177.8 | 1.41 | 1.42 | 32832 | 5185 | 7408 | 6787 | 1.43 | 1.31 |
| camp_2018 | NASA FEDS 20.08 h | 331.1 | 448.5 / 435.8 | 1.35 | 1.32 | 29948 | 16493 | 10130 | 9556 | 0.61 | 0.58 |
| eaton_2025 | Operational_Data_Archive_2025 4.8 h | 5.3 | 16.7 / 17.1 | 3.17 | 3.25 | 65285 | 9419 | 39168 | 35308 | 4.16 | 3.75 |
| palisades_2025 | WFIGS_Daily_Perimeters_Public 20.03 h | 96.1 | 31.7 / 31.8 | 0.33 | 0.33 | 28700 | 6845 | 7344 | 5259 | 1.07 | 0.77 |

## Neighbours-lost, model against record (calibration fires; A40-correction diagnostic, untimed)

Share of buildings within 30 m the model lit (seed mean) against the share the record lost; Pearson over labelled buildings with a neighbour. Not computed on the blind fires (model buildings and records are different point sets there).

| Fire | M5 vs record | N1 vs record | M5 vs loss | N1 vs loss |
|---|---|---|---|---|
| marshall_2021 | +0.573 | +0.603 | +0.565 | +0.595 |
| east_troublesome_2020 | +0.040 | +0.019 | +0.040 | +0.019 |
| tubbs_2017 | +0.392 | +0.329 | +0.388 | +0.326 |
| camp_2018 | +0.565 | +0.532 | +0.553 | +0.521 |

## Disclosures

- Calibration M5 is the A35 M4 8-seed run with p = 0.7121 x lit share (as A35-A40); N1 runs were made with `--house-survival 0.7121`, so their p already holds S1.
- Blind M5 numbers are A38's stored scores; the N1 blind numbers come from the same `blind_score.score` with only the run folder changed and the seal check widened to allow `firesim/structures.py` (the N1 option) and, from 4 Dec, the U1 option files (firesim/urban.py, real.py, rothermel.py, data/urban_fuels.csv; unused by the A41 command, checked and logged in `RUNLOG.md`). Eaton seeds 6-7 and all Palisades seeds were run at a commit carrying that code.
- "Median AUC rises" and "median Jaccard falls" are read as the change between the two medians; the median of per-fire changes is shown beside them.
- Tubbs and Camp have no pre-fire outlines (A40); N1 runs on the model's buildings as M5 does (USGS points on calibration fires, Overture 2026 points on blind fires).
- run.sh reruns a seed whole when it ends without a result (the 115-minute cap included); the M5 runs kept a capped seed as a partial result. A rerun uses the same seed number and so the same random draws; only wall time differs. Every rerun and every capped M5 seed is in `RUNLOG.md` and in the last column above.
- No address, parcel or value in any output.
