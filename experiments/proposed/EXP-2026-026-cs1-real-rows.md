# EXP-2026-026: C1 + crown-fire shape (CS1) on the two Pinelands DEV fires  (5-line proposal, T3, coordinator approval)

Model / component: FireSim crown fire (A25 C1 + EXP-025 CS1)   Owner: FireSim owner (Pinelands cycle 4)   Date: 2026-12-16   Status: Proposed
Champion: M5 (default path bit-identical)   Bucket: DEV (Jones Road 2025, Wharton 2022; both spent on M5, C1, C1 + H2). THE-COW CPU.

**Seen before this proposal (disclosed).** EXP-025 sandbox (result appended there): C1 + CS1 burns about half of C1's 12 h area at
3.5 and 5 m/s, keeps the forward reach and follows the wind; the shrub rate AS has no brake (dropped). The real-fire prediction
below was written in EXP-025 **before** its sandbox run (28594d1) and is kept as written; the sandbox halving was seen after.
Real fires seen before: every M5, C1 and C1 + H2 row of EXP-014, 017, 018, 020 and 023.

1. **Question.** Does making C1's torching cells crown-fire shaped (RP-438 eq. 10) fix the Pinelands night overrun and the light-wind
   drift on the real fires, with the head rate unchanged? If it fails on size, the crown rate itself (or the fuels, EXP-027) is next.
2. **Prediction (from EXP-025, unchanged).** Jones Road 07:47Z area ratio 1.1-1.5 (C1 1.94); Wharton 05:54Z night pass 1.5-2.2
   (C1 2.79), Wharton overnight spread bearing error inside 20 deg (C1 -34, EXP-023 method). Added now: Jaccard at least C1's on both
   (Jones 0.41, Wharton 0.28); Jones final scar ratio 2.5-4.0 (C1 4.57, day 2 still unbraked). Confidence 50.
3. **Test.** T3, DEV, CPU on THE-COW. Exactly EXP-017's Jones Road C1 command and EXP-020's Wharton C1 command (M5 flags + `--crown-rate
   cruz05`, seeds 0-2, same inputs and wall budget) plus `--crown-lb r91c`. Scored with `scripts/pine_m5_score.py --fire jones|wharton`
   unchanged, and the EXP-023 bearing script on the saved arrivals. Wharton day 2 (burnout-affected, cycle 3) is reported, not scored.
4. **Pass line (fixed now).** "CS1 earns a candidate" if Jones Road 07:47Z ratio is 0.6-1.6 AND Jaccard >= 0.45, AND Wharton night
   ratio 0.6-1.6 with |bearing error| <= 20 deg. "Partial" if both night ratios fall inside 0.6-1.6 but a Jaccard or bearing line
   fails. Drop CS1 if neither night ratio moves below 0.8 of C1's.
5. **Cost.** About 1 CPU h wall on THE-COW (Jones C1 970 s for 3 seeds; Wharton C1 about 30-50 min for 3 seeds), cap 3 core-hours.
   No GPU, no TEST/SEALED fire. Run ids from `tools/os/runs.py` (coastal-nj, burlington-nj), `tools/os/launch.sh`, Live logs.
