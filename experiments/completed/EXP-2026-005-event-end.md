# EXP-2026-005: Does M5's wind-event end come too late (held-edge rule switching on late)?  (short proposal, T0)

Model / component: FireSim M5 held-edge rule (A24 H3, `scripts/wind_event.py` cut)        Owner (thread): Improve the fire model under the new standard        Date: 11 Dec 2026        Status: Proposed
Champion commit: M5 (default branch)                                                  Candidate: none (scoring only, saved runs + station records already on disk)

1. **Question.** EXP-2026-004: 310 of Eaton's 363 km2 of late outside burn comes between 17 h and the held-edge start at 56 h, in 5-10 m/s and RH < 20 %. The cut is "first hour after the peak from which the 3-h running HRRR box mean stays under half the peak to the end of the window", a strict test that a later, smaller wind bump or a big mountainous box can push late. Does a station-based end (the same A17 cut on the stations already in each config), or the cut without "to the end" (first hour under half the peak for >= 6 h), fall much earlier, and how much of the late over-burn would an earlier hold have stopped, at what cost inside the perimeter?
2. **Prediction** (before reading). On Eaton the station cut is >= 12 h earlier than 56 h. Burn outside the perimeter between the station cut and 56 h is >= 50 % of Eaton's late outside burn, while burn inside the perimeter in that window is < 10 % of the inside area the model burned. Almeda (29 h) and Palisades (35 h) move less (<= 8 h). Marshall, Tubbs, ET (controls) move <= 3 h.
3. **Test.** T0. (a) Cut hours per fire: HRRR box (as M5), HRRR box with the ">= 6 h" form, each station alone and the station median with the A17 form, from station series on disk (no new fetches; missing stations listed). (b) From the saved M5 arrival maps (8 seeds): km2 outside and inside the final perimeter first burned between each alternative cut and M5's cut. This is an upper bound on what an earlier hold saves, not a model run. Script `scripts/exp005_event_end.py`, fresh code.
4. **Pass line.** Lead if, on Eaton and on at least one of Almeda/Palisades, some alternative cut is >= 8 h earlier, the outside burn in the gap is >= 40 % of that fire's late outside burn, and the inside burn in the gap is <= 10 % of its inside area; with controls moving <= 3 h. A lead goes to a sandbox case and then a 4-seed fast-loop row (needs its own short proposal). Otherwise drop the event-end framing; the late over-burn then points at fuel moisture/curing or suppression, which this model has no data for.
5. **Cost.** Minutes of CPU on THE-COW, <= 2 threads. Pre-approved under the coordinator's standing T0-T2 approval (11 Dec).

## Result (append only, never edit the lines above)

**11 Dec 2026, run on THE-COW** (`scripts/exp005_event_end.py`, 123 s on 2 CPU threads; `results/exp005/score.json`, `TABLE.md`, `event_end.png`).
M5's cut recomputed with `wind_event.cut_hour` equals each run's own hold_from on all 7 fires (Eaton 56, Almeda 29, Palisades 35,
Marshall 6, Tubbs 17, ET 27; Camp 24 = window end, its run has no held-edge rule). All 42 station files named in the configs are on disk.

| fire | M5 cut | HRRR >=6h cut | station median cut | gap outside km2 (% of late outside) | gap inside km2 (% of inside) |
|---|---|---|---|---|---|
| Eaton | 56 | 22 | 27 | >=6h: 289 (80 %); median: 270 (74 %) | >=6h: 0.4 (1 %); median: 0.1 (0 %) |
| Almeda | 29 | 29 | 56 (later) | 0 | 0 |
| Palisades | 35 | 35 | 38 (later) | 0 | 0 |
| Marshall (control) | 6 | 6 | 9 | 0 | 0 |
| Tubbs (control) | 17 | 17 | 44 (later) | 0 | 0 |
| East Troublesome (control) | 27 | 27 | 29 | 0 | 0 |
| Camp | 24 | 24 | 14 | median: 69 (the gap starts before 17 h) | median: 131 (31 %) |

Single stations scatter widely (Eaton 8-60 h, Almeda 28-60 h, Tubbs 8-44 h); per-station rows are in TABLE.md.

Pass line: **no lead** -> drop the event-end framing. As written: Eaton passes (HRRR >=6h form 34 h earlier, 80 % of its late
outside burn in the gap, 1 % of its inside area, controls unmoved under that form), but neither Almeda nor Palisades has any
earlier cut, so the "Eaton and at least one of Almeda/Palisades" clause fails.
Prediction check: Eaton station cut >= 12 h earlier **right** (median 29 h earlier); gap outside >= 50 % **right** (74 %); gap
inside < 10 % **right** (0 %); Almeda and Palisades move <= 8 h **right** (0 h; station medians fall later); controls <= 3 h
**right** under the HRRR >=6h form (0 h), **wrong** under the station median on Tubbs (27 h later).
Reading (not a rule): on Eaton a second, weak HRRR wind bump (about 4 m/s at 35-55 h, absent from the station median) keeps the
strict "under half the peak to the end" test from ending the event until 56 h. One fire's quirk under this pass line; any fix
needs its own proposal and must leave Almeda, Palisades and the controls unchanged (the >=6h form does).
Limits: gap km2 is an upper bound from the saved arrival maps (an earlier hold changes the later fire); station hours with no
reading are filled from the nearest reading (coverage per station in TABLE.md).
