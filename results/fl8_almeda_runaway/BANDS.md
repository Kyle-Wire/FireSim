# Almeda FL2+3: over-burn by hour band and by head, flank and back (11 Dec 2026)

Script `scripts/fl8_tiles.py`; `fl8_bands.json`. Saved seeds 0-3, no new run. Over-burned = burned by the model within 72 h,
outside the WFIGS final perimeter. km2, mean of 4 seeds.

Corridor line: WFIGS incident point to the perimeter's far (Medford) end, 15.4 km, bearing 326 degrees.

| | 0-6 h | 6-12 h | 12-24 h | 24-72 h | all |
|---|---|---|---|---|---|
| All over-burn | 96.0 | 100.2 | 176.0 | 255.5 | 627.7 (100 %) |

**Corridor frame** (flank = beside the line; head = past its far end; back = behind the start):

| | 0-6 h | 6-12 h | 12-24 h | 24-72 h | all |
|---|---|---|---|---|---|
| head | 9.1 | 32.9 | 65.8 | 168.8 | 276.5 (44 %) |
| flank | 86.8 | 66.5 | 105.2 | 66.7 | 325.1 (52 %) |
| back | 0.1 | 0.9 | 5.1 | 20.0 | 26.0 (4 %) |

**By bearing from the start** (head = within 45 degrees of the line; back = more than 135):

| | 0-6 h | 6-12 h | 12-24 h | 24-72 h | all |
|---|---|---|---|---|---|
| head | 93.4 | 91.7 | 116.1 | 178.3 | 479.5 (76 %) |
| flank | 2.6 | 8.3 | 58.5 | 75.8 | 145.2 (23 %) |
| back | 0.0 | 0.2 | 1.4 | 1.3 | 3.0 (0 %) |

Flank sides, corridor frame: north-east 146 km2, south-west 179 km2.

The two frames answer different questions. By bearing, most of the burn runs the right general way, in a wide fan. In the
corridor frame, the early burn is beside the real strip, not past its end.

## Tile table

`almeda_fl23_tiles.csv` + `.meta.json`, form "physlib-residual-table/1" (passes `residuals.check` at gridzip-lab 8277a3d).
One 6 x 6 grid turned to the corridor line, the same for every seed. 101 rows, not 144: a tile a seed never burned has no
arrival time, so it has no row (seeds 0-3: 24, 22, 25, 30 rows).

- The groups are four seeds of one fire with one wind field. They are not independent fires, so a gate pass here is weak.
- Along, across and head/flank/back are marked `uses_obs`, because the line ends at the observed perimeter. They can be
  shown but cannot become a lead.
- `green_flag` is any land reading green, mostly conifer forest. Green farmland is `green_ag_share`.
- All runs start from the WFIGS point, about 1.6 km from the reported origin (`REFERENCE_CHECK.md`).
