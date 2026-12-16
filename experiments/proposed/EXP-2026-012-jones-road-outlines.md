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
