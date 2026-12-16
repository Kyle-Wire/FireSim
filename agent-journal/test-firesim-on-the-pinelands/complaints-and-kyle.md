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

## 16 Dec 2026, 04:05Z: EXP-019 and cycle close
- Berkeley 2014 had no usable pre-fire inputs (LANDFIRE starts at LF 2016; HRRR at Jul 2014), so I withdrew it in A1 before reading anything.
- My own mistake: I fixed the Wharton reference at the pool's 15,000 ac, a peak figure from one report; NJFFS gave 13,500 ac. The scar came out at 0.68 of 15,000 and failed my line by 0.02. I kept the line and ran no model rows. The GOES ignition rule I copied from Jones Road also fails here (VIIRS saw the fire two hours before GOES).
- Tool friction: the windsim env has no netCDF4 and insar has no netCDF4 either; raider-env has it. Worth one fire env with GDAL GRIB + netCDF4.
- No fire WSL run is left running; told the coordinator for the cleanup thread.

## 16 Dec 2026, afternoon: EXP-020 (cycle 2)
- The coordinator relay asked for EXP-017, which was already done; I said so and went on to EXP-020.
- My permission check blocked recording the coordinator's relayed approval again; the CHI approval inbox route worked.
- Cost estimate wrong by about 7x (20 min said, about 2.5 CPU h used): I scaled from Jones Road M5 without counting the bigger box and the C1 ember load. Noted with exp.py annotate.
- The 55-minute run budget is for the whole run, not per seed, so seed 2 of each C1 row was cut. Next time: one seed per run, or a bigger budget fixed in the proposal.

## 16 Dec 2026, 15:45Z: cycle 2 closed after EXP-021
- MIXED is a stop under rule 9, so I stopped. Two experiments this cycle (020, 021). The approval inbox worked twice; my own `--by coordinator` record is still blocked here.
