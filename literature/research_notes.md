> **Provenance status, 17 October 2026:** Historical tool mappings and sign-convention assertions below do not verify the generator, version or transformation used for the actual supplied feature columns. In particular, the DDMut column's direction remains unresolved without raw generator records. The current manuscript and `publication/provenance_handoff.md` retain this limitation. This notice preserves the historical notes and does not retroactively change their predictions.

# ABCA4 Variant Discordance Project — Research Notes

Running literature notes supporting the aim: *modelling the direction of disagreement between
AlphaMissense and ESM1b on ABCA4 missense variants.*

## Verification status

A verification pass was run on the load-bearing numerical claims, reading **raw primary text**
(NCBI E-utilities full-text XML / PubMed) rather than search summaries.

**Verified against primary text:** Lindquist et al. Tables 1 and 3 in full; Brandes et al. ESM1b
threshold (−7.5 → TPR 81% / TNR 82%), ROC-AUCs (0.905 / 0.897 vs EVE 0.885 / 0.882) and the complete
sliding-window method; Tordai et al. Table 1 (all rows); Cornelis et al. classification counts;
Garces et al. Class 1/2/3 scheme and p.R653C; UniProt P78363 domain boundaries (REST API).

**Corrected during verification** — details flagged inline with ⚠:
1. ESM1b window layout for ABCA4 is **4 windows, max 3-fold coverage** (not 6 / 4-fold). Tiling stops
   at the sequence centre. *Core long-range-contact conclusions unchanged.*
2. Lindquist allele-frequency comparison was mis-stated here; the TP-vs-FN contrast was **not**
   significant after correction.
3. Tordai MemMoRF MCC rests on **21 mutations**; pLDDT<50 removal does **not** uniformly help.
4. Cornelis counts: **1,248 / 194 / 1,442 of 2,246** (published) — earlier figures were off by one
   and drawn from the preprint.
5. The "3–4 domain hotspots" claim is **unsourced** — do not cite.

**Second pass (2026-09-17)** — items previously flagged as memory-based or summary-based were
checked against live APIs:

- **All nine tool citations** in section 7C confirmed via the **Crossref API**, with DOIs:
  mCSM (doi:10.1093/bioinformatics/btt691, Bioinformatics 30:335–342) ·
  DDMut (10.1093/nar/gkad472, NAR 51:W122–W128) ·
  Arpeggio (10.1016/j.jmb.2016.12.004, JMB 429:365–371) ·
  Envision (10.1016/j.cels.2017.11.003, Cell Syst 6:116–124.e3) ·
  DeMaSk (10.1093/bioinformatics/btaa1030, Bioinformatics 36:5322–5329) ·
  MTR (10.1101/gr.226589.117, Genome Res 27:1715–1729) ·
  IUPred2A (10.1093/nar/gky384, NAR 46:W329–W337) ·
  Peduzzi (10.1016/s0895-4356(96)00236-3, J Clin Epidemiol 49:1373–1379).
  *Note:* mCSM is 2013 online / 2014 print issue — cite consistently.
- **AlphaMissense coverage figures** confirmed from DeepMind's own communication: **71M** variants,
  **89% classified — 57% likely benign, 32% likely pathogenic**, 11% uncertain.
- **Riley et al.** — Crossref returned the *correction notice*, not the original; pin the original
  before citing.

**Still not independently verified:** the feature-provenance *mapping* in section 7C — i.e. that
these specific tools generated these specific columns. The citations are now confirmed to exist and
be correctly formatted; whether they describe the pipeline that produced this file must be confirmed
with whoever generated it.

