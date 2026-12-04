# A45 step 1: which readings of a 30 m cell say where M5's spread went wrong?

Exploration, no model change. Saved A41 M5 runs (8 seeds) on the seven fires, at the outline A41 scored. One row per (30 m cell, seed): over side y = 1 over-burned / 0 agreed among the cells the seed burned; miss side y = 1 missed / 0 agreed among the mapped cells. So each cell counts once per seed: its weight is its seed-mean burn probability. At most 10,000 rows per side per fire (seeded draw). Tables: FireSim `scripts/a45_cell_tables.py`. Search: gridzip-lab `physics/fire_a45.py` (Bernoulli code, fire constants, no offset, 19 within-fire permutation nulls, 30 block-bootstrap re-searches on 3 km blocks, leave-one-fire-out held-out bits). Terms: gridzip-lab `physlib/terms.py` SPREAD_A45 (formula, meaning and source each). z0: WRF v4.6.1 VEGPARM.TBL MODIS Z0MAX by LANDFIRE EVT lifeform (`docs/sources/wind/wrf_vegparm_modis_z0.txt`).

Lead rule (A45, as written): lowers held-out bits on at least 5 of 7 fires and keeps its sign on at least 5 of 7; counted only if the planted check and noise twin pass. 'Named' (pooled winner, bootstrap >= 0.5, bits saved above the null maximum) is shown beside it.

## Cells per fire (seed-mean burn probability >= 0.5 for the km2; shares per seed)

| Fire | Outline | Mapped km2 | Model km2 | Over-burned km2 | Missed km2 | Agreed km2 | Over share per seed | Missed share per seed | Burned via spots per seed |
|---|---|---|---|---|---|---|---|---|---|
| marshall_2021 | NASA FEDS 2.95 h | 19.9 | 14.5 | 4.0 | 9.3 | 10.6 | 0.25 | 0.47 | 0.93 |
| east_troublesome_2020 | NASA FEDS 36.83 h | 741.1 | 369.6 | 50.8 | 422.4 | 318.8 | 0.14 | 0.56 | 0.46 |
| almeda_2020 | NASA_FEDS_archive 17.25 h | 23.1 | 0.0 | 0.0 | 23.1 | 0.0 | 0.99 | 0.83 | 0.25 |
| tubbs_2017 | GeoMAC 42.98 h | 125.3 | 176.4 | 69.9 | 18.8 | 106.5 | 0.40 | 0.15 | 0.96 |
| camp_2018 | NASA FEDS 20.08 h | 331.1 | 440.3 | 206.9 | 97.7 | 233.4 | 0.48 | 0.29 | 0.98 |
| eaton_2025 | Operational_Data_Archive_2025 4.8 h | 5.3 | 16.5 | 12.8 | 1.6 | 3.6 | 0.78 | 0.30 | 0.87 |
| palisades_2025 | WFIGS_Daily_Perimeters_Public 20.03 h | 96.1 | 31.8 | 0.4 | 64.7 | 31.4 | 0.01 | 0.67 | 0.82 |

## Over-burned against agreed (cells the model burned)

- Planted check (wind_arrival +0.8 per sd on camp_2018): pooled winner ['wind_arrival', 'wind_window'], refit on the fire alone 0.80 per sd. **pass**.
- Noise twin (every reading shuffled within each fire): pooled winner []. **pass**.
- Pooled winner: ['wind_window', 'fuel_shrub', 'spot_origin', 'rh_arrival', 'rh_window']; bits saved 0.0784 per reading; null max 0.0000.

