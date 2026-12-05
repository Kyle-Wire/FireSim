# A44 run log: M5 + U1b on the seven fires

- 2 Dec 2026 19:28Z: chain launched on Kyle's "go u1b runs"; it waited for the A41 chain to finish and started no seed.
- 3 Dec 2026: held before any seed, owner made flood the single priority; resume only on Kyle's word. (Chain process stopped 3 Dec ~04:52Z; no runs/*_M5U1b_* folder exists.)
- 4 Dec 2026 17:45Z: Kyle, in his own words, "yeah start them" (relayed by the coordinator with his message id). The relaunch was refused by this machine's permission check because the go reached it as a relay, not from Kyle directly; nothing was started. Waiting for Kyle's own go here. Seal checked first: model code at HEAD (ea37afc) equals SEAL b1c9a7c (git diff on firesim, scripts/wind_event.py, scripts/run_fire.py is empty), so nothing was widened. A41 RUNS_DONE 4 Dec 16:45Z. CPU only, 8 threads, memory gate 21 GB, Windows CPU gate 60 %, 115-minute cap per seed.
- 4 Dec 2026 17:47Z: Kyle's own "go a44" in this thread. Chain launched 17:47:20Z (log results/a44/run_resume.log); first seed Marshall s0.
- 5 Dec 2026 11:05:57Z: RUNS_DONE, all seven fires, no seed failed or hit the cap. Scored 13:03Z (scripts/a44_score.py); area columns added and rescored whole at 13:25Z. A43's keep rule is not met (TABLE.md): U1b is not kept.
