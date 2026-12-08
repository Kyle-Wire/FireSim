# FL0: why the model ranks Almeda's houses backwards (8 Dec 2026)

Diagnostic only, saved runs only (M5 `runs/almeda_2020_M5_72h_ens` and A55 M6c, 8 seeds each). Script
`scripts/fl0_almeda.py`; numbers in `fl0.json`; chart `fl0_almeda.png` (200 m squares, no house points). Rows: the USGS
record joined to model buildings (population B), 14,976 houses, 2,402 burned. House AUC is 0.428 (M5) and 0.411 (M6c).

## What the runs do

1. **Six of eight seeds never leave the ignition cell**, in M5 and in M6c alike (same seeds 0, 2, 3, 5, 6, 7). Each burns one
   30 m cell in 72 h. The ignition point (WFIGS incident point) sits in town: its cell is FBFM 183, and 47 of the 49 cells
   around it are FBFM 91 (urban, not burnable). It lies **1.7 km outside the final perimeter**, south-east of its tip.
2. **The two seeds that escape (1 and 4) overrun.** They burn 550-740 km² in 72 h (M5), against a final perimeter of 11 km².
   Their front first moves at about 53-59 minutes, which looks like an ember jump out of the town cells.
3. So every house's p comes from those two runaway seeds: p = 0.7121 x (share of 8 seeds lighting it), which is 0.13-0.18
   almost everywhere.

## Where it burns houses that survived, and misses houses that burned

- **82 % of rows lie outside the final perimeter**: 12,253 houses, of which 3 burned. The two runaway seeds light 82 % of
  them. Inside the perimeter (2,723 houses, 2,399 burned) they light 69 % of the burned houses and 74 % of the survivors.
  So the model gives the town and hills around the burn more loss than the corridor that burned. That alone makes the
  ranking backwards. Inside the perimeter the AUC is 0.47, which is no skill either.
- **The houses that burned sit on the valley floor along Bear Creek.** The creek here is the main channel from a D8 flow
  path on LANDFIRE's 30 m DEM, draining at least 30 km²; NHD is not on this machine.

  | Reading | AUC alone (as a score) | Burned (median) | Survived (median) |
  |---|---|---|---|
  | Distance to the creek | 0.25, so 0.75 for nearness | 247 m | 594 m |
  | Height above the creek | 0.21, so 0.79 for lowness | 6 m | 21 m |
  | Other buildings within 100 m | 0.75 | 36 | 21 |

  - Burn rate by distance to the creek: 35 % within 212 m, 1 % beyond 1 km.
  - Burn rate by height above the creek: 36 % for the lowest fifth, 1 % above 23 m.
  - Model p across those same bins is flat (0.13-0.16).
- The 913 burned houses with p < 0.1 are the dense valley-floor corridor: median 256 m from the creek, 7 m above it, 35
  neighbours. On the chart they are the dark squares inside the red line.
- Fuel at the house: 74 % of rows are FBFM 91. Burned houses have almost no burnable cell in their 90 m ring (median share
  0); survivors have more (0.11). The model scores burnable rings a little higher (p 0.17 against 0.12), which is backwards
  here. The EVT riparian share in the 90 m ring shows nothing useful at 30 m: most rings have none.
- **Added with the downloaded lines (Kyle's yes, 8 Dec 12:45 PM ET): I-5 is the sharpest single reading.**
  - Data: TIGER/Line 2023 primary roads and named NHD flowlines.

  | Reading | AUC alone | Burned (median) | Survived (median) |
  |---|---|---|---|
  | Nearness to I-5 | 0.865 | 428 m | 1,170 m |
  | Nearness to NHD Bear Creek | 0.83 | 281 m | 883 m |
  | Nearness to the DEM channel | 0.75 | | |

  - Burn rate by distance to I-5: 49 % within about 520 m, 1 % beyond 1.2 km.
  - Burn rate by distance to Bear Creek: 44 % within about 310 m, 0 % beyond 1.4 km.
  - In this valley I-5 and Bear Creek run side by side, so the two are one corridor, not two separate causes. Model p is flat
    across both (0.13-0.16).

## What this points to (for the coordinator's next fix)

The backwards ranking is first a **spread** problem, not a house-loss problem:
- (a) The start point is in town, outside the burn, so 6 of 8 seeds die. A start inside the perimeter's south-east tip, on
  the greenway, would test this. The ignition is an IRWIN incident point, not a surveyed origin.
- (b) Seeds that escape do not stay in the creek corridor. The Almeda fire ran north-west along the Bear Creek greenway: a
  narrow strip of riparian brush and grass through town, on the valley floor, pushed by a strong south-east wind. In the
  model the strip is mostly FBFM 91, so the fire cannot carry along it and instead spreads into the open hills on both sides.

A riparian-corridor fuel fix for cells along the creek and on the valley floor (low height above the channel) fits both
readings. So might a check of the ignition point. Each would be one fast-loop line with seeds 0-3.

M6c changes none of this. It has the same 2 seeds escaping, 585-600 km², AUC 0.41.