| Term | Coef | Bootstrap | Named | Keeps sign (of 7) | Lowers held-out bits (of 7) | **Lead** | Held-out change, bits per cell (- = helps): mars, ET, alme, tubb, camp, eato, pali |
|---|---|---|---|---|---|---|---|
| wind_arrival | - | 0.43 | no | 5 | 5 | **lead** | -0.082, +0.660, -0.268, -0.121, -0.120, +0.656, -0.130 |
| roughness | - | 0.00 | no | 5 | 5 | **lead** | -0.012, +0.162, -0.030, +0.008, -0.015, -0.009, -0.111 |
| slope | - | 0.00 | no | 5 | 5 | **lead** | +0.020, -0.001, -0.044, -0.003, +0.040, -0.034, -0.046 |
| wind_window | -2.592 | 0.80 | yes | 6 | 4 | **no** | -0.055, +1.342, -0.079, +0.586, -0.093, +1.434, -0.512 |
| wind_window_x_roughness | - | 0.37 | no | 5 | 4 | **no** | +0.000, -0.054, -0.162, +0.010, +0.016, -0.006, -0.031 |
| diurnal | - | 0.10 | no | 5 | 4 | **no** | -0.026, -0.079, +0.014, +0.025, -0.013, -0.018, +0.113 |
| ign_distance | - | 0.17 | no | 5 | 4 | **no** | -0.033, +0.026, -0.211, -0.020, +0.002, +0.431, -0.150 |
| canopy_cover | - | 0.40 | no | 4 | 4 | **no** | -0.029, +0.157, -0.035, +0.052, -0.014, +0.012, -0.117 |
| fuel_grass | - | 0.03 | no | 4 | 4 | **no** | +0.052, -0.032, -0.052, -0.004, +0.065, +0.001, -0.035 |
| fuel_timber | - | 0.00 | no | 4 | 4 | **no** | -0.011, +0.135, -0.005, +0.009, +0.021, -0.008, -0.030 |
| rh_window | -0.439 | 0.80 | yes | 4 | 4 | **no** | -0.024, -0.312, -1.402, -0.008, +0.102, +1.533, +0.397 |
| fuel_slash | - | 0.00 | no | 0 | 4 | **no** | -0.000, -0.000, +0.000, -0.000, +0.000, +0.000, -0.000 |
| fuel_shrub | -1.413 | 0.60 | yes | 5 | 3 | **no** | +0.057, +0.127, -0.252, +0.006, -0.033, +0.120, -0.338 |
| spot_origin | -1.502 | 0.50 | yes | 4 | 2 | **no** | -0.012, +0.159, +0.090, +0.023, +0.014, -0.004, +0.028 |
| wind_x_developed | - | 0.00 | no | 6 | 1 | **no** | +0.003, -0.001, +0.002, +0.001, +0.000, +0.007, +0.001 |
| rh_arrival | +0.166 | 0.80 | yes | 5 | 1 | **no** | +0.125, +0.268, +0.681, +0.036, +0.056, -0.254, +0.130 |
| wind_x_roughness | - | 0.00 | no | 4 | 1 | **no** | +0.000, +0.005, -0.003, +0.010, +0.021, +0.009, +0.001 |
| fuel_urban | - | 0.00 | no | 4 | 1 | **no** | +0.000, -0.001, +0.001, +0.000, +0.003, +0.005, +0.001 |

Each fire alone (winner and coefficients):

| Fire | Winner | Coefficients |
|---|---|---|
| marshall_2021 | wind_window, spot_origin, rh_window, diurnal, ign_distance | wind_window -12.52, spot_origin +3.34, rh_window -8.20, diurnal +8.99, ign_distance -17.60 |
| east_troublesome_2020 | roughness, spot_origin, rh_arrival, rh_window, ign_distance | roughness -0.51, spot_origin -3.78, rh_arrival +0.17, rh_window -1.63, ign_distance +2.04 |
| almeda_2020 | wind_arrival, wind_window, slope, rh_window, diurnal | wind_arrival -4.51, wind_window +3.64, slope +11.48, rh_window +4.04, diurnal -4.66 |
| tubbs_2017 | wind_arrival, spot_origin, rh_arrival, rh_window, diurnal | wind_arrival -1.44, spot_origin +3.20, rh_arrival +0.85, rh_window -0.81, diurnal -1.17 |
| camp_2018 | wind_window, roughness, canopy_cover, rh_window, ign_distance | wind_window -2.43, roughness -0.75, canopy_cover +5.65, rh_window +1.77, ign_distance -1.22 |
| eaton_2025 | fuel_shrub, slope, rh_window, diurnal, ign_distance | fuel_shrub -2.07, slope -3.93, rh_window +1.32, diurnal -3.42, ign_distance -4.75 |
| palisades_2025 | slope, rh_window, diurnal, ign_distance | slope -5.48, rh_window -2.87, diurnal +3.48, ign_distance +12.40 |

## Missed against agreed (cells the map burned)

- Planted check (fuel_timber +0.8 per sd on marshall_2021): pooled winner ['wind_window_x_roughness', 'fuel_timber'], refit on the fire alone 0.83 per sd. **pass**.
- Noise twin (every reading shuffled within each fire): pooled winner []. **pass**.
- Pooled winner: ['wind_window', 'roughness', 'canopy_cover', 'fuel_urban', 'ign_distance']; bits saved 0.1575 per reading; null max 0.0000.

