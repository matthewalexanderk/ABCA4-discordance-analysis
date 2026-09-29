"""Make v18 of the presentation by editing a copy of v17.

    python slides/edit_v18.py SOURCE.pptx OUTPUT.pptx

v17 (slides/edit_v17.py) is the source, so anything changed in it by hand survives: its SHA-256 is
pinned, it is never written to, and the output must not exist yet. The helpers are imported from
edit_v17.py rather than copied, so both scripts style text and shapes the same way.

WHAT CHANGES (the user's review of v17, 2026-09-29; slide numbers are v17's)
- 2, 6, 8, 10  section headers centred on the slide, vertically as well as across.
- 7   contingency grid shows only the four counts; the per-cell label splits made it cluttered.
      The comparison with the reference labels is on slide 12.
- 9   methodology rebuilt as two rows, the model and how it is tested, without the
      "beyond ROC-AUC" framing, which only made sense to someone who knew the earlier version.
- 11  both tools given equal weight: a neutral takeaway and a side-by-side table in place of
      the AlphaMissense-first list ("Recall 64% (ESM1b 81%)").
- 12  confusion-matrix cells labelled TP, FN, FP, TN; the audience knows the terms.
Every other slide is checked to be unchanged.

Numbers are transcribed from v17, which was checked against reference_fingerprint.json and the
executed publication notebook on 2026-09-28. The slide-11 table's percentages are recomputed from
the slide-12 counts below as a guard against a typo.
"""
import sys
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.enum.shapes import PP_PLACEHOLDER as PH
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches

sys.path.insert(0, str(Path(__file__).resolve().parent))
from edit_v17 import (AMBER_D, DARK, LIGHT, MID, TEAL_D, P, T, card, fill, move,  # noqa: E402
                      notes_text, one, placeholder, remove_named, set_notes, sha256, table,
                      takeaway, textbox)

SOURCE_SHA256 = "4f5ef7add3b65ac56c7ce914cb943c0c9b23cf9fecef0cb0edda8470e68d9507"
SLIDE_H = 5.625

# Confusion counts on the 2,648 labelled variants: (TP, FN, FP, TN).
AM_CM, ESM_CM = (538, 307, 328, 1475), (686, 159, 756, 1047)
MCC = {"am": 0.45, "esm": 0.37}


def rates(tp, fn, fp, tn):
    return {"recall": tp / (tp + fn), "specificity": tn / (tn + fp), "precision": tp / (tp + fp)}


