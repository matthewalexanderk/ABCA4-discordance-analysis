# %% [markdown]
# # When two AI predictors disagree about a gene
#
# ### Modelling the direction of AlphaMissense/ESM1b disagreement in ABCA4
#
# ### 📘 BEGINNER EDITION
#
# > This is the **beginner edition**. It contains the same analysis and the same conclusions as
# > the standard version, but every piece of code is translated into plain English, every
# > formula is worked through with real numbers, and every abstract idea is given a physical
# > analogy.
# >
# > **Nothing has been simplified except the path to understanding it.** The results, the
# > caveats and the limitations are stated exactly as rigorously as in the standard edition.
#
# ---
#
# ## 0. How to use this notebook
#
# This notebook does two things at once. It **runs a complete research analysis**, and it
# **teaches every concept that analysis depends on**.
#
# **Assumed background: none.** You do not need to have written Python before, taken a
# statistics course, or studied protein structure. Every term is defined the first time it
# appears. Every formula has its symbols spelled out and then restated in ordinary words.
#
# ---
#
# ## 🗂️ Quick survival cheat sheet
#
# **You can start reading with only these six terms.** Everything else is explained as it
# arrives. Come back here whenever a word stops making sense.
#
# ### The biology
#
# | Term | What it means, in one line |
# |---|---|
# | **Missense variant** | A tiny typo in DNA that swaps **one** amino acid for another in a protein |
# | **Pathogenic** | This variant **causes disease** |
# | **Benign** | This variant is **harmless** |
# | **VUS** | *Variant of Uncertain Significance* — **nobody knows** if it causes disease. VUS are why this question matters, but they are left out of the analysis itself: without a label there is nothing to judge the two tools against. |
#
# ### The two AI tools — the heart of the notebook
#
# Everything below revolves around these two. They both guess whether a variant is harmful, but
# they look at **completely different evidence**. Keep this table in mind and most of the
# notebook will follow:
#
# | | 🧊 **AlphaMissense** | 🧬 **ESM1b** |
# |---|---|---|
# | **Think of it as** | the **3D / STRUCTURE** tool | the **EVOLUTION / SEQUENCE** tool |
# | What it looks at | the protein's **folded shape** | patterns across **millions of protein sequences** |
# | Its key question | *"Does this break the structure?"* | *"Does this look like a real protein?"* |
# | Also uses | how **common** the variant is in healthy people | nothing about human populations at all |
# | Built by | Google DeepMind | Meta AI |
# | Says "pathogenic" when | score **≥ 0.564** | score **≤ −7.5** |
#
# > **Memory aid used throughout this notebook:**
# > 🧊 **AlphaMissense = SHAPE.** 🧬 **ESM1b = SEQUENCE.**
# >
# > Wherever you see those two icons, that is what they mean. Almost every finding in this
# > notebook comes back to that one difference.
#
# ### The two labels you will see constantly
#
# When the two tools **disagree**, the disagreement points one of two ways:
#
# | Label | Meaning |
# |---|---|
# | **AM-direction** | 🧊 AlphaMissense says pathogenic, 🧬 ESM1b says benign |
# | **ESM-direction** | 🧬 ESM1b says pathogenic, 🧊 AlphaMissense says benign |
#
# **Predicting which of those two a variant is** — that is the entire research question.
#
# ---
#
# **Two ways to read it:**
#
# | If you want to… | Read |
# |---|---|
# | Learn how this kind of analysis works | Straight through, Parts 1 → 7 |
# | See what we found | Part 1.5, then Part 5, then Part 6 |
# | Reproduce the numbers | Run every cell top to bottom |
#
# **How the parts fit together:**
#
# - **Part 1** sets up the biological problem and the research question.
# - **Part 2** teaches every concept used later. It is long and deliberately so — by the end
#   of it, nothing in Parts 3–5 should contain an unexplained word.
# - **Part 3** loads and prepares the data.
# - **Part 4** builds and validates the model.
# - **Part 5** reports what we found.
# - **Part 6** discusses what it means and where it falls short.
# - **Part 7** consolidates everything with a glossary and review questions.
#
# Each major part ends with **learning checkpoints**: two or three questions you should be
# able to answer before moving on. If you can't, the answer is in the section you just read.
#
# ---
#
# ### A note on honesty in this notebook
#
# Research papers usually present results as though the analysis went smoothly. This one
# doesn't. Where a decision was difficult, where a first attempt was wrong, or where a result
# contradicts what we predicted, **that is stated plainly**. Several such moments are marked:
#
# > ⚠️ **Worth noticing** — a place where something went wrong, or where an easy mistake was
# > avoided. These are often the most instructive parts.
#
# The analysis also distinguishes throughout between **confirmatory** results (things we
# predicted in advance and then tested) and **exploratory** ones (things we noticed afterwards).
# Part 2.12 explains why that distinction matters enormously and is easy to get wrong.

# %% [markdown]
# ---
# # Part 1 — Introduction and Background
#
# ## 1.1 The clinical problem: ABCA4 and Stargardt disease
#
# At the back of your eye is the **retina**, a layer of light-sensitive cells called
# **photoreceptors**. When light hits a photoreceptor, a molecule derived from vitamin A
# changes shape, and that shape change is what your brain eventually interprets as vision.
#
# There's a by-product problem. After the light-detection step, a chemical called
# **all-*trans*-retinal** is left behind inside the photoreceptor. It is toxic if it
# accumulates, so it has to be cleared out continuously — every photoreceptor, all day.
#
# **ABCA4 is the pump that does the clearing.** It is a protein that sits in the membranes
# inside photoreceptors and physically moves the waste product from one side of the membrane
# to the other, so other enzymes can dispose of it. It uses ATP (the cell's energy currency)
# to do this, which is why it belongs to a family called **ATP-binding cassette transporters**
# — "ABC" transporters, hence the name ABCA4.
#
# **When ABCA4 doesn't work, the waste builds up.** It reacts with itself to form deposits
# called **lipofuscin**, which accumulate in the cells that support the photoreceptors and
# eventually kill them. The photoreceptors die next. The result is **Stargardt disease**:
# progressive, irreversible loss of central vision, usually beginning in childhood or early
# adulthood.
#
# Stargardt disease affects roughly **1 in 8,000 to 1 in 10,000 people** and is the most
# common inherited form of juvenile macular degeneration. There is no cure, though gene
# therapy trials are underway — and those trials need to know precisely which patients carry
# genuinely disease-causing changes in ABCA4.
#
# **That last sentence is the reason this analysis exists.**

# %% [markdown]
# ## 1.2 What a missense variant is
#
# Some vocabulary, built up from the start.
#
# **DNA is an instruction sequence.** A gene is a stretch of DNA that instructs the cell how
# to build one protein. The instructions are read three letters at a time; each triplet
# specifies one **amino acid**.
#
# **A protein is a chain of amino acids.** There are 20 different amino acids, each with
# different chemical properties — some are oily and water-repelling, some carry electrical
# charge, some are large, some are tiny. ABCA4's chain is **2,273 amino acids long**.
#
# The chain doesn't stay a chain. It **folds** into a specific three-dimensional shape, and
# that shape is what lets it work as a pump. Change the shape and you break the pump.
#
# **A variant is a difference in the DNA** between one person and another. Most are harmless.
# Some are not.
#
# A **missense variant** is one specific kind: a single DNA letter changes, and as a result
# **one amino acid in the protein is swapped for a different one**. One position out of 2,273.
#
# > **Notation.** Variants are written like `p.Gly1961Glu`, or `G1961E` for short. Read it as:
# > *at position 1961, the amino acid glycine (G) has been replaced by glutamate (E)*.
# > The first letter is what should be there; the number is the position; the last letter is
# > what is there instead.
#
# Whether a single swap matters depends entirely on **where** it happens and **what** it
# swaps. Replacing a buried, tightly-packed amino acid with a much larger one can wreck the
# fold. Replacing an exposed one on the surface with something chemically similar often does
# nothing at all.
#
# Two more terms used constantly below:
#
# - **Pathogenic** — this variant causes disease.
# - **Benign** — this variant does not cause disease.

# %% [markdown]
# ## 1.3 The VUS problem
#
# Here is the difficulty that motivates everything else.
#
# ### The patient journey, step by step
#
# ```
#                     ┌──────────────────────────┐
#                     │   Patient loses vision   │
#                     └────────────┬─────────────┘
#                                  │
#                                  ▼
#                     ┌──────────────────────────┐
#                     │  DNA sequenced (ABCA4)   │
#                     └────────────┬─────────────┘
#                                  │
#                                  ▼
#                     ┌──────────────────────────┐
#                     │  A variant is found      │
#                     │  e.g. G1961E             │
#                     └────────────┬─────────────┘
#                                  │
#                    "Is this what broke the protein?"
#                                  │
#            ┌──────────────────────┼──────────────────────┐
#            ▼                      ▼                      ▼
#     ┌─────────────┐        ┌─────────────┐      ┌──────────────────┐
#     │ ✅ YES      │        │ ❌ NO       │      │ ❓ NOBODY KNOWS  │
#     │ PATHOGENIC  │        │ BENIGN      │      │      = VUS       │
#     └──────┬──────┘        └──────┬──────┘      └────────┬─────────┘
#            │                      │                      │
#            ▼                      ▼                      ▼
#      Diagnosis given        Keep looking for      ⚠️  DEAD END
#      Family can be          the real cause            No diagnosis.
#      tested                                           Family can't be tested.
#      May qualify for                                  May be excluded from
#      a clinical trial                                 clinical trials.
# ```
#
# **That third branch is the problem.** The lab has done everything right, found the variant,
# and still cannot answer the only question the patient cares about.
#
# The variant gets labelled **VUS — a Variant of Uncertain Significance**. It is the genetic
# equivalent of "inconclusive", and it is far more common than you would hope.
#
# The scale of this for ABCA4:
#
# | | |
# |---|---|
# | Variants catalogued in ClinVar | **over 4,000** |
# | Proportion that are missense | **~41%** |
# | Proportion classified as VUS | **~47%** |
# | Missense variants ever tested in a laboratory | **under 8%** |
#
# So roughly **half** of the known variants in this gene cannot be interpreted, and fewer than
# one in twelve missense variants has ever been experimentally characterised.
#
# **Why not just test them?** Because laboratory characterisation of a single variant means
# expressing the protein in cultured cells and measuring whether it still functions — weeks of
# work per variant, for a protein that is notoriously difficult to work with. There are
# thousands of variants. The arithmetic doesn't work.
#
# **Consequences of a VUS:**
#
# - The patient gets no genetic diagnosis
# - Their relatives can't be told whether they're at risk
# - They may be excluded from a gene therapy trial that requires a confirmed genotype
#
# This is why computational prediction matters. If a computer can classify variants
# accurately, it fills a gap that laboratory work cannot fill at scale.

# %% [markdown]
# ## 1.4 Two ways a computer can guess
#
# This analysis concerns two prediction tools. They were built by different groups, using
# fundamentally different ideas about what makes a variant harmful. Understanding *how they
# differ* is the whole point, so here is the intuition now; the mechanics come in Part 2.
#
# ---
#
# ### AlphaMissense — "does this break the structure, and have we seen it in healthy people?"
#
# Built by Google DeepMind in 2023, on top of **AlphaFold**, the system that predicts protein
# 3D shapes from sequence.
#
# It combines two ideas:
#
# 1. **Structural context.** It knows, approximately, what the folded protein looks like — so
#    it knows whether a position is buried in the core or exposed on the surface, and what its
#    neighbours in 3D space are.
# 2. **Population frequency.** It was trained using a shortcut: variants **commonly seen in
#    healthy humans and other primates** were labelled benign; variants **never seen** were
#    labelled pathogenic.
#
# That second idea is clever and, as we'll see, consequential. It means AlphaMissense has
# absorbed a rule of thumb: *if people walk around with it, it's probably fine.*
#
# **Output:** a number between 0 and 1, interpretable as a probability of being pathogenic.
# Above **0.564** is its published "likely pathogenic" cutoff.
#
# ---
#
# ### ESM1b — "does this look like a real protein?"
#
# Built by Meta AI. It is a **protein language model**, and the analogy to text is close
# enough to be useful.
#
# A language model trained on English learns that "the cat sat on the ___" is very likely to
# end in "mat" and very unlikely to end in "democracy". It never learned grammar rules; it
# absorbed patterns from vast quantities of text.
#
# ESM1b did the same thing with **250 million protein sequences** from across all living
# organisms. It learned which amino acids tend to appear in which contexts. Ask it about a
# position in ABCA4 and it will tell you which amino acids "belong" there.
#
# Crucially, **it never saw a single human patient record, disease label, or population
# frequency.** It knows only what evolution has produced.
#
# **Output:** a **log-likelihood ratio** (explained fully in Part 2.3) — a number that is
# negative when the substitution looks wrong. Below **−7.5** is its published "pathogenic"
# cutoff.
#
# ---
#
# ### The essential contrast
#
# | | AlphaMissense | ESM1b |
# |---|---|---|
# | Sees 3D structure? | **Yes** | No |
# | Sees human population data? | **Yes** — it's the training signal | **No** |
# | Trained on disease labels? | No | No |
# | Score | 0 to 1, calibrated | Unbounded, negative = damaging |
# | Pathogenic cutoff | ≥ 0.564 | ≤ −7.5 |
#
# Neither is obviously better. On published benchmarks they perform **almost identically**.

# %% [markdown]
# ## 1.5 The puzzle: they disagree about one variant in four
#
# Here is the observation this project is built on.
#
# Run both tools over every ABCA4 missense variant in our dataset, apply each tool's own
# published cutoff, and ask how often they agree.
#
# **They disagree about 28% of the time.**
#
# The usual reaction is to treat this as a nuisance — take a majority vote, or pick whichever
# tool you trust more, and move on. Published work on ABCA4 has done exactly that.
#
# **This analysis does the opposite.** The disagreements are treated as the data.
#
# The reasoning: these two tools look at genuinely different evidence. One sees 3D shape and
# population frequency; the other sees evolutionary sequence patterns. When they disagree,
# something about that specific variant must be pulling them apart. If we can work out *what*,
# we learn something about both tools and about the protein.
#
# ### The research question
#
# > Among variants where AlphaMissense and ESM1b disagree, **which biophysical properties
# > predict which of the two tools calls it pathogenic?**
#
# Every disagreement falls into one of two categories, and these labels are used throughout:
#
# | Label | Meaning |
# |---|---|
# | **AM-direction** | AlphaMissense says pathogenic, ESM1b says benign |
# | **ESM-direction** | ESM1b says pathogenic, AlphaMissense says benign |
#
# The thing we are predicting is **which of these two a variant is**.

# %% [markdown]
# ## 1.6 What this notebook claims — and what it does not
#
# This distinction is easy to blur, so it is stated bluntly.
#
# ### ❌ What we are NOT doing
#
# **We are not predicting whether variants are pathogenic.** Not once, anywhere.
#
# **We are not determining which tool is correct.** When they disagree, we have no way to
# adjudicate — there is no experimental ground truth for ABCA4 (no laboratory has done the
# large-scale measurements that would settle it).
#
# **We are not building a clinical tool.** Nothing here should influence a patient's care.
#
# ### ✅ What we ARE doing
#
# **We are predicting the direction of disagreement** from biophysical properties of the
# variant — things like how much it destabilises the protein, how buried the position is, how
# conserved it is across species.
#
# If that turns out to be predictable, it tells us the disagreements are **systematic** rather
# than random, and the features that predict the direction tell us **what each tool is
# responding to**.
#
# > ### Why this framing is defensible
# >
# > Because the two tools perform equally well on benchmarks, when they disagree neither is
# > presumptively right. That makes "which tool says pathogenic" a legitimate property of the
# > **variant** to study, rather than an error by one tool to explain away.
#
# ### One thing we predicted in advance
#
# Before fitting anything, we wrote down what we expected — derived from how each tool works:
#
# - **AlphaMissense sees structure**, so variants that are damaging *for structural reasons*
#   (destabilising, buried) should be **AM-direction**.
# - **ESM1b sees evolution**, so variants at positions *evolution has protected* should be
#   **ESM-direction**.
#
# Part 5 tests both. **One holds up. One does not.**

# %% [markdown]
# ### 📝 Learning checkpoints — Part 1
#
# You should be able to answer these before continuing.
#
# 1. **In your own words, why does a broken ABCA4 protein eventually cause blindness?**
#    Trace the chain from "pump doesn't work" to "photoreceptors die".
#
# 2. **A variant is labelled VUS. What does that mean for the patient, and why can't the lab
#    simply test it?**
#
# 3. **AlphaMissense and ESM1b both output a score, but they were trained on completely
#    different information. What does each one "know" that the other does not?**
#
# 4. **This analysis predicts the *direction of disagreement* rather than pathogenicity.
#    Why? What would go wrong if we tried to predict pathogenicity instead?**
#
# *(Hint for 4: think about where "correct" labels for ABCA4 variants would have to come from.)*

# %% [markdown]
# ---
# # Part 2 — Concepts and Methods
#
# This part teaches every concept the analysis uses. **No results appear here.**
#
# It is long — twelve sections — and that is deliberate. The aim is that when you reach
# Part 3, there is nothing in the code or the output you cannot follow.
#
# | Section | Concept |
# |---|---|
# | 2.1 | How a protein is organised, using ABCA4 |
# | 2.2 | How AlphaMissense works |
# | 2.3 | How ESM1b works |
# | 2.4 | The biophysical features, one by one |
# | 2.5 | Logistic regression |
# | 2.6 | Class imbalance |
# | 2.7 | Overfitting and regularisation |
# | 2.8 | Events per variable |
# | 2.9 | Multicollinearity and VIF |
# | 2.10 | Cross-validation and grouping |
# | 2.11 | The bootstrap |
# | 2.12 | Confirmatory versus exploratory |

# %% [markdown]
# ## 2.1 Proteins have parts: reading ABCA4's architecture
#
# A protein is not a featureless string. Different stretches do different jobs, and a variant's
# consequences depend on which stretch it lands in.
#
# ### The vocabulary
#
# **Domain** — a region that folds up into its own unit and performs a specific function.
# Think of a Swiss Army knife: the blade, the corkscrew and the screwdriver are separate
# functional parts of one object.
#
# **Transmembrane helix** — a stretch that passes through the greasy interior of a cell
# membrane. Because the membrane interior repels water, these stretches are made almost
# entirely of water-repelling ("hydrophobic") amino acids.
#
# **Binding pocket** — a cavity where the protein grips the molecule it acts on. Pockets are
# formed by amino acids that may be **far apart in the chain but close together in 3D** once
# folded. This will turn out to matter a great deal.
#
# ### ABCA4 specifically
#
# 2,273 amino acids, arranged as two similar halves. Real boundaries, from the UniProt database:
#
# | Region | Positions | What it does |
# |---|---|---|
# | **TMD1** | 6 helices, 22–856 | First set of membrane-spanning helices |
# | **ECD1** | **43–646** | Large domain outside the membrane |
# | **NBD1** | **929–1160** | Binds and breaks down ATP for energy |
# | **TMD2** | 6 helices, 1377–1894 | Second set of membrane-spanning helices |
# | **ECD2** | **1398–1727** | Second external domain |
# | **NBD2** | **1938–2170** | Second ATP-binding site |
#
# Note that **ECD1 and ECD2 together are ~41% of the protein**. That is a lot of ABCA4 sitting
# outside the membrane.
#
# ### The binding pocket, and why it matters later
#
# The pocket that grips the waste product is built from amino acids at these positions:
#
# ```
# L42 ......... in transmembrane helix 1
# W339, Y340, Y345, F348 ... in ECD1  (an "aromatic cage" — flat ring-shaped
#                                      amino acids that sandwich the target)
# R587 ........ in ECD1   (positively charged, grips a negative charge)
# I649, I650, R653 ........ in transmembrane helix 2
# F1397 ....... near ECD2
# L1674, S1677 ............ in transmembrane helix 8
# L1812, L1815 ............ in transmembrane helix 11
# ```
#
# Look at the spread. Position **42** and position **1815** are both in the pocket. In the
# folded protein they are **touching**. Along the chain they are **1,773 amino acids apart**.
#
# > ### 🔑 Remember this
# >
# > **Positions can be neighbours in space while being enormously distant in sequence.**
# >
# > A tool that reads the protein as a *string* will struggle to see that L42 and L1815 have
# > anything to do with each other. A tool that reads it as a *shape* sees it immediately.
# >
# > This is the single most important structural fact in the notebook. Section 2.3 shows why.

# %% [markdown]
# ## 2.2 How AlphaMissense works
#
# ### The foundation
#
# AlphaMissense is built on **AlphaFold**, which solved a decades-old problem: predicting a
# protein's 3D shape from its amino acid sequence alone. AlphaMissense reuses that machinery
# and repurposes it to score variants.
#
# ### Training, in two stages
#
# **Stage 1 — learn protein structure and sequence patterns.**
# The model is trained as AlphaFold is, plus a second task: hide random amino acids in the
# sequence and predict what they were. (The same "fill in the blank" idea ESM1b uses — see 2.3.)
#
# **Stage 2 — learn what "pathogenic" looks like, using a shortcut.**
#
# Here is the clever and consequential part. Proper training would need thousands of variants
# labelled pathogenic or benign by experts — and those labels are scarce, expensive and biased.
#
# So AlphaMissense used a **proxy**:
#
# | Proxy label | How it was assigned |
# |---|---|
# | **"Benign"** | Variants **commonly observed** in healthy humans or other primates |
# | **"Pathogenic"** | Variants **never observed** in those populations |
#
# The logic is evolutionary: if a variant is common in living people, it probably isn't
# severely harmful, or natural selection would have removed it.
#
# ### Why the shortcut has a sting in it
#
# The rule *"common in people ⇒ benign"* is usually right. But some genuinely disease-causing
# variants are **common anyway** — because they only cause disease in certain combinations, or
# cause mild disease late in life.
#
# ABCA4 has several of these, called **hypomorphic** variants: they partially reduce the
# pump's function rather than abolishing it. One, `p.Asn1868Ile`, is present in about **7% of
# people** — and is genuinely disease-causing in the right genetic context.
#
# AlphaMissense's training rule pushes such variants firmly toward "benign".
#
# > ⚠️ **Worth noticing**
# >
# > This is not a bug — it is an unavoidable consequence of the training shortcut, and the
# > AlphaMissense authors are explicit about it. But it means AlphaMissense's benign calls
# > and human population frequency are **not independent pieces of evidence**. They are close
# > to the same evidence twice.
# >
# > Part 5 shows this effect directly in our data.
#
# ### Cropping: what AlphaMissense actually looks at
#
# It does not process all 2,273 amino acids at once. It selects a subset — and *how* it
# selects is critical:
#
# - **If a 3D structure is available** (it is, for ABCA4), it keeps the amino acids
#   **physically closest in space** to the variant, regardless of sequence position.
# - If no structure is available, it falls back to a contiguous stretch of sequence.
#
# **So AlphaMissense's window is defined by 3D distance.** Take a variant at position 339 in
# the binding pocket: the crop includes position 1815, because they are touching, even though
# they are 1,476 apart in the chain.
#
# ### Output
#
# A calibrated score from 0 to 1, read as the probability of being pathogenic:
#
# | Score | Published label |
# |---|---|
# | below 0.34 | likely benign |
# | 0.34 – 0.564 | **ambiguous** |
# | 0.564 and above | likely pathogenic |
#
# We use **≥ 0.564** as the pathogenic cutoff. The middle band matters later — Part 3.8.

