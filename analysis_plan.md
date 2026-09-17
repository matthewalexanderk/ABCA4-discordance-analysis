# Analysis plan — direction of AlphaMissense/ESM1b disagreement in ABCA4

**Status: agreed before fitting.** The feature-selection rule in §6 is pre-specified and
outcome-blind. Recording it here before any model is fitted is what makes the Axis 4 coefficient
predictions in `literature/research_notes.md` confirmatory rather than post-hoc.

## Aim

For ABCA4 missense variants, model the **direction of disagreement** between AlphaMissense and
ESM1b using biophysical features, via L2-regularised logistic regression, and test robustness with
and without gnomAD-sourced variants.

The response variable is the direction of disagreement — **not** pathogenicity.

## Fixed settings (do not re-derive)

| Setting | Value |
|---|---|
| AlphaMissense pathogenic | score ≥ **0.564** |
| ESM1b pathogenic | score ≤ **−7.5** |
| Excluded sources | **COSMIC**, **Cornelis et al. 2023** |
| ClinVar VUS | never used as ground truth |
| Random seed | **42** throughout |
| AM / ESM1b scores as features | **never** — they define the outcome |

**Exclusion rationale (supervisor-specified).** COSMIC catalogues *somatic* cancer mutations; a
COSMIC pathogenic label reflects cancer-driver potential, not disruption of ABCA4 retinal transport,
and Stargardt disease is germline autosomal recessive. Cornelis et al. re-classified variants
already in ABCA4-LOVD under their own modified ACMG/AMP framework, so those labels are one group's
secondary reinterpretation under a different standard; excluding them keeps label provenance
evidentially consistent.

## Cohort sizes after exclusions

Confirmed by `analysis.py` §5 (run 2026-09-17), not estimated:

| Cohort | n discordant | AM-direction | ESM-direction | Unique positions | **AM-dir positions** |
|---|---|---|---|---|---|
| With gnomAD | 958 | 106 | 852 | 696 | 87 |
| **Without gnomAD** | **455** | **64** | 391 | 376 | **52** |

The without-gnomAD arm is the binding constraint.

### ⚠ The feature budget is set by residue positions, not rows

Because CV and bootstrapping must **group by residue position** (most features are position-level
and identical across substitutions at the same residue), the number of independent minority-class
units in the binding arm is **52, not 64**.

| Basis | Events | Features @ 10 EPV |
|---|---|---|
| Rows | 64 | ~6 |
| **Residue positions** | **52** | **~5** |

**This supersedes the earlier "6–8 features" figure.** At a strict EPV of 10 the honest budget is
**five**, which under the §6 mechanism priority means dropping three whole groups (interaction
disruption, disorder, DMS substitution propensity).

### Two-tier specification — CONFIRMED 2026-09-17

Pre-registered here so that any departure from EPV 10 is deliberate and documented rather than
accidental.

| | **Primary (confirmatory)** | **Secondary (exploratory)** |
|---|---|---|
| Features | **5** | **8** |
| Mechanism groups | 1–5 only (stability, conservation, regional constraint, packing, physicochemical severity) | all 8 |
| Effective EPV | ≈ 10 | ≈ 6.5 |
| Regularisation | as specified | stronger |
| Status | confirmatory; the headline result | **hypothesis-generating only** |
| Reporting | full | wider CIs and explicit overfitting caveat |

Both tiers use **one feature set fixed on the without-gnomAD arm**, applied unchanged to the
with-gnomAD arm (see §9). The secondary tier is a superset of the primary, so the five primary
coefficients can be compared across tiers.

A third option — EPV 5, up to ~10 features, retaining all mechanisms — is **not** adopted without
explicit supervisor agreement, since it would contradict the sample-size criteria this plan cites.

---

## Sections

Run and check output after each section before proceeding. Do not run end-to-end in one pass.

### 1. Imports and data load
Load the three source files. Print shapes and column names only.

### 2. Inspect
Per file: dtypes, missingness, value ranges. No modelling.

### 3. ESM1b alone — descriptive
Apply exclusions and thresholds. Report MCC, precision, recall, F1, specificity against the
retained clinical labels.

