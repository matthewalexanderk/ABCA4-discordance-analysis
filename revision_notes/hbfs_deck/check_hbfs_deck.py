"""Checks the deck, and stops if it finds any problem.

1. The deck in deliverables/ is the one BUILD_MANIFEST.json records. Where the presenter's base deck is present (it is
   not in git), the slides the analysis does not touch must be identical to it, slide and notes (canonical XML), with
   the same layouts. Without the base deck that comparison is skipped and the last line says the check was partial.
2. No editing marks, forbidden phrases or writing-tool names on the changed slides or in their notes, apart from the
   reviewed passages in REVIEWED.
3. Every number on a changed slide, in its text or notes, sits inside a labelled claim or a reviewed exception. A
   claim is the exact phrase the slide should contain, with its numbers written from one named fact (deck_facts.py
   reads each from one row and column of a report table or one line of the notebook's saved output), so a number in
   the wrong place, with the wrong sign or with the wrong rounding is not found. An exception is a phrase holding a
   number that is not a result (a published cutoff, a cited figure, a step number), with its reason.
Run:  python revision_notes/hbfs_deck/check_hbfs_deck.py
"""
import hashlib
import json
import re
import sys
from pathlib import Path

from lxml import etree
from pptx import Presentation

from deck_facts import facts

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MANIFEST = json.loads((HERE / "BUILD_MANIFEST.json").read_text())
BASE = ROOT / MANIFEST["base"]
OUT = ROOT / "revision_planning_2026-10-05/implementation_2026-10-07/deliverables/ABCA4_AMvsESM_Matthew_revised_hbfs.pptx"
CHANGED = set(MANIFEST["changed_slides"])
problems = []

# 1. the deck, and the slides the analysis does not touch
assert hashlib.sha256(OUT.read_bytes()).hexdigest() == MANIFEST["output_sha256"], "deck differs from BUILD_MANIFEST.json"
b = Presentation(str(OUT))
assert len(b.slides) == 24


def canon(el):
    parser = etree.XMLParser(remove_blank_text=True)
    return etree.tostring(etree.fromstring(etree.tostring(el), parser), method="c14n")


if BASE.exists():
    assert hashlib.sha256(BASE.read_bytes()).hexdigest() == MANIFEST["base_sha256"], "base deck differs from BUILD_MANIFEST.json"
    a = Presentation(str(BASE))
    for n in sorted(set(range(1, 25)) - CHANGED):
        sa, sb = a.slides[n - 1], b.slides[n - 1]
        same_notes = canon(sa.notes_slide._element) == canon(sb.notes_slide._element) if sa.has_notes_slide else not sb.has_notes_slide
        if canon(sa._element) != canon(sb._element) or not same_notes:
            problems.append(f"slide {n} is not identical to the base deck")
    if [s.slide_layout.name for s in a.slides] != [s.slide_layout.name for s in b.slides]:
        problems.append("slide layouts differ from the base deck")
    print(f"unaffected slides identical to the base deck (slide + notes): {24 - len(CHANGED)} checked")
else:
    print(f"SKIPPED the comparison with the base deck: {MANIFEST['base']} is not in this checkout")
PRESERVATION = "design preservation checked" if BASE.exists() else (
    "PARTIAL: design preservation NOT checked (the unchanged slides were not compared with the base deck, which is "
    "not in this checkout)")


def texts(sl):
    # table rows are joined with " | " so a claim can name its row; line breaks and the typographic minus are
    # normalised so a claim can be written as plain text
    out = []
    for sh in sl.shapes:
        if sh.has_text_frame:
            out.append(sh.text_frame.text)
        if sh.has_table:
            out.extend(" | ".join(c.text_frame.text for c in r.cells) for r in sh.table.rows)
    raw = {"slide": "\n".join(out), "notes": sl.notes_slide.notes_text_frame.text if sl.has_notes_slide else ""}
    return {k: re.sub(r"\s+", " ", v.replace("−", "-").replace(" ", " ")) for k, v in raw.items()}


TEXT = {n: texts(b.slides[n - 1]) for n in sorted(CHANGED)}

# 2. forbidden phrases (any case) and editing marks (capitals, as the presenter writes them)
FORBIDDEN = re.compile(r"ground truth|confirmatory|pre-?registered|cannot overfit|reference model|five.feature|"
                       r"earlier (?:analysis|version)|previous (?:analysis|version)|checkpoint|supervisor|"
                       r"advised|not reproduced|brier|calibrat", re.I)
