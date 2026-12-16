# EXP-2026-003: What ranks house loss inside the burned area?  (short proposal, T0)

Model / component: FireSim M5 house loss        Owner (thread): Improve the fire model under the new standard        Date: 11 Dec 2026        Status: Proposed
Champion commit: M5 (default branch)            Candidate branch/commit: none (scoring only, saved runs + open layers already on THE-COW)

1. **Question.** EXP-2026-002 found M5 ranks houses inside the final perimeter at a coin flip on 6 of 7 DEV fires (AUC 0.47-0.53; Marshall 0.74). Is that because the model's per-house signal (lit share, arrival hour, flame intensity at arrival) carries no information, or because the readings that do carry it (house density within 100 m, distance from the perimeter edge, nearness to a main road or creek corridor, canopy within 30 m, burnable share in the 90 m ring) are not in the house rule at all? Kills H4 ("house rule too flat") if no reading clears the gate.
2. **Prediction** (before reading). At least one reading not in the model ranks inside-perimeter loss at AUC >= 0.65 pooled with the same sign on >= 5 of 7 fires: density within 100 m first (Almeda FL0 0.75), then distance into the perimeter. The model's own lit share stays <= 0.55 pooled. FL6 found density weak on the whole population; inside the perimeter it should be stronger, because reach no longer dilutes it.
3. **Test.** T0, saved M5 runs (a52_score.m5_run, 8 seeds), population B houses inside each fire's final perimeter only. Per fire and pooled (fires weighted equally): AUC of each reading; then `physlib.residuals.gate` on the inside-perimeter house residual table (group = fire, 500 m map tiles inside a fire; sidecar with uses_obs; bucket DEV), and leave-one-fire-out transfer of the best two readings. Script `scripts/exp003_inside_ranking.py`, fresh code.
4. **Pass line.** A reading is a lead only if: pooled AUC >= 0.65, same sign on >= 5 of 7 fires, it passes the gate (group-aware p <= 0.05, planted test found), and leave-one-fire-out AUC >= 0.60 on at least 5 fires. No lead -> H4 is dropped as the next lever and the house rule waits for better inputs (town fuel map). A lead -> a short proposal for a house-rule switch with its own sandbox case.
5. **Cost.** Minutes of CPU on THE-COW. Cheaper test considered: Almeda alone (FL0 already did it); the open part is whether it holds across fires.

## Result (append only, never edit the lines above)

**11 Dec 2026, run on THE-COW** (`scripts/exp003_inside_ranking.py`, 139 s on 2 CPU threads; `results/exp003/score.json`, `TABLE.md`,
`inside_ranking.png`, residual table `residuals_inside.csv` + `.meta.json`, bucket DEV, 57,560 houses, 1,828 groups = fire x 500 m tile).
AUC inside the final perimeter (P(reading higher on a destroyed house)); pooled = mean of the fires.

| reading | Marshall | ET | Tubbs | Camp | Almeda | Eaton | Palisades | pooled (oriented) | same sign | LOFO >= 0.60 | gate p |
|---|---|---|---|---|---|---|---|---|---|---|---|
| lit_share (model) | 0.742 | 0.527 | 0.513 | 0.494 | 0.469 | 0.475 | 0.474 | 0.528 | 3/7 | 0/7 | (in y) |
| arrival_h (model) | 0.481 | 0.483 | 0.545 | 0.473 | 0.606 | 0.510 | 0.543 | 0.520 | 4/7 | 1/7 | 0.002 |
| n100 | 0.592 | 0.451 | 0.625 | 0.718 | 0.696 | 0.547 | 0.578 | **0.601** | 6/7 | 3/7 | 0.002 |
| edge_in_m | 0.540 | 0.670 | 0.650 | 0.633 | 0.538 | 0.658 | 0.347 | 0.577 | 6/7 | 4/7 | 0.002 |
| road_m | 0.417 | missing | 0.399 | 0.613 | 0.566 | 0.490 | 0.317 | 0.533 (-) | 4/6 | 2/6 | not gated (missing on ET) |
| stream_m | 0.608 | 0.503 | 0.533 | 0.469 | 0.519 | 0.596 | 0.701 | 0.561 | 6/7 | 2/7 | 0.010 |
| canopy30 | 0.524 | 0.491 | 0.472 | 0.621 | 0.470 | 0.547 | 0.475 | 0.514 | 3/7 | 0/7 | 0.464 |
| burn90 | 0.532 | 0.525 | 0.417 | 0.422 | 0.317 | 0.487 | 0.360 | 0.563 (-) | 5/7 | 2/7 | 0.002 |

flame_kw_m: not saved by the M5 runs, missing on every fire. East Troublesome has no TIGER primary road in its box.
Gate (physlib.residuals.gate, gridzip-resid 8277a3d, imported as a library): planted power 1.0; arrival_h, n100, edge_in_m,
stream_m and burn90 are real (p <= 0.01) but each buys less than the bar (10 % of the typical miss); canopy30 not found.

Pass line: **no lead**. No reading reaches pooled AUC 0.65; the best, density within 100 m (0.601, 6/7 same sign), holds
LOFO >= 0.60 on only 3 of 7 fires; distance into the perimeter 0.577, 4 of 7. -> H4 ("house rule too flat") is dropped as
the next lever; the house rule waits for better inputs (town fuel map).
Prediction check: a reading at >= 0.65 pooled **wrong**; density ranked first **right** (0.601, then distance in 0.577);
lit share <= 0.55 pooled **right** (0.528). Density is stronger inside the perimeter than FL6 found on the whole population,
but not strong enough.
Limits: distance into the perimeter uses the observed outline (a forecast would need the model's own); population B on
the blind fires joins records to model buildings within 15 m; per-fire AUCs are within-fire, so the pooled mean hides that
Palisades runs the other way on distance in, roads and burnable ring.