# %% [markdown]
# ## 2.3 How ESM1b works
#
# ### The language model analogy
#
# Consider how your phone predicts your next word. It was never taught grammar. It read an
# enormous amount of text and learned which words follow which.
#
# ESM1b is the same idea applied to proteins. It read **250 million protein sequences** from
# bacteria, plants, animals, fungi — everything. It was given one task, over and over: hide
# an amino acid, predict what it was.
#
# To do that well it had to implicitly learn a great deal of biology: which amino acids sit in
# membranes, which pair up, which positions tolerate change. **Nobody taught it any of this.**
# It emerged from pattern-learning at scale.
#
# ### Scoring a variant: the log-likelihood ratio
#
# Ask ESM1b about position 1961 in ABCA4. It returns a probability for each of the 20 amino
# acids — how well each "fits" that slot.
#
# The variant's score is the **log-likelihood ratio (LLR)**:
#
# $$\text{LLR} = \log P(\text{mutant amino acid}) - \log P(\text{original amino acid})$$
#
# **Every symbol:**
#
# | Symbol | Meaning |
# |---|---|
# | $P(\text{mutant})$ | How likely the model thinks the *new* amino acid is here |
# | $P(\text{original})$ | How likely it thinks the amino acid that *should* be here is |
# | $\log$ | The logarithm — turns ratios into differences, making them easier to compare |
#
# **In everyday terms:** *how much worse does this position look after the swap?*
#
# **A worked example.** Suppose at some position the model says glycine fits with probability
# 0.60, and glutamate fits with probability 0.01.
#
# ```
# LLR = log(0.01) − log(0.60)
#     = (−4.61) − (−0.51)
#     = −4.10
# ```
#
# Negative, so the swap makes the position look worse. The **more negative, the more
# suspicious**. ESM1b's published pathogenic cutoff is **≤ −7.5**.
#
# > **If logarithms are unfamiliar:** you only need one intuition. The log of a small number
# > is a large negative number; the log of a number near 1 is near zero. Subtracting two logs
# > is the same as dividing the original numbers — so the LLR is really asking "how many times
# > less likely is the mutant?", expressed on a scale where differences are easy to read.
#
# ### The window limit — and why it matters enormously here
#
# ESM1b can only consider **1,022 amino acids at a time**. This is a hard architectural
# constraint.
#
# **ABCA4 is 2,273 amino acids — more than twice that.**
#
# So the protein is cut into overlapping windows. Following the published method, ABCA4 gets
# four:
#
# ```
#   Window 1:     1 ──────────── 1022
#   Window 2:          512 ──────────── 1533
#   Window 3:               741 ──────────── 1762
#   Window 4:                      1252 ──────────── 2273
# ```
#
# Each variant is scored in whichever windows contain it, and the scores are averaged.
#
# **Now the critical consequence.** These windows are **contiguous stretches of sequence**.
# So two positions more than 1,021 apart in the chain can *never* be seen together — however
# close they are in 3D.
#
# **That rule only runs one way.** Being *within* 1,021 does not guarantee a pair is ever
# co-visible — it also depends on where the four windows happen to fall. The `NBD1 ↔ NBD2`
# row below is exactly that case: the two domain centres are 1,009 apart, inside the limit,
# and still no single window contains both.
#
# Apply that to the binding pocket:
#
# | Pocket contact | Distance in sequence | Ever in one window? |
# |---|---|---|
# | L42 ↔ L1815 | 1,773 | ❌ **No** |
# | W339 ↔ L1815 | 1,476 | ❌ **No** |
# | F348 ↔ L1674 | 1,326 | ❌ **No** |
# | NBD1 ↔ NBD2 | 1,009 | ❌ **No** |
# | C641 ↔ C1490 | 849 | ✅ Yes |
#
# ---
#
# ### 🧶 The string analogy — the most important picture in this notebook
#
# If you take away one image, make it this one.
#
# **Imagine a piece of string 2,273 centimetres long.** That is ABCA4: one long chain. Now put
# **two red dots** on it — one near the start, one near the end. Call them position 42 and
# position 1815.
#
# **Laid out straight on a table:**
#
# ```
#   ●━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━●
#   ↑                                                                 ↑
#  pos 42                                                          pos 1815
#
#            ← these two dots are 1,773 cm apart →
# ```
#
# They are **nowhere near each other**. Any tool reading the string end to end would never
# consider them together.
#
# **Now crumple the string into a ball** — which is what a real protein does when it folds:
#
# ```
#                        ╭─────────────────╮
#                       │   ╭───╮  ●●  ╭─╮  │        the two red dots
#                       │  ╱     ╲ ││ ╱   ╲ │        are now TOUCHING
#                       │ │  ╭─╮  ╲││╱  ╭╮ ││
#                        ╲│  │ │   ╳╳   ││ │╱
#                         ╰──╯ ╰───╯╰───╯╰─╯
# ```
#
# **The dots haven't moved along the string. But in space, they are neighbours.**
#
# That is exactly what happens in ABCA4's binding pocket: position 42 and position 1815 touch
# each other in the folded protein, forming part of the same pocket.
#
# ---
#
# ### Now the crucial part: how each tool takes its slice
#
# Neither tool looks at the whole protein at once. Each takes a **slice**. They choose the
# slice differently — and that difference drives much of this notebook.
#
# **🧬 ESM1b cuts the STRAIGHT string:**
#
# ```
#   ●━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫        ┣━━━━━━━━━━━━━━━━━━━━━━━━━━━●
#   ↑                             ↑        ↑                          ↑
#  pos 42                    cut here   cut here                  pos 1815
#
#   └────── ESM1b's window: 1,022 cm of string ──────┘
#
#   ✂️  Result: it can hold pos 42 OR pos 1815 in view — NEVER both.
# ```
#
# **🧊 AlphaMissense grabs a handful of the CRUMPLED ball:**
#
# ```
#                        ╭─────────────────╮
#                       │   ╭───╮ ╔══╗ ╭─╮  │
#                       │  ╱     ╲║●●║╱   ╲ │     🤏 grabs everything
#                       │ │  ╭─╮  ╚══╝ ╭╮ ││        near this point
#                        ╲│  │ │   ╳╳   ││ │╱          in SPACE
#                         ╰──╯ ╰───╯╰───╯╰─╯
#
#   ✅ Result: both red dots are in the handful, because they are touching -
#      it does not care that they are 1,773 cm apart along the string.
# ```
#
# ---
#
# > ### 🔑 The central asymmetry
# >
# > **Both tools crop. They crop by different rules.**
# >
# > | | Cuts according to | Can it see the whole binding pocket? |
# > |---|---|---|
# > | 🧬 **ESM1b** | **distance along the string** (sequence) | ❌ **No** |
# > | 🧊 **AlphaMissense** | **distance through space** (3D) | ✅ **Yes** |
# >
# > This is not speculation. It was confirmed by reading AlphaMissense's published source
# > code, which explicitly selects the nearest residues in 3D whenever a structure exists.
# >
# > **And it generates a testable prediction**, examined in Part 5: variants whose importance
# > depends on parts of the protein that are *far along the string but touching in space*
# > should land in the **AM-direction**.
# >
# > Because 🧊 AlphaMissense can see that they touch. 🧬 ESM1b physically cannot.

# %% [markdown]
# ## 2.4 The biophysical features, one at a time
#
# These are the measurements we use to predict the direction of disagreement. Each describes
# something physical or evolutionary about a variant — **none of them is a prediction of
# pathogenicity**, and none comes from either tool under study.
#
# > ### ⚠️ Why the tools' own scores are banned as features
# >
# > The thing we predict is *defined* by the AlphaMissense and ESM1b scores. Using those scores
# > as inputs would let the model reconstruct the answer from the question — perfect accuracy,
# > zero meaning. This is called **leakage**, and the code checks explicitly that it hasn't
# > happened.
#
# ---
#
# ### Stability: `DDmut_score`
#
# **Measures:** how much the substitution destabilises the folded protein, in kcal/mol
# (a unit of energy). Written **ΔΔG**, spoken "delta delta G".
#
# **Analogy:** removing one brick from a wall. Some bricks are structural; pull one and the
# wall sags. Others are decorative.
#
# **⚠️ Sign convention — verified from the DDMut paper:**
#
# ```
# NEGATIVE  =  destabilising   (makes the protein less stable)  ← the damaging direction
# POSITIVE  =  stabilising
# ```
#
# This is the opposite of what many people assume, and getting it backwards inverts every
# conclusion drawn from it. We checked the source.
#
# ---
#
# ### Packing and burial: `HH:1.50`
#
# **Measures:** how many water-repelling (hydrophobic) atoms are packed closely around this
# position. High values mean the position is **buried in the protein's core**.
#
# **Why it matters:** buried positions are crowded. There is no spare room, so substitutions
# there are more likely to be disruptive. Surface positions have space and tolerate change.
#
# **Sign:** higher = more buried. Unambiguous, since it is a count.
#
# ---
#
# ### Evolutionary conservation: `Consurf_score`
#
# **Measures:** how unchanged this position has stayed across species over evolutionary time.
#
# **The reasoning:** compare ABCA4 across humans, mice, fish, flies. If a position is *always*
# the same amino acid in every species, evolution has been preventing change there — which
# implies the position is important. If it differs freely between species, it probably doesn't
# matter much.
#
# **⚠️ Sign convention — verified from the ConSurf documentation:**
#
# ```
# NEGATIVE  =  MORE conserved    (evolution protected this position)
# POSITIVE  =  MORE variable
# ```
#
# Again counterintuitive, again checked. The documentation states: *"The lowest score
# represents the most conserved position."*
#
# ---
#
# ### Regional constraint: `MTR_score`
#
# **Measures:** the Missense Tolerance Ratio — within *living humans*, does this region of the
# protein carry fewer amino-acid changes than chance would predict?
#
# **How it differs from ConSurf:** ConSurf looks across *species over millions of years*. MTR
# looks across *humans alive now*. A region can be conserved across species yet tolerant within
# humans, or vice versa.
#
# **Sign:** high = tolerant; low = constrained.
#
# > ⚠️ **Worth noticing.** MTR is computed from human population data — the same kind of
# > evidence AlphaMissense was trained on. That's a potential circularity, so the analysis
# > includes a check with MTR removed.
#
# ---
#
# ### Chemical change: `Envision_deltaPI`
#
# **Measures:** the change in **isoelectric point** — a measure of electrical charge behaviour
# — between the original and replacement amino acid.
#
# **Sign:** positive means the replacement is more basic (more positively charged).
#
# > ⚠️ **Worth noticing — a specification problem, and how it was resolved**
# >
# > We originally grouped this feature under "physicochemical **severity**". But it is a
# > **signed** value: it records the *direction* of the chemical change, not how *big* it is.
# > Swapping a neutral amino acid for a basic one gives about +4.2; swapping it for an acidic
# > one gives about −2.8. Both are large chemical changes, yet they sit on opposite sides of
# > zero. A severity measure would use the **absolute** value.
# >
# > We noticed only after seeing the coefficient. Changing the measurement at that point would
# > be improper (Part 2.12 explains why), so we did two other things:
# >
# > 1. **Corrected the label.** Group 5 is now "physicochemical change (directional)".
# > 2. **Ran the absolute version as an explicitly post-hoc sensitivity**, reporting both.
# >
# > | Version | β | 95% CI |
# > |---|---|---|
# > | **Signed (pre-registered, primary)** | **+0.19** | [−0.15, 0.82] |
# > | Absolute (post-hoc) | +0.02 | [−0.37, 0.35] |
# >
# > **On the current cohort neither version is distinguishable from zero.** They correlate only
# > −0.06, but that says nothing by itself: a value and its size are nearly uncorrelated by
# > algebra whenever the value is roughly symmetric around zero. (On the larger cohort used
# > before the dataset was redefined, both versions were significant and direction carried about
# > twice the signal.)
# >
# > Section 5.2.4 runs the comparison.
#
# ---
#
# ### Hydrophobic contacts: `d_Hydrophobic`
#
# **Measures:** the change in the number of hydrophobic contacts this position makes — the
# oily side chains that pack together in the protein's core, away from water.
#
# **Analogy:** hydrophobic contacts are like the tight packing in a well-stacked suitcase. Swap
# one bulky item for a smaller or differently shaped one and the packing around it loosens.
#
# **Why this one, and not hydrogen bonds.** The slot belongs to "interaction disruption", and the
# pre-set list tries hydrogen bonds (`d_Hbond`) first. On the current cohort `d_Hbond` narrowly
# failed the redundancy filter (the variance inflation check, 5.09 against a limit of 5.0), so the
# next feature on the list took its place. The list was fixed before any model was fitted; the
# swap is recorded in `analysis_plan.md` (addendum of 2026-09-24).
#
# ---
#
# ### Disorder: `IUPRED_score`
#
# **Measures:** how likely this region is to have **no fixed shape**.
#
# Not all protein regions fold. Some stay floppy, like a loose shoelace on a rigid boot. These
# "intrinsically disordered" regions are functional but shapeless — and a substitution in a
# floppy region has no structure to disrupt.
#
# **Sign:** high = more likely disordered.
#
# ---
#
# ### Evolutionary substitution preference: `Demask_matrix`
#
# **Measures:** derived from large-scale mutation experiments across many proteins — how
# damaging this *type* of amino acid swap usually is.
#
# **Sign:** more negative = more damaging. This feature is **always negative** in our data,
# so interpret it as *more versus less* extreme rather than by which side of zero it sits.

# %% [markdown]
# ## 2.5 Logistic regression, built up from scratch
#
# This is the statistical model at the centre of the analysis. It is worth understanding
# properly rather than treating as a black box.
#
# ### The problem it solves
#
# We want to predict a **yes/no outcome** — is this variant AM-direction or ESM-direction? —
# from several numerical measurements.
#
# You might think: just fit a straight line. The problem is that a straight line produces any
# number at all, including 1.7 and −0.4. Probabilities have to live between 0 and 1.
#
# Logistic regression solves this in three steps.
#
# ---
#
# ### Step 1 — Probability → odds
#
# **Odds** are a way of expressing a probability as a ratio:
#
# $$\text{odds} = \frac{p}{1-p}$$
#
# where $p$ is the probability of the thing happening.
#
# | Probability | Odds | Said aloud |
# |---|---|---|
# | 0.5 | 1.0 | "evens" |
# | 0.75 | 3.0 | "3 to 1 on" |
# | 0.25 | 0.33 | "3 to 1 against" |
# | 0.9 | 9.0 | "9 to 1 on" |
#
# Probabilities are squashed into 0–1. **Odds run from 0 to infinity** — which frees one end.
#
# ---
#
# ### Step 2 — Odds → log-odds
#
# Odds are still awkward: they are asymmetric. "Twice as likely" is 2.0, "half as likely" is
# 0.5 — the same strength of effect, wildly different numbers.
#
# Taking the logarithm fixes this:
#
# $$\text{log-odds} = \log\left(\frac{p}{1-p}\right)$$
#
# | Probability | Odds | Log-odds |
# |---|---|---|
# | 0.5 | 1.0 | **0.0** |
# | 0.75 | 3.0 | **+1.1** |
# | 0.25 | 0.33 | **−1.1** |
# | 0.9 | 9.0 | **+2.2** |
# | 0.1 | 0.11 | **−2.2** |
#
# Now it's symmetric around zero, and runs from −∞ to +∞. **This is a scale a straight line
# can safely live on.**
#
# ---
#
# ### Step 3 — Predict the log-odds with a straight line
#
# $$\text{log-odds} = \beta_0 + \beta_1 x_1 + \beta_2 x_2 + \dots + \beta_k x_k$$
#
# | Symbol | Meaning |
# |---|---|
# | $x_1, x_2, \dots$ | the features (stability, burial, conservation …) |
# | $\beta_1, \beta_2, \dots$ | **coefficients** — one per feature, learned from the data |
# | $\beta_0$ | the intercept — the baseline when all features are zero |
# | $k$ | how many features |
#
# **In everyday terms:** each feature gets a weight. Multiply each measurement by its weight,
# add them up, and you get a number on the log-odds scale. Convert back and you have a
# probability.
#
# ---
#
# ### 🔑 How to read a coefficient — the part that matters most
#
# In this analysis the outcome is coded so that **1 = AM-direction**. Therefore:
#
# | Coefficient | Means |
# |---|---|
# | **Positive** | higher values of this feature push toward **AM-direction** |
# | **Negative** | higher values push toward **ESM-direction** |
# | **Near zero** | this feature doesn't separate the two |
#
# **Size** matters too — but only because we **standardise** the features first (Part 2.7), so
# they're on a common scale and their coefficients are directly comparable.
#
# ---
#
# ### 🧮 Let's actually do one, with real numbers
#
# Abstract formulas are hard. Arithmetic is easy. So here is the whole calculation for **one
# real variant**, using the model's actual final weights.
#
# **The variant: `I1100T`** — at position 1100, isoleucine is replaced by threonine.
#
# **Step 1 — write down its measurements and the model's weights.**
#
# These are the **real numbers** the model produces in Part 4. You can check every one of them
# against the output there.
#
# | Feature | Standardised value | Model's weight (β) | value × weight |
# |---|---|---|---|
# | `DDmut_score` (stability) | **−2.205** | **−0.681** | −2.205 × −0.681 = **+1.501** |
# | `Consurf_score` (conservation) | **−1.190** | **−0.187** | −1.190 × −0.187 = **+0.222** |
# | `HH:1.50` (burial) | **+0.368** | **+0.328** | +0.368 × +0.328 = **+0.121** |
# | `MTR_score` (constraint) | **+0.249** | **+0.176** | +0.249 × +0.176 = **+0.044** |
# | `Envision_deltaPI` (charge) | **−0.253** | **+0.382** | −0.253 × +0.382 = **−0.096** |
#
# > **What "standardised" means here:** the raw `DDmut_score` for this variant is −2.537
# > kcal/mol. Standardising (Part 2.7) rewrites that as **−2.205**, meaning *"2.2 standard
# > deviations below the average variant"*. Every feature is converted this way so their
# > weights can be compared directly.
#
# **Step 2 — add them all up, plus the intercept.**
#
# The **intercept** is the model's starting point before any feature is considered — the
# baseline tilt of the scales.
#
# ```
#     +1.501   (stability - does most of the work)
#     +0.222   (conservation)
#     +0.121   (burial)
#     +0.044   (constraint)
#     -0.096   (charge - the only one pulling the other way)
#     -0.325   (intercept, the baseline)
#   ──────────
#     +1.466   <- this is the LOG-ODDS
# ```
#
# **Step 3 — convert log-odds back to a probability.**
#
# ```
#   probability = 1 / (1 + e^(-1.466))
#               = 1 / (1 + 0.231)
#               = 0.813
# ```
#
# **Step 4 — read the answer.**
#
# > The model is **81.3% confident** this variant is **AM-direction** — that 🧊 AlphaMissense
# > will call it pathogenic and 🧬 ESM1b will not.
#
# **Was it right?** 🧊 AlphaMissense scored it **0.938** (pathogenic). 🧬 ESM1b scored it
# **−6.05**, which is *above* its −7.5 cutoff, so benign. **AM-direction. The model got it
# right.**
#
# ---
#
# ### 👀 Notice which term did the work
#
# Look back at step 2. **Stability alone contributed +1.501** — more than every other feature
# put together, and more than the final total of +1.466 (because the intercept and the charge
# term pull back slightly).
#
# Two negatives made a positive: the variant is destabilising (**−2.205**) and the weight on
# destabilisation is negative (**−0.681**), so multiplying them gives a large **positive** push
# toward AM-direction.
#
# That single fact — *destabilising variants get pushed toward 🧊 AlphaMissense* — is the
# headline finding of this entire notebook, and you have just computed it by hand for one
# variant.
#
# > **We will do this again for real in Part 4**, with the model's own numbers rather than
# > rounded ones, and check the answer against what actually happened.
#
# ---
#
# > ### ⚠️ The trap that nearly caught this analysis
# >
# > A coefficient's meaning depends on the **feature's sign convention**.
# >
# > `DDmut_score` is negative when destabilising. So a *negative coefficient* on it means
# > *"more negative DDmut → more AM-direction"* — which is *"more destabilising → AM-direction"*.
# >
# > We originally predicted a **positive** coefficient for this, having assumed the convention
# > ran the other way. The biological prediction was right; the written-down sign was wrong.
# > We only caught it by checking the tool's documentation.
# >
# > **Always verify the sign convention of a feature before interpreting its coefficient.**

# %%
# Worked example: probability -> odds -> log-odds, and back again.
# Pure Python, no libraries needed - run this to see the three scales side by side.
import math

print(f"{'probability':>12} {'odds':>10} {'log-odds':>10}   {'back to p':>10}")
print("-" * 48)
for p in [0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 0.95]:
    odds = p / (1 - p)
    log_odds = math.log(odds)
    back = 1 / (1 + math.exp(-log_odds))      # the "logistic" / "sigmoid" function
    print(f"{p:>12.2f} {odds:>10.3f} {log_odds:>10.3f}   {back:>10.2f}")

print("\nNotice: log-odds is symmetric about 0.")
print("  p = 0.75 gives +1.099 and p = 0.25 gives -1.099 - equal and opposite.")
print("  The last column converts back, confirming nothing is lost.")

# %% [markdown]
# ## 2.6 Class imbalance, and what "balanced" does
#
# Our two groups are very unequal:
#
# ```
#   ESM-direction:   91 variants
#   AM-direction:    40 variants      <-- the minority
# ```
#
# Roughly **2.3 to 1**.
#
# ### Why that is a problem
#
# A model is trained to get as many predictions right as possible. With this split, there is a
# lazy strategy available: **always guess ESM-direction**. That scores 91/131 ≈ 69% correct,
# without learning anything at all.
#
# **Analogy.** Train a model to spot a rare disease affecting 1 person in 1,000. "Nobody has
# it" is 99.9% accurate and completely useless.
#
# ### The fix: `class_weight="balanced"`
#
# We tell the model that **mistakes on the small group cost more**. Concretely, each
# AM-direction example is treated as worth about 2.3 ordinary examples.
#
# Now the lazy strategy stops paying: getting all the AM-direction cases wrong incurs a large
# penalty. The model is forced to find features that genuinely separate the groups.
#
# **The trade-off:** it will predict AM-direction more readily, so it makes more false
# positives on that class. For our purpose — understanding *which features separate the
# groups* — that is the right trade.

# %% [markdown]
# ## 2.7 Overfitting, standardisation, and regularisation
#
# ### Overfitting: memorising instead of learning
#
# **Analogy.** A student preparing for an exam can either learn the material, or memorise the
# answers to last year's paper. Both score well on last year's paper. Only one survives a new
# paper.
#
# A model with too much freedom does the second thing: it fits the noise in the specific data
# it was shown, and fails on anything new.
#
# With only **40 examples in our smaller group**, this risk is serious.
#
# ---
#
# ### Standardisation: putting features on a common scale
#
# Our features have wildly different units. `DDmut_score` runs roughly −3.5 to +2.3. `HH:1.50` is
# a count running 0 to 61. Raw coefficients would be incomparable.
#
# **Standardising** converts each feature to "how many standard deviations from its average":
#
# $$z = \frac{x - \text{mean}}{\text{standard deviation}}$$
#
# After this, every feature has average 0 and spread 1, and coefficients can be compared
# directly.
#
# > **Critical detail:** the standardisation must be computed **inside** each
# > cross-validation fold, using only that fold's training data. Computing it once on
# > everything leaks information about the test set into training. Our code enforces this by
# > putting the scaler inside a scikit-learn `Pipeline`.
#
# ---
#
# ### Regularisation: penalising complexity
#
# **L2 regularisation** (also called ridge) adds a penalty for large coefficients. The model
# now minimises:
#
# $$\text{(prediction error)} \;+\; \frac{1}{C}\sum_{j} \beta_j^2$$
#
# | Symbol | Meaning |
# |---|---|
# | $\beta_j$ | the coefficient for feature $j$ |
# | $\sum_j \beta_j^2$ | add up all the squared coefficients |
# | $C$ | how much freedom the model is allowed |
#
# **In everyday terms:** the model is told *"fit the data, but don't get carried away."* Large
# coefficients must earn their size.
#
# **How `C` behaves — note it is inverted:**
#
# | `C` | Penalty | Effect |
# |---|---|---|
# | **Small** (0.01) | **Strong** | coefficients shrunk hard, model kept simple |
# | **Large** (10) | **Weak** | model nearly free to do as it likes |
#
# We don't guess `C` — we let cross-validation choose it (Part 2.10). Our data consistently
# picks **small** values — on the whole cohort, the smallest on offer — meaning it wants heavy
# shrinkage. That is what you'd expect with only 40 minority examples.

# %% [markdown]
# ## 2.8 Events per variable: how many features are we allowed?
#
# ### The rule
#
# A widely-used guideline says you need about **10 examples of your rarer outcome for every
# feature** you put in the model. It's called **events per variable (EPV)**, and comes from
# simulation work by Peduzzi and colleagues in 1996.
#
# **Analogy.** Fitting a line through 2 points is pointless — it always fits perfectly and
# tells you nothing. Fitting it through 100 points is informative. More parameters demand more
# data.
#
# ### Our arithmetic
#
# ```
#   Minority class (AM-direction):  40 variants
#   40 / 10  =  4  ->  about 4 features
# ```
#
# But there's a complication that tightens it further.
#
# ### Why the real number is smaller than 40
#
# Several of our features — conservation, burial, disorder — are properties of a **position**,
# not of a specific substitution. Every variant at position 1961 has the **same** ConSurf
# score, the same burial, the same disorder value.
#
# So if three different variants at position 1961 are all in our dataset, they are not three
# independent observations. They're closer to one observation counted three times.
#
# The 40 AM-direction variants sit at only **28 distinct positions**.
#
# ```
#   28 / 10  =  2.8  ->  about 3 features
# ```
#
# **We still use five — fewer examples per feature than the rule asks for, and on purpose.**
#
# The five were fixed when the dataset held 52 such positions, and the rule then allowed five.
# On 2026-09-24 the supervisor redefined the dataset: variants of uncertain significance (VUS)
# were removed everywhere, and the Cornelis et al. classifications were brought in. The count fell
# to 28. Obeying the rule would now mean cutting to three features, and the priority order fixed
# in advance would then drop burial (`HH:1.50`) — one of the two features that had shown an
# effect. Dropping a feature *because of what it showed* is exactly the kind of after-the-fact
# choice this analysis exists to avoid (Part 2.12).
#
# So we kept five, at about **5.6 examples per feature**, and treat that honestly:
#
# - it is stated as a limitation, not hidden;
# - the rule of ten was worked out for models *without* a penalty, and L2 regularisation (Part
#   2.7) exists precisely to cope with fewer examples per feature;
# - two extra checks, written down before any model saw the new data, test whether the results
#   are small-sample artefacts without dropping anything: a **stronger penalty** (only small
#   values of `C` allowed) and a **different fitting method** (Firth's correction, which is
#   designed for small samples). Part 6 reports what they found.
#
# The thing we claim is the **sign** of each coefficient, and overfitting makes signs unstable,
# so the resampling in Part 2.11 and those two checks are what stand behind every claim.
#
# ### The cost of being strict
#
# We had eight candidate mechanisms and room for five. **Three had to be dropped** — including
# one that was part of our stated hypothesis.
#
# Rather than quietly rearranging our priorities to keep it, we dropped it as the pre-declared
# ordering required, and report that finding in an explicitly exploratory 8-feature model.
# Part 2.12 explains why that discipline matters.

