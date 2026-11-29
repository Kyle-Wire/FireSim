# A32 setting F1: what `--fuel-disturbance ads` changes (before any run)

```
python scripts/fuel_disturbance_check.py ../data results/fuel_disturbance/f1_changed_share.json fires/east_troublesome_2020.json fires/camp_2018.json fires/tubbs_2017.json fires/marshall_2021.json
```

Rules: LANDFIRE Fuel Rulesets Database, LF 2016 Remap (table `Master_Rulesets`, map zones 3, 5, 6, 28, 33, codes 0 and 5xx),
on cells the USFS aerial detection survey maps as mountain pine beetle mortality 2000 to the fire year (`firesim/ads.py`).
Severity from summed dead trees per acre (<5 low, 5-20 moderate, >=20 high); time since disturbance from the peak ADS year,
over 10 years put in the oldest class (3). The rules set no canopy value (9999), so CC, CH, CBH, CBD are kept.

| Fire | Burnable cells (whole box) | ADS-mapped | Rule found | Fuel model changed | Share of burnable | Over 10 yr, put in class 3 |
|---|---|---|---|---|---|---|
| East Troublesome | 3,254,816 | 2,021,680 | 1,882,343 | 1,263,089 | **38.8 %** | 1,695,298 |
| Camp | 3,028,685 | 86,663 | 70,859 | 21,062 | **0.70 %** | 491 |
| Tubbs | 1,987,113 | 59 | 36 | 5 | 0.00 % | 0 |
| Marshall | 245,707 | 4,847 | 4,355 | 1,126 | 0.46 % | 2,296 |

- East Troublesome, main changes: TL3 → GS1 695k cells, TU5 → GS1 178k, TU5 → GS2 119k, TU1 → GS1 96k, GS2 → TU1 53k.
  90 % of the cells with a rule peaked in 2009 or earlier, so their time since disturbance (over 10 years) is past LANDFIRE's oldest
  class and was put in it.
- Camp is over A32's 0.5 % line (mostly low severity, TU5 → TL7 and TL6 → TL9), so it is re-run with F1.
- Marshall reads LF 2020 fuels; F1's rules and EVT/EVC/EVH are LF 2016's, so its count is approximate. It is under the line.
