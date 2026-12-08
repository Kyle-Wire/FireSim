# A55 rehearsal score (fire cycle 2: M6c = M5 + TG1 + CR1 + F4b)

gridzip-lab PROTOCOL-FIRE A55 + addendum, A52 section 3 rules. DEV fires (exploration). Scorer `scripts/a55_score.py`; this table `scripts/a55_report.py`. House bits are population B, p clipped 0.005-0.995 (A41); per building. Jaccard and area ratio are over R-QA-usable outlines. Runs `runs/a55/<fire>/<variant>`; M6c seeds 0-3 are A52's M6noF2 runs (bit-identical, smoke-checked). A power cut stopped the chain on Almeda noCR1 seed 1; every finished output was checked (result.json, no Traceback, all npz load) and the chain was relaunched; it reran only that seed and the two after it.

F4b: s = 0.459 (fit_s1 on the saved M5 lit shares of all seven DEV fires, each fire weighted equally; S1's s is 0.7121). Leave-one-fire-out s: Marshall 2021 0.452, East Troublesome 2020 0.459, Almeda 2020 0.450.

**Verdict: STOP: no A42 look.**

## Stop rule (M6c 8 seeds, F4b, vs M5, S1)

| test | M5 | M6c | threshold | holds |
|---|---|---|---|---|
| pooled house bits per building | 0.5927 | 0.6018 | M6c > M5 | yes |
| median Jaccard | 0.376 | 0.382 | fall > 0.01 | no |
| Marshall 2021 mean abs ln area ratio | 0.183 | 0.148 | grows > ln 1.25 = 0.223 | no |
| East Troublesome 2020 mean abs ln area ratio | 0.819 | 0.806 | grows > ln 1.25 = 0.223 | no |
| Almeda 2020 mean abs ln area ratio | 0.615 | 0.687 | grows > ln 1.25 = 0.223 | no |

## Drop rule (removing the fix; TG1, CR1: ablations vs M6c seeds 0-3; F4b: M6c with S1 vs F4b, 8 seeds)

| fix | house bits better by (when removed) | median Jaccard better by | dropped (>= 0.005 or >= 0.01) |
|---|---|---|---|
| F1 TG1 | +0.0130 | +0.0015 | **drop** |
| F3 CR1 | +0.0259 | -0.0014 | **drop** |
| F4b | +0.0040 | +0.0000 | keep |

## Regression cases

| case | M5 | M6c | factor or test | passes |
|---|---|---|---|---|
| RG-ET1 area ratio | 0.44 | 0.45 | x1.014 (within x1.25) | yes |
| RG-ALM1 area ratio | 1.85 | 1.99 | x1.075 (within x1.25) | yes |
| RG-CAL1 Marshall 2021 AUC | 0.879 | 0.875 | not more than 0.05 below | yes |
| RG-CAL1 East Troublesome 2020 AUC | 0.530 | 0.546 | not more than 0.05 below | yes |
| RG-CAL1 Almeda 2020 AUC | 0.428 | 0.411 | not more than 0.05 below | yes |

## Marshall 2021

| variant | seeds | house bits | AUC | expected lost / recorded | Jaccard | area ratio | abs ln area |
|---|---|---|---|---|---|---|---|
| M5 (S1) | 8 | 0.2798 | 0.879 | 1239 / 1196 | 0.460 | 0.83 | 0.183 |
| M5, F4b | 8 | 0.2825 | 0.879 | 798 / 1196 | 0.460 | 0.83 | 0.183 |
| M6c (F4b) | 8 | 0.2856 | 0.875 | 728 / 1196 | 0.451 | 0.86 | 0.148 |
| M6c, S1 (F4b off) | 8 | 0.2780 | 0.875 | 1130 / 1196 | 0.451 | 0.86 | 0.148 |
| M6c, F4b leave-one-fire-out s | 8 | 0.2863 | 0.875 | 717 / 1196 | 0.451 | 0.86 | 0.148 |
| M6c seeds 0-3 (F4b) | 0-3 | 0.3064 | 0.847 | 733 / 1196 | 0.451 | 0.86 | 0.145 |
| M6c - TG1 (F1 off) | 0-3 | 0.2932 | 0.864 | 791 / 1196 | 0.458 | 0.83 | 0.181 |
| M6c - CR1 (F3 off) | 0-3 | 0.2880 | 0.868 | 696 / 1196 | 0.461 | 0.85 | 0.167 |

14194 buildings, 1196 destroyed.

## East Troublesome 2020

| variant | seeds | house bits | AUC | expected lost / recorded | Jaccard | area ratio | abs ln area |
|---|---|---|---|---|---|---|---|
| M5 (S1) | 8 | 0.8081 | 0.530 | 73 / 618 | 0.376 | 0.44 | 0.819 |
| M5, F4b | 8 | 0.8038 | 0.530 | 47 / 618 | 0.376 | 0.44 | 0.819 |
| M6c (F4b) | 8 | 0.7948 | 0.546 | 47 / 618 | 0.382 | 0.45 | 0.806 |
| M6c, S1 (F4b off) | 8 | 0.7968 | 0.546 | 73 / 618 | 0.382 | 0.45 | 0.806 |
| M6c, F4b leave-one-fire-out s | 8 | 0.7948 | 0.546 | 47 / 618 | 0.382 | 0.45 | 0.806 |
| M6c seeds 0-3 (F4b) | 0-3 | 0.7872 | 0.545 | 55 / 618 | 0.382 | 0.45 | 0.802 |
| M6c - TG1 (F1 off) | 0-3 | 0.8283 | 0.510 | 39 / 618 | 0.384 | 0.45 | 0.799 |
| M6c - CR1 (F3 off) | 0-3 | 0.8152 | 0.521 | 41 / 618 | 0.381 | 0.44 | 0.811 |

5648 buildings, 618 destroyed.

## Almeda 2020

| variant | seeds | house bits | AUC | expected lost / recorded | Jaccard | area ratio | abs ln area |
|---|---|---|---|---|---|---|---|
| M5 (S1) | 8 | 0.8079 | 0.428 | 2126 / 2402 | 0.022 | 1.85 | 0.615 |
| M5, F4b | 8 | 0.8132 | 0.428 | 1370 / 2402 | 0.022 | 1.85 | 0.615 |
| M6c (F4b) | 8 | 0.8287 | 0.411 | 1373 / 2402 | 0.019 | 1.99 | 0.687 |
| M6c, S1 (F4b off) | 8 | 0.8258 | 0.411 | 2130 / 2402 | 0.019 | 1.99 | 0.687 |
| M6c, F4b leave-one-fire-out s | 8 | 0.8296 | 0.411 | 1346 / 2402 | 0.019 | 1.99 | 0.687 |
| M6c seeds 0-3 (F4b) | 0-3 | 0.8795 | 0.412 | 1365 / 2402 | 0.019 | 2.11 | 0.746 |
| M6c - TG1 (F1 off) | 0-3 | 0.8462 | 0.435 | 1377 / 2402 | 0.023 | 1.68 | 0.516 |
| M6c - CR1 (F3 off) | 0-3 | 0.8261 | 0.448 | 1389 / 2402 | 0.023 | 1.99 | 0.689 |

14976 buildings, 2402 destroyed.

## Pooled house bits per building

| variant | S1 | F4b | F4b LOFO |
|---|---|---|---|
| M5 | 0.5927 | 0.5953 | 0.5960 |
| M6c | 0.5978 | 0.6018 | 0.6025 |
| M6c_s0to3 | 0.6344 | 0.6309 | 0.6313 |
| noTG1 | 0.6200 | 0.6178 | 0.6183 |
| noCR1 | 0.6036 | 0.6049 | 0.6055 |
