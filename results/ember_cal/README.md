# Ember tuning on real fires (lever 2): the script and its check, no fire run yet (11 Dec 2026)

Script `scripts/ember_cal.py`; its header fixes the choices. Numbers below: `check.json`, from saved runs only, read at 17 h.

| Fire | Outlines inside 17 h | Score of 4 saved seed pairs | Score if everything burns | Houses lost in the model by 17 h / full run | In the record |
|---|---|---|---|---|---|
| camp_2018 (M5U1b) | 3.35, 9.45 | 2.36, 2.37, 2.36, 2.35 | 2.08 | 9,855 / 11,236 | 16,493 |
| tubbs_2017 (M5U1b) | none: houses only | 0.65, 0.61, 0.82, 0.63 | 1.59 | 11,273 / 11,696 | 5,185 |
| eaton_2025 (M5_72h) | 4.3 | 2.43, 2.45, 2.45, 2.43 | 2.61 | 28,848 / 39,168 | 9,419 |
| palisades_2025 (M5_72h) | 11.51 | 1.92, 2.01, 2.04, 1.90 | 2.48 | 2,354 / 7,344 | 6,845 |

- Lower is better. Seed luck moves one evaluation's score (mean of the four fires) by about 0.031 (sd, four pairs per fire, so rough). Two settings closer than about 0.09 cannot be told apart.
- Camp and Tubbs rows are saved U1b runs (an old switch), because plain M5 was not saved one seed at a time there. They show the noise; they are not M5's score.
- **Trap:** on Camp "everything burns" beats the saved runs, since 55 % of its houses were lost. A setting that only burns more can look better there. Each fire's area ratio and house AUC are stored beside the score and must be read too. A run that hits the time cap scores at least 0.5 worse than M5.
- Uncut, the script's house bits equal `a52_score.py`'s on all four fires. Its optimiser finds a planted setting on made-up scores (20 tries).
- Time per evaluation (8 runs, about 8 threads): 40 to 60 min, from logs of earlier runs up to hour 17. A budget of 20 settings is 13 to 20 h.
- Not tested: an actual evaluation, and the refusal of a first setting other than M5's. Both need the pause lifted. The refusal to start while a hold file exists was tested and works.