> ⚠ **Label-provenance caveat, to be stated in the output and in the manuscript.** After exclusions
> and dropping VUS, ground truth is ~**804 pathogenic / 1,789 benign**, and **~97% of the benign
> class is gnomAD-sourced** — i.e. frequency-defined rather than independently curated.
> AlphaMissense is fine-tuned on population frequency, so this comparison structurally favours its
> specificity. Report these metrics as **descriptive context, not as an arbitration** of which
> predictor is correct.

### 4. AlphaMissense alone — descriptive
As §3. Present both predictors in one comparison table, carrying the same caveat.

### 5. Discordant set and direction label
Retain variants where the two predictors disagree at the fixed thresholds. Label
`AM_direction` vs `ESM_direction`.

Also report: how many discordant variants fall in AlphaMissense's **ambiguous band (0.34–0.564)**.
These are cases where AM is uncertain rather than benign. Collapsing them into "benign" is a
deliberate choice; flag the count and pre-register a sensitivity run excluding them.

### 6. Feature selection — pre-specified, outcome-blind

**The selection never looks at the response variable.** Ranking candidates by association with
disagreement direction would bias coefficients and invalidate the a priori predictions.

**Stage 1 — Eligibility.** Drop metadata columns and both predictor scores. ~132 biophysical
columns remain.

**Stage 2 — Redundancy.** Drop near-duplicates at **|r| ≥ 0.99** (the `HH:*`/`PP:*`/`HP:*` distance
shells contain pairs at exactly r = 1.00, which make VIF singular). Then **iterative VIF
elimination at 5.0**.

> **Which cohort defines the feature set.** Stage 2 is computed on the **without-gnomAD discordant
> set** — the binding constraint, consistent with sizing the feature set to the smaller arm. VIF is
> data-dependent, and the with-gnomAD set adds ~500 further variants that can shift correlations, so
> the cohort must be named rather than left implied. The resulting 6–8 feature list is then applied
> **unchanged** to the with-gnomAD arm; selection is **not** re-run there.

**Stage 2b — Verification, not re-selection.** After the feature set is fixed, recompute VIF for
those same features on the **with-gnomAD** discordant set and report the values.

If any exceeds 5.0, **do not change the feature set** — doing so would reintroduce the
cross-cohort specification mismatch that §9 exists to avoid. Instead **disclose** that redundancy
among the chosen features is somewhat cohort-dependent. That is itself a useful robustness finding.

**Stage 3 — Mechanism assignment.** Assign each VIF survivor to one of the eight mechanism groups
below.

**Stage 4 — Representative selection.** Keep the single highest-priority survivor per group. A
group with no survivor contributes nothing.

**Stage 5 — Budget.** Drop **whole groups** in reverse priority order until the tier's budget is met
— **5** for the primary model, **8** for the secondary. Never partially represent a group.

Under the priority ordering below, the primary model retains groups 1–5 and drops 6–8.

#### Mechanism groups, in declared priority order

Priority follows the Axis 4 predictions in `literature/research_notes.md`: the stability-versus-
evolutionary-constraint contrast carries the strongest theoretical motivation, so those two rank
first.

| # | Mechanism | Preferred representative | Predicted sign |
|---|---|---|---|
| 1 | Stability / ΔΔG | `DDmut_score` | **+** (AM) |
| 2 | Evolutionary conservation | `Consurf_score` | **−** (ESM) |
| 3 | Regional constraint | `MTR_score` | **−** (ESM) |
| 4 | Packing / burial | one mCSM distance-shell representative — *TBD, resolve at Stage 2* | **+** (AM) |
| 5 | Physicochemical severity | `Envision_deltavolume` (or nearest surviving Envision delta) | **+** (AM) |
| 6 | Interaction-network disruption | one Arpeggio `d_*` representative — *TBD, resolve at Stage 2* | **+** (AM) |
| 7 | Disorder | `IUPRED_score`, else `ANCHOR_score` | exploratory |
| 8 | DMS-derived substitution propensity | one `Demask_*` representative — *TBD, resolve at Stage 2* | **−** (ESM) |

**Within-group tie-break**, declared in advance: prefer the feature with the most direct physical
interpretation, and among equals the one most established in the literature. Record the choice and
reason for each group in the output.

> **Placeholders must be resolved in this document.** Groups 4, 6 and 8 name a *class* of feature
> rather than a column, because which members survive Stage 2 is not known in advance. Once Stage 2
> has run, **edit this table to name the actual surviving column**, with the tie-break reason. The
> final write-up should carry a fully concrete feature table, not a placeholder a reviewer has to
> take on trust. The tie-break rule is declared before seeing the outcome, so resolving the names
> afterwards does not compromise the pre-specification.

