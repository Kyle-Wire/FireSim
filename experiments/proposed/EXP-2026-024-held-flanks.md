# EXP-2026-024: a held edge that never blocks the head (H2f, "held flanks")  (5-line proposal, T2 sandbox, standing approval 12 Dec)

Model / component: FireSim held-edge rule (A22 H2), new form H2f behind an option   Owner: FireSim owner (Pinelands cycle 3)   Date: 2026-12-16   Status: Proposed
Champion: M5 (default path bit-identical)   Bucket: none (EXP-022's synthetic scenes). Cloud CPU, run id region-neutral.

**Seen before this proposal (disclosed).** EXP-022: H2 holds the whole cell when its head flame is under 2.44 m, so in light wind the
fire percolates through torching cells (C1 + H2 36 deg off at 3.5 m/s; C1 alone 3.8 deg). EXP-018: on Jones Road H2 is what removed
most of C1's day-2 overrun (final 4.57 -> 1.84). So the hold's braking is wanted and its blocking of the head is not.

**H2f, the form tested.** A held cell keeps its head rate along its heading but loses its flanks and back: its ellipse gets
length-to-breadth -> infinity (lb = 1e6), so in `levelset.ellipse_abc` a = c = R/2 and b = 0, and F(theta) = R cos(theta) ahead
of the heading and 0 behind it. Crews hold the low-flame sides (PMS 437 sense of the 2.44 m line); nothing they hold turns a head
that is still running. Embers from held cells stay off, as H2. No solver change; `Fire.use_hold(..., form="flank")` and
`run_fire.py --hold-form flank`; `form="cell"` (default) is H2 bit for bit.

1. **Question.** Does H2f keep a light-wind fire on the wind (fixing EXP-022's drift) while still braking it compared with no hold?
   If it follows the wind but burns as much as C1 alone, it removes the brake and is not worth a real-fire row.
2. **Prediction.** On EXP-022's 8 scenes: C1 + H2f median |bearing error| <= 10 deg at 2.0, 3.5 and 5.0 m/s (C1 + H2: 35, 36, 33);
   its median 12 h area at 3.5 m/s between C1 + H2 (6.9 km2) and C1 (24.7 km2), at most 0.7 of C1's. Uniform control within 5 deg.
   R91 + H2f does not die at 3.5 m/s (R91 + H2 died in 6 of 8). Confidence 55: a pure-head fire may be narrow enough to lose the
   wind's average direction in a patchwork too.
3. **Test.** T2, `sandbox/light_wind_drift.py --rows h2f` (rows R91 + H2f, C1 + H2f; embers on, M5 priors) on the same 8 scenes
   plus the uniform control, the same 4 speeds, scored by `sandbox/light_wind_drift_score.py`. A pytest checks that
   `form="cell"` gives the same fields as before and that a held cell's ellipse under `form="flank"` has b = 0 and head = R.
4. **Pass line (fixed now).** "H2f works in the sandbox": C1 + H2f median |error| <= 15 deg at 3.5 and 5.0 m/s AND its median area at
   3.5 m/s <= 0.7 of C1's AND engine control within 5 deg. Then it earns a real-fire row (T3, coordinator) on both DEV fires.
   Drop H2f if its error is > 15 deg at 3.5 m/s or its area > 0.9 of C1's (no brake).
5. **Cost.** 72 runs, about 20 CPU min in the cloud; no GPU, no real fire data. Chart: EXP-022's chart with the H2f rows added.
