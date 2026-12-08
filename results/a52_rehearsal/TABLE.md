# A52 rehearsal score (fire cycle 1, stage 3)

gridzip-lab PROTOCOL-FIRE A52 sections 3 and 5, A52d. DEV fires (exploration). Scorer `scripts/a52_score.py`; this table `scripts/a52_report.py`. House bits are population B, p clipped 0.005-0.995 (A41). Jaccard and area ratio are means over R-QA-usable outlines (every outline here passed R-QA). Area ratio is the geometric mean of model/observed; |ln| is the mean of |ln ratio|.

**Verdict: STOP, no TEST look.**

## Stop rule (M6 8 seeds vs M5)

| test | M5 | M6 | threshold | holds |
|---|---|---|---|---|
| pooled house bits per building | 0.5927 | 0.6327 | M6 > M5 | yes |
| median Jaccard | 0.376 | 0.231 | fall > 0.01 | yes |
| Marshall 2021 mean abs ln area ratio | 0.183 | 0.353 | grows > ln 1.25 = 0.223 | no |
| East Troublesome 2020 mean abs ln area ratio | 0.819 | 1.382 | grows > ln 1.25 = 0.223 | yes |
| Almeda 2020 mean abs ln area ratio | 0.615 | 0.872 | grows > ln 1.25 = 0.223 | yes |

## Drop rule (removing the fix; ablations vs M6 seeds 0-3, F4 vs M6 8 seeds)

| fix | house bits better by (when removed) | median Jaccard better by | dropped (>= 0.005 or >= 0.01) |
|---|---|---|---|
| F1 TG1 | -0.0295 | -0.0000 | keep |
| F2 curing | -0.0121 | +0.1513 | **drop** |
| F3 CR1 | -0.0247 | +0.0001 | keep |
| F4 S2 | +0.0060 | +0.0000 | **drop** |

A52d frozen-S2 rule: the second reading beats the rule reading on 3 of 3 fires, so the frozen S2 would be: second reading pooled (all seven DEV fires, M5 lit shares), theta (a, b, c) = (-0.877, 0.190, -0.892). Moot while the stop rule holds.

## Marshall 2021

| variant | seeds | house bits | house part | AUC | expected lost / recorded | Jaccard | area ratio | abs ln area |
|---|---|---|---|---|---|---|---|---|
| M5 (S1) | 8 | 0.2798 | 0.671 | 0.879 | 1239 / 1196 | 0.460 | 0.83 | 0.183 |
| M6 | 8 | 0.4655 | 1.116 | 0.457 | 2231 / 1196 | 0.439 | 0.70 | 0.353 |
| M6, S1 (F4 off) | 8 | 0.3264 | 0.783 | 0.825 | 910 / 1196 | 0.439 | 0.70 | 0.353 |
| M6, S2 second reading | 8 | 0.3815 | n/a | n/a | n/a | 0.439 | 0.70 | 0.353 |
| M6 seeds 0-3 | 0-3 | 0.4526 | 1.085 | 0.537 | 2207 / 1196 | 0.433 | 0.70 | 0.359 |
| M6 - TG1 (F1 off) | 0-3 | 0.5066 | 1.215 | 0.203 | 2349 / 1196 | 0.425 | 0.71 | 0.347 |
| M6 - curing (F2 off) | 0-3 | 0.4790 | 1.149 | 0.316 | 2265 / 1196 | 0.451 | 0.86 | 0.145 |
| M6 - CR1 (F3 off) | 0-3 | 0.5051 | 1.211 | 0.210 | 2342 / 1196 | 0.443 | 0.72 | 0.332 |

14194 buildings, 1196 destroyed; own-rate bits 0.4170. Outlines: NASA FEDS 2.95 h 19.9 km2 (usable); NASA FEDS 15.27 h 25.3 km2 (usable)

## East Troublesome 2020

| variant | seeds | house bits | house part | AUC | expected lost / recorded | Jaccard | area ratio | abs ln area |
|---|---|---|---|---|---|---|---|---|
| M5 (S1) | 8 | 0.8081 | 1.622 | 0.530 | 73 / 618 | 0.376 | 0.44 | 0.819 |
| M6 | 8 | 0.5643 | 1.133 | 0.436 | 246 / 618 | 0.231 | 0.25 | 1.382 |
| M6, S1 (F4 off) | 8 | 0.8454 | 1.697 | 0.499 | 16 / 618 | 0.231 | 0.25 | 1.382 |
| M6, S2 second reading | 8 | 0.5110 | n/a | n/a | n/a | 0.231 | 0.25 | 1.382 |
| M6 seeds 0-3 | 0-3 | 0.5474 | 1.099 | 0.437 | 285 / 618 | 0.231 | 0.25 | 1.381 |
| M6 - TG1 (F1 off) | 0-3 | 0.5440 | 1.092 | 0.436 | 296 / 618 | 0.231 | 0.25 | 1.384 |
| M6 - curing (F2 off) | 0-3 | 0.5375 | 1.079 | 0.490 | 293 / 618 | 0.382 | 0.45 | 0.802 |
| M6 - CR1 (F3 off) | 0-3 | 0.5463 | 1.097 | 0.436 | 288 / 618 | 0.231 | 0.25 | 1.379 |