### ✅ Sign conventions — RESOLVED 2026-09-17 from primary sources

| Feature | Verified convention | Source |
|---|---|---|
| `DDmut_score` | **negative = destabilising**, positive = stabilising | Zhou et al. NAR 2023, stated twice: *"stabilising (ΔΔG ≥ 0 kcal/mol) and destabilising (ΔΔG < 0 kcal/mol)"* |
| `Consurf_score` | **negative = more conserved**, positive = more variable | ConSurf docs: *"The lowest score represents the most conserved position"*; *"negative values … indicative of slowly evolving, conserved sites"* |
| `MTR_score` | high = more missense-tolerant, low = more constrained | MTR definition (observed/expected missense) |

> ### 🚨 The pre-registered sign table was mis-specified
>
> The Axis 4 prediction table was written **before** these conventions were confirmed, and assumed
> that a larger value meant "more destabilising" / "more conserved". Both assumptions are wrong.
> The *biological* hypotheses are unchanged; the **expected coefficient signs must be restated**:
>
> | Feature | Biological prediction (unchanged) | Tabulated β | **Correct expected β** |
> |---|---|---|---|
> | `DDmut_score` | destabilisation → AM-direction | + | **−** |
> | `Consurf_score` | conservation → ESM-direction | − | **+** |
> | `MTR_score` | constraint → ESM-direction | − | **+** |
> | `HH:1.50` | burial → AM-direction | + | + (unchanged) |
>
> This correction is **not** a change of hypothesis — it is a correction of an encoding error, made
> by consulting external documentation, with the response variable playing no part. Record it as
> such, with its date, so the audit trail is intact.
>
> **Consequence:** `Consurf_score` at −0.23 *appears* to match its tabulated sign but in fact
> **contradicts** the prediction once the convention is applied. Reporting the tabulated match would
> have been a false confirmation.

### Group 5 is mis-labelled, not mis-selected — RESOLVED 2026-09-17

Group 5 is defined as "physicochemical **severity**", but `Envision_deltaPI` is a **signed**
difference: positive means the mutant residue has a higher isoelectric point, not that the
substitution is more severe. A severity measure would need the **absolute** value.

**Decision: the primary model is unchanged. The claim is corrected instead.**

Reasoning:

- The pre-registration specified *"Envision_deltavolume (or nearest surviving Envision delta)"* —
  it asked for a **delta**, and `Envision_deltaPI` is one. **The selection rule was followed
  correctly.** The defect is in the group's *name*, which was an imprecise label written in advance
  for a quantity a signed delta does not measure.
- Substituting `|ΔpI|` now would be post-hoc — not because the substitution is wrong in principle,
  but because the **trigger to look is having seen β = +0.49**. That is precisely the mechanism
  pre-registration exists to prevent.
- The honest correction is to change what is *claimed*, not what was *measured*.

**Report as:** *"substitutions toward a higher isoelectric point favour the AM-direction"* — a
directional chemistry finding. **Do not report as** "physicochemical severity loads AM-direction".

**Permitted addition:** `|ΔpI|` may be fitted as an **explicitly post-hoc sensitivity**, labelled
as such, and must never replace the primary specification or be presented as confirmatory.

#### Post-hoc sensitivity result (run 2026-09-17, 500 position-level resamples)

| Specification | β | 95% CI | Sign stability | Excludes 0 |
|---|---|---|---|---|
| **Signed `Envision_deltaPI`** (pre-registered, primary) | **+0.482** | [0.053, 1.070] | 1.000 | yes |
| `abs_deltaPI` = \|ΔpI\| (post-hoc) | +0.249 | [0.017, 0.709] | 0.994 | yes |

Correlation between the two: **r = 0.226**. The signed value is symmetric about zero (49.2%
positive, range −6.52 to +6.52), so these are substantially different quantities, not
transformations of one another.

**Both are significant, and the signed version is roughly twice the size.**

**Conclusion — the primary specification stands, and the finding is reportable as follows:**

> Chemical **magnitude** carries signal (|ΔpI| is significant), but the **directional** component
> carries roughly twice as much. Substitutions toward a higher isoelectric point favour the
> AM-direction.

