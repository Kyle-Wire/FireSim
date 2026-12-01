# A39: which houses burn, with house spacing and the model's neighbour loss

PROTOCOL-FIRE A39 (gridzip-lab 7d6aaeb). Search: gridzip-lab `physics/fire_a39.py`; tables: `scripts/a39_tables.py`. Full output: `search.json`. Chart: `a39.png`. The blind fires are spent (A39): nothing here is a blind result.

## Checks (run first)

- Planted check on eaton_2025 (largest sum p(1-p) under M5): true ssd coefficient -0.8 per ln unit. Pooled winner ['house_canopy', 'ssd']; logistic refit on that fire -0.826 (within 30 %: True). **pass**.
- Noise twin (ssd shuffled inside each fire): offset pass winner ['house_canopy', 'house_flame', 'house_embers', 'house_neighbours_lost'], no-offset pass winner ['building_density', 'house_canopy', 'house_flame', 'wildland_edge', 'house_neighbours_lost']. ssd named: no. **pass**.

## With M5's log-odds as offset (what M5 misses)

Pooled MDL winner: ['house_flame', 'house_embers', 'wildland_edge', 'ssd']; bits saved per reading 0.0660 (block-shuffled nulls: max 0.0634). Thinned rows: 38319.

| Term | Model-derived | In pooled winner | Bootstrap share | Named | Pooled sign | Keeps sign (of 7) | Lowers held-out bits (of 7) | **Lead** |
|---|---|---|---|---|---|---|---|---|
| building_density | no | no | 0.37 | no | - | 4 | 0 | **no** |
| house_canopy | no | no | 0.40 | no | + | 4 | 1 | **no** |
| house_flame | yes | yes | 1.00 | yes | - | 5 | 1 | **no** |
| house_embers | yes | yes | 1.00 | yes | - | 6 | 0 | **no** |
| wildland_edge | no | yes | 0.67 | yes | + | 5 | 0 | **no** |
| ssd | no | yes | 0.77 | yes | + | 7 | 0 | **no** |
| ssd_close | no | no | 0.03 | no | - | 7 | 0 | **no** |
| house_neighbours_lost | yes | no | 0.20 | no | - | 5 | 1 | **no** |

Sign of each term on each fire alone (single-term logistic, M5 offset):

| Term | marshall_2021 | tubbs_2017 | east_troublesome_2020 | camp_2018 | almeda_2020 | eaton_2025 | palisades_2025 |
|---|---|---|---|---|---|---|---|
| building_density | -0.012 | -0.001 | +16673104.078 | +0.103 | +0.003 | -0.042 | -0.028 |
| house_canopy | +5.948 | +0.307 | -2437796866.970 | +5.181 | -6.850 | +5.743 | -9.829 |
| house_flame | -0.138 | -0.118 | +31811260.113 | -1.763 | -0.442 | +0.278 | -0.588 |
| house_embers | -0.694 | -0.713 | +377819155.858 | -1.558 | -0.295 | -0.923 | -1.741 |
| wildland_edge | -0.480 | +0.436 | +685635638.522 | +1.079 | +0.899 | -1.004 | +0.431 |
| ssd | +0.372 | +0.492 | +119055602.798 | +1.073 | +0.114 | +0.657 | +1.133 |
| ssd_close | -0.626 | -0.955 | -38893885.318 | -2.566 | -0.661 | -1.249 | -3.525 |
| house_neighbours_lost | -0.427 | -0.694 | +234760900.269 | -1.037 | +1.004 | -0.175 | -1.502 |

Each fire alone, MDL winner (every 5th building): marshall_2021: ['house_embers']; tubbs_2017: ['building_density', 'house_flame', 'house_embers', 'wildland_edge', 'ssd']; east_troublesome_2020: ['ssd']; camp_2018: ['building_density', 'house_canopy', 'house_flame', 'house_embers', 'ssd']; almeda_2020: ['house_flame', 'ssd_close']; eaton_2025: ['building_density', 'house_flame', 'house_embers', 'wildland_edge', 'ssd']; palisades_2025: ['building_density', 'house_flame', 'house_embers', 'wildland_edge', 'ssd_close']

