# A40: house spacing re-measured on outlines mapped before each fire

PROTOCOL-FIRE A40 (gridzip-lab 170049d). Search: gridzip-lab `physics/fire_a39b.py` (A39 unchanged, Bernoulli code; the code passed its own checks first, `results/physics/bernoulli_checks.json`). Same five fires on A39's 2026 outlines with the same code: `a39_outlines_5fires.json`. Chart: `a40.png`.

## Fires and outlines

Tubbs 2017 and Camp 2018: **no pre-fire outlines**, left out. Every Microsoft outline in their boxes comes from imagery captured after the fire (Camp: 12 Dec 2018; Tubbs: 2019-2020), the June 2018 release-1 files are no longer public, and no Overture release predates them.

| Fire | Pre-fire outlines | Damage points with an outline within 15 m: A40 | A39 (2026 Overture) | Loss rate with / without an outline, A40 | A39 |
|---|---|---|---|---|---|
| marshall_2021 | Microsoft (release 1 + release 2 captured 2018-10 to 2019-04) | 97.1% | 99.9% | 0.085 / 0.066 | 0.084 / 0.300 |
| east_troublesome_2020 | Microsoft release 1 (June 2018, undated imagery) | 90.0% | 94.8% | 0.105 / 0.151 | 0.082 / 0.605 |
| almeda_2020 | Microsoft release 2 (captured 2018-11 to 2019-10) | 98.5% | 98.1% | 0.161 / 0.139 | 0.146 / 0.910 |
| eaton_2025 | Overture 2024-12-18.0 | 99.7% | 99.6% | 0.144 / 0.234 | 0.143 / 0.555 |
| palisades_2025 | Overture 2024-12-18.0 | 99.4% | 94.9% | 0.238 / 0.275 | 0.203 / 0.909 |

## Checks

- Planted (Eaton, ssd -0.8): pooled winner ['ssd', 'ssd_close'], ssd -0.553 pooled, -0.808 on the fire alone. **pass**.
- Noise twin: offset winner ['building_density', 'house_flame', 'house_embers', 'wildland_edge']; no-offset winner ['building_density', 'house_neighbours_lost']. **pass**.

## With M5's log-odds as offset

Pooled winner, pre-fire outlines: ['building_density', 'house_flame', 'house_embers', 'wildland_edge', 'ssd'] (bits saved 0.1298, null max 0.1128). On 2026 outlines: ['building_density', 'house_flame', 'house_embers', 'wildland_edge', 'ssd'].

| Term | Coef (pre-fire) | Named | Keeps sign (of 5) | Lowers held-out bits (of 5) | **Lead** | Coef, 2026 outlines | Lead, 2026 outlines |
|---|---|---|---|---|---|---|---|
| building_density | -0.032 | yes | 4 | 3 | **no** | -0.023 | no |
| house_canopy | - | no | 3 | 3 | **no** | - | no |
| house_flame | -0.931 | yes | 4 | 3 | **no** | -1.047 | no |
| house_embers | -0.893 | yes | 5 | 4 | **lead** | -0.868 | lead |
| wildland_edge | -0.822 | yes | 3 | 3 | **no** | -0.691 | no |
| ssd | -0.451 | yes | 3 | 2 | **no** | 0.525 | lead |
| ssd_close | - | no | 3 | 1 | **no** | - | no |
| house_neighbours_lost | - | no | 4 | 4 | **no** | - | no |

## No offset

Pooled winner, pre-fire outlines: ['building_density', 'ssd', 'house_neighbours_lost'] (bits saved 0.0235, null max 0.0000). On 2026 outlines: ['building_density', 'house_canopy', 'ssd', 'house_neighbours_lost'].

| Term | Coef (pre-fire) | Named | Keeps sign (of 5) | Lowers held-out bits (of 5) | **Lead** | Coef, 2026 outlines | Lead, 2026 outlines |
|---|---|---|---|---|---|---|---|
| building_density | -0.018 | yes | 2 | 0 | **no** | -0.011 | no |
| house_canopy | - | no | 3 | 1 | **no** | -1.373 | no |
| house_flame | - | no | 3 | 2 | **no** | - | no |
| house_embers | - | no | 4 | 0 | **no** | - | no |
| wildland_edge | - | no | 3 | 1 | **no** | - | no |
| ssd | -0.361 | yes | 3 | 3 | **no** | 0.247 | no |
| ssd_close | - | no | 3 | 2 | **no** | - | no |
| house_neighbours_lost | 1.316 | yes | 5 | 3 | **no** | 1.413 | no |

## Held-out bits per building (lower is better)

Spacing-only = fire constants + the no-offset named terms ['building_density', 'ssd', 'house_neighbours_lost'] (pre-fire) / ['building_density', 'house_canopy', 'ssd', 'house_neighbours_lost'] (2026 outlines), fitted on four fires, scored on the fifth.

| Fire | Spacing-only, pre-fire | Spacing-only, 2026 outlines | M5 | B0 | B1 | B2 |
|---|---|---|---|---|---|---|
| marshall_2021 | 0.426 | 0.426 | 0.280 | 0.595 | 0.510 | 0.459 |
| east_troublesome_2020 | 0.533 | 0.478 | 0.808 | 0.628 | n/a | 0.629 |
| almeda_2020 | 0.694 | 0.708 | 0.808 | 0.696 | n/a | 0.720 |
| eaton_2025 | 0.608 | 0.654 | 1.458 | 0.675 | 0.609 | 0.561 |
| palisades_2025 | 0.840 | 0.863 | 1.134 | 0.800 | 0.806 | 0.950 |

Spacing-only (pre-fire) beats M5 on 4 of 5, B0 on 4 of 5, B1 on 2 of 3, B2 on 4 of 5.

## Disclosures

- A40 named Microsoft's 2018 release; its files are no longer public, so the legacy release-2 files (which keep release-1 outlines) were used, keeping release-1 outlines and release-2 outlines whose capture range ends before the ignition. A fire was to be left out if under 90 % of its outlines qualified (only Tubbs and Camp, at 0 %).
- East Troublesome's outlines are release-1 only: released June 2018, imagery dates not given.
- Overture 2024-12-18.0 came from the Fused mirror on Source Cooperative (Overture keeps two months of releases); newest source update in the Eaton and Palisades boxes 2024-11-29/30.
- Microsoft's outlines are machine-traced from imagery and Overture's are mostly OpenStreetMap: the two sources differ in how they split attached buildings and outbuildings, so SSD levels are not comparable across sources; each fire has one source.
- Calibration fires: the model's buildings and the record are the USGS points; the blind fires: Overture 2026 points for the model (M5 ran on them, unchanged).
- Every download, with its licence, is in data/prefire_downloads.jsonl (not committed: data folder) and copied to results/a40/DOWNLOADS.jsonl. No address, parcel or value in any output.