# %% [markdown]
# ## 2.9 Multicollinearity and VIF
#
# ### The problem
#
# **Analogy.** You want to know whether temperature affects ice-cream sales, so you record the
# temperature with two thermometers — one in Celsius, one in Fahrenheit — and put both in your
# model.
#
# The model now cannot decide which one deserves the credit. It might assign +50 to one and
# −49 to the other, and the sum still fits. The coefficients become **unstable and
# uninterpretable**, even though predictions look fine.
#
# This is **multicollinearity**: features carrying the same information.
#
# ### Our data has it badly
#
# We started with **131 candidate features**. Among them were **494 pairs correlated above
# 0.95**, and 48 pairs at 0.999 or higher — literally the same information twice.
#
# ### VIF: measuring it
#
# The **Variance Inflation Factor** asks, for each feature: *how well can the other features
# predict this one?*
#
# $$\text{VIF}_j = \frac{1}{1 - R^2_j}$$
#
# where $R^2_j$ is how much of feature $j$ the others explain (0 = nothing, 1 = perfectly).
#
# | $R^2$ | VIF | Interpretation |
# |---|---|---|
# | 0 | 1 | independent — ideal |
# | 0.5 | 2 | mild overlap |
# | 0.8 | **5** | substantial — **our cutoff** |
# | 0.9 | 10 | the more common textbook cutoff |
# | 1.0 | ∞ | perfectly redundant |
#
# We use **5**, which is stricter than the usual 10. VIF cutoffs are conventions without deep
# theoretical justification (O'Brien 2007), so we fixed ours in advance and then checked how
# much it mattered. Six of the eight chosen features are unaffected if the cutoff is loosened to
# 10 or dropped altogether; tightening it to 2.5 changes three, one of them by removing the
# stability feature `DDmut_score` entirely. So the choice matters, which is exactly why it had
# to be fixed before any model was fitted.
#
# > ### ⚠️ Worth noticing — a bug this caught
# >
# > Our first VIF implementation used a fast shortcut based on inverting the correlation
# > matrix. It returned values like **−1.6 × 10¹⁵**.
# >
# > VIF cannot be negative — it's at minimum 1. The nonsense was a symptom: three features were
# > **exactly** linearly related (`Envision_deltaWeight` = `AA2_weight` − `AA1_weight`), which
# > makes the matrix impossible to invert, and the shortcut returned garbage instead of failing.
# >
# > Two lessons. **First**, checking pairs of features isn't enough — a three-way relationship
# > can hide when no single pair looks suspicious. **Second**, when a number is impossible,
# > investigate rather than round it off. We switched to the slower definition, which correctly
# > returns infinity and eliminates the offender.

# %% [markdown]
# ## 2.10 Cross-validation — and the trap specific to this data
#
# ### The basic idea
#
# How do you know your model works on data it hasn't seen? You hide some.
#
# **k-fold cross-validation:**
#
# 1. Split the data into `k` equal parts (we use 5)
# 2. Train on 4 parts, test on the 5th
# 3. Repeat so every part is the test set exactly once
# 4. Average the five scores
#
# ```
#   Round 1:  [TEST ][train][train][train][train]
#   Round 2:  [train][TEST ][train][train][train]
#   Round 3:  [train][train][TEST ][train][train]
#   Round 4:  [train][train][train][TEST ][train]
#   Round 5:  [train][train][train][train][TEST ]
# ```
#
# ### 🔑 The trap: grouping by residue position
#
# Recall from 2.8 that several features are properties of a **position**. Now suppose
# variants `G1961E` and `G1961A` — same position, different substitutions — end up in
# different folds.
#
# The model trains on one and is tested on the other. But they share nearly all their feature
# values. **That is not a fair test.** It is close to testing on the training data, and it
# inflates the score.
#
# **The fix:** split by **position**, not by variant. All variants at position 1961 go into
# the same fold together. In scikit-learn this is `StratifiedGroupKFold` with position as the
# group.
#
# In our data no position holds both directions (0 of 110), so the grouping is clean.
#
# ### Nested cross-validation: two loops
#
# We also need to choose `C` (Part 2.7). Choosing it using all the data would leak — the
# reported score would be optimistic.
#
# So we nest:
#
# ```
#   OUTER loop (5 folds) - measures performance
#     |
#     +-- hold out fold i as the test set
#           |
#           +-- INNER loop (3 folds) on the remaining data only
#           |     tries C = 0.003, 0.01, 0.03, 0.1, 0.3, 1, 3, 10
#           |     picks the best
#           |
#           +-- refit with that C, then score on fold i
# ```
#
# **The inner loop never sees the outer test fold.** That is what makes the reported number
# honest.
#
# ### Reading a ROC-AUC
#
# Performance is reported as **ROC-AUC**. Its interpretation is pleasingly concrete:
#
# > Pick one AM-direction variant and one ESM-direction variant at random. **ROC-AUC is the
# > probability the model gives the AM-direction one a higher score.**
#
# ---
#
# ### 🔔 The two-bell-curves picture
#
# Here is what that means visually. The model gives every variant a score. Draw two humps —
# one for each real group — showing where their scores land.
#
# **AUC = 0.50 — the humps sit exactly on top of each other:**
#
# ```
#                        ╱▔▔▔╲
#                      ╱███████╲              both groups score
#                    ╱███████████╲            identically - the model
#                  ╱███████████████╲          cannot tell them apart
#                ──────────────────────────
#                      model score →
#
#              🔴 ESM-direction and 🔵 AM-direction perfectly overlaid
#              USELESS. You may as well flip a coin.
# ```
#
# **AUC = 1.00 — the humps are completely separate:**
#
# ```
#            ╱▔▔╲                        ╱▔▔╲
#          ╱🔴🔴🔴🔴╲                    ╱🔵🔵🔵🔵╲        a line can be drawn
#        ╱🔴🔴🔴🔴🔴🔴╲                ╱🔵🔵🔵🔵🔵🔵╲      between them with
#      ╱🔴🔴🔴🔴🔴🔴🔴🔴╲            ╱🔵🔵🔵🔵🔵🔵🔵🔵╲    NOTHING on the wrong side
#    ──────────────────────┼──────────────────────────
#                          ↑
#                     perfect cut
#           PERFECT. In real biology, suspect a bug.
# ```
#
# **AUC = 0.821 — our actual result. Clearly pulled apart, but overlapping:**
#
# ```
#            ╱▔▔╲
#          ╱🔴🔴🔴🔴╲    ╱▔▔╲
#        ╱🔴🔴🔴🔴🔴🔴╲╱🔵🔵🔵╲              the humps have separated,
#      ╱🔴🔴🔴🔴🔴🔴🔴🟣🔵🔵🔵🔵🔵╲            but they still overlap
#    ──────────────────────────────────
#                    ↑
#           overlap zone - the variants
#           the model gets wrong
#
#           STRONG. Most of the time it's right. Not always.
# ```
#
# ### Why 0.5 is the floor, not 0
#
# A model scoring **0.0** would be perfectly *wrong* every time — which means simply flipping
# its answers gives you a perfect model. So genuine ignorance is **0.5**, not 0. That is why
# the permutation test in Part 5 checks that random labels produce ≈ 0.5: anything else means
# something is leaking.
#
# | AUC | Meaning |
# |---|---|
# | 0.5 | coin flip — useless |
# | 0.7 | modest |
# | **0.8–0.9** | **strong** ← we are here, at 0.821 |
# | 1.0 | perfect (suspect a bug) |

# %% [markdown]
# ## 2.11 The bootstrap: how sure are we about a coefficient?
#
# ### The question
#
# Our analysis puts the `DDmut_score` coefficient at about −1.0. But we have only 131 variants.
# With a **different** 131 variants, would we have got −1.0, or −0.2, or +0.4?
#
# If the answer could plausibly be positive, we cannot claim the effect is negative.
#
# ### 🪣 The bucket of balls
#
# We can't collect more data. So we **simulate** collecting it — and the mechanism is easier to
# picture with a bucket than with an equation.
#
# **Put 110 coloured balls in a bucket.** One ball per residue position in our data.
#
# ```
#                  ╭──────────────────────────╮
#                  │  🔴🔵🟢🟡🟣🔴🔵🟢🟡🟣   │
#                  │  🟢🟡🔴🔵🟣🟢🟡🔴🔵🟣   │    110 balls
#                  │  🔵🟣🟡🟢🔴🔵🟣🟡🟢🔴   │    one per position
#                  ╰──────────────────────────╯
# ```
#
# **Now do this 110 times:**
#
# 1. 🤏 Reach in and pull out **one ball**
# 2. ✍️ **Write down its colour**
# 3. 🪣 **Put it straight back in** ← this is the crucial bit
# 4. 🔀 Shake the bucket
#
# You end up with a list of 110 colours. But because every ball went back each time, **some
# balls got drawn two or three times, and some never got drawn at all.**
#
# ```
#   Draw 1:  🔴       Your new list: 🔴🟢🟢🟡🔴🔵🟢 ...
#   Draw 2:  🟢
#   Draw 3:  🟢  ← same ball again!       🟢 appeared 3 times
#   Draw 4:  🟡                           🟣 never appeared at all
#   Draw 5:  🔴  ← and again
#   ...
# ```
#
# **That list is one "bootstrap resample".** It is the same size as your real data, made of
# your real data, but with a different mix — exactly as if luck had dealt you a slightly
# different set of variants.
#
# **Then: fit the entire model on that list, and write down the coefficients.**
#
# **Then do the whole thing 1,000 more times.**
#
# ---
#
# ### What you get at the end
#
# One thousand answers for every coefficient, instead of one:
#
# ```
#   DDmut_score coefficient across 1,000 resamples:
#
#        -2.7  -2.4  -2.1  -1.8  -1.5  -1.2  -0.9  -0.6  -0.3   0   +0.3
#          │     │  ▁▂▃▄▅▆▇███████▇▆▅▃▂▁   │     │     │     │    │
#          └─────┴──── all 1,000 answers land in here ────┴─────┴──── ZERO
#                                                                never reached
#
#         95% of them fall between -2.20 and -0.08  <- the confidence interval
# ```
#
# **Because zero is outside that range, we can say the effect is genuinely negative.** If the
# spread had straddled zero, we couldn't.
#
# > ### Why putting the ball back isn't cheating
# >
# > It feels like you're inventing data. You aren't — you're measuring **how much your answer
# > depends on luck**.
# >
# > If your finding is solid, it survives being asked 1,000 slightly different ways. If it only
# > appeared because of a handful of unusual variants, some resamples will miss those variants
# > and the answer will swing wildly. **The spread is the point.**
#
# ### Reading the output
#
# **95% confidence interval** — the middle 95% of the 1,000 answers.
#
# > If the interval **excludes zero**, the effect's direction is reliable.
# > If it **includes zero**, we cannot rule out no effect at all.
#
# **Sign stability** — what fraction of the 1,000 fits gave the same sign. 1.000 means all
# 1,000 agreed.
#
# ### One more grouping detail
#
# For the same reason as cross-validation, we resample **positions**, not variants. Resampling
# variants would treat several rows at one position as independent observations and produce
# intervals that are too narrow — overconfident.

# %% [markdown]
# ## 2.12 Confirmatory versus exploratory: why writing things down first matters
#
# This is a scientific-method point rather than a technical one, and it may be the most
# important section in Part 2.
#
# ### The problem it solves
#
# Give a flexible analyst a dataset and enough choices — which variants to include, which
# features, which cutoffs — and they can usually produce an interesting-looking result. Not by
# dishonesty, but because each small decision gets made in the direction that "looks better",
# and there are dozens of them.
#
# ### The fix: decide in advance, in writing
#
# Before fitting anything, we wrote down in `analysis_plan.md`:
#
# - which variants to exclude, and why
# - which features, chosen by a rule that **never looks at the outcome**
# - how many features the sample size permits
# - **what we predicted each coefficient's sign would be**
# - which analyses are primary, and which are secondary
#
# With that fixed, a result either matches the prediction or it doesn't — and we cannot quietly
# change the prediction afterwards.
#
# ### Two grades of result, used throughout Part 5
#
# | Grade | Meaning | Weight |
# |---|---|---|
# | **Confirmatory** | Predicted in advance, then tested | Strong |
# | **Exploratory** | Noticed afterwards | Suggestive; needs independent testing |
#
# Exploratory findings are not worthless — many discoveries start there. But they are
# **hypotheses**, not conclusions.
#
# ### Two places this discipline cost us something
#
# **1. We lost a feature we wanted.** Our priority ordering, fixed in advance, meant that with
# only five slots one of our own hypothesis's features got dropped. Re-ordering to keep it
# would have been choosing the rule to suit the result.
#
# **2. We had to report a mis-labelled feature rather than fix it.** `Envision_deltaPI` turned
# out to measure direction of charge change, not severity (Part 2.4). We noticed *after* seeing
# its coefficient. Swapping in the absolute value would have been a change triggered by having
# seen the answer — so we corrected the *claim* instead of the *measurement*.
#
# > ### The test to apply
# >
# > Ask: **"Would I have made this change if the result had come out differently?"**
# >
# > If no, the change is being driven by the result, and it belongs in a clearly-labelled
# > exploratory analysis rather than the main one.

# %% [markdown]
# ### 📝 Learning checkpoints — Part 2
#
# 1. **A coefficient for `Consurf_score` comes out negative. ConSurf is negative when a
#    position is *more* conserved. Does this mean conserved positions go AM-direction or
#    ESM-direction?** *(Work through it slowly — this is the trap from 2.5.)*
#
# 2. **Why do we split cross-validation folds by residue position rather than by variant?
#    What specifically would go wrong otherwise?**
#
# 3. **A bootstrap gives a coefficient of +0.4 with a 95% interval of [−0.1, 0.9]. Can we
#    claim the effect is positive? Why not?**
#
# 4. **We have 28 independent minority-class observations. At ten per feature that allows about
#    three features, yet we use five. Explain the rule, what could go wrong with fifteen, and why
#    we still chose five.**
#
# 5. **A colleague finds a surprising result, then changes one of their inclusion criteria and
#    the result gets stronger. What should they do, and why?**
#
# ---
#
# **Answers to check yourself against:**
#
# 1. Negative coefficient = higher ConSurf pushes toward ESM-direction. Higher ConSurf =
#    *more variable*. So variable → ESM-direction, therefore **conserved → AM-direction**.
# 2. Position-level features are identical across substitutions at one position, so splitting
#    by variant puts near-identical rows in both train and test, inflating the score.
# 3. No. The interval includes zero, so a true effect of zero — or a negative one — is
#    compatible with the data.
# 4. At ~10 events per feature, 28 supports ~3. With fifteen the model would fit noise, and
#    coefficient signs would flip between resamples. We kept five because cutting to three would
#    have dropped a feature because of what it had shown (Part 2.8); the price is wider
#    intervals, checked by two extra analyses planned in advance.
# 5. Report both, label the changed version exploratory, and state that the change came after
#    seeing the result.

# %% [markdown]
# ---
# # Part 3 — Data and Preprocessing
#
# From here on, every section runs real code. Each code cell is preceded by an explanation of
# what it is about to do, and followed by an explanation of how it did it.
#
# ---
#
# ## 📊 First: what a "DataFrame" is
#
# You will see the word **DataFrame** hundreds of times. It sounds technical. It isn't.
#
# > ### **A DataFrame is a spreadsheet.**
# >
# > That's it. That's the whole idea.
#
# If you have ever used Excel or Google Sheets, you already understand it:
#
# ```
#                  ┌──────────┬────────────┬──────────┬─────────────┐
#                  │ variant  │ DDmut_score│ HH:1.50  │ Significance│   <- COLUMNS
#                  ├──────────┼────────────┼──────────┼─────────────┤
#    each ROW  ->  │ G1961E   │   -1.111   │    13    │ Pathogenic  │
#    is ONE     -> │ N1868I   │   +0.078   │     8    │ Pathogenic  │
#    variant    -> │ I1100T   │   -2.537   │    25    │ Pathogenic  │
#                  └──────────┴────────────┴──────────┴─────────────┘
# ```
#
# | Spreadsheet word | Python word | In our data |
# |---|---|---|
# | The whole sheet | **DataFrame** | all our variants |
# | A row | a **row** | **one variant** |
# | A column | a **column** or *Series* | one **measurement**, for every variant |
# | A cell | a **value** | one measurement for one variant |
#
# The library that provides DataFrames is called **pandas**, abbreviated `pd` in code. So when
# you see `pd.read_csv(...)`, read it as *"pandas, please open this spreadsheet file."*
#
# ---
#
# ## 🔣 Micro-glossary: the symbols you will see
#
# Python uses a few symbols that look like maths but mean something slightly different. These
# five cover almost everything in this notebook.
#
# | Symbol | Say it as | Example | Means |
# |---|---|---|---|
# | `=` | **"gets set to"** | `x = 5` | put 5 into the box called `x` |
# | `==` | **"is exactly equal to?"** | `Source == "gnomAD"` | *asks a question*, answers True or False |
# | `!=` | **"is NOT equal to?"** | `direction != "concordant"` | True when they differ |
# | `~` | **"NOT"** — flips it | `~is_gnomad` | True becomes False, False becomes True |
# | `&` | **"AND"** | `A & B` | True only when **both** are True |
#
# > ### ⚠️ The one that trips everybody up
# >
# > **`=` and `==` are completely different.**
# >
# > - `x = 5` **does** something: it stores 5.
# > - `x == 5` **asks** something: *"is x equal to 5?"* and gives back True or False.
# >
# > One assigns. One questions. Mixing them up is the single most common beginner error.
#
# **A worked example of `~` (NOT), because it looks strange:**
#
# ```
#   is_gnomad      =  [True,  True,  False, True ]     "is this from gnomAD?"
#   ~is_gnomad     =  [False, False, True,  False]     "is this NOT from gnomAD?"
# ```
#
# So `df[~df["is_gnomad"]]` reads as: *"give me the rows where it is NOT from gnomAD."*
#
# ---
#
# ## 3.1 Setup, and what makes an analysis reproducible

# %%
import hashlib
import warnings
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
import sklearn
from sklearn.exceptions import ConvergenceWarning

# lbfgs does not always converge at the weakly-penalised end of the C grid on a cohort this
# small. Those fits are the ones cross-validation discards anyway, so the warnings carry no
# information about the results.
warnings.filterwarnings("ignore", category=ConvergenceWarning)

# --- Constants and analytical functions come from the shared core -----------------------
# abca4_core.py holds the single implementation used by every edition of this notebook.
# test_equivalence.py verifies that all editions produce identical headline numbers.
import abca4_core as core
from abca4_core import (
    RANDOM_STATE, AM_PATHOGENIC, AM_AMBIGUOUS_LOW, ESM_PATHOGENIC,
    EXCLUDED_SOURCES, EXCLUDED_SIGNIFICANCE, METADATA_COLUMNS,
    C_GRID, C_GRID_EXTENDED, N_OUTER, N_INNER, N_BOOT, N_BOOT_ROBUST,
    N_PERM, PERM_C, CORR_CUTOFF, VIF_CUTOFF,
    PRIMARY_BUDGET, SECONDARY_BUDGET,
    ARPEGGIO_TYPES, PHARMACOPHORES, GROUP_NAMES, PREFERENCE,
)

rng = np.random.default_rng(RANDOM_STATE)

# Published classification thresholds

DATA = Path.cwd()
ESM_FILE = DATA / "ESM1b-P78363.csv"
AM_FILE = DATA / "AlphaMissense-Search-P78363.tsv"
FEATURE_FILE = DATA / "ABCA4_mutations_annotated_with_features.csv"

# derived/ was dropped: nothing in this notebook writes intermediate CSV, so the directory
# was created empty on every run and the .gitignore entry described a step that never ran.
FIGURES = DATA / "figures"
FIGURES.mkdir(exist_ok=True)

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 60)

# Columns that describe the variant rather than its biophysics — never model features.

print(f"Working directory : {DATA}")
for f in (ESM_FILE, AM_FILE, FEATURE_FILE):
    status = "found" if f.exists() else "MISSING"
    print(f"  {status:<8} {f.name}")

# %% [markdown]
# ### What that cell did
#
# **`import` statements** bring in pre-written code libraries so we don't rebuild everything:
#
# | Library | What it gives us |
# |---|---|
# | `pandas` | tables of data — think a spreadsheet you can command in code |
# | `numpy` | fast maths on lists of numbers |
# | `scikit-learn` | the machine-learning tools (models, cross-validation) |
# | `hashlib` | checksums, for the reproducibility record below |
# | `pathlib` | file locations, written portably |
#
# **`RANDOM_STATE = 42`** fixes the *random seed*. Several steps here involve randomness —
# shuffling data into folds, drawing bootstrap resamples. Computers generate random numbers
# from a starting value; fix that value and you get the same "random" sequence every time.
# **Without this, re-running the notebook would give slightly different numbers each time.**
# The choice of 42 is arbitrary and conventional; any fixed number works.
#
# **The three threshold constants** are written once, at the top, with their sources in
# comments. Burying `0.564` somewhere in the middle of the code would make it easy to change
# accidentally and hard to audit.
#
# **`METADATA_COLUMNS`** is the leakage guard from Part 2.4 — the list of columns that
# describe a variant rather than measure it, which must never become model features. It
# includes `esm1b` and `am`, the two predictor scores that define our outcome.

# %% [markdown]
# ## 3.2 The three data files
#
# Everything comes from three files. Understanding what each one is makes the merge in 3.4
# much clearer.
#
# ### `ESM1b-P78363.csv`
#
# ESM1b's score for **every possible** missense variant in ABCA4. Not just observed ones —
# all of them. Each of the 2,273 positions can be changed to any of the other 19 amino acids,
# giving roughly 43,000 possibilities, plus some extras.
#
# ```
#   variant   score    pos
#   M1K      -7.836      1     <- position 1, M replaced by K
#   M1R      -7.255      1
#   ...
# ```
#
# ### `AlphaMissense-Search-P78363.tsv`
#
# The same idea for AlphaMissense. `.tsv` means tab-separated rather than comma-separated —
# same concept, different delimiter.
#
# It stores the variant across three columns (`a.a.1`, `position`, `a.a.2`) rather than as one
# string, so we rebuild the key ourselves later.
#
# ### `ABCA4_mutations_annotated_with_features.csv`
#
# The important one, and much smaller: **3,915 variants** that someone has actually observed
# and catalogued, each with **137 columns** of biophysical measurements — the features from
# Part 2.4.
#
# It also carries, for each variant:
#
# - **`Significance`** — Benign, Pathogenic, or VUS
# - **`Source`** — which database it came from (ClinVar, gnomAD, COSMIC, LOVD, …)
#
# > **Where the data came from.** This file was assembled by the project supervisor. We treat
# > it as given and describe its properties rather than altering it — which matters, because
# > Part 3.4 uncovers a structural quirk in how its labels are distributed.
#
# ### The shape of what follows
#
# ```
#    45,460 ESM1b scores  ─┐
#                          ├─> merged on variant ─> 3,911 variants with everything
#    43,168 AM scores     ─┤
#                          │
#     3,915 annotated     ─┘
# ```
#
# The two big files are filtered down by the small one: we can only analyse variants that have
# biophysical features, and only 3,915 do.
#
# ### The next cell
#
# Reads all three into memory as pandas tables, exactly as they are on disk — no renaming, no
# filtering, no type changes. Those come later, deliberately separated so that each step is
# visible.

# %%
esm_raw = pd.read_csv(ESM_FILE)
am_raw = pd.read_csv(AM_FILE, sep="\t")
feat_raw = pd.read_csv(FEATURE_FILE)

for name, df in [("ESM1b", esm_raw), ("AlphaMissense", am_raw), ("Features", feat_raw)]:
    print(f"{name:<14} {df.shape[0]:>6,} rows x {df.shape[1]:>4} columns")

# %%
print("ESM1b columns:")
print(" ", list(esm_raw.columns))

print("\nAlphaMissense columns:")
print(" ", list(am_raw.columns))

print("\nFeature file columns:")
print(f"  first 12 : {list(feat_raw.columns[:12])}")
print(f"  last 12  : {list(feat_raw.columns[-12:])}")
print(f"  ({feat_raw.shape[1]} columns total — full list withheld for readability)")

# %% [markdown]
# ### Recap — what we have so far

# %%
print(f"""
Three files loaded.

  ESM1b           {esm_raw.shape[0]:>6,} x {esm_raw.shape[1]:>3}   every possible substitution, LLR scores
  AlphaMissense   {am_raw.shape[0]:>6,} x {am_raw.shape[1]:>3}   pathogenicity scores + published class
  Features        {feat_raw.shape[0]:>6,} x {feat_raw.shape[1]:>3}   curated variants with biophysical annotation

Two things to carry into section 2:
  1. The AlphaMissense header line begins with '#', so its first column name
     is '{am_raw.columns[0]}' rather than 'Uniprot ACC'. Needs stripping.
  2. ESM1b has {esm_raw.shape[0] - am_raw.shape[0]:,} more rows than AlphaMissense.
""")

# %% [markdown]
# ### Reproducibility record
#
# Environment and input checksums are recorded by the notebook itself, so a re-run on
# different inputs or a different environment is detectable rather than silent.

# %%
def sha256(path: Path, chunk: int = 1 << 20) -> str:
    """Delegates to abca4_core.sha256 (single source of truth)."""
    return core.sha256(path, chunk)


print(f"Run timestamp (UTC) : {datetime.now(timezone.utc).isoformat(timespec='seconds')}")
print(f"Python              : {sys.version.split()[0]}  [{platform.platform()}]")
print(f"numpy               : {np.__version__}")
print(f"pandas              : {pd.__version__}")
print(f"scipy               : {scipy.__version__}")
print(f"scikit-learn        : {sklearn.__version__}")
print(f"RANDOM_STATE        : {RANDOM_STATE}")

print("\nInput file checksums (SHA-256):")
INPUT_CHECKSUMS = {}
for f in (ESM_FILE, AM_FILE, FEATURE_FILE):
    digest = sha256(f)
    INPUT_CHECKSUMS[f.name] = digest
    print(f"  {f.name:<45} {digest[:16]}…  {f.stat().st_size / 1e6:6.2f} MB")

