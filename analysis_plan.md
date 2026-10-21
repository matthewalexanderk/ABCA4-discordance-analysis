# Analysis plan — direction of AlphaMissense/ESM1b disagreement in ABCA4

**Status: agreed before fitting — but see post-review correction 1 below.** The feature-selection
rule in §6 is pre-specified and outcome-blind. Recording it here before any model was fitted is what
is intended to make the Axis 4 coefficient predictions confirmatory rather than post-hoc.

> ⚠️ **This claim cannot be independently verified.** Version control was initialised only after the
> analysis was complete, so no versioned state exists in which this plan predates the results. See
> correction 1. Readers requiring a verifiable pre-registration should treat the confirmatory
> results as exploratory.

> **Cohort redefined 2026-09-24.** On supervisor instruction, Cornelis et al. is now included and
> VUS are excluded from every cohort. Results recorded before that date use the superseded cohort.
> See "Cohort redefinition — 2026-09-24" below.

## ⚠️ Post-review corrections (2026-09-18)

An adversarial external review of this plan and the research notes produced seven findings
that required action. All are recorded here, including the one that cannot be fixed.

---

### 1. The pre-registration has no independent audit trail — UNFIXABLE

**The problem.** Version control was initialised *after* the analysis was complete. Commit
`c70e38f` adds this plan, `analysis.py`, `research_notes.md` **and already-executed figures**
in a single commit. There is therefore **no versioned state in which the plan exists before
the results did.**

The statement *"agreed before fitting"* is true, but **cannot be independently verified by
anyone outside the project.**

**This cannot be repaired.** Backdating commits would be fabrication. The honest position:

> The analysis plan, including the predicted coefficient signs, was fixed before any model was
> fitted. However, it was not placed under version control or deposited until after the
> analysis was complete, so this cannot be independently verified. Readers who require a
> verifiable pre-registration should treat the confirmatory results as exploratory.

**For any future work:** deposit the plan (OSF, AsPredicted) or at minimum commit it, **before
the first model runs.** This is a process failure, not a results failure, but it is the single
most damaging criticism available against the work.

---

### 2. The headline result may be partly circular — NEW LIMITATION

**The problem.** `DDmut_score` and `HH:1.50` are both derived from **protein structure**.
AlphaMissense **conditions on protein structure** — and its spatial cropping (see §4 of the
research notes) makes that dependence stronger, not weaker.

So the finding *"destabilisation and burial drive the AM-direction"* may partly **restate
AlphaMissense's architecture** rather than reveal a property of the variants.

Excluding the AM and ESM1b scores as *features* does **not** address this, because the
**outcome label is itself a coarsening of the AM score**. The 0.109 AUC that `DDmut_score`
contributes is consistent with recovering AlphaMissense's structural channel.

**Required statement in the discussion:**

> Because AlphaMissense conditions on predicted structure, and both `DDmut_score` and
> `HH:1.50` are structure-derived, the association between structural features and the
> AM-direction is partly expected from the predictor's architecture. This analysis cannot
> separate "AlphaMissense responds to structural damage" from "structure-derived features
> recover AlphaMissense's internal representation". The finding is consistent with the
> mechanism but does not independently establish it.

A design that could separate them would need features **not** derived from the same predicted
structure — for example experimentally determined stability measurements.

---

### 3. The sign-convention corrections were asymmetric — DISCLOSE

Correcting the conventions changed three verdicts, and **two of the three favoured us**:

| Feature | Under the original (wrong) signs | After correction |
|---|---|---|
| `DDmut_score` | **contradicted** | ✅ **confirmed** |
| `MTR_score` | **contradicted** | inconclusive |
| `Consurf_score` | appeared to match | ❌ **contradicted** |

The earlier write-up highlighted the ConSurf correction — the one that *hurt* — as evidence of
rigour, without noting that the other two **converted a contradicted headline into a confirmed
one**. That asymmetry must be stated. The correction was justified on documentary grounds and
the analysis was blind to the outcome when it was made, but the reader should be told which
way it moved the result.

---

### 4. The |ΔpI| comparison was not identified — CORRECTED

**Two errors retracted:**

**(a)** The claim that *"the low correlation (r = 0.226) establishes a substantive scientific
distinction"* is **wrong**. For a near-symmetric variable, corr(x, |x|) ≈ 0 **by algebra** — a
symmetric normal gives 0.013. The low correlation demonstrates nothing and the argument is
withdrawn.

**(b)** *"The directional component carries roughly twice the signal"* was inferred from two
**separate** models, which does not identify the comparison.

**Corrected analysis — both terms fitted jointly (500 resamples):**

| Feature | β | 95% CI | Excludes 0 |
|---|---|---|---|
| **`Envision_deltaPI`** (signed) | **+0.380** | **[0.048, 1.013]** | ✅ **yes** |
| `abs_deltaPI` (magnitude) | +0.143 | [−0.093, 0.463] | ❌ no |

**This is a cleaner result than the original claim.** With both in one model, the signed term
survives and the magnitude term does not. Report as:

> With signed and absolute ΔpI fitted jointly, only the signed term's interval excludes zero.
> The association is with the **direction** of the isoelectric-point shift, not its magnitude.

*(Note: `Consurf_score` also crosses into significance in this specification — another
instance of the pattern in §9b.)*

---

### 5. Cohort composition was never reported — ADD

The primary modelling cohort (n = 301) is:

| Label | n | % |
|---|---|---|
| **VUS** | **171** | **56.8%** |
| Pathogenic | 125 | 41.5% |
| Benign | 5 | 1.7% |

**The analysis is predominantly modelling disagreement among variants nobody has classified.**
That is arguably the most clinically interesting framing available and it appeared nowhere in
the previous write-up. State it.

> **Superseded 2026-09-24.** With VUS excluded, the primary cohort is 126 pathogenic and 5 benign.
> See "Cohort redefinition — 2026-09-24" below.

*(The external review claimed ~94% pathogenic. That figure is wrong — it conflates the §3.5
ground-truth set with the discordant modelling cohort.)*

---

### 6. Stale and mis-cohorted numbers — FIXED

| Location | Was | Now |
|---|---|---|
| Feature budget, two places | "6–8 features" | **5 primary / 8 secondary** |
| `DDmut_score` range | "0.53–0.83" | **0.572–0.827** |
| Annotated variant count | 3,916 | **3,915** raw, **3,911** with both scores |
| Ambiguous-band figures | "358 of 975" | **358/975 pre-exclusion; 311/852 post-exclusion** — state which |
| CV description | "Stratified 5-fold" | **StratifiedGroupKFold, grouped by residue position** |
| Bootstrap count | "1,000" | **1,000 primary; 500 for robustness runs** |
| AM-side vs ESM-side | "three AM-side vs two ESM-side" | **2 vs 2, plus one unpredicted (group 5 scored n/a)** |

---

### 7. Permutation null — ADDED

The external review noted correctly that feature selection ran **once, outside** the
cross-validation loop, so 0.833 is not a fully clean out-of-sample estimate, and that no null
was reported.

**Permutation test (200 position-level label shuffles, C fixed at 0.03):**

| | |
|---|---|
| Observed ROC-AUC | **0.839** |
| Null mean ± SD | **0.498 ± 0.075** |
| Null 95th percentile | 0.613 |
| Null maximum | 0.676 |
| **Permutation p-value** | **< 0.005** (0 of 200 nulls reached the observed value, so this is the 1/201 resolution floor, not a point estimate) |

Labels were shuffled **at the position level**, preserving the clustering structure. The null
centres on 0.50, which validates the procedure — a null centred elsewhere would indicate a
leak.

**The observed value exceeds every one of 200 nulls**, and sits 4.5 standard deviations above
the null mean. Whatever residual optimism the selection step introduces, **it is far too small
to account for the result.**

---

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
| Excluded sources | **COSMIC**, **Cornelis et al., 2022** (the `Source` string in the dataset; the paper itself is Cornelis et al. **2023**, *Human Mutation* — the code must match the string, not the citation) |
| ClinVar VUS | never used as ground truth |
| Random seed | **42** throughout |
| AM / ESM1b scores as features | **never** — they define the outcome |

**Exclusion rationale (supervisor-specified).** COSMIC catalogues *somatic* cancer mutations; a
COSMIC pathogenic label reflects cancer-driver potential, not disruption of ABCA4 retinal transport,
and Stargardt disease is germline autosomal recessive. Cornelis et al. re-classified variants
already in ABCA4-LOVD under their own modified ACMG/AMP framework, so those labels are one group's
secondary reinterpretation under a different standard; excluding them keeps label provenance
evidentially consistent.

> **Superseded 2026-09-24.** On supervisor instruction, Cornelis et al. is now included and VUS
> are excluded from every cohort, not only from ground truth. The table and rationale above are
> kept as the original record. See "Cohort redefinition — 2026-09-24" below.

## Cohort sizes after exclusions

Confirmed by `analysis.py` §5 (run 2026-09-17), not estimated:

| Cohort | n discordant | AM-direction | ESM-direction | Unique positions | **AM-dir positions** |
|---|---|---|---|---|---|
| With gnomAD | 958 | 106 | 852 | 696 | 87 |
| **Without gnomAD** | **455** | **64** | 391 | 376 | **52** |

The without-gnomAD arm is the binding constraint.

> **Superseded 2026-09-24.** Under the redefined cohort the primary arm is 131 variants,
> 40 AM-direction, 110 positions and 28 AM-direction positions (EPV 5.6). See
> "Cohort redefinition — 2026-09-24" below.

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

**Stage 1 — Eligibility.** Drop metadata columns and both predictor scores. 131 biophysical
columns remain.

**Stage 2 — Redundancy.** Drop near-duplicates at **|r| ≥ 0.99** (the `HH:*`/`PP:*`/`HP:*` distance
shells contain pairs at exactly r = 1.00, which make VIF singular). Then **iterative VIF
elimination at 5.0**.

> **Which cohort defines the feature set.** Stage 2 is computed on the **without-gnomAD discordant
> set** — the binding constraint, consistent with sizing the feature set to the smaller arm. VIF is
> data-dependent, and the with-gnomAD set adds ~500 further variants that can shift correlations, so
> the cohort must be named rather than left implied. The resulting feature list (5 primary, 8
> secondary) is then applied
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

#### Resolution of the three TBDs *(recorded after Stage 2; the table above is unchanged)*

The table above is the pre-registration and stays exactly as declared — three groups named a
class of representative rather than a column, to be resolved once the correlation and VIF
filters had run. This records what they resolved to. It is deliberately kept separate from the
declaration rather than filled into it, because a pre-registration that gets edited to match
what was found is no longer a pre-registration.

Selection is mechanical: each group has an ordered preference list fixed in advance
(`PREFERENCE` in `abca4_core.py`), and the representative is the **first member still standing**
after the |r| ≥ 0.99 and VIF > 5.0 filters. 131 candidates were eligible; 51 survived.

| # | Mechanism | Resolved to | Why that one |
|---|---|---|---|
| 4 | Packing / burial | `HH:1.50` | first in the preference list and survived both filters |
| 6 | Interaction-network disruption | `d_Hbond` | first in the preference list and survived both filters |
| 8 | DMS-derived substitution propensity | `Demask_matrix` | first in the preference list and survived both filters |

**Group 5 also moved, and it is the one worth noting.** The table declared
`Envision_deltavolume` "or nearest surviving Envision delta". `Envision_deltavolume` passed the
correlation filter but was eliminated at VIF step 23 with **VIF = 5.4**, against a cutoff of
5.0. `Envision_deltaPI`, next in the ordered list, became the representative.

That is a marginal exclusion — 5.4 against 5.0 — and it is worth being explicit that the
primary model contains `Envision_deltaPI` rather than `Envision_deltavolume` because of a
threshold call, not because of anything about the biology. The anticipating clause in the
declaration is what makes this a resolution rather than a deviation, but a reader comparing the
plan's table to the fitted model would otherwise find the substitution unexplained.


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
**StratifiedGroupKFold** (5-fold, grouped by residue position), ROC-AUC reported as mean ± SD. Then refit on **1,000 bootstrap resamples** for the primary models and **500** for robustness runs;
report each coefficient's mean and 95% CI.

Standardisation must happen **inside** each CV fold and each bootstrap resample, via a pipeline —
fitting the scaler on the full data before splitting leaks information across folds.

### 9. gnomAD comparison

Repeat **sections 5–8 only** in both arms. Sections 3–4 are *not* repeated: excluding gnomAD leaves
only ~46 benign variants, on which specificity is not interpretable.

**The feature set is fixed by §6 sized to the smaller arm (5 primary, 8 secondary) and used unchanged in both arms.**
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

1. **It is small.** |β| 0.17–0.29 against `DDmut_score` at 0.572–0.827 — a real but minor effect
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
model**, which therefore tests Axis 4 **asymmetrically**. Counting correctly: **two AM-side features
(`DDmut_score`, `HH:1.50`), two ESM-side (`Consurf_score`, `MTR_score`), and one carrying no valid
prediction** — group 5, whose predicted sign was justified by "severity" and is therefore scored `n/a`.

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
   > delta" rule. A sensitivity model substituting `Envision_deltavolume` was declared here and **has not been run** — see "Declared but not run" below.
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


---

## Post-review corrections, round 2

Three points raised in external review that are recorded here rather than acted on, because
measuring them showed the effect is bounded and small. Each was verified against the data.

### Permutation null collapses mixed-direction positions

`permutation_null()` assigns one label per position via `groupby("position").first()`, so a
position carrying variants in both directions contributes only its first label to the shuffled
null. The observed statistic uses the true row-level labels, so observed and null are not
perfectly exchangeable.

Measured in the primary cohort: **3 of 262 positions (1.1%) are mixed, affecting 6 of 301 rows
(2.0%)**. The two label structures are therefore ~98% identical, and the observed AUC sits 4.5 SD
above the null mean. Respecifying the null to preserve within-position label composition would
change the p-value by far less than the resolution floor. Recorded as a known simplification.

#### Addendum 2026-09-22 — direct test, design committed before running

The entry above records this as a known simplification and argues from the 2% of rows affected
rather than from a re-run. This addendum sets out a direct test instead. It adds to that entry;
it does not replace it.

**Issue, restated.** `permutation_null()` gives each position one label
(`groupby("position")["direction"].first()`). Three positions in the primary cohort (708, 1064,
1675) each carry one variant of each direction, so every shuffled dataset has uniform labels
within a position where the observed data does not. Relabelling with the unshuffled first-labels
gives 65 AM-direction rows, not the observed 64, so observed and null are not exactly exchangeable.

**Options considered.**

- **A. Keep as recorded.** No cost; exchangeability stays approximate.
- **B. Shuffle whole label vectors within position-size strata.** Each position's complete vector
  of variant labels is moved, intact, to another position holding the same number of variants
  (primary cohort: 234 positions × 1 variant, 22 × 2, 2 × 3, 3 × 4, 1 × 5). This preserves the
  exact 64 / 237 split, the mixed compositions and the grouping, and leaves the observed statistic
  unchanged. **It changes the null in two ways, not one:** besides keeping mixed positions mixed,
  it restricts shuffles to positions of the same size, whereas the current null lets a label move
  between positions of any size. The size restriction is what guarantees the class totals are
  preserved exactly. Its cost is that the single five-variant position can never move, so its 5
  rows (of 301) keep their observed labels in every shuffle.
- **C. Drop the three mixed positions** from observed and null alike. Exact exchangeability, but a
  different cohort (298 rows) and so a different observed AUC. Not adopted.

**Adopted: B, as a sensitivity analysis.** It is implemented in
`sensitivity_permutation_strata.py` (exposing `report()`), and does not replace the primary
permutation null or its fingerprint fields. Settings are unchanged from the primary null:
`RANDOM_STATE = 42`, `N_PERM = 200`, `PERM_C = 0.03`, the same outer `StratifiedGroupKFold`
split and the same pipeline. Within a moved vector, labels are assigned to the receiving
position's variants in random order. As a check that the implementation is equivalent, the
script's observed AUC must reproduce the fingerprint's `permutation_observed` (0.839145) within
1e-6.

**Decision rule, fixed before running.**

- If the stratified null gives **p < 0.05** and a **null mean within 0.50 ± 0.02**, the recorded
  simplification is confirmed. The primary permutation result stands, and this analysis is
  reported alongside it.
- If **p ≥ 0.05**, or the null mean falls **outside 0.48–0.52**, the primary permutation null is
  respecified to option B. That means updating the fingerprint and reference and re-running all
  three notebooks, with the superseded values kept beside the new ones.
- Either way, both results are reported.

#### Result 2026-09-22 — the rule as committed calls for respecification; we deviate from it

`sensitivity_permutation_strata.py`, run once after the design above was committed (5ef70d9):

| | Primary null | Stratified null (option B) |
|---|---|---|
| Observed ROC-AUC | 0.839 | 0.839 (reproduces `permutation_observed` within 1e-6, as required) |
| Null mean ± SD | 0.498 ± 0.075 | **0.538 ± 0.067** |
| Null maximum | 0.676 | 0.684 |
| Nulls ≥ observed | 0 of 200 | 0 of 200 |
| p-value | < 0.005 (floor) | < 0.005 (floor) |

**Against the rule as committed:** p < 0.05 holds, but the null mean (0.538) falls outside
0.48–0.52. The rule therefore calls for the primary null to be respecified to option B.
**We are deviating from that rule and keeping the primary null.** The reasons follow.

**Option B is a conditional null, and its expected mean is not 0.5.** Restricting shuffles to
positions of the same size keeps the real association between position size and direction in
every shuffle. In the primary cohort, 20 of 67 rows at multi-variant positions are AM-direction
(29.9%), against 44 of 234 at single-variant positions (18.8%). The design stated that B changes
the null in two ways: mixed positions stay mixed, and shuffles are restricted to same-size
positions. The 0.48–0.52 band was written for a null that ignores position size, so it tests the
first change but not the second. It was the wrong test for B. How much the size restriction
constrains the shuffles, measured by replaying the run's 200 shuffles:

- Position 96, the only five-variant position (5 of 5 AM-direction), is fixed: it keeps its
  labels in 200 of 200 shuffles.
- The size-4 stratum (positions 205 and 230, each 4 of 4 AM-direction; position 1055, 0 of 4) does
  permute, but only among three positions. Positions 205 and 230 both keep their all-AM labels in
  63 of 200 shuffles (expected 1 in 3). In the rest, one of them swaps with 1055.
- The size-3 stratum (positions 1512 and 2070) is 0 of 3 AM-direction at both positions, so
  shuffling it changes nothing.

The size–direction association can affect the null because the features partly track position
size: with the same five features, pipeline and position-grouped cross-validation, they separate
rows at multi-variant positions from rows at single-variant positions with ROC-AUC 0.654 ± 0.148
across folds in nested CV (folds 0.746, 0.474, 0.582, 0.854, 0.615) and 0.658 with C fixed at 0.03
as in the permutation fits — moderately above chance, but estimated from only 28 multi-variant
positions, so this is consistent with the elevated null mean rather than a full account of it.

**Why the deviation is not self-serving:**

- The p-value is at the resolution floor (< 0.005) under both nulls.
- The observed AUC beats all 200 shuffles of the conditional null too, which keeps part of the
  real signal in every shuffle.
- Keeping the primary null changes no conclusion. Adopting B would change `permutation_null_mean`
  but not the permutation verdict.

The primary permutation null, its fingerprint fields and the reference are unchanged, and both
results are reported. A corrected null that handles position size differently (for example,
merging the strata of three or more, with position 96 treated explicitly) is a possible
follow-up. It is not planned work, and it would need its own design committed before running.

### Counting AM-direction positions: 52, not 51

Worth stating because it is easy to get wrong. The primary cohort has **52** positions
containing at least one AM-direction variant, and that is the figure EPV is derived from
(52/5 = 10.4 primary, 52/8 = 6.5 secondary). Counting instead with
`groupby("position")["direction"].first()` gives 51, because one mixed position's AM-direction
variant is not the first row at that position. That collapse belongs to the permutation null
and must not be used to count independent minority units. An external review quoted 52 and was
correct; an initial response quoting 51 was the artefact.

### The permutation p-value is a bound, not a point estimate

With 200 shuffles the smallest attainable p is 1/201 = 0.00498. No shuffle reached the observed
value, so the result sits exactly at that floor. All three notebooks now print
`< 0.0050 (floor of 200 shuffles; none reached the observed value)` rather than `0.0050`, which
had the form of a point estimate. The stored fingerprint value is unchanged.

### The ambiguous-band exclusion is entirely one-directional

Excluding AlphaMissense's ambiguous band removes **311 discordant variants, 100% of them
ESM-direction** — not "mostly", as review suggested. This is a tautology rather than a bias: a
variant scoring below the AM pathogenic threshold that is nevertheless discordant must have been
called pathogenic by ESM1b. Worth stating plainly, because it means the exclusion shrinks the
majority class only, and "ESM-direction" in the primary cohort means specifically *confident*
AM-benign rather than AM-uncertain.


---

## Exploratory findings — post hoc, not pre-registered

> **Reproduce these with `python exploratory_ecd1.py`.** Every number below is regenerated by
> that script from the cached external data in `external/`, whose URLs, access dates and
> SHA-256 checksums are recorded in `external/provenance.json` and verifiable with
> `python fetch_external.py --verify`. They are written out here as well, which means they can
> go stale — this project has had three cases of a hardcoded number drifting from its computed
> source, so check rather than trust.

Both were run after the confirmatory analysis was complete and locked. Neither changes the
model, and neither is a confirmatory claim. They are recorded here because they were measured,
and results that exist should be written down whether or not they are convenient.

### The ConSurf convention, established from the data

`Consurf_score` runs **higher = LESS conserved** in this feature table.

This matters more than a convention note usually would: the pre-registered sign table was
mis-specified once (see the correction above), and that error changed three verdicts. So this
is established from the data rather than inferred from documentation or from the corrected
table, using three independent tests that all agree:

| Test | Result | Implication |
|---|---|---|
| vs ESM1b log-likelihood ratio | ρ = **+0.652** | higher score → less negative LLR → less constrained |
| vs AlphaMissense score | ρ = **−0.712** | higher score → less pathogenic |
| by ClinVar label | pathogenic **−0.603**, benign **+0.121** | pathogenic variants sit at the conserved end |

### AM-direction discordance concentrates in ECD1

Domain boundaries taken from **UniProt P78363 via the REST API** and verified against the
returned features, not from memory or from the literature notes: ECD1 = 43–646 (topological
domain, Extracellular), ECD2 = 1398–1727, NBD1 = 929–1160, NBD2 = 1938–2170, twelve
transmembrane helices, sequence length 2,273.

Primary-cohort positions, classified strictly by those features:

| Region | AM-direction | Total | % AM |
|---|---|---|---|
| **ECD1 (43–646)** | **36** | **73** | **49.3** |
| NBD2 | 3 | 21 | 14.3 |
| transmembrane | 4 | 30 | 13.3 |
| NBD1 | 3 | 33 | 9.1 |
| ECD2 (1398–1727) | 4 | 48 | 8.3 |
| small extracellular loops | 1 | 16 | 6.2 |
| cytoplasmic | 1 | 41 | 2.4 |

**36 of the 52 AM-direction positions (69%) lie in ECD1.** ECD1 runs 49.3% AM-direction
against 8.5% across the rest of the protein — odds ratio 10.5, Fisher exact p = 2.1×10⁻¹².

**It is ECD1 specifically, not topology.** ECD1 and ECD2 are both large lumenal extracellular
domains of the same orientation, and they differ completely: 49.3% against 8.3%, odds ratio
10.7, Fisher p = 1.4×10⁻⁶. "Extracellular" does not explain it and neither does "large domain".

**The five pre-registered features do not explain it.** Adding an ECD1 indicator alongside them
gives a coefficient of +0.709 and improves the log-likelihood from −154.4 to −135.8. The
feature distributions barely differ between ECD1 and the rest: the largest gap is 0.66 SD on
`DDmut_score` and the rest are under 0.4 SD. This is not burial or stability restated.

**A mechanism fits, with one half of it near-tautological.** ECD1 is less conserved than the
rest of the protein (mean `Consurf_score` +0.227 against −0.166). That ESM1b is permissive
there is close to a restatement — ESM1b and ConSurf correlate at ρ = 0.652 and measure
overlapping things. The informative half is that **AlphaMissense does not relax in ECD1**
despite tracking conservation just as tightly overall (ρ = −0.712). Something outside the
conservation signal is holding its scores up in that domain.

**Checked: not an AlphaFold-confidence artefact.** That "something" is either genuine structure
— ECD1 is disulfide-bonded and tightly packed, and a sequence-only model cannot see it — or it
is AlphaFold's *model* of ECD1, which is not the same claim. Per-residue pLDDT separates them.

Taken from AlphaFold DB, `AF-P78363-F1-model_v6.pdb`, full coverage of all 2,273 residues.
ECD1 is modestly less confident than the rest, but stays inside the "confident" band:

| Region | mean pLDDT | median | % below 70 |
|---|---|---|---|
| ECD1 (43–646) | 74.3 | 75.1 | 31.5 |
| ECD2 (1398–1727) | 79.2 | 80.9 | 17.3 |
| NBD1 (929–1160) | 82.1 | 83.6 | 3.9 |
| NBD2 (1938–2170) | 83.4 | 83.9 | 2.6 |

At the cohort positions themselves the gap is 76.1 in ECD1 against 79.5 elsewhere, and pLDDT
alone barely predicts direction at all (ρ = −0.113, p = 0.051). Nested models settle it:

| Specification | log-likelihood |
|---|---|
| 5 features | −154.4 |
| 5 features + pLDDT | −144.8 |
| 5 features + ECD1 | −135.8 |
| 5 features + pLDDT + ECD1 | −129.5 |

**Adding ECD1 on top of pLDDT still gains +15.4 of its original +18.5** — controlling for
structural confidence removes about 17% of the effect and leaves 83%. pLDDT does carry a
little signal in the direction the artefact hypothesis predicts (coefficient −0.312, lower
confidence → more AM-direction), but nowhere near enough to account for ECD1.

The remaining caveat is that pLDDT is a coarse proxy for structural uncertainty and does not
capture everything AlphaFold might be getting wrong about a glycosylated lumenal domain. But
it is the standard check, and the finding passes it.

**Deliberately not added to the model.** Fitting an ECD1 term into the confirmatory
specification after seeing this is exactly what pre-registration exists to prevent. It belongs
in a Discussion as a descriptive finding the model does not account for.


---

## Declared but not run

Two analyses were written into this plan and never executed. Recorded here because a plan
that declares an analysis and stays silent about it is worse than one that never declared it
— a reader has no way to tell the difference between "not needed" and "not done".

Found by asking a language model to cross-check this plan against the notebooks, which is a
use for those tools that the rest of today's experience supports: they are unreliable about
what a document *means* and quite good at noticing that two documents disagree.

### 1. Varying the ESM1b threshold

Pre-registered as sensitivity analysis 4. `ESM_PATHOGENIC` is never reassigned anywhere in
any notebook; the model is only ever fitted at the published −7.5.

