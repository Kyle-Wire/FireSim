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
| FL4 | 8 Dec | scoring only (A56 menu): each house's lit share = mean over scored house rows within 50 m; M5 seeds 0-3 vs raw. Rule: the one-line rule (area cannot move) | | | |
| FL2 | 8 Dec | --ign-snap 500: when the ignition cell is non-burnable (FBFM40 < 101) or its 8-connected burnable patch has < 20 cells (1.8 ha; Almeda: an FBFM 183 cell in a 2-cell patch inside town), start at the nearest 30 m cell within 500 m whose patch has >= 20 cells (ties: first in row order); else unchanged. Perimeter not used. Also logged: seeds leaving the start cell. Rule: the one-line rule | | | |
| FL3 | 8 Dec | --creek-fuel 30: FBFM 91 (NB1 urban; not 98 water or 99 barren) cells within 30 m of a DEM D8 channel draining >= 30 km2 (threshold fixed in FL0 before any house reading) burn as SH5 (145) where EVT in the cell or its 8 neighbours is riparian or shrub, TU5 (165) where that EVT is tree (EVT_LF Tree), else unchanged; cells changed printed per fire. Rule: the one-line rule | | | |
| FL2+3 | 8 Dec | both switches, only if FL2 passes or raises Almeda's seeds alive. Rule: the one-line rule | | | |