Three reasons the pre-registered specification is retained:

1. It is what the selection rule produced, correctly applied.
2. **Switching would weaken the result** (0.482 → 0.249). Retaining the pre-registered version
   therefore cannot be a case of choosing the flattering option — it costs effect size.
3. The low correlation establishes that this is a substantive scientific distinction rather
   than a cosmetic one.

**Disclose alongside it:** substituting |ΔpI| perturbs other coefficients — `DDmut_score`
weakens (−0.804 → −0.572) and `Consurf_score` crosses into significance
([−0.568, 0.019] → [−0.702, −0.023]). The latter is another instance of the conservation effect
appearing and disappearing with specification, consistent with the §9b robustness findings.

#### Group 5 label

The group name "physicochemical **severity**" is **inaccurate** for a signed feature and must not
be used in the write-up. Report group 5 as **"physicochemical change (directional)"**.

This is a correction to a *label*, not to a hypothesis or a measurement. The pre-registered
*predicted sign* for group 5 was justified by severity, and since severity was not what was
measured, that prediction is scored **`n/a`** rather than confirmed or contradicted — as the
analysis code already does.

### Feature provenance — describe functionally, do not cite tools as the source

**Decision:** until the pipeline author confirms it, do **not** cite mCSM, DDMut, Arpeggio, Envision,
DeMaSk, ConSurf or MTR as having *generated* these columns. Describe each feature by what it
measures, and reference the tools as "consistent with" rather than "produced by".

Reasoning: the attribution in §7C is inferred from column names alone. The set spans **seven
different tools**, which points to a bespoke aggregation rather than any single tool's native
output — so only the person who built the file can confirm it. Citing a paper for a column it did
not generate is a concrete, checkable error; describing the column accurately is never wrong, and
the analysis does not depend on the attribution either way.

### Data provenance dates — record the absence explicitly

**Decision:** state in the notebook that the ClinVar release, gnomAD version and AlphaMissense
export date are **not recorded**, rather than leaving the fields blank.

Reasoning: an explicit "unknown" is auditable; a blank reads as an oversight. The SHA-256 checksums
already pin exact file contents, which is the reproducibility-critical part — version strings add
provenance context, not reproducibility.

### ESM1b genome-wide baseline — not required; use the within-tool comparison

**Decision:** do not block on downloading the Brandes et al. proteome-wide predictions.

Reasoning: **AlphaMissense reports 32% likely-pathogenic genome-wide and calls 43.0% on ABCA4** —
+11 points, for a tool with **no sequence-window limitation whatsoever**. ABCA4 is therefore
genuinely elevated independent of ESM1b's tiling.

That converts the open question from *"we cannot distinguish constraint from artefact"* into
*"there is real constraint in this protein, and ESM1b's 61.3% may additionally reflect windowing."*
It does not quantify ESM1b's specific excess, so the download remains an **optional refinement**,
not a prerequisite.

**Discussion sentence, using only verified numbers:**

> AlphaMissense classifies 43.0% of possible ABCA4 substitutions as likely pathogenic against a
> reported proteome-wide rate of 32%, indicating genuine constraint in this protein. ESM1b's
> markedly higher rate of 61.3% at its published threshold may reflect that constraint together
> with the effect of scoring a 2,273-residue protein through overlapping 1,022-residue windows;
> the two contributions cannot be separated without a proteome-wide ESM1b baseline.

**Mandatory sensitivity run:** repeat the primary model without `MTR_score`. MTR is derived from
population missense depletion, partially encoding the same frequency signal AlphaMissense was
fine-tuned on.

### 7. Model
Standardise features to zero mean / unit variance. L2-regularised logistic regression,
`class_weight='balanced'`, target = direction. **Report the `C` value used and how it was chosen**
(fixed vs cross-validated) — with standardised features, coefficient magnitudes depend on it.

### 8. Cross-validation and bootstrap
Stratified 5-fold CV, ROC-AUC reported as mean ± SD. Then refit on **1,000 bootstrap resamples**;
report each coefficient's mean and 95% CI.

Standardisation must happen **inside** each CV fold and each bootstrap resample, via a pipeline —
fitting the scaler on the full data before splitting leaks information across folds.

### 9. gnomAD comparison

