# A34: M4 against E0 at 8 seeds, and the no-model baselines

Ensemble value, then [min median max] over the 8 seeds alone. A8: lower is better, 2 = no skill. A single seed's A8 is
not comparable with an ensemble's (0/1 probabilities clipped to 0.005/0.995). Baselines: (a) no spread, houses 0.005;
(b) climatology houses (building part 1 by construction); (c) circle growing linearly to the final area at the window end,
with (b)'s houses. Baselines are reference rows, not gates.

## marshall_2021

| Score | E0 (8) | M4 (8) | (a) no spread | (b) climatology | (c) circle |
|---|---|---|---|---|---|
| ratio NASA FEDS 2.95 h | 0.71 [0.59 0.71 0.81] | 0.71 [0.59 0.71 0.81] | 0.00 | | 0.26 |
| overlap NASA FEDS 2.95 h | 0.445 [0.418 0.452 0.480] | 0.445 [0.418 0.452 0.480] | 0.000 | | 0.068 |
| ratio NASA FEDS 15.27 h (after window) | 2.34 [2.27 2.30 2.51] | 0.98 [0.93 0.97 1.07] | 0.00 | | 0.97 |
| overlap NASA FEDS 15.27 h (after window) | 0.273 [0.257 0.276 0.281] | 0.475 [0.435 0.477 0.501] | 0.000 | | 0.124 |
| A8 | 1.994 [3.136 3.718 4.211] | 1.656 [2.458 2.773 3.472] | 2.948 | | 2.524 |
| A8 building part | 1.244 [2.159 2.886 3.343] | 0.907 [1.578 1.909 2.604] | 1.560 | 1.000 | 1.000 |
| A8 area part | 0.749 [0.785 0.917 1.023] | 0.749 [0.785 0.917 1.023] | 1.387 | | 1.524 |
| houses lit (destroyed 1196 of 14194) | 2488 [2038 2600 2811] | 1739 [1447 1698 2185] | 71 | 1196 | 1196 |
| AUC | 0.871 [0.717 0.752 0.781] | 0.879 [0.726 0.761 0.781] | 0.500 | 0.500 | 0.500 |

## tubbs_2017

| Score | E0 (8) | M4 (8) | (a) no spread | (b) climatology | (c) circle |
|---|---|---|---|---|---|
| ratio GeoMAC 35.25 h | 2.01 [1.90 1.96 2.39] | 1.63 [1.55 1.61 1.85] | 0.00 | | 1.11 |
| overlap GeoMAC 35.25 h | 0.396 [0.337 0.405 0.417] | 0.470 [0.422 0.478 0.487] | 0.000 | | 0.132 |
| ratio GeoMAC 40.9 h | 1.88 [1.77 1.83 2.25] | 1.44 [1.36 1.42 1.63] | 0.00 | | 1.13 |
| overlap GeoMAC 40.9 h | 0.466 [0.390 0.476 0.490] | 0.576 [0.515 0.585 0.598] | 0.000 | | 0.178 |
| ratio GeoMAC 42.98 h | 1.90 [1.79 1.84 2.30] | 1.41 [1.34 1.39 1.59] | 0.00 | | 1.16 |
| overlap GeoMAC 42.98 h | 0.431 [0.359 0.441 0.452] | 0.544 [0.488 0.552 0.564] | 0.000 | | 0.181 |
| A8 | 3.266 [4.264 4.724 6.532] | 2.575 [3.519 3.885 5.412] | 3.314 | | 3.066 |
| A8 building part | 1.826 [2.785 3.206 4.389] | 1.700 [2.583 2.940 4.174] | 1.928 | 1.000 | 1.000 |
| A8 area part | 1.440 [1.460 1.526 2.143] | 0.875 [0.911 0.961 1.237] | 1.386 | | 2.066 |
| houses lit (destroyed 5185 of 32832) | 11101 [9455 10770 14380] | 10402 [9046 9955 13536] | 164 | 5185 | 5185 |
| AUC | 0.802 [0.682 0.717 0.738] | 0.811 [0.682 0.730 0.753] | 0.500 | 0.500 | 0.500 |
| 5.5 h outside-share | 0.177 [0.163 0.172 0.200] | 0.177 [0.163 0.172 0.200] | 0.000 | | 0.254 |

## east_troublesome_2020

