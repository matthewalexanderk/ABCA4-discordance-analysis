# Citation audit — 18 October 2026

This is an assistant-performed source check, not author approval or independent human verification. It covers the previously unresolved citations and software provenance, rather than a systematic literature review. No scientific analysis was rerun. Human verification and approval of the final manuscript remain pending.

## Findings

| Item | Checked evidence and disposition |
|---|---|
| Shrake and Rupley (1973) | **Access limitation resolved.** The author-supplied original PDF supports the points-on-solvated-spheres method: Section 2, printed p. 351 (PDF page 1), describes nearly uniformly distributed surface test points and atom-overlap checks; printed p. 353 (PDF page 3), second paragraph, defines exposure from unoccluded test points. Page 3 was also visually inspected; OCR incorrectly reads its page number as 363. This supports the method attribution, not the provenance or parameters of this project's implementation. The residue-specific normalisation reference remains a separate claim. Bibliography: Shrake A, Rupley JA. Environment and exposure to solvent of protein atoms. Lysozyme and insulin. Journal of Molecular Biology. 1973;79(2):351–371. doi:10.1016/0022-2836(73)90011-9. |
| Kennedy software | The public repository/profile supports author identity as **Brett-Kennedy**; initials **WB** were not confirmed. Use the handle in the software entry and retain commit c4cc869e0995135facfb63f73b0a5eb12b7527a5. This audit checked repository identity, not whether that commit reproduces the independently implemented project procedure. |
| Jonsson et al. | The retrieved primary bioRxiv page matches the manuscript authors, title and DOI; posting date 20 March 2026. It is marked as a preprint and contains no published-version link in the retrieved record. Its abstract supports the description of protein-level agreement among predictors and structural/gene-level associations. Retain the preprint designation. This bounded check does not prove that no journal version exists elsewhere. |
| Matarage Don et al. | The retrieved primary bioRxiv page matches authors, title and DOI; posting date 1 July 2026. It is marked as a preprint without a published-version link in the retrieved record. The abstract supports expression, trafficking and ATPase defects in studied VUS. It does not validate this project's regional association or establish cohort overlap. Retain the preprint designation and the different-variants caveat. |
| DDMut | The local original paper confirms the software paper identity, doi:10.1093/nar/gkad472, with authors Zhou Y, Pan Q, Pires DEV, Rodrigues CHM, Ascher DB. Historical notes omitting Pan and Rodrigues must not be reused as a complete author list. A software paper cannot establish which generator/version/transformation produced the supplied DDMut column or its sign convention. Raw output, job/version information and transformation records remain required. |

## Private source provenance

The Shrake–Rupley PDF remains at `/Users/matthewkabiotis/Downloads/0022-2836%2873%2990011-9.pdf`.
SHA-256: `e65b6efc077710afe649b3460fa5abcf70b20e74d3c523cf899446ac2359dd99`.
It was not copied into this package. This private path is an audit locator, not a distributable source or permission to redistribute the paper. No local manuscript or paper was uploaded to a retrieval service. Online queries used public source URLs/identifiers.

## Software assistance provenance

The citation-management skill from K-Dense Scientific Agent Skills guided this audit; the PDF skill guided read-only extraction/inspection. Firecrawl retrieved public publisher/preprint pages after ordinary web retrieval failed. The original Shrake–Rupley passage was finally checked in the author-supplied PDF.

The skill-library reference was checked against the primary arXiv record rather than copied unchecked from skill instructions:

Kassis T, Agarwal V, He Y, Patel D, Brueckner AM. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. 2026. doi:[10.48550/arXiv.2609.00065](https://doi.org/10.48550/arXiv.2609.00065).

The inspected record lists v2, revised 2 September 2026, and no journal reference. This citation records software assistance; it is not evidence for an ABCA4 scientific claim and need not be inserted into the scientific reference list on that basis.

## Remaining checks

Author/human review of this audit and the exact final document is pending. Supplied feature-generator/source records remain unknown where previously unresolved. No inaccessible DOI remains for this targeted citation check now that the original Shrake–Rupley PDF has been supplied. Recheck preprint publication status immediately before submission if time has elapsed.

Machine-readable source records, access routes and verification limits are in `sources.json`.