Repeat **sections 5–8 only** in both arms. Sections 3–4 are *not* repeated: excluding gnomAD leaves
only ~46 benign variants, on which specificity is not interpretable.

**The feature set is fixed by §6 sized to the smaller arm (~6–8) and used unchanged in both arms.**
A coefficient is defined conditional on the other features in the model, so a differently specified
model produces a different estimand — with features this correlated, dropping a correlated partner
can flip a sign with identical data. Holding the specification constant means any difference between
arms is attributable to the data.

The smaller arm will have wider bootstrap CIs. That is the honest representation of reduced
information and should be reported, not engineered away.

Flag any feature whose coefficient sign flips between cohorts.

### 10. Secondary robustness checks

Clearly labelled as secondary, not the main deliverable:
- Ablation study for feature importance
- Forest plots of bootstrapped coefficients
- SHAP analysis — noting that for a linear model with standardised features SHAP reduces to
  approximately coefficient × (value − mean), so it corroborates the coefficients rather than
  providing independent evidence. Ablation is the more informative of the two.

---

## Robustness of the conservation result (run 2026-09-17, after §9)

`Consurf_score` was the one coefficient whose status varied by specification — inconclusive in the
5-feature primary model, significant and **contradicting** the pre-registered prediction in the
8-feature and with-gnomAD models. Four internal checks asked whether that reversal is a real effect
or a specification artefact. All fitted on the **with-gnomAD** arm (where the effect reaches
significance), 500 position-level bootstrap resamples, extended C grid.

### Check 1 — structural effects do not depend on ConSurf

| Feature | β with ConSurf | β ConSurf removed | Δ | Sign stable |
|---|---|---|---|---|
| `DDmut_score` | −0.677 | −0.775 | −0.098 | ✓ |
| `HH:1.50` | +0.378 | +0.444 | +0.067 | ✓ |
| `Envision_deltaPI` | +0.573 | +0.627 | +0.054 | ✓ |
| `MTR_score` | +0.115 | +0.123 | +0.008 | ✓ (non-sig both) |

All significant effects remain significant; no shift exceeds 0.10. **The headline structural finding
is independent of the contested coefficient.**

### Check 2 — ConSurf survives in reduced models

| Model | β | 95% CI | Sign stability | Excludes 0 |
|---|---|---|---|---|
| Full primary | −0.284 | [−0.666, −0.081] | 1.000 | yes |
| **Minimal: DDmut + HH + ConSurf** | **−0.209** | **[−0.477, −0.060]** | 1.000 | yes |
| MTR removed (pre-registered sensitivity) | −0.281 | [−0.654, −0.081] | 1.000 | yes |

The specification-artefact hypothesis predicted the effect would appear only in richly specified
models. **It did the opposite** — the effect is present and significant in the *simplest* model.
Stability under MTR removal also argues against simple collinearity with the population-derived
constraint term.

### Check 3 — alternative encodings of conservation

Each fitted alongside `DDmut_score` + `HH:1.50`.

| Encoding | β | 95% CI | Sign stab. | Excludes 0 | Consistent with "conserved → AM-direction"? |
|---|---|---|---|---|---|
| `Consurf_score` continuous (−ve = conserved) | −0.209 | [−0.477, −0.060] | 1.000 | yes | ✅ |
| Conserved indicator (`Consurf_score` < 0) | **+0.166** | [0.014, 0.481] | 0.982 | yes | ✅ |
| Highly conserved (bottom quartile) | **+0.286** | [0.088, 0.547] | 0.998 | yes | ✅ |
| `Demask_entropy` (independent tool) | −0.262 | [−0.603, −0.104] | 1.000 | yes | same direction |
| `Envision_delta_PSIC` | −0.169 | [−0.483, 0.049] | 0.914 | no | same direction, non-sig |

**A built-in validity check passes:** because negative ConSurf means *conserved*, a conserved
*indicator* must carry the **opposite** sign to the continuous score for the same underlying claim.
The indicators are positive while the continuous score is negative — consistent. Had they shared a
sign, the convention reading would have been wrong rather than the biology.

`Demask_entropy`, from an entirely separate tool, points the same way with a CI excluding zero.

### Conclusion

The reversal is **not** a specification artefact. It is consistent across model specifications and
across four of five encodings spanning two independent conservation measures.

Two limits remain, and both must be stated:

