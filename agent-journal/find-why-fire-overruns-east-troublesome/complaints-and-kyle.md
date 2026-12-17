# Find why fire overruns East Troublesome (cycle 8), journal

## 17 Dec 2026
- Kyle asked that everything keep working; then at 03:04Z paused all model work to reorganize (pin a few workstreams, input debt list,
  clean event catalog, transfer rule). This cycle closed early for it after two experiments.
- Friction: the standing approval's 1 core-h limit vs my 3 core-h cap on EXP-038; I started the sandbox ~4 min before the approval
  file was recorded (disclosed in the result). The cloud exp.py record was left "proposed" rather than hand-edited.
- Friction: EXP-038's reach line was badly specified (main-front reach drops whenever spots carry the head). Reported as FAIL anyway.
- THE-COW RC: runs.py wants `--model firesim`, not `fire`; WSL shut down when the first shell call returned (second launch held it).
  C: was 99 % full (18 GB free) at 02:50Z.