# %% [markdown]
# **Provenance still to be recorded** (not derivable from the files themselves — ask the
# supervisor / pipeline author): ClinVar release date, gnomAD version, AlphaMissense export
# date, and the tool versions used to generate the biophysical feature columns.

# %% [markdown]
# ## 3.3 Looking before leaping: inspecting the data
#
# ### Why this step exists at all
#
# It is tempting to load data and start modelling. Resist it. Almost every serious analysis
# error traces back to an assumption about the data that nobody checked.
#
# Three things we check, and what each would catch:
#
# | Check | Catches |
# |---|---|
# | **Data types** | a numeric column stored as text, which silently breaks arithmetic |
# | **Missing values** | gaps that a model will either refuse or quietly mishandle |
# | **Value ranges** | impossible values, wrong units, unexpected sign conventions |
#
# ### What to watch for in the output below
#
# **A column that is almost entirely empty.** `REVEL` is a third prediction tool whose scores
# appear in the AlphaMissense file. It turns out to be populated for only **3.7%** of rows.
# That is far too sparse to use — and had we not looked, we might have tried.
#
# **A column where "missing" is ambiguous.** `is_snv` is absent for 69% of rows. If you ever
# filtered on it, you would silently discard most of your data, because missing values are
# excluded by most filters. Missing here means *unknown*, not *no*.
#
# **The sign-convention evidence.** The final table reports what proportion of each key
# feature is negative. `DDmut_score` being ~68% negative is *consistent* with "negative means
# destabilising" — most random amino acid swaps destabilise a protein. But consistency is not
# proof, which is why we later went to the source documentation (Part 2.4).
#
# ### The next three cells
#
# One per file: types, missingness, ranges, and counts of the categorical columns. No
# filtering, no modelling — purely looking.

# %%
print("ESM1b — dtypes and ranges")
print(esm_raw.dtypes.to_string())
print(esm_raw.describe().round(3).to_string())
print(f"\n  duplicate variant keys : {esm_raw['variant'].duplicated().sum()}")
print(f"  missing values         : {esm_raw.isna().sum().sum()}")
print(f"  position range         : {esm_raw['pos'].min()} – {esm_raw['pos'].max()}")

# %%
am = am_raw.copy()
am.columns = [c.lstrip("# ").strip() for c in am.columns]

print("AlphaMissense — dtypes")
print(am.dtypes.to_string())
print("\nMissingness by column:")
miss = am.isna().sum()
print(miss[miss > 0].to_string() if (miss > 0).any() else "  none")

print(f"\n  pathogenicity score range : {am['pathogenicity score'].min():.4f} – "
      f"{am['pathogenicity score'].max():.4f}")
print(f"  position range            : {am['position'].min()} – {am['position'].max()}")
print(f"  duplicate a.a.1+pos+a.a.2 : "
      f"{(am['a.a.1'] + am['position'].astype(str) + am['a.a.2']).duplicated().sum()}")

print("\n  published class counts:")
print(am["pathogenicity class"].value_counts(dropna=False).to_string())

print("\n  REVEL columns — populated?")
for c in ["REVEL pathogenicity score", "REVEL pathogenicity class"]:
    n = am[c].notna().sum()
    print(f"    {c:<28} {n:,} / {len(am):,} non-null ({n / len(am):.1%})")

# %%
print("Feature file — column dtypes")
print(feat_raw.dtypes.value_counts().to_string())

obj_cols = feat_raw.select_dtypes(include="object").columns.tolist()
print(f"\n  object (non-numeric) columns: {obj_cols}")

print(f"\n  duplicate Variant keys : {feat_raw['Variant'].duplicated().sum()}")
print(f"  total missing cells    : {feat_raw.isna().sum().sum()}")
print(f"  position range         : {feat_raw['Position'].min()} – {feat_raw['Position'].max()}")

print("\n  categorical columns:")
for c in ["Significance", "Source", "Annotation"]:
    vc = feat_raw[c].value_counts(dropna=False)
    shown = vc.head(6)
    print(f"    {c} ({feat_raw[c].nunique()} distinct):")
    for k, v in shown.items():
        print(f"      {str(k)[:38]:<40} {v:>6,}")
    if len(vc) > 6:
        print(f"      … {len(vc) - 6} more")

# %% [markdown]
# #### Sign-convention-critical features
#
# `DDmut_score` (ΔΔG) and `Consurf_score` both use conventions where negative can mean
# *more* destabilising / *more* conserved. Their empirical ranges are printed so the
# convention can be checked against tool documentation before any coefficient is interpreted.

# %%
KEY_FEATURES = [
    "DDmut_score", "Consurf_score", "MTR_score", "IUPRED_score", "ANCHOR_score",
    "Demask_matrix", "Demask_log2f_var", "Demask_entropy",
    "Envision_deltavolume", "Envision_delta_PSIC",
]
summary = feat_raw[KEY_FEATURES].describe().T[["min", "25%", "50%", "75%", "max"]]
summary["n_missing"] = feat_raw[KEY_FEATURES].isna().sum()
summary["pct_negative"] = (feat_raw[KEY_FEATURES] < 0).mean() * 100
print(summary.round(3).to_string())

# %% [markdown]
# ### Recap — what inspection told us

# %%
print(f"""
No missing values anywhere: ESM1b {esm_raw.isna().sum().sum()}, features {feat_raw.isna().sum().sum()}.
No duplicate variant keys in any file.

Carry into section 3:
  - AlphaMissense covers positions {am['position'].min()}–{am['position'].max()};
    ESM1b covers {esm_raw['pos'].min()}–{esm_raw['pos'].max()}. The initiator methionine
    is absent from AlphaMissense, which accounts for part of the row-count gap.
  - REVEL columns are present but must be checked for usable content before being
    ignored or used (see output above).
  - Sign conventions for DDmut_score and Consurf_score remain UNRESOLVED; the ranges
    above are evidence, not confirmation.
""")

# %% [markdown]
# ## 3.4 Joining the files, and deciding what to leave out
#
# ### Merging
#
# A **merge** (or *join*) combines tables by matching rows on a shared key. Ours is the
# variant name: `G1961E` in one table is the same variant as `G1961E` in another.
#
# ```
#   features table        ESM1b table          merged
#   ----------------      -------------        ------------------------
#   G1961E | ...      +   G1961E | -11.22  =   G1961E | ... | -11.22
#   N1868I | ...          N1868I |  -9.32      N1868I | ... |  -9.32
# ```
#
# Four of the 3,915 variants don't match. All four are at **position 1** — the very first
# amino acid, the "start" signal for building the protein. AlphaMissense's file begins at
# position 2 and never scores position 1. A small thing, but worth knowing rather than
# shrugging at: unexplained missing rows are how errors hide.
#
# ---
#
# ### Two exclusions, and why they are principled rather than convenient
#
# **COSMIC — excluded.**
#
# COSMIC catalogues **somatic** mutations: changes that arise in cells during a person's
# lifetime, typically in tumours. They are not inherited.
#
# Stargardt disease is **germline** and recessive — you inherit it. A COSMIC "pathogenic"
# label means *this mutation helps a cancer grow*, which is a completely different question
# from *this mutation breaks a retinal transport pump*. Same gene, different biology.
#
# Including them would mix two unrelated definitions of "pathogenic" in one label column.
# **455 variants removed.**
#
# **Cornelis et al. 2023 — included.**
#
# Cornelis and colleagues took ABCA4 variants already in the LOVD database and classified each
# one carefully by hand, using an adapted version of the standard clinical rulebook. An earlier
# version of this analysis left them out, reasoning that they re-interpret existing data under a
# different rulebook. On 2026-09-24 the supervisor reversed that: these are expert-curated
# classifications, and the ones the project trusts most. **All 51 are kept.**
#
# **VUS — removed from the whole analysis.**
#
# A VUS (Part 1.3) has no reliable label. Asking which tool called a variant pathogenic and
# which called it benign only means something when there is a frame of reference for what the
# variant actually is — and for a VUS there is none. So since 2026-09-24 VUS are removed here,
# before anything else is computed, rather than only being left out of the accuracy comparison.
# **812 variants removed.**
#
# > **The principle:** every variant that reaches the analysis should carry a label that means
# > something. That is the job of this step.
#
# ---
#
# ### What the next cell does
#
# 1. Renames columns so the three tables share a common key name
# 2. Merges all three
# 3. Drops variants missing either predictor score (the four position-1 cases)
# 4. Removes COSMIC rows, then VUS
# 5. Prints the count at each stage
#
# Printing counts at every filtering step is a habit worth forming — it makes a mistake
# visible as a number that doesn't match expectations.

# %% [markdown]
# ### 📖 The next cell, translated line by line
#
# This is the most important data-handling cell in the notebook. Here is every line in plain
# English before you read the code.
#
# | Code | In plain English |
# |---|---|
# | `EXCLUDED_SOURCES = [...]` | The list of databases we are leaving out — just one now, COSMIC |
# | `esm = esm_raw.rename(columns={...})` | Take the ESM1b spreadsheet and **rename its columns** so they match the others. `"variant"` becomes `"key"`, `"score"` becomes `"esm1b"` |
# | `am["key"] = am["a.a.1"] + am["position"].astype(str) + am["a.a.2"]` | AlphaMissense stores a variant in **three separate columns** (`G`, `1961`, `E`). **Glue them together** into one label: `"G1961E"`. `.astype(str)` turns the number 1961 into the text "1961" so it can be glued |
# | `am_slim = am.rename(...)[["key", "am"]]` | Keep **only two columns** — the label and the score. We don't need the other eleven |
# | `feat = feat_raw.rename(...)` | Same renaming for the big features spreadsheet |
# | `.merge(esm[...], on="key", how="left")` | **Join the spreadsheets side by side**, matching rows by their `key`. `how="left"` means *"keep every row from the features table, even if there's no match"* |
# | `df[df[[...]].notna().all(axis=1)]` | Keep only rows where **both** scores are present. `notna()` means "is not missing" |
# | `df[~df["Source"].isin(EXCLUDED_SOURCES)]` | Keep rows whose Source is **NOT** in our exclusion list. Remember `~` means NOT |
# | `df[~df["Significance"].isin(EXCLUDED_SIGNIFICANCE)]` | The same trick on the label column: keep rows whose label is **NOT** "VUS" |
# | `.copy()` | Make a genuine copy rather than a reference — avoids a common pandas warning |
#
# ### What "merging" actually looks like
#
# ```
#   FEATURES table                ESM1b table           AlphaMissense table
#   ┌────────┬──────────┐        ┌────────┬───────┐    ┌────────┬───────┐
#   │ key    │ DDmut... │        │ key    │ esm1b │    │ key    │  am   │
#   ├────────┼──────────┤        ├────────┼───────┤    ├────────┼───────┤
#   │ I1100T │  -2.537  │   +    │ I1100T │ -6.05 │  + │ I1100T │ 0.938 │
#   │ G1961E │  -1.111  │        │ G1961E │-11.22 │    │ G1961E │ 0.853 │
#   └────────┴──────────┘        └────────┴───────┘    └────────┴───────┘
#                                        │
#                                        ▼  matched on "key"
#                   ┌────────┬──────────┬───────┬───────┐
#                   │ key    │ DDmut... │ esm1b │  am   │
#                   ├────────┼──────────┼───────┼───────┤
#                   │ I1100T │  -2.537  │ -6.05 │ 0.938 │   <- one row, everything together
#                   │ G1961E │  -1.111  │-11.22 │ 0.853 │
#                   └────────┴──────────┴───────┴───────┘
# ```
#
# The cell below prints the tables **before and after** so you can watch this happen.

# %%

# --- rename columns so all three tables share the same name for "which variant is this" ---
esm = esm_raw.rename(columns={"variant": "key", "score": "esm1b", "pos": "position"})
am["key"] = am["a.a.1"] + am["position"].astype(str) + am["a.a.2"]   # "G" + "1961" + "E"
am_slim = am.rename(columns={"pathogenicity score": "am"})[["key", "am"]]
feat = feat_raw.rename(columns={"Variant": "key", "Position": "position"})

print("BEFORE — three separate tables, first 3 rows of each\n")
print("features table (showing 4 of its 137 columns):")
print(feat[["key", "Significance", "Source", "DDmut_score"]].head(3).to_string(index=False))
print("\nESM1b table:")
print(esm[["key", "esm1b"]].head(3).to_string(index=False))
print("\nAlphaMissense table:")
print(am_slim.head(3).to_string(index=False))

# --- the merge itself: glue them together, matching on the "key" column ---
df = (feat
      .merge(esm[["key", "esm1b"]], on="key", how="left")
      .merge(am_slim, on="key", how="left"))

print("\n\nAFTER — one table, the score columns now attached\n")
print(df[["key", "Significance", "Source", "DDmut_score", "esm1b", "am"]].head(3).to_string(index=False))
print("\n  ^ notice the esm1b and am columns have 'snapped on' to the right-hand side.")

# %% [markdown]
# ### Now the filtering — watch the row count drop
#
# Two filters run in sequence. Each one *removes* rows, and we print the count after each so
# nothing disappears silently.

# %%
n_start = len(df)

# Filter 1: keep only variants that BOTH tools scored.
df = df[df[["esm1b", "am"]].notna().all(axis=1)].copy()
n_dual = len(df)

# Filter 2: drop the excluded database (COSMIC).  ~ means NOT.
df = df[~df["Source"].isin(EXCLUDED_SOURCES)].copy()
n_src = len(df)

# Filter 3: drop the variants of uncertain significance (VUS).
df = df[~df["Significance"].isin(EXCLUDED_SIGNIFICANCE)].copy()
n_incl = len(df)

print(f"Annotated variants                  : {n_start:,}")
print(f"  with both predictor scores        : {n_dual:,}  (-{n_start - n_dual}: initiator Met, absent from AlphaMissense)")
print(f"  after COSMIC exclusion            : {n_src:,}  (-{n_dual - n_src:,})")
print(f"  after removing VUS                : {n_incl:,}  (-{n_src - n_incl:,})")

print(f"""
Reading those four lines:

  We started with {n_start:,} variants that have biophysical measurements.
  {n_start - n_dual} were dropped because AlphaMissense does not score position 1 of any protein.
  {n_dual - n_src:,} more were dropped as COSMIC (cancer) - see above.
  {n_src - n_incl:,} more were dropped as VUS (no reliable label) - see above.

  {n_incl:,} variants go forward.
""")

# %%
df["am_pathogenic"] = df["am"] >= AM_PATHOGENIC
df["esm_pathogenic"] = df["esm1b"] <= ESM_PATHOGENIC
df["is_gnomad"] = df["Source"] == "gnomAD"

labelled = df[df["Significance"].isin(["Benign", "Pathogenic"])].copy()
labelled["y_true"] = labelled["Significance"] == "Pathogenic"

print(f"\nGround-truth set (labelled variants) : {len(labelled):,}")
print(labelled["Significance"].value_counts().to_string())
print("\nBenign labels by source:")
benign_src = labelled[~labelled["y_true"]]["Source"].value_counts()
print(benign_src.to_string())
print(f"\n  gnomAD share of the benign class  : {benign_src.get('gnomAD', 0) / benign_src.sum():.1%}")

# %% [markdown]
# ## 3.5 How each predictor performs alone — with a large caveat first
#
# Before modelling disagreement, it is natural to ask how each tool does on its own. We can
# compare each tool's call against the dataset's clinical labels.
#
# **But the caveat has to come first, because it changes how you read every number below.**
#
# ---
#
# ### ⚠️ Where the "Benign" labels actually come from
#
# The cell above printed the benign labels broken down by source. The pattern is stark:
#
# ```
#   gnomAD   : 1,743 benign        <- 96.7% of all benign labels
#   ClinVar  :    26 benign
#   LOVD     :    20 benign
#   Cornelis :    14 benign
# ```
#
# **Every single gnomAD variant is labelled Benign**, and gnomAD supplies almost all of the
# benign class.
#
# gnomAD is not a disease database. It is a catalogue of **genetic variation observed in
# large populations of people**. So in this dataset, "Benign" effectively means
# **"has been seen in people"** — a frequency-derived label, not a clinical judgement made by
# examining patients.
#
# ### Why that specifically distorts this comparison
#
# Recall Part 2.2: **AlphaMissense was trained using exactly this rule.** Its benign training
# label was "commonly observed in human or primate populations".
#
# So when we test AlphaMissense against a benign class defined by population observation, we
# are partly testing whether it reproduces its own training signal. It will do well, and that
# tells us less than it appears to.
#
# > ### 🔑 The rule to take away
# >
# > **These metrics are descriptive context, not a verdict on which tool is better.**
# >
# > This is exactly why the main analysis does *not* try to predict pathogenicity. The labels
# > are not independent enough of the tools to support that. Predicting the *direction of
# > disagreement* sidesteps the problem entirely, because the clinical labels play no part in
# > defining it.
#
# ---
#
# ### The five metrics, in plain terms
#
# Each is built from four counts. Suppose the tool says "pathogenic" and we compare to the label:
#
# | | Label says pathogenic | Label says benign |
# |---|---|---|
# | **Tool says pathogenic** | **TP** true positive ✅ | **FP** false positive ❌ |
# | **Tool says benign** | **FN** false negative ❌ | **TN** true negative ✅ |
#
# | Metric | Formula | The question it answers |
# |---|---|---|
# | **Recall** (sensitivity) | TP / (TP + FN) | *Of the truly pathogenic ones, how many did we catch?* |
# | **Specificity** | TN / (TN + FP) | *Of the truly benign ones, how many did we correctly leave alone?* |
# | **Precision** | TP / (TP + FP) | *When we shout "pathogenic", how often are we right?* |
# | **F1** | balance of precision and recall | one number summarising both |
# | **MCC** | correlation-like, −1 to +1 | a single score that stays honest when classes are unequal |
#
# **Why MCC rather than plain accuracy:** accuracy is easily fooled. With 1,803 benign and 841
# pathogenic, guessing "benign" every time scores 68% accuracy while being useless. MCC would
# give that strategy 0 — it only rewards genuine agreement. **MCC of 0 means no better than
# chance; 1 means perfect.**
#
# ### The next cell
#
# Defines a function that computes all five from the four counts, then applies it to ESM1b.
# AlphaMissense follows in 3.5b, and the two are shown together for comparison.

# %%
def binary_metrics(y_true: pd.Series, y_pred: pd.Series) -> dict:
    """Delegates to abca4_core.binary_metrics (single source of truth)."""
    return core.binary_metrics(y_true, y_pred)


esm_metrics = binary_metrics(labelled["y_true"], labelled["esm_pathogenic"])

print(f"ESM1b alone  (threshold <= {ESM_PATHOGENIC})\n")
for k in ["TP", "FP", "TN", "FN"]:
    print(f"  {k:<12} {esm_metrics[k]:>6,}")
print()
for k in ["MCC", "precision", "recall", "F1", "specificity"]:
    print(f"  {k:<12} {esm_metrics[k]:>6.3f}")

# %% [markdown]
# ### Recap — cohort and ESM1b alone

# %%
print(f"""
Cohort after fixed exclusions: {n_incl:,} variants, of which {len(labelled):,} carry a
Benign/Pathogenic label ({int(labelled['y_true'].sum()):,} pathogenic, {int((~labelled['y_true']).sum()):,} benign).

ESM1b at the published threshold recovers {esm_metrics['recall']:.1%} of pathogenic variants
(recall) at {esm_metrics['specificity']:.1%} specificity, MCC {esm_metrics['MCC']:.3f}.

The low specificity is expected and threshold-driven: ABCA4's median ESM1b score is
{esm_raw['score'].median():.3f}, below the -7.5 cut, so more than half of all possible
substitutions in this protein fall on the pathogenic side.
""")

# %% [markdown]
# ## 3.5b AlphaMissense alone, and the head-to-head comparison
#
# Identical cohort and identical labels as section 3, so the two rows are directly
# comparable. The label-provenance caveat from section 3 applies equally here — and bites
# harder, since AlphaMissense is fine-tuned on the population-frequency signal that defines
# most of this benign class.

# %%
am_metrics = binary_metrics(labelled["y_true"], labelled["am_pathogenic"])

comparison = pd.DataFrame(
    {"AlphaMissense (>= %.3f)" % AM_PATHOGENIC: am_metrics,
     "ESM1b (<= %.1f)" % ESM_PATHOGENIC: esm_metrics}
).T

counts = comparison[["TP", "FP", "TN", "FN"]].astype(int)
rates = comparison[["MCC", "precision", "recall", "F1", "specificity"]].astype(float).round(3)

print("Confusion counts")
print(counts.to_string())
print("\nPerformance")
print(rates.to_string())

# %% [markdown]
# #### Where the two disagree with each other

# %%
ct = pd.crosstab(df["am_pathogenic"], df["esm_pathogenic"],
                 rownames=["AlphaMissense pathogenic"],
                 colnames=["ESM1b pathogenic"])
print("Analysis cohort (n = %d):" % len(df))
print(ct.to_string())

n_disc = int((df["am_pathogenic"] != df["esm_pathogenic"]).sum())
print(f"\n  concordant : {len(df) - n_disc:,}  ({1 - n_disc / len(df):.1%})")
print(f"  discordant : {n_disc:,}  ({n_disc / len(df):.1%})")

# %% [markdown]
# #### Predictor call rates by label source
#
# Separates "how often does each tool say pathogenic" from "is it right", which the
# metrics above cannot do while the benign class is frequency-derived.

# %%
by_source = df.groupby("Source", observed=True).agg(
    n=("key", "size"),
    am_path_pct=("am_pathogenic", lambda s: s.mean() * 100),
    esm_path_pct=("esm_pathogenic", lambda s: s.mean() * 100),
).sort_values("n", ascending=False)
by_source["gap"] = by_source["esm_path_pct"] - by_source["am_path_pct"]
print(by_source.round(1).to_string())

# %% [markdown]
# ### Recap — the two predictors side by side

# %%
print(f"""
On identical data and labels:

                  MCC     precision  recall   specificity
  AlphaMissense   {am_metrics['MCC']:.3f}     {am_metrics['precision']:.3f}     {am_metrics['recall']:.3f}      {am_metrics['specificity']:.3f}
  ESM1b           {esm_metrics['MCC']:.3f}     {esm_metrics['precision']:.3f}     {esm_metrics['recall']:.3f}      {esm_metrics['specificity']:.3f}

The two tools occupy clearly separated operating points: AlphaMissense is the more
specific and less sensitive, ESM1b the reverse. Neither dominates.

They disagree on {n_disc:,} of {len(df):,} variants ({n_disc / len(df):.1%}) in the
post-exclusion cohort. Section 5 labels the direction of those disagreements, which is
the response variable for the model.

Reminder: with {benign_src.get('gnomAD', 0) / benign_src.sum():.1%} of the benign class
gnomAD-derived, specificity here partly measures agreement with population frequency —
the exact signal AlphaMissense was trained on. Report as descriptive, not as arbitration.
""")

# %% [markdown]
# #### Complementarity: which pathogenic variants does each tool uniquely recover?
#
# AlphaMissense's 285 false negatives are **not** all rescued by ESM1b. Only the subset that
# ESM1b independently calls pathogenic represents genuine complementarity.

# %%
path = labelled[labelled["y_true"]]
only_esm = int((~path["am_pathogenic"] & path["esm_pathogenic"]).sum())
only_am = int((path["am_pathogenic"] & ~path["esm_pathogenic"]).sum())
both = int((path["am_pathogenic"] & path["esm_pathogenic"]).sum())
neither = int((~path["am_pathogenic"] & ~path["esm_pathogenic"]).sum())

print(f"Of {len(path):,} labelled-pathogenic variants:")
print(f"  caught by both              : {both:>5,}")
print(f"  caught by ESM1b only        : {only_esm:>5,}   <- rescued from AlphaMissense's {am_metrics['FN']} FN")
print(f"  caught by AlphaMissense only: {only_am:>5,}")
print(f"  missed by both              : {neither:>5,}")
print(f"\n  union recall (either tool)  : {(both + only_esm + only_am) / len(path):.1%}")

# %% [markdown]
# ## 3.6 Defining the outcome: the discordant set
#
# **This is the most important step in the notebook.** Everything after it depends on getting
# this definition right.
#
# ### What we are building
#
# Each variant has two verdicts — AlphaMissense's and ESM1b's — and each is pathogenic or
# benign. Four combinations exist:
#
# | AlphaMissense | ESM1b | What it is |
# |---|---|---|
# | pathogenic | pathogenic | **agree** — discarded |
# | benign | benign | **agree** — discarded |
# | **pathogenic** | **benign** | **AM-direction** ← keep |
# | **benign** | **pathogenic** | **ESM-direction** ← keep |
#
# We throw away every variant the two tools agree on — about 72% of them — and keep only the
# disagreements. Those become our dataset, and **which kind of disagreement** becomes the
# thing we predict.
#
# > **Why discarding most of the data is correct here.** We are not asking "is this variant
# > pathogenic?". We are asking "when these tools disagree, what drives the disagreement?".
# > Variants they agree on contain no information about that question.
#
# ### Turning a label into a number
#
# A model needs numbers, so:
#
# ```
#   AM-direction   ->  y = 1
#   ESM-direction  ->  y = 0
# ```
#
# **This coding is what makes coefficients readable.** Because 1 = AM-direction, a
# **positive** coefficient means that feature pushes toward AM-direction. Flip the coding and
# every sign in Part 5 would reverse. It is arbitrary but it must be stated, and it must not
# change halfway through.
#
# ### What to expect from the output
#
# The two groups will be **very unequal** — roughly four ESM-direction variants for every one
# AM-direction. That imbalance is a real property of the data, not a mistake, and Part 2.6
# explained how the model is told to handle it.
#
# Watch also for the breakdown by source and by clinical significance. Both show a pattern
# that becomes important later.
#
# ### The next cell
#
# Selects variants where the two calls differ, assigns the direction label, and reports the
# split overall, by database source, and by clinical significance.

