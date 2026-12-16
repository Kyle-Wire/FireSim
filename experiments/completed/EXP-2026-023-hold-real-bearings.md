# EXP-2026-023: on the real DEV fires, does C1 without the hold follow the light wind that C1 + H2 leaves?  (5-line proposal, T0, standing approval 12 Dec)

Model / component: FireSim spread (M5; switches C1, H2), saved runs only   Owner: FireSim owner (Pinelands cycle 3)   Date: 2026-12-16   Status: Done: NOT ONLY THE HOLD (Wharton); Jones Road no verdict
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

## Result (append only), 16 Dec 2026
Approval: coordinator inbox file on CHI main 60ff0d6 (standing approval 12 Dec), recorded on THE-COW with `exp.py approve --from-inbox`
(Windows Python: WSL git cannot read the Windows-made CHI worktree). Run FIRE-BUR-20261216-0006 through `tools/os/launch.sh`, under 1 CPU
min, rc=0. All six arrival files present. Output `results/pinelands/exp023_result.json`, chart `71_pinelands_rows_bearing.png` (ad3e6a7).

| interval (UTC) | HRRR toward, m/s | M5 | C1 | C1 + H2 (row bearing minus HRRR, deg) |
|---|---|---|---|---|
| Jones 22 Apr 18:36 -> 23 Apr 06:06 (light) | 104, 2.9 | -12 | -17 | -21 |
| Jones 23 Apr 06:55 -> 07:47 (light) | 155, 2.7 | - | +37 | - |
| Jones 23 Apr 16:37 -> 17:28 (light) | 296, 2.5 | +4 | +59 | +148 |
| Wharton 19 Jun 18:26 -> 20 Jun 05:54 (light) | 142, 3.5 | **+0.4** | **-34** | **-67** |
| Wharton 20 Jun 07:35 -> 17:17 (light) | 139, 1.9 | - | -110 | -102 |

("-" = the row grew under 0.5 km2 in the interval.)
- **Verdict by the pass line: NOT ONLY THE HOLD.** Wharton: 2 key intervals with C1 scored, 0 within 20 deg, both > 30 deg off. Jones
  Road: 1 key interval (the 16:37Z one), so no verdict there.
- **Prediction wrong.** I said C1 would follow HRRR within 20 deg in >= 75 % of those intervals; on Wharton it goes -34 deg overnight
  (half of C1 + H2's -67) and -110 deg on day 2. On real fuels C1 alone leaves a light wind; the hold about doubles it overnight.
- M5 follows HRRR wherever it grows enough to score (+0.4 deg at Wharton overnight, -12 and +4 deg at Jones), but it is 0.12-0.19x
  the size. The drift comes with C1's fast crown runs through the real canopy pattern, which the EXP-022 patchwork (random 250 m
  patches, one canopy value) did not have.
- So the sandbox lead (EXP-022) holds in its scenes but explains only part of the real drift. The rest is in Wharton's real fuel and
  canopy layout under C1, which only THE-COW can read (LANDFIRE).

**Next:** read LF 2020 fuel, CC, CBH and CBD along C1's 76-110 deg path and along the observed 141 deg path at Wharton (T0, THE-COW),
with C1's torching cells marked: does C1 run along a canopy band that the real night fire did not?