| Term | Coef | Bootstrap | Named | Keeps sign (of 7) | Lowers held-out bits (of 7) | **Lead** | Held-out change, bits per cell (- = helps): mars, ET, alme, tubb, camp, eato, pali |
|---|---|---|---|---|---|---|---|
| fuel_urban | +2.921 | 1.00 | yes | 7 | 6 | **lead** | -0.191, +0.074, -0.290, -0.118, -0.057, -0.070, -0.039 |
| fuel_slash | - | 0.00 | no | 0 | 5 | **no** | -0.000, -0.000, -0.000, -0.000, +0.000, +0.000, -0.000 |
| wind_window_x_roughness | - | 0.07 | no | 6 | 4 | **no** | +0.004, +0.003, -0.023, -0.007, +0.019, -0.015, -0.003 |
| slope | - | 0.00 | no | 6 | 4 | **no** | -0.002, -0.012, -0.132, -0.002, +0.004, +0.013, +0.036 |
| fuel_shrub | - | 0.37 | no | 5 | 4 | **no** | -0.002, -0.015, -0.084, +0.054, +0.020, -0.081, +0.098 |
| fuel_timber | - | 0.23 | no | 5 | 4 | **no** | +0.018, +0.100, -0.098, -0.102, -0.054, +0.089, -0.055 |
| canopy_cover | +1.457 | 0.30 | no | 3 | 4 | **no** | +0.010, +0.051, -0.089, -0.055, -0.049, +0.070, -0.037 |
| ign_distance | +1.570 | 1.00 | yes | 7 | 3 | **no** | +0.181, -0.298, -0.040, +0.459, +0.632, -0.126, +0.352 |
| wind_x_developed | - | 0.00 | no | 6 | 3 | **no** | +0.277, -0.001, +0.005, +0.168, -0.000, -0.004, +0.024 |
| roughness | -0.331 | 0.50 | yes | 4 | 2 | **no** | +0.001, +0.004, -0.010, +0.036, +0.030, -0.028, +0.003 |
| fuel_grass | - | 0.67 | no | 4 | 2 | **no** | -0.039, +0.009, +0.076, +0.033, +0.049, +0.071, -0.038 |
| rh_window | - | 0.17 | no | 4 | 2 | **no** | +0.006, +1.264, +1.435, +0.209, -0.081, -0.030, +0.173 |
| wind_window | -1.561 | 0.70 | yes | 6 | 0 | **no** | +0.678, +0.565, +0.341, +2.669, +0.263, +0.397, +0.623 |

Each fire alone (winner and coefficients):

| Fire | Winner | Coefficients |
|---|---|---|
| marshall_2021 | wind_window, fuel_grass, fuel_shrub, fuel_timber, rh_window | wind_window -13.54, fuel_grass -4.43, fuel_shrub -4.22, fuel_timber -3.13, rh_window +2.25 |
| east_troublesome_2020 | wind_window, wind_window_x_roughness, canopy_cover, rh_window, ign_distance | wind_window -8.93, wind_window_x_roughness -2.23, canopy_cover -2.39, rh_window +0.53, ign_distance +6.78 |
| almeda_2020 | fuel_grass, fuel_timber | fuel_grass -2.57, fuel_timber -2.59 |
| tubbs_2017 | wind_x_developed, fuel_grass, fuel_shrub, fuel_timber, fuel_urban | wind_x_developed -6.05, fuel_grass -7.07, fuel_shrub -7.14, fuel_timber -7.90, fuel_urban -4.28 |
| camp_2018 | wind_window, roughness, canopy_cover, fuel_urban, rh_window | wind_window -5.32, roughness -0.81, canopy_cover +2.42, fuel_urban +3.28, rh_window -2.87 |
| eaton_2025 | wind_window, fuel_shrub, slope, rh_window, ign_distance | wind_window +307.47, fuel_shrub -0.84, slope +4.68, rh_window +4.82, ign_distance -15.66 |
| palisades_2025 | wind_window, fuel_grass, fuel_urban, rh_window, ign_distance | wind_window -40.55, fuel_grass -0.64, fuel_urban +2.93, rh_window +0.71, ign_distance +2.35 |

## M5 area at a timestamped observed area near 24 h (disclosure only, not a gate)

Disclosure only, not a gate (A45). Observed: incident figures in acres (1 ac = 0.0040469 km2), each page opened 4 Dec 2026; start = the run's start (East Troublesome: the start outline, 21 Oct 2020 21:10Z, not the 14 Oct ignition). Incident acres are operational estimates, not mapped outlines.

