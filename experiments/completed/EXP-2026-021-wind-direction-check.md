# EXP-2026-021: is the wrong-side lobe the wind?  (5-line proposal, T0, standing approval 12 Dec)

Model / component: FireSim wind input (HRRR f00)   Owner: FireSim owner (Pinelands cycle 2)   Date: 2026-12-16   Status: Done: MIXED (the wind input is fine; the model leaves the wind)
Bucket DEV only (Jones Road 2025, Wharton 2022). No model run: reads existing inputs, outlines and EXP-018/020 arrival files. CPU < 5 min.

1. **Question.** On both DEV fires the model's second lobe is on the wrong side (EXP-018, EXP-020). Is that because HRRR's wind direction
   at the fire differs from what drove the real fire?
2. **Prediction.** (a) The model's spread bearing (centroid of new burned cells, pass to pass) follows the HRRR 10 m wind at the ignition
   within 20 deg. (b) The observed spread bearing departs from HRRR by more than 30 deg in the hours that built the wrong-side lobe.
   (c) ASOS and HRRR agree within 30 deg on hourly mean direction (so a station blend alone will not fix it). Confidence 45.
3. **Test.** Hourly HRRR 10 m vector-mean direction within 5 km of the ignition; the same for the ASOS stations in each config; observed
   spread bearing = bearing from the burned centroid at one VIIRS pass to the centroid of cells newly added by the next pass (scar cells
   within 375 m of detections, as the scorer); model bearing the same from the C1 + H2 seed 0 arrival times at the same pass times.
   Downwind direction = wind "from" + 180.
4. **Pass line.** "Wind is the lead" if (a) and (b) both hold on both fires. "Not the wind" if the observed bearing is within 30 deg of
   HRRR downwind in every pass interval. Anything else: mixed, stop and report.
5. **Cost.** Under 5 CPU min, no GPU, no TEST/SEALED. Chart: hourly wind roses and the bearing series, observed vs modelled marked.

## Result (append only), 16 Dec 2026
Approval: coordinator inbox file on CHI main e4369aa (within the standing approval 12 Dec), imported with `exp.py approve --from-inbox`.
Script `scripts/pine_wind_check.py`, output `results/pinelands/exp021_result.json`, chart `69_pinelands_wind_check.png`. Under 1 CPU min.

- **(c) holds on both fires: HRRR agrees with the ASOS stations**, median |difference| 12 deg (Jones Road, 41 h) and 11 deg (Wharton,
  33 h), signed median under 1 deg. A station blend would not change the wind much.
- **(a) fails on both fires: the model does not always spread downwind.** It follows HRRR within 20 deg while the wind is 4.5-5.5 m/s
  (Jones Road afternoon, Wharton first hour). In lighter wind it leaves it. At Wharton, overnight (18:26Z -> 05:54Z, HRRR 3.5 m/s
  toward 142 deg), the real fire went 141 deg and the model went 76 deg (-67 deg). From 05:54Z on the model goes 36-39 deg, 87-102 deg left
  of the wind. At Jones Road the model turns north and north-west (343, 313 deg) in the 06-08Z hours at about 2 m/s.
- **(b) holds on both fires: the real fire also leaves HRRR, but at other times and the other way.** Wharton's day 2 (20 Jun) growth is
  toward 266-306 deg (west), against a 2 m/s wind toward 124-139 deg. Jones Road's night growth is toward 52-64 deg, 40-77 deg left of HRRR.
- **Verdict by the pass line: MIXED, so I stop and report.** The wind input is not the problem (HRRR = ASOS). The wrong-side lobes are
  the model leaving a weak wind: at Wharton overnight it misses a wind the real fire followed.
- Caveats: the observed bearing between close passes of different satellites partly measures what each swath sees, not only
  growth (Wharton 05:54Z -> 06:45Z adds 12.9 km2 in 51 min). Day-2 westward growth at Wharton may include suppression firing
  operations (burnouts along roads), which no spread model should copy. That is not checked here.

**Next (not run, needs a call):** EXP-022 (T0): what pulls the model off the wind at Wharton overnight? Compare the LF 2020 fuel models
and canopy along the model's 76 deg path with the observed 141 deg path, and switch off spotting in one seed to see whether embers or the
surface front carry the lobe. Check NJFFS / news reports for burnout operations on 20 Jun 2022 before reading the day-2 shape as fire spread.