# %% [markdown]
# ### 📖 The next cell, translated line by line
#
# Only two lines of code, but they define the entire study. Worth going slowly.
#
# **Line 1:**
# ```python
# disc = df[df["am_pathogenic"] != df["esm_pathogenic"]].copy()
# ```
#
# | Piece | Plain English |
# |---|---|
# | `df["am_pathogenic"]` | the True/False column: *did 🧊 AlphaMissense say pathogenic?* |
# | `df["esm_pathogenic"]` | the True/False column: *did 🧬 ESM1b say pathogenic?* |
# | `!=` | **"is NOT equal to"** — asks whether the two answers **differ** |
# | `df[ ... ]` | the outer brackets mean **"keep only the rows where this is True"** |
# | `.copy()` | take a genuine copy, not a reference |
#
# **Read the whole line as:** *"Keep only the variants where the two tools gave different
# answers."*
#
# Here is what `!=` is doing, row by row:
#
# ```
#   variant   AM says path?   ESM says path?    AM != ESM ?     kept?
#   ────────────────────────────────────────────────────────────────────
#   G1961E        True            True            False         ✗ dropped (they agree)
#   A1038V        False           False           False         ✗ dropped (they agree)
#   I1100T        True            False           TRUE          ✓ KEPT   (they disagree)
#   N1868I        False           True            TRUE          ✓ KEPT   (they disagree)
# ```
#
# **Line 2:**
# ```python
# disc["direction"] = np.where(disc["am_pathogenic"], "AM_direction", "ESM_direction")
# ```
#
# `np.where` is an **if/else for a whole column at once**. Its three parts are:
#
# ```
#   np.where(  a question  ,  answer if True  ,  answer if False  )
# ```
#
# So this reads: *"For each remaining variant — did AlphaMissense say pathogenic? If yes, label
# it `AM_direction`. If no, label it `ESM_direction`."*
#
# We only need to check one tool, because we already know they disagree. If 🧊 AlphaMissense
# said pathogenic, 🧬 ESM1b must have said benign.
#
# > **This new `direction` column is the thing the whole rest of the notebook tries to
# > predict.** Everything from here on is: *given a variant's biophysical measurements, can we
# > guess which of these two labels it has?*

# %%
print("BEFORE — all variants, agreeing and disagreeing (first 3 rows)\n")
print(df[["key", "am", "esm1b", "am_pathogenic", "esm_pathogenic"]].head(3).to_string(index=False))
print(f"\n  total rows: {len(df):,}")

# Keep ONLY the rows where the two tools disagree.  != means "is not equal to".
disc = df[df["am_pathogenic"] != df["esm_pathogenic"]].copy()

# Label which way each disagreement points.  np.where is an if/else for a whole column.
disc["direction"] = np.where(disc["am_pathogenic"], "AM_direction", "ESM_direction")

print("\n\nAFTER — only the disagreements, now labelled (first 3 rows)\n")
print(disc[["key", "am", "esm1b", "am_pathogenic", "esm_pathogenic", "direction"]].head(3).to_string(index=False))
print(f"\n  rows kept: {len(disc):,}  ({len(disc)/len(df):.1%} of the {len(df):,} we started with)")
print(f"  rows dropped: {len(df) - len(disc):,} - the variants where both tools agreed")

print(f"Discordant variants: {len(disc):,} of {len(df):,} ({len(disc) / len(df):.1%})\n")
print(disc["direction"].value_counts().to_string())
ratio = (disc["direction"] == "ESM_direction").sum() / max((disc["direction"] == "AM_direction").sum(), 1)
print(f"\n  ESM:AM ratio = {ratio:.1f} : 1")

# %%
print("Direction by source:")
tab = pd.crosstab(disc["Source"], disc["direction"])
tab["total"] = tab.sum(axis=1)
tab["AM_dir_%"] = tab["AM_direction"] / tab["total"] * 100
print(tab.round(1).to_string())

print("\nDirection by clinical significance:")
tab2 = pd.crosstab(disc["Significance"], disc["direction"])
tab2["total"] = tab2.sum(axis=1)
tab2["AM_dir_%"] = tab2["AM_direction"] / tab2["total"] * 100
print(tab2.round(1).to_string())

# %% [markdown]
# ### The AlphaMissense ambiguous band
#
# AlphaMissense defines 0.34–0.564 as *ambiguous*, not benign. Our binarisation collapses it
# into "benign", so ESM-direction variants in this band represent **"AlphaMissense is
# uncertain"** rather than **"AlphaMissense disagrees"**.
#
# Cheng et al. state directly that *"as the majority of predictions are close to 0 or 1, the
# calibrations for scores between 0.2 and 0.8 are likely less accurate."* The entire ambiguous
# band falls inside that range.

# %%
disc["am_ambiguous"] = disc["am"].between(AM_AMBIGUOUS_LOW, AM_PATHOGENIC, inclusive="left")

print(f"Discordant variants with AlphaMissense in [0.34, 0.564): "
      f"{disc['am_ambiguous'].sum():,} / {len(disc):,} ({disc['am_ambiguous'].mean():.1%})")
print("\nBy direction:")
print(pd.crosstab(disc["direction"], disc["am_ambiguous"],
                  colnames=["AM ambiguous"]).to_string())

esm_dir = disc[disc["direction"] == "ESM_direction"]
print(f"\n  ESM-direction in ambiguous band: {esm_dir['am_ambiguous'].sum():,} / {len(esm_dir):,} "
      f"({esm_dir['am_ambiguous'].mean():.1%})")
print("  (AM-direction cannot be ambiguous by construction: AM >= 0.564.)")

# %% [markdown]
# ### Modelling cohorts and residue grouping
#
# Features such as `Consurf_score`, `MTR_score`, `IUPRED_score` and the interaction counts are
# **position-level**, identical across substitutions at the same residue. Cross-validation and
# bootstrapping must therefore group by residue position, or near-identical rows leak between
# train and test folds.

# %%
for name, subset in [("with gnomAD", disc), ("without gnomAD", disc[~disc["is_gnomad"]])]:
    n_am = int((subset["direction"] == "AM_direction").sum())
    n_esm = int((subset["direction"] == "ESM_direction").sum())
    pos_am = subset.loc[subset["direction"] == "AM_direction", "position"].nunique()
    print(f"{name:<16} n={len(subset):<5} AM-dir={n_am:<5} ESM-dir={n_esm:<5} "
          f"unique positions={subset['position'].nunique():<5} AM-dir positions={pos_am}")

DISCORDANT = disc

# %% [markdown]
# ### What kind of variants are we actually modelling?
#
# Worth pausing on, because it reframes the whole analysis and is easy to skip past.

# %%
# Computed from `disc` directly: the PRIMARY cohort object is not defined until the
# ambiguous-band section below, and a cell must never depend on a name created after it.
_band_excluded = disc[~disc["am_ambiguous"]]

print("Clinical label composition of the modelling cohorts\n")
for nm, s in [("with gnomAD", _band_excluded),
              ("PRIMARY (without gnomAD)", _band_excluded[~_band_excluded["is_gnomad"]])]:
    vc = s["Significance"].value_counts()
    print(f"  {nm}  (n = {len(s)})")
    for k in ["Pathogenic", "Benign"]:
        n = int(vc.get(k, 0))
        print(f"    {k:<12} {n:>5}  ({n / len(s):5.1%})")
    print()

prim = _band_excluded[~_band_excluded["is_gnomad"]]
path_share = (prim["Significance"] == "Pathogenic").mean()
print(f"""In the primary cohort, {path_share:.1%} of variants carry a pathogenic label. VUS were
removed in section 3.4, so every variant here has a label to judge against.

That changes how to read the outcome. It is still the DIRECTION of disagreement, not whether a
variant causes disease. But with nearly every variant labelled pathogenic, an ESM-direction
variant is mostly a labelled-pathogenic variant that AlphaMissense calls benign, and an
AM-direction variant is one that ESM1b calls benign. The labels decide who is in the cohort;
they do not enter the outcome.
""")

# %%
print(f"\nEvents per variable (EPV) in the arm that fixes the feature set:")
small = disc[~disc["is_gnomad"]]
ev_rows = int((small["direction"] == "AM_direction").sum())
ev_pos = small.loc[small["direction"] == "AM_direction", "position"].nunique()
print(f"  by rows              : {ev_rows} events")
print(f"  by residue position  : {ev_pos} independent units  <- the binding number")
print(f"\n  At 10 events per variable, {ev_pos} units would allow ~{ev_pos // 10} features.")
print(f"  The analysis keeps {PRIMARY_BUDGET}, at EPV {ev_pos / PRIMARY_BUDGET:.1f}. Part 2.8 explains why, and")
print(f"  which two checks, planned in advance, stand in for the rule.")

# %% [markdown]
# ### Recap — the outcome variable is now defined

# %%
print(f"""
{len(disc):,} discordant variants labelled by direction:
  ESM_direction {int((disc['direction'] == 'ESM_direction').sum()):,}   AM_direction {int((disc['direction'] == 'AM_direction').sum()):,}   ({ratio:.1f}:1)

{disc['am_ambiguous'].sum():,} ({disc['am_ambiguous'].mean():.1%}) sit in AlphaMissense's ambiguous band, all of them
ESM-direction by construction. Cheng et al. flag scores in 0.2-0.8 as poorly calibrated,
which covers the whole band -> pre-registered sensitivity analysis, and a defensible case
for making exclusion the primary specification.

Feature budget: {PRIMARY_BUDGET} features at EPV {ev_pos / PRIMARY_BUDGET:.1f}, counted by residue position in the
without-gnomAD arm (Part 2.8).
""")

# %% [markdown]
# ### Primary cohort definition (decision confirmed 2026-09-17)
#
# The ambiguous band is **excluded from the primary analysis**. It cannot contain AM-direction
# variants, so the minority class and feature budget are unchanged, while the variants scored
# in a range Cheng et al. call *"likely less accurate"* (262 on the current cohort) are removed
# and imbalance improves.

# %%
PRIMARY = disc[~disc["am_ambiguous"]].copy()          # ambiguous band excluded
SENSITIVITY_FULL_BAND = disc.copy()                    # inclusion = sensitivity check

SELECTION_COHORT = PRIMARY[~PRIMARY["is_gnomad"]].copy()   # feature set is fixed here
VERIFY_COHORT = PRIMARY.copy()                             # VIF disclosure check only

for nm, s in [("PRIMARY (with gnomAD)", PRIMARY), ("SELECTION (without gnomAD)", SELECTION_COHORT)]:
    a = int((s["direction"] == "AM_direction").sum())
    e = int((s["direction"] == "ESM_direction").sum())
    print(f"{nm:<28} n={len(s):<5} AM-dir={a:<4} ESM-dir={e:<4} ratio={e / a:.1f}:1  "
          f"AM-dir positions={s.loc[s['direction'] == 'AM_direction', 'position'].nunique()}")

# %% [markdown]
# ---
# # Part 4 — Modelling and Validation
#
# The data is prepared and the outcome is defined. Part 4 chooses which features to use,
# fits the model, and — most of the work — checks whether the result is trustworthy.
#
# ## 4.1 Choosing features without cheating
#
# ### The situation
#
# We have **131 usable features** and room for **five** (Part 2.8). So 126 must go.
#
# The obvious approach — try lots of combinations and keep whichever predicts best — is
# exactly the wrong one. That is choosing features by looking at the answer, and it
# manufactures results that won't replicate.
#
# > ### 🔑 The governing rule
# >
# > **The selection procedure never looks at the outcome variable.**
# >
# > Not once. Every decision below is made using only (a) how features relate to *each other*
# > and (b) a priority list written down in advance.
#
# ### Five stages
#
# **Stage 1 — Eligibility.** Remove anything that isn't a biophysical measurement: names,
# labels, sources, and critically the two predictor scores. A line of code *asserts* that
# `esm1b` and `am` are absent, so if anyone ever reintroduced them the notebook would stop
# rather than silently produce a meaningless perfect model.
#
# **Stage 2a — Remove near-duplicates.** Any feature correlated above **0.99** with another is
# dropped. Several pairs are at exactly 1.00 — the same number twice under different names.
# *(131 → 75 features.)*
#
# **Stage 2b — Iterative VIF.** Compute VIF for everything (Part 2.9), drop the single worst
# if it exceeds 5, recompute, repeat. One at a time, because removing one feature changes
# everyone else's VIF. *(75 → 51 features.)*
#
# **Stage 3 — Sort into mechanism groups.** Assign each survivor to one of eight biological
# mechanisms: stability, conservation, regional constraint, packing, chemical change,
# interaction disruption, disorder, substitution preference.
#
# **Stage 4 — One representative per group.** Within each group, keep the single feature
# highest on a preference list fixed in advance — preferring the most directly interpretable
# quantity.
#
# **Stage 5 — Cut to budget.** Five slots, eight groups. Drop whole groups from the bottom of
# the priority order. **Never** part of a group, because that would reopen arbitrary choice at
# the margin.
#
# ### Why "one per group" matters more than it looks
#
# Look at how unevenly the 51 survivors distribute:
#
# ```
#   Packing / burial ............ 22 features
#   Interaction disruption ...... 17
#   Physicochemical .............  3
#   DMS preference ..............  3
#   Conservation ................  2
#   Disorder ....................  2
#   Stability ...................  1     <- our headline hypothesis
#   Regional constraint .........  1
# ```
#
# A purely statistical selection would have been swamped by packing and interaction terms —
# and might have excluded `DDmut_score` and `MTR_score` entirely, the two features carrying
# our central prediction. **The group rule protects biological breadth against statistical
# accident.**
#
# ### What it cost us
#
# Five slots means groups 6, 7 and 8 are dropped — including `Demask_matrix`, which was part
# of our own stated hypothesis. We let it go rather than reshuffle the priorities after seeing
# the constraint. It reappears in the 8-feature exploratory model, clearly labelled.

# %%
# --- Stage 1: eligibility -------------------------------------------------------------
NON_FEATURE = METADATA_COLUMNS | {"am_ambiguous", "Annotation", "Significance", "Source"}
candidates = [c for c in SELECTION_COHORT.columns if c not in NON_FEATURE]
X_all = SELECTION_COHORT[candidates].apply(pd.to_numeric, errors="coerce")
X_all = X_all.loc[:, X_all.notna().all() & (X_all.nunique() > 1)]

print(f"Stage 1 — eligibility")
print(f"  columns in cohort            : {SELECTION_COHORT.shape[1]}")
print(f"  after removing metadata      : {len(candidates)}")
print(f"  numeric, non-constant        : {X_all.shape[1]}")
assert "esm1b" not in X_all.columns and "am" not in X_all.columns, "predictor score leaked into features!"
print("  leakage check                : PASSED (no esm1b / am among features)")

# %%
# --- Stage 2: redundancy --------------------------------------------------------------

corr = X_all.corr().abs()
upper = corr.where(np.triu(np.ones(corr.shape), k=1).astype(bool))
near_dupes = [c for c in upper.columns if (upper[c] >= CORR_CUTOFF).any()]
X_dedup = X_all.drop(columns=near_dupes)

print(f"Stage 2a — near-duplicate removal at |r| >= {CORR_CUTOFF}")
print(f"  dropped                      : {len(near_dupes)}")
print(f"  remaining                    : {X_dedup.shape[1]}")


def vif_series(frame: pd.DataFrame) -> pd.Series:
    """Delegates to abca4_core.vif_series (single source of truth).

    VIF by definition, 1/(1-R^2) by regression rather than from the inverse correlation
    matrix, because exact linear dependencies exist in this feature set.
    """
    return core.vif_series(frame)


X_vif = X_dedup.copy()
dropped_vif = []
while X_vif.shape[1] > 1:
    v = vif_series(X_vif)
    worst, worst_val = v.idxmax(), v.max()
    if not np.isfinite(worst_val) or worst_val > VIF_CUTOFF:
        dropped_vif.append((worst, worst_val))
        X_vif = X_vif.drop(columns=[worst])
    else:
        break

print(f"\nStage 2b — iterative VIF elimination at {VIF_CUTOFF}")
print(f"  iterations / dropped         : {len(dropped_vif)}")
print(f"  surviving features           : {X_vif.shape[1]}")
final_vif = vif_series(X_vif).sort_values(ascending=False)
print("\n  survivors and their VIF:")
for name, val in final_vif.items():
    print(f"    {name:<26} {val:6.2f}")

# %% [markdown]
# ### Stages 3–4: mechanism assignment and representative selection
#
# Group membership and the within-group preference order are **declared before inspecting the
# response**. Preference rule, as pre-registered: the most directly interpretable physical
# quantity, and among equals the one most established in the literature.

# %%


def assign_group(col: str) -> int | None:
    """Delegates to abca4_core.assign_group (single source of truth)."""
    return core.assign_group(col)



# Declared within-group preference, most preferred first, with the reason recorded.

survivors = list(X_vif.columns)
by_group: dict[int, list[str]] = {g: [] for g in GROUP_NAMES}
for c in survivors:
    g = assign_group(c)
    if g:
        by_group[g].append(c)

print(f"Stage 3 — mechanism assignment of the {X_vif.shape[1]} VIF survivors\n")
for g, name in GROUP_NAMES.items():
    print(f"  {g}. {name:<28} {len(by_group[g]):>2} survivor(s)")

print("\nStage 4 — representative selection\n")
representatives: dict[int, str] = {}
for g, name in GROUP_NAMES.items():
    prefs, reason = PREFERENCE[g]
    chosen = next((p for p in prefs if p in by_group[g]), None)
    if chosen is None and by_group[g]:
        chosen = sorted(by_group[g])[0]
        reason = "no declared preference survived; alphabetical fallback"
    if chosen:
        representatives[g] = chosen
        print(f"  {g}. {name:<28} -> {chosen:<22} ({reason})")
    else:
        print(f"  {g}. {name:<28} -> none survived VIF")

# %%
# --- Stage 5: budget truncation -------------------------------------------------------

ordered = [representatives[g] for g in sorted(representatives)]
PRIMARY_FEATURES = ordered[:PRIMARY_BUDGET]
SECONDARY_FEATURES = ordered[:SECONDARY_BUDGET]

print(f"\nStage 5 — budget truncation (whole groups, reverse priority order)\n")
print(f"  PRIMARY  ({len(PRIMARY_FEATURES)} features, EPV ~{ev_pos / len(PRIMARY_FEATURES):.1f}) — confirmatory")
for g in sorted(representatives)[:PRIMARY_BUDGET]:
    print(f"    {g}. {GROUP_NAMES[g]:<28} {representatives[g]}")
print(f"\n  SECONDARY ({len(SECONDARY_FEATURES)} features, EPV ~{ev_pos / len(SECONDARY_FEATURES):.1f}) — exploratory")
for g in sorted(representatives)[PRIMARY_BUDGET:SECONDARY_BUDGET]:
    print(f"    {g}. {GROUP_NAMES[g]:<28} {representatives[g]}   <- primary model does NOT test this")

# %% [markdown]
# ### Stage 2b (verification, not re-selection)
#
# VIF for the chosen features is recomputed on the **larger** with-gnomAD cohort. A value above
# the cutoff is **disclosed**, never a trigger to change the feature set — re-selecting per cohort
# would reintroduce the cross-cohort specification mismatch that §9 exists to avoid.

# %%
verify = VERIFY_COHORT[SECONDARY_FEATURES].apply(pd.to_numeric, errors="coerce")
vif_small = vif_series(SELECTION_COHORT[SECONDARY_FEATURES].apply(pd.to_numeric, errors="coerce"))
vif_large = vif_series(verify)

check = pd.DataFrame({"VIF (selection, no gnomAD)": vif_small,
                      "VIF (verify, with gnomAD)": vif_large}).round(2)
check["tier"] = ["primary" if f in PRIMARY_FEATURES else "secondary" for f in check.index]
print(check.to_string())

breaches = check[check["VIF (verify, with gnomAD)"] > VIF_CUTOFF]
print(f"\n  features exceeding VIF {VIF_CUTOFF} in the larger cohort: {len(breaches)}")
if len(breaches):
    print("  DISCLOSE (do not re-select):")
    print(breaches.to_string())
else:
    print("  Redundancy structure is stable across cohorts — nothing to disclose.")

# %% [markdown]
# ### Recap — the five features, and how we got them

# %%
print(f"""
131 eligible features -> {X_dedup.shape[1]} after |r| >= {CORR_CUTOFF} de-duplication
-> {X_vif.shape[1]} after iterative VIF at {VIF_CUTOFF} -> {len(representatives)} mechanism representatives.

PRIMARY   ({len(PRIMARY_FEATURES)}): {', '.join(PRIMARY_FEATURES)}
SECONDARY ({len(SECONDARY_FEATURES)}): {', '.join(SECONDARY_FEATURES)}

The response variable was never consulted. Selection used only the feature correlation
structure of the without-gnomAD primary cohort and the pre-declared mechanism priority.
""")

# %% [markdown]
# ## 4.2 Fitting the model, and validating it honestly
#
# We now have five features and a labelled outcome. Fitting the model is the easy part —
# about three lines. **Measuring its performance honestly is the hard part**, and it is where
# most of this section's code goes.
#
# ### Three things that must hold, or the result is worthless
#
# **1. Standardisation must happen inside each fold.**
#
# Standardising (Part 2.7) needs a mean and a standard deviation. If those are computed on
# *all* the data before splitting, then information about the test fold has leaked into the
# training process — the model has been told something about data it is supposed to be blind to.
#
# The fix is a **`Pipeline`**: a container holding the scaler and the model together, which
# scikit-learn re-fits *as a unit* inside every fold. It is the difference between a slightly
# optimistic number and a correct one.
#
# **2. Folds must be split by residue position, not by variant.**
#
# The trap from Part 2.10. Variants at the same position share nearly all their feature values,
# so splitting by variant puts near-copies in both training and test. `StratifiedGroupKFold`
# with position as the group prevents it.
#
# **3. `C` must be chosen inside the training data only.**
#
# If we tried all eight values of `C` on the full dataset and reported the best score, that
# score would be optimistic — we would have used the test data to make a choice. Hence the
# nested loop.
#
# ### Reading the nested structure in the code
#
# ```
#   for each of 5 OUTER folds:
#         set aside this fold            <- never touched until the very end
#         on the remaining 4 folds:
#               run 3 INNER folds
#               try C = 0.003 ... 10
#               keep whichever C scores best
#         refit with that C
#         score on the set-aside fold    <- this number goes in the average
# ```
#
# The reported ROC-AUC is the average of those five outer scores, plus their standard
# deviation — which tells you how much the answer wobbles depending on which variants happened
# to land in which fold.
#
# ### Two outputs worth watching
#
# **The chosen `C` values.** If the data consistently picks the smallest value offered, that
# means it wants *more* shrinkage than the grid allows — the grid is too narrow and the result
# is being constrained by our arbitrary choice rather than by the data. We check this
# explicitly, and it turned out to matter.
#
# **The spread of the five fold scores.** A tight spread means the model behaves consistently.
# A wide one means performance depends heavily on which variants you happen to test on — a
# warning sign with a dataset this small.
#
# ### Why we fit a "final" model as well
#
# Cross-validation gives an honest *performance estimate*, but each fold produces slightly
# different coefficients. For reporting a single set of coefficients we refit once on all the
# data. Those numbers are **point estimates only** — how confident we are in them comes from
# the bootstrap in 4.3, not from this fit.

# %% [markdown]
# ---
#
# ## 🛑 Before the next few cells: permission to not understand them
#
# > ### **You do not need to understand the next few code blocks to understand the science.**
#
# What follows is the most intimidating-looking code in the notebook: `GridSearchCV`,
# `Pipeline`, `StratifiedGroupKFold`, nested loops. Experienced programmers find it fiddly too.
#
# **Here is the honest situation.** That code is *plumbing*. It exists to make sure the
# measurement is fair. It contains no biology and no insight. If you read the plain-English
# description below and skip the code entirely, you will lose nothing at all.
#
# ### What the machine is doing, in four sentences
#
# 1. **Hide some variants.** Set aside a fifth of the data and pretend you've never seen it.
# 2. **Learn from the rest.** Fit the model on the other four fifths, trying several
#    strengths of the "don't get carried away" penalty and keeping whichever works best.
# 3. **Test on the hidden fifth.** Score it. That's an honest test, because the model has
#    genuinely never seen those variants.
# 4. **Repeat five times** so every variant gets a turn at being hidden, then average.
#
# That's it. That is the whole of the next three cells.
#
# ### Why it looks so complicated for four simple ideas
#
# Three details have to be enforced, and each adds machinery:
#
# | The detail | The code that enforces it | Why it matters |
# |---|---|---|
# | Rescale features **inside** each split, never before | `Pipeline` | otherwise the hidden fifth leaks into training |
# | Keep variants at the **same protein position** together | `StratifiedGroupKFold` | otherwise near-identical rows sit on both sides |
# | Choose the penalty **using only training data** | `GridSearchCV` (the inner loop) | otherwise the score is flattered |
#
# **Each is one line of code and one sentence of reasoning.** Together they look like a wall.
#
# ### The names, if you're curious
#
# | Name | Pronounce it as |
# |---|---|
# | `LogisticRegression` | the model itself — the thing from Part 2.5 |
# | `StandardScaler` | "put all features on the same scale" |
# | `Pipeline` | "do these steps together, every time, in order" |
# | `StratifiedGroupKFold` | "split into 5 parts, keeping positions together" |
# | `GridSearchCV` | "try each penalty strength and keep the best" |
# | `roc_auc_score` | "compute the score from Part 2.10" |
#
# **Skip ahead to the output if you like.** The numbers are the science; this is the apparatus
# that makes them trustworthy.

