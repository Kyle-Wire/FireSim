# CLAUDE.md

FireSim: SPARC Labs' wildfire engine (fire spread, embers, house ignition). `README.md` describes the code and the
residual-gate directive. The default branch is `claude/project-thread-duioh2`; there is no `main`.

## Before changing the model or launching a run

Every SPARC model follows the Universal Model Development & Experimentation Standard v1.0 (Kyle, 11 Dec 2026, project
rule 8): `docs/standards/MODEL-DEV-STANDARD.md` in climate-home-inspection. Read, in order:
1. `STATUS.md` (champion, component status, active experiments, what is paused)
2. `MODEL_SPECIFIC_RULES.md` (test tiers T0-T5 for fire, data buckets, heavy-run approval)
3. `docs/FAST-LOOP.md` (the fast-loop record and its one-line rules)

Then: a short proposal (`experiments/templates/EXP-SHORT.md`) for T0-T3, the full one for T4 and up; heavy runs need an
approved EXP id (climate-home-inspection `tools/exp/exp.py`) and a SPARC Live log; record results in
`experiments/REGISTRY.csv`, `STATUS.md` and the CHI test ledger. Kyle merges.

```bash
pip install numpy numba matplotlib pytest
pytest -q
```
