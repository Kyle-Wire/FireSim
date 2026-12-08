# Fire fast loop (project rule 10, two-speed testing; Kyle 8 Dec 2026)

Small, quick, many. Each fix sits behind a switch (off = M5 bit-identical) and is scored in hours on spent DEV fires only.
Keep a fix only on a positive signal. A modest held-out check comes only when a candidate clearly wins; the full final
exam (A42 TEST 10 + SEALED) comes only when we are ready to pin a model. CPU (THE-COW) or AWS only; the GPU stays with flood.

## Fast set
Almeda 2020 (target: house AUC 0.41-0.45, backwards in every variant so far), with Marshall 2021 and East Troublesome 2020
as controls. 4 seeds (0-3), paired with M5's own seeds 0-3, A41 scorer + R-QA, S1 (s = 0.7121). Almeda ~6 min CPU per seed.

## One-line pass rule (written before each fix runs)
PASS = Almeda house AUC up >= 0.05 on M5 (same seeds), and Marshall and East Troublesome house bits not worse by > 0.005,
and no fire's area ratio moves by more than x1.25.

## Log (one line per fix, newest last)
| id | date | fix (switch) | Almeda AUC (M5 -> fix) | controls | verdict |
|---|---|---|---|---|---|
| FL0 | 8 Dec | diagnostic only: why Almeda ranks backwards (saved runs, no new runs) | - | - | - |
| FL1 | 8 Dec | --wind-scale 1/0.85 (HRRR runs 0.85x MFR ASOS at Almeda) | | | |

## Queue ideas (not yet run)
- FL5 fire-induced indraft (idea from Coen's CAWFE work: Clark, Coen and Latham 2004, IJWF 13:49-64; Coen 2013 NCAR/TN-500+STR; Coen, Schroeder and Quayle 2018, Atmosphere, Tubbs). Boost the head-fire wind by an amount that grows with fireline intensity, behind a switch. Ideas only: no code taken, and the licence is unchecked. Run it after FL2/FL3, because it may feed Almeda's runaway seeds.
