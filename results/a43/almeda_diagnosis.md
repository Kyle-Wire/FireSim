# A43 step 1: why Almeda's seeds die at ignition or run away

PROTOCOL-FIRE A43 step 1 (gridzip-lab bcfc391). **Diagnosis only: no model change and no new runs.** The landscape is
loaded the way `scripts/run_fire.py` loads it under the frozen command: LANDFIRE 2016 Remap FBFM40, F1 fuel disturbance
"ads", and road rule R1 with L_cross 0. Seed behaviour comes from the saved stdout of all 16 existing 72 h seeds
(A41 M5 + N1 and A38 M5). Script: `scripts/a43_almeda_diagnosis.py`. Numbers: `almeda_diagnosis.json`. Chart:
`almeda_ignition.png`.

## Answer

- **The reported ignition point is in town.** FBFM 91 (urban, nonburnable) makes up 94 % of the 30 m cells within
  100 m, 75 % within 250 m and 62 % within 500 m.
  - The point is the WFIGS / IRWIN incident point, not a surveyed origin.
- **The ignition circle lands on one burnable cell.** The 15 m circle lights 9 solver cells (10 m), which fall in two
  30 m cells:
  - one FBFM 91 cell, EVT "Developed-Low Intensity";
  - one TL3 cell (moderate-load conifer litter), EVT "Western Cool Temperate Urban Evergreen Forest", an urban tree patch.
- **That TL3 cell is isolated.** Within 100 m the only other burnable cell is one more TL3 cell, touching it at a
  corner (a two-cell patch, about 0.002 km2). The nearest burnable fields (GR1/GR2 grass, TL6/TL8 litter) start 150 to
  250 m away.
  - TL3 cannot carry the fire across FBFM 91.
  - The road rule does not help near the ignition. It finds no thin-barrier cells within 100 m, 6 within 250 m and 34
    within 500 m. None touches the patch, so they cannot help it.
  - So the fire survives only if the burning TL3 patch sends embers that land in burnable fuel in the first hour.
- **What the seeds show.** Seeds 1 and 4 run away; seeds 0, 2, 3, 5, 6 and 7 die. This holds for **both M5 and
  M5 + N1**, seed by seed, so N1 plays no part in it.

  | Seed | Hour 1, M5: area km2 / embers / spot fires | Hour 1, N1 | Hour 2, M5 | Hour 2, N1 | Hour 72 area, M5 / N1 (km2) |
  |---|---|---|---|---|---|
  | 0, 2, 3, 5, 6, 7 | 0.0 / 0 / 0 | 0.0 / 0 / 0 | 0.0 / 0 / 0 | 0.0 / 0 / 0 | 0.0 / 0.0 (never an ember) |
  | 1 | 0.0 / 101 / 1 | 0.1 / 1,160 / 16 | 0.8 / 5,020 / 67 | 10.3 / 29,315 / 472 | 550 / 594 |
  | 4 | 0.0 / 151 / 2 | 0.1 / 437 / 9 | 5.0 / 16,765 / 236 | 5.5 / 19,355 / 270 | 666 / 835 |

  - In the dead seeds no ember is ever launched, in any of 72 hours.
  - In the two live seeds the first hour launches 100 to 1,200 embers and lands 1 to 16 spot fires. By hour 3 they burn
    24 to 52 km2. The mapped area was 23 km2 at 17 h.
  - So the knife-edge is a seeded draw inside the ignition hour: whether the one TL3 patch launches any ember at all.
    After that the run is unchecked: once in the grass and litter mosaic, nothing stops it (A43's runaway).
- **The mapped burn is partly urban.** Inside the NASA FEDS outlines the fire was scored against:

  | Outline | FBFM 91 share | Would burn under A43's U1 rule (FBFM 91 with EVT Developed-Low / -Medium / -Open Space) | Largest class |
  |---|---|---|---|
  | 4.15 h | 29.9 % | 14.1 % | GR2 45 % |
  | 17.25 h (scored) | 35.9 % | 16.9 % | GR2 41 % |

  Roughly a third of what burned is cells M5 treats as nonburnable.

## What U1 would change here (not run; class rule from A43 step 3, applied to the map only)

- Within 100 m of ignition, U1 would make 69 % of cells burnable as FM9. Burnable now or under U1: 74 % within 100 m,
  81 % within 250 m, 81 % within 500 m.
- The ignition would no longer sit in a nonburnable sea. U2 in the sandbox (an ignition beside a greenway surviving in
  ≥7 of 8 seeds) tests exactly this.

## Limits

- One fire. The ignition point is an incident location.
  - A shift of 150 to 250 m to the south-west or east, into the grass, would very likely remove the knife-edge without U1.
  - The point's error is not stated in WFIGS, so this is a sensitivity, not a finding.
- The fuels are LF 2016 Remap, the best version before the fire still distributed (VERSION.md). They miss disturbances
  from 2017 to 2019.
- Hour lines come from stdout at whole hours. Sub-hour ember timing is not saved.
- FM9 for U1 is checked against its source in FireSim `docs/sources/fuels/int30_table7_fm9.txt` (Albini 1976, Table 7).
