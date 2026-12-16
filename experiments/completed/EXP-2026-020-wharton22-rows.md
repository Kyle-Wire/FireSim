# EXP-2026-020: M5, C1 and C1 + H2 rows on Wharton 2022, with its reference fixed from the fire service figure  (short proposal, T0 + T3)

Model / component: FireSim spread (M5; switches C1, H2)   Owner (thread): FireSim owner (Pinelands cycle 2)   Date: 2026-12-16   Status: Done. The Jones Road order holds (M5 short, C1 over, C1 + H2 near size); C1 + H2 fails shape again (Jaccard 0.25)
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

## Result (append only), 16 Dec 2026
Runs: inputs FIRE-BUR-20261216-0002 (0001 failed on a ScienceBase 502); rows FIRE-BUR-20261216-0003 (M5), -0004 (C1), -0005 (C1 + H2),
launched together through CHI `tools/os/launch.sh`. Scores: `results/pinelands/exp020_{m5,c1,c1h2}_result.json`; charts 66, 67, 68.

| row | 05:54Z 20 Jun (12.3 h): area ratio / Jaccard | final scar 40 h: ratio / Jaccard | bearing / reach to centroid at 05:54Z |
|---|---|---|---|
| observed | 11.6 km2 (VIIRS-pass outline, D 375 m) | 41.5 km2 scar | 131 deg / 4.5 km |
| M5 | **0.19 / 0.10** (seeds 0-2) | 0.05 / 0.05 (dies at 2.2 km2) | 130 deg / 0.7 km |
| M5 + C1 | **2.79 / 0.28** (seeds 0-1) | 0.88 / 0.24 | 102-111 deg / 3.2-3.6 km |
| M5 + C1 + H2 | **1.33 / 0.25** (seeds 0-1) | 0.44 / 0.17 | 94-116 deg / 2.4 km |

- **Pass line "the Jones Road order holds": PASS** (M5 0.19 < 0.6; C1 2.79 > 1.3; C1 + H2 1.33 in 0.6-1.6).
- **"C1 + H2 works on Wharton": FAIL** (Jaccard 0.25 < 0.45, though final 0.44 <= 2.0).
- Prediction check: M5 and C1 at the night pass as predicted; C1 + H2 Jaccard 0.25, below my 0.30-0.45 band. **Wrong on the final:** I said
  C1 > 1.5 at 40 h; it is 0.88. Both C1 rows grow fast in the first 6 h, then stall from 20 Jun 00Z, while the real fire roughly tripled
  on 20 Jun (11.6 -> 41.5 km2) by widening to the south-west.
- Shape: the model puts its second lobe to the north and north-east of the ignition; the real fire ran south-east along the river and
  then widened south-west. The same mismatch as Jones Road, where the model went west and south instead of the north-east lobe.
  Two fires, two wrong-side lobes: that points at the wind direction the model spreads with, not the crown rate.
- Seed 2 of the C1 rows was cut by the run's 55-minute wall budget at simulated hour 23, before writing its arrival file, so those rows are
  scored on seeds 0-1 (median of 2 = mean). The chart legend says "seeds 0-2" for them; read it as 0-1.
- Cost: about 2.5 CPU h in total against my estimate of 20 min (noted in exp.py with annotate; the coordinator said to finish).
- Scorer: `--fire` added; re-scoring EXP-018's run gives the same medians as its result file, apart from two observed areas that differ
  by 0.01 km2 in rounding.

**Next proposal (EXP-021, T0, under standing approval):** on both fires, compare the HRRR 10 m wind direction at the fire, hour by hour,
with the ASOS winds and with the observed spread bearing (VIIRS pass to pass), and with the bearing the model actually spread on.
Prediction: the model's spread follows HRRR within 20 deg; the observed spread departs from HRRR by more than 30 deg in the hours that
built the wrong-side lobes. If so, the next fix is in the wind (terrain-free channelling, smoke-plume inflow or a station-blended wind),
not the crown rate.
