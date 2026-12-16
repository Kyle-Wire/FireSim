# EXP-2026-002: reach vs ranking split of M5's house error (DEV fires, saved runs, S1, population B)

Excess = house bits minus the fire's own-rate bits, summed per house (bits). Reach share = outside / (inside + outside) excess.
Outside = houses and burned area outside the final perimeter. AUC from A41.auc. Burned km2 are 8-seed means.

| fire | houses (in / out) | destroyed (in / out) | excess in | excess out | reach share | reach share (pos. only) | AUC in | AUC all |
|---|---|---|---|---|---|---|---|---|
| marshall_2021 | 2172 / 12022 | 1192 / 4 | -1505 | -442 | 0.23 | 0.42 | 0.742 | 0.879 |
| east_troublesome_2020 | 1187 / 4461 | 613 / 5 | 2344 | -593 | -0.34 | 0.04 | 0.527 | 0.530 |
| tubbs_2017 | 7097 / 25735 | 5185 / 0 | -3605 | 1757 | -0.95 | 0.56 | 0.513 | 0.811 |
| camp_2018 | 20749 / 9199 | 16479 / 14 | 13268 | -9100 | -2.18 | 0.03 | 0.494 | 0.765 |
| almeda_2020 | 2723 / 12253 | 2399 / 3 | 2840 | -254 | -0.10 | 0.08 | 0.469 | 0.428 |
| eaton_2025 | 13148 / 52137 | 9382 / 37 | -9265 | 65573 | 1.16 | 0.89 | 0.475 | 0.413 |
| palisades_2025 | 10484 / 18216 | 6749 / 96 | 9458 | 332 | 0.03 | 0.23 | 0.474 | 0.621 |

Model burned km2 outside the final perimeter (inside in brackets); final perimeter km2; n/a = after the run ends.

| fire | run h | final km2 | 3 h | 6 h | 12 h | 17 h | end | left of axis (end) | right of axis (end) |
|---|---|---|---|---|---|---|---|---|---|
| marshall_2021 | 14 | 24.6 | 3.0 (11.3) | 7.9 (16.7) | 8.0 (16.7) | n/a | 8.0 (16.7) | 1.5 | 6.4 |
| east_troublesome_2020 | 43 | 784.4 | 10.4 (160.0) | 12.6 (179.1) | 17.0 (200.6) | 22.0 (218.8) | 55.9 (318.6) | 18.2 | 37.6 |
| tubbs_2017 | 44 | 149.0 | 4.9 (65.0) | 24.7 (104.3) | 42.3 (115.5) | 55.0 (120.0) | 56.2 (120.6) | 21.3 | 34.8 |
| camp_2018 | 24 | 620.5 | 0.1 (55.5) | 4.2 (155.7) | 13.7 (237.7) | 45.0 (338.6) | 91.9 (421.4) | 85.6 | 6.3 |
| almeda_2020 | 72 | 11.1 | 8.8 (0.3) | 23.9 (1.4) | 45.2 (1.8) | 68.9 (1.8) | 150.1 (1.8) | 100.2 | 49.9 |
| eaton_2025 | 72 | 56.8 | 1.7 (10.8) | 3.4 (16.4) | 7.5 (29.5) | 24.0 (47.1) | 386.9 (48.6) | 48.5 | 338.3 |
| palisades_2025 | 72 | 96.1 | 0.0 (4.2) | 0.1 (8.1) | 0.1 (17.1) | 0.1 (25.6) | 44.6 (80.1) | 10.2 | 34.5 |

Pass line (proposal item 4): ranking (house rule first): reach share Eaton/Almeda/Palisades = eaton 1.16, almeda -0.10, palisades 0.03

A41 self-check: 7 fires checked, all equal