# %%
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


# Positive class = AM_direction, so a positive coefficient indicates the AM-direction.
def build_xy(frame: pd.DataFrame, features: list[str]):
    """Delegates to abca4_core.build_xy (single source of truth)."""
    return core.build_xy(frame, features)


def make_pipeline() -> Pipeline:
    """Delegates to abca4_core.make_pipeline (single source of truth)."""
    return core.make_pipeline()


X, y, groups = build_xy(SELECTION_COHORT, PRIMARY_FEATURES)
print(f"Primary modelling cohort : n={len(X)},  AM_direction={int(y.sum())},  "
      f"ESM_direction={int((1 - y).sum())}")
print(f"Features ({len(PRIMARY_FEATURES)})          : {', '.join(PRIMARY_FEATURES)}")
print(f"Unique residue positions : {groups.nunique()}")

mixed = SELECTION_COHORT.groupby("position")["direction"].nunique()
print(f"Positions holding both directions: {int((mixed > 1).sum())} "
      f"({(mixed > 1).mean():.1%}) — these constrain stratified grouping")

# %%
def nested_cv(frame: pd.DataFrame, features: list[str], label: str,
              c_grid: list[float] | None = None) -> dict:
    """Computation delegated to abca4_core.nested_cv; printing kept here."""
    res = core.nested_cv(frame, features, c_grid=c_grid)
    folds = pd.DataFrame({
        "fold": range(1, len(res["aucs"]) + 1),
        "chosen_C": res["chosen_C"],
        "outer_AUC": res["aucs"],
    })
    print(f"\n=== {label} ===")
    print(folds.round(3).to_string(index=False))
    print(f"\n  outer ROC-AUC : {res['mean']:.3f} +/- {res['sd']:.3f}  (mean +/- SD)")
    print(f"  selected C    : {dict(pd.Series(res['chosen_C']).value_counts().sort_index())}")
    return {"aucs": res["aucs"], "C": res["chosen_C"], "folds": folds}


primary_cv = nested_cv(SELECTION_COHORT, PRIMARY_FEATURES, "PRIMARY (5 features, no gnomAD)")
secondary_cv = nested_cv(SELECTION_COHORT, SECONDARY_FEATURES, "SECONDARY (8 features, no gnomAD)")

# %% [markdown]
# ### Final model for coefficient reporting
#
# The nested loop above estimates generalisation. For the coefficients themselves a single model
# is refitted on the whole cohort, with `C` chosen by one grouped CV over that cohort. This is
# reported as a point estimate only — the interval estimates come from the section 8 bootstrap.

# %%
def fit_final(frame: pd.DataFrame, features: list[str], label: str):
    """Computation delegated to abca4_core.fit_final; printing kept here."""
    model, C, coefs = core.fit_final(frame, features)
    coefs = coefs.sort_values(key=abs, ascending=False)
    print(f"\n{label}  (C = {C})")
    print("  standardised coefficients, positive = AM-direction:")
    for f, v in coefs.items():
        print(f"    {f:<22} {v:+.4f}")
    return model, C, coefs


primary_model, primary_C, primary_coefs = fit_final(
    SELECTION_COHORT, PRIMARY_FEATURES, "PRIMARY (5 features)")
secondary_model, secondary_C, secondary_coefs = fit_final(
    SELECTION_COHORT, SECONDARY_FEATURES, "SECONDARY (8 features)")

# %% [markdown]
# ---
#
# ## 🔬 One variant, all the way through
#
# We have a fitted model. Before trusting anything it says in aggregate, let's **watch it work
# on a single variant**, by hand, with the real numbers it just learned.
#
# **Our variant: `I1100T`.** At position 1100, isoleucine (I) has been replaced by threonine (T).
#
# This is a real variant, in our real data, labelled **Pathogenic** in ClinVar.
#
# ### What we're going to do
#
# 1. Look up its five measurements
# 2. Look up the five weights the model learned
# 3. **Multiply each measurement by its weight and add them up** — by hand
# 4. Convert that total into a probability
# 5. **Check whether the model was right**
#
# This is exactly the calculation from Part 2.5, but now with the model's own numbers rather
# than rounded illustrations. No new concepts — just watching the machinery turn over once.

# %%
WALKTHROUGH_VARIANT = "I1100T"

row = SELECTION_COHORT[SELECTION_COHORT["key"] == WALKTHROUGH_VARIANT]
if row.empty:
    print(f"{WALKTHROUGH_VARIANT} is not in the primary cohort — picking another AM-direction example.")
    row = SELECTION_COHORT[SELECTION_COHORT["direction"] == "AM_direction"].head(1)
    WALKTHROUGH_VARIANT = row.iloc[0]["key"]

row = row.iloc[0]
print(f"Variant: {WALKTHROUGH_VARIANT}")
print(f"  ClinVar label      : {row['Significance']}   (from {row['Source']})")
print(f"  AlphaMissense score: {row['am']:.3f}   -> {'PATHOGENIC' if row['am'] >= AM_PATHOGENIC else 'benign'} (cutoff {AM_PATHOGENIC})")
print(f"  ESM1b score        : {row['esm1b']:.3f}  -> {'PATHOGENIC' if row['esm1b'] <= ESM_PATHOGENIC else 'benign'} (cutoff {ESM_PATHOGENIC})")
print(f"  So its TRUE label  : {row['direction']}")

# %%
# Step 1-3: standardise the measurements, multiply by the weights, add up.
scaler = primary_model.named_steps["scale"]
clf = primary_model.named_steps["clf"]

raw_vals = row[PRIMARY_FEATURES].astype(float).to_numpy().reshape(1, -1)
std_vals = scaler.transform(raw_vals)[0]           # same rescaling the model was trained with
weights = clf.coef_[0]
intercept = float(clf.intercept_[0])
contributions = std_vals * weights

table = pd.DataFrame({
    "feature": PRIMARY_FEATURES,
    "raw value": raw_vals[0].round(3),
    "standardised": std_vals.round(3),
    "x  weight": weights.round(3),
    "= contribution": contributions.round(3),
})
print("Step 1-3: multiply each standardised measurement by its weight\n")
print(table.to_string(index=False))
print(f"\n{'':>48} intercept: {intercept:+.3f}")
print(f"{'':>48}     TOTAL: {contributions.sum() + intercept:+.3f}   <- the log-odds")

# %%
# Step 4: convert log-odds to a probability, and step 5: check the answer.
log_odds = float(contributions.sum() + intercept)
probability = 1 / (1 + np.exp(-log_odds))
model_says = "AM_direction" if probability >= 0.5 else "ESM_direction"
correct = (model_says == row["direction"])

print("Step 4: log-odds -> probability\n")
print(f"  probability = 1 / (1 + e^-({log_odds:.3f}))")
print(f"              = {probability:.3f}")
print(f"\n  So the model is {probability:.1%} confident this variant is AM_direction.")

print(f"\n\nStep 5: was it right?\n")
print(f"  model predicted : {model_says}")
print(f"  actual label    : {row['direction']}")
print(f"  verdict         : {'CORRECT' if correct else 'WRONG'}")

biggest = table.loc[table['= contribution'].abs().idxmax()]
dd = table.set_index("feature").loc["DDmut_score"]
if dd["standardised"] < 0 and dd["x  weight"] < 0:
    mechanism = ("Watch the two minus signs cancel: this variant is more destabilising than average\n"
                 "  (a negative standardised DDmut_score), and the model's weight on destabilisation is\n"
                 "  also negative. Negative times negative gives a POSITIVE push - toward the\n"
                 "  AlphaMissense direction. That is the mechanism the pre-registered prediction points\n"
                 "  to, and you have just watched it act on one variant.")
else:
    mechanism = (f"Here DDmut_score does not push the textbook way: standardised value "
                 f"{dd['standardised']:+.3f},\n  weight {dd['x  weight']:+.3f}, so its push is "
                 f"{dd['= contribution']:+.3f}.")
caution = ("one correct prediction proves nothing" if correct
           else "one wrong prediction disproves nothing either")
print(f"""
Which measurement did the work?

  {biggest['feature']} contributed {biggest['= contribution']:+.3f} out of a total of {log_odds:+.3f}.

  {mechanism}

A caution before you over-read this: {caution}. The model gets plenty wrong.
Sections 4.3 and 5.2.5 are what establish whether the pattern is real across all
{len(SELECTION_COHORT)} variants, rather than luck on one example.
""")

# %% [markdown]
# **Notice how close to 50% the model's confidence is.** That is not a sign of a weak model; it
# is a heavily *restrained* one. The single model fitted to the whole cohort picked the strongest
# penalty on offer (the boundary check below shows it), and a strong penalty shrinks every weight
# towards zero, which pulls every probability towards the middle. Putting variants in the right
# *order* — what ROC-AUC measures — barely changes with the penalty; confident-looking
# probabilities do not survive it. That is one more reason every conclusion here rests on the
# bootstrap in section 4.3 rather than on this single fit.

# %% [markdown]
# ### Recap — the model performs

# %%
print(f"""
Nested grouped CV, outer {N_OUTER}-fold / inner {N_INNER}-fold, C grid {C_GRID_EXTENDED}.

  PRIMARY   (5 feat) outer ROC-AUC {np.mean(primary_cv['aucs']):.3f} +/- {np.std(primary_cv['aucs'], ddof=1):.3f}   final C = {primary_C}
  SECONDARY (8 feat) outer ROC-AUC {np.mean(secondary_cv['aucs']):.3f} +/- {np.std(secondary_cv['aucs'], ddof=1):.3f}   final C = {secondary_C}

Coefficients above are point estimates. Sign claims must wait for the section 8 bootstrap
intervals, and interpretation must wait for the DDmut/Consurf sign conventions to be confirmed.
""")

# %% [markdown]
# ### C grid boundary check
#
# Recorded for transparency. On the superseded cohort, both models on the *original* grid
# `[0.1 … 10]` selected C = 0.1, its lower bound, so the optimum lay outside it; the extended grid
# was adopted then and is used throughout. The cell below repeats the comparison on the current
# cohort.
#
# On the current cohort the extended grid's best value is its own lower bound, C = 0.003, while
# the scores barely change across the whole grid (0.812 to 0.824): the data want strong
# shrinkage but are nearly indifferent to how much. On the original grid the best value would be
# 0.3, not its lower bound. The whole-cohort coefficients printed in 4.2 are therefore heavily
# shrunk; the bootstrap in 4.3, which chooses C afresh inside every resample, is what every
# conclusion rests on.

# %%
Xp, yp, gp = build_xy(SELECTION_COHORT, PRIMARY_FEATURES)
cv_check = StratifiedGroupKFold(n_splits=N_OUTER, shuffle=True, random_state=RANDOM_STATE)
grid_check = GridSearchCV(make_pipeline(), {"clf__C": C_GRID_EXTENDED},
                          scoring="roc_auc", cv=cv_check, refit=False)
grid_check.fit(Xp, yp, groups=gp)
res = pd.DataFrame({
    "C": [p["clf__C"] for p in grid_check.cv_results_["params"]],
    "mean_AUC": grid_check.cv_results_["mean_test_score"],
    "sd_AUC": grid_check.cv_results_["std_test_score"],
}).sort_values("C")
print(res.round(4).to_string(index=False))
print(f"\n  best C on the extended grid: {grid_check.best_params_['clf__C']}  "
      f"(AUC {grid_check.best_score_:.4f})")

# %% [markdown]
# ## 4.3 Bootstrapping the coefficients
#
# Section 4.2 gave us five coefficients. This section asks the question that determines whether
# any of them can be reported: **how much would they change if we had collected a slightly
# different set of variants?**
#
# ### The mechanics, concretely
#
# Our 131 variants sit at 110 distinct positions. One thousand times over:
#
# 1. **Draw 110 positions at random, with replacement.** Some positions get picked twice or
#    three times; some not at all. Take every variant at each drawn position.
# 2. **Run the whole modelling procedure** on that resample — including re-choosing `C`.
# 3. **Write down the five coefficients.**
#
# That leaves 1,000 sets of coefficients. Their spread is the answer.
#
# ### Why resample positions rather than variants
#
# Same reason as the cross-validation grouping. Two variants at position 1961 share almost all
# their feature values. Treating them as two independent draws would make the dataset look
# richer than it is, and the resulting intervals would be **too narrow** — the most dangerous
# kind of error, because it makes weak findings look solid.
#
# ### Why `C` is re-chosen every time
#
# Choosing `C` is itself a decision made from the data. If we fixed it once and then
# bootstrapped, the intervals would ignore the uncertainty in that choice. Re-running the
# selection inside each resample folds that uncertainty in, producing wider — and more
# honest — intervals.
#
# ### Reading the four output columns
#
# | Column | What it tells you |
# |---|---|
# | **mean** | average coefficient across the 1,000 fits |
# | **CI_2.5% / CI_97.5%** | the middle 95% — the plausible range |
# | **excludes_0** | ✅ if the whole interval is on one side of zero |
# | **sign_stability** | fraction of the 1,000 fits agreeing on the sign |
#
# > ### 🔑 The decision rule
# >
# > **Interval excludes zero** → the direction of the effect is reliable. We can say which way
# > it points.
# >
# > **Interval includes zero** → we cannot rule out that the true effect is zero, or points
# > the other way. Report it as inconclusive, not as a weak effect.
# >
# > A common error is to see a mean of −0.20 with an interval of [−0.60, +0.04] and describe
# > it as "a small negative effect". It isn't. It is **no demonstrated effect**.
#
# ### A note on runtime
#
# This cell fits roughly 1,000 × 8 × 3 = 24,000 models. It takes minutes rather than seconds.
# That is the price of honest uncertainty estimates, and it is worth paying.

# %%


def bootstrap_coefficients(frame: pd.DataFrame, features: list[str], label: str,
                           n_boot: int = N_BOOT, c_grid=None) -> pd.DataFrame:
    """Computation delegated to abca4_core.bootstrap_coefficients; printing kept here.

    Resamples residue POSITIONS, not rows, and re-selects C inside each resample.
    """
    summary = core.bootstrap_coefficients(frame, features, n_boot=n_boot, c_grid=c_grid)
    print(f"\n=== {label} ===")
    print(f"  successful resamples: {summary.attrs.get('n_success', n_boot):,} / {n_boot:,}")
    print()
    print(summary.round(4).to_string())
    return summary


# The extended grid is used, as fixed on 2026-09-17: the original grid was binding at its lower
# bound, and conditioning the intervals on a truncated grid would understate how much shrinkage
# the data support. The boundary check above repeats the comparison on the current cohort.
primary_boot = bootstrap_coefficients(SELECTION_COHORT, PRIMARY_FEATURES,
                                      "PRIMARY (5 features) — 1,000 position-level resamples",
                                      c_grid=C_GRID_EXTENDED)
secondary_boot = bootstrap_coefficients(SELECTION_COHORT, SECONDARY_FEATURES,
                                        "SECONDARY (8 features) — 1,000 position-level resamples",
                                        c_grid=C_GRID_EXTENDED)

# %% [markdown]
# ### Verdict against the corrected Axis 4 predictions
#
# Conventions verified 2026-09-17: `DDmut_score` negative = destabilising; `Consurf_score`
# negative = more conserved; `MTR_score` high = more tolerant. The expected coefficient signs
# below are the corrected ones — the biological hypotheses are unchanged.

# %%
EXPECTED = {           # corrected expected sign of beta, and the biological claim
    "DDmut_score":      (-1, "destabilisation -> AM-direction"),
    "Consurf_score":    (+1, "conservation -> ESM-direction"),
    "MTR_score":        (+1, "constraint -> ESM-direction"),
    "HH:1.50":          (+1, "burial -> AM-direction"),
    "Envision_deltaPI": (None, "group mis-specified: signed delta, not severity"),
    "d_Hbond":          (-1, "interaction disruption -> AM-direction"),
    # Group 6's representative on the cohort redefined 2026-09-24 (d_Hbond fell at VIF 5.09);
    # scored like d_Hbond, as recorded in analysis_plan.md before the secondary tier was fitted.
    "d_Hydrophobic":    (-1, "interaction disruption -> AM-direction"),
    "IUPRED_score":     (None, "exploratory"),
    "Demask_matrix":    (+1, "DMS-derived constraint -> ESM-direction"),
}
# The primary-tier signs here and the declared ones in the core must be the same predictions.
assert {f: EXPECTED[f][0] for f in core.PREDICTED_SIGN} == core.PREDICTED_SIGN

verdict_rows = []
for f, row in primary_boot.iterrows():
    exp, claim = EXPECTED[f]
    obs = np.sign(row["mean"])
    if exp is None:
        v = "n/a"
    elif not row["excludes_0"]:
        v = "inconclusive (CI spans 0)"
    else:
        v = "CONFIRMED" if obs == exp else "CONTRADICTED"
    verdict_rows.append({"feature": f, "mean_beta": round(row["mean"], 3),
                         "95% CI": f"[{row['CI_2.5%']:.3f}, {row['CI_97.5%']:.3f}]",
                         "sign_stab": round(row["sign_stability"], 3),
                         "expected": {1: "+", -1: "-", None: "?"}[exp],
                         "verdict": v, "claim": claim})
print("PRIMARY MODEL — confirmatory test of Axis 4\n")
print(pd.DataFrame(verdict_rows).to_string(index=False))

print("\n\nSECONDARY MODEL — exploratory, includes the third ESM-side prediction\n")
sec_rows = []
for f, row in secondary_boot.iterrows():
    exp, claim = EXPECTED[f]
    obs = np.sign(row["mean"])
    v = "n/a" if exp is None else ("inconclusive (CI spans 0)" if not row["excludes_0"]
                                   else ("CONFIRMED" if obs == exp else "CONTRADICTED"))
    sec_rows.append({"feature": f, "mean_beta": round(row["mean"], 3),
                     "95% CI": f"[{row['CI_2.5%']:.3f}, {row['CI_97.5%']:.3f}]",
                     "sign_stab": round(row["sign_stability"], 3),
                     "expected": {1: "+", -1: "-", None: "?"}[exp], "verdict": v})
print(pd.DataFrame(sec_rows).to_string(index=False))

# %% [markdown]
# ## 4.4 The gnomAD comparison
#
# Sections 5–8 repeated on both arms. Sections 3–4 are **not** repeated: excluding gnomAD leaves
# only 60 benign variants, on which specificity is not interpretable.
#
# **The feature set is fixed by §6 on the without-gnomAD arm and used unchanged here.** A
# coefficient is defined conditional on the other features in the model, so a differently
# specified model estimates a different quantity — with correlated features, dropping a partner
# can flip a sign on identical data. Holding the specification constant means any difference
# between arms is attributable to the data.
#
# The with-gnomAD arm is larger, so its intervals will be narrower. That is a difference in
# information, not in validity.

# %%
WITH_GNOMAD = PRIMARY.copy()                 # ambiguous band already excluded
WITHOUT_GNOMAD = SELECTION_COHORT.copy()

for nm, s in [("with gnomAD", WITH_GNOMAD), ("without gnomAD", WITHOUT_GNOMAD)]:
    a = int((s["direction"] == "AM_direction").sum())
    e = int((s["direction"] == "ESM_direction").sum())
    print(f"  {nm:<16} n={len(s):<5} AM-dir={a:<4} ESM-dir={e:<4} ratio={e / a:.1f}:1  "
          f"AM-dir positions={s.loc[s['direction'] == 'AM_direction', 'position'].nunique()}")

# %%
gnomad_cv = nested_cv(WITH_GNOMAD, PRIMARY_FEATURES, "PRIMARY features, WITH gnomAD")

# %%
gnomad_boot = bootstrap_coefficients(WITH_GNOMAD, PRIMARY_FEATURES,
                                     "WITH gnomAD — 1,000 position-level resamples",
                                     c_grid=C_GRID_EXTENDED)

# %% [markdown]
# ### Side-by-side comparison and sign-flip check

# %%
compare = pd.DataFrame({
    "beta (no gnomAD)": primary_boot["mean"],
    "CI (no gnomAD)": primary_boot.apply(
        lambda r: f"[{r['CI_2.5%']:.3f}, {r['CI_97.5%']:.3f}]", axis=1),
    "sig (no gnomAD)": primary_boot["excludes_0"],
    "beta (with gnomAD)": gnomad_boot["mean"],
    "CI (with gnomAD)": gnomad_boot.apply(
        lambda r: f"[{r['CI_2.5%']:.3f}, {r['CI_97.5%']:.3f}]", axis=1),
    "sig (with gnomAD)": gnomad_boot["excludes_0"],
})
compare["SIGN FLIP"] = np.sign(compare["beta (no gnomAD)"]) != np.sign(compare["beta (with gnomAD)"])
compare["delta"] = compare["beta (with gnomAD)"] - compare["beta (no gnomAD)"]
print(compare.round(3).to_string())

flips = compare[compare["SIGN FLIP"]]
print(f"\n  coefficients flipping sign between cohorts: {len(flips)}")
if len(flips):
    print("  *** FLAGGED ***")
    print(flips.round(3).to_string())
else:
    print("  No sign flips — the direction of every effect is stable to gnomAD inclusion.")

# %% [markdown]
# ### Recap — gnomAD changes who, not why

# %%
_am_rate = df.groupby("Source")["am_pathogenic"].mean()
print(f"""
Identical 5-feature specification fitted to both arms.

  without gnomAD (primary) : n={len(WITHOUT_GNOMAD)}, outer ROC-AUC {np.mean(primary_cv['aucs']):.3f} +/- {np.std(primary_cv['aucs'], ddof=1):.3f}
  with gnomAD              : n={len(WITH_GNOMAD)}, outer ROC-AUC {np.mean(gnomad_cv['aucs']):.3f} +/- {np.std(gnomad_cv['aucs'], ddof=1):.3f}

  sign flips: {len(flips)}

Axis 2 predicted that gnomAD variants skew towards the ESM-direction because AlphaMissense's
benign supervision is population observation. That prediction concerns cohort *composition*,
already confirmed descriptively in section 3 (AM call rate {_am_rate['gnomAD']:.1%} on gnomAD vs {_am_rate['LOVD']:.1%} on LOVD).
This section tests something different: whether the *feature-direction relationship* itself
changes when those variants are included.
""")

# %% [markdown]
# ---
# # Part 5 — Results
#
# Parts 3 and 4 built and validated the model, printing results as they went. Part 5 does the
# two things that separate an analysis from a finding: it **interrogates the result that
# surprised us**, and it runs the **secondary checks** that test whether the headline holds up.
#
# Part 6 then interprets everything.
#
# > **A note on what counts as a result.** By the rule set in Part 2.12, a finding is
# > **confirmatory** only if it was predicted in advance and tested in the primary
# > specification. Everything in 5.1 below is **exploratory** — it was prompted by seeing an
# > unexpected coefficient. That does not make it worthless, but it does change what it can
# > support.

# %% [markdown]
# ## 5.1 Interrogating the surprising result
#
# `Consurf_score` is the coefficient whose behaviour most needs explaining: inconclusive in both
# models on the primary cohort, but significant and **contradicting** the prediction in the
# with-gnomAD arm. (Burial also changes status between the arms, but in the predicted direction;
# Part 6 discusses it.) Before reporting a reversal, four internal checks, run on the with-gnomAD
# arm where it appears, ask whether it is a real effect or a specification artefact.
#
# Resamples reduced to 500 here (from 1,000) because several model variants are fitted; stated
# explicitly rather than silently.

# %%

# Alternative conservation encodings. ConSurf: negative = more conserved, so an indicator for
# "conserved" should carry the OPPOSITE sign to the continuous score if the effect is real.
for frame in (WITHOUT_GNOMAD, WITH_GNOMAD):
    frame["conserved_binary"] = (frame["Consurf_score"] < 0).astype(float)
    frame["highly_conserved"] = (
        frame["Consurf_score"] <= frame["Consurf_score"].quantile(0.25)).astype(float)

CHECKS = {
    "A. full primary (reference)":      ["DDmut_score", "Consurf_score", "MTR_score", "HH:1.50", "Envision_deltaPI"],
    "B. ConSurf REMOVED":               ["DDmut_score", "MTR_score", "HH:1.50", "Envision_deltaPI"],
    "C. minimal: DDmut + HH + ConSurf": ["DDmut_score", "HH:1.50", "Consurf_score"],
    "D. MTR removed (pre-registered)":  ["DDmut_score", "Consurf_score", "HH:1.50", "Envision_deltaPI"],
}

results = {}
for label, feats in CHECKS.items():
    out = bootstrap_coefficients(WITH_GNOMAD, feats, f"{label}  [with gnomAD]",
                                 n_boot=N_BOOT_ROBUST, c_grid=C_GRID_EXTENDED)
    results[label] = out

# %% [markdown]
# #### Check 1 — are the structural effects propped up by ConSurf?

# %%
ref, drop = results["A. full primary (reference)"], results["B. ConSurf REMOVED"]
shared = [f for f in drop.index]
stab = pd.DataFrame({
    "beta (with ConSurf)": ref.loc[shared, "mean"],
    "beta (ConSurf removed)": drop.loc[shared, "mean"],
    "sig (with)": ref.loc[shared, "excludes_0"],
    "sig (removed)": drop.loc[shared, "excludes_0"],
})
stab["delta"] = stab["beta (ConSurf removed)"] - stab["beta (with ConSurf)"]
stab["sign stable"] = np.sign(stab["beta (with ConSurf)"]) == np.sign(stab["beta (ConSurf removed)"])
print(stab.round(3).to_string())

# %% [markdown]
# #### Check 2 — does ConSurf's coefficient survive in a minimal model?

