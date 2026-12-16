# EXP-2026-003: what ranks house loss inside the final perimeter (DEV, saved M5 runs, population B)

AUC = P(reading higher on a destroyed house), per fire; pooled = mean of the fires; '-' = layer missing.

| reading | marshall | east | tubbs | camp | almeda | eaton | palisades | pooled | oriented | same sign | LOFO >= 0.60 | gate p | gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| lit_share | 0.742 | 0.527 | 0.513 | 0.494 | 0.469 | 0.475 | 0.474 | 0.528 | 0.528 (+) | 3/7 | 0/7 | - | - |
| arrival_h | 0.481 | 0.483 | 0.545 | 0.473 | 0.606 | 0.510 | 0.543 | 0.520 | 0.520 (+) | 4/7 | 1/7 | 0.002 | real but small: fixing it buys less than the bar |
| flame_kw_m | - | - | - | - | - | - | - | - | - | - | - | - | missing on every fire |
| n100 | 0.592 | 0.451 | 0.625 | 0.718 | 0.696 | 0.547 | 0.578 | 0.601 | 0.601 (+) | 6/7 | 3/7 | 0.002 | real but small: fixing it buys less than the bar |
| edge_in_m | 0.540 | 0.670 | 0.650 | 0.633 | 0.538 | 0.658 | 0.347 | 0.577 | 0.577 (+) | 6/7 | 4/7 | 0.002 | real but small: fixing it buys less than the bar |
| road_m | 0.417 | - | 0.399 | 0.613 | 0.566 | 0.490 | 0.317 | 0.467 | 0.533 (-) | 4/6 | 2/6 | - | - |
| stream_m | 0.608 | 0.503 | 0.533 | 0.469 | 0.519 | 0.596 | 0.701 | 0.561 | 0.561 (+) | 6/7 | 2/7 | 0.010 | real but small: fixing it buys less than the bar |
| canopy30 | 0.524 | 0.491 | 0.472 | 0.621 | 0.470 | 0.547 | 0.475 | 0.514 | 0.514 (+) | 3/7 | 0/7 | 0.464 | not found |
| burn90 | 0.532 | 0.525 | 0.417 | 0.422 | 0.317 | 0.487 | 0.360 | 0.437 | 0.563 (-) | 5/7 | 2/7 | 0.002 | real but small: fixing it buys less than the bar |

Houses inside: marshall 2172 (1192 destroyed), east 1187 (613 destroyed), tubbs 7097 (5185 destroyed), camp 20749 (16479 destroyed), almeda 2723 (2399 destroyed), eaton 13148 (9382 destroyed), palisades 10484 (6749 destroyed)

Gate: n 57560, groups 1828, planted power 1.0, bar 0.04659250000000001. 
Missing layers: marshall: flame_kw_m (flame intensity at arrival is not saved in the M5 runs); east: flame_kw_m (flame intensity at arrival is not saved in the M5 runs), road_m (no features in the fire's box); tubbs: flame_kw_m (flame intensity at arrival is not saved in the M5 runs); camp: flame_kw_m (flame intensity at arrival is not saved in the M5 runs); almeda: flame_kw_m (flame intensity at arrival is not saved in the M5 runs); eaton: flame_kw_m (flame intensity at arrival is not saved in the M5 runs); palisades: flame_kw_m (flame intensity at arrival is not saved in the M5 runs)

Pass line (proposal item 4): no lead -> H4 dropped as the next lever; house rule waits for better inputs (town fuel map)
