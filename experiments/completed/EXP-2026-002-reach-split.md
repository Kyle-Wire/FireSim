# EXP-2026-002: Reach vs ranking split of M5's house error on the seven DEV fires  (short proposal, T0-T3)

Model / component: FireSim M5, house loss + spread        Owner (thread): Improve the fire model under the new standard        Date: 11 Dec 2026        Status: Proposed
Champion commit: M5 (default branch 203097c)              Candidate branch/commit: none (diagnostic, saved runs only)

1. **Question.** Is the house error on the over-spread fires (Eaton, Almeda, Palisades) mostly *reach* (houses outside the real final perimeter that the model lights) or *ranking* (which houses burn inside it)? Reach-dominated kills H4 (house model too flat) as the next lever and points to spread inputs (H1 fuel, H2 wind, H3 stop); ranking-dominated kills H1-H3 as the house lever. Per hour, it also says whether Eaton's over-reach comes before or after its wind event (H3).
2. **Prediction** (written before reading). On Eaton, Almeda and Palisades, at least two thirds of the excess house bits (model bits minus the fire's own-rate bits, summed per house) come from houses outside the final perimeter. Inside the perimeter AUC stays under 0.6 on Eaton and Almeda (Almeda FL0: 0.47). On Marshall the split is mostly inside (it is already good). Eaton's over-burn: more than half arrives before 12 h (during the wind event), so H3 is not Eaton's main cause.
3. **Test.** T0/T3 read of saved runs, no new fire runs: Eaton and Palisades M5 8-seed A41 runs, Almeda/Marshall/ET A55 M5 runs, Camp/Tubbs M5 runs; A52 scorer population B, S1. Per fire: excess bits inside vs outside the final perimeter; AUC inside; model burned km2 outside the perimeter by hour (3, 6, 12, 17, end); on which side of the run axis the over-burn lies (H2). Script `scripts/exp002_reach_split.py` (new, scoring only). DEV only.
4. **Pass line.** Diagnostic, so the rule picks the lever: if reach share >= 2/3 on at least 2 of the 3 over-spread fires, the next fix proposals target spread location (fuel map, wind), and house-only ideas (density, corridor terms in the house rule) wait. If reach share < 1/3 on 2 of 3, the reverse. In between: both, and say so. Drop the "reach" framing if outside-perimeter houses hold under 20 % of excess bits on all three.
5. **Cost.** Minutes of CPU on THE-COW (saved runs live there; the cloud does not have them). No GPU. Cheaper test considered: Almeda alone, already done (FL0); the other fires are the open part.

## Result (append only, never edit the lines above)

**11 Dec 2026, run on THE-COW** (`scripts/exp002_reach_split.py`, 30 s CPU; `results/exp002/score.json`, `TABLE.md`, `reach_split.png`).
Self-check: overall S1 bits, own-rate bits and AUC equal A41's stored M5 numbers on all 7 fires.

| fire | excess bits in / out | reach share | AUC inside / all | burned km2 outside final perimeter at 12 h / 17 h / end | outside at end, left / right of axis |
|---|---|---|---|---|---|
| Marshall | -1505 / -442 | 0.23 | 0.742 / 0.879 | 8.0 / n/a / 8.0 (14 h run) | 1.5 / 6.4 |
| East Troublesome | 2344 / -593 | -0.34 | 0.527 / 0.530 | 17.0 / 22.0 / 55.9 | 18.2 / 37.6 |
| Tubbs | -3605 / 1757 | -0.95 | 0.513 / 0.811 | 42.3 / 55.0 / 56.2 | 21.3 / 34.8 |
| Camp | 13268 / -9100 | -2.18 | 0.494 / 0.765 | 13.7 / 45.0 / 91.9 | 85.6 / 6.3 |
| Almeda | 2840 / -254 | -0.10 | 0.469 / 0.428 | 45.2 / 68.9 / 150.1 | 100.2 / 49.9 |
| Eaton | -9265 / 65573 | 1.16 | 0.475 / 0.413 | 7.5 / 24.0 / 386.9 | 48.5 / 338.3 |
| Palisades | 9458 / 332 | 0.03 | 0.474 / 0.621 | 0.1 / 0.1 / 44.6 | 10.2 / 34.5 |

Pass line: reach share >= 2/3 on 1 of 3 over-spread fires (Eaton), < 1/3 on 2 of 3 (Almeda, Palisades) -> **ranking first**:
the next proposals target which houses burn inside the perimeter; Eaton is the exception (reach).
Prediction check: reach >= 2/3 on all three **wrong** (Almeda and Palisades are ranking). Inside AUC < 0.6 on Eaton and Almeda
**right** (0.475, 0.469; Palisades also 0.474). Marshall mostly inside: both parts beat the own rate, so it has no excess to split.
Eaton over-burn before 12 h **wrong**: 7.5 of 386.9 km2 outside by 12 h, 24.0 by 17 h; almost all of it comes after 17 h, on
the right of the run axis (338 vs 48 km2). That points at H3 (the fire does not stop after the wind event), not against it.
Limits: "outside" houses on Almeda, Eaton and Palisades are mostly population B's 2 km ring of model buildings with no record
(scored as survived), so the reach share depends on that ring; a signed share outside 0-1 means the parts have opposite signs.
