# EXP-2026-020: M5, C1 and C1 + H2 rows on Wharton 2022, with its reference fixed from the fire service figure  (short proposal, T0 + T3)

Model / component: FireSim spread (M5; switches C1, H2)   Owner (thread): FireSim owner (Pinelands cycle 2)   Date: 2026-12-16   Status: Approved (inputs: standing approval 12 Dec; rows: coordinator 16 Dec 14:16Z, CHI approval inbox b3741ca)
Champion: M5   Candidates: C1, C1 + H2 (existing switches). Region burlington-nj (coastal-nj catalog), hazard fire, bucket DEV (pool P06).

**What is already seen (disclosed, EXP-019 result).** The Wharton 2022 scar (Sentinel-2 6 Jun -> 11 Jul, 4,148 ha), all 402 VIIRS
detections and their pass times, and the GOES-16 first pixel (19:56Z). No fuel, weather or model value has been read.

1. **Question.** Does the Jones Road order (M5 short, C1 over, C1 + H2 near size) hold on a second Pinelands fire, in June (leaf-on)
   rather than April?
2. **Prediction.** At the first night pass (20 Jun 05:54Z): M5 area ratio < 0.4; C1 > 1.3; C1 + H2 0.6-1.6 with Jaccard 0.30-0.45
   (shape no better than Jones Road). Final (40 h) ratio: M5 < 0.5, C1 > 1.5. Confidence 55: June live moisture may slow C1 more than
   at Jones Road.
3. **Test.**
   - Reference (fixed now, from a source and not from the scar): **NJ Forest Fire Service 13,500 ac** at 95 % containment (WHYY, 6abc,
     CBS Philadelphia, 22 Jun 2022). The scar is 0.76 of it, inside the 0.7-1.3 usability line; this is said plainly as a choice made
     after the scar was seen, so EXP-020's evidence is the model rows only, not the outline.
   - Ignition (fixed now): the first VIIRS or GOES fire pixel on the scar minus 1 min = **19 Jun 2022 17:34Z**, at the centroid of the
     17:35Z VIIRS detections, radius 150 m. GOES-16 first sees it at 19:56Z, and is not used.
   - Inputs (T0, standing approval, one run id): `scripts/wharton22_inputs.py`. LANDFIRE **LF 2020** FBFM40, CC, CH, CBH, CBD (ScienceBase
     national zips streamed, as FireSim `data/_scripts/fetch_landfire_sb.py`; LF 2023 already holds the fire) and LF 2020 Elev (lfps);
     IEM ASOS, the 4 nearest NJ stations with data within 50 km of the scar centre; HRRR f00 (`scripts/fetch_hrrr.py`); Microsoft building
     centroids (ODbL, not scored). Box = scar + 8 km. Live moisture **L3** (herbaceous 90 %, woody 120 %), an assumption for June.
     Run length 40 h.
   - Rows (T3): M5, M5 + C1, M5 + C1 + H2; seeds 0-2; run ids from CHI `tools/os/runs.py`, launched by `tools/os/launch.sh`.
     Scored by `scripts/pine_m5_score.py` generalised to a fire file (Jones Road numbers must not change: re-score EXP-018's run first).
4. **Pass line.** "The Jones Road order holds" if M5 < 0.6, C1 > 1.3 and C1 + H2 in 0.6-1.6 (median of seeds) at the 05:54Z outline.
   "C1 + H2 works on Wharton" if, in addition, its Jaccard >= 0.45 and its final ratio <= 2.0. A lead still needs 2 fires; Jones Road
   failed Jaccard, so EXP-020 cannot name a lead. It decides whether a crown-rate blend is worth a proposal (order holds) or the
   Jones Road reading is that fire's weather (order breaks).
5. **Cost.** Inputs about 30-45 min CPU, mostly downloads (five ~3.4 GB zips streamed; only the clipped tiffs kept, about 20 MB);
   rows about 20 CPU min (C1 about 5.5 min a seed at Jones Road). No GPU, no TEST/SEALED fire.
