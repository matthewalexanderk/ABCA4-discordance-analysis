"""Make v19 of the presentation by editing a copy of v18.

    python slides/edit_v19.py SOURCE.pptx OUTPUT.pptx

v18 (slides/edit_v18.py) is the source. Its SHA-256 is pinned, it is never written to, and the
output must not exist yet. Helpers come from edit_v17.py so every version is styled the same way.

WHAT CHANGES. Three independent reviews of v18 (science, design, supervisor consistency) judged
an outside list of 17 suggestions; the user accepted the combined verdict on 2026-09-29 with eight
corrections from a second outside review. The user also asked for F1 wherever metrics are shown.
- 1   title centred, to match the centred author block; notes lose an em dash.
- 4   "2,648 analysed" -> "2,648 labelled": the model's denominator is 237, not 2,648.
- 5   ambiguous band written as "0.34 to just below 0.564", matching `am >= 0.564` in the code;
      population frequency marked as training labels, since AlphaMissense does not read it when
      it scores a variant.
- 7   the tools' negative call is "not pathogenic": 263 of the 658 ESM1b-only variants sit in
      AlphaMissense's ambiguous band, so "benign" misdescribed them.
- 9   the 740 -> 237 bridge (503 gnomAD variants); the position safeguard stated accurately (the
      regression is fitted on variants; the folds, bootstrap and permutations group by position);
      F1 added to the cross-validation card.
- 11  table cut to MCC, F1 and calls, as the chart already shows the three rates; the gnomAD
      caveat names every metric that uses the false-positive counts.
- 12  "not called pathogenic" column; F1 in each tool's metric line.
- 13  each baseline beside its own metric; F1 with its always-AlphaMissense-only comparator;
      average precision with the ranking metrics; permutation p written as 1/201.
- 14  headline states the ablation rule's verdict instead of "carries the model".
- 15  0.91 qualified on the slide as a post hoc, possibly optimistic estimate.
- 16  the five model features first (stability and packing on top, shaded), the three secondary
      representatives below a divider; the headline and caption say what survives each check.
- 17  findings and questions brought into line with 13-16.
Every other slide is checked to be unchanged.

Numbers are transcribed. Each was checked on 2026-09-29 against reference_fingerprint.json, the
executed publication notebook, or the confusion counts below (which are recomputed into rates).
"""
import sys
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.enum.shapes import PP_PLACEHOLDER as PH
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Pt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from edit_v17 import (AMBER_D, DARK, MID, TEAL_D, TEAL_T, P, T, edit_notes, fill,  # noqa: E402
                      move, notes_text, one, placeholder, remove_named, rgb, set_notes,
                      sha256, table, takeaway, textbox)

SOURCE_SHA256 = "04d7777eb6b39bdbe57ee8aa25c4a5d6854628fadaaef70574072134d6a38036"

# Confusion counts on the 2,648 labelled variants: (TP, FN, FP, TN).
AM_CM, ESM_CM = (538, 307, 328, 1475), (686, 159, 756, 1047)
# Held-out model at 0.5 (reference_fingerprint.json, "heldout").
HO = {"TP": 27, "FN": 13, "FP": 54, "TN": 143}


def f1(tp, fn, fp, tn):
    return 2 * tp / (2 * tp + fp + fn)