1. **It is small.** |β| 0.17–0.29 against `DDmut_score` at 0.53–0.83 — a real but minor effect
   beside the structural signal.
2. **It does not reach significance in the primary arm.** Significant with gnomAD and in reduced
   models; inconclusive in the 5-feature without-gnomAD primary. By the pre-registered rule the
   confirmatory verdict is therefore **"not confirmed"**, and this is robust *exploratory* evidence.

**Wording for the manuscript:**

> The ConSurf coefficient remained small and negative across model specifications and under four
> alternative encodings of conservation (including an independent measure, DeMaSk entropy), all of
> which agreed in direction and four of the five encodings tested yielding bootstrap confidence
> intervals excluding zero. Consistent sign and intervals excluding zero were obtained in reduced
> models and in the larger with-gnomAD cohort, but not in the primary arm. Removing ConSurf left the
> DDMut and HH:1.50 coefficients qualitatively unchanged. Together this provides robust exploratory
> evidence that conserved positions favour the AM-direction, contradicting the pre-registered
> evolutionary prediction.

> ⚠ **Precision note.** Do not write "four alternative encodings … with CIs excluding zero" without
> qualification: `Envision_delta_PSIC` agreed in direction but its interval spans zero
> ([−0.483, 0.049]). Of the five encodings tested, **all five agree in direction, four exclude
> zero.** State it that way — the discrepancy is visible in any supplementary table.

---

## Decisions confirmed 2026-09-17 (before any model was fitted)

**1. The AlphaMissense ambiguous band (0.34–0.564) is EXCLUDED from the primary analysis.**
Inclusion becomes the sensitivity check, reversing the original plan.

Justification: exclusion **does not touch the binding constraint** — AM-direction variants cannot be
ambiguous by construction (they require AM ≥ 0.564), so the minority class stays at 106 / 64 and the
AM-direction position counts stay at 87 / 52. It removes 311 variants scored in a range Cheng et al.
state is *"likely less accurate"*, and improves imbalance from **6.1:1 to 3.7:1** in the binding arm.

| Cohort | Band | n | AM-dir | ESM-dir | Ratio | AM-dir positions |
|---|---|---|---|---|---|---|
| with gnomAD | all | 958 | 106 | 852 | 8.0:1 | 87 |
| with gnomAD | **excluded** | 647 | 106 | 541 | 5.1:1 | 87 |
| without gnomAD | all | 455 | 64 | 391 | 6.1:1 | 52 |
| **without gnomAD** | **excluded (primary)** | **301** | **64** | **237** | **3.7:1** | **52** |

**2. The primary model uses 5 features (EPV ≈ 10).**
Acknowledged counter-argument: EPV = 10 was derived for *unpenalised* regression, L2 is the standard
remedy for low EPV, and 52 is a lower bound on effective sample size. Five is therefore conservative
on two counts. Adopted regardless because (a) the estimand is **coefficient sign**, and overfitting
in a penalised model manifests as sign instability, attacking the claim directly; and (b) this plan
cited Peduzzi and Riley *before* the counts were known, so relaxing them afterwards would be
goalpost-moving.

**3. The mechanism priority ordering is NOT revised.**
At five features the primary model retains groups 1–5 and drops 6–8. This means **group 8 (DeMaSk,
DMS substitution propensity) — a pre-registered ESM-side prediction — is not tested in the primary
model**, which therefore tests Axis 4 **asymmetrically**: three AM-side features against two ESM-side.

Re-ordering to fix this after seeing the budget would be post-hoc. The ordering stands, and the
consequence is disclosed rather than corrected.

> **Required statement in methods and results:** one pre-registered ESM-side hypothesis (group 8) is
> tested **only** in the 8-feature exploratory model. The complete two-sided test of Axis 4 exists
> only at that tier. If DeMaSk shows a stable negative coefficient with a CI excluding zero there,
> it is reportable as **exploratory evidence motivating a properly powered follow-up**, not as a
> confirmatory result.

---

## Pre-registered sensitivity analyses

1. ~~Excluding~~ **Including** AlphaMissense's ambiguous band (0.34–0.564) — exclusion is now the
   primary specification (decision 1 above), so inclusion is the sensitivity check.
