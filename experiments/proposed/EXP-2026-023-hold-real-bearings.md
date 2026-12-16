# EXP-2026-023: on the real DEV fires, does C1 without the hold follow the light wind that C1 + H2 leaves?  (5-line proposal, T0, standing approval 12 Dec)

Model / component: FireSim spread (M5; switches C1, H2), saved runs only   Owner: FireSim owner (Pinelands cycle 3)   Date: 2026-12-16   Status: Proposed
Bucket DEV only (Jones Road 2025, Wharton 2022). No model run: reads the seed-0 arrival files of runs already made on THE-COW.

**Seen before this proposal (disclosed).** EXP-021's interval table for C1 + H2 (runs FIRE-NJC-20261216-0003, FIRE-BUR-20261216-0005)
and HRRR; EXP-022's sandbox result (H2 makes the fire percolate through torching cells and leave a wind under ~5 m/s). The C1 and M5
arrival files (FIRE-NJC-20261216-0001/-0002, FIRE-BUR-20261216-0003/-0004) have not been read for bearing.

1. **Question.** Is EXP-022's sandbox mechanism what happens on the real fires? If C1 without the hold also leaves the light wind,
   the hold is not the (only) cause there and the real fuels are (EXP-022's patchwork did not do it, Wharton's might).
2. **Prediction.** In the scored light-wind intervals, C1 (no hold) is within 20 deg of HRRR downwind in at least 75 % of them on
   both fires, where C1 + H2 was more than 30 deg off. M5 (R91, hold from the wind-event end, H3) is too small to score in most
   intervals (EXP-014/020: 0.12x and 0.19x). Confidence 60: the real fuels are patchier than the sandbox and C1 alone stalled at
   Wharton from 20 Jun 00Z, so few intervals may be scorable.
3. **Test.** T0 on THE-COW, `scripts/pine_wind_rows.py` (written after this file is pushed): EXP-021's own functions
   (`scripts/pine_wind_check.py`: VIIRS pass intervals, HRRR 10 m vector mean within 5 km of the ignition, centroid-of-new-cells
   bearing) applied to the seed-0 arrival file of each row: M5, C1, C1 + H2 on each fire. Light-wind interval = HRRR < 4.5 m/s
   (EXP-021's crossover) with at least 0.5 km2 new area in both the observed and the row's outline (EXP-021's MIN_NEW_KM2). Model
   bearings are compared with HRRR, not with the observed bearing, so Wharton's 20 Jun backfiring does not enter the score.
4. **Pass line (fixed now).** "The hold is the cause on the real fires": on both fires C1 is within 20 deg of HRRR in >= 75 % of the
   light-wind intervals where C1 + H2 is > 30 deg off (at least 2 such intervals per fire). "Not only the hold": C1 is > 30 deg off
   in at least half of them on either fire. Anything else, or fewer than 2 such intervals on a fire: no verdict for that fire.
5. **Cost.** Under 5 CPU min on THE-COW, no GPU, no TEST/SEALED. Chart: bearing series per row with HRRR, light-wind intervals shaded.
