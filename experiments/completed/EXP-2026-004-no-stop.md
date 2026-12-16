# EXP-2026-004: Does the model's late over-burn happen after the wind event ended?  (short proposal, T0)

Model / component: FireSim M5 spread (no stop process)        Owner (thread): Improve the fire model under the new standard        Date: 11 Dec 2026        Status: Proposed
Champion commit: M5 (default branch)                         Candidate branch/commit: none (scoring only, saved runs + saved HRRR)

1. **Question.** EXP-2026-002: Eaton's 387 km2 burned outside its final perimeter comes almost all after 17 h; Almeda (69 -> 150 km2) and Palisades (0.1 -> 45) also grow late. Is that late growth under weather in which real fires of this kind stop (wind event over, humidity recovered), i.e. a missing stop process (H3), or does the model still see strong wind there, i.e. a weather-input error (H2)?
2. **Prediction** (before reading). On Eaton, >= 60 % of the outside-perimeter area burned after 17 h is lit while HRRR 10 m wind at the burning cell is < 5 m/s; on Almeda and Palisades >= 50 %. Under 17 h, outside burn is mostly at >= 5 m/s. If true, H3 holds and the next step is a sandbox stop rule; if the late over-burn is mostly at >= 5 m/s, H2 (wind input) is the lead instead.
3. **Test.** T0, saved M5 runs (8 seeds) of Eaton, Almeda, Palisades, plus Marshall/ET/Camp as controls. For each newly burned 30 m cell outside the final perimeter: burn hour, HRRR 10 m speed and RH at that cell and hour (the run's own forcing), flame intensity if saved. Report area by hour band (<=17 h, >17 h) x wind band (<5, 5-10, >=10 m/s) x RH band (<20, 20-40, >40 %). Script `scripts/exp004_no_stop.py`, fresh code.
4. **Pass line.** H3 lead if Eaton's late outside burn is >= 60 % at < 5 m/s AND at least one of Almeda/Palisades is >= 50 %. H2 lead if Eaton's late outside burn is >= 50 % at >= 10 m/s. Neither: report the split and drop both framings for Eaton.
5. **Cost.** Minutes of CPU on THE-COW (<= 2 threads; the EC-R1 confirmation keeps the rest). Pre-approved under the coordinator's standing T0-T2 approval (11 Dec).

## Result (append only, never edit the lines above)

**11 Dec 2026, run on THE-COW** (`scripts/exp004_no_stop.py`, 36 s on 2 CPU threads; `results/exp004/score.json`, `TABLE.md`, `no_stop.png`).
Each run's own HRRR analysis (data/<fire>/weather/hrrr_f00.npz) read through Fire.use_hrrr/_hrrr_at as run_fire.py reads it;
10 m speed = the model's 20-ft wind x 1.15 (gust share 0); RH = HRRR 2 m. Area = 8-seed mean of cells burned outside the final perimeter.

| fire | run h | M5 held-edge rule from | outside km2 <= 17 h / > 17 h | late wind <5 / 5-10 / >=10 m/s | late RH <20 / 20-40 / >40 % | early wind <5 / >=10 |
|---|---|---|---|---|---|---|
| Eaton | 72 | 56 h | 24.0 / 362.9 | 38 / 54 / 8 % | 97 / 3 / 0 % | 13 / 56 % |
| Almeda | 72 | 29 h | 68.9 / 81.2 | 53 / 44 / 3 % | 94 / 6 / 0 % | 18 / 48 % |
| Palisades | 72 | 35 h | 0.1 / 44.5 | 51 / 47 / 2 % | 95 / 5 / 0 % | 0 / 62 % |
| Marshall | 14 | 6 h | 8.0 / 0.0 | - | - | 22 / 70 % |
| East Troublesome | 43 | 27 h | 22.0 / 33.9 | 4 / 67 / 29 % | 49 / 51 / 0 % | 42 / 6 % |
| Camp | 24 | none | 45.0 / 46.9 | 59 / 41 / 0 % | 100 / 0 / 0 % | 37 / 3 % |
| Tubbs | 44 | 17 h | 55.0 / 1.1 | 100 / 0 / 0 % | 37 / 63 / 0 % | 30 / 39 % |

Pass line: **neither** -> report the split, drop both framings for Eaton. Eaton's late outside burn is 38 % at < 5 m/s (H3
needs >= 60 %) and 8 % at >= 10 m/s (H2 needs >= 50 %); Almeda 53 % and Palisades 51 % at < 5 m/s would have met their part.
Prediction check: Eaton >= 60 % under 5 m/s **wrong** (38 %); Almeda and Palisades >= 50 % **right** (53 %, 51 %); early
outside burn mostly >= 5 m/s **right** on Eaton (87 %), Almeda (82 %), Palisades (100 %).
What the split shows instead (a reading, not a rule): the late over-burn runs under moderate wind (5-10 m/s) and very dry air
(RH < 20 % on 94-97 % of it): the air never recovered in HRRR. On Eaton 310 of the 363 late km2 burn between 17 h and 56 h,
before M5's own held-edge rule starts (its wind-event cut on the HRRR box wind falls at 56 h); 53 km2 after it.
Limits: HRRR analysis at ~3 km; the model's wind at the cell is the 20-ft wind it used, so a wind-input error would not show
here as fast wind if HRRR itself is slow or fast; flame intensity at burn is not saved.