| Fire | Observed (status) | Time as stated | Hours after start | Observed km2 | M5 km2 then | Ratio | At the scored outline: hours, mapped km2, ratio |
|---|---|---|---|---|---|---|---|
| marshall_2021 | [6,000 ac](https://boulderodm.gov/press-conference-summary-12-31-21-at-10-a-m/) (official) | 31 Dec 2021 10:00 MST | 22.87 | 24.3 | 24.7 (run ends before the observed time: model area at the run's end, 14.0 h) | 1.02 | 2.95, 19.9, 0.71 |
| east_troublesome_2020 | [170,000 ac](https://www.kunc.org/2020-10-22/latest-updates-estes-parks-evacuates-as-winds-stoke-extreme-activity-east-troublesome-fire) (relayed (KUNC quoting the incident team's briefing)) | 22 Oct 2020 17:45 MDT | 26.58 | 688.0 | 368.8 | 0.54 | 36.83, 741.1, 0.51 |
| almeda_2020 | [2,750 ac](https://wildfiretoday.com/?p=77811) (relayed (Wildfire Today quoting ODF); none found near 24 h) | 9 Sep 2020 about 00:15 PDT | 13.25 | 11.1 | 56.0 | 5.03 | 17.25, 23.1, 3.10 |
| tubbs_2017 | [25,000 ac](https://en.wikipedia.org/wiki/Tubbs_Fire) (relayed (Wikipedia containment table citing a CAL FIRE page capture; the capture itself could not be opened)) | 9 Oct 2017, CAL FIRE page captured 17:49 PDT (update time not shown; at or before) | 20.07 | 101.2 | 175.8 | 1.74 | 42.98, 125.3, 1.41 |
| camp_2018 | [70,000 ac](https://www.cagrocers.com/wp-content/uploads/2018/11/2018.11.09-Sit-Rep-Camp-Fire.pdf) (relayed (situation report quoting the North Ops 209 summary)) | 9 Nov 2018 06:03 PST | 23.5 | 283.3 | 506.1 | 1.79 | 20.08, 331.1, 1.35 |
| eaton_2025 | [10,600 ac](https://www.fire.ca.gov/incidents/2025/1/7/eaton-fire/updates/b7cbfec1-6aee-4146-bb8a-bec0ce5a4cc2) (official) | 8 Jan 2025 16:48 PST | 22.5 | 42.9 | 94.3 | 2.20 | 4.8, 5.3, 3.17 |
| palisades_2025 | [11,802 ac](https://www.fire.ca.gov/incidents/2025/1/7/palisades-fire/updates/6508d8bf-8842-4f55-9219-92857af743b1) (official (a re-map: the page held 2,921 ac until then)) | 8 Jan 2025 11:45 PST | 25.25 | 47.8 | 43.4 | 0.91 | 20.03, 96.1, 0.33 |

## Limits

- Rows are (cell, seed) pairs and neighbouring cells are not independent: the block bootstrap and the leave-one-fire-out folds carry the evidence, not the row count.
- Over side only: arrival-hour wind, RH, hour of day, spot origin (a missed cell has no model arrival). Miss side: window wind and RH.
- spot_origin is a reading of the arrival grid (steepest-descent basins), not a saved ember log; on most fires most burned cells lie in spot-rooted basins, so it is close to 'far from the start'.
- z0 depends on lifeform only (forest and town are both 0.5 m in the WRF MODIS table); wind_x_developed separates towns.
- Fuel groups are LANDFIRE FBFM40 as read, before FireSim's fuel-disturbance rules; EVT is LANDFIRE 2016 on every fire.
- Almeda: 6 of 8 seeds die near the ignition, so its over side is the two runaway seeds' area.
- fuel_urban on the miss side is partly built in: M5 treats FBFM 91 as non-burnable, so it burns a mapped town cell only where its front crosses it. Mapped town cells were missed on 54-97 % of (cell, seed) rows against 8-75 % elsewhere (per fire, in the A45 FINDINGS).
- fuel_slash: almost no slash cells (some on Tubbs only); constant on six fires, so it keeps no sign there and cannot lead.
- The Bernoulli search does not hold one term per group (the over-side winner has both RH terms); the lead rule reads each term alone.
- The 19 within-fire permutation nulls saved nothing (0.0000 bits per reading) on both sides.
- No address, parcel or value in any output; the tables hold no coordinates.