| Score | E0 (8) | M4 (8) | (a) no spread | (b) climatology | (c) circle |
|---|---|---|---|---|---|
| ratio NASA FEDS 12.32 h | 0.29 [0.29 0.29 0.29] | 0.38 [0.36 0.37 0.41] | 0.21 | | 0.54 |
| overlap NASA FEDS 12.32 h | 0.273 [0.271 0.272 0.276] | 0.342 [0.329 0.339 0.366] | 0.213 | | 0.323 |
| ratio NASA FEDS 23.68 h | 0.31 [0.30 0.30 0.31] | 0.45 [0.43 0.44 0.47] | 0.17 | | 0.67 |
| overlap NASA FEDS 23.68 h | 0.258 [0.253 0.256 0.266] | 0.380 [0.361 0.377 0.407] | 0.170 | | 0.392 |
| ratio NASA FEDS 36.83 h | 0.37 [0.35 0.36 0.38] | 0.51 [0.49 0.50 0.54] | 0.17 | | 0.93 |
| overlap NASA FEDS 36.83 h | 0.280 [0.272 0.280 0.293] | 0.407 [0.389 0.404 0.437] | 0.166 | | 0.427 |
| A8 | 3.430 [3.528 3.558 3.628] | 3.024 [3.123 3.221 3.330] | 3.537 | | 2.715 |
| A8 building part | 1.802 [1.838 1.857 1.901] | 1.725 [1.787 1.798 1.890] | 1.692 | 1.000 | 1.000 |
| A8 area part | 1.628 [1.668 1.702 1.727] | 1.299 [1.333 1.414 1.448] | 1.845 | | 1.715 |
| houses lit (destroyed 618 of 5648) | 72 [62 70 81] | 103 [84 95 133] | 28 | 618 | 618 |
| AUC | 0.500 [0.494 0.496 0.501] | 0.530 [0.508 0.515 0.530] | 0.500 | 0.500 | 0.500 |

## camp_2018

| Score | E0 (8) | M4 (8) | (a) no spread | (b) climatology | (c) circle |
|---|---|---|---|---|---|
| ratio GeoMAC 3.35 h | 0.34 [0.25 0.35 0.39] | 0.35 [0.26 0.37 0.42] | 0.00 | | 0.39 |
| overlap GeoMAC 3.35 h | 0.121 [0.093 0.121 0.151] | 0.127 [0.094 0.135 0.144] | 0.000 | | 0.068 |
| ratio NASA FEDS 6.95 h | 1.07 [1.04 1.07 1.13] | 1.07 [1.01 1.07 1.15] | 0.00 | | 1.08 |
| overlap NASA FEDS 6.95 h | 0.287 [0.263 0.285 0.306] | 0.284 [0.262 0.286 0.297] | 0.000 | | 0.131 |
| ratio GeoMAC 9.45 h | 0.75 [0.73 0.75 0.78] | 0.75 [0.70 0.74 0.80] | 0.00 | | 0.86 |
| overlap GeoMAC 9.45 h | 0.247 [0.226 0.250 0.268] | 0.244 [0.230 0.244 0.260] | 0.000 | | 0.098 |
| ratio NASA FEDS 20.08 h | 1.32 [1.28 1.31 1.37] | 1.35 [1.30 1.35 1.40] | 0.00 | | 1.57 |
| overlap NASA FEDS 20.08 h | 0.434 [0.414 0.434 0.450] | 0.432 [0.414 0.429 0.473] | 0.000 | | 0.176 |
| A8 | 2.710 [3.756 3.864 4.072] | 2.745 [3.839 3.998 4.041] | 5.921 | | 4.005 |
| A8 building part | 1.354 [2.297 2.354 2.502] | 1.400 [2.362 2.399 2.427] | 4.244 | 1.000 | 1.000 |
| A8 area part | 1.356 [1.449 1.518 1.638] | 1.345 [1.411 1.595 1.666] | 1.677 | | 3.005 |
| houses lit (destroyed 16493 of 29948) | 14175 [13702 14219 14696] | 14225 [14038 14256 14370] | 150 | 16493 | 16493 |
| AUC | 0.772 [0.682 0.699 0.705] | 0.765 [0.690 0.694 0.699] | 0.500 | 0.500 | 0.500 |

## Rule clauses against E0 at 8 seeds (reported, not a gate in A34)

```
{
 "passes": true,
 "clauses": {
  "marshall_2021": {
   "last_ratio": true,
   "et_toward": true,
   "first_time": true,
   "a8_better": true,
   "a8_not_worse_01": true
  },
  "tubbs_2017": {
   "last_ratio": true,
   "et_toward": true,
   "first_time": true,
   "a8_better": true,
   "a8_not_worse_01": true
  },
  "east_troublesome_2020": {
   "last_ratio": true,
   "et_toward": true,
   "first_time": true,
   "a8_better": true,
   "a8_not_worse_01": true
  },
  "camp_2018": {
   "last_ratio": true,
   "et_toward": true,
   "first_time": true,
   "a8_better": false,
   "a8_not_worse_01": true
  }
 }
}
```

M4's A8 worse than E0's at equal seeds on: camp_2018.