# %%
minimal = results["C. minimal: DDmut + HH + ConSurf"]
mtr_out = results["D. MTR removed (pre-registered)"]
consurf_across = pd.DataFrame({
    "model": ["A. full primary", "C. minimal (DDmut+HH+ConSurf)", "D. MTR removed"],
    "beta": [ref.loc["Consurf_score", "mean"], minimal.loc["Consurf_score", "mean"],
             mtr_out.loc["Consurf_score", "mean"]],
    "CI_low": [ref.loc["Consurf_score", "CI_2.5%"], minimal.loc["Consurf_score", "CI_2.5%"],
               mtr_out.loc["Consurf_score", "CI_2.5%"]],
    "CI_high": [ref.loc["Consurf_score", "CI_97.5%"], minimal.loc["Consurf_score", "CI_97.5%"],
                mtr_out.loc["Consurf_score", "CI_97.5%"]],
    "excludes_0": [ref.loc["Consurf_score", "excludes_0"], minimal.loc["Consurf_score", "excludes_0"],
                   mtr_out.loc["Consurf_score", "excludes_0"]],
    "sign_stability": [ref.loc["Consurf_score", "sign_stability"],
                       minimal.loc["Consurf_score", "sign_stability"],
                       mtr_out.loc["Consurf_score", "sign_stability"]],
})
print(consurf_across.round(3).to_string(index=False))

# %% [markdown]
# #### Check 3 — alternative encodings of conservation
#
# If "more conserved -> AM-direction" is real it should appear under several encodings. Note the
# expected sign flips: `Consurf_score` negative means conserved, so a *conserved indicator*
# should show a **positive** coefficient for the same underlying claim.

# %%
ENCODINGS = {
    "Consurf_score (continuous, -ve = conserved)": ("Consurf_score", "negative"),
    "conserved_binary (Consurf < 0)":              ("conserved_binary", "positive"),
    "highly_conserved (bottom quartile)":          ("highly_conserved", "positive"),
    "Envision_delta_PSIC (alt. conservation)":     ("Envision_delta_PSIC", "?"),
    "Demask_entropy (alt. conservation)":          ("Demask_entropy", "?"),
}

enc_rows = []
for label, (col, expected_dir) in ENCODINGS.items():
    feats = ["DDmut_score", "HH:1.50", col]
    out = bootstrap_coefficients(WITH_GNOMAD, feats, f"encoding: {label}",
                                 n_boot=N_BOOT_ROBUST, c_grid=C_GRID_EXTENDED)
    r = out.loc[col]
    enc_rows.append({
        "encoding": label,
        "beta": round(r["mean"], 3),
        "95% CI": f"[{r['CI_2.5%']:.3f}, {r['CI_97.5%']:.3f}]",
        "sign_stab": round(r["sign_stability"], 3),
        "excludes_0": r["excludes_0"],
        "expected if 'conserved -> AM-dir'": expected_dir,
        "consistent?": ("n/a" if expected_dir == "?" else
                        ("YES" if (r["mean"] < 0) == (expected_dir == "negative") else "NO")),
    })

print("\n\nCONSERVATION ENCODING SWEEP  (each fitted alongside DDmut_score + HH:1.50)\n")
print(pd.DataFrame(enc_rows).to_string(index=False))

# %% [markdown]
# ## 5.2 Secondary analyses
#
# **These are secondary, not the main deliverable.** The confirmatory result is the section 7–8
# primary model with its bootstrap intervals. Nothing below changes it.

# %% [markdown]
# ### 5.2.1 Ablation — leave-one-feature-out
#
# Each feature is removed in turn and the model refitted with the full nested procedure. The drop
# in outer ROC-AUC measures that feature's unique contribution, i.e. what the remaining features
# cannot recover.

# %%
def ablation(frame: pd.DataFrame, features: list[str], label: str) -> pd.DataFrame:
    base = nested_cv_quiet(frame, features)
    rows = [{"removed": "(none — full model)", "n_features": len(features),
             "AUC": np.mean(base), "SD": np.std(base, ddof=1), "delta_AUC": 0.0}]
    for f in features:
        reduced = [x for x in features if x != f]
        aucs = nested_cv_quiet(frame, reduced)
        rows.append({"removed": f, "n_features": len(reduced),
                     "AUC": np.mean(aucs), "SD": np.std(aucs, ddof=1),
                     "delta_AUC": np.mean(aucs) - np.mean(base)})
    out = pd.DataFrame(rows).sort_values("delta_AUC")
    print(f"\n=== Ablation: {label} ===")
    print(out.round(4).to_string(index=False))
    return out


def nested_cv_quiet(frame: pd.DataFrame, features: list[str]) -> list[float]:
    """Delegates to abca4_core.nested_cv (single source of truth)."""
    return core.nested_cv(frame, features, c_grid=C_GRID_EXTENDED)["aucs"]


abl_primary = ablation(WITHOUT_GNOMAD, PRIMARY_FEATURES, "PRIMARY (5 features, no gnomAD)")

# %% [markdown]
# ### 5.2.2 Forest plot of bootstrapped coefficients

# %%
import matplotlib.pyplot as plt
from IPython.display import display

# No matplotlib.use("Agg") here. Agg is headless: it renders to a file and nothing else, so
# under nbconvert the figures were written to figures/ and never captured into the notebook.
# Every reader of this notebook saw the text saying "forest plot" and no forest plot. The
# default inline backend both displays and saves.

EXPECTED_SIGN = {f: EXPECTED[f][0] for f in EXPECTED}


def forest_plot(summaries: dict[str, pd.DataFrame], fname: str, title: str):
    """Delegates to abca4_core.forest_plot; displays inline and writes the file."""
    fig, path = core.forest_plot(summaries, EXPECTED_SIGN, title, FIGURES / fname)
    display(fig)
    plt.close(fig)
    print(f"  wrote {path}")
    return path


fp1 = forest_plot({"PRIMARY (5 features, no gnomAD)": primary_boot,
                   "PRIMARY features, with gnomAD": gnomad_boot},
                  "forest_primary_gnomad.png",
                  "Bootstrapped coefficients, 1,000 position-level resamples\n"
                  "green = confirms prediction · red = contradicts · grey = CI spans 0 or no prediction")
fp2 = forest_plot({"SECONDARY (8 features, no gnomAD)": secondary_boot},
                  "forest_secondary.png",
                  "Exploratory 8-feature model")

# %% [markdown]
# ### 5.2.3 SHAP
#
# For a linear model with near-independent features, SHAP values reduce analytically to
# `beta_i * (x_i - E[x_i])`. Our features have VIF 1.04–1.22, i.e. close to independent, so SHAP
# importance is expected to be a rescaling of |beta| and to add no information the coefficients do
# not already carry. The check below verifies that equivalence rather than presenting SHAP as
# independent evidence.

# %%
import shap

X_sh, y_sh, _ = build_xy(WITHOUT_GNOMAD, PRIMARY_FEATURES)
scaler = primary_model.named_steps["scale"]
clf = primary_model.named_steps["clf"]
Xs = pd.DataFrame(scaler.transform(X_sh), columns=PRIMARY_FEATURES, index=X_sh.index)

explainer = shap.LinearExplainer(clf, Xs, feature_perturbation="interventional")
sv = explainer.shap_values(Xs)

shap_imp = pd.Series(np.abs(sv).mean(axis=0), index=PRIMARY_FEATURES)
analytic = (pd.Series(clf.coef_[0], index=PRIMARY_FEATURES).abs()
            * Xs.sub(Xs.mean()).abs().mean())

# The equivalence to test is SHAP vs the coefficients of THE SAME fitted model. Comparing against
# the bootstrap means would be a different quantity (a distribution mean, not this model's betas)
# and any rank discrepancy would reflect that mismatch rather than SHAP behaviour.
model_beta = pd.Series(clf.coef_[0], index=PRIMARY_FEATURES)

cmp = pd.DataFrame({
    "mean |SHAP|": shap_imp,
    "analytic |beta| * E|x - mean|": analytic,
    "this model |beta|": model_beta.abs(),
}).sort_values("mean |SHAP|", ascending=False)
cmp["SHAP rank"] = cmp["mean |SHAP|"].rank(ascending=False).astype(int)
cmp["analytic rank"] = cmp["analytic |beta| * E|x - mean|"].rank(ascending=False).astype(int)
cmp["|beta| rank"] = cmp["this model |beta|"].rank(ascending=False).astype(int)
print(cmp.round(4).to_string())

max_diff = float((cmp["mean |SHAP|"] - cmp["analytic |beta| * E|x - mean|"]).abs().max())
rel_diff = float(((cmp["mean |SHAP|"] - cmp["analytic |beta| * E|x - mean|"]).abs()
                  / cmp["mean |SHAP|"]).max())
same_rank = bool((cmp["SHAP rank"] == cmp["analytic rank"]).all())
same_rank_beta = bool((cmp["SHAP rank"] == cmp["|beta| rank"]).all())
print(f"\n  max |SHAP - analytic|            : {max_diff:.2e}  ({rel_diff:.1%} of the SHAP value)")
print(f"  SHAP ranking == analytic ranking : {same_rank}")
print(f"  SHAP ranking == |beta| ranking   : {same_rank_beta}")
_vif5 = vif_series(X_sh)
print("\n  Residual deviation is expected: LinearExplainer's interventional perturbation accounts")
print(f"  for the residual feature correlation (VIF {_vif5.min():.2f}-{_vif5.max():.2f}), which the "
      "independent-feature")
print("  analytic form ignores.")

# Bootstrap means are a different estimand; shown separately rather than ranked against SHAP.
print("\n  For reference, bootstrap mean |beta| (NOT the quantity SHAP explains here):")
print(primary_boot["mean"].abs().sort_values(ascending=False).round(4).to_string())

# %% [markdown]
# ### Recap — secondary analyses

# %%
print(f"""
Ablation, forest plots and SHAP are secondary. None of them alters the section 7-8 result.

  Ablation  : the largest AUC loss on removal identifies the feature carrying unique signal.
  Forest    : {fp1.name}, {fp2.name}
  SHAP      : max deviation from the analytic linear form {max_diff:.1e};
              ranking identical to |beta| = {same_rank}. SHAP is confirmatory here, not
              independent evidence, exactly as anticipated for a linear model with
              near-independent features (VIF {_vif5.min():.2f}-{_vif5.max():.2f}).
""")

# %% [markdown]
# ### 5.2.4 Post-hoc sensitivity: signed versus absolute ΔpI
#
# **This analysis is explicitly post-hoc.** It was prompted by noticing, *after* seeing the
# coefficient, that `Envision_deltaPI` is a signed value and therefore measures the direction
# of a chemical change rather than its magnitude — while the group it belonged to was named
# "physicochemical severity".
#
# Part 2.12 explains why we did not simply substitute the absolute value: the trigger to look
# was the result itself. Instead the primary specification is left alone, the group label is
# corrected, and both versions are reported here.
#
# **The question:** does the effect come from *how large* the chemical change is, or from
# *which way* it goes?
#
# **What to look for:**
#
# - If only the **signed** version is significant → direction is what matters
# - If only the **absolute** version is → magnitude is what matters
# - If **both** are → they carry different information, and their relative sizes say how much
#
# The correlation between the two is printed as well. If it were near 1, the comparison would
# be meaningless — they would be the same measurement.

# %%
SENS = SELECTION_COHORT.copy()
SENS["abs_deltaPI"] = SENS["Envision_deltaPI"].abs()

BASE_FOUR = ["DDmut_score", "Consurf_score", "MTR_score", "HH:1.50"]
signed_boot = bootstrap_coefficients(SENS, BASE_FOUR + ["Envision_deltaPI"],
                                     "PRIMARY as fitted — signed deltaPI (pre-registered)",
                                     n_boot=N_BOOT_ROBUST, c_grid=C_GRID_EXTENDED)
abs_boot = bootstrap_coefficients(SENS, BASE_FOUR + ["abs_deltaPI"],
                                  "POST-HOC — |deltaPI| substituted",
                                  n_boot=N_BOOT_ROBUST, c_grid=C_GRID_EXTENDED)
joint_boot = bootstrap_coefficients(SENS, BASE_FOUR + ["Envision_deltaPI", "abs_deltaPI"],
                                    "POST-HOC — BOTH terms fitted jointly (the identified test)",
                                    n_boot=N_BOOT_ROBUST, c_grid=C_GRID_EXTENDED)

# %%
r = SENS["Envision_deltaPI"].corr(SENS["abs_deltaPI"])
sgn, ab = signed_boot.loc["Envision_deltaPI"], abs_boot.loc["abs_deltaPI"]

print("Head to head — the group 5 feature under both encodings\n")
print(pd.DataFrame({
    "encoding": ["signed Envision_deltaPI (primary)", "|deltaPI| (post-hoc)"],
    "beta": [round(sgn["mean"], 3), round(ab["mean"], 3)],
    "95% CI": [f"[{sgn['CI_2.5%']:.3f}, {sgn['CI_97.5%']:.3f}]",
               f"[{ab['CI_2.5%']:.3f}, {ab['CI_97.5%']:.3f}]"],
    "sign_stab": [round(sgn["sign_stability"], 3), round(ab["sign_stability"], 3)],
    "excludes_0": [sgn["excludes_0"], ab["excludes_0"]],
}).to_string(index=False))

js, ja = joint_boot.loc["Envision_deltaPI"], joint_boot.loc["abs_deltaPI"]
_JOINT_READING = {      # (signed excludes 0, absolute excludes 0) -> the reading that follows
    (True, False): "only the signed term is distinguishable from zero. The association is with\n"
                   "  the DIRECTION of the isoelectric-point shift, not its magnitude.",
    (False, True): "only the absolute term is distinguishable from zero. The association is with\n"
                   "  the MAGNITUDE of the isoelectric-point shift, not its direction.",
    (True, True): "both terms are distinguishable from zero: direction and magnitude each carry\n"
                  "  signal.",
    (False, False): "neither term is distinguishable from zero, so this cohort cannot say whether\n"
                    "  the isoelectric-point shift matters by direction or by magnitude.",
}
print("\nBOTH terms in ONE model - the properly identified comparison\n")
print(pd.DataFrame({
    "term": ["Envision_deltaPI (signed)", "abs_deltaPI (magnitude)"],
    "beta": [round(js["mean"], 3), round(ja["mean"], 3)],
    "95% CI": [f"[{js['CI_2.5%']:.3f}, {js['CI_97.5%']:.3f}]",
               f"[{ja['CI_2.5%']:.3f}, {ja['CI_97.5%']:.3f}]"],
    "excludes_0": [js["excludes_0"], ja["excludes_0"]],
}).to_string(index=False))

print(f"""
  correlation(signed, absolute) : {r:.3f}
  signed deltaPI                : {(SENS['Envision_deltaPI'] > 0).mean():.1%} positive,
                                  range {SENS['Envision_deltaPI'].min():.2f} to {SENS['Envision_deltaPI'].max():.2f}

Interpretation
--------------
Fitted ALONE, the signed encoding's interval {'excludes' if sgn['excludes_0'] else 'spans'} zero and the absolute
encoding's {'excludes' if ab['excludes_0'] else 'spans'} zero. But separate models cannot tell us which carries the
signal - only a model containing both can.

  Fitted jointly: {_JOINT_READING[(bool(js['excludes_0']), bool(ja['excludes_0']))]}

RETRACTED: an earlier version of this analysis argued that the low correlation between the
two encodings established a "substantive scientific distinction". That was wrong.
corr(x, |x|) is near zero BY ALGEBRA for any near-symmetric variable - a symmetric normal
gives about 0.01 - so the low correlation demonstrates nothing at all. The joint model above
replaces that argument.

The pre-registered (signed) specification is retained regardless of how this comparison
falls: fitted alone, the absolute version's coefficient is {ab['mean']:+.3f} against the signed
version's {sgn['mean']:+.3f}.
""")

print("Side-effect to disclose - substituting |deltaPI| perturbs the other coefficients:\n")
cmp_other = pd.DataFrame({
    "beta (signed)": signed_boot.loc[BASE_FOUR, "mean"],
    "beta (absolute)": abs_boot.loc[BASE_FOUR, "mean"],
    "sig (signed)": signed_boot.loc[BASE_FOUR, "excludes_0"],
    "sig (absolute)": abs_boot.loc[BASE_FOUR, "excludes_0"],
}).round(3)
print(cmp_other.to_string())
if cmp_other.loc["Consurf_score", "sig (signed)"] != cmp_other.loc["Consurf_score", "sig (absolute)"]:
    print("\n  Consurf_score changing significance here is another instance of the conservation")
    print("  effect moving with specification - consistent with section 5.1.")

# %% [markdown]
# ### 5.2.5 Permutation null — is the headline score actually better than chance?
#
# Every number so far assumes the modelling procedure is sound. This section tests that
# assumption directly, and it is the strongest single check in the notebook.
#
# ### The reasoning
#
# Feature selection (4.1) ran **once, on the whole cohort**, before cross-validation began.
# It never looked at the outcome, so the leakage is bounded — but it is not *zero*, and
# strictly speaking the headline ROC-AUC is not a perfectly clean out-of-sample estimate.
#
# Rather than argue about how much optimism that introduces, we measure it.
#
# ### The procedure
#
# **Destroy the signal, keep everything else.** Shuffle the outcome labels at random, then run
# the identical pipeline. Repeat 200 times.
#
# If the procedure is sound, a model trained on randomised labels should score about **0.5** —
# chance. Anything systematically above 0.5 in the null would reveal that the machinery itself
# manufactures apparent signal.
#
# **Labels are shuffled by position, not by row**, so the clustering structure is preserved. A
# row-level shuffle would break the very grouping we have been careful to respect elsewhere.
#
# ### How to read the result
#
# | Check | What it means |
# |---|---|
# | Null centres on **0.50** | the procedure is unbiased — no hidden leakage |
# | Null centres above 0.50 | the machinery inflates scores; results untrustworthy |
# | Observed far above null max | the signal is real |
# | Observed inside the null range | the "result" is what chance produces |
#
# The **permutation p-value** is the fraction of shuffled runs reaching the observed score.
# With 200 permutations the smallest attainable value is 1/201 ≈ 0.005.
#
# > **Note:** `C` is fixed at 0.03 here — declared in the analysis plan, and the modal choice on
# > the cohort this was first run on — rather than re-tuned inside every permutation. That keeps 200 × 5 model fits tractable, and it makes
# > the test slightly *conservative* — the null models get a fixed penalty while the observed
# > model had its own tuned.

# %%
from sklearn.metrics import roc_auc_score as _auc


X_perm = SELECTION_COHORT[PRIMARY_FEATURES].apply(pd.to_numeric, errors="coerce")
g_perm = SELECTION_COHORT["position"]
y_perm_true = (SELECTION_COHORT["direction"] == "AM_direction").astype(int)


def fixed_c_auc(y_vec: pd.Series, C: float = PERM_C) -> float:
    """Grouped 5-fold CV AUC at a fixed penalty — same pipeline, no inner tuning."""
    scores = []
    splitter = StratifiedGroupKFold(n_splits=N_OUTER, shuffle=True, random_state=RANDOM_STATE)
    for tr, te in splitter.split(X_perm, y_vec, g_perm):
        pipe = Pipeline([
            ("scale", StandardScaler()),
            ("clf", LogisticRegression(l1_ratio=0, solver="lbfgs", class_weight="balanced",
                                       max_iter=5000, random_state=RANDOM_STATE, C=C)),
        ])
        pipe.fit(X_perm.iloc[tr], y_vec.iloc[tr])
        scores.append(_auc(y_vec.iloc[te], pipe.predict_proba(X_perm.iloc[te])[:, 1]))
    return float(np.mean(scores))


observed_auc = fixed_c_auc(y_perm_true)

# One label per position, then shuffle those - preserving the clustering structure.
position_labels = SELECTION_COHORT.groupby("position")["direction"].first()
perm_rng = np.random.default_rng(RANDOM_STATE)
null_aucs = []
for _ in range(N_PERM):
    shuffled = pd.Series(perm_rng.permutation(position_labels.values), index=position_labels.index)
    y_shuf = (SELECTION_COHORT["position"].map(shuffled) == "AM_direction").astype(int)
    if y_shuf.nunique() < 2:
        continue
    null_aucs.append(fixed_c_auc(y_shuf))

null_aucs = np.array(null_aucs)
n_exceed = int((null_aucs >= observed_auc).sum())
p_value = (n_exceed + 1) / (len(null_aucs) + 1)

print(f"Permutation null — {len(null_aucs)} position-level label shuffles, C fixed at {PERM_C}\n")
print(f"  observed ROC-AUC       : {observed_auc:.3f}")
print(f"  null mean +/- SD       : {null_aucs.mean():.3f} +/- {null_aucs.std(ddof=1):.3f}")
print(f"  null 95th percentile   : {np.percentile(null_aucs, 95):.3f}")
print(f"  null maximum           : {null_aucs.max():.3f}")
print(f"  nulls >= observed      : {n_exceed} of {len(null_aucs)}")
# With n shuffles the smallest attainable p is 1/(n+1). When no shuffle reaches the observed
# value the result sits at that floor, so the p is a bound, not a point estimate.
_floor = 1 / (len(null_aucs) + 1)
print("  permutation p-value    : " + (
    f"< {_floor:.4f}  (floor of {len(null_aucs)} shuffles; none reached the observed value)"
    if n_exceed == 0 else f"{p_value:.4f}"))

z = (observed_auc - null_aucs.mean()) / null_aucs.std(ddof=1)
_centre = ("i.e. chance" if abs(null_aucs.mean() - 0.5) <= 0.02
           else "which is NOT 0.5 - the procedure itself is not neutral")
_verdict = (f"exceeds the largest of {len(null_aucs)} shuffles. Whatever optimism the feature-selection\n"
            "  step introduces by running outside the cross-validation loop, it is far too small to\n"
            "  account for the result." if n_exceed == 0 else
            f"is matched or exceeded by {n_exceed} of {len(null_aucs)} shuffles, so chance cannot be\n"
            "  ruled out at the resolution of this test.")
print(f"""
  The null centres on {null_aucs.mean():.3f}, {_centre}. That is the critical check: a null
  sitting above 0.5 would mean the procedure manufactures signal, and every result in this
  notebook would be suspect.

  The observed value sits {z:.1f} standard deviations above the null mean and {_verdict}
""")

# %% [markdown]
# ## 5.9 Is the result about the variants, or about AlphaMissense?
#
# This is the most serious objection to the headline finding, and until now the notebook could
# only state it. Here we measure it.
#
# **The worry.** The outcome is *which predictor called the variant pathogenic*. AlphaMissense
# is half of that outcome. Our confirmed feature, stability, is derived from protein structure —
# as is burial, the other structural prediction — and AlphaMissense **conditions on** predicted
# structure. So
# "destabilisation favours the AM-direction" might just be describing how AlphaMissense was
# built, not anything about the variants.
#
# **The idea behind the test.** Think about what it takes for a feature to predict the
# *direction* of a disagreement. It has to pull the two predictors **apart**. A feature that
# makes both tools say "pathogenic" equally strongly tells you nothing about which one wins an
# argument — however well it predicts pathogenicity on its own.
#
# So for each feature we ask how much of each tool's score it explains, and take the difference:
#
# ```
#     asymmetry  =  R2(AlphaMissense ~ feature)  -  R2(ESM1b ~ feature)
# ```
#
# `R2` is the share of variation in a score that a feature accounts for, from 0 to 1. A large
# positive asymmetry means the feature tracks AlphaMissense far more closely than ESM1b — which
# is exactly the pattern the circularity worry predicts.
#
# Two design choices matter. Both scores are turned the same way up, so higher always means
# "more likely pathogenic" (ESM1b's scale runs the other way, so it gets negated). And this runs
# on **all** dual-scored variants, not just the discordant ones — otherwise we would be asking
# the question only of the variants selected by the answer.

# %%
circ = core.circularity_asymmetry(df, PRIMARY_FEATURES)
print(f"{circ.attrs['n_variants']:,} dual-scored variants at "
      f"{circ.attrs['n_positions']:,} positions, {N_BOOT:,} position-level resamples\n")
_v = core.verdicts(primary_boot)           # computed from the primary bootstrap, never typed
_show = circ.copy()
_show["main_model"] = [_v.get(i, "") for i in _show.index]
print(_show.round(4).to_string())

# %% [markdown]
# **Read the last two columns together.** Stability, the confirmed feature, has an asymmetry
# interval that excludes zero. So does burial, which the model no longer confirms on this
# cohort; every feature with no asymmetry is unconfirmed. On the larger cohort used before the
# dataset was redefined the match was exact — confirmed exactly when asymmetric. It no longer is,
# but the results are still largely explained by *which features separate the two tools*.
#
# **The bad news.** The structural pair explains AlphaMissense's own scores about 0.099
# [0.068, 0.134] better than ESM1b's. The confirmed result sits precisely where the
# architectural difference between the two tools lives. Two stories fit this equally well:
#
# * *architectural* — structural features trace AlphaMissense's inputs, so we are partly
#   reading its design back out;
# * *biological* — structure really does drive pathogenicity, AlphaMissense picks that up, and
#   ESM1b, which never sees a structure, has a genuine blind spot.
#
# Nothing here separates them, and no experimental ground truth for ABCA4 exists to settle it.
# What has changed is that the worry now has a size and an interval instead of being a hedge.
#
# **The good news, and it is substantial.** Look at `Consurf_score`. Conservation explains
# **35% of both tools' scores** — the strongest single relationship in the whole table — and its
# asymmetry is −0.001, indistinguishable from zero. It is a powerful pathogenicity signal that
# contributes *nothing* to direction.
#
# That is the check this analysis most needed to pass. If the model were quietly predicting
# pathogenicity while claiming to predict disagreement, conservation would dominate it. It does
# not. The response variable is behaving the way Part 1.6 said it would.
#
# `MTR_score` gives a second piece of reassurance: it was proposed as a back door through which
# population-frequency signal — which AlphaMissense was fine-tuned on — might re-enter. It
# explains 0.2% of AlphaMissense and 0.1% of ESM1b. That door is shut.

