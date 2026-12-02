# A43 step 2: does the fire's reach through towns explain M5's house errors?

Exploration. gridzip-lab `physics/fire_a43.py` (fire_a39b.py's method: Bernoulli code, 19 within-fire permutation nulls, 30 block-bootstrap re-searches, leave-one-fire-out held-out bits). Tables: FireSim `scripts/a43_terms_tables.py` (runs/diag_tables + the A43 readings). Lead rule: named, keeps its sign on at least 6 of 7 fires alone, lowers held-out bits on at least 5 of 7.

New terms (physlib/terms.py URBAN_FIRE): `urban_path` = share of FBFM 91 cells on the straight line from the ignition to the house; `urban_path_u1` = the same, only cells U1 would burn (EVT Developed-Low/-Medium/-Open Space); `fm9_crossing` = ln(1 + hours an FM9 front needs to cross those cells at the fire's 12 h mean wind and moisture); `house_neighbours_any` = the model's untimed neighbours-lost (A40 correction). The distance to the nearest burnable non-urban cell is A35's `wildland_edge` (recomputed: identical on the calibration fires, 89-96 % within 1 m on the blind fires, where the table reads the nearest Overture point's cell).

## Checks

- Planted (+0.8 per sd of urban_path on eaton_2025): pooled winner ['urban_path', 'fm9_crossing'], refit on the fire alone 0.79 per sd. **pass**.
- Noise twin (urban readings shuffled within each fire): offset winner ['building_density', 'house_canopy', 'house_flame', 'house_embers', 'wildland_edge']; no-offset winner ['building_density', 'house_canopy', 'ssd', 'ssd_close', 'house_neighbours_any']. **pass**.

## With M5's log-odds as offset (what M5 misses)

Pooled winner: ['house_flame', 'house_embers', 'wildland_edge', 'ssd_close', 'urban_path_u1']; bits saved 0.1440 per reading; null max 0.3969 (**the nulls save more than the real data: nothing can be named in this pass**).

| Term | Coef | In winner | Bootstrap | Named | Keeps sign (of 7) | Lowers held-out bits (of 7) | **Lead** | Held-out bits change per fire (- = helps): mars, east, alme, tubb, camp, eato, pali |
|---|---|---|---|---|---|---|---|---|
| building_density | - | no | 0.43 | no | 5 | 5 | **no** | -0.001, -0.081, +0.081, +19.406, -0.020, -0.082, -0.061 |
| house_canopy | - | no | 0.43 | no | 5 | 7 | **no** | -0.013, -0.039, -0.006, -0.153, -0.040, -0.095, -0.013 |
| house_flame | -1.078 | yes | 1.00 | no | 6 | 4 | **no** | +0.006, -0.070, -0.060, -0.060, +0.001, +0.433, -0.034 |
| house_embers | -1.161 | yes | 1.00 | no | 7 | 6 | **no** | -0.013, -0.208, +0.143, -0.112, -0.061, -1.257, -0.208 |
| wildland_edge | -0.822 | yes | 0.50 | no | 3 | 4 | **no** | -0.003, -0.014, +0.017, +0.008, -0.016, +0.305, -0.016 |
| ssd | - | no | 0.20 | no | 4 | 5 | **no** | -0.002, -0.039, +0.038, +25.020, -0.015, -0.206, -0.017 |
| ssd_close | -0.798 | yes | 0.13 | no | 4 | 6 | **no** | -0.006, -0.031, +0.027, -0.013, -0.006, -0.166, -0.015 |
| **urban_path** | - | no | 0.20 | no | 5 | 6 | **no** | -0.014, -0.111, -0.074, +0.143, -0.081, -0.118, -0.016 |
| **urban_path_u1** | -7.243 | yes | 0.90 | no | 5 | 4 | **no** | -0.025, -0.106, +0.156, +0.146, -0.082, -0.072, +0.094 |
| **fm9_crossing** | - | no | 0.10 | no | 5 | 3 | **no** | -0.022, -0.083, +0.030, +0.058, +0.019, +0.030, -0.042 |
| house_neighbours_any | - | no | 0.03 | no | 7 | 4 | **no** | +0.011, -0.148, +0.132, +2.159, -0.002, -0.863, -0.118 |

## No offset (which houses burn, from these readings alone)

Pooled winner: ['building_density', 'house_canopy', 'ssd_close', 'urban_path_u1', 'house_neighbours_any']; bits saved 0.0644 per reading; null max 0.0000.

| Term | Coef | In winner | Bootstrap | Named | Keeps sign (of 7) | Lowers held-out bits (of 7) | **Lead** | Held-out bits change per fire (- = helps): mars, east, alme, tubb, camp, eato, pali |
|---|---|---|---|---|---|---|---|---|
| building_density | -0.007 | yes | 0.57 | yes | 3 | 2 | **no** | +0.009, +0.020, +0.037, -0.008, -0.084, +0.001, +0.010 |
| house_canopy | +1.201 | yes | 0.40 | no | 4 | 4 | **no** | -0.024, +0.027, +0.014, -0.024, -0.256, -0.015, +0.052 |
| house_flame | - | no | 0.10 | no | 5 | 5 | **no** | -0.066, -0.035, +0.145, -0.056, -0.224, -0.016, +0.053 |
| house_embers | - | no | 0.10 | no | 6 | 4 | **no** | -0.031, -0.023, -0.001, -0.012, +0.003, +0.211, +0.003 |
| wildland_edge | - | no | 0.37 | no | 5 | 4 | **no** | -0.016, +0.042, +0.035, -0.013, -0.104, -0.013, +0.112 |
| ssd | - | no | 0.53 | no | 4 | 3 | **no** | +0.003, +0.056, +0.072, -0.047, -0.125, -0.001, +0.125 |
| ssd_close | -0.842 | yes | 0.50 | yes | 4 | 4 | **no** | -0.005, +0.063, +0.058, -0.043, -0.140, -0.005, +0.084 |
| **urban_path** | - | no | 0.37 | no | 5 | 5 | **no** | -0.019, +0.087, -0.013, -0.003, -0.215, -0.009, +0.289 |
| **urban_path_u1** | -4.388 | yes | 0.70 | yes | 5 | 5 | **no** | -0.026, +0.094, -0.017, -0.007, -0.236, -0.011, +0.426 |
| **fm9_crossing** | - | no | 0.37 | no | 5 | 4 | **no** | -0.036, +0.072, +0.087, -0.037, -0.086, -0.031, +0.032 |
| house_neighbours_any | +2.064 | yes | 1.00 | yes | 6 | 6 | **lead** | -0.104, -0.038, -0.003, -0.043, -0.122, +0.356, -0.052 |

## Held-out bits per building, no-offset named terms only (fit on six fires, scored on the seventh)

Terms: ['building_density', 'ssd_close', 'urban_path_u1', 'house_neighbours_any'].

| Fire | Named terms | Named, no model terms | M5 | B0 | B2 |
|---|---|---|---|---|---|
| marshall_2021 | 0.422 | 0.489 | 0.280 | 0.595 | 0.459 |
| east_troublesome_2020 | 0.518 | 0.531 | 0.808 | 0.628 | 0.629 |
| almeda_2020 | 0.738 | 0.668 | 0.808 | 0.696 | 0.720 |
| tubbs_2017 | 0.538 | 0.581 | 0.573 | 0.693 | 0.619 |
| camp_2018 | 1.564 | 1.685 | 1.132 | 1.216 | 1.245 |
| eaton_2025 | 0.632 | 0.633 | 1.458 | 0.675 | 0.561 |
| palisades_2025 | 1.114 | 1.231 | 1.134 | 0.800 | 0.950 |

Beats M5 on 5 of 7, B0 on 4 of 7, B2 on 3 of 7.

## Each fire alone (no offset): winner and coefficients

| Fire | Winner | Coefficients |
|---|---|---|
| marshall_2021 | fm9_crossing, house_neighbours_any | fm9_crossing -1.76, house_neighbours_any +4.21 |
| east_troublesome_2020 | building_density, fm9_crossing | building_density -0.13, fm9_crossing -3.08 |
| almeda_2020 | house_flame, house_embers, ssd, urban_path_u1, fm9_crossing | house_flame -0.30, house_embers -0.45, ssd -0.64, urban_path_u1 -5.89, fm9_crossing +1.65 |
| tubbs_2017 | wildland_edge, ssd, urban_path_u1, fm9_crossing, house_neighbours_any | wildland_edge +0.59, ssd +1.12, urban_path_u1 -114.43, fm9_crossing +5.14, house_neighbours_any +2.01 |
| camp_2018 | building_density, ssd, urban_path_u1, fm9_crossing, house_neighbours_any | building_density +0.04, ssd +1.19, urban_path_u1 +168.32, fm9_crossing -3.97, house_neighbours_any +2.21 |
| eaton_2025 | building_density, house_flame, urban_path_u1, fm9_crossing, house_neighbours_any | building_density -0.02, house_flame -0.27, urban_path_u1 -89.79, fm9_crossing +8.64, house_neighbours_any +1.66 |
| palisades_2025 | building_density, wildland_edge, urban_path_u1, fm9_crossing, house_neighbours_any | building_density -0.04, wildland_edge +1.14, urban_path_u1 +12.07, fm9_crossing -2.22, house_neighbours_any +2.33 |

No address, parcel or value in any output; the tables hold no coordinates.
