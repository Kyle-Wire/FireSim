# M5 error tables (10 Dec 2026)

`<fire>_M5.npz` for the seven DEV fires, made by `M5_tables.sh`: `scripts/error_table.py` on each fire's saved M5 run
(`a52_score.m5_run`), then `scripts/add_ads_columns.py`. Same layout as `*_H3E1_a32.npz`. Like those tables, the model
side is seed 0's arrival (`arrival_seed0.npz`), not the 8-seed ensemble. Log: `M5_tables.log`.

Limits, read from the log:
- Almeda: 0 points. M5 seed 0 dies at the start (FL0), so the model burns nothing by the last outline.
- Eaton and Palisades: no record side ("record only 0, both 0"). These blind-fire configs carry no timed outlines or
  satellite passes for `observed_arrival`, so every point is "model only".
- Usable for the shape screen: Marshall (230 points), East Troublesome (7,416), Tubbs (2,219), Camp (6,359).
