# A55 rehearsal: reading (exploration, DEV fires only)

Numbers from `TABLE.md` / `score.json`. These are readings, not new rules.

1. **The stop rule holds on house bits alone.** Pooled house bits per building: M6c (F4b) 0.6018 against M5 (S1) 0.5927, worse by 0.009.
   Median Jaccard (0.382 against 0.376) and every fire's area error stay inside their limits. With curing (F2) out, the spread damage
   seen in A52 (median Jaccard 0.231) is gone: TG1 and CR1 move the burned area very little.
2. **M6c is worse than M5 even with S1.** M6c with S1 is 0.5978 against M5's 0.5927, so the loss is not F4b's alone.
3. **F4b's single s does not carry over to these three fires.** s = 0.459 (seven DEV fires, equal weight) against S1's 0.7121. On M5's
   own runs F4b is already worse than S1 (0.5953 against 0.5927). Marshall's expected loss at S1 is 1239 against 1196 recorded; at F4b
   it is 798. The leave-one-fire-out s (0.45-0.46) barely moves, so the fit is set by the other four fires. F4b's removal improves
   house bits by 0.0040, just under the 0.005 drop line, so by the rule it is kept.
4. **TG1 and CR1 both fail the drop rule.** Removing TG1 improves house bits by 0.0130 and removing CR1 by 0.0259 (4-seed paired
   ablations against M6c seeds 0-3). Neither changes median Jaccard by more than 0.002.
5. **Seed count matters more than any fix.** M6c with 4 seeds scores 0.6309 against 0.6018 with 8 seeds (F4b), a 0.03 gap. The
   ablations compare 4 seeds with 4 seeds (same seeds), and the stop rule compares 8 with 8, so neither comparison is unfair, but the
   ablation deltas sit on top of a noisier base.
6. **Almeda's house AUC is below 0.5 in every variant** (0.41-0.45): the model ranks Almeda's houses the wrong way round, and no
   cycle-2 fix touches that. RG-CAL1 passes only because M5 is already there (0.428).
7. Regression cases pass: RG-ET1 x1.014, RG-ALM1 x1.075; RG-CAL1 every fire within 0.05 of M5.