# Names of three writing tools must not appear either. The repository keeps tool names out of its tracked files, so
# they are listed here by the SHA-256 of the lower-case word; any word of the text whose hash is listed is a problem.
TOOL_NAME_SHA256 = {"c857d09db23e6822e3600bc06ad8d58f92ed62bc8efd81c753f77048662cb97d",
                    "57de4cf40144bdf7d00010f2f5557a7d642c2b9705309bfade167dd313e2ca93",
                    "60965168ce762e949600281ba6d01fee136e5b6e8257b1f216f9025ed324474c"}
MARKS = re.compile(r"\b(?:TALK|INTERPRET|TODO|OLD|UPDATED)\b|ABLATION\?")
# Reviewed passages: (slide, where, text that contains the match). Each is about ClinGen's or the tools' own
# calibration in the literature, not about the disagreement model, whose outputs the deck never calls calibrated.
REVIEWED = [
    (4, "slide", "With a calibrated threshold they can carry"),
    (4, "notes", "whether its threshold is calibrated"),
    (7, "slide", "ClinGen has calibrated both (Bergquist 2025)"),
    (7, "notes", "ClinGen has also calibrated both tools"),
    (17, "notes", "trained on population data and calibrated on ClinVar"),
]
used = set()
for n, parts in TEXT.items():
    for where, text in parts.items():
        for m in list(FORBIDDEN.finditer(text)) + list(MARKS.finditer(text)):
            context = text[max(0, m.start() - 60):m.end() + 60]
            hit = [r for r in REVIEWED if r[:2] == (n, where) and r[2] in context]
            if hit:
                used.update(hit)
            else:
                problems.append(f"slide {n} {where}: '{m.group()}' in …{context}…")
        for w in set(re.findall(r"[a-z]+", text.lower())):
            if hashlib.sha256(w.encode()).hexdigest() in TOOL_NAME_SHA256:
                problems.append(f"slide {n} {where}: the name of a writing tool, '{w}'")
problems += [f"reviewed passage no longer on slide {r[0]} {r[1]}: {r[2]}" for r in REVIEWED if r not in used]

words = sum(len(s.notes_slide.notes_text_frame.text.split()) for s in b.slides if s.has_notes_slide)
print(f"notes: {words} words = {words / 130:.1f} minutes at 130 words a minute (limit 15)")
if words != MANIFEST["notes_words"] or words > 1950:
    problems.append(f"notes have {words} words; BUILD_MANIFEST.json says {MANIFEST['notes_words']}, limit 1,950")

# 3. numbers
F = facts()
COUNT = ["no", "One", "Two", "Three", "Four", "Five"]


def neg(v):
    # a decrease the slide states in words ("lowers ... by 0.07", "minus 0.16"): the fact must be negative
    assert v < 0, v
    return -v


def src_row(src, label):
    cells = []
    for kind in ("benign", "pathogenic", "VUS"):
        pct = F[f"{src} % of {kind}"]
        cells.append(f"{F[f'{src} {kind}']:,} ({'100' if pct == 100 else f'{pct:.1f}'}%)")
    return f"{label} | " + " | ".join(cells) + f" | {F[f'{src} total']:,}"


sizes = ", ".join(map(str, F["sizes"][:-1])) + f" or {F['sizes'][-1]}"
C = ", ".join(f"{c:g}" for c in F["C values"][:-1]) + f" or {F['C values'][-1]:g}"
choices = "; ".join(f"{k} {p.replace('_', ' ')} C = {c:g}" for k, (p, c) in enumerate(F["fold choices"], 1))
# every fold above chance, and every other removal raising the mean, are stated in words on slides 18 and 21
assert F["fold ROC-AUC min"] > 0.5 and F["other removals delta min"] > 0
assert F["ECD1 removed range low"] < 0 < F["ECD1 removed range high"]

