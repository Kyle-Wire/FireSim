# EXP-2026-011: NJ Pinelands fire pool and DEV/TEST/SEALED draw  (short proposal, T0)

Model / component: FireSim test sets   Owner (thread): Build the NJ Pinelands fire case   Date: 2026-12-16   Status: Proposed
Champion commit: M5 (unchanged)   Candidate: none (data only). Region coastal-nj / burlington-nj / camden-nj, hazard fire.

1. **Question.** Is there a Pinelands fire set big enough to test FireSim in the region, and which fires are DEV, TEST and SEALED before anything is opened?
2. **Prediction.** About 8 large fires since 2014. With Jones Road fixed as DEV, at most 3 TEST fires: too few for a stand-alone regional test.
3. **Test.** T0. `python scripts/pine_pool_draw.py` on `fires/pinelands/pool.json` (names, dates and reported acres from the NJ hazard plan 2024 and Wikipedia; no detection, perimeter, damage or weather read). Seed 7011. Jones Road = DEV (Kyle's pick); the Camden County fire (P03) is never DEV. DEV 2 + TEST 3 + SEALED 2 from the other 7.
4. **Pass line.** The draw runs once, the buckets are pushed, and the bucket file is never redrawn. The test-size check passes only if TEST holds at least 5 fires; with 3 it fails, and the pool must grow before any TEST look (the amendment path in docs/research/PINELANDS_CASE.md).
5. **Cost.** Seconds. No data download.

## Result (append only, never edit the lines above)