## No offset (a constant per fire: what explains loss on its own)

Pooled MDL winner: ['house_flame', 'house_embers', 'wildland_edge', 'ssd']; bits saved per reading 0.0523 (block-shuffled nulls: max 0.0517). Thinned rows: 38319.

| Term | Model-derived | In pooled winner | Bootstrap share | Named | Pooled sign | Keeps sign (of 7) | Lowers held-out bits (of 7) | **Lead** |
|---|---|---|---|---|---|---|---|---|
| building_density | no | no | 0.43 | no | - | 3 | 2 | **no** |
| house_canopy | no | no | 0.37 | no | + | 4 | 4 | **no** |
| house_flame | yes | yes | 1.00 | yes | + | 5 | 5 | **no** |
| house_embers | yes | yes | 0.90 | yes | + | 6 | 4 | **no** |
| wildland_edge | no | yes | 0.80 | yes | + | 2 | 5 | **no** |
| ssd | no | yes | 0.80 | yes | + | 7 | 4 | **no** |
| ssd_close | no | no | 0.00 | no | - | 7 | 5 | **no** |
| house_neighbours_lost | yes | no | 0.20 | no | + | 7 | 6 | **no** |

Sign of each term on each fire alone (single-term logistic):

| Term | marshall_2021 | tubbs_2017 | east_troublesome_2020 | camp_2018 | almeda_2020 | eaton_2025 | palisades_2025 |
|---|---|---|---|---|---|---|---|
| building_density | +0.003 | -0.021 | -0.135 | +0.014 | +0.004 | -0.023 | +0.001 |
| house_canopy | -0.589 | +4.033 | +3.776 | +2.786 | -6.073 | +4.867 | -7.580 |
| house_flame | +0.818 | +0.552 | +0.394 | +0.623 | -0.304 | +0.296 | -0.023 |
| house_embers | +1.077 | +0.436 | +1.401 | +1.273 | +0.119 | -0.379 | +0.079 |
| wildland_edge | -0.588 | -0.627 | -2.140 | -0.828 | +0.726 | -0.933 | +0.484 |
| ssd | +0.028 | +0.830 | +0.724 | +0.975 | +0.032 | +0.436 | +0.226 |
| ssd_close | -0.128 | -1.739 | -1.115 | -2.286 | -0.449 | -0.607 | -0.764 |
| house_neighbours_lost | +4.938 | +1.803 | +0.782 | +2.715 | +2.229 | +0.338 | +1.606 |

Each fire alone, MDL winner (every 5th building): marshall_2021: ['house_flame', 'house_neighbours_lost']; tubbs_2017: ['house_flame', 'house_embers', 'wildland_edge', 'ssd']; east_troublesome_2020: ['ssd']; camp_2018: ['building_density', 'house_canopy', 'house_flame', 'house_embers', 'ssd']; almeda_2020: ['wildland_edge', 'ssd_close']; eaton_2025: ['building_density', 'house_flame', 'wildland_edge', 'house_neighbours_lost']; palisades_2025: ['building_density', 'house_canopy', 'wildland_edge', 'house_neighbours_lost']

## Spacing-only model against the baselines (held-out bits per building, lower is better)

Spacing-only = a constant per fire + the no-offset pass's named terms ['house_flame', 'house_embers', 'wildland_edge', 'ssd'], fitted on six fires, scored on the seventh with the mean of the six constants. Without model-derived terms: ['wildland_edge', 'ssd'].

