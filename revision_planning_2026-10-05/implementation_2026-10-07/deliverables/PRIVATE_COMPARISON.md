# Private original-versus-revised comparison

For project review only. This comparison is excluded from the notebook's audience-facing results, slides and speaker notes.

| Procedure | Mean outer ROC-AUC ± sample SD | Pooled AP |
|---|---:|---:|
| Recorded checkpoint MI/L2, rounded | 0.648 ± 0.065 | 0.233 |
| Repaired MI/L2 reference, same outer positions | 0.647700 ± 0.064808 | 0.232851 |
| Joint HBFS-style subset/LR procedure | 0.832508 ± 0.089910 | 0.559437 |

The repaired reference and joint results use the same 237-variant cohort, outcome coding, five outer position-grouped splits and 0.5 classification threshold. The source table contains the complete metrics and the penalty-restricted rows. Checkpoint values are recorded rounded outputs; their extra decimal precision is not recoverable from this comparison.

The reference selects MI top-k with balanced L2 LR; the revised procedure jointly searches subsets and LR configurations, including ECD1 membership. The candidate pool, selection procedure, model search and acknowledged dataset-informed choices differ. This is therefore a comparison of complete procedures, not an isolated test of HBFS or ECD1. It does not justify choosing a penalty or expanding settings based on outer-fold performance, and it does not establish clinical superiority.

The repaired reference was completed before this notebook reorganisation. Its saved outputs were retained; neither it nor the earlier individual-DDMut ablation was rerun for this delivery.