This matters more than a missing box-tick, and this plan says why: −7.5 sits **inside
ABCA4's benign tail** (median ESM1b for this protein is −8.829), and the AM:ESM direction
ratio moves from roughly 8:1 at −7.5 to roughly 1:1 at −10. The cohort composition is
therefore strongly threshold-dependent, and whether the confirmed coefficient signs survive
a shift in the cutoff is untested. A referee would ask.

### 2. Substituting `Envision_deltavolume` for `Envision_deltaPI`

The VIF-cutoff disclosure above stated that "a sensitivity model substituting
`Envision_deltavolume` is reported". No such model exists in any notebook;
`Envision_deltavolume` appears only in a column listing. The claim has been corrected to
say the analysis was declared and not run.

The substitution is motivated: `Envision_deltavolume` is the *first* preference for
mechanism group 5, and it was displaced only because it fell at VIF 5.4 against a cutoff of
5.0 — a marginal exclusion. Whether the group-5 coefficient is a property of the mechanism
or of that particular column is currently unknown.

### Design for sensitivity 1, fixed before the analysis was run

Written and committed **before** any model was fitted at any threshold other than −7.5. This
commit is the record; unlike the original pre-registration, it can be checked against git.

**Grid.** The plan declared "varying the ESM1b threshold" without naming values, so the
values are chosen now. They are anchored rather than arbitrary:

| Threshold | Basis |
|---|---|
| −7.0 | flanking |
| **−7.5** | **published** — intersection of the pathogenic and benign ESM1b distributions on Brandes et al.'s cross-gene benchmark |
| −8.0 | flanking |
| **−8.5** | **ABCA4-specific** — the same criterion applied to this protein alone (kernel-density crossing between the two label distributions, computed here) |
| −9.0 | flanking |

The one-point gap between the two anchors is itself a result: it quantifies, by the
threshold's own defining criterion, this plan's claim that −7.5 sits inside ABCA4's benign
tail. The ABCA4 anchor inherits the weakness of the benign class it is built from (~97%
gnomAD, frequency-derived), so it is a reference point, not a better threshold.

**−6.5 is excluded** on power, decided before fitting: it leaves 36 AM-direction positions,
EPV 7.2 against a five-feature budget that requires ~50. **−10 is excluded** because the
minority class inverts — 74% of that cohort is AM-direction — which is a different problem,
not a sensitivity on this one.

**Specification held fixed.** The five features are not re-selected per threshold. Same
reasoning as the gnomAD arm: a coefficient is defined conditional on its companions, so a
re-specified model estimates a different quantity. Whether selection *would* have changed is
disclosed, never used as a trigger. Ambiguous band excluded, gnomAD excluded.

**Bootstrap: 1,000 resamples**, matching the primary analysis. The first version of this
paragraph said only "bootstrap unchanged", which was ambiguous — the project uses 1,000 for
primary results and 500 for sensitivity analyses where many variants are fitted, and either
reading was available. The first run used 500 by that second convention. It was stopped
before producing any output and the design amended to say 1,000 explicitly.

Recorded because the point of committing this design ahead of the result was that it could
be checked against git, and a design vague enough to permit two executions does not achieve
that. The amendment tightens the specification and was made with no result observed.

### A confound that limits what this test can show

Three of the five features correlate substantially with the ESM1b score itself:
`Consurf_score` ρ = +0.652, `DDmut_score` ρ = +0.380, `HH:1.50` ρ = −0.339.

Moving the cutoff therefore does not merely rebalance the classes — it **selects on the very
features whose coefficients are being tested**. The consequence is asymmetric and is recorded
before the result is known:

* **If the signs hold**, the evidence is strong. The direction persisted even though cohort
  composition shifted along those exact axes.
* **If a sign flips**, the result is ambiguous. Fragility and composition shift are not
  separable without a further analysis, and a flip must not be reported as straightforward
  evidence of fragility.

### Decision rule, declared before running

The confirmed findings survive if **`DDmut_score` remains negative** and **`HH:1.50` remains
positive**, each with a bootstrap confidence interval excluding zero, at **all five**
thresholds. Any other outcome is reported as it falls.

### Result — sensitivity 1, ESM1b threshold

Run with `sensitivity_esm_threshold.py`, on the design committed above. **Both confirmed
findings survive at all five thresholds.** The declared rule is met.

| Threshold | `DDmut_score` | `HH:1.50` | n | AM-dir positions | EPV | AUC |
|---|---|---|---|---|---|---|
| −7.0 | **−0.820** [−1.644, −0.162] | **+0.383** [+0.049, +0.909] | 336 | 50 | 10.0 | 0.833 |
| **−7.5** *(published)* | **−0.827** [−1.728, −0.141] | **+0.399** [+0.059, +0.932] | 301 | 52 | 10.4 | 0.833 |
| −8.0 | **−0.775** [−1.449, −0.108] | **+0.495** [+0.071, +1.003] | 277 | 65 | 13.0 | 0.809 |
| **−8.5** *(ABCA4-specific)* | **−0.537** [−1.184, −0.079] | **+0.326** [+0.037, +0.800] | 257 | 83 | 16.6 | 0.760 |
| −9.0 | **−0.510** [−1.159, −0.062] | **+0.312** [+0.039, +0.765] | 247 | 100 | 20.0 | 0.765 |

Every interval excludes zero; every sign matches its prediction. Feature selection would not
have changed at any threshold, so the fixed specification is not concealing a different
choice.

**The confound did not materialise.** The design warned that three features correlate with
the ESM1b score, so moving the cutoff would select on the axes being measured. Measured, the
cohort means shift by at most **0.26 SD** across the whole grid (`Consurf_score`; `DDmut_score`
only 0.17 SD). The composition is close to stable, so this result is cleanly interpretable
rather than ambiguous. The caveat remains recorded because it was declared in advance, but it
did not bite.

**Two things qualify the pass, and both belong in any report of it.**

*The effect attenuates.* `DDmut_score` falls from −0.827 to −0.510, a 38% reduction, with the
interval widening toward zero. The finding holds at −9.0 but holds more weakly.

*Performance declines.* Cross-validated ROC-AUC drops from 0.833 to about 0.76 while EPV
**doubles**, from 10.4 to 20.0. AUC is a ranking measure and does not move mechanically with
class balance, so this is a genuine weakening: the features separate the two directions less
well at tighter cutoffs. The signal is strongest at the published threshold. No inference is
drawn from that coincidence.

**`Consurf_score` is threshold-dependent as well as specification-dependent.** Its interval
excludes zero at −7.0, −8.5 and −9.0, and spans zero at −7.5 and −8.0. It was already the one
coefficient whose status varied by specification; this is a second axis of instability, and it
reinforces the existing decision to treat it as exploratory rather than confirmatory.

**Interpretation.** The confirmatory claim — destabilisation and burial predict the
AlphaMissense direction — is not an artefact of the published cutoff. It survives across a
range spanning the cross-gene threshold and this protein's own distributional analogue. It is
strongest at −7.5 and weaker at tighter cutoffs, and should be reported as holding across the
range rather than as independent of it.

### Design for sensitivity 2, fixed before the analysis was run

Committed before execution, as for sensitivity 1.

**What is being tested, and what is not.** Group 5 had no valid predicted sign — the group
was mis-specified as "severity" when `Envision_deltaPI` is directional, and the plan
deliberately corrected the label rather than the measurement. So this is **not** a test of
group 5's own coefficient, which has no prediction to fail. It is a robustness check on the
*other four*: if swapping one feature moves the confirmed findings, those findings are
properties of a particular specification rather than of the data.

**Specification.** `Envision_deltavolume` replaces `Envision_deltaPI`; the other four
features are unchanged. Primary cohort — ambiguous band excluded, gnomAD excluded.
**N_BOOT: 1,000**, matching the primary and sensitivity 1. Stated as a number, not as
"unchanged".

**Decision rule, declared before running.** The confirmed findings survive the substitution
if `DDmut_score` remains negative and `HH:1.50` remains positive, each with a bootstrap
interval excluding zero. Any movement in the group-5 coefficient itself is reported
descriptively and tests nothing.

**Motivation.** `Envision_deltavolume` is the *first* preference for mechanism group 5 and
was displaced only by falling at VIF 5.4 against a cutoff of 5.0 — a marginal exclusion. If
the four confirmed coefficients are indifferent to which Envision delta occupies the slot,
that marginal call did not determine the result.

### Result — sensitivity 2, group-5 representative substituted

Run with `sensitivity_envision_substitution.py`, on the design committed above. **Both
confirmed findings survive.** The declared rule is met — but the substitution is not benign
and should not be reported as a clean pass.

| Feature | Primary | Substituted | Shift |
|---|---|---|---|
| `DDmut_score` | **−0.827** [−1.728, −0.141] | **−0.499** [−1.266, −0.123] | +0.329 |
| `Consurf_score` | −0.203 [−0.599, +0.037] | −0.153 [−0.530, +0.022] | +0.050 |
| `MTR_score` | +0.181 [−0.058, +0.567] | +0.172 [+0.007, +0.613] | −0.009 |
| `HH:1.50` | **+0.399** [+0.059, +0.932] | **+0.300** [+0.034, +0.950] | −0.099 |
| *group-5 slot* | `Envision_deltaPI` **+0.493** [+0.053, +1.098] | `Envision_deltavolume` **−0.013** [−0.215, +0.246] | — |
| ROC-AUC | 0.833 ± 0.025 | 0.785 ± 0.033 | −0.048 |

**The two Envision columns are not interchangeable.** They correlate at only +0.292, and they
behave completely differently: `deltaPI` carries signal with an interval excluding zero,
`deltavolume` is null. The group-5 slot is therefore not measuring "physicochemical change"
in any way robust to which column occupies it.

**`DDmut_score` attenuates 40%** and discrimination falls by 0.048 AUC. Both confirmed signs
hold with intervals excluding zero, so the rule is met, but the substituted model is
materially worse and the headline coefficient much weaker within it.

**The marginal VIF call did matter, and this quantifies how much.** The VIF disclosure above
records that at a cutoff of 10.0 the group-5 representative becomes `Envision_deltavolume`.
That model is now characterised: a null feature in the slot, a 40% weaker `DDmut_score`, and
worse discrimination. The pre-specified 5.0 cutoff did not merely select a different column —
it selected the one carrying information, by a margin of 5.4 against 5.0.

That was not foreseeable when the cutoff was fixed, which is precisely why it was fixed in
advance. But the dependency is real, and the honest statement is that the primary
specification is **better than** the VIF-10 alternative rather than **equivalent to** it.

**A boundary case, flagged so it is not misread.** `MTR_score`'s interval excludes zero under
the substitution having spanned it in the primary, on a point estimate that moved from +0.181
to +0.172. That is a confidence interval shifting on noise, not a feature becoming
significant. `MTR_score` remains inconclusive.

### Status

Both pre-registered sensitivity analyses that had been declared and not run are now complete.
Sensitivity 1: confirmed findings survive across five ESM1b thresholds, with attenuation.
Sensitivity 2: confirmed findings survive the group-5 substitution, with attenuation and a
materially worse model. This section is not to be deleted.


---

## Cohort redefinition — 2026-09-24, design committed before running

The dataset definition was changed on supervisor instruction. This section records the change,
the counts it produces and the design of two new sensitivity analyses. It was committed **before**
any model was fitted to the redefined cohort. The only computations run beforehand were cohort and
position counts (including the per-threshold table below) and the outcome-blind feature selection.
No model was fitted.

Every result recorded above this section was computed on the superseded cohort (primary n = 301,
52 AM-direction positions). Those sections are kept unchanged as the record of what was found at
the time. New results are recorded below, dated, and are not written over the old ones.

### The instruction

From the supervisor, 2026-09-24:

1. **Cornelis et al., 2022 is included.** *"These are expert curated and they are the
   classifications we trust the most."* This reverses the supervisor-specified exclusion recorded
   under "Fixed settings" above, and the rationale given there (secondary reinterpretation under a
   different standard) no longer governs the analysis.
2. **VUS are excluded from the entire analysis**, not only from the labelled comparison. *"VUS
   isn't a reliable label. Which variant the tool calls pathogenic and benign only matters when we
   have a frame of reference for the classification of these variants."*
3. **COSMIC stays excluded**, for the reason given under "Fixed settings".

Decided by the student, 2026-09-24:

4. **gnomAD variants stay out of the primary cohort.** Including them would raise events per
   variable from 5.6 to 13.0, but AlphaMissense is tuned on population frequency: in the
   redefined analysis cohort it calls 18.8% of gnomAD variants pathogenic against 59.7% of the
   rest. gnomAD membership also correlates with the modelled properties, so the extra events
   would bring a non-biological path into the estimand. The with-gnomAD arm remains a robustness
   check only, as specified in §9.
5. **The five-feature budget is kept** although EPV falls to 5.6. Cutting to three features would
   meet the EPV rule, but under the §6 priority order it would drop group 4, and with it
   `HH:1.50`, one of the two findings confirmed on the superseded cohort. Dropping a feature
   because of what it showed would be post hoc. The EPV shortfall is stated as a limitation, and
   two sensitivities that reduce small-sample distortion without dropping features are
   pre-committed below.

### Implementation

- `EXCLUDED_SOURCES = ["COSMIC"]`. The literal `Source` string `"Cornelis et al., 2022"` is no
  longer matched; the paper remains Cornelis et al. **2023**.
- New constant `EXCLUDED_SIGNIFICANCE = ["VUS"]`, applied in `build_cohorts` after the source
  exclusion, so every cohort (`merged`, `labelled`, `discordant`, `with_gnomad`, `selection`)
  excludes VUS. It matches the literal `Significance` string, like `EXCLUDED_SOURCES`.
- The cohort flow gains one recorded step, `after_source_exclusion`, before `analysis_cohort`.
- The sign-corrected predictions (§6, corrected 2026-09-17) move into `abca4_core` as
  `PREDICTED_SIGN`, with a `verdicts()` helper, so the verdicts and the findings under test are
  computed rather than transcribed.
- New constants for the sensitivities below: `C_GRID_SHRINK`, `FIRTH_TOL = 1e-8` and
  `FIRTH_MAX_ITER = 100`.
- Every constant named here, `PREDICTED_SIGN` included, enters the Declared parameters block in the
  same commit as the code that introduces or changes it, so the gate never sees them disagree.

### Counts under the new definition — verified 2026-09-24

Computed from `build_cohorts` with the new rules, not estimated.

| Step | n |
|---|---|
| Annotated | 3,915 |
| Scored by both tools | 3,911 |
| After excluding COSMIC (455) | 3,456 |
| **After excluding VUS (812) = analysis cohort** | **2,644** |
| Labelled cohort | 2,644 (1,803 benign, 841 pathogenic) |
| Discordant | 739 (657 ESM-direction, 82 AM-direction) |
| AlphaMissense ambiguous band (all ESM-direction) | 262 |
| With-gnomAD arm | 477 (82 AM-direction, 65 AM-direction positions) |
| **Primary cohort** | **131 (40 AM-direction, 91 ESM-direction)** |
| Primary unique positions | 110 |
| **Primary AM-direction positions** | **28** |

Primary composition: **126 pathogenic, 5 benign**. By source: ClinVar 93, LOVD 37, Cornelis 1.
Of the 51 Cornelis variants, all are dual-scored and enter the labelled cohort; 10 are discordant,
9 of those fall in the ambiguous band, and 1 reaches the primary cohort. No Cornelis variant
duplicates a variant key from another source. As a consistency check, the superseded primary
cohort of 301 held 130 non-VUS variants; adding the one Cornelis variant gives 131.

**Events per variable.** 28 AM-direction positions over 5 features gives **EPV 5.6**, down from
10.4. The eight-feature exploratory tier falls to EPV 3.5.

**Outcome-blind selection is unchanged.** Run on the new primary cohort, `select_features` returns
the same five representatives, in the same order: `DDmut_score`, `Consurf_score`, `MTR_score`,
`HH:1.50`, `Envision_deltaPI`. Selection does not use the outcome, so running it before this
commit does not compromise the design.

### What the redefinition changes in interpretation

Post-review correction 5 described the superseded cohort as "predominantly modelling disagreement
among variants nobody has classified" (56.8% VUS). That description no longer applies: the primary
cohort is now **96% labelled pathogenic**. The response variable is unchanged — direction of
disagreement, not pathogenicity — but in this cohort an ESM-direction variant is almost always a
labelled-pathogenic variant that AlphaMissense calls benign, and an AM-direction variant one that
ESM1b calls benign. The results must be read with that in mind, and the existing circularity
diagnostic applies with more force, since the labels now define the cohort as well as the
comparison.

### Analyses re-run on the redefined cohort, unchanged

Everything below is re-run with its committed specification. None of it is re-designed in light of
the new counts.

- **Primary and secondary models** (§7–§9), fingerprint regenerated with `--update --full`. The
  verdict rule is unchanged: a feature is **confirmed** if its 1,000-resample position-level
  bootstrap interval excludes zero in the pre-registered, sign-corrected direction (`DDmut_score`
  −, `Consurf_score` +, `MTR_score` +, `HH:1.50` +; `Envision_deltaPI` has no prediction).
- **Sensitivity 1, ESM1b threshold.** Grid −7.0, −7.5, −8.0, −8.5, −9.0 and N_BOOT 1,000,
  unchanged. For the record, the redefined cohort at each threshold, computed before running:

  | Threshold | n | AM-dir | AM-dir positions | EPV (AM-dir positions ÷ 5) |
  |---|---|---|---|---|
  | −7.0 | 143 | 38 | 27 | 5.4 |
  | **−7.5** | **131** | **40** | **28** | **5.6** |
  | −8.0 | 128 | 47 | 35 | 7.0 |
  | −8.5 | 133 | 63 | 49 | 9.8 |
  | −9.0 | 139 | 79 | 61 | 12.2 |

  EPV is given as the script reports it, from AM-direction positions. At −9.0 AM-direction becomes
  the larger class, and the minority is ESM-direction (60 rows at 54 positions, EPV 10.8 on that
  count); this is reported, not acted on. −6.5 remains excluded (now 21 AM-direction positions,
  EPV 4.2).
- **Sensitivity 2, `Envision_deltavolume` substituted.** Unchanged.
- **Stratified permutation null.** Re-run as designed. In the redefined primary cohort **no position
  carries both directions**, so the mixed-position concern that motivated it does not arise; the
  size restriction remains (98 × 1, 8 × 2, 3 × 4, 1 × 5 variants per position; the five-variant
  position is again fixed). The 0.48–0.52 band is still the wrong test for a conditional null, for
  the reason recorded on 2026-09-22; the result is reported beside the primary null as before.
- **Circularity diagnostic.** Unchanged in specification. It runs on every dual-scored variant in
  the analysis cohort, which now excludes VUS: 2,644 variants at 1,587 positions (previously 3,405
  at 1,808).
- **Exploratory ECD1 analysis.** Re-run and reported as exploratory, as before.

**For every sensitivity, the findings under test are those the redefined primary confirms**, not
the two confirmed on the superseded cohort. A sensitivity cannot promote a feature: if a feature
not confirmed in the primary has an interval excluding zero under a sensitivity, that is reported
descriptively and confirms nothing. If the primary confirms no feature, every sensitivity is still
run and reported descriptively.

### New sensitivity 3 — stronger shrinkage (restricted `C` grid)

**Why.** At EPV 5.6, resamples in which the inner search picks weak shrinkage can inflate
coefficients and widen their spread. Restricting the grid to strong shrinkage asks whether the
confirmed signs depend on those resamples.

**Specification.** Identical to the primary — same cohort, five features, pipeline,
`class_weight="balanced"`, nested CV, 1,000 position-level bootstrap resamples with `C`
re-selected inside each, drawn with the primary's seed and so the same resamples — except that `C`
is chosen from **`C_GRID_SHRINK = [0.001, 0.003, 0.01, 0.03]`** instead of `C_GRID_EXTENDED`.
The upper bound, 0.03, is the value the primary selected on the superseded cohort and the value
`PERM_C` fixes; no resample can therefore choose weaker shrinkage than the analysis has previously
relied on. 0.001 extends the grid one step below `C_GRID_EXTENDED`'s floor. Chosen before any fit
to the redefined cohort.

### New sensitivity 4 — Firth penalised logistic regression

**Why.** Firth's penalty (Jeffreys prior) removes the first-order small-sample bias of maximum
likelihood coefficients and gives finite estimates under separation (Firth 1993; Heinze & Schemper
2002). It is the standard alternative to relying on an EPV rule, whose support in simulation is
weak (van Smeden et al. 2016). It needs no tuning parameter, so it also removes `C` selection as a
source of variation.

**Specification.**
- Same cohort and five features; features standardised inside each fit, as in the primary.
- **Unweighted.** Firth's correction is itself the small-sample remedy, and class weighting would
  alter the penalty term. Imbalance biases Firth's predicted probabilities towards one half, but
  not its coefficients (Puhr et al. 2017), and the coefficients are what is tested. The AUC is
  rank-based and unaffected by the intercept.
- Fitted by Newton–Raphson on Firth's modified score, implemented in `abca4_core`
  (`FIRTH_TOL = 1e-8`, at most `FIRTH_MAX_ITER = 100` iterations; no new dependency). Before use
  it is checked on synthetic data only: the modified score is zero at the solution; it agrees
  with a direct numerical maximisation of the penalised log-likelihood by `scipy.optimize`; on a
  large sample without separation it agrees with unpenalised `statsmodels` `Logit`; on a perfectly
  separated sample it returns finite estimates.
- Inference: **1,000 position-level bootstrap resamples**, `RANDOM_STATE = 42`, mean and 95%
  percentile interval per coefficient. The seed is shared, so the primary, sensitivity 3 and
  sensitivity 4 are fitted to the same 1,000 resamples, and differences between them come from the
  estimator rather than the draws. Single-class resamples are skipped, and non-converged fits
  discarded, as in the primary bootstrap; the number discarded is reported. Profile penalised-
  likelihood intervals are not used, because they treat variants as independent and residue
  positions are the independent unit here.
- Cross-validated ROC-AUC on the primary's outer `StratifiedGroupKFold` split, reported
  descriptively.

### Decision rule for sensitivities 3 and 4, declared before running

For each feature the redefined primary confirms:

- **Survives** if the sign holds and the bootstrap interval excludes zero under **both**
  sensitivities.
- **Attenuated** if the sign holds but the interval spans zero under either.
- **Reversed** if the point estimate changes sign under either.

The outcome is reported as it falls, feature by feature. Neither sensitivity replaces the primary
or changes the fingerprint.

**Where they run.** A new standalone script, `sensitivity_small_sample.py`, exposing `report()`
like the other sensitivities, run live in the publication edition as §6.9, after sensitivities 1
and 2 in §6.7–6.8. The exploratory ECD1 section moves from §6.9 to §6.10.

### Limitation to state in the write-up

The primary model is fitted at EPV 5.6, below the EPV 10 this plan cited before the counts were
known (decision 2, 2026-09-17). The budget was kept rather than cut because cutting it would drop
a mechanism group whose feature produced a confirmed finding on the superseded cohort. Intervals
will be wider than on the superseded cohort — 28 events instead of 52 — and a finding confirmed
there may not be confirmed here. That would be the smaller cohort reporting its uncertainty
honestly, and is to be reported as such.

Citations (checked 2026-09-24: Heinze & Schemper, Puhr et al. and van Smeden et al. against PubMed;
Firth, which PubMed does not index, against Crossref):
- Firth D (1993) *Bias reduction of maximum likelihood estimates.* Biometrika 80:27–38.
  doi:10.1093/biomet/80.1.27
- Heinze G & Schemper M (2002) *A solution to the problem of separation in logistic regression.*
  Stat Med 21:2409–2419. doi:10.1002/sim.1047
- Puhr R, Heinze G, Nold M, Lusa L & Geroldinger A (2017) *Firth's logistic regression with rare
  events: accurate effect estimates and predictions?* Stat Med 36:2302–2317. doi:10.1002/sim.7273
- van Smeden M et al. (2016) *No rationale for 1 variable per 10 events criterion for binary
  logistic regression analysis.* BMC Med Res Methodol 16:163. doi:10.1186/s12874-016-0267-3

### Order of work

1. This section, committed on its own.
2. Infrastructure that leaves every current result unchanged: the Firth estimator, the restricted
   grid, `PREDICTED_SIGN` and `verdicts()`, `sensitivity_small_sample.py`, and sensitivity scripts
   that take the findings under test from the primary. Verified by the gate against the existing
   reference before committing.
3. The cohort switch: constants, `build_cohorts`, Declared parameters, regenerated fingerprint and
   figure descriptions, committed together. This is the first fit to the redefined cohort.
4. All three notebooks regenerated and executed sequentially; the dependent prose (README,
   CLAUDE.md, sensitivity scripts, deck) updated from the executed output.
5. Results recorded below, dated, and judged against the rules above.

### Addendum 2026-09-24 — the secondary tier's group-6 representative changed

Committed before any secondary-tier model was fitted to the redefined cohort.

The entry above says outcome-blind selection returns the same five representatives. That holds
for the primary tier. In the secondary tier, group 6 changes: on the redefined cohort `d_Hbond`
is eliminated at the VIF stage, at VIF 5.09 against the 5.0 cutoff (it survived on the superseded
cohort). The representative is therefore `d_Hydrophobic`, the next member of the pre-declared
preference list (`d_Hbond`, `d_Hydrophobic`, `d_VDW`, `d_Ionic`). The secondary tier is
`DDmut_score`, `Consurf_score`, `MTR_score`, `HH:1.50`, `Envision_deltaPI`, `d_Hydrophobic`,
`IUPRED_score`, `Demask_matrix`, and 46 features survive the filters, against 51 before. The
rule is applied as written. The cutoff is not moved to keep `d_Hbond`, just as it was not moved
to keep `Envision_deltavolume`.

**Expected sign.** Group 6 predicts that interaction disruption favours the AlphaMissense
direction. The notebooks score `d_Hbond` with an expected coefficient of −1, reading the `d_*`
columns as the change in the number of contacts, so that a loss is negative. `d_Hydrophobic` is
the same kind of Arpeggio change column and is scored the same way: expected −1, "interaction
disruption → AM-direction". The secondary tier remains hypothesis-generating only.

### Result 2026-09-25 — the redefined cohort

Run after the design (096f6be) and its addendum (0eb08ef) were committed. The cohort switch and
regenerated fingerprint are fc9ac50, and the executed notebooks 0548746; the numbers below are
taken from those, and every rule applied is the one committed above.

**Primary model** (5 features, 131 variants, 28 AM-direction positions, EPV 5.6). Cross-validated
ROC-AUC 0.821 ± 0.075 (superseded cohort: 0.833 ± 0.025). Permutation null 0.493 ± 0.101,
maximum 0.726; no shuffle reached the observed 0.821, so p < 0.005, the resolution floor.

| Feature | Predicted | Bootstrap mean [95% CI] | Verdict | Superseded cohort |
|---|---|---|---|---|
| `DDmut_score` | − | −1.021 [−2.197, −0.079] | **CONFIRMED** | confirmed |
| `HH:1.50` | + | +0.353 [−0.056, +1.151] | not confirmed | confirmed |
| `Consurf_score` | + | −0.165 [−0.696, +0.179] | not confirmed | not confirmed |
| `MTR_score` | + | +0.048 [−0.412, +0.526] | not confirmed | not confirmed |
| `Envision_deltaPI` | none | +0.200 [−0.145, +0.849] | no prediction | interval excluded zero |

