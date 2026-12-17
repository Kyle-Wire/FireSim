# EXP-2026-029: Start the held edge at the next operational period (H3o) on Jones Road  (5-line proposal, T3)

Model / component: FireSim held-edge rule H3 (A22/A24)   Owner: FireSim owner (Pinelands cycle 5)   Date: 2026-12-16   Status: Done: PASS on 2 seeds (candidate; western DEV check EXP-030 before keep)
Champion: M5 (default bit for bit; new flag `--hold-op`)   Candidate: C1 + CS1 + H3o   Bucket: DEV (Jones Road 2025, spent).

**Seen before this proposal (disclosed).** EXP-027 and EXP-028 in full. From the saved EXP-026 C1 + CS1 arrivals (T0, no rerun), the area
burned by hour h against the final scar (median of seeds), an upper bound on what any hold from hour h could do: h 15.5: 0.82 / J 0.60;
h 18.75: 0.92 / 0.58; h 20: 1.01 / 0.57; h 24: 1.54 / 0.46; h 35-40: 3.14 / 0.31. The hold keeps strong flames (>= 2.44 m) burning, so a
real run ends above that bound. Wharton's wind-event cut is hour 8 (EXP-026 summary); H3o takes the earlier start, so Wharton is unchanged.

**Research (opened).** Andrews and Rothermel 1982 (INT-GTR-131, Table 1): flame 4-8 ft, equipment lines can hold; above 8 ft (2.44 m,
M5's hold line) serious control problems, torching and spotting. NWCG glossary (forestsandrangelands.gov): an operational period is the
time set for one set of tactical actions in the Incident Action Plan, usually no more than 24 h. Day-2 containment at Jones went 30 % to
50 % (NJFFS via Wikipedia list, EXP-027). The 06:00 local mean solar start is a convention for the morning shift, not a sourced constant.

1. **Question.** M5 holds weak edges only after the wind event ends (A24, built on western wind fires); on a moderate-wind drought fire that
   is hour 35, and the model runs free through day 2. Does starting the hold at the next operational period as well (H3o: the earlier of
   the A24 cut and the first 06:00 local mean solar time at least 12 h after ignition; Jones hour 19, Wharton hour 18 vs its cut 8) bring
   the Jones final size into range without touching night 1? If it fails, day 2 is scored report-only and no hold rule is kept.
2. **Prediction.** Jones 07:47Z rows bit-identical to EXP-026 (the hold starts after the pass). Final (40 h) area ratio 1.1-2.0 (now 3.14,
   bound 0.95) and Jaccard 0.40-0.55 (now 0.31). The sea-breeze west-flank run shrinks to under a third of EXP-028's 70 km2. Wharton's
   computed start stays hour 8 (no rerun needed). Confidence 55.
3. **Test.** T3, DEV, THE-COW CPU, OMP_NUM_THREADS=1. EXP-026's Jones command exactly (M5 flags, `--crown-rate cruz05 --crown-lb r91c`,
   seeds 0-2, `--max-minutes 55`) plus `--hold-op 6`. Scored with `scripts/pine_m5_score.py --fire jones` unchanged (both outlines and the
   final scar), plus `scripts/pine_day2_model.py score` on the new run for the phase split. Unit test `tests/test_suppression.py`.
4. **Pass line (fixed now).** "H3o earns a candidate" if the Jones final ratio is 0.6-2.0 AND final Jaccard >= 0.40 AND the 07:47Z median
   ratio and Jaccard equal EXP-026's to 3 decimals. Before H3o is kept it must also not worsen the seven western DEV fires (EXP-030,
   separate approval). Drop H3o if the final ratio stays above 2.5.
5. **Cost.** About 0.4 core-hours (EXP-026 Jones took 1,391 s wall for 3 seeds at one thread), cap 1 core-hour. No GPU, no TEST/SEALED.

## Result (append only), 16 Dec 2026
Approval CHI main b12d38e (coordinator, ref cmsg_013HE6sc1CeGVyUp17zsv9UmBFiiWv6cGNds8nYVE6tC1V), recorded on THE-COW. Run
FIRE-NJC-20261216-0008 (launch.sh, rc=0, one thread), EXP-026's Jones command exactly plus `--hold-op 6`; log: "H3o: wind-event cut hour 35,
operational-period start hour 19". Outputs committed in f2bbc8b (`exp029_runs/`, `exp029_result.json`, chart `78_jones_road_h3o.png`);
day-2 split by the EXP-028 script in `exp029_day2_split.json`.

**Deviation.** THE-COW was loaded (load 36 on 24 cores), so the 55-minute wall budget stopped seed 2 at hour 26.5 with no arrival file.
Scored on seeds 0-1 (median = mean of two); not rerun (it would pass the 1 core-hour cap). Cost 3,300 s on one thread, 0.92 core-hours.

| row | 07:47Z D375 ratio / Jaccard (seed 0, seed 1) | final 40 h ratio / Jaccard (median) | model-only day-2 km2 / sea-breeze km2 |
|---|---|---|---|
| C1 + CS1 (EXP-026, same seeds) | 1.044 / 0.436, 1.107 / 0.446 | 3.13 / 0.31 | 111 / 70 |
| C1 + CS1 + H3o | 1.044 / 0.436, 1.107 / 0.446 (identical) | **1.79 / 0.435** | 45 / 30 |

- **Pass line: PASS (2 seeds).** Final ratio 1.79 (0.6-2.0), Jaccard 0.435 (>= 0.40), 07:47Z rows identical per seed to 3 decimals (they
  are bit-identical: the hold starts after the pass). Not kept yet: EXP-030 (seven western DEV fires) must show it does no harm.
- **Prediction:** final ratio 1.1-2.0 right, Jaccard 0.40-0.55 right, 07:47Z identical right; sea-breeze run under a third of 70 km2
  wrong (30 km2, 0.43). What still runs on day 2 is flame over 2.44 m: 76 % of the model-only ground is SH8 (real day-2 ground 48 %),
  so the remaining overrun is SH8 torching under the sea breeze, which a weak-edge hold leaves alone by design.
- **Learned.** The day-2 overrun is mostly a suppression-timing question: M5's hold waited for a wind event that never comes on a moderate-
  wind fire. Starting it at the next morning shift halves the final overrun without touching night 1. Confidence 60 (two seeds within
  1.5 %, one fire; Wharton unchanged by construction since its cut is hour 8).
