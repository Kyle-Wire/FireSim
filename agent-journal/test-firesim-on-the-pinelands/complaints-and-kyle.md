# Complaints and notes for Kyle (FireSim owner thread, Pinelands cycle)

## 16 Dec 2026
- CHI PR 251 (tools/os) is not merged, so THE-COW had no catalog. I used its runs.py and launch.sh from a detached worktree of that branch
  (`_worktrees/chi-os-251`): the run id FIRE-NJC-20261216-0001 and its manifest are real, the catalog refresh failed quietly (no sparc.db yet).
  Datasets were not registered with catalog.py for the same reason; their provenance is in the input folder's MANIFEST.jsonl.
- The windsim env has no GDAL GRIB driver; HRRR was fetched with the insar env. Worth one env with both.
- No agent journal for "Build the NJ Pinelands fire case" was found in git or project files, so this folder starts fresh in FireSim.
- `--fuel-disturbance ads` (part of M5) was left off on Jones Road: it only touches mountain pine beetle cells and THE-COW has no Region 9 survey file.
- The 18:36Z VIIRS outline method (EXP-014) inflates a young fire several times; I kept it in the table but it should not be scored.
- My EXP-015 measure (straight-line head-rate bound) could not pick a lever: a weak design, said so in the result.

## 16 Dec 2026, cycle 2
- My permission check blocked me twice from writing the coordinator's relayed approval for EXP-017 into exp.py; Kyle allowed that one
  command. A later coordinator note gave a `--relayed` form from PR 251; not used, since the record was already written on Kyle's OK.
- I deferred the compressor read I had put in EXP-017's own proposal (amendment A1, before the run): it cannot work on one fire.
- Tool note: `tools/os/launch.sh` started from `wsl.exe -e bash -lc ...` dies with no output when that shell exits (run 0003's first start).
  Starting it under `setsid` fixed it. Worth a line in CHI CHANGE-REQUESTS.md (tool bug).
