# A34 follow-up: house calibration of M4 (8 seeds)

Scoring only, no model run. p = share of the 8 seeds that lit the house. Constant reference = every house at the fire's
own observed loss share (A34 baseline (b)). Bits are the A8 building part's (p clipped to 0.005/0.995).

| Fire | houses | lost (obs) | lit (sum p) | A8 building | Brier | Brier const | skill | reliability | resolution | p=0 | p=1 | AUC |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| marshall_2021 | 14194 | 1196 | 1739 | 0.907 | 0.066 | 0.077 | +0.149 | 0.013 | 0.025 | 0.70 | 0.04 | 0.879 |
| tubbs_2017 | 32832 | 5185 | 10402 | 1.700 | 0.183 | 0.133 | -0.373 | 0.077 | 0.027 | 0.45 | 0.15 | 0.811 |
| east_troublesome_2020 | 5648 | 618 | 103 | 1.725 | 0.114 | 0.097 | -0.169 | 0.018 | 0.002 | 0.97 | 0.01 | 0.530 |
| camp_2018 | 29948 | 16493 | 14225 | 1.400 | 0.234 | 0.247 | +0.056 | 0.080 | 0.094 | 0.34 | 0.25 | 0.765 |

Shrink check, leave one fire out (p' = a + (b - a) p fitted on the other three fires; exploration, not a change to M4):

| Fire | a | b | A8 building, M4 | A8 building, shrunk |
|---|---|---|---|---|
| marshall_2021 | 0.100 | 0.690 | 0.907 | 0.829 |
| tubbs_2017 | 0.115 | 0.807 | 1.700 | 1.055 |
| east_troublesome_2020 | 0.071 | 0.693 | 1.725 | 1.023 |
| camp_2018 | 0.038 | 0.453 | 1.400 | 1.210 |

## marshall_2021

| p bin | houses | mean p | observed loss share | share of building bits |
|---|---|---|---|---|
| 0.0-0.1 | 10006 | 0.000 | 0.016 | 0.24 |
| 0.1-0.2 | 1695 | 0.125 | 0.040 | 0.10 |
| 0.2-0.3 | 516 | 0.250 | 0.149 | 0.06 |
| 0.3-0.4 | 356 | 0.375 | 0.329 | 0.06 |
| 0.4-0.5 | 0 | - | - | 0.00 |
| 0.5-0.6 | 324 | 0.500 | 0.380 | 0.06 |
| 0.6-0.7 | 289 | 0.625 | 0.426 | 0.06 |
| 0.7-0.8 | 233 | 0.750 | 0.322 | 0.06 |
| 0.8-0.9 | 220 | 0.875 | 0.500 | 0.07 |
| 0.9-1.0 | 555 | 1.000 | 0.627 | 0.30 |

| Building bits from | houses | share of bits | part of A8 building |
|---|---|---|---|
| p = 0, destroyed | 156 | 0.22 | 0.201 |
| p = 1, survived | 207 | 0.29 | 0.267 |
| all others | 13831 | 0.48 | 0.438 |

| Houses | n | lost (obs) | lit (sum p) | p=0 lost | p=1 survived | share of bits |
|---|---|---|---|---|---|---|
| inside final perimeter | 2168 | 1181 | 962 | 153 | 125 | 0.60 |
| outside final perimeter | 12026 | 15 | 777 | 3 | 82 | 0.40 |

## tubbs_2017

| p bin | houses | mean p | observed loss share | share of building bits |
|---|---|---|---|---|
| 0.0-0.1 | 14674 | 0.000 | 0.029 | 0.10 |
| 0.1-0.2 | 3345 | 0.125 | 0.128 | 0.05 |
| 0.2-0.3 | 2572 | 0.250 | 0.123 | 0.04 |
| 0.3-0.4 | 2093 | 0.375 | 0.117 | 0.05 |
| 0.4-0.5 | 0 | - | - | 0.00 |
| 0.5-0.6 | 1294 | 0.500 | 0.185 | 0.04 |
| 0.6-0.7 | 1138 | 0.625 | 0.268 | 0.04 |
| 0.7-0.8 | 1357 | 0.750 | 0.228 | 0.06 |
| 0.8-0.9 | 1429 | 0.875 | 0.309 | 0.09 |
| 0.9-1.0 | 4930 | 1.000 | 0.502 | 0.53 |

| Building bits from | houses | share of bits | part of A8 building |
|---|---|---|---|
| p = 0, destroyed | 427 | 0.09 | 0.158 |
| p = 1, survived | 2456 | 0.53 | 0.909 |
| all others | 29949 | 0.37 | 0.633 |

| Houses | n | lost (obs) | lit (sum p) | p=0 lost | p=1 survived | share of bits |
|---|---|---|---|---|---|---|
| inside final perimeter | 7105 | 5183 | 4919 | 426 | 944 | 0.41 |
| outside final perimeter | 25727 | 2 | 5484 | 1 | 1512 | 0.59 |

## east_troublesome_2020

| p bin | houses | mean p | observed loss share | share of building bits |
|---|---|---|---|---|
| 0.0-0.1 | 5459 | 0.000 | 0.103 | 0.90 |
| 0.1-0.2 | 67 | 0.125 | 0.224 | 0.01 |
| 0.2-0.3 | 19 | 0.250 | 0.368 | 0.00 |
| 0.3-0.4 | 7 | 0.375 | 0.286 | 0.00 |
| 0.4-0.5 | 0 | - | - | 0.00 |
| 0.5-0.6 | 7 | 0.500 | 0.571 | 0.00 |
| 0.6-0.7 | 3 | 0.625 | 0.333 | 0.00 |
| 0.7-0.8 | 9 | 0.750 | 0.667 | 0.00 |
| 0.8-0.9 | 15 | 0.875 | 0.467 | 0.01 |
| 0.9-1.0 | 62 | 1.000 | 0.194 | 0.08 |

| Building bits from | houses | share of bits | part of A8 building |
|---|---|---|---|
| p = 0, destroyed | 564 | 0.89 | 1.532 |
| p = 1, survived | 50 | 0.08 | 0.136 |
| all others | 5034 | 0.03 | 0.057 |

| Houses | n | lost (obs) | lit (sum p) | p=0 lost | p=1 survived | share of bits |
|---|---|---|---|---|---|---|
| inside final perimeter | 1194 | 611 | 44 | 557 | 10 | 0.91 |
| outside final perimeter | 4454 | 7 | 59 | 7 | 40 | 0.09 |

## camp_2018

| p bin | houses | mean p | observed loss share | share of building bits |
|---|---|---|---|---|
| 0.0-0.1 | 10114 | 0.000 | 0.131 | 0.24 |
| 0.1-0.2 | 1385 | 0.125 | 0.658 | 0.07 |
| 0.2-0.3 | 1325 | 0.250 | 0.771 | 0.05 |
| 0.3-0.4 | 1579 | 0.375 | 0.846 | 0.05 |
| 0.4-0.5 | 0 | - | - | 0.00 |
| 0.5-0.6 | 1764 | 0.500 | 0.870 | 0.04 |
| 0.6-0.7 | 1984 | 0.625 | 0.872 | 0.04 |
| 0.7-0.8 | 1980 | 0.750 | 0.837 | 0.03 |
| 0.8-0.9 | 2365 | 0.875 | 0.792 | 0.04 |
| 0.9-1.0 | 7452 | 1.000 | 0.685 | 0.43 |

| Building bits from | houses | share of bits | part of A8 building |
|---|---|---|---|
| p = 0, destroyed | 1321 | 0.24 | 0.340 |
| p = 1, survived | 2344 | 0.43 | 0.603 |
| all others | 26283 | 0.33 | 0.458 |

| Houses | n | lost (obs) | lit (sum p) | p=0 lost | p=1 survived | share of bits |
|---|---|---|---|---|---|---|
| inside final perimeter | 20742 | 16477 | 13386 | 1313 | 1739 | 0.87 |
| outside final perimeter | 9206 | 16 | 839 | 8 | 605 | 0.13 |

