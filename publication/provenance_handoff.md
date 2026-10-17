# Provenance audit and handoff - 17 October 2026

Audited scientific/evidence tree: `172b7a78d182c26372c290058696f57f7adbcd52`, subsequently merged by PR #1. All eight original notebooks, `literature/research_notes.md`, the supplied 3,915-row annotated table and existing saved annotation-provenance records were checked. This audit did not acquire new clinical records or re-adjudicate labels.

| Item | Evidence and current conclusion | Record required to close the gap |
| --- | --- | --- |
| Clinical record identifiers and dates | The annotated table has no accession, classification-date, review-status, version or export-date columns. Variant keys alone do not identify the exact clinical assertions used. | Original exports with accessions/versions, assessment/reassessment dates, review status and true export/freeze dates; mapping to every supplied variant. |
| Source assignment | Five literals are present: ClinVar, gnomAD, COSMIC, Cornelis et al., 2022, LOVD. Counts are in the companion CSV. Mutually exclusive literals do not show overlap or precedence. | Per-variant source memberships and precedence/deduplication rules, including why gnomAD records are labelled Benign and COSMIC records Pathogenic. These supplied labels are not independently validated here. |
| Annotation column | Values such as `Severe (10)` and `Unannotated` occur. Presence of text is not a clinical accession or dated adjudication trail. | Definition of the severity annotation, source, version and mapping; clarification of which fields were used for clinical significance. |
| Older descriptors | Original notebooks consume supplied columns; literature notes propose likely tools based on names. That is not a generator execution record. | Actual scripts/job exports, tool versions, input structure/chain, sequence mapping, wild-type/mutant convention, parameters, missing-value handling and any transformation/normalisation. |
| DDMut direction | Literature notes contain historical claims about sign conventions and apparent tool provenance. Later scientific notebooks explicitly state that the actual supplied-column generator convention is incompletely documented. Correlation with predictor scores and a fitted coefficient cannot settle a transformed column's sign. | Raw DDMut output, job/version and transformation script. Match raw and supplied values for examples with both signs and document the energy convention. Until then, the manuscript's sign-unknown treatment stands. |
| Added annotations | Saved scripts and SHA-256 provenance identify UniProt 2026_03, MTR3D-AF2 and structural inputs. These annotation acquisition dates do not establish the clinical source cohort's freeze date. | Preserve existing records; recover any missing upstream version details if publication requires them. Do not substitute annotation-download dates for clinical dates. |
| Independent evaluation | No defensible later clinical freeze or nonoverlap audit can be established from the supplied table alone. | An identified source release with dated records and permission to use it; checks against every previous project variant, plus explicit known-position/unseen-position separation. |

The research notes' earlier candidate-tool mapping is a hypothesis to verify, not an established derivation of all supplied columns. The bibliography year `Cornelis et al., 2022` in a source literal is retained verbatim; it must be reconciled with the actual source export/publication rather than silently corrected from a citation.

## Suggested research-team handoff

Provide these records in the repository or a permitted shared location. No message has been sent to the supervisor or any other person. Original source files and scripts are preferable to recollections. If a record cannot be recovered, explicitly record that limitation and narrow the relevant mechanistic or time-split claim rather than inventing a value.

Reconstruct the mapping first, verify hashes and joins second, and only then amend the provenance inventory with a dated evidence pointer. Do not alter model features or rerun analyses to obtain a preferred result while resolving provenance.