2. Excluding `MTR_score` from the feature set.
3. **Varying the VIF threshold.** The 5.0 cutoff was specified before any analysis was run and is
   retained. Tested post hoc for sensitivity only (2026-09-17):

   | VIF cutoff | Survivors | Group 5 representative |
   |---|---|---|
   | 2.5 | 40 | `Envision_deltaPI` |
   | **5.0 (specified)** | 51 | **`Envision_deltaPI`** |
   | 10.0 | 58 | `Envision_deltavolume` |
   | none | 71 | `Envision_deltavolume` |

   **Six of eight representatives are invariant to the threshold.** Group 5 flips between
   `Envision_deltaPI` and `Envision_deltavolume`; group 2 changes only at the stricter 2.5.

   Two pre-registered rules appear to conflict here — the VIF filter eliminates
   `Envision_deltavolume`, which the preference list ranks first. The plan resolves this without
   amendment: Stage 2 (VIF) precedes Stage 4 (representative selection), so the preference list
   operates on survivors; and the group 5 entry already specified the fallback,
   *"or nearest surviving Envision delta"*. Raising the threshold now, having seen that it would
   rescue the preferred feature, would be post hoc. **The threshold stands at 5.0.**

   Both candidates are group 5 physicochemical severity measures, so the *mechanism* under test is
   unchanged; only the proxy differs (isoelectric-point change vs volume change).

   **Sensitivity run:** refit the primary model substituting `Envision_deltavolume` for
   `Envision_deltaPI`, and report whether the other four coefficients or any sign changes.

   **Manuscript-ready wording:**

   > Redundant features were removed in two steps: exact and near-exact duplicates were dropped at
   > |r| ≥ 0.99, then features were eliminated iteratively by variance inflation factor at a cutoff
   > of 5.0, corresponding to R² = 0.80. This is deliberately stricter than the commonly applied
   > VIF > 10 convention. VIF cutoffs are heuristics without formal justification (O'Brien 2007;
   > Craney & Surles 2002), so the threshold was fixed in advance and its influence assessed
   > directly: six of eight mechanism representatives were invariant across cutoffs of 2.5, 5, 10
   > and none. The cutoff of 5.0 eliminated `Envision_deltavolume`, so the physicochemical-severity
   > group was represented by `Envision_deltaPI` under the pre-specified "nearest surviving Envision
   > delta" rule; a sensitivity model substituting `Envision_deltavolume` is reported.
   >
   > VIF was computed by its definition, 1 − R⁻² of each feature regressed on the remainder, rather
   > than from the inverse correlation matrix, because exact linear dependencies among the feature
   > set (for example `Envision_deltaWeight` = `Envision_AA2_weight` − `Envision_AA1_weight`) make
   > the latter return finite but meaningless values instead of diverging. Such dependencies are not
   > detectable by pairwise correlation when no single pair exceeds the cutoff.
   >
   > In the final models all retained features had VIF between 1.02 and 1.28 in both cohorts.

   Citations (verified via Crossref):
   - O'Brien RM (2007) *A Caution Regarding Rules of Thumb for Variance Inflation Factors.*
     Quality & Quantity 41:673–690. doi:10.1007/s11135-006-9018-6
   - Craney TA & Surles JG (2002) *Model-Dependent Variance Inflation Factor Cutoff Values.*
     Quality Engineering 14:391–403. doi:10.1081/qen-120001878

4. Varying the ESM1b threshold. **Figures below verified directly against the source files
   (2026-09-17), not carried over as estimates:**

   | Quantity | Value |
   |---|---|
   | ESM1b rows in `ESM1b-P78363.csv` | 45,460 (all unique) |
   | Median ESM1b score for ABCA4 | **−8.829** (mean −8.776) |
   | ESM1b ≤ −7.5, all ESM1b rows | 26,467 / 45,460 = **58.22%** |
   | ESM1b ≤ −7.5, variants scored by **both** tools | **61.29%** |
   | AlphaMissense ≥ 0.564, variants scored by **both** tools | **42.99%** |

   Quote the **both-scored** figures (61.3% vs 43.0%) for any like-for-like comparison; the 58.2%
   uses the larger ESM1b-only denominator.

   Because ABCA4's median ESM1b score sits **below** the −7.5 cut, the published threshold falls
   inside this protein's benign tail. The AM:ESM direction ratio moves from ~8:1 at −7.5 to roughly
   1:1 at −10, so the observed class imbalance is substantially threshold-dependent. Report this.