CLAIMS = {
    4: [f"In our data, {F['VUS discordant']} of the {F['VUS']} ClinVar VUS ({F['VUS discordant share']:.1%})",
        f"In my data, {F['VUS discordant']} of the {F['VUS']} ClinVar VUS, {F['VUS discordant share']:.0%},"],
    5: [f"{F['gnomAD % of benign']:.1f}% of the benign labels come from gnomAD",
        src_row("gnomAD", "gnomAD"), src_row("ClinVar", "ClinVar"), src_row("LOVD", "LOVD"),
        src_row("Cornelis et al., 2022", "Cornelis et al., 2022"),
        f"Non-COSMIC total | {F['benign labels']:,} (100%) | {F['pathogenic labels, non-COSMIC']:,} (100%) | "
        f"{F['VUS removed']:,} (100%) | {F['after COSMIC']:,}",
        f"The {F['benign labels']:,} benign labels come from " + ", ".join(
            f"{lab} {F[f'{s} benign']:,} ({F[f'{s} % of benign']:.1f}%)" for s, lab in
            (("gnomAD", "gnomAD"), ("ClinVar", "ClinVar"), ("LOVD", "LOVD"), ("Cornelis et al., 2022", "Cornelis et al., 2022"))),
        f"{F['annotated']:,} → {-F['COSMIC removed']} COSMIC → {F['after COSMIC']:,} → {-F['VUS removed']} VUS → "
        f"{F['labelled']:,} labelled",
        f"That left {F['labelled']:,} labelled variants"],
    6: [f"On our {F['labelled']:,} labelled variants: ESM1b calls {F['ESM1b share pathogenic']:.0%} pathogenic; "
        f"AlphaMissense calls {F['AM share pathogenic']:.0%}.",
        f"released AlphaMissense classes for all {F['annotated']:,} variants",
        f"ESM1b classifies {F['ESM1b share pathogenic']:.0%} of the variants pathogenic, while AlphaMissense classifies "
        f"{F['AM share pathogenic']:.0%} pathogenic"],
    11: [f"{F['annotated']:,} ABCA4 missense variants", f"{-F['COSMIC removed']} COSMIC",
         f"{-F['VUS removed']} VUS {F['labelled']:,} labelled variants left",
         f"{F['one call']} get exactly one pathogenic call",
         f"{-F['gnomAD removed']} gnomAD → {F['cohort']} variants at {F['positions']} positions",
         f"1 = AlphaMissense-only: {F['AM-only']} variants at {F['AM-only positions']} positions",
         f"0 = ESM1b-only: {F['ESM1b-only']} variants",
         f"I removed {F['COSMIC removed']} COSMIC variants and {F['VUS removed']} VUS",
         f"I removed the {F['gnomAD removed']} from gnomAD",
         f"That leaves {F['cohort']} variants at {F['positions']} positions"],
    12: [f"Features come from all {F['candidates']} candidates", f"sets of {sizes} features", f"(seed {F['seed']})",
         f"|r| < {F['correlation']:.2f} with every feature kept", f"highest VIF is above {F['vif_ceiling']:.0f}",
         f"I start with {F['candidates']} candidate features: the {F['candidates'] - 1} numeric columns plus ECD1 membership",
         f"up to {F['max masks']} in all"],
    13: [f"C is {C}: a smaller C", f"with C of {C}.", f"fitted on all {F['cohort']} variants", f"(seed {F['seed']})"],
    17: [f"{F['labelled variants']:,} labelled variants, {F['labelled pathogenic']} pathogenic "
         f"({F['labelled pathogenic share']:.0%})",
         f"{F['gnomAD % of benign']:.0f}% of the benign labels come from gnomAD",
         f"AlphaMissense | {F['AlphaMissense ROC-AUC']:.3f} | {F['AlphaMissense AP']:.3f}",
         f"ESM1b, negated | {F['ESM1b ROC-AUC']:.3f} | {F['ESM1b AP']:.3f}",
         f"Chance | 0.500 | {F['labelled pathogenic share']:.3f}",
         f"AlphaMissense has a ROC-AUC of {F['AlphaMissense ROC-AUC']:.3f} and an average precision of "
         f"{F['AlphaMissense AP']:.3f}. ESM1b has {F['ESM1b ROC-AUC']:.3f} and {F['ESM1b AP']:.3f}. "
         f"A random score would give 0.5 and {F['labelled pathogenic share']:.3f}"],
    18: [f"held-out ROC-AUC of {F['joint ROC-AUC mean']:.2f}, above 0.5 in every fold but spread from "
         f"{F['fold ROC-AUC min']:.2f} to {F['fold ROC-AUC max']:.2f}",
         f"{F['joint ROC-AUC mean']:.3f} ROC-AUC ± {F['joint ROC-AUC SD']:.3f} over 5 position-grouped folds",
         f"Average precision {F['joint AP']:.0%} (prevalence {F['joint prevalence']:.0%})",
         f"MCC {F['joint MCC']:.2f} · Balanced accuracy {F['joint balanced accuracy']:.1%}",
         f"F1 {F['joint F1']:.2f} · Precision {F['joint precision']:.1%}",
         f"Sensitivity {F['joint sensitivity']:.1%} · Specificity {F['joint specificity']:.1%}",
         f"{F['AM-only']} AlphaMissense-only variants at {F['AM-only positions']} positions",
         *[f"{label} | {F[f'{p} ROC-AUC mean']:.3f} ± {F[f'{p} ROC-AUC SD']:.3f} | {F[f'{p} AP']:.3f}" for p, label in
           (("joint", "Joint selection (primary)"), ("L1", "L1 only"), ("L2", "L2 only"),
            ("elastic_net", "Elastic net only"), ("unpenalised", "Unpenalised only"))],
         f"The held-out ROC-AUC is {F['joint ROC-AUC mean']:.3f}. The folds run from {F['fold ROC-AUC min']:.2f} to "
         f"{F['fold ROC-AUC max']:.2f}, so every fold is above 0.5",
         f"with only {F['AM-only']} AlphaMissense-only variants",
         f"The four penalties give {F['penalty ROC-AUC min']:.2f} to {F['penalty ROC-AUC max']:.2f}"],
    19: [f"{F['distinct features']} different features in five folds",
         f"Folds 1 to {len(F['fold choices'])} chose: {choices}.",
         f"Mean Jaccard similarity between two folds' sets: {F['mean Jaccard']:.2f}",
         *[re.compile(re.escape(feat) + r" \|[^|]*(?:\|[^|]*){5}\| " + f"{F[f'{feat} kept']} / {F[f'{feat} active']} \\|")
           for feat in ("ECD1_membership", "d_Amide-Ring", "Aro", "d_Covalent", "HP:7.00")],
         f"{F['distinct features'] - 5} more features, one fold each",
         f"{F['distinct features']} different inputs in five folds, with a mean Jaccard similarity of {F['mean Jaccard']:.2f}"],
    21: [f"Only removing ECD1 lowers the mean ROC-AUC (by {neg(F['ECD1 removed delta']):.2f})",
         f"Only removing ECD1 lowers the mean ROC-AUC: {F['ECD1 removed delta']:.3f} ({F['ECD1 removed ROC-AUC']:.3f} "
         f"against {F['joint ROC-AUC mean']:.3f}). {COUNT[F['ECD1 removed folds higher']]} of the five folds score higher",
         f"Removing any other family raises the mean, by {F['other removals delta min']:.3f} to "
         f"{F['other removals delta max']:.3f}",
         f"with the complete set's {F['joint ROC-AUC mean']:.3f}",
         f"Only removing ECD1 lowers the mean, to {F['ECD1 removed ROC-AUC']:.3f}. "
         f"{COUNT[F['ECD1 removed folds higher']]} of the five folds score higher",
         f"the pooled difference, minus {neg(F['ECD1 removed range low']):.2f} to plus {F['ECD1 removed range high']:.2f}, includes zero"],
    22: [f"ECD1 holds {F['ECD1 AM-only positions']} of the {F['AM-only positions']} positions with an AlphaMissense-only variant",
         f"{F['ECD1 AM-only positions']} of ECD1's {F['ECD1 positions']} positions have an AlphaMissense-only variant, "
         f"against {F['other AM-only positions']} of the {F['other positions']} positions elsewhere",
         f"{F['ECD1 AM-only']} of the {F['AM-only']} AlphaMissense-only variants are in ECD1",
         f"ECD1 · {F['ECD1 AM-only positions']} of {F['ECD1 positions']}",
         f"out of the {F['positions']} modelled positions",
         f"ECD1 is residues {F['ECD1 start']} to {F['ECD1 end']} in UniProt",
         f"{F['ECD1 AM-only positions']} of its {F['ECD1 positions']} positions in our cohort, against "
         f"{F['other AM-only positions']} of the {F['other positions']} elsewhere",
         f"the search reaches {F['ECD1 removed ROC-AUC']:.3f}"],
    23: [f"from {F['candidates']} candidates",
         f"ROC-AUC of {F['joint ROC-AUC mean']:.2f} ± {F['joint ROC-AUC SD']:.2f} and an average precision of "
         f"{F['joint AP']:.2f} (prevalence {F['joint prevalence']:.2f})",
         f"lowers the mean ROC-AUC only to {F['ECD1 removed ROC-AUC']:.2f}",
         f"{F['distinct features']} different inputs in five folds",
         f"({F['ECD1 AM-only positions']} of the {F['AM-only positions']} AlphaMissense-only positions are in ECD1)",
         f"ROC-AUC of {F['joint ROC-AUC mean']:.2f} and an average precision of {F['joint AP']:.2f}",
         f"removing it costs only {neg(F['ECD1 removed delta']):.2f}",
         f"With {F['AM-only']} AlphaMissense-only variants"],
}
# Phrases with numbers that are not results, each with the reason it was reviewed.
EXCEPTIONS = {
    4: {"Of the 2,246 variants in the published ABCA4 LOVD compendium, 804 are VUS": "Cornelis et al. 2023"},
    5: {"adding up to 100% down each column": "percentages by column"},
    6: {"in 1,022-residue windows": "ESM1b's sequence window (Brandes et al. 2023)",
        "pathogenic at ≤ -7.5": "published ESM1b cutoff (Brandes et al. 2023)",
        "Score from 0 to 1": "AlphaMissense score range",
        "likely pathogenic above 0.564 0.34 to 0.564 = ambiguous": "published AlphaMissense classes (Cheng et al. 2023)",
        "at a score of -7.5 or lower": "published ESM1b cutoff",
        "threshold is above 0.564; the analysis implemented 0.564 or higher. No annotated variant scores exactly 0.564":
            "published threshold and the boundary check (revision_notes/am_boundary_check/)"},
    7: {"ranked first of 24 predictors": "Tabet et al. 2024", "comparing 24 predictors": "Tabet et al. 2024",
        "specificity 94.1%, sensitivity 79.4%": "Lindquist et al. 2026",
        "reached 94.1% specificity and 79.4% sensitivity": "Lindquist et al. 2026"},
    11: {"ESM1b ≤ -7.5": "published ESM1b cutoff", "from 0.34 to just below 0.564": "published AlphaMissense classes",
         "The outcome is 1 when only AlphaMissense calls the variant pathogenic and 0 when only ESM1b does": "outcome coding"},
    12: {"1 Propose": "step number", "2 Clean": "step number", "3 Rank and filter": "step number",
         "4 Filter by VIF": "step number", "5 Fit": "step number", "6 Score": "step number"},
    13: {"5 folds. Every residue position": "outer folds (design, section E)",
         "5 folds (3 if few positives)": "inner folds and their fallback (design, section E)",
         "pooled calls at 0.5": "call threshold (design, section F)"},
    17: {"Chance is 0.5 for ROC-AUC": "chance level"},
    18: {"At 0.5": "call threshold (design, section F)"},
    19: {"Feature | Family | 1 | 2 | 3 | 4 | 5 | Kept / active": "fold numbers in the table header"},
    20: {"Top 8 inputs by mean absolute SHAP value": "display choice for the plot"},
    22: {"(the map from slide 3)": "refers back to slide 3"},
}
# names and citations that contain digits but are not numbers
MASK = re.compile(r"\b(?:ABCA4|ESM1b|ECD[12]|NBD[12]|L[12]|F1|P78363|HP:[\d.]+|3D)\b|Methods \d|"
                  r"(?:et al\.,?|Tabet|Brandes|Bergquist|Lindquist)\s+(?:19|20)\d\d")


