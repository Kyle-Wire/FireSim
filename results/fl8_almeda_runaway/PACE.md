# Almeda FL2+3: is the head too fast, or only the fire too wide? (11 Dec 2026)

Script `scripts/fl8_pace.py`, numbers `fl8_pace.json`. Saved seeds, no new run. Distances run along the corridor line and count
from Almeda Drive. The runs start 1.6 km behind it. Band = within 1 km of the line. Reach = 99th percentile of the burned cells.

## (a) Head distance against time

| | Burned km2 | Reach inside the band, km | Reach of the whole burn, km | Share of burn inside the band |
|---|---|---|---|---|
| Satellite outline (FEDS), 4.15 h | 15.5 | 10.4 | 10.4 | 94 % |
| FL2+3 at 4.15 h, mean of 4 | 65.8 | 9.7 (6.5 to 11.2) | 14.7 | 14 % |
| Satellite outline (FEDS), 17.25 h | 23.1 | 13.2 | 13.2 | 91 % |
| FL2+3 at 17.25 h, mean of 4 | 298 | 18.1 (16.6 to 19.6) | 20.8 | 8 % |

FL2+3 at the other hours (band reach, seeds 0-3): 2 h: 9.2, -0.4, -1.3, 2.4 km; 6 h: 14.2, 14.6, 15.8, 16.0; 12 h: 16.5, 16.6, 19.0, 17.8.

| First fire inside the band at | Along the line | Press report | FL2+3, seeds 0-3 |
|---|---|---|---|
| Talent | 7.0 km | about 2 h | 2.0, 3.4, 4.1, 2.8 h |
| Phoenix | 10.8 km | about 4 h | 3.4, 4.9, 4.8, 3.9 h |
| Medford's south limit | 13.4 km | about 5.5 h | 4.2, 5.4, 5.1, 4.3 h |
| 1,000 acres (4 km2) burned | | about 5.5 h | 1.4, 2.7, 3.0, 2.2 h |

**Reading: down the corridor the head arrives at about the right time for the first 4 to 5.5 hours. The width is wrong.** Two limits:
the model starts 1.6 km further back, so its head is somewhat faster than the times alone show; and outside the corridor, on
the open ground to the north-east, the front is clearly too fast (14.7 km against 10.4). After about 6 h the model also fails to stop at the Medford end.

The press times were passed on by the coordinator and not checked here. The county's timeline gives evacuation notices, not
arrivals. FEDS at 4.15 h is 15.5 km2 and the press figure is 4 km2 at 5.5 h: the two records disagree about area.

## (c) Fire in town and other non-burnable cells (FBFM 91-99)

| FL2+3, range over 4 seeds | 17.25 h | 72 h |
|---|---|---|
| Burned area in 91-99 cells | 7.2-9.5 km2 (about 3 % of the burn) | 13.3-15.8 km2 |
| Houses lit, all | 38,974-50,150 | 66,794-77,963 |
| Houses lit in 91-99 cells | 25,643-33,264 (about 65 % of all lit) | 41,615-51,080 |
| of those, over 60 m from any burned cell | 52-54 % | 54-58 % |

- None of the burned area in 91-99 cells comes from houses lighting the ground beside them: that route (TG1) is off in these
  runs. These cells have no spread rate, so what shows there should be the edge of the front drawn at 10 m; that cause was not tested.
- Houses carry fire through town without burning ground. Flame reaches a house only within 40 m, so a lit house over 60 m from
  any burned cell was lit by an ember or a neighbour. Burning houses also throw embers that can start ground fires further on.
  How much that matters is read (b), one instrumented seed (`scripts/fl8_cause.py`): written, not run, held by Kyle's pause.
