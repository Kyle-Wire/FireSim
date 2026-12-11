# FireSim

SPARC Labs' wildfire engine: fire spread, embers and house ignition at property level, for the Climate Home
Inspection report. Written fresh; no third-party model code.

**Status (23 Nov 2026): early build. Nothing here has been scored against a real fire.** The test rules were fixed
first in `gridzip-lab/physics/PROTOCOL-FIRE.md` (four fires to tune on, six held back blind).

- `firesim/levelset.py`: the spread solver (level set). `firesim/mtt.py`: a minimum-travel-time solver, rejected
  (sandbox finding F1), kept for reference.
- `firesim/rothermel.py` + `firesim/data/fbfm40.csv`: surface fire behaviour for the 40 Scott and Burgan fuel models.
- `sandbox/CASES.md`: closed scenes whose answers are fixed before the code runs. `sandbox/REPORT.md`: what happened,
  failures included.

```bash
pip install numpy numba matplotlib pytest
pytest -q
python sandbox/figures.py out/
```

Every constant states its source, and only sources that were opened are cited.

## Directive for agents: the residual gate (Kyle, 10 Dec 2026)

The standing rule for every SPARC engine is `gridzip-lab/physics/RESIDUAL-GATE.md`. For this repo it means:

- **Keep the residual table, not just the score.** `results/error_tables/*.npz` already holds per-pixel residuals with inputs for each fire. Each table also gets a sidecar in the format described at the top of `gridzip-lab/physlib/residuals.py`: the sign of the residual in words, the unit, the fire as the group, the pixel coordinates, which inputs were built from the record, and the bucket (DEV, TEST, SEALED; A42 stays TEST).
- **No lead without the gate.** A pattern in the errors counts as a lead only after `physlib.residuals.gate` in gridzip-lab:
  a group-aware chance check (the fire is the independent unit; per-pixel tables are cut into map tiles first), a forecast of
  what fixing it would buy, capped at its physical limit, and a planted test of whether the table could have seen it.
  Write the forecast down before building the fix and score it afterwards.
- **Row-shuffle chance checks are historical only.** They call noise a signal most of the time on grouped data. Old results
  that used them stay as they are, marked as such; new analyses use the group-aware forms.
- **Inputs before physics.** For a large residual, first perturb the dominant inputs (fuel map, fuel moisture, wind field, ignition point and time, suppression lines) by their stated
  uncertainty with the engine held fixed (`physlib.inputmc.input_budget` shows the form). Add process code or a learned
  term only for what the inputs cannot explain.
- **Ideas travel, code does not.** Findings, formats and term definitions move freely between gridzip-lab and this repo.
  Source code does not: re-implement any diagnostic here, never copy it.

## Directive for agents: issues go through the compressor (Kyle, 24 Nov 2026)

Kyle's words: "when we run into issues, we should always try to update compressor to include formulas for the
specific domain, and then run it against the model."

So when a FireSim run shows a problem (a fire too slow, too big, wrong houses lost, a wind or fuel mismatch), the
first step is to add the formulas of that domain (for example spread under calm wind, downslope wind, ember
transport, suppression or burnout) to the compressor in `gridzip-lab`, then run the compressor against the model's
output, before tuning a FireSim parameter by hand. Record what the compressor found next to the run's results.