5648 buildings, 618 destroyed; own-rate bits 0.4982. Outlines: NASA FEDS 12.32 h 577.7 km2 (usable); NASA FEDS 23.68 h 724.1 km2 (usable); NASA FEDS 36.83 h 741.1 km2 (usable)

## Almeda 2020

| variant | seeds | house bits | house part | AUC | expected lost / recorded | Jaccard | area ratio | abs ln area |
|---|---|---|---|---|---|---|---|---|
| M5 (S1) | 8 | 0.8079 | 1.272 | 0.428 | 2126 / 2402 | 0.022 | 1.85 | 0.615 |
| M6 | 8 | 0.8171 | 1.286 | 0.384 | 2253 / 2402 | 0.020 | 0.56 | 0.872 |
| M6, S1 (F4 off) | 8 | 0.8288 | 1.305 | 0.477 | 1771 / 2402 | 0.020 | 0.56 | 0.872 |
| M6, S2 second reading | 8 | 0.7021 | n/a | n/a | n/a | 0.020 | 0.56 | 0.872 |
| M6 seeds 0-3 | 0-3 | 0.8065 | 1.270 | 0.399 | 1958 / 2402 | 0.019 | 0.57 | 0.862 |
| M6 - TG1 (F1 off) | 0-3 | 0.8253 | 1.299 | 0.377 | 2223 / 2402 | 0.022 | 0.35 | 1.088 |
| M6 - curing (F2 off) | 0-3 | 0.8133 | 1.280 | 0.343 | 2043 / 2402 | 0.019 | 2.11 | 0.746 |
| M6 - CR1 (F3 off) | 0-3 | 0.8146 | 1.282 | 0.376 | 2113 / 2402 | 0.019 | 0.31 | 1.308 |

14976 buildings, 2402 destroyed; own-rate bits 0.6352. Outlines: NASA_FEDS_archive 4.15 h 15.5 km2 (usable); NASA_FEDS_archive 17.25 h 23.1 km2 (usable)

## Pooled (all three fires' buildings)

| variant | seeds | house bits | house part | AUC | expected lost / recorded | Jaccard | area ratio | abs ln area |
|---|---|---|---|---|---|---|---|---|
| M5 (S1) | 8 | 0.5927 | 1.131 | 0.657 | 3437 / 4216 | 0.376 (median) | n/a | n/a |
| M6 | 8 | 0.6327 | 1.207 | 0.408 | 4730 / 4216 | 0.231 (median) | n/a | n/a |
| M6, S1 (F4 off) | 8 | 0.6267 | 1.196 | 0.641 | 2697 / 4216 | 0.231 (median) | n/a | n/a |
| M6, S2 second reading | 8 | 0.5404 | n/a | n/a | n/a | 0.231 (median) | n/a | n/a |
| M6 seeds 0-3 | 0-3 | 0.6202 | 1.184 | 0.416 | 4450 / 4216 | 0.231 (median) | n/a | n/a |
| M6 - TG1 (F1 off) | 0-3 | 0.6497 | 1.240 | 0.357 | 4868 / 4216 | 0.231 (median) | n/a | n/a |
| M6 - curing (F2 off) | 0-3 | 0.6323 | 1.207 | 0.364 | 4601 / 4216 | 0.382 (median) | n/a | n/a |
| M6 - CR1 (F3 off) | 0-3 | 0.6449 | 1.231 | 0.356 | 4744 / 4216 | 0.231 (median) | n/a | n/a |

## S2 fits (a, b, c; p = sigmoid(a + b logit(lit) + c ln(1 + d/100 m)))

| fire scored | rule reading, M6 LOFO | second reading, M5 other DEV fires |
|---|---|---|
| Marshall 2021 | -2.110, 0.001, 0.928 | -0.845, 0.159, -0.809 |
| East Troublesome 2020 | -1.467, 0.373, 0.834 | -0.800, 0.175, -0.973 |
| Almeda 2020 | -0.178, 0.430, -2.369 | -0.758, 0.200, -1.196 |

M5 self-check against results/a41/score (n, destroyed, house bits, own-rate bits, AUC, expected lost): all equal on all three fires.