def set_runs(para, *texts):
    """Rewrite a paragraph's runs in place, keeping each run's formatting."""
    runs = para.runs
    assert len(runs) >= len(texts), (len(runs), texts)
    for r, t in zip(runs, texts):
        r.text = t
    for r in runs[len(texts):]:
        r._r.getparent().remove(r._r)


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: python slides/edit_v19.py SOURCE.pptx OUTPUT.pptx")
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    if out.exists():
        sys.exit(f"{out} already exists; decks are versioned, never overwritten")
    got = sha256(src)
    if got != SOURCE_SHA256:
        sys.exit(f"{src} has changed since v19 was designed (sha256 {got[:12]}…). "
                 "Check the edits by hand before updating SOURCE_SHA256.")

    # The rates and F1 values typed below must follow from the counts.
    assert round(f1(*AM_CM), 2) == 0.63 and round(f1(*ESM_CM), 2) == 0.60
    assert round(f1(HO["TP"], HO["FN"], HO["FP"], HO["TN"]), 2) == 0.45
    prevalence = (HO["TP"] + HO["FN"]) / sum(HO.values())
    assert round(2 * prevalence / (1 + prevalence), 2) == 0.29      # F1 when every call is positive
    assert round(prevalence, 2) == 0.17

    prs = Presentation(str(src))
    S = list(prs.slides)
    edited = {1, 4, 5, 7, 9, 11, 12, 13, 14, 15, 16, 17}
    untouched = {n: etree.tostring(S[n - 1]._element) for n in range(1, len(S) + 1) if n not in edited}
    old_notes = {i + 1: notes_text(s) for i, s in enumerate(S)}

    # ---- 1. Title centred like the author block -------------------------------------------
    for p in placeholder(S[0], PH.TITLE, PH.CENTER_TITLE).text_frame.paragraphs:
        p.alignment = PP_ALIGN.CENTER
    edit_notes(S[0], ("labelled ABCA4 variants—740 of 2,648.", "labelled ABCA4 variants, 740 of 2,648."))

    # ---- 4. The 2,648 are the labelled set, not the model's cohort -------------------------
    set_runs(one(S[3], "filters").text_frame.paragraphs[0],
             "3,915 → −455 COSMIC → ", "3,460", " → −812 VUS → ", "2,648 labelled")

    # ---- 5. Cutoff boundary, and what AlphaMissense does with population data --------------
    s5 = S[4]
    set_runs(one(s5, "am_out").text_frame.paragraphs[2], "0.34 to just below 0.564 = ambiguous, counted as not pathogenic")
    set_runs(one(s5, "am_in2").text_frame.paragraphs[0], "Population frequency (training labels)")
    edit_notes(s5, ("also uses population-frequency information from humans and other primates",
                    "was trained using population-frequency information from humans and other primates"))

    # ---- 7. The negative call is "not pathogenic" -------------------------------------------
    s7 = S[6]
    set_runs(one(s7, "c2").text_frame.paragraphs[0], "not pathogenic")
    set_runs(one(s7, "r2").text_frame.paragraphs[0], "not pathogenic")
    set_runs(one(s7, "cell11").text_frame.paragraphs[1], "both: not pathogenic")

    # ---- 9. From 740 to 237, and the position safeguard stated accurately -------------------
    s9 = S[8]
    set_runs(one(s9, "test0").text_frame.paragraphs[1],
             "nested, 5 folds grouped by position; ROC-AUC, balanced accuracy, precision, F1, MCC")
    fill(one(s9, "footnote").text_frame, [
        P(T("740 disagreements − 503 gnomAD variants = 237 modelled variants, at 190 positions "
            "(40 AlphaMissense-only at 28 positions, 197 ESM1b-only).", 11, True), after=2),
        P(T("Variants at the same position share most properties, so cross-validation, bootstrap and "
            "permutation keep each position's variants together.", 10, False, MID), after=0)])
    edit_notes(s9,
               ("I tested it in five ways, and every step counts protein positions, because variants at the same "
                "position share most of their properties.",
                "I tested it in five ways. Cross-validation, the bootstrap and the permutations keep each position's "
                "variants together, because variants at the same position share most of their properties."),
               ("gives ROC-AUC, balanced accuracy, precision and MCC.",
                "gives ROC-AUC, balanced accuracy, precision, F1 and MCC."),
               ("The model uses 237 disagreements from outside gnomAD, at 190 positions.",
                "The model uses 237 of the 740 disagreements. I left out the 503 from gnomAD, because gnomAD "
                "supplies nearly all the benign labels and AlphaMissense was trained on population variants. "
                "The 237 sit at 190 positions."))

    # ---- 11. Chart for the rates, a short table for the rest ------------------------------
    s11 = S[10]
    remove_named(s11, "facts")
    rows = [[("", True, DARK), ("AlphaMissense", True, TEAL_D), ("ESM1b", True, AMBER_D)],
            [("MCC", False, DARK), ("0.45", False, DARK), ("0.37", False, DARK)],
            [("F1", False, DARK), (f"{f1(*AM_CM):.2f}", False, DARK), (f"{f1(*ESM_CM):.2f}", False, DARK)],
            [("Called pathogenic", False, DARK), (f"{AM_CM[0] + AM_CM[2]:,}", False, DARK),
             (f"{ESM_CM[0] + ESM_CM[2]:,}", False, DARK)]]
    table(s11, 5.95, 2.3, [1.45, 1.15, 1.05], 0.36, rows, name="facts")
    fill(one(s11, "caveat").text_frame, [P(T(
        "97% of the benign labels (1,743 of 1,803) come from gnomAD, a population database, and AlphaMissense "
        "was trained on population variants. That makes the specificity, precision, MCC and F1 comparisons "
        "hard to read as a fair head-to-head test.", 12), after=0)], MSO_ANCHOR.MIDDLE)
    edit_notes(s11,
               ("MCC is 0.45 for AlphaMissense and 0.37 for ESM1b.",
                "MCC is 0.45 for AlphaMissense and 0.37 for ESM1b. F1 is close, 0.63 against 0.60, because "
                "it balances recall against precision."),
               ("and AlphaMissense itself uses population information. That overlap makes the specificity "
                "comparison hard to read on its own.",
                "and AlphaMissense was trained on population variants. That overlap makes the specificity, "
                "precision, MCC and F1 comparisons hard to read on their own."))

    # ---- 12. "not called pathogenic", and F1 in each metric line ---------------------------
    s12 = S[11]
    # The longer label needs a wider box than the cell; both column labels drop to 9 pt so they match.
    for prefix in ("am", "esm"):
        for j, text in ((0, "called pathogenic"), (1, "not called pathogenic")):
            box = one(s12, f"{prefix}_col{j}")
            move(box, x=box.left / 914400 - 0.1, w=1.5)
            set_runs(box.text_frame.paragraphs[0], text)
            box.text_frame.paragraphs[0].runs[0].font.size = Pt(9)
    for nm, x, text, colour in (("am_stats", 0.89, "recall 64% · specificity 82% · F1 0.63 · MCC 0.45", TEAL_D),
                                ("esm_stats", 5.64, "recall 81% · specificity 58% · F1 0.60 · MCC 0.37", AMBER_D)):
        box = one(s12, nm)
        move(box, x=x, w=3.6)
        fill(box.text_frame, [P(T(text, 10, True, colour), after=0, align=PP_ALIGN.CENTER)], inset=0)
    edit_notes(s12, ("more than twice as many false positives.",
                     "more than twice as many false positives. F1 is 0.63 for AlphaMissense and 0.60 for ESM1b."))

    # ---- 13. Each baseline beside its own metric; F1; p as 1/201 ----------------------------
    s13 = S[12]
    takeaway(s13, "The five-feature model predicts the direction of disagreement on held-out positions; "
                  "destabilisation has the largest effect.")
    auc, metrics, perm = one(s13, "auc"), one(s13, "metrics"), one(s13, "perm")
    move(auc, y=1.85, h=0.95)
    fill(auc.text_frame, [P(T("0.75", 26, True, TEAL_D), T("  ROC-AUC", 12, True, TEAL_D), after=2),
                          P(T("± 0.11 over 5 folds grouped by position", 11), after=2),
                          P(T("Average precision 0.48 (chance 0.17)", 11), after=0)], MSO_ANCHOR.TOP)
    move(metrics, y=2.88, h=1.5)
    fill(metrics.text_frame, [
        P(T("Held-out calls at 0.5", 11, True), after=2),
        P(T("Balanced accuracy 0.70 (chance 0.5)", 11), after=1),
        P(T("MCC 0.32 (chance 0)", 11), after=1),
        P(T("Precision 0.33 (chance 0.17)", 11), after=1),
        P(T("F1 0.45 (all AlphaMissense-only: 0.29)", 11), after=3),
        P(T("Positive class: AlphaMissense-only, 40 of 237.", 10, False, MID), after=0)], MSO_ANCHOR.TOP)
    move(perm, y=4.46, h=0.66)
    fill(perm.text_frame, [P(T("p ≈ 0.005", 18, True, "1A56B8"), T("  permutation", 12, True, "1A56B8"), after=1),
                           P(T("0 of 200 label shuffles matched it.", 10), after=0)], MSO_ANCHOR.TOP)
    edit_notes(s13,
               ("None of 200 permutations reached that value, so p is below 0.005. Beyond ROC-AUC, at a probability",
                "None of 200 label shuffles matched it, so the permutation p is about 0.005. At a probability"),
               ("but that is still twice the chance level.",
                "but that is still twice the 0.17 expected by chance. F1 is 0.45. Calling every variant "
                "AlphaMissense-only would give 0.29, and F1's interval, 0.27 to 0.58, includes that, so F1 is the "
                "weakest of these measures. Average precision, which looks across every threshold, is 0.48 "
                "against 0.17."),
               ("The other four properties are not confirmed, so I read no direction from them.",
                "Three of the other four are not confirmed, and charge change had no prediction, so I read no "
                "direction from them."))

    # ---- 14. The rule's verdict, not "carries the model" -----------------------------------
    s14 = S[13]
    takeaway(s14, "Only removing destabilisation meets our ablation rule: ROC-AUC falls by 0.18, in all five held-out folds.")

    # ---- 15. 0.91 qualified where it is shown -----------------------------------------------
    s15 = S[14]
    set_runs(one(s15, "text").text_frame.paragraphs[2],
             "Added as a post hoc feature, ECD1 raised held-out ROC-AUC from 0.75 to 0.91 in this dataset. "
             "That estimate may be optimistic. Each fold, choosing a region from its own training data, picked ECD1.")
    edit_notes(s15,
               ("It lifts held-out ROC-AUC from 0.75 to 0.91. That number is optimistic, because I chose ECD1 after "
                "seeing these outcomes.",
                "It raises held-out ROC-AUC from 0.75 to 0.91 in this dataset. That number may be optimistic, "
                "because I chose ECD1 after seeing these outcomes."),
               ("and all five chose ECD1.",
                "and all five chose ECD1. That checks the procedure, but it does not make ECD1 an independent "
                "finding, because I found it in these same variants."))

    # ---- 16. Model features first, secondary below a divider --------------------------------
    s16 = S[15]
    takeaway(s16, "Stability tracks AlphaMissense's score more closely than ESM1b's on every check; "
                  "conservation and packing do on some checks only.")
    remove_named(s16, "table")
    f = lambda v: f"{v:+.2f}".replace("-", "−")                          # noqa: E731
    head = [("Property", True, DARK), ("ρ with AlphaMissense", True, TEAL_D), ("ρ with ESM1b", True, AMBER_D),
            ("Difference, 95% CI", True, DARK), ("Tracks more closely", True, DARK)]
    data = [("Destabilising (DDmut)", -0.472, -0.382, -0.090, -0.122, -0.057, "AlphaMissense"),
            ("Packing (HH:1.50)", 0.390, 0.333, 0.057, 0.023, 0.088, "AlphaMissense"),
            ("Conservation (ConSurf)", -0.716, -0.659, -0.057, -0.083, -0.032, "AlphaMissense"),
            ("Constraint (MTR)", 0.041, 0.001, 0.040, 0.007, 0.078, "neither (both near 0)"),
            ("Charge change (ΔpI)", 0.025, -0.047, 0.072, 0.044, 0.100, "neither (both near 0)"),
            None,                                                            # divider
            ("H-bond change", 0.090, 0.073, 0.016, -0.015, 0.047, "no clear difference"),
            ("Disorder (IUPred)", -0.187, -0.189, 0.003, -0.029, 0.036, "no clear difference"),
            ("Substitution (DeMaSk)", -0.414, -0.384, -0.030, -0.061, 0.000, "no clear difference")]
    rows16 = [head]
    for d in data:
        if d is None:
            rows16.append([("Not in the five-feature model", True, MID)] + [("", False, DARK)] * 4)
            continue
        lab, am, esm, diff, lo, hi, closer = d
        clear = (lo > 0) == (hi > 0) and lo != 0 and hi != 0
        rows16.append([(lab, False, DARK), (f(am), False, DARK), (f(esm), False, DARK),
                       (f"{f(diff)}  [{f(lo)}, {f(hi)}]", clear, DARK),
                       (closer, closer == "AlphaMissense", TEAL_D if closer == "AlphaMissense" else MID)])
    gf = table(s16, 0.34, 1.8, [2.2, 1.75, 1.25, 2.12, 2.0], 0.26, rows16, name="table")
    tbl = gf.table
    for i in (1, 2):                      # stability and packing, the two the supervisor named
        for j in range(5):
            c = tbl.cell(i, j); c.fill.solid(); c.fill.fore_color.rgb = rgb(TEAL_T)
    tbl.cell(6, 0).merge(tbl.cell(6, 4))
    textbox(s16, 0.34, 4.5, 9.32, 0.72, [
        P(T("Spearman ρ, 2,648 labelled variants; ESM1b's score flipped so higher means more pathogenic for both. "
            "Negative ρ for DDmut and ConSurf comes from their scales: low means destabilising and conserved. Bold: "
            "interval clear of zero. Without gnomAD (905 variants) the stability and conservation gaps stay clear of "
            "zero; the packing gap does not. In a separate linear regression, stability and packing together explain "
            "9.9 percentage points more of AlphaMissense's score than ESM1b's (R², 95% CI 6.8 to 13.2); conservation "
            "shows no R² gap.", 9, False, MID), after=0)], name="caption2")
    remove_named(s16, "caption")
    one(s16, "caption2").name = "caption"
    set_notes(s16, """
My supervisor asked for every property the feature selection chooses to be correlated with both tools' scores. The first five are the model's features; the last three are the secondary representatives, which are not in the model. This uses all 2,648 labelled variants, including those the tools agree on. ESM1b's score is flipped, so for both tools a higher score means more pathogenic.

Stability is the most consistent. It tracks AlphaMissense's score more closely than ESM1b's by rank correlation, with or without gnomAD, and in a separate regression. Conservation differs by rank but not in the regression. Packing differs across all 2,648 variants, but once gnomAD is removed the gap is no longer clear of zero. The negative values for stability and conservation are just their scales: a low DDmut means destabilising, and a low ConSurf means conserved. Regional constraint and charge change barely correlate with either tool. They stay in the model because I chose features without looking at the scores that define the outcome.

This describes the scores. It does not show that AlphaMissense uses structure.
""")

    # ---- 17. Findings and questions in line with 13-16 --------------------------------------
    s17 = S[16]
    fp = one(s17, "col_findings").text_frame.paragraphs
    set_runs(fp[1], "The five-feature model predicts the direction of disagreement: ROC-AUC 0.75 on held-out "
                    "positions (permutation p ≈ 0.005), balanced accuracy 0.70.")
    set_runs(fp[2], "Destabilisation: direction supported, and the only feature whose removal met our ablation rule "
                    "(ROC-AUC fell by 0.18 in all five folds).")
    set_runs(fp[3], "Stability tracks AlphaMissense's score more closely than ESM1b's on every check.")
    set_runs(fp[5], "23 of the 28 AlphaMissense-only positions are in ECD1. As a post hoc feature it raised ROC-AUC "
                    "to 0.91 here, which may be optimistic. It needs a test planned in advance.")
    qp = one(s17, "col_questions").text_frame.paragraphs
    set_runs(qp[1], "Is the 658 vs 82 split about the variants, or about where the cutoffs sit? Under the strict "
                    "cutoff, 263 of the 658 fall in AlphaMissense's original ambiguous band.")
    set_runs(qp[2], "What can 237 variants at 190 positions support, when only 28 positions carry an AlphaMissense-only "
                    "variant? The destabilisation coefficient ranges from 0.39 to 1.16 log-odds per SD across the checks.")
    set_runs(qp[3], "Why does stability track AlphaMissense's score more closely than ESM1b's?")
    set_notes(s17, """
The findings are on the left. The five-feature model predicts the direction of disagreement, with an ROC-AUC of 0.75 on held-out positions and a balanced accuracy of 0.70. Destabilisation is the one confirmed property, and the only one whose removal met the ablation rule. Stability tracks AlphaMissense's score more closely than ESM1b's on every check. The ECD1 clustering is exploratory only. The questions I would like to discuss are on the right.
""")

    # ---- Checks, then save ------------------------------------------------------------------
    for n, xml in untouched.items():
        assert etree.tostring(S[n - 1]._element) == xml, f"slide {n} changed but should not have"
        assert notes_text(S[n - 1]) == old_notes[n], f"slide {n} notes changed but should not have"
    prs.save(str(out))
    assert sha256(src) == SOURCE_SHA256, "the source deck changed during the run"

    import difflib
    diff_path = out.with_suffix(".notes_diff.txt")
    lines = []
    for n in sorted(old_notes):
        new_text = notes_text(S[n - 1])
        if new_text != old_notes[n]:
            lines.append(f"=== slide {n} ===\n")
            lines += difflib.unified_diff(old_notes[n].splitlines(True), new_text.splitlines(True),
                                          "before", "after", n=0)
            lines.append("\n")
    diff_path.write_text("".join(lines))
    print(f"{out.name}: {len(prs.slides)} slides; notes diff: {diff_path}")


if __name__ == "__main__":
    main()
