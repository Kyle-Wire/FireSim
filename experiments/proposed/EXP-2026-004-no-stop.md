# EXP-2026-004: Does the model's late over-burn happen after the wind event ended?  (short proposal, T0)

Model / component: FireSim M5 spread (no stop process)        Owner (thread): Improve the fire model under the new standard        Date: 11 Dec 2026        Status: Proposed
Champion commit: M5 (default branch)                         Candidate branch/commit: none (scoring only, saved runs + saved HRRR)

1. **Question.** EXP-2026-002: Eaton's 387 km2 burned outside its final perimeter comes almost all after 17 h; Almeda (69 -> 150 km2) and Palisades (0.1 -> 45) also grow late. Is that late growth under weather in which real fires of this kind stop (wind event over, humidity recovered), i.e. a missing stop process (H3), or does the model still see strong wind there, i.e. a weather-input error (H2)?
2. **Prediction** (before reading). On Eaton, >= 60 % of the outside-perimeter area burned after 17 h is lit while HRRR 10 m wind at the burning cell is < 5 m/s; on Almeda and Palisades >= 50 %. Under 17 h, outside burn is mostly at >= 5 m/s. If true, H3 holds and the next step is a sandbox stop rule; if the late over-burn is mostly at >= 5 m/s, H2 (wind input) is the lead instead.
3. **Test.** T0, saved M5 runs (8 seeds) of Eaton, Almeda, Palisades, plus Marshall/ET/Camp as controls. For each newly burned 30 m cell outside the final perimeter: burn hour, HRRR 10 m speed and RH at that cell and hour (the run's own forcing), flame intensity if saved. Report area by hour band (<=17 h, >17 h) x wind band (<5, 5-10, >=10 m/s) x RH band (<20, 20-40, >40 %). Script `scripts/exp004_no_stop.py`, fresh code.
4. **Pass line.** H3 lead if Eaton's late outside burn is >= 60 % at < 5 m/s AND at least one of Almeda/Palisades is >= 50 %. H2 lead if Eaton's late outside burn is >= 50 % at >= 10 m/s. Neither: report the split and drop both framings for Eaton.
5. **Cost.** Minutes of CPU on THE-COW (<= 2 threads; the EC-R1 confirmation keeps the rest). Pre-approved under the coordinator's standing T0-T2 approval (11 Dec).

## Result (append only, never edit the lines above)