Topics:
1. [ABCA4 protein biology, structure, domains](#1-abca4-protein-biology-structure-and-domains)
2. [ABCA4 missense mutation landscape](#2-abca4-missense-mutation-landscape)
3. [ESM1b](#3-esm1b)
4. [AlphaMissense](#4-alphamissense)
5. [How ESM1b and AlphaMissense differ](#5-how-esm1b-and-alphamissense-differ)
6. [How AM and ESM interpret ABCA4 missense variants](#6-how-alphamissense-and-esm1b-interpret-abca4-missense-variants)
7. [Other relevant papers](#7-other-relevant-papers)

---

## 1. ABCA4 protein biology, structure, and domains

### Identity and localisation

- UniProt **P78363**, gene *ABCA4* at 1p22.1, **2,273 aa**, ABCA subfamily of ATP-binding
  cassette transporters.
- Localises to the **rim region of photoreceptor outer segment discs** (rods and cones), and
  additionally to the **retinal pigment epithelium (RPE)** — so STGD1 pathology is not purely
  photoreceptor-autonomous (Lenis et al., PNAS 2018).
- Mechanistically atypical: most ABC transporters are **exporters**; ABCA4 acts as an
  **importer / flippase**, translocating substrate inward from the lumenal (intradiscal) leaflet
  to the cytoplasmic leaflet.

### Domain architecture (UniProt P78363 boundaries)

Two nonidentical tandem halves, each contributing TMD + ECD + NBD + regulatory domain.

| Region | Residues | Notes |
|---|---|---|
| N-terminal cytoplasmic | 1–21 | |
| **TMD1** (TM1–TM6) | 22–42, 647–667, 700–720, 731–751, 760–780, 836–856 | 6 helices |
| **ECD1** | **43–646** | Large lumenal domain (604 aa) between TM1 and TM2 |
| Cytoplasmic loop (contains NBD1) | 857–1376 | |
| **NBD1** (ABC transporter domain 1) | **929–1160** | |
| **TMD2** (TM7–TM12) | 1377–1397, 1728–1748, 1760–1780, 1793–1813, 1832–1852, 1874–1894 | 6 helices |
| **ECD2** | **1398–1727** | Second lumenal domain (330 aa) |
| C-terminal cytoplasmic (contains NBD2 + RD2) | 1895–2273 | |
| **NBD2** (ABC transporter domain 2) | **1938–2170** | |

Post-translational / covalent features:

- **8 N-glycosylation sites** — ECD1: N98, N415, N444, N504; ECD2: N1469, N1529, N1588, N1662.
- **6 disulfide bonds**, including the inter-domain **C641–C1490** bridge linking ECD1 to ECD2;
  intra-ECD1: C54–C81, C75–C324, C370–C519; intra-ECD2: C1488–C1502; probable C1444–C1455.

> **Project-relevant point:** ~41% of the protein (934 residues) is lumenal ECD — a glycosylated,
> disulfide-crosslinked environment with a very different biophysical logic from TM helices or the
> nucleotide-binding folds. Heterogeneous structural context is precisely what could drive
> systematic, domain-dependent disagreement between a structure-aware and a sequence-only predictor.

### Structural biology

| Study | State | PDB | Resolution |
|---|---|---|---|
| Scortecci et al., Nat Commun 2021 | substrate-free | **7M1P** | 3.6 Å |
| Scortecci et al., Nat Commun 2021 | N-Ret-PE bound | **7M1Q** | 2.92 Å (2.8 Å local in ECDs) |
| Liu et al., Nat Commun 2021 | ATP-bound | **7E7Q** | — |

- Highly elongated molecule: **230 Å long × 85 Å wide**; ECDs project ~120 Å above the membrane,
  NBD/RD module extends ~70 Å below.
- **Swapped architecture**: ECD1 sits above TMD2 and ECD2 above TMD1; likewise RD1 contacts NBD2
  and RD2 contacts NBD1.
- An **ACT domain** was identified within the regulatory domains, conserved across ABCA transporters.
- Substrate-free vs bound structures are near-identical (Cα RMSD 0.47–0.59 Å per domain) →
  **preformed binding pocket**.

### Substrate and transport mechanism

Substrate: **N-retinylidene-phosphatidylethanolamine (N-Ret-PE)**, the Schiff base adduct of
all-*trans*-retinal with phosphatidylethanolamine.

Binding pocket lies at the lumenal-leaflet level, formed by both TMDs and capped by an ECD1 loop:

- **Phosphate head group** — salt bridges from **R653** (TM2) and **R587** (ECD1).
- **Retinal moiety** — aromatic cage **W339, Y340, Y345, F348** (ECD1 "B-loop"), plus L1674/S1677
  (TM8) and L1812/L1815 (TM11).
- **Acyl chains** — L42 (TM1), I649/I650 (TM2), F1397 (TM7–ECD2 loop).
- UniProt independently annotates binding-site residues at **336, 338, 587, 653**, corroborating
  the B-loop / salt-bridge assignment.

Proposed **"lateral access and extrusion"** cycle:
1. Outward-facing conformation with preformed pocket.
2. N-Ret-PE enters laterally from the lumenal leaflet; stabilised by hydrophobic + ionic contacts.
3. ATP binding → NBD dimerisation → TMD closure and ECD rotation → pocket collapses → substrate
   extruded toward the cytoplasmic leaflet.

### Disease mechanism

1. Photon capture → all-*trans*-retinal released from opsin → condenses with PE → N-Ret-PE in disc lumen.
2. ABCA4 flips N-Ret-PE to the cytoplasmic face; RDH8 reduces all-*trans*-retinal to all-*trans*-retinol.
3. ABCA4 loss → N-Ret-PE persists → condenses with a second retinaldehyde → bisretinoids
   **A2PE-H2 → A2PE → A2E**.
4. After disc phagocytosis these accumulate as **lipofuscin** in RPE → RPE death → secondary
   photoreceptor degeneration.

### Epidemiology and clinical importance

- STGD1 is the commonest inherited juvenile macular dystrophy. Classical estimates
  **1:8,000–1:10,000**, carrier frequency ~2%.
- Control-cohort sequencing suggests carrier frequency may be as high as **6.0–6.4%**, implying
  prevalence nearer **1:870–1:1,000** (Riveiro-Alvarez et al.).
- ABCA4 variation produces a **phenotypic continuum** — STGD1, cone–rod dystrophy, RP-like disease —
  graded by residual transporter activity.
- **>1,000–1,200 disease-associated variants; >60% are missense.** ABCA4 is among the most
  VUS-burdened genes in ophthalmic genetics.
- Gene therapy and small-molecule trials now require genotype-based patient stratification, so
  missense misclassification has direct clinical consequence.
- In this project's own dataset: **812 / 3,915 (21%)** annotated variants are VUS.

### Key sources

- Scortecci et al. (2021) *Cryo-EM structures of the ABCA4 importer reveal mechanisms underlying
  substrate binding and Stargardt disease.* Nat Commun 12:5902.
  https://www.nature.com/articles/s41467-021-26161-7
- Liu et al. (2021) *Structural basis of substrate recognition and translocation by human ABCA4.*
  Nat Commun. https://www.nature.com/articles/s41467-021-24194-6
- RCSB PDB 7E7Q. https://www.rcsb.org/structure/7E7Q
- Lenis et al. (2018) *Expression of ABCA4 in the retinal pigment epithelium and its implications
  for Stargardt macular degeneration.* PNAS. https://www.pnas.org/doi/full/10.1073/pnas.1802519115
- *N-Retinylidene-PE is the preferred retinoid substrate for ABCA4 (ABCR).* JBC.
  https://www.jbc.org/article/S0021-9258(19)63150-9/fulltext
- *Clinical spectrum, genetic complexity and therapeutic approaches for retinal disease caused by
  ABCA4 mutations.* https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7544654/
- Riveiro-Alvarez et al. *Frequency of ABCA4 mutations in 278 Spanish controls.*
  https://pmc.ncbi.nlm.nih.gov/articles/PMC2743849/
- UniProt P78363. https://www.uniprot.org/uniprotkb/P78363/entry

---

## 2. ABCA4 missense mutation landscape

### Scale of the problem

ABCA4 is **the most polymorphic gene in retinal disease**.

| Metric | Value | Source |
|---|---|---|
| Variants catalogued in ClinVar | **>4,000** | Assessment of ABCA4 Genetic Variants (2025) |
| Proportion missense | **~41%** of reported variants | ibid. |
| Proportion classified VUS | **~47%** | ibid. |
| Missense with *conflicting* interpretations | **~12%** of the remainder | ibid. |
| Missense functionally studied in vitro | **<8%** | ibid. |
| Disease-associated variants (literature consensus) | >1,000–1,200 | Cremers et al. 2020 |
| Of disease alleles, missense | **>60%** | ibid. |

**Database discordance is itself a known problem**: ABCA4-LOVD reports up to **85%** of variants as
potentially pathogenic, whereas ClinVar reports **~40%** as likely pathogenic. Both are
submitter-reported and permit variable classification. This matters for label noise in any
supervised analysis using ClinVar/LOVD labels.

### The reference classification resource

**Cornelis et al. 2023** (*Human Mutation*) — "Compendium of Clinical Variant Classification for
**2,246** Unique ABCA4 Variants", using a **modified ACMG/AMP framework** tuned to ABCA4 (Tavtigian
point system + ClinGen recommendations), covering literature to **31 December 2020**.

*Numbers below verified against the published full text (not the preprint):*

- **2,246** unique variants from ABCA4-LOVD. (The medRxiv preprint says **2,247** — cite carefully.)
- **1,248** variants classified (Likely) Pathogenic; **194** (Likely) Benign.
- **1,442 of 2,246** received a classification other than VUS — more than double their 2017 effort.
- **Missense specifically: 431 (likely) pathogenic, 33 likely benign, 627 VUS.**
- Null variants: 752 total, of which 24 (3%) remain VUS. Synonymous: 86 total, 5 (L)P, 67 (L)B.
- Point thresholds: benign ≤−7, likely benign −6 to −1, VUS 0–5, likely pathogenic 6–9,
  pathogenic ≥10.
- A **corrigendum was issued in 2025** — check which version is cited.

> The **LOVD 85% vs ClinVar ~40%** discordance figure quoted above originates from this paper's
> introduction (verified verbatim).

> Note: this project's dataset contains 51 variants sourced from "Cornelis et al., 2022".

### Domain distribution — mutations are not uniform

> ⚠ **UNVERIFIED.** A claim of "3–4 hotspots — ECD1, NBD1, pre-TMD2, NBD2" appeared in a search
> summary, but I could not trace it to a primary source (it is *not* in Garces et al. 2021, which
> contains no hotspot language). **Do not cite this without finding the original.** The project's
> own data can establish the domain distribution directly and more defensibly — see the
> region breakdown produced by `scripts/02_explore_discordance.py`.

Mechanistically one would *expect* enrichment in ECD1 (largest domain, carries the substrate-capping
B-loop and most disulfides) and in NBD1/NBD2 (catalytic folds where Walker-motif disruption is
immediately deleterious) — but treat that as a hypothesis, not a published finding.

**ECD2-specific finding** (In Silico Prioritization of VUS in ABCA4, 2025): four **conserved
functional motifs (CCMs)** identified by ABCA-subfamily alignment —

| Motif | Residues |
|---|---|
| CCM1 | 1392–1412 |
| CCM2 | 1510–1542 |
| CCM3 | 1610–1645 |
| CCM4 | 1654–1662 |

Variants predicted pathogenic by all three tools had **2.2-fold higher odds** of falling in a CCM,
and **90.4%** had destabilising ΔΔG.

### Functional severity classification

**Garces et al. 2021** (*IJMS*, Molday lab) — 38 disease-causing **TMD** missense variants expressed
in HEK293T, assayed for expression, basal/substrate-stimulated ATPase, and N-Ret-PE binding:

| Class | Phenotype |
|---|---|
| **Class 1 — severe** | Markedly reduced expression; basal ATPase not stimulated by N-Ret-PE |
| **Class 2 — moderate** | Partial reduction in expression; modest N-Ret-PE stimulation |
| **Class 3 — mild** | Expression and function comparable to WT |

Mechanistically instructive outlier: **p.R653C** shows *normal* expression and basal ATPase but
**loses substrate binding and ATPase activation** — i.e. a specific binding-site lesion rather than
a folding defect. Most STGD1 missense variants, by contrast, act via **misfolding/destabilisation**.

> **Relevance to this project:** two distinct pathogenic mechanisms exist — (a) global
> destabilisation/misfolding, (b) specific loss of substrate binding or catalysis with intact fold.
> A ΔΔG-driven feature set will capture (a) well and (b) poorly; a conservation-driven model may do
> the reverse. This is a plausible axis along which AlphaMissense and ESM1b diverge.

### Allele severity spectrum and genotype–phenotype

**JCI Insight 2022** genotype–phenotype correlation matrix defines a graded allele series:

| Class | Examples | Behaviour |
|---|---|---|
| **Mild / hypomorphic** | p.Gly1961Glu, p.Asn1868Ile, p.Ala1038Val, p.Ile1562Thr, p.Arg2030Gln | "**Clinical dominance**" — consistent mild phenotype regardless of allele in trans; delayed onset, foveal sparing |
| **Moderate** | mostly missense; ~**35%** of alleles | Uniformly distributed across prognosis categories; no distinguishing features |
| **Severe** | p.Ala1598Asp, p.Thr1019Met, c.5714+5G>A | Exclusively poor outcomes |
| **Null (PVS1)** | frameshift, stop-gain, canonical splice | — |

Additive severity of the allele in trans correlates with prognosis for moderate/severe
combinations, but mild alleles stay benign in all pairings.

### Hypomorphic alleles — the key confounder for population-frequency filtering

- **p.Asn1868Ile (c.5603A>T)**: MAF **>6.5–7%** in the general population, yet causal when in trans
  with a severe allele. **Penetrance <5%** (calculated 3.4% or 6.8% depending on prevalence
  estimate; 2.6–5.2% using nFE-ExAC). Phenotype: onset in 4th decade, **foveal sparing in 85%**.
- **p.Gly1961Glu**: most frequent pathogenic ABCA4 variant; frequency up to **10% in the Somali
  population**; hypomorphic.

> **Directly relevant to the gnomAD sensitivity analysis in this project's methods.** Common,
> low-penetrance, genuinely pathogenic alleles are exactly the variants where a population-frequency
> prior and an evolutionary-constraint prior disagree. Including vs excluding gnomAD variants is
> therefore not a cosmetic robustness check — it changes the composition of the discordant set.

### Founder effects / population structure

- **p.Arg1129Leu** — Spanish founder allele, **9.62% (15/156)** of alleles in a Spanish cohort.
- **p.Gly1961Glu** and the complex allele **p.[Leu541Pro; Ala1038Val]** — German origin.
- **p.Leu2027Phe** — common allele, mild structural/functional effect, relatively preserved foveal
  architecture.

Ancestry-skewed allele frequencies mean gnomAD-derived features are not ancestry-neutral.

### Prior work on predictor disagreement in ABCA4 (the gap)

The only directly comparable analysis found (In Silico Prioritization of VUS in ABCA4, 2025) used
**PolyPhen-2, SIFT and MutationTaster** on **244 ECD2** missense variants and tallied a consensus:

| Tool | % called pathogenic |
|---|---|
| MutationTaster | 76.2% |
| PolyPhen-2 | 67.6% |
| SIFT | 39.8% |

Consensus bins: PAZT (0 tools) 46 variants, PAOT (1) 31, PATT (2) 84, PAAT (3) 83. All-three-agree
captured 55.1% of known pathogenic variants; two-or-three captured 92.8%.

> **Gap this project fills:** that study (i) used a single domain, (ii) used legacy predictors, and
> (iii) treated disagreement as noise to be resolved by voting rather than as **signal to be
> modelled**. No published work models the *direction* of AlphaMissense vs ESM1b disagreement
> across full-length ABCA4 using biophysical features.

### Key sources

- *Assessment of ABCA4 Genetic Variants: Current Landscape and Future Prospects.*
  https://pmc.ncbi.nlm.nih.gov/articles/PMC12967163/
- Cornelis et al. (2023) *Compendium of Clinical Variant Classification for 2,246 Unique ABCA4
  Variants…* Hum Mutat. https://onlinelibrary.wiley.com/doi/10.1155/2023/6815504
  (corrigendum 2025: https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12449092/)
- Garces et al. (2021) *Functional Characterization of ABCA4 Missense Variants Linked to Stargardt
  Macular Degeneration.* IJMS 22:185. https://pmc.ncbi.nlm.nih.gov/articles/PMC7796138/
- *Functional Characterization of ABCA4 Missense Variants Aids Variant Interpretation and Phenotype
  Prediction.* IOVS 2024. https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11305421/
- *A genotype-phenotype correlation matrix for ABCA4 disease based on long-term prognostic
  outcomes.* JCI Insight 2022. https://pmc.ncbi.nlm.nih.gov/articles/PMC8855796/
- Zernant et al. *Frequent hypomorphic alleles account for a significant fraction of ABCA4 disease…*
  https://ncbi.nlm.nih.gov/pmc/articles/PMC5786429
- *Penetrance of the ABCA4 p.Asn1868Ile Allele in Stargardt Disease.* IOVS.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC6735614/
- *In Silico Prioritization of Variants of Uncertain Significance in ABCA4 Reveals Conserved
  Functional Motifs.* https://pmc.ncbi.nlm.nih.gov/articles/PMC13532725/
- ClinGen ABCA4 Variant Curation Expert Panel. https://clinicalgenome.org/affiliation/50140/

---

## 3. ESM1b

### What it is

**ESM-1b** (Evolutionary Scale Modeling) is a **protein language model** — a transformer trained
purely on protein sequence, with no supervision on clinical labels, structures, or functional assays.

| Property | Value |
|---|---|
| Architecture | Transformer, **33 layers**, **650M parameters** |
| Training data | **~250M sequences**, UniRef50 representatives, all organisms |
| Training objective | **Masked language modelling** — predict masked residue from sequence context |
| Supervision on pathogenicity | **None** (zero-shot) |
| Max context length | **1,022 residues** |

Original model: Rives et al. (2021) PNAS. Variant-effect application: **Brandes, Goldman, Wang, Ye
& Ntranos (2023), *Nature Genetics* 55:1512–22** — which generated predictions for **~450 million
possible missense variants across all 42,336 human protein isoforms**.

### How the score is computed

The variant effect score is the **log-likelihood ratio (LLR)** between mutant and wild-type amino
acid at the position, given the surrounding sequence:

```
LLR = log P(mutant aa | sequence context) − log P(wild-type aa | sequence context)
```

More negative ⇒ the substitution is less compatible with the sequence context ⇒ more likely damaging.
The scale is unbounded and continuous (unlike AlphaMissense's [0,1] calibrated probability).

**Published threshold: LLR ≤ −7.5** — chosen as the approximate **intersection of the pathogenic and
benign score distributions**, not by formal optimisation. It yields **TPR 81% / TNR 82%** across the
ClinVar and HGMD benchmark sets.

> ⚠ Methodological note for write-up: the −7.5 cut-point is an *empirically eyeballed* distribution
> crossing point, not a calibrated probability. This is a real asymmetry against AlphaMissense's
> threshold, which was set to a target 90% precision. Worth stating explicitly when describing how
> "discordance at published thresholds" is defined.

### Benchmark performance (Brandes et al. 2023)

| Benchmark | ESM1b | EVE (comparator) |
|---|---|---|
| ClinVar ROC-AUC | **0.905** | 0.885 |
| HGMD / gnomAD ROC-AUC | **0.897** | 0.882 |
| 28 deep mutational scans (Spearman) | **0.422** | 0.407 |
| TPR at 5% FPR (ClinVar) | 60% | — |
| TPR at 5% FPR (HGMD/gnomAD) | 61% | — |

### Handling of long proteins — critical for ABCA4

Self-attention scales quadratically, so ESM1b is capped at **1,022 residues**. Longer proteins are
handled by a **sliding window** scheme:

- Tile the sequence with 1,022-residue windows from **both ends**, consecutive windows overlapping by
  exactly **511 residues** (step = 511).
- A variant appearing in several windows gets a **sigmoid-weighted average** of its per-window LLRs,
  down-weighting scores near window edges.

Exact wording from the paper (verified against the published Methods, "Handling long sequences"):
windows are generated *from both ends* with exactly 511-aa overlap **"until windows from both ends
met at the center"**; if the central overlap is <511 aa an extra central window is added. By
construction **each residue is covered by 1–3 windows**. (~12% of human proteins exceed 1,022 aa.)

**ABCA4 is 2,273 aa — more than 2× the context limit.** Derived window layout (own calculation
applying the published rule; verified to reproduce the paper's ≤3-window constraint):

| Window | Residues |
|---|---|
| 1 | 1 – 1022 |
| 2 | 512 – 1533 |
| 3 | 741 – 1762 |
| 4 | 1252 – 2273 |

Central windows are (512–1533) and (741–1762); their overlap is 793 aa ≥ 511, so **no extra central
window is added**. Coverage: 1,022 residues in 1 window, 687 in 2, 564 in 3 — max 3, as the paper
specifies.

**Maximum sequence separation ESM1b can ever jointly model in ABCA4 = 1,021 residues.**

Applying this to the structural contacts from section 1:

| Contact pair | Sequence separation | Co-observed in any window? |
|---|---|---|
| ECD1 aromatic cage W339 ↔ TM11 L1815 | 1,476 | **No** |
| ECD1 B-loop F348 ↔ TM8 L1674 | 1,326 | **No** |
| TM1 L42 ↔ TM11 L1815 | 1,773 | **No** |
| NBD1 (~1045) ↔ NBD2 (~2054) | 1,009 | **No** (within 1,021, but no window spans both) |
| ECD1–ECD2 disulfide C641 ↔ C1490 | 849 | Yes (1 window) |
| R587 (ECD1) ↔ R653 (TM2) | 66 | Yes (2 windows) |

> ### 🔑 Central hypothesis this generates
>
> The **N-Ret-PE binding pocket is assembled from residues spanning ~1,770 residues of sequence**
> (TM1 L42, TM2 I649–R653, ECD1 W339–F348/R587, TM8 L1674/S1677, TM11 L1812/L1815, TM7–ECD2 loop
> F1397). **ESM1b physically cannot see these residues in a single context window.** Likewise the
> **NBD1:NBD2 catalytic dimer interface** and the **domain-swapped ECD1↔TMD2 / RD1↔NBD2 architecture**
> are invisible to it.
>
> AlphaMissense, which conditions on AlphaFold-derived 3D structural context, has no such constraint —
> spatial proximity is available to it regardless of sequence separation.
>
> **Prediction:** discordance should be enriched — and specifically skewed toward the
> **AM-pathogenic / ESM-benign direction** — at residues whose functional importance derives from
> *long-range* 3D contacts: the binding pocket, the NBD dimer interface, and domain-swap interfaces.
> Conversely, **ESM-pathogenic / AM-benign** calls should concentrate where local sequence
> conservation is high but structural context is unremarkable or poorly modelled — e.g. within the
> flexible/disordered stretches of ECD1, or lineage-specific conserved motifs.
>
> This is directly testable with the feature set already in hand (Consurf, MTR, IUPRED/ANCHOR,
> DDmut, interaction-shell counts) plus a domain annotation derived from the UniProt boundaries in
> section 1.

### What ESM1b does *not* model (stated limitations)

- **No explicit 3D structure**, no protein stability term, no cellular context.
- Edge effects from windowing may persist despite sigmoid weighting.
- Isoform-sensitive: alternative splicing can markedly change predictions.
- Measured DMS phenotypes are imperfect proxies for clinical phenotype.
- Threshold is distribution-derived, not probability-calibrated.

### Key sources

- Brandes N, Goldman G, Wang CH, Ye CJ, Ntranos V (2023) *Genome-wide prediction of disease variant
  effects with a deep protein language model.* Nat Genet 55:1512–22.
  https://www.nature.com/articles/s41588-023-01465-0
- Preprint (open access, full methods): https://www.biorxiv.org/content/10.1101/2022.08.25.505311v1.full
- Rives A et al. (2021) *Biological structure and function emerge from scaling unsupervised learning
  to 250 million protein sequences.* PNAS.
- ESM code/models: https://github.com/facebookresearch/esm
- *Advancing variant effect prediction using protein language models.* Nat Genet 2023 (commentary).
  https://www.nature.com/articles/s41588-023-01470-3

---

## 4. AlphaMissense

### What it is

**AlphaMissense** (Cheng et al., *Science* 381:eadg7492, 2023; Google DeepMind) is an adaptation of
**AlphaFold2** fine-tuned to predict missense pathogenicity. Unlike ESM1b it is **not a pure
sequence model** — it inherits AlphaFold's Evoformer stack and therefore conditions on **MSA-derived
evolutionary couplings and predicted 3D structural context**.

> ✅ **Verified against the primary text** (Cheng et al., Science 381:6664, read in full 2026-09-17
> via institutional browser session — the article is in fact **free access**; earlier 403s were
> Cloudflare bot protection, not a paywall).

### ✅ RESOLVED: AlphaMissense crops **spatially**, ESM1b crops **sequentially**

Figure 1A states the model input is the reference sequence *"cropped to length (L) = 256 residues"*,
which raised the question of whether AlphaMissense is *also* context-limited at inference — and
whether the Axis 1 asymmetry therefore holds at all.

**Settled from the released source code** (`google-deepmind/alphamissense`,
`alphamissense/data/pipeline_missense.py`, read 2026-09-17). The `Cropper` class implements **two**
crop-selection strategies and chooses between them at inference:

```python
def _choose_crop_region(self, chain):
    if (chain['all_atom_mask'] == 0).all():   # Structure not found.
      chain_keep_masks = self._contiguous_crop_selection(chain)
    else:
      chain_keep_masks = self._spatial_crop_selection(chain)
```

- `_contiguous_crop_selection` — fallback when **no structure is available**: a contiguous
  sequence window centred on the variant.
- `_spatial_crop_selection` — used **whenever an AlphaFold structure exists**: computes the
  minimum inter-atomic distance from the variant residue to every other residue and keeps the
  `crop_size` residues **closest in 3D space**, irrespective of sequence separation.

ABCA4 has an AlphaFold DB structure, so the **spatial** branch applies.

> ### 🔑 This confirms Axis 1 and makes it mechanically precise
>
> Neither model sees the whole protein. The difference is the **selection principle**:
>
> | | Crop selected by | Consequence for ABCA4 |
> |---|---|---|
> | **ESM1b** | **Sequence adjacency** — contiguous 1,022-aa windows | W339 and L1815 are 1,476 residues apart, so they are **never co-observed**, however close they are in 3D |
> | **AlphaMissense** | **3D proximity** — nearest residues by minimum inter-atomic distance | Residues in contact are retained **regardless of sequence separation**, so the binding pocket is kept intact |
>
> The N-Ret-PE pocket spans ~1,770 residues of sequence but is spatially compact. A spatial crop
> centred on any pocket residue retains the other pocket residues; a contiguous sequence window
> cannot. **This is the asymmetry the hypothesis requires, now established from implementation
> rather than assumed.**
>
> Note this is a *stronger* claim than the original framing ("AlphaMissense has structure, so no
> constraint"). It is not that AlphaMissense is unconstrained — it is that its constraint operates
> in a different metric space.

*Caveat to state:* the `crop_size` used to generate the released human predictions is not specified
in the public code. The argument does not depend on its value — only on the selection being spatial —
but do not assert a specific inference crop size.

### Two-stage training

**Stage 1 — structure pretraining.**
Same as AlphaFold, but with **higher weight on the masked MSA reconstruction loss**. The Evoformer
stack is trained simultaneously on (a) the structure prediction task and (b) an unsupervised masked
language-modelling task. It is (b) that yields the **structure-aware** variant score.

**Stage 2 — variant fine-tuning on weak population-frequency labels.**
Binary classification with *proxy* labels — **no clinical annotations are used**:

| Proxy label | Definition |
|---|---|
| **Benign** | Missense variants **observed / frequent in human *or* primate populations** |
| **Pathogenic** | Human missense variants **not observed** in those populations |

Human and primate benign variation is **pooled**, following the PrimateAI approach. Benign variants
are split into clusters by **minor allele frequency**, with loss weights that **reduce the
contribution of rare variants**. For each benign variant a pathogenic-set variant is sampled and
given the **same loss weight** (matched sampling).

Three further details confirmed from the primary text that were absent from earlier notes:

- **Self-distillation.** Preliminary AlphaMissense models are used to *filter out* unobserved
  variants predicted likely benign, and fine-tuning is then repeated on the filtered training set.
  The authors are explicit that the label set is noisy — *"many unobserved variants are potentially
  benign."*
- **Six-model ensemble.** Final predictions are the average of six models: three independently
  trained (minor hyperparameter differences), each run twice with MSA diversity filtering and once
  without.
- **Evaluation set.** A subset of ClinVar (1,263 pathogenic, 1,263 benign) is used for model
  selection and hyperparameter optimisation, and training stops when it overfits that set.

**Ablation findings (fig. S6):** both stages are essential; masked-MSA pretraining *without*
structure loss is **not sufficient**, so structure prediction genuinely contributes. Primate variants
and very-low-MAF human variants were only *mildly* helpful on ProteinGym and not at all on ClinVar.

### Output and thresholds

Raw scores are **calibrated against ClinVar** so they approximate the probability a variant is
clinically pathogenic — a bounded **[0, 1]** scale.

| Range | Class |
|---|---|
| **< 0.34** | Likely benign |
| **0.34 – 0.564** | Ambiguous / uncertain |
| **≥ 0.564** | Likely pathogenic |

Thresholds were chosen to give **90% precision on ClinVar**.

Coverage: all **71M** possible human missense variants; **89% classified** — **57% likely benign**,
**32% likely pathogenic**.

Calibration procedure (verified): a **univariate logistic regression** fitted on a balanced ClinVar
validation set of **2,526 variants**, so calibrated scores approximate the probability of clinical
pathogenicity. Thresholds chosen for **90% expected precision in both classes**, following EVE.

> ### 🔑 The authors' own calibration caveat — directly relevant to the ambiguous band
>
> Verbatim from the paper: *"as the majority of predictions are close to 0 or 1, the calibrations
> for scores between 0.2 and 0.8 are likely less accurate."*
>
> **The entire ambiguous band (0.34–0.564) sits inside the range AlphaMissense's own authors say is
> poorly calibrated.** Since 358 of the 975 ESM-direction variants fall in that band (pre-exclusion
> cohort; **311 of 852** after the COSMIC/Cornelis exclusions),
> more than a third of that class rests on scores the model's creators flag as unreliable.
>
> This materially strengthens the case for **excluding the ambiguous band from the primary analysis**
> rather than treating exclusion as a secondary sensitivity check (open question Q2 in the supervisor
> report). It is now an argument from the source, not a stylistic preference.

### 🔑 Circularity with population frequency — critical for the gnomAD analysis

AlphaMissense's benign proxy label *is* "observed in human population data". Independently, **ACMG/AMP
guidelines use population allele frequency (BA1/BS1) as evidence for benign classification.** This
creates **data circularity with respect to ClinVar labels**, and reported AlphaMissense performance
**depends strongly on the gnomAD MAF composition of the evaluation set**.

Consequences for this project:

1. **gnomAD variants are, almost by construction, AlphaMissense's benign training signal.** A variant
   present in gnomAD is more likely to have been (or to resemble) a Stage-2 "benign" example.
2. **ESM1b carries no such bias** — it never saw human population frequency data at all.
3. **Therefore including gnomAD variants should preferentially inflate the ESM-direction class**
   (ESM1b-pathogenic / AlphaMissense-benign), because AM is systematically pulled toward benign on
   exactly those variants.
4. This makes the with/without-gnomAD comparison a **test of a mechanistic prediction**, not just a
   robustness check — and it interacts directly with the **hypomorphic allele** problem from
   section 2 (p.Asn1868Ile at ~7% MAF, p.Gly1961Glu up to 10% in Somali populations: common in
   gnomAD *and* genuinely pathogenic).

> Framing suggestion: "AlphaMissense's benign supervision derives from population observation, so
> variants ascertained from gnomAD are not exchangeable with those ascertained from ClinVar/LOVD
> when evaluating AM–ESM1b concordance."

### Structural-context performance — AlphaMissense is not uniform across a protein

**Tordai et al. (2024), *Scientific Data*** — "Analysis of AlphaMissense data in different protein
groups and structural context". Highly relevant because it explicitly analysed **ABC transporters**.

Table 1 columns are: n(protein), n(mutation), PPV, TPR, F1, aucROC, MCC. Verified rows:

| Set | n(protein) | n(mutation) | PPV | TPR | aucROC | **MCC** |
|---|---|---|---|---|---|---|
| ALL | 11,486 | 107,681 | 0.829 | 0.776 | 0.870 | **0.697** |
| **ABC transporters** | **42** | **1,557** | **0.770** | **0.948** | **0.882** | **0.646** |
| TM proteins (HTP85) | 1,653 | 16,015 | 0.815 | 0.855 | 0.872 | 0.704 |
| — TM regions only | 1,653 | 1,997 | 0.895 | 0.900 | 0.872 | **0.745** |
| — non-TM regions | 1,653 | 14,018 | 0.799 | 0.845 | 0.870 | 0.694 |
| **CFTR vs ClinVar** | 1 | 207 | 0.884 | 1.000 | 0.975 | **0.478** |
| **CFTR vs CFTR2** | 1 | 119 | 0.961 | 0.961 | 0.852 | **0.725** |
| MemMoRF | 35 | **21** | 0.462 | 1.000 | 0.846 | **0.496** |
| low-quality AlphaFold | 12 | 327 | 0.828 | 0.358 | 0.831 | 0.481 |
| — same, pLDDT<50 removed | 12 | 126 | 0.828 | 0.571 | 0.819 | 0.573 |
| soluble | 7,938 | 73,816 | 0.831 | 0.746 | 0.867 | 0.686 |
| — same, pLDDT<50 removed | 7,938 | 44,045 | 0.832 | 0.785 | 0.843 | 0.660 |

**ABCA4 sits in the ABC-transporter row: MCC 0.646, below the 0.697 all-protein baseline.**

Verified narrative claims:
- AlphaMissense performed **better on TM regions (88% correct, 6% failed) than soluble (85%, 8%)**.
- The authors state MCC **exceeded 0.6 for all but two groups**, attributing the exceptions to
  **sparse input data for MemMoRFs** and **compromised ClinVar data quality for CFTR**.

> ⚠ **Two caveats I initially overstated and have corrected:**
> 1. The **MemMoRF MCC of 0.496 rests on just 21 mutations.** It is too sparse to carry the claim
>    "AlphaMissense is weak in disordered regions" on its own — the authors say so themselves.
> 2. **Removing pLDDT<50 residues does not uniformly improve metrics.** It helps the low-quality
>    AlphaFold subset (MCC 0.481 → 0.573) but *worsens* the soluble set (0.686 → 0.660).

Only **8 of 122** CFTR2 variants were mispredicted, with **no structural clustering** of errors.
The authors attribute the poor ClinVar number to **compromised ClinVar data quality**, not model
failure — benign variants are rare and pathogenic ones over-represented for CFTR.

> **Direct read-across to ABCA4.** Section 2 documented exactly this pathology in ABCA4:
> LOVD calls up to 85% of variants pathogenic while ClinVar calls ~40% likely pathogenic, and ~47%
> remain VUS. So apparent AlphaMissense "errors" on ABCA4 ClinVar labels may substantially reflect
> **label quality**, not model behaviour. Since this project models **inter-predictor disagreement**
> rather than agreement with ClinVar, it is partly insulated from this — a genuine methodological
> strength worth stating explicitly.
>
> Also note: **ABCA4 combines both regimes** — 12 TM helices (where AM is strongest) *and* large
> ECDs containing flexible/disordered stretches (where AM is weakest, MCC ≈ 0.5). The IUPRED and
> ANCHOR features in this dataset directly index that axis.

### Stated limitations

- **Not intended for direct clinical use** (authors' own caveat); ClinGen treats calibration for
  PP3/BP4 with caution partly because of the circularity above.
- **Not disease-specific** — one score per variant regardless of condition.
- **Lacks interpretability**; does not assess *functional* mechanism.
- Inherits AlphaFold failure modes: unreliable where pLDDT is low or the region is disordered.
- Depends on MSA depth — shallow alignments degrade predictions.

### Key sources

- Cheng J et al. (2023) *Accurate proteome-wide missense variant effect prediction with
  AlphaMissense.* Science 381:eadg7492. https://www.science.org/doi/10.1126/science.adg7492
- DeepMind summary. https://deepmind.google/blog/a-catalogue-of-genetic-mutations-to-help-pinpoint-the-cause-of-diseases/
- *Predicting variant pathogenicity with AlphaMissense.* Nat Rev Genet 2023.
  https://www.nature.com/articles/s41576-023-00668-9
- Tordai H, Torres O et al. (2024) *Analysis of AlphaMissense data in different protein groups and
  structural context.* Sci Data. https://pmc.ncbi.nlm.nih.gov/articles/PMC11094042/
- *Making sense of missense: challenges and opportunities in variant pathogenicity prediction.*
  https://pmc.ncbi.nlm.nih.gov/articles/PMC11683568/
- *Comprehensive evaluation of AlphaMissense predictions by evidence quantification for VUS.*
  https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11666499/
- *Calibration of additional computational tools expands ClinGen recommendation options for PP3/BP4.*
  https://www.biorxiv.org/content/10.1101/2024.09.17.611902.full.pdf

---

## 5. How ESM1b and AlphaMissense differ

### Side-by-side

| Axis | **ESM1b** | **AlphaMissense** |
|---|---|---|
| Base model | Transformer PLM (650M params, 33 layers) | AlphaFold2 Evoformer |
| Input | **Single sequence only** | Sequence + **MSA** + **predicted 3D structure** |
| Training corpus | UniRef50, ~250M sequences, all organisms | AlphaFold training set + human/primate population variants |
| Supervision | **None** — fully zero-shot | **Weak** — population-frequency proxy labels |
| Sees human population data? | **No** | **Yes — it is the fine-tuning signal** |
| Score | Log-likelihood ratio, unbounded, negative = damaging | Calibrated probability [0, 1], high = damaging |
| Published threshold | **≤ −7.5** — intersection of score distributions; TPR 81% / TNR 82% | **≥ 0.564** — set for **90% precision** on ClinVar |
| Context limit | **1,022 aa** → sliding windows for longer proteins | No equivalent sequence-length constraint |
| Explicit structure | **None** | **Yes** |
| Explicit stability term | No | No (but structure-conditioned) |

> The two "published thresholds" are **not calibrated on the same principle** — one is a
> distribution crossing point, the other a precision target. State this in the methods.

### Head-to-head benchmark performance

They are close to statistically indistinguishable on clinical benchmarks:

- **Genome Biology 2024** (benchmarking VEPs by ability to infer human traits): AlphaMissense
  outperformed most predictors **except REVEL, VARITY, ESM1b and ESM1v**, for which FDR exceeded the
  significance cutoff — i.e. **no significant difference between AlphaMissense and ESM1b**.
- **MAVE correlation** (one protein analysis): AlphaMissense ρ = **0.47**, ESM1v 0.41,
  **ESM1b 0.40**, EVE 0.32.
- On ClinVar, AlphaMissense, EVE and ESM1b are all among the top unsupervised predictors.

> This matters for framing: **neither tool is "the right answer"**. Where they disagree, one is not
> obviously correct. That legitimises modelling the *direction* of disagreement as a property of the
> variant rather than as one tool's error.

### Discordance is systematic, not random

**"Why variant effect predictors and multiplexed assays agree and disagree"** (bioRxiv 2025) —
analysed five VEPs including AlphaMissense and ESM-1v:

- Discordance **"is not random but reflects fundamental differences in how each method infers
  functional impact."**
- **VEPs overcall pathogenicity at buried / hydrophobic residues** (interior and interfaces).
- **All transmembrane regions showed VEPs predicting more pathogenicity** than assays —
  TM helices are hydrophobic, so VEPs treat them like protein interior.
- **VEPs undercall in intrinsically disordered regions**, which have low sequence constraint.
- VEPs over-weight "conventionally damaging" substitutions (hydrophobic→charged, bulky→small) and
  under-weight "conventionally neutral" ones (charged→charged, small→small).
- Agreement was **lowest in disordered regions**, especially among population-free VEPs.
- Active-site residues are the **most concordantly** predicted across methods.

### Mechanism-class blind spot (both tools)

Gerasimavicius, Livesey & Marsh: **nearly all VEPs underperform on non-loss-of-function mutations**
(gain-of-function, dominant-negative), even purely conservation-based ones. DN mutations are enriched
at interfaces; dominant non-LOF mutations have much milder structural effects.

> **Favourable for this project:** ABCA4 disease is **recessive loss-of-function**, so both predictors
> are operating inside their competence. Disagreement is therefore less likely to be an artefact of
> mechanism-class failure and more likely to reflect the structure-vs-sequence axis of interest.

---

### 🔑 Four predicted axes of AM–ESM1b disagreement in ABCA4

Synthesis of sections 1–4. Axes 1 and 2 are **specific to this protein and this pair of tools**, and
are the novel contribution.

#### Axis 1 — Sequence-adjacency vs spatial-proximity cropping ✅ *mechanism verified*

Both models crop their input; they differ in **what metric defines the crop**.

- **ESM1b** tiles contiguous **1,022-residue sequence windows**. In ABCA4 (2,273 aa) residues
  separated by more than 1,021 in sequence are **never co-observed**, however close in 3D.
- **AlphaMissense** selects the crop by **minimum inter-atomic distance to the variant** whenever an
  AlphaFold structure exists (verified in `pipeline_missense.py` — see section 4). Spatially
  proximate residues are retained **irrespective of sequence separation**.

The N-Ret-PE pocket spans ~1,770 residues of sequence yet is spatially compact; the NBD1:NBD2
interface spans ~1,009 and is split by ESM1b's tiling.

**Prediction:** **AM-direction** enriched at the binding pocket, the NBD dimer interface, and the
domain-swap interfaces (ECD1↔TMD2, RD1↔NBD2) — i.e. wherever function depends on contacts that are
close in space but distant in sequence.

*Empirical support so far:* ECD1 — which contains the pocket's aromatic cage (W339–F348) and R587 —
shows a 34.3% AM-direction share of discordant variants against 1–8% elsewhere; binding-pocket
residues show 43.3% discordance vs 27.9% elsewhere (n = 30, weak).

#### Axis 2 — Population frequency exposure (section 4)

AlphaMissense's benign proxy label *is* "observed in human/primate populations"; ESM1b never saw
human population data. Documented circularity between AM and allele frequency.

**Prediction:** **ESM-direction** enriched among gnomAD-ascertained variants, and specifically among
**hypomorphic alleles** (p.Asn1868Ile ~7% MAF, p.Gly1961Glu up to 10% in Somali populations) that are
common *and* pathogenic. This is what the with/without-gnomAD comparison tests.

#### Axis 3 — Disorder / low-confidence structure

AlphaMissense degrades in disordered regions (MemMoRF MCC **0.496**) and where pLDDT is low; ESM1b
has no structural crutch to lose but also relies on positional conservation, which is weak in IDRs.
ABCA4's large ECDs contain flexible stretches.

**Prediction:** elevated **disagreement rate** (both directions) in high IUPRED/ANCHOR regions;
direction less certain a priori — genuinely exploratory.

#### Axis 4 — Stability vs evolutionary constraint (from the two ABCA4 disease mechanisms, section 2)

ABCA4 missense pathogenicity arises through **(a) destabilisation/misfolding** — the majority — and
**(b) specific loss of substrate binding or catalysis with an intact fold** (e.g. p.R653C). A
structure-conditioned model should track (a); a sequence-evolution model should track (b) via
conservation.

**Prediction — expected coefficient signs in the logistic regression.** Positive = AM-direction,
negative = ESM-direction, per the project's stated convention:

> ### ⚠️ SUPERSEDED — the signs in this table are wrong, and are kept deliberately
>
> This table was written assuming `DDmut_score` is **positive** when destabilising and
> `Consurf_score` **positive** when conserved. Both run the other way. Verified afterwards
> from the DDMut paper and the ConSurf documentation, and independently from the data
> (higher `Consurf_score` correlates ρ = +0.652 with the ESM1b LLR and ρ = −0.712 with
> AlphaMissense, and ClinVar-pathogenic variants sit at −0.603 against benign at +0.121).
>
> The **corrected** signs are in `analysis_plan.md` and in every notebook: `DDmut_score`
> **−**, `Consurf_score` **+**, `MTR_score` **+**. The biological hypotheses never changed;
> only the arithmetic sign expected of each coefficient did.
>
> It is left uncorrected here because this document records what was predicted *in advance*.
> Editing a prediction to match what was later found is the thing pre-registration exists to
> prevent — the same reason the plan's feature table keeps its three original TBDs. **Do not
> quote the signs below.**

| Feature family | Columns in `ABCA4_mutations_annotated_with_features.csv` | Predicted sign |
|---|---|---|
| Stability / ΔΔG | `DDmut_score` | **+** (AM) |
| Packing / burial | `HH:*`, `PP:*`, `HP:*` shells, `Proximal`, `VDW`, `VDWClash` | **+** (AM) |
| Physicochemical severity | `Envision_deltavolume`, `Envision_deltaWeight`, `Envision_deltaPI`, `Hydro` | **+** (AM) |
| Interaction-network disruption | `d_Hbond`, `d_Ionic`, `d_Aromatic`, `d_Hydrophobic`, … | **+** (AM) |
| Evolutionary conservation | `Consurf_score`, `Demask_*`, `Envision_delta_PSIC` | **−** (ESM) |
| Regional constraint | `MTR_score` | **−** (ESM) |
| Disorder | `IUPRED_score`, `ANCHOR_score` | ambiguous — exploratory |

> ⚠ **Check sign conventions before interpreting.** `DDmut_score` and `Consurf_score` both use
> conventions where *negative* can mean *more* destabilising / *more* conserved. Verify each
> feature's direction against its source documentation before assigning biological meaning to a
> coefficient, or the interpretation will invert.

> **Methodological strength:** these are *a priori* predictions derived from published model
> architecture and ABCA4 biology, not post-hoc rationalisation of fitted coefficients. Stating them
> before fitting makes the analysis confirmatory rather than exploratory and is much more defensible
> at review.

### Key sources

- *Benchmarking computational variant effect predictors by their ability to infer human traits.*
  Genome Biol 2024. https://genomebiology.biomedcentral.com/articles/10.1186/s13059-024-03314-7
- *Why variant effect predictors and multiplexed assays agree and disagree.* bioRxiv 2025.
  https://www.biorxiv.org/content/10.1101/2025.07.31.667868v1.full
- Livesey BJ & Marsh JA (2023) *Updated benchmarking of variant effect predictors using deep
  mutational scanning.* Mol Syst Biol. https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10407742/
- Livesey BJ & Marsh JA *Variant effect predictor correlation with functional assays is reflective
  of clinical classification performance.* https://pmc.ncbi.nlm.nih.gov/articles/PMC12016141/
- Gerasimavicius L, Livesey BJ, Marsh JA (2022) *Loss-of-function, gain-of-function and
  dominant-negative mutations have profoundly different effects on protein structure.* Nat Commun.
  https://pubmed.ncbi.nlm.nih.gov/35794153/
- *Assessing variant effect predictors and disease mechanisms in intrinsically disordered proteins.*
  PLoS Comput Biol. https://journals.plos.org/ploscompbiol/article?id=10.1371%2Fjournal.pcbi.1013400
- *Deep learning tools predict variants in disordered regions with lower sensitivity.*
  https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11992697/

---

## 6. How AlphaMissense and ESM1b interpret ABCA4 missense variants

### The one directly relevant published benchmark

**Lindquist M, Darrah S, Stafie ST, Mustafi D (2025)** *Benchmarking AlphaMissense against ClinVar
for Diagnostic Interpretation of Missense Variants in Inherited Retinal Diseases.*
Ophthalmol Sci 6(2):100997. PMID 41492285.

- 128,248 variants across **107 IRD genes**; 4,204 with definitive ClinVar classifications.
- Overall AlphaMissense: **specificity 94.1%, sensitivity 79.4%, FDR 9.6%**.
- **ABCA4 specifically (Table 1, verified): 217 TP, 80 FN, 22 TN, 0 FP** →
  **sensitivity 73.1% (95% CI 67.7–77.8), specificity 100% (95% CI 85.1–100.0)**.
  That is **297 pathogenic** variants (TP+FN) and only **22 benign** — 319 in total. The wide
  specificity CI reflects the tiny benign set.
- Specificity also reached 100% in USH2A, RPGR and PRPH2.
- Overall false-positive rate 5.9%, false-negative rate 20.61%.

**Key result — AlphaMissense systematically misses ABCA4 hypomorphs.** Of 9 well-characterised
hypomorphic variants, only **p.Gly1961Glu** was called pathogenic:

Full Table 3, verified verbatim against the published text:

| Variant | AM score | AM call | gnomAD v4 AF | Homozygotes | CADD |
|---|---|---|---|---|---|
| p.Gly863Ala | 0.343 | ambiguous | 7.06×10⁻³ | 46 | 31.0 |
| p.Ala1038Val | 0.164 | benign | 1.85×10⁻³ | 7 | 19.9 |
| p.Pro1486Leu | 0.201 | benign | 3.79×10⁻⁵ | 0 | 24.8 |
| p.Thr1526Met | 0.366 | ambiguous | 1.23×10⁻⁴ | 0 | 25.2 |
| p.Ile1562Thr | 0.180 | benign | 1.56×10⁻³ | 3 | 22.9 |
| p.Asn1868Ile | 0.223 | benign | 5.58×10⁻² | 2,989 | 23.3 |
| **p.Gly1961Glu** | **0.853** | **pathogenic ✓** | 3.41×10⁻³ | 44 | 26.2 |
| p.Arg2030Gln | 0.106 | benign | 4.77×10⁻⁴ | 0 | 27.2 |
| p.Arg2107His | 0.326 | benign | 1.15×10⁻³ | 17 | 29.3 |

Note the authors' own observation: the 8 missed variants had **median AF 1.36×10⁻³, 5 homozygotes
and CADD 25** — *"all in the same range as"* Gly1961Glu, which AM did call pathogenic. So AM's
success on Gly1961Glu is not explained by frequency alone.

**The authors' stated mechanism is exactly the circularity from section 4:**
AlphaMissense *"incorporates allelic frequencies into its predictions and is more likely to classify
variants with lower frequencies as pathogenic and variants with higher frequencies as benign."*
Hypomorphs are paradoxically **common yet pathogenic**, so they fall into AM's benign regime.

They also note a structural component: variants in structured regions get higher scores, so AM tends
to **false-positive in structured regions and false-negative in disordered regions**; many ABCA4
hypomorphs lie in unstructured regions.

**Variant-level metrics discriminating misclassified variants** (verified against the full text;
an earlier version of these notes stated this incorrectly):

| Metric | Finding | Significance |
|---|---|---|
| **CADD** | False negatives **24.55 ± 5.66** vs true negatives **13.93 ± 9.09** | P = 2.42×10⁻¹¹⁵ ✓ |
| **CADD** | True positives 26.93 ± 2.79 vs false positives 25.53 ± 5.35 | P = 3.50×10⁻³ ✓ |
| **Homozygote rate (≥1 in gnomAD)** | TP 1.51%, FP 30.08%, TN 47.75%, **FN 4.31%** | reported, no test |
| **Allele frequency** | TN 3.03×10⁻² vs FN 3.35×10⁻⁵ | P = 1.01×10⁻³⁰ ✓ |
| **Allele frequency** | TP 1.96×10⁻⁵ vs FN 3.82×10⁻³ | P = 4.46×10⁻² — **NOT significant** after Bonferroni (α = 1.25×10⁻²) |

> ⚠ Two cautions. (1) The allele-frequency comparison most relevant to the hypomorph argument
> (TP vs FN) **did not reach significance**; do not describe it as significant. (2) The paper's own
> text gives the false-negative mean allele frequency as **both** 3.35×10⁻⁵ and 3.82×10⁻³ in adjacent
> sentences, which suggests a labelling slip in the original. Quote the CADD and homozygote figures
> in preference; they are internally consistent and strongly significant.

The authors' practical heuristic: *a false negative should be suspected if a predicted-benign variant
has higher allele frequency, a high CADD score, and no reported homozygote.*

Clinical case: **p.Pro1948Leu** (AF 3.93×10⁻², 1,534 homozygotes, CADD 23.5) — called benign by
AlphaMissense, identified in trans with p.Arg2030Ter by long-read phasing.

### ESM1b on ABCA4 — nothing published

Targeted searching found **no published application of ESM1b (or any protein language model) to
ABCA4**. The published in-silico work on ABCA4 uses PolyPhen-2, SIFT, MutationTaster, REVEL, CADD,
MutPred-2 and AlphaFold2-based structural modelling. **This is the gap.**

Other ABCA4 in-silico work for context:
- Cevik, Jones, Biswas & Biswas-Fiss (2025), *Adv Protein Chem Struct Biol* 147:423–460 — of
  **4,111 ABCA4 variants, 1,668 are missense, 47% of them VUS**; ABCA4-driven IRDs cause blindness
  in an estimated **1.4 million people worldwide**. Proposes a "sequence–structure–function" workflow.
- *Structural and Pathogenic Impacts of ABCA4 Variants in Retinal Degenerations — An In-Silico Study*
  (IJMS 2023) — 30 variants via AlphaFold2 + CADD/PolyPhen-2/REVEL/MutPred-2.

### 🔬 Own results — testing this against the project dataset

Script: `scripts/03_hypomorph_check.py`.

**Provenance check passed.** AlphaMissense scores in this project's TSV match those published by
Lindquist et al. to 4 decimal places (max |Δ| = 0.0000) for all 9 hypomorphs.

**All 9 hypomorphs are present in the dataset, and all 9 are labelled Pathogenic.**

| | caught |
|---|---|
| AlphaMissense calls pathogenic | **1 / 9** |
| **ESM1b calls pathogenic** | **8 / 9** |
| **ESM-direction discordant (ESM catches, AM misses)** | **7 / 9** |

Only p.Ala1038Val escapes both (ESM1b −4.07).

> ### 🔑 This is the most important interpretive result so far
>
> The ESM-direction class is **not merely ESM1b over-calling**. It demonstrably contains
> **AlphaMissense's documented ABCA4 false negatives** — the clinically important hypomorphic
> alleles. Seven of the nine hypomorphs that the published benchmark shows AM missing land in the
> ESM-direction class of this analysis.
>
> That gives the ESM-direction class a concrete clinical meaning: *variants where population-frequency
> exposure pulls AlphaMissense toward benign while evolutionary constraint still flags them*. It also
> means a model that predicts the ESM-direction is, in part, **a model for detecting candidate
> hypomorphs**.

### Predictor behaviour on this dataset

Against the dataset's own labels (n = 3,911):

| | sensitivity | specificity |
|---|---|---|
| AlphaMissense | 49.2% | 81.8% |
| ESM1b | 68.1% | 58.1% |

Restricted to **ClinVar-sourced** variants only (n = 1,411; 573 Pathogenic, 26 Benign):

| | sensitivity | specificity |
|---|---|---|
| AlphaMissense | 64.7% | **100.0%** |
| ESM1b | 83.6% | 80.8% |

**The 100% AlphaMissense specificity replicates Lindquist et al.'s ABCA4 finding exactly**, and the
64.7% sensitivity is close to their 73.1%. The two tools have clearly separated roles on this
protein: **AlphaMissense is highly specific and under-sensitive; ESM1b is sensitive and
under-specific.**

### ⚠ Structural confound discovered in the dataset

`Source` and `Significance` are very nearly collinear:

| Source | Benign | Pathogenic | VUS | total |
|---|---|---|---|---|
| gnomAD | **1,743 (100%)** | 0 | 0 | 1,743 |
| ClinVar | 26 | 573 | 812 | 1,411 |
| COSMIC | 0 | 455 | 0 | 455 |
| LOVD | 20 | 231 | 0 | 251 |
| Cornelis et al. 2022 | 14 | 37 | 0 | 51 |

- **Every gnomAD variant is labelled Benign**, and gnomAD supplies **96.7% (1,743/1,803) of all
  Benign labels**.
- So in this dataset **"Benign" ≈ "observed in gnomAD" ≈ a frequency-derived label**, not an
  independently curated clinical benign call.

Consequences:

1. **The circularity from section 4 is operating inside the dataset.** AlphaMissense is trained on
   population frequency; the benign class is defined by population observation. AM's apparent
   specificity is partly definitional.
2. **Removing gnomAD removes the benign class.** The "without gnomAD" sensitivity analysis drops
   44.6% of variants and 96.7% of Benign labels — it is a much more drastic re-composition than the
   methods text implies, and it should be described as such.
3. Predictor behaviour differs sharply by source: within gnomAD variants, AM calls 18.8% pathogenic
   vs ESM1b 42.8%; within ClinVar variants, 39.3% vs 60.1%.

### Key sources

- Lindquist M et al. (2025) *Benchmarking AlphaMissense against ClinVar for Diagnostic Interpretation
  of Missense Variants in Inherited Retinal Diseases.* Ophthalmol Sci 6(2):100997.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC12765323/ | PMID 41492285
- Cevik S, Jones JS, Biswas SB, Biswas-Fiss EE (2025) *Deciphering the impact of ABCA4 genetic
  variants of unknown significance in inherited retinal disease through computational and functional
  approaches.* Adv Protein Chem Struct Biol 147:423–460. PMID 40973409.
- *Structural and Pathogenic Impacts of ABCA4 Variants in Retinal Degenerations — An In-Silico Study.*
  IJMS 2023. https://pmc.ncbi.nlm.nih.gov/articles/PMC10138569/
- *Protein modeling and in silico analysis to assess pathogenicity of ABCA4 variants in patients with
  inherited retinal disease.* https://pmc.ncbi.nlm.nih.gov/articles/PMC10784225/

---

## 7. Other relevant papers

### A. Methodological precedent — treating predictor disagreement as signal

This is the literature that legitimises the project's framing.

- **"Disagreement among variant effect predictors guides experimental prioritization of target
  proteins"** (bioRxiv, March 2026). Ten VEPs across **>13,000 human proteins**. Two findings that
  matter here:
  1. **Substantial variability across proteins** in inter-predictor agreement — i.e. concordance is a
     protein-level property, so studying it in one protein is coherent.
  2. **Inter-VEP concordance showed no relationship with agreement to experimental MAVE data.**
     High agreement does not mean the predictors are right.

  They propose using disagreement to **prioritise proteins for experimental characterisation**.
  > This is the closest published framing to this project — but it operates *between* proteins and
  > treats disagreement as a scalar. Modelling the **direction** of disagreement *within* a protein,
  > using biophysical features, remains unpublished.
  https://www.biorxiv.org/content/10.64898/2026.03.18.712765v1

- **"Why variant effect predictors and multiplexed assays agree and disagree"** (bioRxiv 2025) — see
  section 5. Establishes that discordance is systematic and structure-linked.
  https://www.biorxiv.org/content/10.1101/2025.07.31.667868v1.full

- **"Understanding the heterogeneous performance of variant effect predictors across human
  protein-coding genes"** — Sci Rep 2024. Random-forest models predicting *VEP performance* from gene
  features. Useful for arguing that gene-level context determines predictor behaviour.
  https://www.nature.com/articles/s41598-024-76202-6

- **Meta-EA: a gene-specific combination of available computational tools for predicting missense
  variant effects** — Nat Commun 2024. Gene-specific weighting of predictors; the constructive
  counterpart to this project's diagnostic aim.
  https://www.nature.com/articles/s41467-024-55066-4

### B. Clinical calibration framework

- **Pejaver V et al. (2022)** *Calibration of computational tools for missense variant pathogenicity
  classification and ClinGen recommendations for PP3/BP4 criteria.* Am J Hum Genet.
  Converts tool scores into ACMG/AMP evidence strengths (supporting → very strong) for 13 tools.
  **Essential citation if the discussion touches clinical use.**
  https://www.cell.com/ajhg/fulltext/S0002-9297(22)00461-X
- **Calibration of additional computational tools expands ClinGen recommendation options for PP3/BP4**
  — Genet Med 2025. Extends the above to newer tools including AlphaMissense.
  https://pubmed.ncbi.nlm.nih.gov/39345488/
- **Assessment of the evidence yield for the calibrated PP3/BP4 computational recommendations** —
  Genet Med 2024. https://www.gimjournal.org/article/S1098-3600(24)00147-3/fulltext
- **ClinGen ABCA4 Variant Curation Expert Panel** — rules completed July 2024, piloted to
  September 2025. https://clinicalgenome.org/affiliation/50140/

### C. Provenance of the 137 feature columns — citations needed for the methods section

The feature set appears to have been generated by the **mCSM / DDMut family of tools** (Ascher lab,
Melbourne/Queensland) plus several standalone scores. Mapping of column names to source:

| Columns in the dataset | Source tool | Citation |
|---|---|---|
| `Covalent`, `VDWClash`, `VDW`, `Proximal`, `Hbond`, `WeakHbond`, `Ionic`, `Aromatic`, `Hydrophobic`, `Carbonyl`, `Polar`, `WeakPolar`, `PI-PI`, `Carbon-PI`, `Cation-PI`, `Donor-PI`, `MetalSulphur-PI`, `Amide-Amide`, `Amide-Ring` (and all `d_*` deltas) | **Arpeggio** — atomic interaction typing | Jubb HC et al. (2017) *J Mol Biol* 429:365–71 |
| `Hydro`, `Pos`, `Neg`, `Acc`, `Don`, `Aro`, `Sul`, `Neutral` | **mCSM pharmacophore count vector** — the 8 atom classes (hydrophobic, positive, negative, acceptor, donor, aromatic, sulphur, neutral) | Pires DEV, Ascher DB, Blundell TL (2014) *Bioinformatics* 30:335–42 |
| `HH:12.00` … `HP_1_50` (distance shells, 1.5–12.0 Å) | **mCSM graph-based signatures** — pairwise atom-distance patterns across cutoff shells | Pires et al. 2014 (as above) |
| `DDmut_score` | **DDMut** — deep-learning ΔΔG prediction | Zhou Y, Pires DEV, Ascher DB (2023) *Nucleic Acids Res* 51:W122–W128 |
| `Envision_AA1_pI`, `AA2_pI`, `deltaPI`, `*_weight`, `*_volume`, `*_PSIC`, `delta_PSIC` | **Envision** — gradient-boosting model trained on 21,026 measurements from 9 mutagenesis datasets | Gray VE, Hause RJ, Luebeck J, Shendure J, Fowler DM (2018) *Cell Systems* 6:116–124 |
| `Demask_matrix`, `Demask_log2f_var`, `Demask_entropy` | **DeMaSk** — DMS-derived substitution matrix + homolog conservation/variant frequency | Munro D, Singh M (2020) *Bioinformatics* 36:5322–5329 |
| `Consurf_score` | **ConSurf** — phylogeny-based evolutionary conservation | Ashkenazy H et al., ConSurf server |
| `MTR_score` | **MTR** — Missense Tolerance Ratio, observed/expected missense in population per residue window | Traynelis J et al. (2017) *Genome Research* 27:1715–1729 |
| `IUPRED_score` | **IUPred2A** — intrinsic disorder | Mészáros B, Erdős G, Dosztányi Z (2018) *Nucleic Acids Res* |
| `ANCHOR_score` | **ANCHOR2** — disordered binding regions | as above |

> ⚠ **Three provenance issues to resolve before modelling.**
>
> 1. **`MTR_score` is derived from population missense depletion — i.e. from gnomAD-type data.**
>    That makes it partially collinear with the *same* signal AlphaMissense was fine-tuned on
>    (section 4). Including MTR as a predictor of disagreement direction risks a mild circularity of
>    its own. Worth a sensitivity analysis with MTR removed.
> 2. **`Demask_*` and `Envision_*` are themselves trained on DMS data**, so they are model outputs,
>    not raw biophysical measurements. Fine as features, but describe them as such — they are not
>    independent observations.
> 3. **Verify sign conventions individually** — especially `DDmut_score` (ΔΔG sign) and
>    `Consurf_score` (ConSurf's normalised scale runs *negative = more conserved*). An inverted sign
>    inverts the biological interpretation of the coefficient.

### D. Statistical methodology for the model

*All bibliographic details below verified against the Crossref API (2026-09-17), not written from
memory.*

- **Events per variable.** Peduzzi P et al. (1996) *A simulation study of the number of events per
  variable in logistic regression analysis.* **J Clin Epidemiol 49:1373–1379.**
  doi:10.1016/s0895-4356(96)00236-3 — the classic 10-EPV rule.
- **Modern sample-size guidance.** ✅ *Resolved 2026-09-17.* Riley RD et al. *Minimum sample size
  for developing a multivariable prediction model: Part II — binary and time-to-event outcomes.*
  **Stat Med 38:1276–1296**, doi:**10.1002/sim.7992**.
  Do **not** cite in its place: the correction notice (Stat Med 38:5672, doi:10.1002/sim.8409) or
  Part I, continuous outcomes (doi:10.1002/sim.7993).
- **Bootstrap confidence intervals for coefficients.** Efron B & Tibshirani RJ (1993)
  *An Introduction to the Bootstrap*, Chapman & Hall. (A book — not indexed in Crossref, so
  unverified by that route; standard reference.)
- **scikit-learn.** Pedregosa F et al. (2011) *JMLR* 12:2825–30 — already cited in the methods draft.
- **Regularisation caution.** With L2 penalty and standardised features, coefficient magnitudes are
  shrunk and shrinkage depends on `C`; report the `C` used and how it was chosen (fixed vs
  cross-validated), otherwise the coefficients are not reproducible.

### E. Absence worth noting

**There is no published deep mutational scan or MAVE for ABCA4.** MaveDB (2024 release, >7 million
variant effect measurements) contains no ABCA4 dataset. Consequences:

- No orthogonal experimental ground truth exists against which to adjudicate AM–ESM1b disagreements
  in ABCA4 — only the ~8% of missense variants with in vitro characterisation (section 2).
- This strengthens the argument for the project: in the absence of experimental arbitration,
  understanding *why* predictors disagree is the available route to progress.
- It also makes ABCA4 a strong candidate under the prioritisation logic of the 2026 disagreement
  preprint — a high-discordance, clinically important, experimentally under-characterised protein.

### Key sources

- *Disagreement among variant effect predictors guides experimental prioritization of target
  proteins.* bioRxiv 2026. https://www.biorxiv.org/content/10.64898/2026.03.18.712765v1
- Pejaver V et al. (2022) Am J Hum Genet. https://www.cell.com/ajhg/fulltext/S0002-9297(22)00461-X
- Pires DEV, Ascher DB, Blundell TL (2014) *mCSM.* Bioinformatics 30:335–42.
  https://academic.oup.com/bioinformatics/article/30/3/335/228906
- Zhou Y, Pires DEV, Ascher DB (2023) *DDMut.* NAR 51:W122.
  https://academic.oup.com/nar/article/51/W1/W122/7191416
- Gray VE et al. (2018) *Envision.* Cell Syst 6:116–124.
  https://www.sciencedirect.com/science/article/pii/S2405471217304921
- Munro D, Singh M (2020) *DeMaSk.* Bioinformatics 36:5322–29.
  https://academic.oup.com/bioinformatics/article/36/22-23/5322/6039113
- Traynelis J et al. (2017) *MTR.* Genome Res 27:1715–29.
  https://genome.cshlp.org/content/27/10/1715
- MaveDB 2024. https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11753097/

---

## Discussion points to carry into the manuscript

### ⚠ Do not conflate ESM1b's call rate with ABCA4's constraint

Verified empirically (2026-09-17): **ESM1b calls 61.3% of ABCA4 substitutions pathogenic** at its
published −7.5 threshold (58.2% over all ESM1b rows), against AlphaMissense's 43.0% on the same
variants. ABCA4's median ESM1b score is **−8.829** — below the threshold, so the published cut sits
inside this protein's benign tail.

Two distinct claims must be kept apart:

| Claim | Status |
|---|---|
| "ESM1b calls an unusually high fraction of ABCA4 variants pathogenic" | **Empirical, verified** |
| "ABCA4 is unusually intolerant of missense variation" | **Interpretation — requires the caveat below** |

The second does not follow from the first without excluding a methodological explanation. ABCA4 is
**2,273 aa**, so every ESM1b score for it is a sigmoid-weighted average across **4 overlapping
1,022-aa windows** (section 3). ESM1b never evaluates a residue in the context of the whole protein.
An inflated pathogenic-call rate could therefore reflect:

- **(a) biology** — ABCA4 genuinely is highly constrained; or
- **(b) a tiling/edge artefact** specific to how a protein more than twice the context limit is
  chopped into windows.

The pre-registered threshold-sensitivity analysis partially addresses this by showing the direction
ratio moves from ~8:1 at −7.5 to ~1:1 at −10, but that demonstrates threshold dependence, not
mechanism.

**Evidence that would discriminate (a) from (b), roughly in order of effort:**

1. **ESM1b's genome-wide pathogenic-call rate at −7.5** — the missing baseline. Without it, "61.3%
   is high" is uncalibrated. Obtainable from the Brandes et al. released predictions.
2. **Call rate for proteins >1,022 aa vs ≤1,022 aa** — a direct test of the tiling hypothesis across
   the proteome. If long proteins are systematically shifted, that is (b).
3. **Other ABCA-family transporters of comparable length** (ABCA1 ~2,261 aa, ABCA7 ~2,146 aa) —
   controls for both length *and* protein family, so it separates "long proteins" from "this
   protein".
4. **Within-ABCA4 position effects** — scores near window boundaries (512, 741, 1022/1023, 1252,
   1533, 1762) vs window interiors. Testable with data already in hand, though sigmoid weighting is
   specifically designed to suppress this, and any signal is confounded with domain composition
   (window-coverage strata differ significantly, Kruskal–Wallis p = 3.2×10⁻³⁰, but coverage-1
   positions are the termini).

**Minimum action for the manuscript:** one sentence in the discussion stating the call rate as an
observation about the tool's behaviour on this protein, and attaching the window-tiling caveat
before any inference about ABCA4's intrinsic constraint. Test 1 is cheap and would materially
strengthen the claim either way.