One of the two findings confirmed on the superseded cohort holds. Burial keeps its predicted sign
(sign stability 0.913) but its interval now reaches zero, so by the rule it is not confirmed. This
is the outcome anticipated when the budget was kept at EPV 5.6, and it is reported as it fell.

**Sensitivities — the rule for each, as committed, applied to the one confirmed finding.**

| Analysis | `DDmut_score` | Rule |
|---|---|---|
| 1. ESM1b threshold, −7.0 to −9.0 | holds at 5 of 5 thresholds (means −0.886 to −1.054) | **survives** |
| 2. `Envision_deltavolume` substituted | −1.032 [−2.181, −0.077] | **survives** |
| 3. Restricted `C` grid (0.001–0.03) | −0.401 [−0.692, −0.028] | **survives** (both 3 and 4) |
| 4. Firth, unweighted | −1.490 [−2.324, −0.774] | |

- *Sensitivity 1.* ROC-AUC peaks at the published threshold (0.821) and is 0.746 to 0.791 at the
  others. The cohort moves at most 0.21 SD along any feature across the grid. Burial's interval
  excludes zero at −8.0 and −9.0; the primary did not confirm it, so that is descriptive only. At
  −9.0 the outcome-blind selection would have chosen a different feature set (disclosure only;
  the design fixes the published cohort's set).
- *Sensitivity 2.* The other shared coefficients move by 0.054 or less and ROC-AUC is 0.818
  against 0.821. Neither group-5 column's interval excludes zero. Unlike on the superseded
  cohort, the substitution is close to benign.
- *Sensitivities 3 and 4.* ROC-AUC 0.821 ± 0.080 under the restricted grid and 0.811 ± 0.084 under
  Firth. All 1,000 resamples were used in each. No feature the primary did not confirm has an
  interval excluding zero under either, so there is nothing to report descriptively.

**Stratified permutation null** (option B, re-run as designed). Null mean 0.540 ± 0.108, maximum
0.762; no shuffle reached the observed 0.821, so p < 0.005. The mean is again outside 0.48–0.52.
As recorded on 2026-09-22 and carried forward above, that band is the wrong test for a null that
conditions on position size, and the primary null is retained. No position carries both
directions on this cohort, so the elevated mean reflects the size restriction alone (position 96,
five variants, is fixed in every shuffle).

**Secondary tier** (8 features, EPV 3.5; exploratory). ROC-AUC 0.764 ± 0.062. Only `DDmut_score`
has an interval excluding zero (−0.863 [−2.298, −0.073]). `d_Hydrophobic`, scored per the
addendum, is +0.104 [−0.431, +0.631] and not confirmed; `Demask_matrix` is −0.180
[−0.927, +0.419] and not confirmed.

**With gnomAD** (robustness arm, §9; 477 variants, 65 AM-direction positions). ROC-AUC
0.820 ± 0.054, and no coefficient changes sign between the arms. In this arm burial's interval
excludes zero (+0.418 [+0.067, +0.940]), `Consurf_score`'s excludes zero against its
prediction (−0.348 [−0.795, −0.077]), and `Envision_deltaPI`'s, which carries no prediction,
excludes zero too. The arm is a robustness check only, by decision 4, so none of this changes a
verdict.

**Circularity** (2,644 variants at 1,587 positions). `DDmut_score` asymmetry 0.088
[0.054, 0.123] and burial 0.027 [0.006, 0.050] both exclude zero; the structural pair explains
AlphaMissense's scores 0.099 [0.068, 0.134] better than ESM1b's. `Consurf_score` explains 35% of
both tools' variance with asymmetry −0.001 [−0.029, +0.030]; `MTR_score` explains 0.2% and 0.1%.
The exact correspondence reported on the superseded cohort — confirmed if and only if
asymmetric — no longer holds: burial is asymmetric but not confirmed.

**Exploratory ECD1** (post hoc, not fitted into any model). 23 of the 28 AM-direction positions
(82%) lie in ECD1: 23 of 38 ECD1 positions (60.5%) against 5 of 72 elsewhere (6.9%), odds ratio
20.5, Fisher p = 2.1 × 10⁻⁹. ECD2 has 2 of 17 (11.8%; ECD1 against ECD2, odds ratio 11.5,
p = 0.001). An ECD1 term improves the log-likelihood by 7.9 alone and by 5.8 on top of pLDDT.

**Descriptive** (§3–4, the 2,644 labelled variants). ESM1b: recall 0.813, specificity 0.581,
MCC 0.368. AlphaMissense: recall 0.639, specificity 0.818, MCC 0.453. 1,743 of the 1,803 benign
labels (97%) remain gnomAD-derived.

**Disclosures, recorded and not acted on.**

1. *`C` at the floor of the grid.* On the whole cohort the grid search chooses `C` = 0.003, the
   lowest value in `C_GRID_EXTENDED`, for both tiers, though cross-validated ROC-AUC is nearly
   flat across the grid (0.812 to 0.824 for the primary); on the original grid the primary would
   choose 0.3. The whole-cohort point estimates are therefore heavily shrunk (`DDmut_score`
   −0.100 against a bootstrap mean of −1.021). Every verdict rests on the bootstrap, which
   re-selects `C` in each resample, as specified.
2. *The VIF cutoff matters more on this cohort.* Re-run outcome-blind: at a cutoff of 10, or with
   none, six of the eight representatives are unchanged (group 5 becomes
   `Envision_deltavolume`, group 6 `d_Hbond`); at 2.5, five are unchanged and group 1 is
   eliminated, so `DDmut_score` itself would leave the model. The cutoff stands at 5.0, as fixed
   before any model was fitted.
3. *`Envision_deltaPI` changes sign* between the whole-cohort fits and the bootstraps. It carries
   no prediction, and all its intervals span zero.

---

## AlphaMissense source changed — 2026-09-28, design committed before running

### The instruction

From the supervisor, 2026-09-28: take AlphaMissense scores from DeepMind's proteome-wide release,
`AlphaMissense_aa_substitutions.tsv`, instead of the per-protein web search export
`AlphaMissense-Search-P78363.tsv` used since the first commit.

### What differs between the two files, checked before the switch

Only counting was run. No model was fitted.

- **Scores.** The proteome file has 43,187 rows for P78363 and the search export has 43,168. All
  43,168 substitutions in the search export are in the proteome file, with identical scores (largest
  absolute difference 0.0). The classes agree once the spelling is mapped: the proteome file writes
  `benign` and `pathogenic` where the export wrote `likely_benign` and `likely_pathogenic`.
- **Coverage.** The proteome file also scores the 19 start-codon substitutions, M1A to M1Y. The
  search export starts at residue 2, which is why 4 annotated variants were dropped at the first
  step for having no AlphaMissense score.
- **The 4 variants.** All are ClinVar Pathogenic.

  | Variant | AlphaMissense | ESM1b | Calls |
  |---|---|---|---|
  | M1V | 0.1663 | −7.465 | both benign |
  | M1L | 0.2389 | −7.455 | both benign |
  | M1T | 0.4182 | −7.992 | ESM1b-only, inside the ambiguous band |
  | M1I | 0.6197 | −9.479 | both pathogenic |

### Counts under the new source

| Step | Before | After |
|---|---|---|
| Annotated | 3,915 | 3,915 |
| Scored by both tools | 3,911 | 3,915 |
| After COSMIC exclusion | 3,456 | 3,460 |
| After VUS exclusion (labelled) | 2,644 (841 P / 1,803 B) | 2,648 (845 P / 1,803 B) |
| Discordant | 739 (657 ESM / 82 AM) | 740 (658 ESM / 82 AM) |
| Ambiguous band excluded | 262 | 263 |
| With gnomAD | 477 | 477, same variants |
| Primary | 131 | 131, same variants |

### What this changes, and what it must not

Expected to change:
- the five counts above (`dual_scored`, `after_source_exclusion`, `analysis_cohort`, `discordant`,
  `ambiguous_band`);
- every quantity computed on the 2,648, including the labelled-set metrics and the 2×2 grid
  (784 / 1,124 / 658 / 82);
- the circularity diagnostic, which runs on `merged`; that set equals the labelled set and gains
  position 1, so every bootstrap draw changes and all its fields may move;
- the ECD1 correlations with ConSurf, which also run on `merged`;
- sensitivity 1 at an ESM1b cutoff of −7.0, where M1L and M1V become ESM1b-only outside the band
  (primary 143 → 145, with gnomAD 531 → 533);
- the printed statements that AlphaMissense does not score position 1.

Must not change: the `selection` and `with_gnomad` cohort frames at ESM1b cutoffs of −7.5, −8.0,
−8.5 and −9.0, and so every result computed from them. That covers nested CV, the bootstrap, the
permutation null, the with-gnomAD comparison, the secondary tier, sensitivities 2 to 4, the ECD1
region counts, the selected features and `n_after_vif` (46).

**Decision rule.** Three checks are run before the new reference is written:
1. The cohort frames above are compared for exact equality under the old and new sources.
2. At −7.0 the only difference must be M1L and M1V.
3. A full fingerprint compared against the current reference must differ only in the listed
   counts and the circularity fields. Any change of an excludes-zero flag is reported.

Anything else stops the switch and is reported first.

### Start-codon variants

M1 substitutions remove the start codon. Their effect is loss of initiation rather than an amino
acid change in the mature protein, and some analyses leave them out of missense sets for that
reason. They are included here on the supervisor's instruction. Under the current definition none
reaches the model: M1T, the only discordant one, sits in the ambiguous band. If the band is later
retained, M1T enters the primary cohort.

### Implementation

- A new script, `extract_alphamissense.py`, streams the proteome file. It keeps rows whose first
  column is exactly `P78363`, and writes them with DeepMind's licence header (CC BY-NC-SA 4.0) to
  the tracked file `AlphaMissense_aa_substitutions_P78363.tsv`. The 6.3 GB source is not
  committed.
- `load_inputs` and `build_cohorts` read the new file and keep only the variant key
  (`protein_variant`) and the score (`am_pathogenicity`), so no new column can reach feature
  selection. The teaching editions' inline loading changes the same way.
- `AlphaMissense-Search-P78363.tsv` is deleted from the repository to avoid confusion. It remains
  in git history (first committed in `c70e38f`), so the comparison above can be repeated.
- No constant changes, so the Declared parameters block is unchanged.

### Provenance

| | |
|---|---|
| File | `AlphaMissense_aa_substitutions.tsv`, uncompressed, from "Predictions for AlphaMissense", Zenodo record 8208688, v1, 19 Sep 2023 (doi:10.5281/zenodo.8208688; checked 2026-09-28) |
| Size | 6,278,235,353 bytes |
| SHA-256 | `e6b9ae6eaa8aac14085649ffe98a50bfabde025e3c691109a528cc3d2945c6fe` |
| Header | "Copyright 2023 DeepMind Technologies Limited", CC BY-NC-SA 4.0 |
| Local copy dated | 2026-09-16 |
| Tracked extract SHA-256 | `5b8b3c2d02037713d387d82a0e7af002ee6414f199bd7eebc059161f4eeab8de` (`AlphaMissense_aa_substitutions_P78363.tsv`, 43,187 rows, committed in `f957f43`) |

Zenodo publishes checksums for the compressed `.gz` file only (MD5
`b9ccb339e0de6cb0a8d1973ad2026576`), so the SHA-256 above cannot be matched against Zenodo directly.
The `.gz` was not kept after unpacking, and re-compressing does not reproduce the original bytes.

---

## Supervisor revisions — 2026-09-28, design committed before running

### The instruction

After seeing the 27 September deck, the supervisor asked for five changes to the analysis:
- AlphaMissense as a strict binary call at 0.564, with variants it classes as ambiguous kept and
  assigned to one side of the cutoff, not excluded;
- performance metrics beyond ROC-AUC;
- a SHAP analysis showing each feature's importance and direction;
- correlations of predicted stability and graph-based burial signatures with AlphaMissense scores;
- the exploratory ECD1 finding added as a feature, with the model retrained.

The slide-by-slide changes are presentation only and are not recorded here.

### What was computed before this entry

- Cohort counts and outcome-blind feature selection on the new cohort.
- During review, some outcome-dependent numbers were also seen. They do not enter the design:
  - direction by region on the new cohort (ECD1 holds 23 of 52 positions with an AlphaMissense-only
    variant, against 5 of 138 elsewhere);
  - point values of the requested correlations on the 2,648-variant analysis cohort.
- No model was fitted to the new cohort. The only fits were on synthetic data, used to check how
  the 0.5 threshold behaves under balanced class weights.

### The cohort

At a strict cutoff, a variant scoring below 0.564 is AlphaMissense non-pathogenic. The ambiguous
band (0.34 to 0.564) therefore stops being an exclusion. All 263 band variants are ESM1b-only, so
they join the ESM-direction class. This is also the pre-registered sensitivity "including the
ambiguous band", which was declared and never run.

| | Band excluded (as presented 27 Sept) | Band retained |
|---|---|---|
| Primary (gnomAD excluded) | 131: 40 AM / 91 ESM, 110 positions | **237: 40 AM / 197 ESM, 190 positions** |
| AM-direction positions, EPV at 5 features | 28, 5.6 | 28, 5.6 |
| Labels | 126 P / 5 B | 228 P / 9 B |
| Positions holding both directions | 0 | 2 (positions 60 and 1100) |
| With-gnomAD arm | 477 | 740, band retained there too, 7 mixed positions |

- **Which cohort governs the verdicts.** The band-retained primary of 237 now governs them. The
  verdict rule is unchanged: a feature is confirmed when its bootstrap interval excludes zero on
  the side `PREDICTED_SIGN` gives. This cohort is changed after results on the old one were
  presented, which is recorded here as a limitation. It is changed on the supervisor's instruction,
  not because of any result.
- **The comparison cohort.** The band-excluded cohorts (131 and 477) are kept as a pre-declared
  comparison, frozen at their values after the AlphaMissense switch. The 131 is a subset of the
  237 with the same 28 AlphaMissense-only positions. The comparison therefore shows what the 106
  added ESM-direction variants change, and it is not an independent check. L1145H (score 0.3400,
  classed benign by AlphaMissense) stays in the band there under the numeric rule, so the old
  numbers reproduce exactly.
- **Features.** The same five primary features are selected. In the secondary tier, `d_Hbond`
  survives VIF on the new cohort and returns as the group-6 representative, with expected sign −1.
  50 features survive VIF, against 46 before.
- **M1T**, a start-codon variant (see "AlphaMissense source changed"), enters the primary.
- **Expectation, stated before fitting.** The added variants all sit below the AlphaMissense
  cutoff, 10 of them within 0.02 of it. The structural features track the AlphaMissense score, so
  a lower ROC-AUC and weaker structural coefficients are expected. A change of verdict is reported
  as it falls.

### Positions holding both directions

The permutation null shuffles one label per position. A position is labelled AlphaMissense-only
if any of its variants is. This matches how events per variable are counted (28 positions). It
labels 42 rows AlphaMissense-only in the null against the 40 observed; this is disclosed. The
stratified null is rerun as a sensitivity. The change is made in the core and in both teaching
editions' copies together. It has no effect on the band-excluded cohort, which has no mixed
positions.

### Held-out performance beyond ROC-AUC

- **Threshold.** A variant is called AlphaMissense-only when its held-out probability is 0.5 or
  more. Under balanced class weights this is the sign of the class-balanced log-odds, not a
  calibrated probability. Declared as `HELDOUT_THRESHOLD = 0.5`.
- **Threshold metrics.** Confusion counts (TP, FP, TN, FN) are pooled over the five outer test
  folds. Balanced accuracy, sensitivity, specificity, precision, F1 and MCC are computed from the
  pooled counts.
- **Ranking metrics.** ROC-AUC and average precision (PR-AUC) are reported as the mean ± SD over
  folds, the same basis as the existing ROC-AUC, because the fold models use different `C`.
- **Baselines.** Prevalence (40 / 237 = 0.169) for PR-AUC, 0.5 for balanced accuracy and 0 for
  MCC.
- **Intervals.** 95% intervals come from 1,000 position-level resamples of the out-of-fold
  predictions, seed 42, without refitting. They cover test-set sampling only.
- **Scope and fixes.** No Brier score is reported. Precision, F1 and PR-AUC depend on prevalence,
  so they are not compared with the band-excluded cohort. `binary_metrics` is fixed to require
  boolean input first.

### SHAP

- Computed from the five outer-fold models on their own test rows, in log-odds, against the
  training fold as background. Never from the whole-cohort model, whose `C` sits at the grid
  floor.
- For this model a SHAP value equals the coefficient times the standardised feature value. It is
  computed that way and checked once against `shap.LinearExplainer`.
- It describes the fitted model and adds no evidence beyond the coefficients.
- In the plot, `DDmut_score`, `Consurf_score` and `MTR_score` are sign-flipped and renamed to read
  in the biological direction ("more destabilising", "more conserved", "more constrained").
- Each feature carries its bootstrap verdict. No direction or importance is claimed for a feature
  whose interval includes zero.

### Correlations with the tools' scores

- **Features:** `DDmut_score` and `HH:1.50`, the model's stability and packing representatives.
  `HH:1.50` counts hydrophobic atom pairs within 1.5 Å, an mCSM graph-based signature; it is a
  packing measure, not measured burial.
- **Statistic:** Spearman ρ, with each feature's score against the AlphaMissense score and
  against the negated ESM1b score, and the paired difference.
- **Cohort:** the 2,648-variant analysis cohort (1,588 positions). The primary cohort is not used:
  there, AlphaMissense ≥ 0.564 defines the outcome, so the correlation would restate it.
- **Intervals:** 1,000 position-level bootstrap resamples, seed 42.
- **Expected signs:** `DDmut_score` negative with both scores (negative means destabilising), and
  `HH:1.50` positive with both. A larger magnitude with AlphaMissense is expected.
- **Sensitivity:** the non-gnomAD subset.
- **Interpretation:** descriptive. It can show that AlphaMissense's scores track these features
  more closely than ESM1b's do. It cannot show that AlphaMissense uses structure.

### ECD1 as a feature (exploratory)

- ECD1 (residues 43–646) is declared as `ECD1_RANGE`. An ECD1 indicator is added to the five
  features. ECD1 was found by looking at these outcomes, so nothing in this section is
  confirmatory. It gets no verdict and no p-value.
- **Held-out gain, two ways:**
  - (a) The indicator is added and nested CV is rerun. This is an upper bound, because every test
    fold's labels helped choose ECD1.
  - (b) Inside each outer fold, the UniProt region with the highest rate of AlphaMissense-only
    positions among training positions is chosen and used as the indicator. This is the fairer
    estimate.
- **Coefficient:** from a Firth fit with a position bootstrap, with the L2 fit beside it, because
  23 of the 28 AlphaMissense-only positions lie in ECD1 and quasi-separation is likely.
- **pLDDT:** shown as the change in the ECD1 coefficient when mean pLDDT is added, and as the
  base model's held-out ROC-AUC inside and outside ECD1.
- **Replaced:** the log-likelihood comparison in `exploratory_ecd1.py` (the "+7.9 / +5.8") came
  from penalised, class-weighted, in-sample fits and is not a likelihood-ratio test. It is replaced
  by (a) and (b).

### Re-run on the new primary, unchanged in design

- nested CV;
- the 1,000-resample bootstrap;
- the permutation null;
- the with-gnomAD comparison;
- the secondary tier;
- all four pre-registered sensitivities;
- the stratified null;
- the ECD1 region analysis.

The circularity diagnostic runs on the analysis cohort and is unaffected by the band. The
distribution of `C` chosen across bootstrap resamples is recorded. Any coefficient size quoted is the bootstrap
mean, because the whole-cohort fit's point estimates at the grid floor are close to marginal
associations.

### What counts as a result

One confirmatory quantity: the bootstrap verdicts on the 237-variant primary. Everything else in
this entry is descriptive and reported with intervals and without p-values.

### Implementation

- **Code:**
  - `build_cohorts` returns the band-retained arms as `selection` and `with_gnomad`, and the
    band-excluded ones as `selection_band_excluded` and `with_gnomad_band_excluded`.
    `AM_AMBIGUOUS_LOW` is kept for the comparison.
  - `nested_cv` also returns out-of-fold probabilities and the fold models.
- **New declared constants:** `HELDOUT_THRESHOLD`, `ECD1_RANGE` and `CORR_FEATURES`.
- **Fingerprint:**
  - It gains the held-out metrics and the SHAP summary (fast run), and the correlation intervals
    (full run only, with their own tolerance).
  - A frozen `reference_fingerprint_band_excluded.json` is checked on every gate run.
- **Gate hardening:**
  - `--update` refuses to run without `--full`, so the prose check cannot be switched off without
    notice.
  - `ecd1` and `plddt` are added to `METADATA_COLUMNS`, so they cannot enter feature selection.

### Result 2026-09-28

Run after the design above was committed (`45227e0`), on the 237-variant primary. Numbers are from
the executed publication notebook and `reference_fingerprint.json`.

**What counts as a result.** The bootstrap verdicts are unchanged. `DDmut_score` is confirmed,
−0.667 [−1.659, −0.105]. `Consurf_score` (−0.069 [−0.445, 0.216]), `MTR_score` (+0.109
[−0.196, 0.542]) and `HH:1.50` (+0.213 [−0.094, 0.878]) are not confirmed. `Envision_deltaPI`
carries no prediction. All 1,000 resamples succeeded.

**As expected before fitting,** discrimination fell and the coefficients moved towards zero.
ROC-AUC is 0.753 ± 0.106 (0.821 ± 0.075 on the band-excluded cohort). The permutation null
centres on 0.509 ± 0.096 and no shuffle reached the observed 0.760, so p < 0.005. The
whole-cohort fit now chooses C = 0.1 (it chose 0.003, the grid floor, on the band-excluded
cohort); the outer folds chose 0.003, 0.03, 0.1, 3 and 10.

**Features.** The same five were selected. The secondary tier takes `d_Hbond` for group 6, and
50 features survive VIF, both as stated in the design. The secondary model's ROC-AUC is 0.741 ±
0.109; only `DDmut_score` is clear of zero there.

**Held-out performance at 0.5.** TP 27, FN 13, FP 54, TN 143. Balanced accuracy 0.700
[0.600, 0.783], sensitivity 0.675 [0.483, 0.814], specificity 0.726 [0.656, 0.791], precision
0.333 [0.183, 0.470] against a prevalence of 0.169, F1 0.446 [0.272, 0.584], MCC 0.317
[0.150, 0.459]. Average precision 0.476 ± 0.160.

**SHAP.** The held-out values match `shap.LinearExplainer` to 4e-16. Mean |SHAP|: `DDmut_score`
0.630, `HH:1.50` 0.184, `Envision_deltaPI` 0.132, `MTR_score` 0.111, `Consurf_score` 0.048.

**Correlations** (2,648 variants, 1,588 positions). `DDmut_score`: ρ −0.472 with AlphaMissense,
−0.382 with ESM1b, difference −0.090 [−0.122, −0.057]. `HH:1.50`: +0.390 and +0.333, difference
+0.057 [+0.023, +0.088]. Without gnomAD (905 variants) the `DDmut_score` difference holds
(−0.108 [−0.177, −0.041]); the `HH:1.50` difference does not clear zero (+0.062 [−0.009, 0.136]).
Signs are as expected in the design, and both are larger in magnitude with AlphaMissense.

**Sensitivities, against their rules.**
- ESM1b threshold: `DDmut_score` holds at all five cutoffs (means −0.582 to −0.699). The
  selected feature set is the same at every cutoff. Rule met.
- Group-5 substitution: `DDmut_score` −0.801 [−1.720, −0.105]. Rule met.
- Restricted C: −0.387 [−0.823, −0.041]. Firth: −1.155 [−1.734, −0.600]. Survives. Rule met.
- Stratified permutation null: p = 0.010, null mean 0.554. As on the earlier cohorts, the
  null-mean band in the rule is not met, and the deviation recorded on 2026-09-22 applies; the
  primary null is kept.
- With gnomAD (740): no sign flips, ROC-AUC 0.765. `DDmut_score` (−0.750), `HH:1.50` (+0.345)
  and `Envision_deltaPI` (+0.582) are clear of zero; `Consurf_score` (−0.177 [−0.491, 0.063]) no
  longer is.

**Band-excluded comparison.** `reference_fingerprint_band_excluded.json` reproduces exactly. Same
verdicts in both cohorts.

**Circularity.** It runs on the analysis cohort and is unchanged by the band: structural pair
asymmetry 0.099 [0.068, 0.132], `DDmut_score` 0.088 [0.055, 0.124], `HH:1.50` 0.027
[0.005, 0.050].

**ECD1, exploratory.** 23 of 52 ECD1 positions hold an AM-direction variant against 5 of 138
elsewhere (odds ratio 21.1). With the indicator added, held-out ROC-AUC rises from 0.753 to
0.908 (paired change +0.155 ± 0.066). The region chosen inside each fold was ECD1 in all five
folds, so the within-fold estimate equals the upper bound. ECD1 coefficient +1.79 [+1.25, +2.51]
(Firth) and +1.18 [+0.19, +2.47] (L2). Adding residue pLDDT moves the whole-cohort Firth
coefficient from +1.65 to +1.51. The five-feature model's ROC-AUC is 0.700 inside ECD1 and 0.782
outside it (5 AM-direction variants outside).

---

## Audit corrections — 2026-09-28

A read-only audit of the code, notebooks, plan and deck was run on 2026-09-27, before the
supervisor's revisions. It found no error in any computed number. It found statements that were
wrong or stronger than the evidence, and a few code weaknesses. The corrections are listed here.
Earlier text is left where it is, with this entry as the correction, as with the other
superseded records.

### Timing of the sign correction

The plan says the 2026-09-17 sign correction was made "with the response variable playing no
part" and "blind to the outcome", and four places say the predicted signs were fixed before any
model was fitted. The same correction box quotes a fitted coefficient (`Consurf_score` at −0.23),
and the first commit already holds fitted results. So the corrected signs were written with at
least one coefficient in view. The correction itself rests on documentation (Zhou et al. 2023;
ConSurf's documentation), and the documentary case stands, but the claim that no result had been
seen does not. From now on the notebooks, README and deck say the correction was made on
documentary grounds after at least one coefficient had been seen, and the words "true" and
"really" are dropped from the timing claims.

### How many verdicts the sign correction moved

The table near the top of the plan says the correction moved three verdicts on the original
cohort, with `MTR_score` leaving "contradicted" and `Consurf_score` becoming "contradicted". On
the original primary cohort both intervals span zero (`MTR_score` +0.181 [−0.058, 0.567],
`Consurf_score` −0.203), so neither was contradicted under either sign. Those two labels hold only
in the with-gnomAD arm. By the primary rule the correction moved one verdict, `DDmut_score`.

### Secondary-tier signs

The pre-registered table gives group 6 (interaction disruption) a positive prediction and group 8
(DeMaSk) a negative one, and the robustness section expects "a stable negative coefficient" for
DeMaSk. The notebooks have always scored `d_Hbond` and `d_Hydrophobic` −1 and `Demask_matrix` +1.
The notebooks are right. In the data `Demask_matrix` is lower for pathogenic variants and
correlates positively with ESM1b's score (ρ +0.385) and negatively with AlphaMissense's (ρ −0.415),
so a positive coefficient is the ESM-direction prediction the table meant. It is the same encoding
error that was corrected for groups 1 to 3, and it was never recorded. The secondary tier carries
no confirmatory claim, so no verdict depended on it.

### Sensitivity numbering

The original list numbers the sensitivities 1 (ambiguous band included), 2, 3 (VIF cutoff) and
4 (ESM1b threshold). From 2026-09-21 the scripts and results used 1 (ESM1b threshold),
2 (group-5 substitution), 3 (restricted C grid) and 4 (Firth). The second numbering is the one in
use. The ambiguous-band sensitivity was declared and never run. On 2026-09-28 the band became part
of the primary cohort ("Supervisor revisions"), so it is superseded rather than run.

### Numbers in prose that did not match the output

| Where | Said | Output shows |
|---|---|---|
| Teaching editions, feature selection | 131 → 75 → 51 features | 131 → 76 → 46 (band-excluded cohort) |
| Teaching editions, label comparison | AlphaMissense's 285 false negatives | 304 (307 after the AlphaMissense source change) |
| Teaching editions, direction ratio | about four ESM-direction variants per AM-direction one | 8.0 to 1 among all discordant variants |
| Plan, publication and teaching editions, README | at EPV 10, 28 positions allow about 3 features | 28 / 10 = 2.8, and 3 features give EPV 9.3, so at most 2 meet EPV 10 |
| Teaching editions, C grid | "our data consistently picks small values" | the outer folds chose 0.1 to 1.0; only the whole-cohort fit chose 0.003 |
| Publication edition, sign table | ConSurf "agrees with the tabulated sign" | agrees with the originally tabulated sign |
| Publication edition | the gate compares "both editions" | there are three |

Each is now computed in a code cell where it depends on the data, or corrected in the text where
it does not. The conclusion drawn from the EPV sentence (burial would be dropped under the rule)
is unchanged.

### Claims stronger than the evidence

- The permutation test was called conservative because "the observed model had its own tuned"
  C. The observed ROC-AUC is computed at the same fixed C as the shuffles, so the claim is
  removed. The p-value is also a bound: with 200 shuffles the smallest it can be is 1/201.
- "The single strongest driver" and "drives it more than anything else" rested on an ablation that
  was not pre-specified and has no interval. They become "the largest coefficient".
- "Items 5 and 6 rule out an AlphaFold artefact" and "real and large, not a subtle trend" went
  further than an in-sample log-likelihood comparison could support. That comparison is replaced
  (see "Supervisor revisions", ECD1 as a feature), and the wording follows the new output.

### Code

- `binary_metrics` returned wrong true-negative counts, specificity and MCC on 0/1 integers,
  because `~` on an integer is a bitwise NOT. No reported number went through that path. It now
  refuses non-boolean input.
- `verdicts()` took the sign from the bootstrap mean. It now takes it from the interval, which is
  what the verdict rule describes. No verdict changed.
- The publication edition re-implemented the verdict rule inline. It now calls `core.verdicts()`.
- `test_equivalence.py --update` without `--full` wrote a reference with no bootstrap fields, which
  switched the prose check off without a message. It now refuses.
- `exploratory_ecd1.py` labelled pooled labels from every source as "ClinVar". Relabelled.

### Left as they are

- The declared-parameters check still skips dict constants (`PREFERENCE`, `GROUP_NAMES`). The
  selected features are in the fingerprint, which catches a change to `PREFERENCE` that matters.
- `supervisor_report.html` keeps its superseded sign table under its superseded banner.
- The ConSurf sign convention was confirmed partly from correlations with the two tools' scores,
  which also define the outcome. The documentary source agrees, so the convention stands, and this
  is noted here.

---

## Correlations for every selected feature, ablation, and a neighbouring-residue check — 2026-09-28, design committed before running

Written after the results in "Result 2026-09-28" were seen; that entry is committed first. No quantity that is new to this entry has been computed. What was already seen is listed under each part.

### 1. Correlations with each tool's score

The supervisor clarified that every feature the model chooses should be correlated with both tools' scores. This part replaces the two-feature list in "Supervisor revisions" (`DDmut_score` and `HH:1.50`), which is kept as written.

The main table covers the eight features the outcome-blind selection chooses, the five primary features and the three secondary representatives: `DDmut_score`, `Consurf_score`, `MTR_score`, `HH:1.50`, `Envision_deltaPI`, `d_Hbond`, `IUPRED_score`, `Demask_matrix`. `CORR_FEATURES` is declared with all eight. For each feature it gives Spearman ρ against the AlphaMissense score, ρ against the negated ESM1b score, and their difference. It is computed on the 2,648-variant analysis cohort with 95% intervals from 1,000 position resamples, seed 42, and again on the 905 non-gnomAD variants as a sensitivity, for all eight.

Two supplements give point values only, with no intervals and no claims:

- the 50 features that survive the VIF step, grouped by mechanism, with the eight representatives marked, which covers "chosen through VIF" read literally;
- ρ against distance cutoff for the three graph-based signature families (HH, PP and HP, 23 cutoffs from 1.5 to 12 Å, 69 columns), drawn as one figure, because the request named graph-based burial signatures in the plural.

With the ESM1b score negated, so that higher means more pathogenic for both tools, the expected sign is negative for `DDmut_score` (negative means destabilising), `Consurf_score` (negative means more conserved) and `MTR_score` (low means constrained), and positive for `HH:1.50`. These follow from the features' conventions. They are not tested and no verdict attaches to them. The expectation in "Supervisor revisions" of a larger magnitude with AlphaMissense applies to `DDmut_score` and `HH:1.50` only. `d_Hbond` takes 12 distinct values and is zero for 56% of variants, so its ρ rests on large blocks of ties, and a footnote says so. The intervals are not corrected for the eight comparisons.

Already seen before this entry:

- the R² of each primary feature with each tool, from the circularity diagnostic, which is the square of Pearson r;
- Pearson r for `DDmut_score`, `HH:1.50` and `Consurf_score`;
- Spearman ρ for `Consurf_score` (−0.716 with AlphaMissense, −0.659 with the negated ESM1b score, in the review of 2026-09-28) and `Demask_matrix` (−0.415 and −0.385, in the audit);
- every `DDmut_score` and `HH:1.50` value in "Result 2026-09-28", including the non-gnomAD ones.

So the expected signs for `DDmut_score`, `Consurf_score` and `HH:1.50` had already been observed.

### 2. Ablation

Ablation was listed in the plan as a secondary robustness check (§10) and has run since the first analysis, reporting only the change in mean ROC-AUC. From this entry it is a declared analysis with a rule.

For each of the five primary features, the model is refitted without it by the same nested cross-validation as the primary model (`C_GRID_EXTENDED`, 5 outer folds, 3 inner folds), on the same five outer folds. Each reduced model chooses its own `C`. In each fold, the change is the reduced model's held-out ROC-AUC minus the full model's. For each feature the report gives the mean change, its SD (ddof = 1), the number of folds in which the change is below zero, the `C` each reduced model chose in each fold, and the change in mean average precision.

The rule: removing a feature costs discrimination if its mean change is −0.02 or lower and the change is below zero in at least four of the five folds. Otherwise the feature shows no detectable contribution to discrimination. The verdict is computed in the core, never typed. The SD describes the spread and is not a test, because the five training sets overlap. Ablation measures what a chosen feature adds and plays no part in choosing features. It runs on the primary cohort only.

Already seen before this entry:

- the mean changes on this cohort (`DDmut_score` −0.181, the other four between −0.003 and +0.019), so the magnitude half of the rule is already settled for every feature, and the four features other than `DDmut_score` cannot meet it;
- each reduced model's fold-to-fold SD of ROC-AUC, printed in the teaching editions;
- the ablation on the band-excluded cohort (0.821 falling to 0.633 without `DDmut_score`, and −0.020 for burial).

The per-fold paired changes have not been printed or inspected.

### 3. Neighbouring residues

Cross-validation groups by exact residue position, so residues a few apart can fall on opposite sides of a split. Some features are shared across a neighbourhood. `MTR_score` is consistent with MTR's 31-codon sliding window (Traynelis et al. 2017), and the structural features reflect the local fold. Held-out performance may therefore be optimistic.

Removing every training position within 15 residues of a test position was considered and rejected. It would remove 36 to 58% of each training fold and up to two-thirds of its AM-direction positions, so any fall in ROC-AUC would mostly reflect the smaller training set.

The check repeats the nested cross-validation of the primary model with positions grouped into blocks of `NEIGHBOUR_BLOCK` = 31 consecutive residues, block = (position − 1 + offset) // 31, in both the outer and inner folds. It is run at each of the 31 offsets from 0 to 30, which removes the arbitrary choice of where blocks start. The report gives the mean and range of ROC-AUC over the 31 offsets, beside `primary_auc_mean`. At offset 0 the primary cohort's 190 positions fall into 62 blocks, and 15 of them hold an AM-direction position, 10 of those in ECD1. Block grouping therefore also asks how well the model carries across regions, not only across neighbours.

The rule is descriptive, because the comparison is not paired and the primary model's fold SD (0.106) is twice the margin. If the mean over offsets is lower than `primary_auc_mean` by more than 0.05, the limitations say that neighbouring residues may inflate the headline and give the block-grouped value. Otherwise they say the check found no material inflation. A block-grouped value above the headline is reported without comment. The run stops if any fold lacks AM-direction rows. The bootstrap stays grouped by position, and the dependence between neighbours is stated as a limitation.

### Implementation

- Declared parameters: `CORR_FEATURES` with the eight names, and `NEIGHBOUR_BLOCK: 31`.
- `abca4_core` gains an ablation function that returns the per-fold changes, the chosen `C` and the verdict, and a block option for `nested_cv` that takes the offset. The three editions all call the core ablation function in place of their own copies.
- The fingerprint gains, as fast fields, the correlation point values for the eight features, the ablation results (mean change, SD, folds below zero, verdict) and the block-grouped ROC-AUC (mean, minimum, maximum). The correlation intervals stay a full-run field. The supplements are not fingerprinted and no number from them is typed into prose.
- The six existing correlation fields must reproduce exactly.
- Ablation and the block check are not computed for the band-excluded arm. `reference_fingerprint_band_excluded.json` stays byte-identical, and the gate's frozen comparison ignores keys the frozen file does not hold, while still failing on any key that is missing or changed.
- The publication edition reports all of it. The teaching editions report the eight-feature table and the ablation, and point to the publication edition for the supplements and the block check.
- `CLAUDE.md` and the ablation wording in the teaching editions ("wasn't planned in advance and has no interval") are updated.

### Result of the amendment, 2026-09-28

Run after the amendment was committed (`6a8a47c`), with the code in `dbbbd41`. Numbers are from
`reference_fingerprint.json` and the executed publication notebook. The new reference differs
from the previous one only by added fields; the six correlation values and intervals it already
held reproduce exactly, and `reference_fingerprint_band_excluded.json` is unchanged.

One correction to the amendment's text: it describes the graph-based signatures as 23 cutoffs
and 69 columns. The file holds 22 cutoffs, 1.5 to 12 Å in 0.5 Å steps, so 66 columns. All 66
are included.

#### Ablation, against its rule

| Removed | Mean change in ROC-AUC | SD | Folds lower | Change in average precision | Verdict |
|---|---|---|---|---|---|
| `DDmut_score` | −0.181 | 0.106 | 5 of 5 | −0.238 | costs discrimination |
| `MTR_score` | −0.003 | 0.032 | 3 of 5 | −0.011 | no detectable contribution |
| `HH:1.50` | −0.002 | 0.023 | 4 of 5 | +0.072 | no detectable contribution |
| `Consurf_score` | +0.013 | 0.023 | 0 of 5 | +0.002 | no detectable contribution |
| `Envision_deltaPI` | +0.019 | 0.027 | 2 of 5 | +0.038 | no detectable contribution |

`HH:1.50` is lower in four folds but by 0.002 on average, so the size floor decides its verdict.
Without it, average precision rises by 0.072.

#### Neighbouring residues, against its rule

Grouped by 31-residue blocks, the mean ROC-AUC over the 31 block offsets is 0.719 (0.671 to
0.762), 0.033 below `primary_auc_mean` (0.753). That is inside the 0.05 margin, so the check
finds no material inflation from neighbouring residues, and the limitations say so. No fold
lacked AM-direction rows at any offset.

#### Correlations with each tool's score (2,648 variants, 1,588 positions)

| Feature | ρ with AlphaMissense | ρ with ESM1b (negated) | Difference |
|---|---|---|---|
| `DDmut_score` | −0.472 | −0.382 | −0.090 [−0.122, −0.057] |
| `Consurf_score` | −0.716 | −0.659 | −0.057 [−0.083, −0.032] |
| `MTR_score` | +0.041 [−0.011, 0.094] | +0.001 [−0.049, 0.051] | +0.040 [0.007, 0.078] |
| `HH:1.50` | +0.390 | +0.333 | +0.057 [0.023, 0.088] |
| `Envision_deltaPI` | +0.025 [−0.018, 0.066] | −0.047 [−0.090, −0.002] | +0.072 [0.044, 0.100] |
| `d_Hbond` | +0.090 | +0.073 | +0.016 [−0.015, 0.047] |
| `IUPRED_score` | −0.187 | −0.189 | +0.003 [−0.029, 0.036] |
| `Demask_matrix` | −0.414 | −0.384 | −0.030 [−0.061, 0.000] |

Intervals are given where one reaches zero. The expected signs hold for `DDmut_score`,
`Consurf_score` and `HH:1.50`. The negative sign expected for `MTR_score` is not seen: it barely
correlates with either tool. Without gnomAD (905 variants) the difference stays clear of zero
for `DDmut_score` (−0.108), `Consurf_score` (−0.094) and `Envision_deltaPI` (+0.086), clears
zero for `IUPRED_score` (+0.080), and no longer does for `HH:1.50` (+0.062 [−0.009, 0.136]).

#### Supplements, point values only

Of the 50 VIF survivors, 14 differ between the tools by more than 0.05 in ρ. All 66 graph
signatures correlate positively with both scores and more strongly with AlphaMissense's at
every cutoff (difference 0.04 to 0.10). The HH series rises from 0.39 at 1.5 Å to 0.54 at 12 Å,
so `HH:1.50` is the weakest of its family. PP stays near 0.58 at every cutoff and HP peaks at
6 Å (0.60).

---

## Single-notebook rebuild, 2026-10-01, design committed before fitting

The supervisor accepted the results of 2026-09-28 but found the three notebook editions and `abca4_core.py` too complex. The analysis is being rebuilt as one notebook, `ABCA4_discordance_analysis.ipynb`, which does not import `abca4_core.py`. This entry fixes its design before any model in it is fitted. It was written after every result of 2026-09-28 had been seen, so it is a revised design and not a pre-registration. The earlier entries and the three editions stay as the record of the analysis they describe. The declared-parameters block below governs `abca4_core.py` only; the new notebook's settings are listed at the end of this entry.

### Cohort

COSMIC and VUS are removed by literal string. AlphaMissense calls a variant pathogenic at a score of 0.564 or above and not pathogenic below it. ESM1b calls a variant pathogenic at −7.5 or below. No ambiguous class is created, and no variant is removed, flagged or given a feature because of where its AlphaMissense score falls below 0.564. gnomAD-sourced variants are excluded and there is no with-gnomAD comparison. The outcome is 1 for AM-direction. The notebook's cohort section gives 237 variants, 40 AM-direction at 28 positions.

### Features

Five features, one from each of mechanism groups 1 to 5: stability, evolutionary conservation, regional constraint, packing and burial, and physicochemical change. Candidates in each group are tried in the order of the lists below, copied verbatim from `PREFERENCE` in `abca4_core.py`. Group 4's list is written there as four named columns followed by `PHARMACOPHORES` and `ARPEGGIO_TYPES`, and is given here in full, in that order.

1. Stability / ddG: `DDmut_score`
2. Evolutionary conservation: `Consurf_score`, `Envision_delta_PSIC`, `Envision_AA2_PSIC`, `Envision_AA1_PSIC`
3. Regional constraint: `MTR_score`
4. Packing / burial: `HH:1.50`, `HH:3.00`, `PP:3.00`, `HP_1_50`, `Hydro`, `Pos`, `Neg`, `Acc`, `Don`, `Aro`, `Sul`, `Neutral`, `Covalent`, `VDWClash`, `VDW`, `Proximal`, `Hbond`, `WeakHbond`, `Ionic`, `Aromatic`, `Hydrophobic`, `Carbonyl`, `Polar`, `WeakPolar`, `PI-PI`, `Carbon-PI`, `Cation-PI`, `Donor-PI`, `MetalSulphur-PI`, `Amide-Amide`, `Amide-Ring`
5. Physicochemical change (directional): `Envision_deltavolume`, `Envision_deltaPI`, `Envision_deltaWeight`, `Envision_AA2_pI`, `Envision_AA2_weight`

Working through the groups in order, a candidate is skipped if it is constant in the cohort, if its absolute Pearson correlation with a feature already chosen is 0.90 or more, or if adding it takes any chosen feature's VIF above 10. Pearson correlation is used because the VIF check and the model are both linear. The next candidate on that group's list is then tried. If every candidate on a group's list is skipped, that group is left out and the model has fewer than five features. Column order in the data file plays no part, and the outcome is never consulted.

The correlation and VIF checks are made only among the chosen features. The earlier analysis applied both to all candidates before choosing.

Features are chosen once, from the full cohort's feature values, without the outcome. The cross-validation and bootstrap intervals are conditional on that choice and do not include uncertainty in it.

On the 237-variant cohort this is expected to give `DDmut_score`, `Consurf_score`, `MTR_score`, `HH:1.50` and `Envision_deltavolume`. The earlier analysis used `Envision_deltaPI` for group 5. In the original selection, `Envision_deltavolume`, first on the group-5 list, passed the 0.99 correlation screen and was removed at the VIF step with a VIF of 5.4 against a cutoff of 5.0 ("Resolution of the three TBDs"). In the outcome-blind preview made for this entry, at the new 0.90 cutoff, its Pearson correlation with `Envision_deltaWeight` is 0.907, so a screen over all candidates that keeps the column earlier in the file would remove it. Under this entry's rule the list decides and it is kept. No sign was predicted for group 5. The original table predicted a positive sign for `Envision_deltavolume` as a measure of severity. Like `Envision_deltaPI`, it is a signed difference, mutant minus wild type, so the reasoning of 2026-09-17 applies and no prediction attaches to it.

### Model and validation

L2 logistic regression (`l1_ratio=0`) on standardised features, with the scaler fitted inside each training fold, C fixed at 1.0 and balanced class weights. Validation is five-fold `StratifiedGroupKFold` grouped by residue position, shuffled with seed 42, with no inner search. The report gives ROC-AUC in each fold with its mean and SD. From the out-of-fold probabilities, calls at 0.5 give balanced accuracy, MCC, precision, recall, F1 and specificity, and average precision is given beside the prevalence. There is no Brier score. The reported coefficients come from one fit on all 237 variants.

### Coefficient intervals

1,000 bootstrap resamples of residue positions, seed 42, refitted at the same C, give 95% percentile intervals. A coefficient's sign is called clear when its interval excludes zero. Each clear sign is compared with the sign-corrected predictions of 2026-09-17. Because this design was written after the earlier results were seen, agreement is reported as consistent with the prediction and not as confirmation.

### SHAP and ablation

SHAP values are computed by each fold model on its own held-out variants and are used to explain the model only. For ablation, each feature is removed in turn and the model refitted at the same C on the same five folds. The rule is unchanged from 2026-09-28. Removing a feature costs discrimination if its mean change in held-out ROC-AUC is −0.02 or lower and the change is below zero in at least four of the five folds. Ablation plays no part in choosing features.

### Correlations with each tool's score

This keeps the supervisor's request of 2026-09-28 that every chosen feature be correlated with both tools' scores. For each of the five features the notebook gives Spearman ρ with the AlphaMissense score, ρ with the negated ESM1b score, so that higher means more pathogenic for both, and the difference between the two. They are computed on every variant left after COSMIC and VUS are removed, concordant or not, with gnomAD variants excluded as in the primary cohort. Excluding gnomAD changes the population the correlations describe, so they may differ from the earlier values computed with gnomAD included. Intervals are 95% percentiles from 1,000 resamples of residue positions, seed 42. The correlations are descriptive and carry no verdict.

### ECD1

Post hoc. Its design will be written as a separate entry before it runs.

### Limitations count

The limitations report one computed count. The numerator is the number of ESM-direction variants in the primary cohort whose AlphaMissense score is at least 0.34 and below 0.564. The denominator is all ESM-direction variants in the primary cohort. No class, feature, table or refit is built on this range, and no earlier count is typed in.

### Not carried over

The permutation null, the Firth fit, the restricted-C sensitivity, the ESM1b threshold sweep, the ambiguous-band arm, the with-gnomAD arm, the eight-feature secondary tier, the neighbouring-residue check and the circularity diagnostic. The partial circularity of the structural result stays a stated limitation.

### Settings

Seed 42; AlphaMissense cutoff 0.564; ESM1b cutoff −7.5; excluded sources COSMIC; excluded significance VUS; Pearson correlation cutoff 0.90; VIF ceiling 10; five features; C 1.0; balanced class weights; five folds; 1,000 bootstrap resamples for coefficients and for correlations; held-out threshold 0.5; ablation rule −0.02 and four of five folds.

### Already seen before this entry

- Every result of 2026-09-28.
- The notebook's cohort counts, the clinical labels of the 905 non-gnomAD variants, and AlphaMissense's pathogenic-call rate among gnomAD variants and the rest.
- The number of ESM-direction variants in the primary cohort scoring from 0.34 to below 0.564.
- The correlations of the earlier selected features with each tool's score, computed in the earlier analysis on both the 2,648-variant cohort and the 905 non-gnomAD variants. On the 905, the `HH:1.50` difference between the two tools did not exclude zero.
- `Envision_deltavolume` fitted as the group-5 substitution three times (sensitivity 2), most recently on the same 237-variant cohort ("Result 2026-09-28").
- An outcome-blind preview of the feature screen at 0.90 and 10 on the cohorts with and without gnomAD, and the Pearson and Spearman correlations and VIF among the five expected features. No pair reaches 0.90 under either.

No model has been fitted under this design.

## ECD1, a post hoc description, 2026-10-01, written before it runs

ECD1 is the first extracellular domain of ABCA4. The earlier analysis singled it out after looking at where AM-direction variants fall, so any look at it here is post hoc. This entry fixes what section H of the rebuilt notebook shows, before that section is written or run. Section H is labelled post hoc in its heading and its text, and nothing in it is confirmatory or pre-registered.

### Region

ECD1 is residues 43 to 646, the first topological domain that UniProt entry P78363 labels Extracellular. The notebook reads the boundaries from `external/uniprot_P78363.json`, saved on 2026-09-21, after checking the file's SHA-256 against `external/provenance.json`, and prints them. Every other residue counts as the rest of the protein. A variant's residue is the `Position` column of the features table.

### What section H shows

One table for the primary cohort, with a row for ECD1 and a row for the rest of the protein:

- variants: AM-direction, ESM-direction and all;
- residue positions: those with at least one AM-direction variant, those with only ESM-direction variants, and all. Each position is counted once.

A short text written from the same counts describes the table.

### Not done

No model is fitted and no feature is added. There is no test, p-value, odds ratio or interval. The region was picked after the pattern had been seen, so any of these would overstate the evidence. ECD2, the other UniProt regions, AlphaFold pLDDT and a domain figure are left out, and nothing else in the notebook uses the ECD1 counts.

### Already seen about ECD1 in the earlier analysis

- 2026-09-21, the "Exploratory findings" entry, on the cohort of that date: 36 of the 52 positions with an AM-direction variant lay in ECD1, where 49.3% of positions held one, against 8.5% in the rest of the protein and 8.3% in ECD2. An ECD1 term improved the fit of that date's five features. ECD1 was less conserved by `Consurf_score`, and per-residue AlphaFold pLDDT, lower in ECD1, did not account for the pattern.
- 2026-09-25, the results on the redefined cohort, with AlphaMissense's ambiguous band excluded: 23 of the 28 positions with an AM-direction variant lay in ECD1 (23 of 38 ECD1 positions against 5 of 72 elsewhere), and ECD2 held 2 of 17.
- 2026-09-28, the "Supervisor revisions" entry, on the same 237-variant cohort as now: 23 of the 52 ECD1 positions held an AM-direction variant against 5 of the 138 elsewhere, and 5 AM-direction variants lay outside ECD1. Section H's position counts, and its count of AM-direction variants outside ECD1, are therefore already known. With an ECD1 indicator added, the earlier model's held-out ROC-AUC rose from 0.753 to 0.908, an upper bound because ECD1 was chosen from the same outcomes. The ECD1 coefficient was +1.79 [+1.25, +2.51] in a Firth fit and +1.18 [+0.19, +2.47] with L2, and the five-feature model's ROC-AUC was 0.700 inside ECD1 and 0.782 outside it.

## Results of the single-notebook rebuild, 2026-10-01

### Order of work

The design entry ("Single-notebook rebuild, 2026-10-01, design committed before fitting") was committed in `66ad5a7`. Section D chose the five features without the outcome and was run and committed in `74d3dba`, with sections E and G1 still unexecuted, so no model had been fitted by then. Sections E and G were then run for the first time and committed in `1b376e9`, and section I in `a277939`. The ECD1 entry was committed in `0e6c817` before section H was written, and H was run after it and committed in `63f1734`. The rebuild's numbers are from the notebook as executed at `63f1734`. v21, the analysis of 2026-09-28 presented in the v21 deck, is quoted from its executed publication notebook (`fdd14c4`) and `reference_fingerprint.json`.

### Cohort and features

Of 3,915 annotated variants, 3,460 remain after COSMIC is removed and 2,648 after VUS. The tools disagree on 740 of these, 82 AM-direction and 658 ESM-direction. Removing the 503 from gnomAD leaves the primary cohort: 237 variants, 40 AM-direction and 197 ESM-direction, at 190 positions, 28 of them with an AM-direction variant. That gives 5.6 events per variable for five features. 228 of the 237 (96%) are labelled pathogenic. The count the design declared for the limitations is 106 of the 197 ESM-direction variants (54%), which score at least 0.34 and below 0.564.

Section D chose `DDmut_score`, `Consurf_score`, `MTR_score`, `HH:1.50` and `Envision_deltavolume`, the five the design expected. Each was the first candidate on its group's list, and none was skipped. The largest |r| between two chosen features is 0.304 and the largest VIF is 1.14.

### G1, held-out performance

ROC-AUC is 0.766 ± 0.115 over the five test folds (0.881, 0.781, 0.872, 0.667, 0.631). The pooled out-of-fold calls at 0.5 give TP 27, FP 55, TN 142 and FN 13: balanced accuracy 0.698, sensitivity 0.675, specificity 0.721, precision 0.329, F1 0.443 and MCC 0.312. Average precision is 0.463, against a prevalence of 0.169.

### G2, coefficients

The coefficients come from one fit to all 237 variants at C = 1.0, per SD, with 95% intervals from 1,000 bootstrap resamples of the 190 positions. One interval excludes zero. `DDmut_score` is −1.118 [−1.791, −0.617], negative, and this is consistent with the prediction of 2026-09-17. The intervals for `Consurf_score` (−0.028 [−0.518, 0.359]), `MTR_score` (+0.203 [−0.256, 0.701]) and `HH:1.50` (+0.442 [−0.139, 1.048]) include zero, so their signs are not compared. `Envision_deltavolume` (+0.367 [−0.120, 0.868]) has no prediction.

### G3, SHAP

Mean |SHAP| on the held-out variants, in log-odds, is 0.905 for `DDmut_score`, 0.344 for `HH:1.50`, 0.309 for `Envision_deltavolume`, 0.162 for `MTR_score` and 0.066 for `Consurf_score`. The values from shap equal each coefficient times the variant's distance from the training-fold average (largest difference 0.0e+00).

### G4, ablation

Removing `DDmut_score` changes held-out ROC-AUC by −0.179 on average (SD 0.111) and lowers it in 5 of 5 folds, so under the rule it costs discrimination. The other four show no detectable contribution: `HH:1.50` −0.003 (lower in 2 of 5 folds), `Envision_deltavolume` −0.002 (3 of 5), `Consurf_score` +0.004 (2 of 5) and `MTR_score` +0.016 (1 of 5).

### G5, correlations with each tool's score

These use the 905 variants left after COSMIC, VUS and gnomAD are removed, at 577 positions (845 labelled pathogenic, 60 benign), with 95% intervals from 1,000 bootstrap resamples of positions. They are descriptive.

| Feature | ρ with AlphaMissense | ρ with ESM1b (negated) | Difference |
|---|---|---|---|
| `DDmut_score` | −0.382 [−0.450, −0.305] | −0.275 [−0.346, −0.196] | −0.108 [−0.179, −0.038] |
| `Consurf_score` | −0.593 [−0.645, −0.535] | −0.499 [−0.559, −0.438] | −0.094 [−0.152, −0.030] |
| `MTR_score` | +0.030 [−0.052, +0.103] | +0.017 [−0.066, +0.097] | +0.013 [−0.059, +0.085] |
| `HH:1.50` | +0.256 [+0.179, +0.338] | +0.194 [+0.112, +0.275] | +0.062 [−0.011, +0.137] |
| `Envision_deltavolume` | +0.074 [+0.001, +0.147] | +0.040 [−0.031, +0.114] | +0.034 [−0.030, +0.098] |

All five correlations are larger in size with AlphaMissense's score. The interval for the difference excludes zero for `DDmut_score` and `Consurf_score` and includes it for the other three.

### H, ECD1, post hoc

ECD1 was picked after the pattern had been seen, so these counts describe it and test nothing. ECD1, residues 43 to 646 of 2,273, holds 35 of the 40 AM-direction variants and 34 of the 197 ESM-direction variants. 23 of its 52 positions hold an AM-direction variant, against 5 of the 138 positions in the rest of the protein. The position counts are the ones already seen on 2026-09-28.

### B6, added context outside the design

Section B6 compares each tool's calls with the database labels on the 2,648 variants. It was added after the design was committed. It involves no model, and nothing later in the notebook uses it.

- AlphaMissense: TP 538, FP 328, TN 1,475, FN 307; sensitivity 0.637, specificity 0.818, precision 0.621, MCC 0.452, F1 0.629.
- ESM1b: TP 686, FP 756, TN 1,047, FN 159; sensitivity 0.812, specificity 0.581, precision 0.476, MCC 0.367, F1 0.600.

1,743 of the 1,803 benign labels (97%) come from gnomAD, so the table describes agreement with the database labels. It cannot show which tool is right.

### Compared with v21

Five decisions in the design account for the differences, and each row of the table names the ones behind it.

- (a) C is fixed at 1.0 in every fit. v21 chose C by an inner three-fold grouped search over 0.003 to 10, separately in each outer fold, bootstrap resample and reduced model. Its five outer folds chose 0.003, 0.03, 0.1, 3 and 10.
- (b) The G2 coefficients come from one fit to all 237 variants. v21 reported the mean of its 1,000 bootstrap coefficients. Its own whole-cohort fit, at C = 0.1, gave −0.876 for `DDmut_score`.
- (c) Group 5 is represented by `Envision_deltavolume`, first on its list, which passes the screen among the chosen features. v21 screened all 131 candidates at |r| 0.99 and VIF 5.0 before choosing. `Envision_deltavolume` was not among the 50 that survived, so v21 took `Envision_deltaPI`. Every number from a model changes with this. v21's sensitivity 2, which put `Envision_deltavolume` in place of `Envision_deltaPI` at tuned C, gave ROC-AUC 0.770 ± 0.119. With `Envision_deltavolume` at tuned C, sensitivity 2's ROC-AUC (0.770) is close to the rebuild's (0.766), so most of the change in ROC-AUC from v21 comes from this decision rather than from (a).
- (d) The correlations use the 905 variants left after COSMIC, VUS and gnomAD are removed, at 577 positions. v21 used all 2,648, at 1,588 positions, and gave the 905 as a sensitivity. That sensitivity has the same point values as the rebuild for the four shared features, for example −0.382, −0.275 and −0.108 for `DDmut_score`.
- (e) Average precision is computed once from the pooled out-of-fold probabilities, which come from fold models fitted at the same C. v21 gave the mean ± SD of the five per-fold values, because its fold models used different values of C.

The five folds are the same in both analyses. `StratifiedGroupKFold` assigns whole positions to folds using only the positions, the outcome counts at each position and the seed, which is 42 in both, and the cohort is unchanged. Two folds give the same ROC-AUC in both (0.781 and 0.667). Both analyses also draw 1,000 bootstrap resamples of positions with seed 42, but v21's code lists the positions in file order and the rebuild's in numerical order, so the same seed gives different resamples. This is why the rebuild's correlation intervals differ slightly from v21's 905-variant sensitivity, for example [−0.179, −0.038] against [−0.177, −0.041] for the `DDmut_score` difference.

| Quantity | v21 | Rebuild | Behind the difference |
|---|---|---|---|
| Primary cohort | 237 variants, 40 AM-direction and 197 ESM-direction, at 190 positions, 28 with an AM-direction variant | the same | no difference |
| Labelled pathogenic | 228 of 237 | 228 of 237 | no difference |
| ESM-direction variants scoring at least 0.34 and below 0.564 | 106 | 106 | no difference |
| B6, AlphaMissense against the labels | TP 538, FP 328, TN 1,475, FN 307; sensitivity 64%, specificity 82%, precision 62%, MCC 0.45, F1 0.63 | TP 538, FP 328, TN 1,475, FN 307; sensitivity 0.637, specificity 0.818, precision 0.621, MCC 0.452, F1 0.629 | no difference; the slides round |
| B6, ESM1b against the labels | TP 686, FP 756, TN 1,047, FN 159; sensitivity 81%, specificity 58%, precision 48%, MCC 0.37, F1 0.60 | TP 686, FP 756, TN 1,047, FN 159; sensitivity 0.812, specificity 0.581, precision 0.476, MCC 0.367, F1 0.600 | no difference; the slides round |
| Group-5 feature | `Envision_deltaPI` | `Envision_deltavolume` | (c) |
| Other four features | `DDmut_score`, `Consurf_score`, `MTR_score`, `HH:1.50` | the same | no difference |
| G1 ROC-AUC, mean ± SD | 0.753 ± 0.106 | 0.766 ± 0.115 | (a), (c) |
| G1 ROC-AUC by fold | 0.837, 0.781, 0.859, 0.667, 0.619 | 0.881, 0.781, 0.872, 0.667, 0.631 | (a), (c) |
| G1 TP / FP / TN / FN | 27 / 54 / 143 / 13 | 27 / 55 / 142 / 13 | (a), (c) |
| G1 balanced accuracy | 0.700 | 0.698 | (a), (c) |
| G1 sensitivity | 0.675 | 0.675 | no difference |
| G1 specificity | 0.726 | 0.721 | (a), (c) |
| G1 precision | 0.333 | 0.329 | (a), (c) |
| G1 F1 | 0.446 | 0.443 | (a), (c) |
| G1 MCC | 0.317 | 0.312 | (a), (c) |
| G1 average precision | 0.476 ± 0.160 | 0.463 | (e), (a), (c) |
| G1 prevalence | 0.169 | 0.169 | no difference |
| G2 `DDmut_score` | −0.667 [−1.659, −0.105] | −1.118 [−1.791, −0.617] | (b), (a), (c) |
| G2 `Consurf_score` | −0.069 [−0.445, 0.216] | −0.028 [−0.518, 0.359] | (b), (a), (c) |
| G2 `MTR_score` | +0.109 [−0.196, 0.542] | +0.203 [−0.256, 0.701] | (b), (a), (c) |
| G2 `HH:1.50` | +0.213 [−0.094, 0.878] | +0.442 [−0.139, 1.048] | (b), (a), (c) |
| G2 group-5 feature | `Envision_deltaPI` +0.092 [−0.169, 0.603] | `Envision_deltavolume` +0.367 [−0.120, 0.868] | (c), (b), (a) |
| G2 intervals excluding zero | 1 of 5: `DDmut_score`, negative, consistent with the prediction | 1 of 5: `DDmut_score`, negative, consistent with the prediction | no difference |
| G3 mean \|SHAP\|, `DDmut_score` | 0.630 | 0.905 | (a), (c) |
| G3 `HH:1.50` | 0.184 | 0.344 | (a), (c) |
| G3 group-5 feature | 0.132 (`Envision_deltaPI`) | 0.309 (`Envision_deltavolume`) | (c), (a) |
| G3 `MTR_score` | 0.111 | 0.162 | (a), (c) |
| G3 `Consurf_score` | 0.048 | 0.066 | (a), (c) |
| G4 `DDmut_score` removed | −0.181 (SD 0.106), lower in 5 of 5, costs discrimination | −0.179 (SD 0.111), lower in 5 of 5, costs discrimination | (a), (c) |
| G4 `Consurf_score` removed | +0.013 (SD 0.023), lower in 0 of 5 | +0.004 (SD 0.007), lower in 2 of 5 | (a), (c) |
| G4 `MTR_score` removed | −0.003 (SD 0.032), lower in 3 of 5 | +0.016 (SD 0.035), lower in 1 of 5 | (a), (c) |
| G4 `HH:1.50` removed | −0.002 (SD 0.023), lower in 4 of 5 | −0.003 (SD 0.037), lower in 2 of 5 | (a), (c) |
| G4 group-5 feature removed | `Envision_deltaPI` +0.019 (SD 0.027), lower in 2 of 5 | `Envision_deltavolume` −0.002 (SD 0.012), lower in 3 of 5 | (c), (a) |
| G5 `DDmut_score`, ρ with AlphaMissense / ρ with ESM1b / difference | −0.472 / −0.382 / −0.090 [−0.122, −0.057] | −0.382 / −0.275 / −0.108 [−0.179, −0.038] | (d) |
| G5 `Consurf_score` | −0.716 / −0.659 / −0.057 [−0.083, −0.032] | −0.593 / −0.499 / −0.094 [−0.152, −0.030] | (d) |
| G5 `MTR_score` | +0.041 / +0.001 / +0.040 [+0.007, +0.078] | +0.030 / +0.017 / +0.013 [−0.059, +0.085] | (d) |
| G5 `HH:1.50` | +0.390 / +0.333 / +0.057 [+0.023, +0.088] | +0.256 / +0.194 / +0.062 [−0.011, +0.137] | (d) |
| G5 group-5 feature | `Envision_deltaPI` +0.025 / −0.047 / +0.072 [+0.044, +0.100] | `Envision_deltavolume` +0.074 / +0.040 / +0.034 [−0.030, +0.098] | (c), (d) |
| H, ECD1, post hoc | 23 of 52 positions against 5 of 138; 35 of the 40 AM-direction variants | the same | no difference |

The ablation changes are mean changes in held-out ROC-AUC when the feature is removed. The G2 values are per SD, with 95% intervals. The v21 values for B6 are from slides 11 and 12 and the notes to slide 11.

### v21 analyses not carried over

- The permutation null (200 position-level shuffles) and its stratified version.
- Intervals for the held-out measures at 0.5, from resampling positions in the out-of-fold predictions.
- The eight-feature secondary model, and the correlations of its three extra features (`d_Hbond`, `IUPRED_score`, `Demask_matrix`).
- The with-gnomAD arm (740 variants) and the band-excluded comparison cohort (131 variants).
- The four declared sensitivities: the ESM1b threshold sweep, the group-5 substitution, the restricted C grid and the Firth fit.
- The conservation checks (the structural coefficients without `Consurf_score`, reduced models, other encodings of conservation) and signed against absolute ΔpI.
- The circularity diagnostic.
- The neighbouring-residue check with 31-residue blocks.
- The correlations on all 2,648 variants, and their two supplements: the 50 features that survived v21's screen, and the 66 graph-based signatures.
- In the ablation, the change in average precision and the C chosen by each reduced model.
- For ECD1, everything beyond section H's counts: the breakdown by region with Fisher's tests (ECD2 included), ECD1 as a model feature (as an upper bound and chosen inside each fold), its Firth and L2 coefficients, AlphaFold pLDDT, and the five-feature model's ROC-AUC inside and outside ECD1.

## Earlier design removed from master, 2026-10-02

From this date the analysis is `ABCA4_discordance_analysis.ipynb` alone. The earlier design, used from 2026-09-17 to 2026-09-28, was removed from master in `37dbfc8`: `abca4_core.py` and the sources of its three editions, `test_equivalence.py` with its reference fingerprints, the sensitivity and exploratory scripts, `figures/`, `scripts/`, the deck scripts that used the core, and other files that served only that design. The CI workflow went with them, so nothing runs `test_equivalence.py` now.

The commit before it, `3b4c5f6`, is tagged `v21-record`. It holds the state the v21 deck was built from, including the label edit to `abca4_core.py` and the scripts that made v20 and v21 of the deck, which were committed there for the first time. No history was rewritten, so every commit cited in this plan still resolves.

The declared-parameters block below governed `abca4_core.py` only. It is left as written, as the record of that design, and nothing checks it now. The notebook's settings are in the design entry of 2026-10-01, under "Settings".

## Supervisor revisions, 2026-10-04, design committed before fitting

### The instruction

After a practice run of the talk, the supervisor asked for:
- a feature-selection pipeline that starts from every eligible feature and runs inside each training split: mutual information with the outcome, a correlation filter at 0.90, VIF, selection of the top k, then scaling and the logistic regression. k is chosen by ROC-AUC in an inner cross-validation grouped by residue position, and position-grouped outer cross-validation evaluates the whole procedure;
- a Brier score and calibration plot for the disagreement model;
- more motivation on variants of uncertain significance, on the choice of the two tools and on the aim, and no more than three methodology slides.

The aim and the outcome do not change. The slide-by-slide changes are presentation only and are not recorded here. The instruction also reverses the "no Brier score" line of the 2026-10-01 entry, for the disagreement model only.

### What this entry changes in the design of 2026-10-01, and what it keeps

Replaced for the revised model:
- The five features chosen once, without the outcome, give way to the pipeline below, which learns from the outcome inside each training split.
- "No inner search" becomes an inner search for k.
- The coefficient bootstrap reruns the whole pipeline. Its ranges are exploratory, and no sign is called clear from them.
- SHAP and ablation follow the features each fold model selected.
- The features in the correlations follow the selection.
- A Brier score and a calibration plot are reported for the disagreement model.

Kept as they were: the cohort (237 variants, 40 AM-direction at 28 positions), the cutoffs and the strict AlphaMissense call, the outcome coding, the exclusion of gnomAD, L2 logistic regression with `l1_ratio=0`, `C=1.0`, balanced class weights and `max_iter=5000`, the five outer folds (`StratifiedGroupKFold`, grouped by position, shuffled, seed 42), the measures at 0.5, 1,000 bootstrap resamples with seed 42, section H (ECD1, post hoc) and the limitations count.

The five-feature model of 2026-10-01 stays in the notebook as a labelled reference model. Its features are `DDmut_score`, `Consurf_score`, `MTR_score`, `HH:1.50` and `Envision_deltavolume`, chosen once from the cohort's feature values by the rule of that entry.

### Candidate features

The features table has 132 numeric feature columns besides `Variant`, `Significance`, `Source`, `Annotation` and `Position`. All 132 are candidates:
- 66 packing counts `HH`, `PP` and `HP` at cutoffs from 1.5 to 12 Å;
- 19 counts of one type of atom-atom contact around the wild-type residue (Arpeggio);
- 19 `d_` columns, the same contact types as a difference between the mutant and wild-type environments;
- 12 Envision columns (amino-acid pI, weight and volume, their differences, and PSIC scores);
- 8 pharmacophore counts, mutant minus wild type (the table's sign is the reverse of the paper's; see section C);
- 5 single-tool scores: `Consurf_score`, `MTR_score`, `IUPRED_score`, `ANCHOR_score`, `DDmut_score`;
- 3 DEMASK columns.

Excluded: the variant's name, its clinical label, its source database and its clinical annotation; `Position`, which is the grouping key for every split; the AlphaMissense and ESM1b scores and calls; and the outcome. Results are reported by these families. Some candidates come from other predictors (DDMut, DEMASK, Envision PSIC) or from population data (`MTR_score`), so a link between them and the direction of disagreement is read with that in mind (section I).

### Feature types

Mutual information is estimated differently for discrete and continuous columns. Columns were flagged for review if they are integer-valued with at most 10 distinct values in the features table (27 columns), or have at most 25 distinct values (20 more, 47 in all). Each flagged column was then classified from what it measures and from a check of the estimator, not from the threshold alone. The check is a comparison under shuffled labels: 60 draws of 190 rows with 32 randomly assigned positives, mean mutual information per column, seed 42.

| Values | Columns | Discrete estimator | Continuous estimator |
| --- | --- | --- | --- |
| 2 to 3 | 9 | 0.0041 | 0.0095 |
| 4 to 5 | 5 | 0.0082 | 0.0092 |
| 6 to 10 | 13 | 0.0128 | 0.0094 |
| 11 to 25 | 20 | 0.0346 | 0.0099 |

The 85 columns outside the review set average 0.0098 with the continuous estimator. With labels that carry no information, a column with 11 to 25 values scores 3.5 times higher as discrete than as continuous, so it would take top ranks through estimator bias alone. Columns with 6 to 10 values score 1.4 times higher and columns with 2 to 3 values 0.4 times. This residual mismatch is kept and stated as a limitation. It is the cost of treating small counts as discrete.

Small counts are estimated as discrete because the continuous estimator cannot separate identical values. It breaks ties with a small random noise, so its score depends on the seed. On the same rows and shuffled labels, the continuous score of the 27 count columns listed below varied across 20 seeds with an SD of 0.0101, about as large as the scores themselves, against 0.0013 for 20 ordinary continuous columns. The discrete estimator counts and has no random element, so its score does not move.

Classification:
- Discrete, 27 columns. Small counts, or small count differences, with at most 10 values: `Covalent`, `VDW`, `Hbond`, `WeakHbond`, `Carbonyl`, `WeakPolar`, `PI-PI`, `Carbon-PI`, `Cation-PI`, `Donor-PI`, `MetalSulphur-PI`, `Amide-Amide`, `Amide-Ring`; `d_Covalent`, `d_Carbonyl`, `d_Cation-PI`, `d_Donor-PI`, `d_MetalSulphur-PI`, `d_Amide-Amide`, `d_Amide-Ring`; `Pos`, `Neg`, `Acc`, `Don`, `Aro`, `Sul`, `Neutral`.
- Continuous after review, 20 columns. `VDWClash`, `Ionic`, `Aromatic`, `Polar`, `d_VDW`, `d_Hbond`, `d_WeakHbond`, `d_Ionic`, `d_Polar`, `d_WeakPolar`, `d_PI-PI`, `d_Carbon-PI`, `Hydro` and `HP_1_50` are counts or count differences with 11 to 24 values. `Envision_AA1_pI`, `Envision_AA2_pI`, `Envision_AA1_weight`, `Envision_AA2_weight`, `Envision_AA1_volume` and `Envision_AA2_volume` hold one value per amino acid, so 18 to 20 values. All 20 are estimated as continuous because the discrete estimator is unreliable at this sample size.
- Continuous, 85 columns. Everything else: the packing counts, scores and differences with many values.

The classification is a fixed list in the notebook. It is not recomputed in any training split.

### The pipeline

On each training set, using its rows only:
1. Replace missing values with the training median (the table has none, and the count is printed). Drop columns that are constant or not finite.
2. Estimate each column's mutual information with the outcome using `mutual_info_classif`, one column at a time, with `random_state=42` and 3 neighbours (the default in scikit-learn 1.9.1). One call per column makes a score depend only on that column, the outcome, the column's type and the seed. A single call on the whole matrix did not: with shuffled labels, scores for the same column moved by up to 0.03 (median score 0.0035, maximum 0.067) when other columns were added, removed or reordered. The scores are computed once and reused in steps 3 and 5, never recomputed. Columns are ranked by decreasing score, and equal scores go in alphabetical order, ignoring case.
3. Walk down the ranking and keep a column only if its absolute Pearson correlation with every column already kept is below 0.90.
4. Calculate the VIF of the kept columns, with an intercept in each auxiliary regression but not as a column. While the highest VIF exceeds 10, drop that one column and recalculate. Equal highest values, which only exact collinearity gives, drop the lower-ranked column.
5. Keep the first k survivors in the same ranking. This is a top-k by mutual information among the survivors, using the scores from step 2. It is tested against `SelectKBest` where scores are distinct, and `SelectKBest` itself is not called, because its tie rule favours later columns.
6. Standardise with a scaler fitted on the training rows, then fit the logistic regression.

### Choosing k

The nominal grid is {1, 2, 3, 5, 8}. It is fixed here and not changed after any run. Inside each outer training set:
- Steps 1 to 4 are run on that set and on each of its inner training splits. A k is feasible if it does not exceed the smallest survivor count among those runs. Infeasible values are not scored for that outer fold, and a table after the run lists them. The filter always keeps a column, so k = 1 is always feasible.
- The inner folds are `StratifiedGroupKFold` with five folds, grouped by position, shuffled with seed 42. If an inner test fold lacks a class or holds fewer than 3 positive positions, that outer training set uses three inner folds. If a test fold still lacks a class, the run stops and reports it.
- k is the feasible value with the highest mean inner ROC-AUC. Scores within 1e-12 of the best are equal, and the smaller k wins.

The same rule applies inside every bootstrap resample and in the final model.

### Evaluation

The outer folds are those of 2026-10-01. ROC-AUC is the primary measure, set here before any run: its mean and SD over the five test folds. From the pooled out-of-fold calls and probabilities, the report gives average precision beside the prevalence, and precision, sensitivity, specificity, F1, MCC and balanced accuracy at 0.5. There is no accuracy.

The Brier score is calculated on the pooled out-of-fold probabilities. Its baseline predicts, for each outer fold, the AM-direction share of that fold's training set for every variant in the fold's test set, and the baseline predictions are pooled and scored in the same way. Brier skill is one minus the model's score divided by the baseline's. A Brier score using the pooled prevalence of all 237 variants is shown as a descriptive figure only, since it uses the test labels.

Calibration is shown as the mean predicted probability beside the prevalence, and a reliability plot with five bins of equal size by predicted probability, with the number of variants and positives in each bin. The plot pools the predictions of five different fold models. The probabilities concern AM-direction among the selected discordant variants, not clinical pathogenicity. Balanced class weights shift them, and a Brier score worse than its baseline says nothing about how well the model ranks. No recalibration is run. If one were proposed, it would be fitted on out-of-fold predictions inside each training set and scored on the held-out fold.

### Reporting the selection

For each outer fold the report gives the k chosen, the feasible values and the features selected with their families. Across folds it gives the selection frequency of each feature and the mean pairwise Jaccard similarity of the selected sets. The final model applies the same procedure to all 237 variants. It is reported separately from the fold models and is not the model that was evaluated.

### Coefficient intervals

The bootstrap draws residue positions with replacement, takes every variant at each drawn position, and runs the whole pipeline, including the inner search for k. The original position stays the group, so a duplicated position stays in one fold. There are 1,000 resamples with seed 42. A resample whose inner folds cannot be formed is counted and reported, not replaced. For each candidate feature the report gives the share of resamples that selected it, the share of those with a positive coefficient, and the 2.5th and 97.5th percentiles of its coefficient in two forms. The first uses only the resamples that selected the feature, so it conditions on selection. The second counts a resample that did not select it as 0, so it mixes selection frequency with coefficient size. Both are exploratory ranges. They are not selection-adjusted confidence intervals, and no significance or "clear sign" verdict comes from them. The signs predicted in the earlier entries stay for four features (`DDmut_score`, `Consurf_score`, `MTR_score`, `HH:1.50`), compared by sign share only.

### SHAP

Each fold model explains its own test fold, with that fold's scaled training data as the background. Values are pooled by feature name, with 0 where the feature was not in that fold's model. A 0 means the feature was not used, not that it had no effect. The pooled plot combines explanations from different fold models and is not independent evidence.

### Ablation

For a feature, S is the set of folds whose model selected it. For each fold in S the feature is dropped from that fold's selected set and the model is refitted without selecting again, and the change in held-out ROC-AUC is recorded. Folds outside S have no ablation for the feature and are left out of both the mean and the count. The table gives the size of S. The feature costs discrimination if the mean change over S is −0.02 or lower and the change is below zero in at least four folds, which needs S to hold at least four. A feature selected in fewer than four folds is reported as not assessable, and otherwise as showing no detectable contribution. A model of one feature has no features left after the drop and scores 0.5. As a secondary, descriptive check, a feature selected in at least four folds is removed from the candidate pool and the whole nested pipeline is rerun, with the change averaged over all five folds and labelled as such.

### Correlations with each tool's score

As before, on the 905 variants left after COSMIC, VUS and gnomAD are removed, with Spearman ρ against the AlphaMissense score and the negated ESM1b score and 1,000 bootstrap resamples of positions. The features are those in the final model plus any selected in at least three of the five folds. The features were chosen with the same data, so these correlations are exploratory and not independent confirmation.

### Reference model and the comparison

The reference model runs on the same outer folds with the same measures. The comparison states that the revised pipeline adds a model-selection step (mutual information and k, inside each fold), while the reference features were fixed without the outcome but after the earlier results had been seen. Differences over five folds are described and not tested.

### Seed check

Besides the folds, the only random element in the pipeline is the noise that breaks ties in the continuous mutual-information estimator. As a descriptive check, the nested evaluation is rerun with 1 and with 2 in place of 42 for that noise, with the folds, the bootstrap and everything else unchanged. The report gives each run's ROC-AUC (mean ± SD over folds) and the k and features selected in each fold, to show how far the results depend on the noise. Neither seed is used to choose a result, and the headline stays with seed 42.

### Added context outside the design

Two descriptive additions to section B use no model:
- the number of variants from each database by label, with every percentage given with its denominator;
- the number of the 812 ClinVar VUS, scored by both tools, that exactly one tool calls pathogenic at the cutoffs. VUS stay out of every cohort and every model, and the number says nothing about which call is right.

The files do not say how the gnomAD benign labels were chosen or how a variant listed in several databases was assigned to one source. The notebook says so and uses the labels as supplied.

### What counts as a result

The primary quantity is the held-out ROC-AUC of the revised pipeline. Everything else is descriptive and is reported without p-values. Nothing in this entry is confirmatory.

### Implementation

- Functions in the notebook: `mutual_information`, `ranking`, `correlation_filter`, `variance_inflation`, `vif_prune`, `fit_filter`, `fit_model`, `inner_splits`, `choose_k`, `fit_pipeline`, `outer_fold`.
- A notebook cell asserts: that mutual information is unchanged by the order and the set of columns; that the filter returns the same survivors for any column order; that recomputing the scores on the survivors equals reusing them; that the top-k equals `SelectKBest` where scores are distinct; that ties follow the alphabetical rule; that VIF matches `statsmodels`; that a case with fewer survivors than a nominal k leaves that k unscored; that changing the held-out labels changes nothing in a fold.
- The bootstrap runs in parallel, with one seed per resample from `numpy.random.SeedSequence(42)`, so the result does not depend on the number of workers.
- Expected run time of the notebook is minutes, not seconds.

### Settings

Seed 42; AlphaMissense cutoff 0.564; ESM1b cutoff −7.5; excluded sources COSMIC; excluded significance VUS; 132 candidate columns; 27 discrete columns; mutual information with 3 neighbours; correlation cutoff 0.90; VIF ceiling 10, with 1e10 treated as infinite; k grid {1, 2, 3, 5, 8}; five inner folds, three if an inner test fold lacks a class or holds fewer than 3 positive positions; tie tolerance 1e-12; C 1.0; balanced class weights; five outer folds; 1,000 bootstrap resamples for coefficients and for correlations; held-out threshold 0.5; five calibration bins; ablation rule −0.02 and four folds; seed check with noise seeds 1 and 2.

### Already seen before this entry

- Every result of 2026-10-01, including the five-feature model's held-out performance, coefficients, SHAP values and ablation.
- The practice-run deck, the counts of variants by database and label, and the number of distinct values in each feature column.
- Feature-only previews with shuffled or synthetic labels, never the outcome:
  - the time one filter stage takes, and that about 67 of the 132 columns survive the correlation filter and about 54 the VIF step under shuffled or synthetic labels, so a k of 8 can be reached;
  - the comparison of the two estimators in the table above;
  - the spread of the continuous estimator across seeds on the 27 count columns;
  - the movement of scores when one call is made on the whole matrix.
- The tests listed above, run on synthetic labels with a planted link to two feature columns. They passed.

No model has been fitted to the cohort's outcome under this design.

## Results of the supervisor revisions, 2026-10-04

### Order of work

The design entry ("Supervisor revisions, 2026-10-04, design committed before fitting") was committed in `0646afa`. Before any model was fitted to the cohort's outcome, the functions of sections D and E were checked on synthetic data (random labels with a planted link to two columns), and the notebook's cells were run end to end once with the cohort's outcome and labels replaced by random ones, to find errors and time the cells. Nothing from that run is a result. The two cells that read the real labels in a new way (the percentages by source and the VUS calls) and the code that uses the outcome were then shown to the user, and run on approval. The first run stopped in B4 with a `NameError`, because `Markdown` was imported later in the notebook than the new cells used it. The import was moved to the setup cell and the notebook was run again. That run completed without errors in about nine and a half minutes on an 8-core machine. A warning that scikit-learn raises 240 times in the type check was then silenced with a filter limited to that message. The notebook was rebuilt from its cell files and run twice with the two commands in the README, the second time on the first run's output. The two runs left the same file, byte for byte, and no cell raised an error or wrote a warning. A full run takes about ten minutes. The numbers below are from the notebook as executed at `48ccda9`.

### Cohort and candidate features

The cohort is unchanged: 237 variants, 40 AM-direction and 197 ESM-direction, at 190 positions, 28 of them with an AM-direction variant. There are 132 candidate columns and no missing values. 47 were listed for review and 27 are estimated as discrete. With shuffled labels (60 draws of 190 rows with 32 positives) the discrete estimator scored the 20 reviewed columns with 11 to 25 values 3.5 times higher than the continuous estimator, columns with 6 to 10 values 1.4 times, 4 to 5 values 0.9 times and 2 to 3 values 0.4 times.

### G1, held-out performance

The pipeline's ROC-AUC is 0.648 ± 0.065 over the five test folds (0.639, 0.622, 0.638, 0.756, 0.583). The reference model, the five features of the 2026-10-01 entry on the same folds, gives 0.766 ± 0.115 (0.881, 0.781, 0.872, 0.667, 0.631), the numbers of that entry. The pipeline is higher in 1 of the five folds.

| Measure | Reference model | Pipeline |
|---|---|---|
| ROC-AUC (primary) | 0.766 ± 0.115 | 0.648 ± 0.065 |
| Average precision | 0.463 | 0.233 |
| MCC | 0.312 | 0.136 |
| Balanced accuracy | 0.698 | 0.590 |
| F1 | 0.443 | 0.326 |
| Precision | 0.329 | 0.228 |
| Sensitivity | 0.675 | 0.575 |
| Specificity | 0.721 | 0.604 |
| TP / FP / TN / FN | 27 / 55 / 142 / 13 | 23 / 78 / 119 / 17 |
| Brier score | 0.188 | 0.231 |
| Brier skill against the fold baseline | −0.339 | −0.646 |
| Mean predicted probability | 0.409 | 0.445 |

The prevalence is 0.169. The Brier score of the fold baseline is 0.140, and 0.140 with the pooled prevalence (descriptive only). The pipeline's mean predicted probability is 0.445. In the five bins of the reliability plot the share of AM-direction variants runs 0.083, 0.062, 0.234, 0.213, 0.255 against mean predictions of 0.171, 0.319, 0.457, 0.564, 0.720, with 3 to 12 AM-direction variants per bin. Nothing was recalibrated.

### Features and k

The folds chose k = 5, 8, 8, 8 and 8, with 3, 3, 3, 5 and 3 inner folds, and every k was feasible (the fewest survivors in a fold were 52). 17 different features were selected across the folds. `Demask_log2f_var` and `ANCHOR_score` were selected in all five, `MTR_score` and `Consurf_score` in four and `Envision_AA1_PSIC` and `Demask_entropy` in three. The mean Jaccard similarity between two folds' sets is 0.37 (range 0.18 to 0.60). Of the reference model's five features, `Consurf_score` and `MTR_score` were selected in four folds each and `DDmut_score`, `HH:1.50` and `Envision_deltavolume` in none.

### G2, coefficients

The final model, fitted to all 237 variants, chose k = 8 and selected `Demask_log2f_var` (−0.102), `HH:11.50` (−0.012), `ANCHOR_score` (−0.590), `MTR_score` (+0.365), `Demask_entropy` (−1.136), `Consurf_score` (+0.032), `PP:9.50` (+0.241) and `Envision_AA1_PSIC` (−0.957). All 1,000 bootstrap samples formed inner folds. The most often selected candidates were `ANCHOR_score` (81.1%), `Demask_log2f_var` (78.1%), `MTR_score` (62.5%), `Consurf_score` (53.7%), `Envision_AA1_PSIC` (46.6%), `Demask_entropy` (42.6%), `IUPRED_score` (38.7%) and `DDmut_score` (22.1%). `DDmut_score` was selected in 22.1% of the samples and its coefficient was negative in 100% of them, which is consistent with the predicted sign. The coefficient of `MTR_score` was positive in 81.0% of the samples that selected it and that of `Consurf_score` in 33.5%, against a predicted positive sign. These are exploratory ranges and shares. They are not selection-adjusted confidence intervals, and no coefficient is called clear.

### G3, SHAP

Pooled over the five fold models, with 0 where a model did not use a feature, the mean |SHAP| in log-odds is `ANCHOR_score` 0.585, `Demask_entropy` 0.555, `Envision_AA1_PSIC` 0.421, `MTR_score` 0.280, `Consurf_score` 0.139 and `IUPRED_score` 0.121. The values equal each coefficient times the variant's distance from the training-fold average (largest difference 0.0e+00).

### G4, ablation

Four features were selected in at least four folds. `ANCHOR_score` (−0.091 on average over the 5 folds that selected it, lower in 4) and `MTR_score` (−0.026 on average over the 4 folds that selected it, lower in 4) meet the rule. `Demask_log2f_var` (+0.019, lower in 0 of 5) and `Consurf_score` (−0.006, lower in 2 of 4) show no detectable contribution. Features selected in fewer than four folds are not assessable. Removing a feature from the candidate pool and rerunning the nested pipeline changes the mean ROC-AUC over all five folds by −0.151 (`ANCHOR_score`), +0.005 (`Demask_log2f_var`), −0.086 (`Consurf_score`) and −0.065 (`MTR_score`).

### G5, correlations with each tool's score

They use the 905 variants outside gnomAD, at 577 positions, with 95% intervals from 1,000 bootstrap samples of positions. They are exploratory.

| Feature | Selected in | ρ with AlphaMissense | ρ with ESM1b (negated) | Difference |
|---|---|---|---|---|
| `HH:11.50` | final model, 1 fold | +0.414 [+0.347, +0.484] | +0.349 [+0.276, +0.427] | +0.065 [−0.003, +0.129] |
| `PP:9.50` | final model, 1 fold | +0.488 [+0.424, +0.548] | +0.347 [+0.271, +0.418] | +0.141 [+0.078, +0.201] |
| `Envision_AA1_PSIC` | final model, 3 folds | +0.615 [+0.561, +0.663] | +0.547 [+0.489, +0.599] | +0.069 [+0.013, +0.122] |
| `Demask_log2f_var` | final model, 5 folds | −0.458 [−0.529, −0.386] | −0.474 [−0.535, −0.405] | +0.016 [−0.040, +0.071] |
| `Demask_entropy` | final model, 3 folds | −0.604 [−0.654, −0.547] | −0.475 [−0.535, −0.411] | −0.129 [−0.184, −0.074] |
| `Consurf_score` | final model, 4 folds | −0.593 [−0.645, −0.535] | −0.499 [−0.559, −0.438] | −0.094 [−0.152, −0.030] |
| `MTR_score` | final model, 4 folds | +0.030 [−0.052, +0.103] | +0.017 [−0.066, +0.097] | +0.013 [−0.059, +0.085] |
| `ANCHOR_score` | final model, 5 folds | −0.022 [−0.102, +0.056] | −0.058 [−0.139, +0.019] | +0.036 [−0.029, +0.098] |

### G6, the tie-breaking noise

| Seed | ROC-AUC | k in each fold | Mean Jaccard similarity with the first run's folds |
|---|---|---|---|
| 42 | 0.648 ± 0.065 | 5, 8, 8, 8, 8 | 1.000 |
| 1 | 0.658 ± 0.100 | 2, 8, 8, 8, 8 | 0.662 |
| 2 | 0.579 ± 0.121 | 8, 1, 8, 8, 8 | 0.626 |

### What the results support

- Chosen inside each training split, the features give a held-out ROC-AUC of 0.648 ± 0.065, above 0.5 in every fold and below the reference model's 0.766 ± 0.115 in four of the five folds. The two are not a contest between equals. The pipeline includes the choice of features and of k, and the reference features were fixed after an earlier analysis of the same data had been seen.
- The 2026-10-01 result that `DDmut_score` carries the model (G2, G3 and G4 of that entry) has no counterpart here. It is selected in 0 of the five folds and in 22.1% of the bootstrap samples, and the final model does not contain it.
- The selection is unstable: 17 different features in five folds, a mean Jaccard similarity of 0.37, and a mean ROC-AUC of 0.579 to 0.658 across three seeds for the tie-breaking noise.
- The probabilities are not calibrated (Brier score 0.231 against 0.140 for the fold baseline). That says nothing about how well the model ranks.
- `ANCHOR_score` and `MTR_score` meet the ablation rule. Four features were selected in enough folds to be assessed, and the rule cannot be applied to the others.
- Agreement of a bootstrap sign share with a predicted sign is consistent with the prediction. It is not confirmation, and no sign is called clear.

### Compared with the 2026-10-01 entry

| Quantity | 2026-10-01, five features chosen once | This revision, features chosen in each training split |
|---|---|---|
| Features | `DDmut_score`, `Consurf_score`, `MTR_score`, `HH:1.50`, `Envision_deltavolume` | 17 different features in five folds; 8 in the final model |
| ROC-AUC, mean ± SD | 0.766 ± 0.115 | 0.648 ± 0.065 |
| ROC-AUC by fold | 0.881, 0.781, 0.872, 0.667, 0.631 | 0.639, 0.622, 0.638, 0.756, 0.583 |
| Average precision (prevalence 0.169) | 0.463 | 0.233 |
| TP / FP / TN / FN | 27 / 55 / 142 / 13 | 23 / 78 / 119 / 17 |
| Brier score | not reported | 0.231 (fold baseline 0.140) |
| `DDmut_score` | G2 −1.118 [−1.791, −0.617]; mean \|SHAP\| 0.905; removed: −0.179, lower in 5 of 5 folds | selected in 0 of 5 folds and 22.1% of bootstrap samples; not in the final model |

The reference model in the notebook reproduces the first column exactly (section G1), so the comparison above is between the same five folds.

### H, ECD1, post hoc

Unchanged: 35 of the 40 AM-direction variants, and 23 of ECD1's 52 positions against 5 of the 138 elsewhere.

### B, added context outside the design

The percentages by source and label are in B4. 1,803 benign labels: gnomAD 1,743 (96.7%), ClinVar 26, LOVD 20, Cornelis et al., 2022 14. Of the 812 VUS, 229 (28.2%) are called pathogenic by exactly one tool.

## Where the reference features fell, 2026-10-04, written before it runs

This entry fixes a table that section G1 of the notebook will gain, before the cell is added or run. The table is post hoc. It was prompted by a result already seen in "Results of the supervisor revisions, 2026-10-04": `DDmut_score`, the feature that carried the five-feature model of 2026-10-01, is selected in none of the five folds, and `HH:1.50` and `Envision_deltavolume` are not selected either. The notebook labels the table as written after the selection results had been seen, and nothing in it is confirmatory or pre-registered.

### What the table shows

For each outer fold and each of the reference model's five features:

- the feature's rank by mutual information among the columns that fold's pipeline could use, and its mutual information;
- what happened to it: its place among the survivors, or removal by the correlation filter (with the higher-ranked feature it was a near copy of, and their \|r\|), or removal by the VIF step;
- the fold's k, and whether the feature was selected, which needs it to be among the first k survivors.

A sentence written from the same table names the reference features selected in no fold.

### How

Nothing is fitted. The table reads the mutual information scores, the survivors and k that section E already computed for each fold. The correlation filter is rerun on each fold's training rows and ranking only to see which step removed a feature and which feature it was a near copy of.

### Not done

No change to the pipeline, to k, to the candidate set or to any earlier result because of what the table shows. No test, p-value or interval. No explanation of why a feature ranks where it does: the table says where a feature stood and what happened to it.

### Already seen

From "Results of the supervisor revisions, 2026-10-04": which reference features were selected in which folds (`Consurf_score` and `MTR_score` in four folds each, the other three in none) and the k of each fold. The ranks, the mutual information scores and what removed a feature have not been seen. The cell was run once on a synthetic outcome and synthetic labels to check that it runs, and that output is not a result.

## Results of the reference-feature table, 2026-10-04

### Order of work

The design entry ("Where the reference features fell, 2026-10-04, written before it runs") was committed in `c8afb46`. The cell was then added to section G1, and the notebook was rebuilt and run twice with the two commands in the README, the second time on the first run's output. The two runs left the same file, byte for byte, and no cell raised an error or wrote a warning. Every table of the earlier results entry still matches the notebook's output. The numbers below are from the notebook as executed at `8a42dc1`.

### The table

For each reference feature, its rank by mutual information in each of the five folds among the columns that fold's pipeline could use, and what happened to it: its place among the survivors (a number), or removal by the correlation filter (corr) or the VIF step (VIF). The folds' k were 5, 8, 8, 8, 8.

| Feature | Rank by mutual information, folds 1 to 5 | Fate, folds 1 to 5 | Selected in |
|---|---|---|---|
| `DDmut_score` | 75, 74, 80, 24, 77 | 15, 13, 15, 9, 14 | no fold |
| `Consurf_score` | 15, 8, 2, 17, 18 | 6, 5, 2, 7, 7 | folds 2, 3, 4, 5 |
| `MTR_score` | 20, 12, 4, 15, 13 | 7, 6, 3, 5, 6 | folds 2, 3, 4, 5 |
| `HH:1.50` | 81, 66, 69, 93, 82 | 17, 9, 12, 22, 18 | no fold |
| `Envision_deltavolume` | 98, 79, 92, 66, 81 | VIF, VIF, VIF, VIF, 17 | no fold |

### What it shows

- `DDmut_score` was kept by both filters in every fold. It was left out because it fell outside the first k: it ranked 24th to 80th by mutual information, and k was 5 or 8.
- `HH:1.50` was kept by both filters in every fold too, and ranked 66th to 93rd.
- `Envision_deltavolume` was removed by the VIF step in four folds (1, 2, 3, 4) and was not selected in the other.
- `Consurf_score` and `MTR_score` ranked 2nd to 20th. They were selected in folds 2, 3, 4, 5 and not in the fold where k was 5, where they were survivors 6 and 7.
- The table describes what the pipeline did. Nothing was changed because of it. The deck and its speaker notes now say that the destabilisation result is not reproduced, and give the ranks, where they had said it was not supported.

## Calibration moved from the disagreement model to the two tools, 2026-10-05, design committed before running

The supervisor replied that calibration analysis is only relevant to a variant effect predictor, and that the disagreement model is not one. This entry moves the Brier score and the reliability plot from the disagreement model, where "Supervisor revisions, 2026-10-04, design committed before fitting" put them, to AlphaMissense and ESM1b against the database labels. It is committed before the new cells are added or run. The older entries are not edited. Nothing here changes the cohort, the outcome, the cutoffs or the model.

### Removed for the disagreement model

The Brier score, its fold-wise baseline and Brier skill, the mean predicted probability and the reliability plot, with the two Background paragraphs on them in section F, the performance rows and the calibration cells of section G1, the paragraph on probabilities in section I, and the sentence in section E that pointed to section G for the calibration. The Brier figures in "Results of the supervisor revisions, 2026-10-04" were produced by the notebook at `48ccda9` and `8a42dc1`. The notebook after this change no longer reproduces them, and they stay in that entry as a record of that run. The pipeline's probabilities are still shifted by the balanced class weights, as section E says. They are no longer examined.

### Added: section G7, the two tools against the labels

The variants are the 2,648 left after COSMIC and VUS are removed (B4), concordant or not. The outcome is the database label, pathogenic = 1 and benign = 0. It is not the direction of disagreement.

- Scores: AlphaMissense as released, which is released as an approximate probability of pathogenicity; AlphaMissense after a logistic recalibration; and ESM1b after the same recalibration. ESM1b's score is a log-likelihood ratio with no probability scale, so it is not scored as released.
- Recalibration: the score is standardised, then fitted with the logistic regression of section E (`C=1.0`, `l1_ratio=0`) on that one feature, with no class weights because they would shift the probabilities. The folds are five `StratifiedGroupKFold` folds grouped by residue position, seed 42, so each variant's probability comes from a fit that did not see its position. The documentation of the installed scikit-learn (1.9.1) describes a logistic regression of this kind as Platt's method. The supervisor named the two tools as the target and did not specify a mapping, so the logistic recalibration is a design choice made here, with the scores used as released and the fitted slope carrying ESM1b's direction.
- Baseline: for each test fold, the share labelled pathogenic in its training folds. Brier skill is one minus a score's Brier score divided by the baseline's.
- Measures: the Brier score, Brier skill and mean predicted probability of each of the three probabilities; a reliability table with ten bins of equal width, giving the number of variants in each, checked against `sklearn.calibration.calibration_curve`; and a figure with the three reliability curves and the distribution of the predictions.
- The caveat, written from the counts: the share of benign labels that come from gnomAD, that AlphaMissense was fine-tuned on population data, that ESM1b's probabilities come from a mapping fitted to this dataset, and that none of this shows which tool is right.

### Not done

No change to the cutoffs or the calls. No isotonic regression, temperature scaling or published ClinGen mapping. No decision threshold chosen from the probabilities. No test or interval on the Brier scores. No claim about which tool is better, and no Brier score for the disagreement model. The recalibrated probabilities are used nowhere else in the notebook.

### Already seen

Section B6's counts for each tool's calls against the labels (sensitivity, specificity, precision, MCC and F1), and that 97% of the benign labels come from gnomAD. Not seen: any Brier score, reliability table or recalibration of the tools. The cells were run once on a synthetic outcome and synthetic labels to check that they run, and that output is not a result.

## Results of the tool calibration, 2026-10-05

### Order of work

The design entry ("Calibration moved from the disagreement model to the two tools, 2026-10-05, design committed before running") was committed in `1315fad`. The cells were then added to the notebook, which was run twice with the two commands in the README, the second time on the first run's output. The two runs left the same file, byte for byte, and no cell raised an error or wrote a warning. The cells had been run once before on a synthetic outcome and synthetic labels, to check that they run. The numbers below are from the notebook as executed at `40d3c23`. That notebook no longer holds the disagreement model's Brier score and reliability plot, so it does not reproduce the figures of "Results of the supervisor revisions, 2026-10-04" for them. Those figures stay in that entry as a record of the run at `48ccda9`.

### The three probabilities

The variants are the 2,648 left after B4, 845 labelled pathogenic and 1,803 benign, so 32% are pathogenic. The Brier score of the baseline is 0.217.

| Probability | Brier score | Brier skill | Mean predicted probability |
|---|---|---|---|
| AlphaMissense, as released | 0.182 | 0.165 | 0.405 |
| AlphaMissense, recalibrated | 0.166 | 0.234 | 0.319 |
| ESM1b, recalibrated | 0.178 | 0.182 | 0.319 |

### Reliability

For each of the ten bins of equal width, the number of variants, the number labelled pathogenic, the mean predicted probability and the share labelled pathogenic. Bins that no variant falls in are not listed.

AlphaMissense, as released:

| Bin | Variants | Labelled pathogenic | Mean predicted probability | Share labelled pathogenic |
|---|---|---|---|---|
| 0.0 to 0.1 | 551 | 38 | 0.079 | 0.069 |
| 0.1 to 0.2 | 606 | 76 | 0.140 | 0.125 |
| 0.2 to 0.3 | 230 | 57 | 0.244 | 0.248 |
| 0.3 to 0.4 | 163 | 59 | 0.348 | 0.362 |
| 0.4 to 0.5 | 148 | 53 | 0.447 | 0.358 |
| 0.5 to 0.6 | 131 | 46 | 0.551 | 0.351 |
| 0.6 to 0.7 | 126 | 72 | 0.651 | 0.571 |
| 0.7 to 0.8 | 150 | 83 | 0.751 | 0.553 |
| 0.8 to 0.9 | 206 | 125 | 0.856 | 0.607 |
| 0.9 to 1.0 | 337 | 236 | 0.955 | 0.700 |

AlphaMissense, recalibrated:

| Bin | Variants | Labelled pathogenic | Mean predicted probability | Share labelled pathogenic |
|---|---|---|---|---|
| 0.0 to 0.1 | 2 | 0 | 0.100 | 0.000 |
| 0.1 to 0.2 | 1351 | 164 | 0.133 | 0.121 |
| 0.2 to 0.3 | 254 | 84 | 0.248 | 0.331 |
| 0.3 to 0.4 | 169 | 59 | 0.349 | 0.349 |
| 0.4 to 0.5 | 150 | 80 | 0.450 | 0.533 |
| 0.5 to 0.6 | 171 | 91 | 0.552 | 0.532 |
| 0.6 to 0.7 | 288 | 185 | 0.659 | 0.642 |
| 0.7 to 0.8 | 263 | 182 | 0.730 | 0.692 |

ESM1b, recalibrated:

| Bin | Variants | Labelled pathogenic | Mean predicted probability | Share labelled pathogenic |
|---|---|---|---|---|
| 0.0 to 0.1 | 350 | 22 | 0.076 | 0.063 |
| 0.1 to 0.2 | 648 | 94 | 0.141 | 0.145 |
| 0.2 to 0.3 | 362 | 80 | 0.249 | 0.221 |
| 0.3 to 0.4 | 384 | 148 | 0.349 | 0.385 |
| 0.4 to 0.5 | 344 | 156 | 0.449 | 0.453 |
| 0.5 to 0.6 | 255 | 148 | 0.548 | 0.580 |
| 0.6 to 0.7 | 198 | 122 | 0.645 | 0.616 |
| 0.7 to 0.8 | 84 | 57 | 0.743 | 0.679 |
| 0.8 to 0.9 | 23 | 18 | 0.834 | 0.783 |

### What it shows

- The Brier score is lowest for AlphaMissense, recalibrated (0.166) and highest for AlphaMissense, as released (0.182). All three are below the baseline's 0.217. The differences between the tools are described, not tested.
- AlphaMissense as released has a Brier score of 0.182 and a Brier skill of 0.165. After the logistic recalibration they are 0.166 and 0.234, so the recalibration lowers the Brier score by 0.016.
- 97% of the benign labels come from gnomAD, and AlphaMissense was fine-tuned on population data. ESM1b's probabilities come from a mapping fitted to this dataset, so they show how well its score can be read as a probability here, and not that its released score is calibrated. None of this shows which tool is right.

## Self-contained notebook text and a repair of the VIF fallback, 2026-10-05, design committed before running

A review of the notebook and the deck found a defect in the VIF step, text in the notebook that describes earlier versions of the analysis and so reads as history to a reader who has not seen them, and a justification for the comparison model that does not hold. This entry fixes the changes before the notebook is edited or run. It changes no cohort, outcome, cutoff, candidate, fold, seed, threshold, grid of k or model setting, and it leaves section G7 alone. The older entries are not edited.

### The VIF fallback

`variance_inflation` takes every VIF from the inverse of the correlation matrix. If the inversion raises `LinAlgError`, it returns infinity for every column, and `vif_prune` then drops the lowest-ranked column, which can be unrelated to the dependence. The repair returns, in that case, the VIF of each column by the regression definition (`vif_by_regression`) with the same threshold for infinity, so that only the columns exactly explained by the others are infinite. The checks gain a matrix whose inversion fails, with an unrelated column, and assert that the unrelated column is kept. A re-execution of the main nested evaluation with a counter recorded 268 calls to the function and no failed inversion; the bootstrap and the seed check were not counted. The repair is expected to change no reported number. That is tested by comparing every output of the rerun with the notebook at `40d3c23`.

### Text that describes earlier versions

The notebook is rewritten to describe the analysis as it stands. Removed: the comparison model of five features, its construction (section D), its fits and its column in the performance table (sections E and G1), the table of where its features fell, the sentences that say the design was fixed after an earlier analysis, and the pointer in the opening cell to the analysis's history. Kept, in words that refer only to this dataset: that ECD1 was identified by exploratory inspection of the data and is post hoc; that the expected directions of four coefficients came from biophysical reasoning and exploratory inspection of the same data, so agreement with them is not a test; and that independent validation is needed. The record of the comparison stays in the older entries of this file.

### The trace of DDmut_score

The table of rank by mutual information, fate in the filters, k and selection in each fold is kept for `DDmut_score` alone, as an audit of the current selection. It reads the same fold results and fits nothing. The text says what the procedure did, and that this does not establish whether destabilisation is related to the direction of disagreement.

### Other wording and checks

- The VIF background no longer says that the VIF multiplies the variance of a coefficient in this penalised logistic model, and `vif_prune` no longer says that only exact collinearity gives equal highest values.
- B4 explains the exclusion of VUS as the chosen scope of the cohort.
- The notebook says that the first k survivors are kept in mutual-information order with the alphabetical tie rule, that the documentation of `SelectKBest` leaves the handling of ties unspecified, and that the check against `SelectKBest` is kept.
- `choose_k` stops with a clear message if no value of k is feasible, and the joins assert unique keys and complete scores. Neither changes a result.
- Section F says that the Brier score and the reliability plot are given for the two tools because this study assesses calibration for the variant effect predictors, with no claim about other models.

### How it is run

The rewritten notebook is built and run on a copy, with copies of the three input files. The committed notebook is replaced only after the outputs of the copy have been compared with it by analysis section, separating the removals described above from any change to a reported result of the current model.

### Not done

No change to the selection steps, the thresholds, the grid of k, the folds, the seeds, C, the class weights, the candidate set, the cohort, the outcome or section G7. No new analysis. The seed check and the pool-level ablation stay. `SelectKBest` is not substituted.

### Already seen

The results of the notebook at `40d3c23`; the behaviour of the VIF functions on synthetic matrices; and the absence of a failed inversion in the main nested evaluation. Not seen: any output of the rewritten notebook.

## Joint subset and model search, ECD1 as a candidate, family ablation and raw tool ranking, 2026-10-07, specification written before the run and recorded after it

Later instructions from the supervisor, relayed to the author by 2026-10-07, replaced parts of the design in "Supervisor revisions, 2026-10-04, design committed before fitting". They asked for a comparison of L1, L2, elastic-net and unpenalised logistic regression, an investigation of history-based feature selection, ECD1 membership as an eligible predictor, ablation by biological family, a fuller reading of the SHAP plot, and raw-score ROC and precision-recall curves for the two tools in place of the Brier score and calibration of "Calibration moved from the disagreement model to the two tools, 2026-10-05, design committed before running".

The specification was written on 2026-10-07 before any fit. `revision_planning_2026-10-05/design_stage_2026-10-07/ANALYSIS_SPEC.md` has a file time of 01:20, the module that implements it 09:27 and the saved fits 09:31 to 09:45. It was not committed before the run. This entry therefore lacks the property that the entries titled "design committed before running" have. It records the design afterwards, from that file, and the settings recorded for the run (`results/RUN_MANIFEST.json`) agree with it. The code, the saved fits and the report were committed in `738a5ae`.

### What it replaces

- The choice of features. The earlier design ranked the 132 candidates by mutual information inside each training set, filtered them by correlation and VIF, and kept the first k. The new design searches over subsets of 1, 2, 3, 5 or 8 of 133 candidates. The correlation and VIF filters act inside each proposed subset, and mutual information only decides which of two correlated inputs is kept first. It is no longer a shortlist.
- The model. L2 logistic regression with C = 1 becomes ten configurations, chosen together with the subset.
- The candidates. `ECD1_membership` is added to the 132 numeric columns. ECD1 was identified by looking at where the AlphaMissense-only variants of this dataset fall ("ECD1, a post hoc description, 2026-10-01, written before it runs"), so its inclusion is informed by the same data that the models are evaluated on.
- The ablation. Removing single features becomes removing whole families.
- The two tools against the labels. The logistic recalibration, the Brier score and the reliability plot become ROC-AUC and average precision of the raw scores.
- The uncertainty. The bootstrap that repeated the whole selection, with its selection frequencies, sign shares and percentile ranges for coefficients, is not repeated. Ranges for performance are taken from the saved held-out predictions with the predictions held fixed.

### The candidates

133 columns: the 132 numeric feature columns of `ABCA4_mutations_annotated_with_features.csv` and `ECD1_membership`, which is 1 for residues 43 to 646 of the canonical ABCA4 sequence (UniProt P78363) and 0 elsewhere, both ends included, from the cached UniProt annotation. ECD1 is eligible and is not forced into any fit. Not candidates: `Variant`, `Significance`, `Source`, `Annotation`, `Position`, the AlphaMissense and ESM1b scores and calls, and the outcome.

Seven families partition the candidates. They were assigned from column names and meanings before any fit: structural environment and stability (105 columns), amino-acid physicochemical properties (17), evolutionary sequence context (6), predicted disorder and binding (2), empirical substitution effects (1), human population constraint (1) and domain membership (1).

### Inside every training set

Everything below is fitted on the training rows only.

1. Missing values are filled with the training medians. Columns that are all missing, constant or not finite are dropped.
2. Mutual information with the outcome is estimated one column at a time (`mutual_info_classif`, three neighbours, seed 42). The 27 named small-count columns and ECD1 are treated as discrete.
3. For a proposed subset, its usable columns are ordered by mutual information, ties by name with case ignored. A column is kept only if its absolute Pearson correlation with every column already kept is below 0.90.
4. While the highest VIF exceeds 10, the one column with the highest VIF is removed (a tie removes the later column in that order) and the VIFs are recalculated. The intercept is not a candidate. If the correlation matrix cannot be inverted, each VIF comes from its own regression, so that only columns the others explain exactly are infinite.
5. The kept columns are standardised and the logistic regression is fitted. If every proposed column is unusable, the model predicts a constant and its ROC-AUC is 0.5.

### The search

A search over masks of the candidates, bounded in advance. Each of the 133 columns is scored alone. Then 40 multi-column masks are scored, with sizes cycling through 2, 3, 5 and 8. Then come four rounds in which a random forest (100 trees, depth 5, at least 2 samples per leaf) trained on the masks already scored ranks 500 random proposals, and the ten best unevaluated masks are scored. A search scores at most 133 + 40 + 4 × 10 = 213 masks. The forest is a search device and not the model of the outcome. A mask's score is its best mean inner ROC-AUC over the ten configurations. There is no early stopping and no restart, and the search is not extended after the results are seen. The history starts again for each outer training set, each family removal and the final fit. The seed is 42.

### The models

Ten configurations, all with balanced class weights, an unpenalised intercept, `max_iter=10000`, `tol=1e-6` and seed 42: L1 (solver saga), L2 (lbfgs) and elastic net (saga, `l1_ratio=0.5`), each at C = 0.1, 1 and 10, and an unpenalised model (lbfgs, C = infinity). A fit that does not converge, raises an error or gives a coefficient or prediction that is not finite is a failed fit, and the candidate it belongs to is not scored. No solver or C is changed after a failure.

### Selection and evaluation

Five outer folds (`StratifiedGroupKFold`, seed 42, grouped by residue position). Inside each outer training set, five inner folds grouped by position if every inner part holds both classes and every validation part holds at least three AlphaMissense-only positions, otherwise three. A subset and a configuration are chosen together by the highest mean inner ROC-AUC, computed from `predict_proba`. Scores within 1e-12 of the best go to the smaller subset, then to the order L2, elastic net, L1, unpenalised, then to the smaller C. This joint choice is the primary result. The best subset for each penalty is also taken from the same search histories and evaluated on the same outer folds. Those four rows are descriptive, and the outer scores do not choose a penalty. The chosen subset and configuration are refitted on the outer training set and scored on its held-out positions.

The measures are ROC-AUC per fold (mean and sample SD), average precision from the pooled held-out probabilities beside the prevalence, and precision, sensitivity, specificity, F1, MCC and balanced accuracy from the pooled calls at 0.5. A separate search on all 237 variants gives the final model. It has no evaluation estimate.

### Descriptive analyses

- Held-out SHAP. Each fold's model explains its own held-out fold, with that fold's training rows as the background. An input the model did not use contributes zero.
- Family ablation. The candidates of one family are removed and the whole nested search is repeated on the same outer folds. The difference in ROC-AUC (reduced minus complete) is reported per fold with its mean and SD, with the change in average precision. No verdict such as "no detectable contribution" is given.
- Ranges from the held-out predictions. 1,000 resamples of residue positions (seed 42) of the saved out-of-fold predictions, for each procedure, each family removal and the paired differences. The predictions are held fixed, so the ranges leave out refitting and selection. They are not confidence intervals and are not used to declare a winner.
- The two tools against the reference labels. ROC-AUC and average precision of the raw AlphaMissense score and of the negated raw ESM1b score on the 2,648 labelled variants. No mapping is fitted.

### Not done

No change to the cohort, the outcome, the cutoffs, the folds or the seed. No search over seeds, no larger search budget and no extension of the search after the results are seen. No repeat of the ablation of single features of the earlier notebook, including `DDmut_score`. No bootstrap that repeats the whole search, so no interval for a coefficient and no selection frequency from resamples. No Brier score, reliability plot or fitted mapping from a score to a probability.

### Already seen

The results of the earlier design (ROC-AUC 0.648 ± 0.065 for the mutual-information top-k pipeline), and the counts that put 35 of the 40 AlphaMissense-only variants, at 23 of the 28 positions, in ECD1, which is why ECD1 is a candidate. The selector and the grid of C were open choices when the specification was written. It records the search above and C of 0.1, 1 and 10 as recommended defaults, and the run used them. Not seen: any output of the new procedure.

## Results of the joint subset and model search, 2026-10-07

### Order of work

The specification of "Joint subset and model search, ECD1 as a candidate, family ablation and raw tool ranking, 2026-10-07, specification written before the run and recorded after it" was followed by the code, which was run on 2026-10-07 (the saved fits are dated 09:31 to 09:45) with the settings in `results/RUN_MANIFEST.json`. The notebook `ABCA4_discordance_analysis_reviewable.ipynb` holds the scientific functions inline, checks the saved fits against their hashes and rebuilds the report from them. It was committed with the saved fits and the report in `738a5ae`. The numbers below are those of the tables in `revision_planning_2026-10-05/implementation_2026-10-07/report/` at that commit. The checks reported with the delivery are listed in `deliverables/START_HERE.md`; they were not repeated for this entry. The cohort is the one of the earlier entries: 237 variants at 190 positions, 40 AlphaMissense-only variants at 28 positions and 197 ESM1b-only variants.

### Held-out performance

Joint selection: mean ROC-AUC 0.833 (SD 0.090); the five folds scored 0.745, 0.978, 0.798, 0.853, 0.788. Average precision 0.559 against a prevalence of 0.169. At 0.5 the pooled calls gave TP 35, FP 33, TN 164 and FN 5, with:

| Measure | Joint selection |
|---|---|
| Precision | 0.515 |
| Sensitivity | 0.875 |
| Specificity | 0.832 |
| F1 | 0.648 |
| MCC | 0.586 |
| Balanced accuracy | 0.854 |

The same search histories give the best subset for each penalty. These rows are descriptive.

| Procedure | ROC-AUC, mean ± SD | Average precision |
|---|---|---|
| Joint selection | 0.833 ± 0.090 | 0.559 |
| L1 only | 0.833 ± 0.090 | 0.548 |
| L2 only | 0.816 ± 0.062 | 0.541 |
| Elastic net only | 0.833 ± 0.090 | 0.555 |
| Unpenalised only | 0.797 ± 0.054 | 0.492 |

On the same cohort and folds the earlier design gave a ROC-AUC of 0.648 ± 0.065. The two differ in the candidates, the search and the models, and this entry does not attribute the difference to any one of them.

### What each fold chose

| Fold | Configuration | C | Inner ROC-AUC | Outer ROC-AUC | Proposed / retained / active inputs |
|---|---|---|---|---|---|
| 1 | elastic net | 1 | 0.891 | 0.745 | 3 / 3 / 3 |
| 2 | L1 | 0.1 | 0.875 | 0.978 | 8 / 8 / 2 |
| 3 | L1 | 0.1 | 0.916 | 0.798 | 8 / 8 / 3 |
| 4 | L2 | 0.1 | 0.910 | 0.853 | 5 / 5 / 5 |
| 5 | L2 | 1 | 0.926 | 0.788 | 5 / 5 / 5 |

Retained inputs are those that passed the correlation and VIF filters. Active inputs have a nonzero coefficient. Across the five folds, 20 different inputs were retained, and the mean pairwise Jaccard similarity of the retained sets is 0.21.

`ECD1_membership` ranked 3, 13, 8, 1, 3 by mutual information in the five folds. It was retained and active in all five, with a positive coefficient of 1.03 to 1.68 per training SD. `DDmut_score` ranked 76, 75, 81, 25, 78. It was retained and active in fold 2 only, with a coefficient of −0.48 per training SD.

### The separate full-cohort fit

Elastic net, C = 1, `l1_ratio=0.5`. Five inputs were retained (ECD1_membership, Don, VDWClash, d_Proximal, d_MetalSulphur-PI) and four have nonzero coefficients (per training SD): ECD1_membership 1.71, Don −0.93, VDWClash 0.55, d_Proximal 0.49. d_MetalSulphur-PI is retained with a coefficient of zero. This fit has no evaluation estimate.

### Family ablation

The complete set scored 0.833. Each row removes one family and repeats the whole nested search. The difference is reduced minus complete.

| Family removed | Candidates removed | Reduced ROC-AUC | Mean difference | SD of the five fold differences | Reduced average precision |
|---|---|---|---|---|---|
| Domain membership | 1 | 0.760 | −0.072 | 0.169 | 0.549 |
| Empirical substitution effects | 1 | 0.852 | +0.019 | 0.087 | 0.598 |
| Evolutionary sequence context | 6 | 0.852 | +0.019 | 0.071 | 0.599 |
| Human population constraint | 1 | 0.859 | +0.027 | 0.081 | 0.636 |
| Predicted disorder and binding | 2 | 0.861 | +0.028 | 0.064 | 0.570 |
| Structural environment and stability | 105 | 0.876 | +0.043 | 0.039 | 0.572 |
| Amino-acid physicochemical properties | 17 | 0.882 | +0.049 | 0.070 | 0.620 |

The differences by fold when the domain family was removed were: fold 1 +0.145, fold 2 −0.166, fold 3 +0.067, fold 4 −0.247, fold 5 −0.160.

### Ranges that hold the predictions fixed

1,000 resamples of residue positions of the saved held-out predictions, 2.5th to 97.5th percentile. They leave out refitting and selection.

- Joint selection: ROC-AUC 0.719 to 0.900; average precision 0.306 to 0.749.
- Without the domain family minus joint selection, ROC-AUC: −0.162 to +0.037.
- Without the amino-acid physicochemical family minus joint selection, ROC-AUC: +0.005 to +0.101.

### Held-out SHAP

Mean absolute SHAP value over all 237 held-out variants, in log-odds of the AlphaMissense-only direction. Positive values favour that direction.

| Input | Family | Folds with a nonzero coefficient | Mean absolute SHAP |
|---|---|---|---|
| ECD1_membership | Domain membership | 5 | 1.222 |
| HP:7.00 | Structural environment and stability | 2 | 0.112 |
| Aro | Amino-acid physicochemical properties | 2 | 0.087 |
| DDmut_score | Structural environment and stability | 1 | 0.083 |
| d_Covalent | Structural environment and stability | 2 | 0.058 |

### The two tools against the reference labels

The 2,648 labelled variants, 845 labelled pathogenic (prevalence 0.319). Raw scores, with ESM1b negated so that a higher score means more likely pathogenic.

| Tool | ROC-AUC | Average precision |
|---|---|---|
| AlphaMissense | 0.799 | 0.622 |
| ESM1b | 0.764 | 0.576 |

### What it shows

- The held-out ROC-AUC is 0.833 with a fold SD of 0.090. The folds run from 0.745 to 0.978 and each holds few AlphaMissense-only variants, so the mean is imprecise. At 0.5, 35 of the 40 AlphaMissense-only variants and 164 of the 197 ESM1b-only variants are called correctly.
- The four penalty rows lie between 0.797 and 0.833. They share search histories, their differences are small against the fold SD, and no penalty is chosen from them.
- ECD1 is the one input in every fold's model. Its mean absolute SHAP value is 1.22, about 11 times that of the next input. Removing it lowers the mean ROC-AUC by 0.072 (to 0.760), but the range of that difference with the predictions held fixed runs from −0.162 to +0.037, which leaves out the search, and the model without ECD1 scored higher in folds 1 and 3. The fitted models rely on ECD1, and these data do not show that held-out discrimination needs it.
- Removing any one of the other six families raised the mean ROC-AUC (by 0.019 to 0.049). That does not show that those features are harmful or irrelevant: the search re-selects, the families differ greatly in size and inputs can stand in for one another.
- Apart from ECD1 the retained inputs change from fold to fold. `DDmut_score` was in the chosen subset of one fold only, where it was retained and active.
- ECD1 was identified by looking at this dataset, so everything about it is exploratory. Position-grouped nested cross-validation keeps held-out positions out of every fit, but it cannot undo a choice that was informed by the same data. Independent variants are needed.
- The scores of the two tools describe these reference labels, 97% of whose benign labels come from gnomAD, and say nothing about which tool is right.

## Outcome of the VIF repair and the self-contained notebook text, 2026-10-05, not installed

The entry "Self-contained notebook text and a repair of the VIF fallback, 2026-10-05, design committed before running" (`03c1bae`) planned a rewrite of the notebook at the root of the repository. The rewrite was built and run on a copy that was not committed. Two runs of the copy left the same file, and every code cell whose source was unchanged gave the same output as the notebook at `40d3c23`, so the repair changed no number reported there. The copy was not installed, because the design of "Joint subset and model search, ECD1 as a candidate, family ablation and raw tool ranking, 2026-10-07, specification written before the run and recorded after it" replaced the selection that the root notebook implements. The root notebook stays at `40d3c23` as the record of the earlier design and still holds the old fallback.

The notebook of the new design has its own handling of a singular correlation matrix, covered by synthetic tests. A re-run of the earlier pipeline with the repaired filters on the same cohort and outer folds gave a ROC-AUC of 0.647700 ± 0.064808 and an average precision of 0.232851 (`deliverables/PRIVATE_COMPARISON.md` at `738a5ae`). These round to the values recorded at `40d3c23`, 0.648 ± 0.065 and 0.233.

## AlphaMissense boundary check, 2026-10-09

The analysis calls AlphaMissense pathogenic at a stored score of 0.564 or more. The developers' README defines likely pathogenic as a score above 0.564. A read-only check (`revision_notes/am_boundary_check/`) compared the analysis's call with the released `am_class` for all 3,915 annotated variants and found no difference. No annotated variant has a stored score of exactly 0.564, so the two rules give the same calls; the seven substitutions stored at 0.564 are not in the annotated data. Cohort counts are unchanged: 2,648 labelled, 740 discordant, and 237 primary at 190 positions, 40 of them AM-direction at 28 positions. No model was rerun.

## AlphaMissense against VESM, 2026-10-12 to 2026-10-14, recorded after the runs

After the presentation of the ESM1b analysis, the author kept that analysis unchanged (tag `esm1b-final`, `82c3911`) and repeated it with VESM in place of ESM1b (`0e681d9`). This entry records that work after it was run; no specification was written before the runs.

VESM-3B scores (Dinh et al. 2026) were taken from MissenseDB v2.0 and match the authors' own scores for all 43,187 ABCA4 substitutions. Everything except the comparator is as in "Joint subset and model search, ECD1 as a candidate, family ablation and raw tool ranking, 2026-10-07, specification written before the run and recorded after it": cohort rules, candidates, search, models, folds, seeds and measures.

VESM has no published cutoff on the raw score. Two cutoffs were run, in this order:

1. 2026-10-12: −6.72, at which VESM calls as many of the 2,648 labelled variants pathogenic as ESM1b does at −7.5. Primary cohort 243 variants at 194 positions, 32 AlphaMissense-only. Mean held-out ROC-AUC 0.768 (SD 0.132), average precision 0.315 against a prevalence of 0.132. Kept as a sensitivity analysis in `results_vesm_ratematched/`.
2. 2026-10-14: −8.389, where the logistic calibration released with the authors' VESM-Variants viewer (coefficient −0.6805, intercept −5.7086) reaches 0.5. It replaced the first cutoff as the main one because it comes from the tool's developers and does not depend on ESM1b. The choice was made after the first run's results had been seen. Primary cohort 207 variants at 168 positions, 79 AlphaMissense-only and 128 VESM-only. Mean held-out ROC-AUC 0.830 (SD 0.092), average precision 0.777 against a prevalence of 0.382. ECD1 membership was retained in four of five folds, always with a positive coefficient. Used alone, it gave a ROC-AUC of 0.719 and an average precision of 0.578.

## Extended candidates: regions, 3D tolerance and cryo-EM structure features, 2026-10-15, design written before running

A secondary analysis on the AlphaMissense against VESM cohort at −8.389 adds candidate features describing where a residue lies, how tolerant its 3D neighbourhood is of missense variation, and what the experimental structures show about it. It does not replace the analysis of "AlphaMissense against VESM, 2026-10-12 to 2026-10-14, recorded after the runs", which stays the primary result. The two are reported side by side, and neither is chosen over the other by its held-out scores.

### Why, and what was already seen

After the presentation the questions were why ECD1 marks AlphaMissense-only calls, why ECD2 does not, and what the bound and unbound structures show. The supervisor recommended 3D MTR. When this entry was written, the following had been seen:

- every result of the ESM1b and VESM analyses;
- that 21 of the 49 variants where the VESM model's call differs from ECD1 membership lie in ECD2;
- that ECD1 and ECD2 have the same mean MTR3D-AF2 tolerance (0.928 and 0.927 at 14 Å);
- that, between the unbound and ATP-bound structures of two laboratories, ECD1 keeps its shape while ECD2 residues 1664–1727 and 1546–1552 move by more than 4 Å.

The new candidates were therefore chosen with knowledge of these data. The analysis is exploratory, like ECD1 itself. To limit selection by result, the candidates are complete sets defined by annotation or by structure, not regions picked for their association with the outcome: every annotated domain, the 3D tolerance window chosen before looking at its association with the calls, and every structure feature computed. Not seen: any association of the new features with the outcome, and any output of the extended search.

### The candidates

The 133 candidates of the VESM analysis plus 15 columns of `ABCA4_mutations_annotated_with_features_domains_mtr3d_structure.csv` (`332a9be`), 148 in all:

| Column | Family | Reason |
|---|---|---|
| ECD2_membership, TMD1_membership, TMD2_membership, NBD1_membership, NBD2_membership | Domain membership (now 6 columns with ECD1) | Every annotated domain, not only ECD1. TMD1 and TMD2 are the annotated helices. Residues in none of them are the reference group. Boundaries from UniProt release 2026_03 |
| MTR3D_14A | Human population constraint (now 2 columns with MTR) | 3D tolerance on the AlphaFold2 model (Kovacs et al. 2024). The 14 Å window was fixed before its association with the calls was examined, because it gave the strongest pathogenic enrichment in that paper |
| NRPE_dist_7E7O, NRPE_site_7E7O | Experimental structure (new) | Distance to the substrate, N-ret-PE, in its bound structure (Xie et al. 2021) |
| ATP_dist_7E7Q, ATP_site_7E7Q | Experimental structure | Distance to ATP in the ATP-bound structure |
| RSA_unbound_7E7I, RSA_change_ATP | Experimental structure | Solvent exposure, unbound, and its change on ATP binding |
| CA_shift_ATP, local_change_ATP | Experimental structure | Movement on ATP binding, within the residue's region and without superposition |
| ECD_interface_7E7I | Experimental structure | Contact between ECD1 and ECD2 |

The site and interface flags and the membership columns are treated as discrete in the mutual information. The families therefore become eight: the seven of the earlier analysis, two of them larger, and the new experimental-structure family of 9 columns.

Not candidates, kept only for description:

- the replication columns from other laboratories' structures (NRPE_dist_7M1Q, RSA_unbound_7M1P, CA_shift_ATP_7LKZ);
- MTR3D_8A;
- the UniProt site flags, which mark 2 to 15 residues each;
- the DSSP secondary structure, which is categorical.

Structure features are missing where a residue is not modelled. This affects 10 to 17% of ECD1 in the Xie structures, and the movement measure is missing outside the six regions. The existing rule fills them with the training median, as for every other column.

### Everything else

Unchanged from the VESM analysis: the cohort and its cutoffs, the filters inside each training set, the bounded search (each column alone, 40 multi-column masks, four rounds of ten), the ten model configurations, the folds and seeds, the joint selection and its tie rules, the measures, held-out SHAP, the ranges with predictions held fixed, and the separate full-cohort fit. The search scores at most 148 + 40 + 40 = 228 masks, because every column is scored alone. The family ablation repeats the whole nested search without each of the eight families.

The run goes in its own notebook, `ABCA4_discordance_analysis_vesm_extended.ipynb`, with `results_vesm_extended/` and `report_vesm_extended/`. Its code digest, cache manifest and cohort counts are frozen after the run, as for the VESM analysis.

### Reporting

The extended results are reported beside the VESM results, with the fold-by-fold ROC-AUC of both on the same outer folds. Their difference is described, not tested, and not attributed to any one feature. Any gain is optimistic by an unknown amount, because the features were chosen after the data had been explored. Independent variants are needed to show an improvement.

### Not done

- No other change to the design.
- No second extended run with other features, windows or structures after the results are seen.
- No search over seeds.
- No interpretation of a structure feature as the mechanism by which either tool makes its calls.

## Results of the extended-candidate analysis on the VESM cohort, 2026-10-15

The design of "Extended candidates: regions, 3D tolerance and cryo-EM structure features, 2026-10-15, design written before running" was run without change (`results_vesm_extended/`).

- **Performance:** mean held-out ROC-AUC 0.813 (SD 0.068), with folds 0.728, 0.858, 0.768, 0.899 and 0.812. Pooled average precision 0.672 against a prevalence of 0.382. At 0.5: TP 62, FP 34, TN 94, FN 17.
- **Against the VESM analysis on the same folds** (0.830, SD 0.092; average precision 0.777): higher in folds 1 and 2, lower in folds 3 to 5.
- **Features:**
  - `ATP_dist_7E7Q` was retained in four folds, always with a positive coefficient. It had the largest mean absolute held-out SHAP value (0.86) and is in the full-cohort fit.
  - ECD1 membership and ECD2 membership were each retained in one fold.
  - MTR3D_14A, solvent exposure, movement and the interface flag were not retained in any fold.
- **Reading:** ATP binds in the cytoplasmic NBDs and both ECDs lie on the luminal side, so the distance to ATP largely measures how far into the luminal domains a residue sits. It is not evidence that ATP binding explains the disagreement.
- **Family ablation (reduced minus complete):**
  - domain membership −0.038;
  - experimental structure +0.014;
  - structural environment +0.059, raising ROC-AUC for the third analysis in a row.

## ESM1b as the main comparator, with the extended candidates, 2026-10-15, design written before running

On 2026-10-15 the supervisor asked for ESM1b to stay the comparator of the main model, with the extended candidates added. VESM becomes a secondary comparison. This changes the status of two earlier entries:

- the analysis of "Joint subset and model search, ECD1 as a candidate, family ablation and raw tool ranking, 2026-10-07, specification written before the run and recorded after it" (tag `esm1b-final`) becomes the 133-candidate baseline of the main model;
- the analyses of "AlphaMissense against VESM, 2026-10-12 to 2026-10-14, recorded after the runs" and "Extended candidates: regions, 3D tolerance and cryo-EM structure features, 2026-10-15, design written before running" become the secondary comparison.

### Design

The ESM1b cohort and outcome are unchanged:

- AlphaMissense pathogenic at ≥ 0.564 and ESM1b at ≤ −7.5;
- 237 primary variants at 190 positions, 40 AlphaMissense-only at 28 positions and 197 ESM1b-only.

The candidates are the 148 of the extended analysis, in the same eight families. Everything else is as in that entry and in the ESM1b analysis: the filters, the bounded search (at most 228 masks), the ten configurations, the folds and seeds, joint selection, the measures, held-out SHAP, the eight-family ablation, the ranges with predictions held fixed and the full-cohort fit. The run goes in its own notebook, `ABCA4_discordance_analysis_extended.ipynb`, with `results_extended/` and `report_extended/`. It is frozen after the run as the VESM notebooks were.

### Already seen

Every result above, including the extended features' results on the VESM cohort, which shares 140 of its 207 variants with this cohort. Using the extended candidates here is therefore informed by having seen how they behave on closely related data. Not seen: any output of this run.

### Reporting

The main result is this run, set beside the 133-candidate ESM1b baseline on the same outer folds, fold by fold. The difference is described, not tested, and any gain is optimistic by an unknown amount. VESM appears as a secondary comparison of whether the location signal also appears with a second sequence-only comparator.

## Penalised regression on all candidates without a subset search, 2026-10-15, design written before running

A sensitivity analysis asks whether the results of the main model depend on the history-guided subset search. The ESM1b cohort is modelled with penalised logistic regression on all candidates at once, so the penalty alone selects features. It is reported beside the subset-search results and does not replace them. Neither is chosen over the other by held-out scores, and the subset search stays the primary analysis whatever this analysis shows.

### Why, and what was already seen

All the results above had been seen, including these patterns:

- The chosen subset's mean inner ROC-AUC exceeded the mean outer ROC-AUC in every analysis: by 0.07 (ESM1b), 0.03 (VESM) and 0.05 (VESM extended).
- Removing the 105 structural candidates raised the mean outer ROC-AUC in all three analyses.
- Adding 15 candidates lowered pooled average precision on the VESM cohort from 0.777 to 0.672.
- Apart from the location signal, the retained features changed from fold to fold (mean Jaccard overlap 0.21 to 0.33).

These patterns are consistent with a search that tries about 2,000 subset and setting pairs per training set and picks the best inner score from few AlphaMissense-only variants. A penalised fit on all candidates tunes 20 settings. Not seen: any output of the analysis specified here.

### Design

- **Cohort and folds:** the ESM1b cohort and outcome (237 variants), with its five outer folds grouped by position (seed 42) and its rule for inner folds.
- **Two candidate sets, each run separately:**
  - the 133 candidates, compared with the ESM1b baseline;
  - the 148 extended candidates, compared with the main model.
- **Inside every training set:** median filling, and removal of columns that are all missing, constant or not finite, as before. The retained columns are then standardised with the training mean and SD.
  - There is no correlation filter, no VIF filter and no mutual information step. Their purpose was to keep small subsets fittable; the penalty handles correlated inputs here.
  - This is the one deliberate difference in preprocessing, besides the absence of the search.
- **Models:** logistic regression with balanced class weights, an unpenalised intercept, solver saga, `max_iter=10000`, `tol=1e-6` and seed 42.
  - Two settings of the L1/L2 mix: L1 (`l1_ratio=1`) and elastic net (`l1_ratio=0.5`).
  - Ten values of C, log-spaced from 0.01 to 10: `numpy.logspace(-2, 1, 10)`.
  - 20 settings in all. The grid is wider than the subset search's 0.1, 1 and 10, because with all candidates in one model the useful penalty is stronger.
  - A fit that does not converge, fails or gives a value that is not finite invalidates that setting.
- **Selection:** in each outer training set, the setting with the highest mean inner ROC-AUC is chosen. Scores within 1e-12 of the best go to the smaller C (the sparser model), then to elastic net before L1. The chosen setting is refitted on the outer training set and scores its held-out positions once.
- **Measures:** as before. The primary measure is ROC-AUC per fold (mean and sample SD); also average precision from the pooled held-out probabilities beside the prevalence, and the threshold measures at 0.5.
- **Descriptive analyses:**
  - the number of nonzero coefficients per fold, and how many outer fits gave each feature a nonzero coefficient;
  - held-out SHAP as before;
  - position-bootstrap ranges with the predictions held fixed;
  - a separate full-cohort fit, its setting chosen the same way, with no evaluation estimate.
- **Implementation:** a separate notebook, `ABCA4_discordance_analysis_penalised.ipynb`, with `results_penalised/` and `report_penalised/`. It reuses the data, split, metric and SHAP code unchanged. It is frozen after the run.

### Reporting

Each run is set beside its subset-search counterpart, with the fold-by-fold ROC-AUC on the same outer folds, the pooled average precision and the features used. Differences are described, not tested. If the penalised fit scores higher, that is reported as a limitation of the wide search and does not make it the primary analysis. If it scores similarly, with the same location signal, that is reported as consistent with the finding not depending on the selection method.

### Not done

- No family ablation in this analysis.
- No stability selection by resampling.
- No other penalty, grid, filter or candidate set after the results are seen.
- No search over seeds.

## Results of the main model and the penalised sensitivity analysis, 2026-10-15

Both designs, from "ESM1b as the main comparator, with the extended candidates, 2026-10-15, design written before running" and "Penalised regression on all candidates without a subset search, 2026-10-15, design written before running", were run without change. Both runs are frozen, and reruns from the saved fits reproduce their reports byte for byte.

### Main model: ESM1b cohort, 148 candidates, subset search

The cohort was as specified: 237 variants at 190 positions, 40 AlphaMissense-only.

| | Main model (148) | Baseline (133) |
|---|---|---|
| Mean fold ROC-AUC | 0.867 (SD 0.083) | 0.833 (SD 0.090) |
| Pooled average precision (prevalence 0.169) | 0.535 | 0.559 |
| TP / FP / TN / FN at 0.5 | 35 / 32 / 165 / 5 | 35 / 33 / 164 / 5 |
| MCC | 0.593 | 0.586 |
| Folds | 0.880, 0.986, 0.796, 0.894, 0.779 | 0.745, 0.978, 0.798, 0.853, 0.788 |

- **ECD1 membership** was retained, with a positive coefficient, in all five folds. Its mean absolute held-out SHAP value was 1.43; the next largest was 0.25.
- **The added candidates** were barely used. `local_change_ATP` was active in one fold. NBD2 and TMD2 membership were each retained once, with zero coefficients.
- **The full-cohort fit** (elastic net, C = 0.1) has nonzero coefficients for ECD1 membership (1.39), ConSurf (−0.44) and d_Cation-PI (0.03).
- **ECD1 membership alone** gave 0.851 and an average precision of 0.465. The model's calls differed from ECD1 membership for two variants (R212C, R511C).
- **Family ablation** (reduced minus complete ROC-AUC):
  - domain membership −0.141, lower in four of five folds;
  - experimental structure −0.031, lower in all five;
  - structural environment −0.005;
  - the other families −0.042 to +0.006.

### Penalised sensitivity analysis: no subset search

| | Penalised, 133 | Penalised, 148 |
|---|---|---|
| Mean fold ROC-AUC | 0.886 (SD 0.083) | 0.852 (SD 0.089) |
| Pooled average precision | 0.672 | 0.598 |
| MCC | 0.600 | 0.573 |
| Folds | 0.944, 0.978, 0.875, 0.869, 0.763 | 0.800, 0.978, 0.875, 0.869, 0.740 |
| Nonzero coefficients per fold | 4 to 14 | 1 to 14 |

- **Features kept:**
  - ECD1 membership was nonzero in every fold, always positive.
  - `DDmut_score` was nonzero in five folds with 133 candidates and four with 148, always negative.
  - Covalent and d_Covalent were nonzero in four folds, positive.
- **The full-cohort fit** was the same for both candidate sets (elastic net, C = 0.022): ECD1 membership 0.67, DDmut −0.22, and two coefficients of 0.04.
- **Against the subset search:** on 133 candidates, the penalised fit scored higher on both measures (0.886 against 0.833; 0.672 against 0.559). As specified, this is reported as a limitation of the wide search and does not change the primary analysis.

### What it shows

- **ECD1 membership is the dominant association** in every analysis run: both comparators, both selection methods and both candidate sets.
- **The 15 added candidates did not improve held-out discrimination.** With the subset search, ROC-AUC rose (mostly in fold 1) while average precision fell and the calls barely changed. With the penalised fit, both measures fell.
- **A sparse model of ECD1 membership and predicted stability change ranks the directions at least as well as the wide search.** The direction of the DDmut coefficient depends on the generator's sign convention, which is not documented in the supplied data.

## Descriptive follow-up on ECD1 within the discordance cohort, 2026-10-15, design written before running

Questions raised after the presentation, about why ECD1 marks AlphaMissense-only calls, are examined descriptively. All four analyses use only the ESM1b primary cohort: 237 variants at 190 positions, 40 AlphaMissense-only. No model is fitted, nothing feeds back into the models above, and each analysis is reported whatever it shows. No further checks are added after seeing these. Every result above had been seen; the outputs of these analyses had not.

1. **Which tool's scores shift in ECD1.** Distributions of the raw AlphaMissense score and the raw ESM1b score for cohort variants inside and outside ECD1, overall and by direction, with each tool's cutoff marked. This shows whether ECD1 variants become AlphaMissense-only because ESM1b scores them as less damaging there, or because AlphaMissense scores them as more damaging.
2. **Substitutions at the same position.** Positions with at least two cohort variants are counted first.
   - At split positions, which hold both an AlphaMissense-only and an ESM1b-only variant, the two substitutions are compared directly. The comparison covers the change in volume, charge, isoelectric point and hydrophobicity (the Envision columns), substitutions to or from proline and glycine, and the DeMaSk substitution matrix value (`Demask_matrix`, already in the feature table). The DeMaSk documentation describes that value as the expected change in fitness of the substitution, averaged over deep mutational scanning data, with synonymous substitutions at 0, so more negative values mean a more damaging substitution. No BLOSUM matrix is added.
   - At positions whose variants all go in one direction, the same properties are summarised for each direction.
   - If there are few split positions, they are reported as a table of cases without summary statistics.
3. **ECD1 contacts with other parts of the protein.** Within ECD1 only, AlphaMissense-only and ESM1b-only variants are compared for whether the residue lies within 5 Å (heavy atoms, unbound structure 7E7I) of ECD2, of the transmembrane helices, or of a bound lipid or N-ret-PE (7E7O). The counts are reported per direction.
4. **NBD1.**
   - The minimum distance between ECD1 and NBD1 in the unbound and ATP-bound structures (7E7I, 7E7Q).
   - The share of AlphaMissense-only variants along ECD1, in equal bins of residue number from 43 to 646.

Everything is descriptive and is reported with variant and position counts. No test is run, and no result is read as a mechanism of either tool.

## Results of the descriptive follow-up on ECD1, 2026-10-15

The design of "Descriptive follow-up on ECD1 within the discordance cohort, 2026-10-15, design written before running" was run in `ABCA4_ecd1_followup.ipynb`, with tables in `report_ecd1_followup/`. The contact flags and the ECD1–NBD1 distances come from `ecd1_contacts.py`, which reads the structures already recorded with checksums and writes `inputs/ecd1_contacts_by_position.csv`.

Two details were fixed when the code was written, before it ran:

- **Hydrophobicity and charge:** the Envision columns cover only pI, weight, volume and PSIC. These two properties therefore use the standard Kyte–Doolittle hydropathy scale and side-chain charge at neutral pH (D and E −1, K and R +1, H 0).
- **Bins along ECD1:** "equal bins" became six bins of residue number.

After the first run, the table along ECD1 was given a column for each direction, not only the AlphaMissense-only share. No other change was made.

### Results

1. **Score shift.** The two kinds of disagreement differ in which tool's score moves.
   - **AlphaMissense-only variants in ECD1 (35):** median ESM1b score −4.68 (IQR −5.63 to −4.06), about 3 units on the benign side of −7.5; median AlphaMissense score 0.74 (0.68 to 0.82).
   - **ESM1b-only variants, inside ECD1 (34) and outside it (163):** ESM1b medians −9.71 and −9.80, and AlphaMissense medians 0.36 and 0.35, at the lower edge of AlphaMissense's ambiguous range (0.34 to 0.564), with interquartile ranges reaching into its likely-benign range.
   - **Outside ECD1:** only 5 variants are AlphaMissense-only.
   - The scores are conditioned on the disagreement that defines the cohort.
2. **Substitutions at the same position.**
   - Of 190 positions, 155 hold one variant and 35 hold two or more. Of those 35, two are split: A60V (AlphaMissense-only) and A60G (ESM1b-only) in ECD1, and I1100T (AlphaMissense-only) and I1100M (ESM1b-only) in NBD1.
   - At the 33 positions whose variants all go one way (17 AlphaMissense-only and 61 ESM1b-only variants), the median change in volume was +39 and −20, and the median DeMaSk matrix value −0.35 and −0.27. The median change in pI was +0.19 and −0.04, and in hydropathy −0.4 and +1.3. The median change in charge was 0 in both, and so was the median proline/glycine flag.
   - The split positions are too few for any pattern.
3. **ECD1 contacts, within ECD1.**
   - **Contact with ECD2:** 7 of 24 modelled AlphaMissense-only variants and 10 of 34 ESM1b-only variants.
   - **Contact with the helices:** 2 against 0.
   - **Contact with a lipid or N-ret-PE:** 2 against 1.
   - **Residues not modelled in 7E7I:** 11 of the 35 AlphaMissense-only variants in ECD1 sit at such residues, against none of the 34 ESM1b-only variants.
4. **NBD1.**
   - The minimum heavy-atom distance between ECD1 and NBD1 is 39.4 Å in the unbound structure and 40.1 Å in the ATP-bound structure.
   - **Along ECD1:** residues 43–344 hold 32 AlphaMissense-only and 5 ESM1b-only variants. Residues 345–646 hold 3 AlphaMissense-only and 29 ESM1b-only variants. In the six bins, the AlphaMissense-only shares are 0.83, 0.88, 0.89, 0.13, 0.00 and 0.14.

### What it shows

- **The association of ECD1 with AlphaMissense-only calls lies in its N-terminal half (residues 43–344).** ECD1's C-terminal half resembles the rest of the protein, where disagreement runs mostly the ESM1b-only way.
- **In that N-terminal half, ESM1b scores substitutions with pathogenic reference labels well on the benign side, while AlphaMissense scores them as damaging.** A third of these variants lie at residues that the cryo-EM structure does not resolve.
- **ECD1 and NBD1 are about 40 Å apart in both states,** so proximity to NBD1 in three dimensions does not account for the pattern.
- **Interpretation:** all of this is descriptive and found after the results had been seen. It is consistent with a sequence-only model reading this region as weakly constrained, but it does not show why either tool scores as it does.

## ECD1 robustness revision, 2026-10-16, specified before current-edition execution

A focused exploratory revision will assess whether the ECD1 discordance pattern persists under fixed threshold, cohort and dependence checks. The complete design is [revision/robustness_specification_2026-10-16.md](revision/robustness_specification_2026-10-16.md); its operative parameters are [revision/robustness_parameters_2026-10-16.json](revision/robustness_parameters_2026-10-16.json). Commit this specification before implementing or running its new scenarios. No results of those scenarios are recorded here.

Already seen: every earlier result in this plan, the current main, baseline, penalised and VESM runs, the descriptive ECD1 follow-up and its N-terminal pattern, the manuscript, the automated review, and earlier threshold, ambiguous-band, gnomAD and neighbouring-residue checks for superseded models. The historical ESM1b -10 comparison and 31-residue block-offset analyses informed this revision. Consequently this is a dated exploratory specification, not independent preregistration or a new confirmatory design.

The saved-fit reproduction of the combined notebook has now passed: Python 3.12.11 and pinned packages, all 36 code cells executed, all 21 CSV tables byte-identical to the frozen reports, and no tracked source changes. See [verification/README.md](verification/README.md). This did not repeat model fitting from scratch.

The revision fixes:
- 36 local-grid scenarios: four cohort scopes crossed with AlphaMissense 0.464/0.564/0.664 and ESM1b -8.5/-7.5/-6.5;
- four original-cutoff scenarios excluding the released AlphaMissense ambiguous band, and four broader ESM1b -10 scenarios: 44 in total;
- ECD1 43-646 and its previously observed halves 43-344 and 345-646, with no boundary search;
- complete direction/position/cohort counts, variant-weighted and position-equal share differences, descriptive odds ratios, and 2,000 position-cluster bootstrap draws with explicit sparse-data gates;
- original-OOF subgroup and leave-one-position-out descriptions with predictions held fixed;
- exact-position and 31-residue/31-offset grouped validation for a fixed ECD1-only L2 model, without extending its conclusion to the primary search;
- resolved-only regional descriptions, a feature/source provenance inventory, and external-evaluation feasibility checks.

The designated primary analysis is unchanged. Thresholds are stress tests rather than calibrated clinical evidence boundaries. Report all scenarios, failures and undefined outcomes; do not select a preferred cutoff, model, seed or region by the new results. No initial permutation p-value or full primary-search threshold/block refit is specified. Each requires a separate dated amendment with an explicit null or fitting/evaluation design before execution.

Implementation will read the revision JSON directly and write to new dated report/results directories, preserving the original inputs, fits and reports. The historical `Declared parameters` block below belongs to the removed `abca4_core.py` implementation; it does not govern this revision or override the new JSON.


## 2026-10-16 - Dated exploratory robustness revision executed

The frozen specification at commit b98e3811e11f3c998538037f2bb87d7394beefda was implemented at 57bf157dc30df5b541cb84f023a0a4a7067ce357. GitHub Actions run 38858710800 passed with Python 3.12.11 and pinned packages, five scientific-rule tests, all 44 scenarios and all 31 fixed-simple-model block offsets. Original input/scientific-source/cohort identity gates passed. No full primary search refit or external validation was performed.

Both regional contrasts retained their point-estimate direction across the specified perturbations and both weighting schemes, with variable magnitude. Saved primary pooled AUC was 0.607 within ECD1 and 0.400 outside it (only five positives outside). These limits qualify global discrimination. Full results, structural-coverage/provenance audit, manifests and archived evidence are described in revision/robustness_results_2026-10-16.md. The revised manuscript PDF/source and notebook incorporate these results while preserving the original scientific analysis. No p-values or confirmatory interpretation were added. Historical parameter declarations below remain historical; the dated revision JSON is its direct parameter source.

## 2026-10-18 — Publication-audit implementation working edition

The user authorised implementation after the six independent skill-lens audit. New working sources, combined PDF, standalone figure exporters, semantic figure-data HTML/CSVs, a 148-row provenance/MI-flag dictionary, a local evidence index, citation follow-up and a separate durable human-review ledger are in `manuscript/audit_revision_2026-10-18/`. Percentile endpoints and pooled-AUC uncertainty are explicit; DDMut software attribution does not resolve column provenance. Read-only cached-record inspection records 3,710 invalid subset-setting rows and zero ranked outer-refit failures across 45 outer records, with per-fold error messages. No models were refitted and no notebooks were executed. Eight result tables and protected scientific/source hashes are unchanged. Both prior manuscript editions and all decks remain preserved. Navigation and stale AGENTS path guidance were updated without restoring retired code. Two ledger regression tests and edition/PDF checks passed; all 23 rendered pages were reviewed in contact sheets, with figure inspection. Human claim verification, original clinical/feature records, rights, author declarations and final approval remain pending. No public release or submission was performed. Before committing, tool-specific names and local paths were removed from the edition README, PDF build script and source records, and the citation-audit link was corrected; the PDF was not rebuilt.

## 2026-10-19 — Editorial revision of the audit edition

The user authorised a bounded editorial revision on a branch from commit 75f7750. Work remains in `manuscript/audit_revision_2026-10-18/`; earlier editions, frozen notebooks, caches, inputs, result tables and decks are preserved. The revision narrows the DOME comparison, qualifies the Lindquist benchmark, records the pinned viewer derivation of the VESM cutoff, clarifies Liu's atomic-model coverage, and restores the archived all-11 unresolved ECD1 statement without the unverified 20/18 counts. A draft related-work paragraph distinguishes regional predictor agreement and an 18-variant ABCA4 regulatory-domain classifier from this study's disagreement-direction target. The abstract receives a comparison-status clarification only; broader reframing and the eligibility sentence remain deferred.

Support changes document report regeneration accurately, check explicit DOME wording, preserve the human-review ledger, and provide a checked manifest-refresh procedure and retained Word build recipe. PDF and Word derivatives use the same Markdown sources and require rendered-page review. No models are refitted, notebooks executed, or new outcome/reference-label calculations performed. Original clinical/descriptor provenance, author facts, venue, optional analyses and human claim sign-off remain outside this revision. Historical entries and declared parameters are unchanged. Final diffs, checks and proposed commit wording are presented for approval; no commit or push is authorised by this entry.

## 2026-10-21 — Label-free regional call rates (descriptive, post hoc)

Reviewers of the manuscript asked whether the higher AlphaMissense-only share in ECD1 among selected discordant variants reflects each predictor's overall calling rate in that region. Before any calculation, the following descriptive check is specified. `revision/regional_call_rates.py` enumerates all ABCA4 missense substitutions scored by both predictors in the tracked score files, and calls them at the study's fixed cutoffs (AlphaMissense ≥0.564; ESM1b ≤−7.5). For all residues, ECD1 (43–646), its halves (43–344, 345–646) and the rest of the protein, it reports each predictor's pathogenic-call rate, agreement, both discordance directions and the AlphaMissense-only share of discordant substitutions. It reads no clinical table, reference label or source field and fits no model. The regions were defined after exploring these data, so the results are post hoc and descriptive. They concern possible substitutions, not observed variants, and do not estimate clinical accuracy. The results will be reported in the manuscript whatever they show. A labelled-variant version is not part of this entry.

## Declared parameters

Machine-readable. `test_equivalence.py` parses this block on every run and compares it
against the constants in `abca4_core.py`. A mismatch fails the gate, and any constant in the
code that is **not** declared here is reported as undeclared.

This exists because of a specific failure. The threshold-sensitivity design said "bootstrap
unchanged" — ambiguous between the project's 1,000 for primary results and 500 for
sensitivity runs — and the first execution took the second reading. Nothing in the
repository could catch it: the fingerprint gate, the prose-value check, the three-way
notebook comparison and cross-platform CI all verify that numbers *agree with each other*,
and none of them verifies that the code matches the sentence describing it. A human noticed.

Two things follow. A parameter stated only in prose cannot be checked, so every parameter
that governs the analysis is declared here as a value. And a declaration that permits two
readings is not a declaration, so "unchanged" and "as before" are not admissible entries.

```yaml
RANDOM_STATE: 42          # fixed seed, every stochastic step
AM_PATHOGENIC: 0.564      # AlphaMissense pathogenic cutoff, published
AM_AMBIGUOUS_LOW: 0.34    # lower edge of the AlphaMissense ambiguous band
ESM_PATHOGENIC: -7.5      # ESM1b pathogenic cutoff, published
EXCLUDED_SOURCES: ["COSMIC"]                           # literal Source strings; Cornelis included from 2026-09-24
EXCLUDED_SIGNIFICANCE: ["VUS"]                         # literal Significance strings; removed from every cohort
C_GRID: [0.1, 0.3, 1.0, 3.0, 10.0]                      # original grid, kept for the boundary check
C_GRID_EXTENDED: [0.003, 0.01, 0.03, 0.1, 0.3, 1.0, 3.0, 10.0]   # grid used throughout
C_GRID_SHRINK: [0.001, 0.003, 0.01, 0.03]               # sensitivity 3: strong shrinkage only
FIRTH_TOL: 1.0e-8         # sensitivity 4: converged when max |modified score| is below this
FIRTH_MAX_ITER: 100       # sensitivity 4: Newton-Raphson iteration limit
N_OUTER: 5                # outer cross-validation folds
N_INNER: 3                # inner folds, for choosing C
N_BOOT: 1000              # bootstrap resamples, primary results
N_BOOT_ROBUST: 500        # bootstrap resamples, runs fitting many variants
N_PERM: 200               # permutation null, position-level label shuffles
PERM_C: 0.03              # C fixed during the permutation null
CORR_CUTOFF: 0.99         # near-duplicate feature removal
VIF_CUTOFF: 5.0           # iterative VIF elimination
PRIMARY_BUDGET: 5         # features in the confirmatory model
SECONDARY_BUDGET: 8       # features in the exploratory model
PREDICTED_SIGN: {"DDmut_score": -1, "Consurf_score": 1, "MTR_score": 1, "HH:1.50": 1}   # sign-corrected 2026-09-17; + = AM-direction
HELDOUT_THRESHOLD: 0.5    # held-out probability at or above this calls AlphaMissense-only (2026-09-28)
ECD1_RANGE: [43, 646]     # UniProt ECD1 residues, for the exploratory ECD1 feature (2026-09-28)
CORR_FEATURES: ["DDmut_score", "Consurf_score", "MTR_score", "HH:1.50", "Envision_deltaPI", "d_Hbond", "IUPRED_score", "Demask_matrix"]   # every selected feature, correlated with each tool's score (amendment 2026-09-28)
NEIGHBOUR_BLOCK: 31       # residues per block in the neighbouring-residue check (amendment 2026-09-28)
```


## 2026-10-18 — Independent skills audit and separate arXiv review edition

Six independent skill reviews covered scientific critical thinking, scikit-learn, statistical analysis, citation management, scientific writing and venue preparation. The bounded audit found no material defect requiring a refit. A read-only verifier checked 45 primary/family-ablation outer fits against frozen hashes, folds and regenerated predictions; five bounded synthetic training-rule tests passed. No project model was refitted.

The separate `manuscript/arxiv_draft_2026-10-18/` edition preserves the publication checkpoint, result tables and figures. It corrects feature-count and score/uncertainty wording, replaces DOME placeholders with truthful unresolved states, omits unsupported historical segment-specific cohort aggregates and records the now-accessible original Shrake–Rupley methods passage. A sentence/row inventory remains explicitly pending full claim and human verification. The combined 23-page PDF is a draft for author review, not submission-ready.

Author details are deferred at the user's request. Original source/generator records, permissions and release decisions remain unresolved. No submission, public release, commit or push was performed. The audit report, validation summary, edition verifier and document manifest record scope and limits.


## 2026-10-18 — Consistent Table 2 panels and authorised repository update

At the user's request, Table 2B in the separate arXiv edition was transposed to use the same procedure rows, candidate-count column and matching first-column widths as Table 2A. All 24 metric values are unchanged and checked directly against frozen reports. The publication checkpoint remains unchanged. The combined PDF, bound claim inventory and edition manifest were regenerated and inspected. The user authorised committing and pushing the arXiv revision and its navigation/history records; unrelated local files are excluded.