def centre_title(sl):
    """Put a section slide's title in the middle of the slide, both ways."""
    ph = placeholder(sl, PH.TITLE, PH.CENTER_TITLE)
    ph.top = Inches((SLIDE_H - ph.height / 914400) / 2)
    ph.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    for p in ph.text_frame.paragraphs:
        p.alignment = PP_ALIGN.CENTER
    return ph


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: python slides/edit_v18.py SOURCE.pptx OUTPUT.pptx")
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    if out.exists():
        sys.exit(f"{out} already exists; decks are versioned, never overwritten")
    got = sha256(src)
    if got != SOURCE_SHA256:
        sys.exit(f"{src} has changed since v18 was designed (sha256 {got[:12]}…). "
                 "Check the edits by hand before updating SOURCE_SHA256.")

    prs = Presentation(str(src))
    S = list(prs.slides)
    edited = {2, 6, 7, 8, 9, 10, 11, 12}
    untouched = {n: etree.tostring(S[n - 1]._element) for n in range(1, len(S) + 1) if n not in edited}
    old_notes = {i + 1: notes_text(s) for i, s in enumerate(S)}

    # ---- 2, 6, 8, 10. Section headers in the middle of the slide --------------------------
    for n in (2, 8, 10):
        centre_title(S[n - 1])
    aim_title = centre_title(S[5])
    # The aim sits below its header, so the header keeps the same place as on the other three.
    aim = one(S[5], "aim")
    move(aim, y=aim_title.top / 914400 + aim_title.height / 914400 + 0.1)
    for p in aim.text_frame.paragraphs:
        p.alignment = PP_ALIGN.CENTER

    # ---- 7. Contingency grid: the four counts only ---------------------------------------
    s7 = S[6]
    for (r_, c_), (num, lab) in {(0, 0): ("784", "both: pathogenic"), (0, 1): ("658", "ESM1b only"),
                                 (1, 0): ("82", "AlphaMissense only"), (1, 1): ("1,124", "both: benign")}.items():
        cell = one(s7, f"cell{r_}{c_}")
        fc = "FFFFFF" if (r_, c_) == (1, 0) else DARK
        fill(cell.text_frame, [P(T(num, 22, True, fc), after=0, align=PP_ALIGN.CENTER),
                               P(T(lab, 10, False, fc), after=0, align=PP_ALIGN.CENTER)],
             MSO_ANCHOR.MIDDLE, inset=0.03)
    bullets = one(s7, "bullets")
    move(bullets, y=2.35, h=2.0)
    fill(bullets.text_frame, [
        P(T("740 of 2,648 labelled variants (28%) get exactly one pathogenic call.", 14, True), after=10),
        P(T("Most disagreements are ESM1b-only, 658 against 82.", 14), after=0)], MSO_ANCHOR.MIDDLE)
    set_notes(s7, """
The two predictors disagree on 740 of the 2,648 labelled variants, 28%. The split is uneven: 658 are called pathogenic by ESM1b only, and 82 by AlphaMissense only.

Disagreement alone cannot tell us which call is correct. The labels cannot settle it either, because nearly all the benign labels come from gnomAD, a population database, and AlphaMissense uses population data. So instead I ask what kind of variant ends up on each side.
""")

    # ---- 9. Methodology: the model, then how it is tested ----------------------------------
    s9 = S[8]
    remove_named(s9, "h_model", "val0", "val1", "val2", "val3", "extras", "footnote")
    textbox(s9, 0.34, 1.2, 9.32, 0.3, [P(T("The model", 12, True, MID), after=0)], name="h_model")
    bw, gap = 2.9, 0.31
    for i, nm in enumerate(("wf0", "wf1", "wf2")):
        move(one(s9, nm), x=0.34 + i * (bw + gap), y=1.5, w=bw, h=1.05)
    for i, nm in enumerate(("Right Arrow 157", "Right Arrow 159")):
        move(one(s9, nm), x=0.34 + bw + (gap - 0.22) / 2 + i * (bw + gap), y=1.5 + 1.05 / 2 - 0.14)
    remove_named(s9, "Right Arrow 161")      # nothing follows the third box on this row now
    # Not "on unseen positions": the bootstrap resamples the fitting data, it is not held out.
    textbox(s9, 0.34, 2.72, 9.32, 0.3, [P(T("How it is tested", 12, True, MID), after=0)], name="h_test")
    tests = [("Cross-validation", "nested, 5 folds grouped by position; ROC-AUC, balanced accuracy, precision, MCC"),
             ("Bootstrap", "1,000 position resamples; 95% interval for each coefficient"),
             ("Permutation test", "200 label shuffles, compared with the real ROC-AUC"),
             ("Ablation", "each feature removed in turn and the model refitted"),
             ("SHAP", "which way each feature pushes each variant, on held-out positions")]
    tw, tg = (9.32 - 4 * 0.12) / 5, 0.12
    for i, (head, body) in enumerate(tests):
        card(s9, 0.34 + i * (tw + tg), 3.02, tw, 1.2, LIGHT,
             [P(T(head, 11, True), after=4, align=PP_ALIGN.CENTER),
              P(T(body, 10, False, MID), after=0, align=PP_ALIGN.CENTER)],
             anchor=MSO_ANCHOR.TOP, name=f"test{i}", inset=0.08)
    textbox(s9, 0.34, 4.4, 9.32, 0.55, [
        P(T("237 disagreements from outside gnomAD, at 190 positions; 28 positions carry an AlphaMissense-only variant.",
            11, True), after=2),
        P(T("Variants at the same position share most properties, so every step counts positions, not variants.",
            10, False, MID), after=0)], name="footnote")
    set_notes(s9, """
I selected five features, one per hypothesised mechanism, without using the outcome. The model is an L2-penalised logistic regression, with AlphaMissense-only as the outcome of interest.

I tested it in five ways, and every step counts protein positions, because variants at the same position share most of their properties. Nested cross-validation grouped by position gives ROC-AUC, balanced accuracy, precision and MCC. 1,000 position-level bootstrap resamples give an interval for each coefficient. 200 label permutations give a p-value. Ablation removes each feature in turn and refits the model. SHAP values from the cross-validation models show which way each feature pushes each variant.

The model uses 237 disagreements from outside gnomAD, at 190 positions. Only 28 of those positions carry an AlphaMissense-only variant, which is what limits the number of features.
""")

    # ---- 11. Both tools on equal terms -----------------------------------------------------
    s11 = S[10]
    takeaway(s11, "ESM1b has the higher recall; AlphaMissense has the higher specificity and precision.")
    am, esm = rates(*AM_CM), rates(*ESM_CM)
    # The chart holds the same three rates; fail if either was mistyped.
    chart_vals = {s.name: list(s.values) for s in one(s11, "chart").chart.plots[0].series}
    for name, r in (("AlphaMissense", am), ("ESM1b", esm)):
        for got_, want in zip(chart_vals[name], (r["recall"], r["specificity"], r["precision"])):
            assert abs(got_ - want) < 5e-4, (name, got_, want)
    remove_named(s11, "facts")
    pct = lambda v: f"{v:.0%}"                                   # noqa: E731
    rows = [[("", True, DARK), ("AlphaMissense", True, TEAL_D), ("ESM1b", True, AMBER_D)]]
    for label, a, e in [("Recall", pct(am["recall"]), pct(esm["recall"])),
                        ("Specificity", pct(am["specificity"]), pct(esm["specificity"])),
                        ("Precision", pct(am["precision"]), pct(esm["precision"])),
                        ("MCC", f"{MCC['am']:.2f}", f"{MCC['esm']:.2f}"),
                        ("Called pathogenic", f"{AM_CM[0] + AM_CM[2]:,}", f"{ESM_CM[0] + ESM_CM[2]:,}")]:
        rows.append([(label, False, DARK), (a, False, DARK), (e, False, DARK)])
    table(s11, 5.95, 1.95, [1.45, 1.15, 1.05], 0.36, rows, name="facts")
    set_notes(s11, """
These measures are context for the main result. On the 2,648 labelled variants the two tools trade off against each other. ESM1b has the higher recall, 81% against 64%. AlphaMissense has the higher specificity, 82% against 58%, and the higher precision, 62% against 48%. MCC is 0.45 for AlphaMissense and 0.37 for ESM1b. ESM1b calls 1,442 variants pathogenic and AlphaMissense 866.

This is not a fair head-to-head test. 97% of the benign labels, 1,743 of 1,803, come from gnomAD, a population database, and AlphaMissense itself uses population information. That overlap makes the specificity comparison hard to read on its own.
""")

    # ---- 12. Confusion matrices in TP / FN / FP / TN ---------------------------------------
    s12 = S[11]
    takeaway(s12, "AlphaMissense has more false negatives, 307 against 159; ESM1b has more false positives, 756 against 328.")
    for prefix, cm in (("am", AM_CM), ("esm", ESM_CM)):
        tp, fn, fp, tn = cm
        for key, num, tag in (("00", tp, "TP"), ("01", fn, "FN"), ("10", fp, "FP"), ("11", tn, "TN")):
            cell = one(s12, f"{prefix}_cell{key}")
            paras = cell.text_frame.paragraphs
            assert paras[0].runs[0].text == f"{num:,}", (prefix, key, paras[0].runs[0].text)
            paras[1].runs[0].text = tag
            paras[1].runs[0].font.bold = True
    set_notes(s12, """
These are the same 2,648 labelled variants, split by each tool's call. AlphaMissense has 538 TP, 307 FN, 328 FP and 1,475 TN. ESM1b has 686 TP, 159 FN, 756 FP and 1,047 TN. So ESM1b has about half as many false negatives as AlphaMissense and more than twice as many false positives.

Again, the benign labels mostly come from gnomAD, so these tables describe agreement with this dataset rather than which tool is right.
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