def spans(pattern, text):
    if isinstance(pattern, re.Pattern):
        return [m.span() for m in pattern.finditer(text)]
    return [m.span() for m in re.finditer(re.escape(pattern), text)]


for n, parts in TEXT.items():
    covered = {where: [] for where in parts}
    for pattern in CLAIMS.get(n, []) + list(EXCEPTIONS.get(n, {})):
        found = False
        for where, text in parts.items():
            s = spans(pattern, text)
            covered[where] += s
            found |= bool(s)
        if not found:
            shown = pattern.pattern if isinstance(pattern, re.Pattern) else pattern
            problems.append(f"slide {n}: not found (wrong number, sign or place, or the wording changed): {shown}")
    for where, text in parts.items():
        covered[where] += [m.span() for m in MASK.finditer(text)]
        for m in re.finditer(r"\d(?:[\d,]*\d)?(?:\.\d+)?", text):
            if not any(lo <= m.start() and m.end() <= hi for lo, hi in covered[where]):
                problems.append(f"slide {n} {where}: '{m.group()}' is in no claim or exception: …{text[max(0, m.start() - 40):m.end() + 20]}…")

if problems:
    print("PROBLEMS:", *problems, sep="\n  ")
    sys.exit(1)
print(f"changed slides {sorted(CHANGED)}: no forbidden text; every number inside its labelled claim or a reviewed exception")
print(PRESERVATION)
