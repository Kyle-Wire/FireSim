# EXP-2026-012: Jones Road 2025 timed outlines from open satellites  (short proposal, T0)

Model / component: FireSim scoring inputs (observed outlines)   Owner (thread): Build the NJ Pinelands fire case   Date: 2026-12-16   Status: Proposed
Champion commit: M5 (unchanged)   Candidate: none (observations only). Region coastal-nj, hazard fire, bucket DEV.

1. **Question.** Can Jones Road be scored with true time stamps from open satellite data alone (no WFIGS or state outline)? Cycle 1 rule: outlines with false time stamps are not scored as progress. If this fails, Jones Road needs an official timed outline from THE-COW or the NJ Forest Fire Service.
2. **Prediction (written before any detection or scene is read).**
   - P1. Sentinel-2 burn scar (dNBR >= 0.10 from the last clear pre-fire scene to the first clear post-fire scene, 20 m, the patch joined to the VIIRS detections) = 5,000-7,400 ha (reported 6,192 ha, ±20 %).
   - P2. At least 90 % of VIIRS 375 m detections 22-26 Apr fall inside the scar or within 400 m of it.
   - P3. GOES-19 first fire pixel near the origin 17:00-18:30Z 22 Apr (reported start about 1:30 PM EDT).
   - P4. A night VIIRS pass between 05Z and 08Z 23 Apr exists, and the area of the scar east of the westmost-to-eastmost band its detections reach is 0.6-1.4x the reported 11,500 acres at 11:51Z. (Reported state-fire acreages: 1,200 ac 21:07Z, 3,200 00:10Z, 8,500 02:46Z, 11,500 11:51Z 23 Apr, 15,000 14:20Z 24 Apr.)
3. **Test.** T0, DEV. Script `scripts/pine_outlines.py` (to be written after this proposal). Reads VIIRS EFIRE-VIIRSI (NOAA-20, S-NPP) granules over 39.6-40.0 N, 74.6-74.0 W for 22-26 Apr 2025, GOES-19 FDC CONUS 16Z 22 Apr - 12Z 23 Apr, Sentinel-2 L2A 18TWK B8A/B12/SCL. Outputs results/pinelands/jones_outlines.* and a chart.
4. **Pass line.** P1 and P2 pass = the final scar is usable as a scored outline. P1, P2 and P4 pass = a timed mid-run outline is usable too, and Jones Road can be scored on spread. P3 is reported only (it checks the start time used for ignition). If P1 or P2 fails, no FireSim run on Jones Road until an official outline is in hand.
5. **Cost.** About 0.3-0.6 CPU h in the cloud container, about 1-2 GB of reads, nothing kept but the tables and chart.

## Result (append only, never edit the lines above)
2026-12-16 02:14-02:20Z. Scripts `scripts/pine_outlines.py` (fetch), `scripts/pine_score.py` (score), `scripts/pine_progress.py`
(exploratory). Results `results/pinelands/exp012_result.json`, `jones_viirs.csv` (657 detections: NOAA-20, S-NPP, NOAA-21),
`jones_goes19.json` (252 scans), `jones_scar_20m.npz`, chart `results/pinelands/57_jones_road_outlines.png`
(project files `fire-pinelands/57-jones-road-observed-outlines.png`). Pre-fire scene 9 Apr (4 % cloud in the fire box), post-fire 29 Apr (0.1 %); every scene 16-26 Apr was cloud or smoke.
- **P1 PASS.** Scar 5,525 ha against 6,192 ha reported (ratio 0.89).
- **P2 PASS.** 97.4 % of 657 detections lie within 400 m of the scar.
- **P3 outside the window (report only).** GOES-19 shows a fire pixel at 39.821 N, 74.326 W from **16:16Z (12:16 PM EDT)**, 75 min before the reported 1:30 PM start. A VIIRS pass at 16:56Z already has 7 detections. Real growth shows at 17:56Z. The ignition time for any model run is about 16:15Z, not 17:30Z.
- **P4: passes by the letter (1.19), but the measure is empty.** The fire had reached its full east-west reach before the first night pass (it crossed Route 9 at about 6:45 PM EDT), so the "band" equals the whole scar at every pass. P4 is not counted as evidence of a timed outline.
- **Verdict.** By the pass line: P1, P2 pass, so the final scar is usable as a scored outline (an observed, open, timed-by-scene outline: 9 to 29 Apr). The timed mid-run outline is NOT shown by this test, because P4 was a bad operationalisation.
- **Exploratory, not pre-registered.** Taking the scar cells within 750 m of the detections so far gives:
  - 2,116 ac at 17:48Z; 4,025 at 18:13Z; 5,009 at 18:36Z (22 Apr);
  - 8,741 at 06:06Z; 11,034 at 06:56Z; 12,234 at 07:47Z (23 Apr);
  - then flat at about 12,390 ac (final scar 13,650 ac).
  The reported acres were 1,200 at 21:07Z, 8,500 at 02:46Z and 11,500 at 11:51Z. The 750 m buffer inflates small early fires. Most of the growth happened 18Z-08Z in the first night.
- **GOES gap.** GOES-19 sees no fire pixel 22Z-03Z, because the smoke plume is flagged as opaque cloud (FDC codes 200-245). So GOES cannot time the evening run.
- **Next.** EXP-2026-014 pre-registers the VIIRS-pass outline method (two buffers, both reported) and the M5 fast-loop row on Jones Road. It needs LANDFIRE from THE-COW.
- Approval: standing approval (T0, CPU < 1 h, DEV only), about 0.4 CPU h in the cloud container.