| Fire | n | Spacing-only | Spacing-only, no model terms | M5 | B0 flat 0.284 | B1 | B2 | own rate (in-sample) |
|---|---|---|---|---|---|---|---|---|
| marshall_2021 | 14194 | 0.463 | 0.506 | 0.280 | 0.595 | 0.510 | 0.459 | 0.417 |
| tubbs_2017 | 32832 | 0.521 | 0.561 | 0.573 | 0.693 | n/a (pre-2021) | 0.619 | 0.629 |
| east_troublesome_2020 | 5648 | 0.492 | 0.495 | 0.808 | 0.628 | n/a (pre-2021) | 0.629 | 0.498 |
| camp_2018 | 29948 | 1.456 | 1.523 | 1.132 | 1.216 | n/a (pre-2021) | 1.245 | 0.993 |
| almeda_2020 | 14976 | 0.733 | 0.686 | 0.808 | 0.696 | n/a (pre-2021) | 0.720 | 0.635 |
| eaton_2025 | 65285 | 0.680 | 0.618 | 1.458 | 0.675 | 0.609 | 0.561 | 0.595 |
| palisades_2025 | 28700 | 0.847 | 0.869 | 1.134 | 0.800 | 0.806 | 0.950 | 0.793 |

Spacing-only beats M5 on 5 of 7, B0 on 3 of 7, B1 on 1 of 3, B2 on 3 of 7.

## Tables

| Fire | Buildings (pop. B) | Destroyed | Rate | M5 mean p | SSD median (m) | SSD < 9.6 m | Model neighbours lost (mean) | No footprint within 15 m | Rate with / without footprint |
|---|---|---|---|---|---|---|---|---|---|
| marshall_2021 | 14194 | 1196 | 0.084 | 0.087 | 3.9 | 0.85 | 0.057 | 0.1% | 0.084 / 0.300 |
| tubbs_2017 | 32832 | 5185 | 0.158 | 0.226 | 3.7 | 0.79 | 0.115 | 4.8% | 0.118 / 0.958 |
| east_troublesome_2020 | 5648 | 618 | 0.109 | 0.013 | 11.9 | 0.42 | 0.003 | 5.2% | 0.082 / 0.605 |
| camp_2018 | 29948 | 16493 | 0.551 | 0.338 | 22.6 | 0.29 | 0.167 | 41.0% | 0.282 / 0.938 |
| almeda_2020 | 14976 | 2402 | 0.160 | 0.142 | 3.6 | 0.81 | 0.091 | 3.9% | 0.135 / 0.776 |
| eaton_2025 | 65285 | 9419 | 0.144 | 0.600 | 2.4 | 0.95 | 0.440 | 2.1% | 0.132 / 0.688 |
| palisades_2025 | 28700 | 6845 | 0.239 | 0.256 | 3.2 | 0.81 | 0.173 | 7.9% | 0.187 / 0.837 |

Observed neighbours lost (diagnostic only, it uses the outcome): correlation with destroyed per fire marshall_2021 0.884, tubbs_2017 0.763, east_troublesome_2020 0.593, camp_2018 0.618, almeda_2020 0.944, eaton_2025 0.892, palisades_2025 0.849; with the model's neighbours lost marshall_2021 0.471, tubbs_2017 0.326, east_troublesome_2020 0.040, camp_2018 0.532, almeda_2020 0.090, eaton_2025 0.049, palisades_2025 0.237.

## Disclosures

- Footprints are Overture 2026-11-18.0, which postdates every fire. Destroyed buildings that were not rebuilt have no footprint, so the record's point then takes its distance to the nearest surviving or rebuilt footprint, and missing footprints go with loss (rates above). SSD is therefore partly an outcome proxy on fires with many unrebuilt losses (Camp, Tubbs, East Troublesome). A pre-fire footprint layer is needed before any SSD lead is used.
- SSD counts any other footprint, sheds and garages included.
- Model neighbours lost uses each building's mean lighting minute over the seeds (per-seed minutes are not saved). Calibration fires: the model's buildings are the USGS points; blind fires: the Overture points.
- The engine codes Gaussian residuals of a 0/1 outcome. Its robust sd was switched off: with most residuals exactly 0 it collapsed, and the planted check of a test run (four calibration fires) failed for that reason. Signs, sizes and held-out bits come from a logistic refit on every building.
- B0, B1 and B2 were fitted on the four calibration fires, so they are in-sample there. B1 exists only for 2021+ fires.
- year_built is left out: no open year-built data (Overture carries none). Spread terms wait for their own amendment.
- No address, parcel or value appears in any output; the tables hold no coordinates.
