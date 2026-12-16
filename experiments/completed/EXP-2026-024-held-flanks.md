# EXP-2026-024: a held edge that never blocks the head (H2f, "held flanks")  (5-line proposal, T2 sandbox, standing approval 12 Dec)

Model / component: FireSim held-edge rule (A22 H2), new form H2f behind an option   Owner: FireSim owner (Pinelands cycle 3)   Date: 2026-12-16   Status: Done: DROPPED (direction fixed, no brake)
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

## Result (append only), 16 Dec 2026
Approval: coordinator inbox file on CHI main 5fc2371 (standing approval 12 Dec), `exp.py approve --from-inbox` (cloud SPARC_LIVE_DIR).
Run FIRE-NEUTRAL-20261216-0002 through `tools/os/launch.sh` in the cloud (manifest cloud-local), 72 runs, rc=0, about 20 CPU min.
Code: `Fire.use_hold(..., form="flank")`, `run_fire.py --hold-form flank`, default `cell` unchanged (`tests/test_hold_form.py`, 3 pass).
Output `results/exp024/`, scorer `sandbox/held_flanks_score.py`, chart `results/pinelands/72_held_flanks.png`.

| row | median abs bearing error, deg at 2.0 / 3.5 / 5.0 / 7.0 m/s | median 12 h area, km2, at 2.0 / 3.5 / 5.0 / 7.0 |
|---|---|---|
| C1 | 9.9 / 3.8 / 1.4 / 1.3 | 1.2 / 24.7 / 41.1 / 46.5 |
| C1 + H2 | 35 / 36 / 33 / 1.7 | 0.07 / 6.9 / 6.6 / 36.7 |
| **C1 + H2f** | **4.3 / 4.8 / 2.0 / 1.3** | **0.37 / 22.6 / 33.8 / 44.8** |
| R91 + H2f | 3.3 / 2.6 / 2.5 / 0.9 | 0.36 / 0.66 / 1.07 / 3.5 (R91 + H2 died in 6 of 8 at 3.5) |

- Direction: PASS (4.8 and 2.0 deg at 3.5 and 5 m/s, line <= 15). Engine control within 5 deg: PASS.
- Brake: FAIL. At 3.5 m/s C1 + H2f burns 0.92 of C1 (line <= 0.7; drop line > 0.9). **Verdict by the pass line: DROP H2f.**
- Prediction: direction right, size wrong (I said <= 0.7 of C1). In light wind with C1, 56 % of cells torch and pass 2.44 m, and the
  rest still carry the head; holding only flanks removes almost nothing. It brakes only at 2 m/s (0.37 vs 1.2 km2).
- Learned: a flame-line hold cannot give both the brake and the direction in this fuel. H2's "brake" in light wind was mostly the
  blocking that caused the drift. The size problem at night is C1's crown rate (2.8x at Wharton, 1.9x at Jones Road by morning),
  and should be fixed there, not by a suppression rule. H2f is kept in the code behind its option (default off) for the record.

**Next (cycle 4):** EXP-023's real-fuel read at Wharton (T0, THE-COW), then a crown-rate form between R91 and C1 for thin Pinelands
canopy (CBD 0.09, below Cruz's fitted 0.12) with no hold, scored on both DEV fires' night outlines.
