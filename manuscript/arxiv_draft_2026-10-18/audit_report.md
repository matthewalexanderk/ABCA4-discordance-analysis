# Independent skills audit and arXiv preparation — 18 October 2026

Six independent skill reviews covered scientific critical thinking, scikit-learn implementation, statistical analysis, citation management, scientific writing and venue preparation. This is an assistant-supported working audit for the authors, not independent scientific peer review or human approval. The original publication checkpoint is preserved.

## Findings and remedies

1. **Evidence gap:** the historical all-11/20/18 cohort statements about residues 138–271 lacked an archived aggregate. They were omitted from this edition. Supported overall structural missingness and the cited independent structural observation remain. This does not demonstrate that the omitted numbers were false.
2. **Feature-count wording:** the 17 retained features include ECD1. Main and supplementary wording now say so.
3. **Interpretation:** model-score threshold wording is consistent; pooled ranking may reflect fold-specific scales; position-cluster intervals do not account for neighbouring-position dependence. Existing exploration, reference-label, conditional-uncertainty and nonclinical limitations remain.
4. **Provenance:** six DOME placeholders were replaced by explicit unavailable/not-recorded/private states. They remain unresolved facts. Repository access is stated truthfully.
5. **Citation checks:** the supplied Shrake–Rupley original method was checked; Kennedy's unsupported initials were replaced with the repository handle. Preprint and DDMut verification limits are recorded separately.
6. **Evidence map:** the prior numeric inventory could misassign literature support and count digits in identifiers as quantitative facts. The new sentence/row registry binds exact text and preserves pending verification rather than claiming complete support. Human claim review remains outstanding.
7. **Packaging:** a separate combined ReportLab PDF and ASCII metadata draft were prepared. The checkpoint renderer and verifier were not modified.

## Computational scope and results

The frozen implementation uses grouped outer and inner validation, training-only transformations, MI-prioritised within-subset correlation filtering, iterative maximum-VIF removal, deterministic search/ties and ranked primary refit fallbacks. Static SHAP inspection confirms training backgrounds and held-out log-odds reconstruction checks; SHAP was not regenerated.

The read-only saved-model verifier checked all 45 primary/feature-family-ablation outer fits: hashes, split identities, allowed universes, group disjointness, regenerated predictions and AUC. It confirmed 237 variants at 190 positions, 40 positives at 28 positions. The primary inner-fold counts were 3/3/3/5/3. There were 3,710 recorded invalid inner candidate/configuration rows and zero ranked outer-refit failures; invalid trials are not failed outer evaluations.

Primary results remain mean fold ROC-AUC 0.8670352564, AP 0.5354548711 and MCC 0.5926861652, with TN 165, FP 32, FN 5 and TP 35. Independent statistical reconciliation matched pooled metrics to numerical precision. The earlier independent penalised-cache audit regenerated both sensitivity procedures' predictions; no new penalised fits were made. All 88 saved regional contrasts retained positive estimates and 2,000 usable draws. These checks do not establish independent biological validation or full from-scratch fitting reproducibility.

Five new bounded synthetic tests passed: complete outer-search isolation from held-out inputs/labels, MI-priority correlation filtering, one-at-a-time VIF recalculation, deterministic proposal exhaustion and recorded ranked-refit failure fallback. The existing five robustness unit tests and original publication verifier passed. Seven result tables retain their original bodies; Table 2B has been transposed to match Table 2A's procedure rows and candidate-count column. All result values, two figure hashes, all 21 paired DOME rows and 24 threshold-metric cells are preserved.

## Prospective hardening, not a defect in the saved runs

The penalised sensitivity implementation does not wrap every preprocessing exception in `FitFailure` and lacks the primary procedure's ranked outer-refit fallback. The saved results did not fail through those paths. Any change belongs in a separately versioned computational revision, rather than silently changing the frozen scientific source or its cache hashes. A future full refit should follow the existing resource-bounded plan; new block-grouped primary validation or external evaluation needs its own dated design.