# %% [markdown]
# ### 📝 Learning checkpoints — Parts 3 to 5
#
# 1. **We discarded roughly 72% of our variants — the ones both tools agreed on. Why is that
#    correct here, when normally throwing away most of your data would be alarming?**
#
# 2. **96.7% of the "Benign" labels come from gnomAD. Explain why that makes the predictor
#    comparison in 3.5 unreliable as a verdict on which tool is better.**
#
# 3. **The feature selection removed 126 of 131 features without ever looking at the outcome.
#    What would have gone wrong if we had instead kept whichever five predicted best?**
#
# 4. **`MTR_score` has a coefficient of +0.05 with a 95% interval of [−0.41, 0.53], and
#    removing it from the model slightly *improves* performance. What should we conclude?**
#
# 5. **When gnomAD variants were added, no coefficient changed sign, but section 3.5 showed
#    gnomAD variants behave very differently from ClinVar ones. Are those two findings
#    contradictory?**
#
# ---
#
# **Answers:**
#
# 1. The question is *what drives disagreement*. Variants the tools agree on carry no
#    information about that, so they are irrelevant rather than discarded evidence.
# 2. AlphaMissense was trained using population observation as its benign signal. Testing it
#    against a benign class defined by population observation partly tests whether it
#    reproduces its own training data.
# 3. Selecting features by predictive performance means using the outcome to make the choice.
#    The resulting model looks better than it is and typically fails to replicate.
# 4. That it contributes nothing. The interval includes zero and the ablation shows no
#    predictive value — report it as a null result rather than a small effect.
# 5. No. They answer different questions. gnomAD changes **which** variants become discordant
#    (composition); it does not change **why** they become discordant (the feature
#    relationship). Both can be true simultaneously.

# %% [markdown]
# ---
# # Part 6 — Discussion and Limitations
#
# ## 6.1 What we found
#
# > **Headline:** the direction of disagreement between AlphaMissense and ESM1b is
# > **predictable from biophysics** — ROC-AUC **0.821 ± 0.075**.
#
# In the terms of Part 2.10, that means: pick one AM-direction and one ESM-direction variant
# at random, and the model ranks them correctly about 82% of the time. Disagreements are
# **systematic**, not noise. That is the project's central claim and it holds.
#
# ### One structural prediction held; the other now falls just short
#
# | We predicted | Result |
# |---|---|
# | Destabilising variants → AM-direction | ✅ **Confirmed** (β = −1.02, interval excludes 0, sign stability 1.000) |
# | Buried positions → AM-direction | ❌ **Not confirmed** — points the predicted way (β = +0.35), but the interval reaches zero |
# | Conserved positions → ESM-direction | ❌ **Not confirmed** — and leans the *opposite* way |
# | Constrained regions → ESM-direction | ❌ **Not confirmed** — interval includes zero |
#
# **The stability prediction held. Burial, which held on the larger cohort used before the
# dataset was redefined, now falls just short. No evolutionary prediction held.**
#
# `DDmut_score` dominates: removing it costs 0.188 of AUC, nearly ten times any other feature.
# Protein destabilisation is the single strongest driver of a variant landing in the
# AlphaMissense direction.
#
# ### Why burial fell short — and why that is not a reversal
#
# Burial's estimate hardly moved (+0.40 before the redefinition, +0.35 now), but its interval
# widened until it touched zero. With 28 independent positions instead of 52, every interval is
# wider: this is exactly the risk Part 2.8 described when we chose to keep all five features.
# In the with-gnomAD arm, which has more data, burial's interval clears zero again — but that
# arm is a robustness check, not the test, so by our own rule burial is *not confirmed*.
# "Not confirmed" is not "shown to be wrong".
#
# ### The unexpected result, and how hard we tried to break it
#
# Conservation came out backwards: **more conserved positions tend toward AM-direction**, when
# we predicted ESM-direction.
#
# Before reporting that, we attacked it (5.1):
#
# - Removed it → the structural results were unaffected, so it isn't propping them up
# - Fitted it in the simplest possible model → the effect **weakened but stayed clear of zero**
# - Re-encoded conservation four different ways, including a measure from a **completely
#   different tool** → the three ConSurf-based encodings agreed in direction, and four of the
#   five excluded zero
#
# It survived everything. But:
#
# - It is **small** — well under half the size of the stability effect
# - It **does not reach significance in our primary arm**
# - Its predictive contribution is essentially **zero** (removing it changes AUC by 0.002)
#
# > **So the honest summary:** a real, reproducible, directionally consistent association that
# > is too small to matter for prediction, and which by our own pre-registered rule counts as
# > **exploratory** rather than confirmatory.
#
# ### gnomAD: changes who, not why
#
# Adding gnomAD variants produced **zero sign flips** and a near-identical AUC. Yet section 3.5
# showed gnomAD variants behave very differently — AlphaMissense calls only 18.8% of them
# pathogenic versus 59.0% of LOVD variants.
#
# Both are true. AlphaMissense's frequency training changes **which** variants end up
# discordant; it does not change **what biophysics distinguishes** the two directions.
#
# ### Four more checks — each written down before it was run
#
# The analysis plan promised two further robustness checks before anything was fitted, and
# for a while neither had actually been run. That is worth admitting plainly, because a plan
# that promises a check and stays quiet about skipping it is worse than one that never
# promised it: a reader cannot tell "not needed" from "not done". When the dataset was
# redefined, two more were added, because keeping five features on a smaller cohort needed
# guarding. All four had their designs written down and saved *before* the results were seen:
#
# * **Moving ESM1b's cutoff.** ESM1b's "pathogenic" line was set on a benchmark covering many
#   genes, and for ABCA4 specifically it sits in an unusual place. So the whole analysis was
#   repeated with the line moved to five different positions.
# * **Swapping one feature.** One of the five features was chosen partly by a close call. So
#   the runner-up was put in its place and everything refitted.
# * **A stronger penalty.** Only small values of `C` allowed (Part 2.7), so no resample can
#   loosen the model's restraint.
# * **A different way of fitting.** Firth's correction, a method designed for small samples
#   that needs no `C` at all.
#
# **Our confirmed finding survived all four checks** — destabilisation still points toward
# AlphaMissense every time, with its interval clear of zero. But the *size* of the stability
# effect moved around noticeably, which is exactly the warning from Part 2.8: with this much
# data we can trust the direction of an effect, not its exact size.
#
# The numbers, and the full output, are in **sections 6.7 to 6.9 of the publication
# edition** of this notebook, and in the "Cohort redefinition" section of `analysis_plan.md`.
# They are not repeated here on purpose: every number written into a sentence is a number that
# can quietly go out of date.

# %% [markdown]
# ## 6.2 What it might mean
#
# Interpretation is where over-claiming happens, so this section is deliberately hedged.
#
# ### The structural result fits the mechanism
#
# AlphaMissense sees 3D structure; ESM1b does not. So it is unsurprising — and reassuring —
# that variants damaging *for structural reasons* land in the AlphaMissense direction. The
# model is detecting something real about how the two tools differ.
#
# ### An extension that started speculative and has now been tested
#
# Part 2.3 established that ESM1b cannot see the binding pocket as a unit — the residues are
# too far apart in sequence — while AlphaMissense can, because it crops by 3D distance.
#
# That predicts AM-direction enrichment wherever function depends on long-range contacts. An
# earlier version of this notebook noted that the ECD1 numbers looked consistent with it, and
# said plainly that we had not tested it. **We have now**, and the results are below. They are
# still exploratory — run after the confirmatory analysis was locked, and deliberately not
# added to the model — but they are measured rather than eyeballed.
#
# Domain boundaries come from UniProt (accession P78363) and the per-residue confidence values
# from AlphaFold, both cached in `external/` with URLs, access dates and checksums recorded.
# The computation is `exploratory_ecd1.py`; it runs here rather than being copied in, so the
# numbers cannot drift away from the code that produced them.

# %%
import exploratory_ecd1 as ecd1
ecd1.report()

# %% [markdown]
# **What that shows, in order.**
#
# **1 and 2 — the concentration is real and large.** 23 of the 28 AM-direction positions sit in
# ECD1: well over half of ECD1's positions against under a tenth everywhere else, and a p-value
# with eight zeros after the decimal point. This is not a subtle trend.
#
# **3 — it is ECD1, not "being extracellular".** ECD2 is the other large lumenal domain, same
# side of the membrane, same general character. It looks far more like the rest of the protein
# than like ECD1. So no explanation that appeals only to topology works.
#
# **4 — the conservation story, with the tautological half marked.** ECD1 is less conserved
# than the rest of ABCA4. ESM1b being relaxed there is close to circular, since ESM1b and
# ConSurf measure overlapping things. The informative part is that **AlphaMissense does not
# relax there**, even though it tracks conservation just as tightly overall. Something outside
# the evolutionary signal is holding its scores up.
#
# **5 and 6 — it is not an AlphaFold artefact, which was the obvious objection.** If AlphaFold
# were simply unsure about ECD1, AlphaMissense's behaviour there would mean little. ECD1 *is*
# modestly less confident — but adding ECD1 on top of pLDDT still gains most of what ECD1
# gains alone, so confidence accounts for only a small part of it.
#
# **Two candidate mechanisms remain, and they are not exclusive.** The long-range-contact
# argument from Part 2.3, and the conservation asymmetry above. Neither is tested against the
# other here.
#
# **What this does not settle** is the same fork as the circularity diagnostic: whether
# AlphaMissense is seeing real structure that a sequence-only model misses, or is reflecting
# its own structural inputs. There is no ABCA4 ground truth to decide it.
#
# ### Why the conservation result might run backwards
#
# We predicted conserved positions would go ESM-direction. We have no confirmed explanation
# for why they don't. Two possibilities, both untested:
#
# 1. **Conserved positions are often also structurally important.** Evolution protects
#    residues that hold the fold together — so conservation may be partly a *proxy* for the
#    structural signal AlphaMissense detects, rather than an independent evolutionary one.
# 2. **ESM1b's windowing may weaken its conservation signal specifically in ABCA4**, because
#    the protein exceeds its context limit by more than double.
#
# Both are speculation. They are stated to be useful, not to be believed.

# %% [markdown]
# ## 6.3 Limitations
#
# Stated plainly, because a paper that lists its own weaknesses is more trustworthy than one
# that doesn't.
#
# **0. The pre-registration cannot be independently verified.** *(Added after external review —
# and the most damaging criticism available against this work.)*
#
# The plan, including the predicted coefficient signs, genuinely was fixed before any model was
# fitted. But version control was initialised **after** the analysis was complete, so the first
# commit contains the plan, the code and already-executed figures together. **No versioned state
# exists in which the plan predates the results.**
#
# This cannot be repaired — backdating commits would be fabrication. A reader who requires a
# verifiable pre-registration is entitled to treat every "confirmatory" result here as
# exploratory.
#
# > **The lesson, stated plainly because it is the useful part:** a pre-registration that isn't
# > timestamped by something outside your own control isn't really a pre-registration. Deposit
# > it (OSF, AsPredicted) or at minimum commit it **before the first model runs.** It costs
# > nothing at the time and is impossible to recover afterwards.
#
# **0b. The headline result is partly circular, and 5.9 measures how much.**
# *(Added after external review; quantified afterwards.)*
#
# `DDmut_score` and `HH:1.50` are both derived from **protein structure**. AlphaMissense
# **conditions on** protein structure — and the spatial-cropping finding in Part 2.2 makes that
# dependence stronger, not weaker.
#
# Section 5.9 puts a number on it. Both structural features — the confirmed one and burial —
# explain AlphaMissense's own scores significantly better than ESM1b's; the structural pair by
# 0.099 [0.068, 0.134] in R2. The confirmed result sits exactly where the architectural
# difference between the tools lives.
#
# This analysis still cannot distinguish *"AlphaMissense responds to structural damage"* from
# *"structure-derived features recover AlphaMissense's internal representation"*. Separating
# them would need features not derived from the same predicted structure — experimentally
# measured stability, for instance.
#
# Two findings limit the damage, and both come from the same diagnostic. Conservation explains
# 35% of **both** tools' variance while contributing nothing directional, so the model is not
# measuring pathogenicity in disguise. And `MTR_score` carries no detectable population signal
# from either tool, closing the second route review proposed.
#
# **0c. The sign-convention corrections were asymmetric.** *(Added after external review.)*
#
# On the cohort this was first run on, correcting the conventions (Part 2.5) changed three
# verdicts, and **two of the three favoured us**. On the current cohort it changes one, and it
# favours us:
#
# | Feature | Under the original signs | After correction |
# |---|---|---|
# | `DDmut_score` | contradicted | ✅ **confirmed** |
# | `MTR_score` | inconclusive | inconclusive |
# | `Consurf_score` | inconclusive (estimate appeared to match) | inconclusive (estimate opposes) |
#
# The correction was made on documentary grounds, and the outcome played no part in it. But an
# earlier version of this notebook highlighted the ConSurf correction — the one that *hurt* —
# as evidence of rigour, without mentioning that the others **converted a contradicted
# headline into a confirmed one**. The reader should be told which way it moved the result.
#
# **1. The sample is small.** 40 variants in the minority class, at only 28 independent
# positions — fewer than the rule of ten per feature allows for our five features (Part 2.8).
# Keeping five anyway widens every interval: the stability effect's runs from −2.20 to −0.08,
# and burial's now reaches zero. We are confident of the *direction* of the stability effect,
# much less so of its *magnitude*.
#
# **2. There is no ground truth.** No laboratory has measured the effect of thousands of ABCA4
# variants, so when the tools disagree we cannot say who is right. We study the disagreement's
# structure, not its resolution.
#
# **3. The labels shape the cohort, and the benign ones are frequency-derived.** Since the
# dataset was redefined, only labelled variants are analysed (VUS are removed), so the labels
# decide who is in the cohort — though they still play no part in defining our outcome. And
# 96.7% of the benign labels come from gnomAD, so the descriptive comparison in 3.5 cannot
# settle which tool is better.
#
# **4. One protein.** Everything here is ABCA4. Whether the same features predict disagreement
# in other genes is unknown, and ABCA4 is unusual: very long, highly structured, and with an
# unusually well-characterised disease association.
#
# **5. `Envision_deltaPI` was originally mis-labelled** — now resolved, but worth understanding.
# It measures the *direction* of a charge change, not its *severity*, despite sitting in a
# group we had named "physicochemical severity". We found this after seeing the coefficient, so
# correcting the measurement would have been improper (Part 2.12). Instead we corrected the
# label and ran the absolute version as a declared post-hoc sensitivity (5.2.4). On the current
# cohort neither version is distinguishable from zero. **The remaining limitation is that the group's pre-registered predicted sign was
# justified by "severity", so it cannot be scored as confirmed — the analysis marks it `n/a`.**
#
# **6. Feature provenance is unconfirmed.** The tools that generated the 137 biophysical
# columns are inferred from column names, not documented. This doesn't affect the analysis,
# but it does mean we cannot yet cite those tools in a methods section.
#
# **7. ESM1b has no proteome-wide baseline here.** It calls 61.3% of possible ABCA4
# substitutions pathogenic, which seems high — but we have nothing to compare it against.
# AlphaMissense's own figures (43.0% on ABCA4 versus 32% genome-wide) suggest ABCA4 really is
# constrained, so the elevation is not purely an artefact — but we cannot separate genuine
# constraint from the windowing effect without that baseline.

# %% [markdown]
# ## 6.4 What would settle the open questions
#
# Ordered by how much they'd add relative to effort.
#
# | # | What | Would settle |
# |---|---|---|
# | 1 | **ESM1b's genome-wide pathogenic-call rate** | Whether 61.3% on ABCA4 is unusual. One number. |
# | 2 | **Confirm the feature-generation pipeline** | Whether the tool citations are correct. One conversation. |
# | 3 | **Repeat on other ABC transporters** (ABCA1, ABCA7) | Whether this generalises beyond ABCA4, controlling for length and family |
# | 4 | **A deep mutational scan of ABCA4** | Everything — it would provide the ground truth that does not currently exist |
# | 5 | **Test the long-range-contact hypothesis directly** | Whether the 3D-versus-sequence cropping asymmetry really drives AM-direction |
#
# Item 4 is the one that would transform this from an analysis of two predictors into an
# analysis of the protein. It is also, by a wide margin, the most expensive.

# %% [markdown]
# ### 📝 Learning checkpoints — Part 6
#
# 1. **The conservation result survived every robustness check we threw at it, yet we still
#    call it exploratory rather than confirmatory. Justify that.**
#
# 2. **We report ROC-AUC 0.821 as the headline. Explain to someone with no statistics
#    background what that number means, without using the words "area" or "curve".**
#
# 3. **Limitation 5 says the `deltaPI` result is "real but the label on it was wrong". What
#    exactly was wrong, and why didn't we simply fix the feature?**
#
# ---
#
# **Answers:**
#
# 1. Because it does not reach significance in the pre-registered primary specification.
#    Robustness under probing shows an effect is not an artefact; it does not move a result
#    across a pre-registration boundary that was set in advance.
# 2. Pick one variant of each type at random. The model gives the AM-direction one a higher
#    score about 82 times out of 100.
# 3. The feature measures the direction of a charge change (more basic / less basic), not how
#    large the change is. The group was named "severity", which implies magnitude. We didn't
#    swap in the absolute value because we only noticed after seeing the coefficient — so the
#    change would have been triggered by the result.

# %% [markdown]
# ---
# # Part 7 — Consolidated review
#
# ## 7.1 Glossary
#
# Every term defined in this notebook, in one place.
#
# ### Biology
#
# | Term | Meaning |
# |---|---|
# | **ABCA4** | A pump protein in photoreceptors that clears a toxic by-product of vision |
# | **Amino acid** | One of 20 chemical building blocks; proteins are chains of them |
# | **Benign** | A variant that does not cause disease |
# | **Conservation** | How unchanged a position has stayed across species over evolution |
# | **Domain** | A region of a protein that folds independently and does a specific job |
# | **Hypomorphic** | A variant that partially reduces function rather than abolishing it — often common in the population yet still disease-causing |
# | **Missense variant** | A DNA change that swaps one amino acid for another |
# | **Pathogenic** | A variant that causes disease |
# | **Stargardt disease** | Inherited childhood-onset blindness caused by ABCA4 failure |
# | **Transmembrane helix** | A protein stretch passing through a membrane; mostly water-repelling |
# | **VUS** | Variant of Uncertain Significance — nobody knows if it causes disease |
# | **ΔΔG** | Change in folding stability caused by a substitution, in kcal/mol |
#
# ### The two predictors
#
# | Term | Meaning |
# |---|---|
# | **AlphaMissense** | Predictor built on AlphaFold; uses 3D structure and population frequency |
# | **ESM1b** | Protein language model; uses sequence patterns learned from 250M proteins |
# | **AM-direction** | AlphaMissense says pathogenic, ESM1b says benign |
# | **ESM-direction** | ESM1b says pathogenic, AlphaMissense says benign |
# | **LLR** | Log-likelihood ratio — ESM1b's score; negative means the swap looks wrong |
# | **Discordant** | The two tools disagree about this variant |
#
# ### Statistics
#
# | Term | Meaning |
# |---|---|
# | **Bootstrap** | Repeatedly resampling your data to estimate how uncertain a result is |
# | **Class imbalance** | One outcome group much larger than the other |
# | **Coefficient (β)** | The weight a model assigns a feature; its sign gives the direction |
# | **Confidence interval** | The plausible range for a quantity; if it excludes zero, the direction is reliable |
# | **Confirmatory** | Predicted in advance, then tested |
# | **Cross-validation** | Repeatedly training on part of the data and testing on the rest |
# | **EPV** | Events per variable — roughly 10 minority-class examples needed per feature |
# | **Exploratory** | Noticed after looking at the data; a hypothesis, not a conclusion |
# | **Leakage** | Information about the test data reaching the model during training |
# | **Log-odds** | log(p / (1−p)); the scale logistic regression works on |
# | **MCC** | A single accuracy-like score that stays honest under class imbalance |
# | **Multicollinearity** | Features carrying the same information, making coefficients unstable |
# | **Overfitting** | Memorising the training data instead of learning the pattern |
# | **Regularisation (L2)** | Penalising large coefficients to prevent overfitting |
# | **ROC-AUC** | Probability the model ranks a random positive above a random negative |
# | **Standardisation** | Rescaling features to mean 0, spread 1, so they are comparable |
# | **VIF** | Variance Inflation Factor — how redundant a feature is, given the others |
#
# ## 7.2 Common misunderstandings
#
# **"The model predicts whether a variant is pathogenic."** It does not. It predicts *which
# tool calls it pathogenic*, given that they disagree.
#
# **"A confirmed coefficient means we know the true effect size."** No. The interval for
# `DDmut_score` spans −2.20 to −0.08 — a more-than-twentyfold range. We are confident of the
# direction, not the magnitude.
#
# **"The conservation result contradicts the prediction, so the prediction was wrong."**
# Careful. It is not confirmed in the primary analysis, and its exploratory reversal is small.
# "Not confirmed" and "confirmed to be the opposite" are different claims.
#
# **"A bigger coefficient means a more important feature."** Only because we standardised
# first. On raw, differently-scaled features, coefficient size means nothing.
#
# **"Zero sign flips when adding gnomAD means gnomAD doesn't matter."** It means gnomAD
# doesn't change the *feature relationships*. It demonstrably changes *which variants become
# discordant*.
#
# ## 7.3 Integrative questions
#
# These span multiple parts. If you can answer them, you have understood the notebook.
#
# 1. **Trace the full chain** from "ESM1b has a 1,022-amino-acid window" to "we expect
#    AM-direction enrichment at the binding pocket". How many separate facts does the argument
#    depend on?
#
# 2. **Design the sabotage.** If you wanted this analysis to produce an impressive but false
#    result, which single decision would you change, and which safeguard would stop you?
#
# 3. **A reviewer says: "your minority class is only 40 variants — this is underpowered and
#    should not be published."** Write a two-sentence response that neither dismisses the
#    criticism nor abandons the result.
#
# 4. **Why is it methodologically important that the feature-selection procedure never sees
#    the outcome variable, given that we later fit a model that obviously does see it?**
#
# 5. **Suppose the gnomAD comparison had shown `DDmut_score` flipping from −1.02 to +0.40.**
#    What would that have implied, and how would it have changed the conclusions?

# %% [markdown]
# ---
# ## End of notebook
#
# **What was established:** the direction of AlphaMissense/ESM1b disagreement in ABCA4 is
# predictable from biophysical properties (ROC-AUC 0.821 ± 0.075), driven primarily by protein
# destabilisation. Burial points the same way but, on the redefined cohort, falls short of
# confirmation.
#
# **What remains open:** why conservation behaves opposite to prediction, whether this
# generalises beyond ABCA4, and — underneath everything — which tool is actually right, which
# no amount of modelling can answer without experimental data that does not yet exist.
#
# **Reproducing this:** run every cell top to bottom. The reproducibility record in Part 3.1
# prints the package versions and input file checksums; if those match, your numbers will match
# the ones discussed in Parts 5 and 6.

# %% [markdown]
# ---
# ## Reproducibility fingerprint
#
# The headline numbers in machine-readable form. `test_equivalence.py --notebooks` compares this
# against the locked reference and against every other edition, and exits non-zero on disagreement.

# %%
import json as _json

_fingerprint = {
    "counts": {
        "annotated": len(feat_raw),
        "dual_scored": n_dual,
        "after_source_exclusion": n_src,
        "analysis_cohort": n_incl,
        "discordant": len(disc),
        "ambiguous_band": int(disc["am_ambiguous"].sum()),
        "with_gnomad": len(PRIMARY),
        "primary": len(SELECTION_COHORT),
        "primary_am_direction": int((SELECTION_COHORT["direction"] == "AM_direction").sum()),
        "primary_esm_direction": int((SELECTION_COHORT["direction"] == "ESM_direction").sum()),
        "primary_positions": int(SELECTION_COHORT["position"].nunique()),
        "primary_am_positions": int(
            SELECTION_COHORT.loc[SELECTION_COHORT["direction"] == "AM_direction",
                                 "position"].nunique()),
    },
    "features_primary": list(PRIMARY_FEATURES),
    "features_secondary": list(SECONDARY_FEATURES),
    "n_eligible": int(X_all.shape[1]),
    "n_after_vif": int(X_vif.shape[1]),
    "primary_auc_mean": round(float(np.mean(primary_cv["aucs"])), 6),
    "primary_auc_sd": round(float(np.std(primary_cv["aucs"], ddof=1)), 6),
    "final_C": primary_C,
    "final_coefficients": {k: round(float(v), 6) for k, v in primary_coefs.items()},
    "bootstrap_mean": {k: round(float(v), 6) for k, v in primary_boot["mean"].items()},
    "bootstrap_excludes_0": {k: bool(v) for k, v in primary_boot["excludes_0"].items()},
    "permutation_observed": round(float(observed_auc), 6),
    "permutation_null_mean": round(float(null_aucs.mean()), 6),
    "permutation_p": round(float(p_value), 6),
    "circularity_asymmetry": {k: round(float(v), 6) for k, v in circ["asymmetry"].items()},
    "circularity_excludes_0": {k: bool(v) for k, v in circ["excludes_0"].items()},
}
print("FINGERPRINT_JSON:")
print(_json.dumps(_fingerprint, indent=2, sort_keys=True))
