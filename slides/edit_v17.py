"""Make v17 of the presentation by editing a copy of the hand-edited deck.

    python slides/edit_v17.py SOURCE.pptx OUTPUT.pptx

WHY A SEPARATE SCRIPT. The deck the user presents (~/Downloads/ABCA4_AMvsESM_Matthew.pptx) carries
speaker notes rewritten by hand, which slides/build_deck.py cannot reproduce. So v17 is made by
copying that deck and changing only the slides the supervisor's feedback of 2026-09-28 names, plus
the numbers that moved with the AlphaMissense source change and the band-retained cohort. The
source is never written to: its SHA-256 is checked before reading and again after saving, and the
output must not exist yet.

WHAT CHANGES (supervisor feedback, 2026-09-28)
- 4   LOVD and Cornelis et al. shown as one source, with Cornelis named as drawn from ABCA4-LOVD.
- 7   the AlphaMissense x ESM1b contingency grid, each cell split by reference label.
- 9   cohort selection removed; the slide is about modelling.
- 11  the ESM1b-only performance slide is deleted; its facts move to the comparison slide's notes.
- 13  confusion matrices: reference labels against AlphaMissense, and against ESM1b.
- 14  metrics beyond ROC-AUC and held-out SHAP, replacing the coefficient plot.
- new ablation slide after 14 (ablation is a declared analysis from 2026-09-28).
- 15  ECD1 numbers for the new cohort and the retrained model with ECD1 as a feature.
- 16  every selected feature correlated with each tool's score.
- 17, 19 updated numbers; new backup slide with the graph-based signatures.
Slides 2, 3, 6, 8, 10 and 18 are not touched, and the script checks that their XML is unchanged.

NUMBERS ARE TRANSCRIBED, NOT COMPUTED, as in build_deck.py. Every figure below was checked on
2026-09-28 against reference_fingerprint.json, the executed publication notebook and a fresh
abca4_core computation for the 237-variant primary cohort. If a result changes, re-check here.

Needs python-pptx (in the project environment, not in requirements.txt: the analysis does not use it).
"""
import copy
import hashlib
import sys
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.shapes import PP_PLACEHOLDER as PH
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

SOURCE_SHA256 = "e93d88de249542b4113f00b3c0b99c63ba022b7048bcc1ef81bd4acef637f830"
ROOT = Path(__file__).resolve().parent.parent
GRAPH_PNG = ROOT / "figures" / "graph_signatures.png"

# Theme colours, as in build_deck.py (Google "Simple Light"). AlphaMissense is teal, ESM1b amber.
TEAL, AMBER, GREY, BLUE = "0097A7", "FFAB40", "78909C", "4285F4"
DARK, MID, LIGHT = "212121", "595959", "EEEEEE"
TEAL_T, AMBER_T, BLUE_T = "E0F4F6", "FFF3E0", "E8F0FE"
TEAL_D, AMBER_D = "00707C", "B26A00"          # darker text versions of the two tool colours
FONT = "Arial"


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# --------------------------------------------------------------------------------------
# Text and shape helpers (the same styling rules as build_deck.py, taking a slide object)
# --------------------------------------------------------------------------------------
def rgb(h):
    return RGBColor.from_string(h)


def P(*runs, bullet=False, after=4, align=PP_ALIGN.LEFT):
    return {"runs": list(runs), "bullet": bullet, "after": after, "align": align}


def T(text, size=14, bold=False, color=DARK):
    return (text, size, bold, color)


def set_bullet(p, on):
    pPr = p._p.get_or_add_pPr()
    for tag in ("a:buNone", "a:buChar", "a:buAutoNum", "a:buFont"):
        for el in pPr.findall(qn(tag)):
            pPr.remove(el)
    if on:
        pPr.set("marL", str(Emu(Inches(0.22))))
        pPr.set("indent", str(-Emu(Inches(0.18))))
        f = etree.SubElement(pPr, qn("a:buFont")); f.set("typeface", FONT)
        c = etree.SubElement(pPr, qn("a:buChar")); c.set("char", "•")
    else:
        pPr.set("marL", "0"); pPr.set("indent", "0")
        etree.SubElement(pPr, qn("a:buNone"))


def fill(tf, paras, anchor=None, inset=0.08):
    """Replace a text frame's contents. No autofit: every box is sized and checked by render."""
    tf.word_wrap = True
    bp = tf._txBody.find(qn("a:bodyPr"))
    for side in ("lIns", "rIns"):
        bp.set(side, str(Emu(Inches(inset))))
    for side in ("tIns", "bIns"):
        bp.set(side, str(Emu(Inches(0.04))))
    for el in list(bp):
        if el.tag in (qn("a:normAutofit"), qn("a:spAutoFit"), qn("a:noAutofit")):
            bp.remove(el)
    etree.SubElement(bp, qn("a:noAutofit"))
    if anchor is not None:
        tf.vertical_anchor = anchor
    for p in list(tf.paragraphs)[1:]:
        p._p.getparent().remove(p._p)
    first = tf.paragraphs[0]
    for r in list(first.runs):
        r._r.getparent().remove(r._r)
    for i, para in enumerate(paras):
        p = first if i == 0 else tf.add_paragraph()
        set_bullet(p, para["bullet"])
        p.alignment = para["align"]
        p.space_after, p.space_before, p.line_spacing = Pt(para["after"]), Pt(0), 1.0
        for text, size, bold, color in para["runs"]:
            r = p.add_run(); r.text = text
            f = r.font
            f.size, f.bold, f.italic, f.name = Pt(size), bold, False, FONT
            f.color.rgb = rgb(color)


def textbox(sl, x, y, w, h, paras, anchor=MSO_ANCHOR.TOP, name="text", inset=0.08):
    tb = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tb.name = name
    fill(tb.text_frame, paras, anchor, inset)
    return tb


def card(sl, x, y, w, h, color, paras=None, anchor=MSO_ANCHOR.MIDDLE, name="card",
         shape=MSO_SHAPE.ROUNDED_RECTANGLE, inset=0.12):
    sh = sl.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.name = name
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        sh.adjustments[0] = 0.08
    sh.fill.solid(); sh.fill.fore_color.rgb = rgb(color)
    sh.line.fill.background()
    sh.shadow.inherit = False
    if paras:
        fill(sh.text_frame, paras, anchor, inset)
    return sh


def shapes_named(sl, name):
    return [sh for sh in sl.shapes if sh.name == name]


def one(sl, name):
    found = shapes_named(sl, name)
    assert len(found) == 1, f"expected one shape named {name!r}, found {len(found)}"
    return found[0]


def remove(sh):
    sh._element.getparent().remove(sh._element)


def remove_named(sl, *names):
    for n in names:
        found = shapes_named(sl, n)
        assert found, f"no shape named {n!r} to remove"
        for sh in found:
            remove(sh)


def move(sh, x=None, y=None, w=None, h=None):
    if x is not None: sh.left = Inches(x)
    if y is not None: sh.top = Inches(y)
    if w is not None: sh.width = Inches(w)
    if h is not None: sh.height = Inches(h)


def placeholder(sl, *types):
    for sh in sl.placeholders:
        if sh.placeholder_format.type in types:
            return sh
    raise KeyError(types)


def set_title(sl, text):
    """New title text, keeping the template run's own formatting."""
    ph = placeholder(sl, PH.TITLE, PH.CENTER_TITLE)
    para = ph.text_frame.paragraphs[0]
    for extra in list(ph.text_frame.paragraphs)[1:]:
        extra._p.getparent().remove(extra._p)
    if not para.runs:
        para.add_run().text = text
        return
    para.runs[0].text = text
    for r in para.runs[1:]:
        r._r.getparent().remove(r._r)


def takeaway(sl, text, y=1.18, h=0.62):
    ph = placeholder(sl, PH.BODY)
    ph.left, ph.top, ph.width, ph.height = Inches(0.34), Inches(y), Inches(9.32), Inches(h)
    fill(ph.text_frame, [P(T(text, 16, True, DARK), after=0)])


def notes_text(sl):
    return sl.notes_slide.notes_text_frame.text


def set_notes(sl, text):
    sl.notes_slide.notes_text_frame.text = text.strip()


def edit_notes(sl, *pairs):
    """Replace figures inside the hand-written notes, leaving the author's wording alone.

    Every pair must match at least once, so a note that was already changed by hand fails loudly
    instead of being left with a stale number.
    """
    text = notes_text(sl)
    for old, new in pairs:
        assert old in text, f"notes do not contain {old!r}"
        text = text.replace(old, new)
    set_notes(sl, text)


def style_chart(ch, legend):
    ch.font.name = FONT; ch.font.size = Pt(11); ch.font.color.rgb = rgb(MID)
    ch.has_legend = legend
    if legend:
        ch.legend.position = XL_LEGEND_POSITION.TOP
        ch.legend.include_in_layout = False
        ch.legend.font.size = Pt(11)
    ch.has_title = False


def replace_chart(sl, name, cats, series):
    ch = one(sl, name).chart
    cd = CategoryChartData(); cd.categories = cats
    for sname, vals in series:
        cd.add_series(sname, vals)
    ch.replace_data(cd)
    return ch


def picture(sl, path, x, y, max_w, max_h, name):
    """Insert a PNG scaled to fit the box, keeping its aspect ratio."""
    from PIL import Image
    w_px, h_px = Image.open(path).size
    scale = min(max_w / w_px, max_h / h_px)
    pic = sl.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w_px * scale), Inches(h_px * scale))
    pic.name = name
    return pic


def matrix(sl, x, y, title, title_color, cells, row_labels, col_labels, name):
    """A 2x2 table of counts drawn with shapes: cells = [[(n, sub, fill, text colour), ...], ...]."""
    cw, chh, lab_w = 1.3, 0.72, 1.15
    textbox(sl, x + lab_w, y, 2 * cw + 0.08, 0.3,
            [P(T(title, 12, True, title_color), after=0, align=PP_ALIGN.CENTER)], name=f"{name}_title", inset=0)
    for j, lab in enumerate(col_labels):
        textbox(sl, x + lab_w + j * (cw + 0.08), y + 0.3, cw, 0.25,
                [P(T(lab, 10, False, MID), after=0, align=PP_ALIGN.CENTER)], name=f"{name}_col{j}", inset=0)
    for i, lab in enumerate(row_labels):
        yy = y + 0.6 + i * (chh + 0.08)
        textbox(sl, x, yy, lab_w - 0.06, chh, [P(T(lab, 10, False, MID), after=0, align=PP_ALIGN.RIGHT)],
                anchor=MSO_ANCHOR.MIDDLE, name=f"{name}_row{i}", inset=0)
        for j, (num, sub, col, fc) in enumerate(cells[i]):
            card(sl, x + lab_w + j * (cw + 0.08), yy, cw, chh, col,
                 [P(T(num, 18, True, fc), after=0, align=PP_ALIGN.CENTER),
                  P(T(sub, 9, False, fc), after=0, align=PP_ALIGN.CENTER)],
                 name=f"{name}_cell{i}{j}", inset=0.03)


def slide_shap_png(folder):
    """The held-out SHAP beeswarm redrawn for a slide: the notebook figure's labels are too small
    to read when projected. Same computation as the notebooks (abca4_core), larger text only."""
    sys.path.insert(0, str(ROOT))
    import matplotlib
    matplotlib.use("Agg")
    import abca4_core as core
    co = core.build_cohorts(core.load_inputs(ROOT))
    F = core.select_features(co["selection"])["primary"]
    cv = core.nested_cv(co["selection"], F)
    # Verdicts from the locked reference rather than a fresh 1,000-resample bootstrap: the
    # reference is what the gate holds every notebook to, and the rule is the core's own.
    import json
    ref = json.loads((ROOT / "reference_fingerprint.json").read_text())
    verdict = {}
    for f in F:
        want = core.PREDICTED_SIGN.get(f)
        if want is None:
            verdict[f] = "no prediction"
        elif not ref["bootstrap_excludes_0"][f]:
            verdict[f] = "not confirmed"
        else:
            verdict[f] = "CONFIRMED" if (ref["bootstrap_mean"][f] > 0) == (want > 0) else "CONTRADICTED"
    fig, _ = core.shap_beeswarm(core.shap_heldout(co["selection"], F, cv), verdict,
                                "Held-out SHAP values, five fold models")
    fig.set_size_inches(7.6, 4.6)
    ax = fig.axes[0]
    ax.tick_params(axis="y", labelsize=11); ax.tick_params(axis="x", labelsize=10)
    ax.xaxis.label.set_size(11); ax.title.set_size(12)
    fig.axes[1].yaxis.label.set_size(10)
    fig.tight_layout()
    path = Path(folder) / "shap_heldout_slide.png"
    fig.savefig(path, dpi=250, bbox_inches="tight")
    return path


def line(sl, x1, y1, x2, y2, color=DARK, width=1.0, dash=False, name="line"):
    c = sl.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = rgb(color); c.line.width = Pt(width)
    if dash:
        d = etree.SubElement(c.line._get_or_add_ln(), qn("a:prstDash")); d.set("val", "dash")
    c.name = name
    return c


def table(sl, x, y, col_w, row_h, rows, name="table"):
    """A plain table: header row bold on light grey, body rows white. rows[i][j] = (text, bold, colour)."""
    gf = sl.shapes.add_table(len(rows), len(col_w), Inches(x), Inches(y),
                             Inches(sum(col_w)), Inches(row_h * len(rows)))
    gf.name = name
    tbl = gf.table
    tbl.first_row = False; tbl.horz_banding = False
    for j, w in enumerate(col_w):
        tbl.columns[j].width = Inches(w)
    for i, row in enumerate(rows):
        tbl.rows[i].height = Inches(row_h)
        for j, (text, bold, color) in enumerate(row):
            c = tbl.cell(i, j)
            c.fill.solid(); c.fill.fore_color.rgb = rgb(LIGHT if i == 0 else "FFFFFF")
            c.margin_left = c.margin_right = Inches(0.06)
            c.margin_top = c.margin_bottom = Inches(0.02)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            fill(c.text_frame, [P(T(text, 10 if i else 10, bold, color), after=0,
                                  align=PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER)], inset=0.06)
    return gf


# --------------------------------------------------------------------------------------
def main():
    if len(sys.argv) != 3:
        sys.exit("usage: python slides/edit_v17.py SOURCE.pptx OUTPUT.pptx")
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    if out.exists():
        sys.exit(f"{out} already exists; decks are versioned, never overwritten")
    got = sha256(src)
    if got != SOURCE_SHA256:
        sys.exit(f"{src} has changed since v17 was designed (sha256 {got[:12]}…). "
                 "Check the edits by hand before updating SOURCE_SHA256.")
    if not GRAPH_PNG.exists():
        sys.exit(f"{GRAPH_PNG} is missing; run the publication notebook first")

    prs = Presentation(str(src))
    S = list(prs.slides)                         # original numbering: S[0] is slide 1
    untouched = {n: etree.tostring(S[n - 1]._element) for n in (2, 3, 6, 8, 10, 18)}
    old_notes = {i + 1: notes_text(s) for i, s in enumerate(S)}

    # ---- 1. Title: notes only -----------------------------------------------------------
    edit_notes(S[0], ("739 of 2,644", "740 of 2,648"))

    # ---- 4. Dataset: Cornelis shown within LOVD -----------------------------------------
    s4 = S[3]
    takeaway(s4, "The dataset: 3,460 curated ABCA4 missense variants from three sources.", h=0.46)
    fill(one(s4, "sources").text_frame, [
        P(T("gnomAD", 13, True), T(": population variation database. Source of 1,743 of the 1,803 benign labels.", 13), after=8),
        P(T("ClinVar", 13, True), T(": clinical submissions. All 812 VUS come from here.", 13), after=8),
        P(T("LOVD", 13, True), T(": locus-specific disease-variant database. Includes 51 variants reclassified by "
                                  "Cornelis et al. 2023, whose curation was drawn from ABCA4-LOVD.", 13), after=0)])
    replace_chart(s4, "sources_chart", ["gnomAD", "ClinVar", "LOVD (incl. Cornelis)"],
                  [("Benign", (1743, 26, 34)), ("Pathogenic", (0, 577, 268)), ("VUS", (0, 812, 0))])
    fill(one(s4, "filters").text_frame, [
        P(T("3,915 → −455 COSMIC → ", 11, False, MID), T("3,460", 11, True, DARK),
          T(" → −812 VUS → ", 11, False, MID), T("2,648 analysed", 11, True, DARK), after=0)])
    edit_notes(s4,
               ("I removed four variants that AlphaMissense did not score and 455 COSMIC variants",
                "I removed 455 COSMIC variants"),
               ("That left 3,456 curated variants from gnomAD, ClinVar, LOVD and Cornelis et al.",
                "That left 3,460 curated variants from gnomAD, ClinVar and LOVD. The Cornelis et al. "
                "classifications were drawn from ABCA4-LOVD, so I count them with LOVD."),
               ("2,644 labelled variants: 841 pathogenic", "2,648 labelled variants: 845 pathogenic"))

    # ---- 5. Predictors: ambiguous band now counted as not pathogenic ---------------------
    s5 = S[4]
    # One paragraph, so the box keeps three lines of text where it can.
    last = one(s5, "am_out").text_frame.paragraphs[-1]
    last.runs[0].text = "0.34 to 0.564 = ambiguous, counted as not pathogenic"
    for r in last.runs[1:]:
        r._r.getparent().remove(r._r)
    stat = one(s5, "stat").text_frame.paragraphs[0]
    for r in stat.runs:
        r.text = r.text.replace("2,644", "2,648")
    edit_notes(s5, ("2,644", "2,648"))

    # ---- 7. Why this aim: contingency grid, each cell split by reference label ------------
    s7 = S[6]
    remove_named(s7, "bigstat", "bullets", "split_esm", "split_am", "am_label")
    gx, gy, cw, chh = 1.6, 2.35, 1.55, 0.95
    textbox(s7, gx, gy - 0.55, 2 * cw + 0.1, 0.3, [P(T("AlphaMissense says…", 12, True, TEAL_D), after=0, align=PP_ALIGN.CENTER)], name="colhdr", inset=0)
    textbox(s7, gx, gy - 0.27, cw, 0.25, [P(T("pathogenic", 11, False, MID), after=0, align=PP_ALIGN.CENTER)], name="c1", inset=0)
    textbox(s7, gx + cw + 0.1, gy - 0.27, cw, 0.25, [P(T("benign", 11, False, MID), after=0, align=PP_ALIGN.CENTER)], name="c2", inset=0)
    textbox(s7, 0.2, gy + 0.05, 1.35, 0.8, [P(T("ESM1b says…", 12, True, AMBER_D), after=2, align=PP_ALIGN.RIGHT),
                                           P(T("pathogenic", 11, False, MID), after=0, align=PP_ALIGN.RIGHT)], name="r1", inset=0.02)
    textbox(s7, 0.2, gy + chh + 0.35, 1.35, 0.4, [P(T("benign", 11, False, MID), after=0, align=PP_ALIGN.RIGHT)], name="r2", inset=0.02)
    # Counts: labelled cohort (2,648), by call and by reference label.
    for r_, c_, num, lab, split, col, fc in [
            (0, 0, "784", "both: pathogenic", "498 P · 286 B", LIGHT, DARK),
            (0, 1, "658", "ESM1b only", "188 P · 470 B", AMBER, DARK),
            (1, 0, "82", "AlphaMissense only", "40 P · 42 B", TEAL, "FFFFFF"),
            (1, 1, "1,124", "both: benign", "119 P · 1,005 B", LIGHT, DARK)]:
        card(s7, gx + c_ * (cw + 0.1), gy + r_ * (chh + 0.1), cw, chh, col,
             [P(T(num, 20, True, fc), after=0, align=PP_ALIGN.CENTER),
              P(T(lab, 9, False, fc), after=0, align=PP_ALIGN.CENTER),
              P(T(split, 9, True, fc), after=0, align=PP_ALIGN.CENTER)], name=f"cell{r_}{c_}", inset=0.03)
    textbox(s7, 5.05, 1.9, 4.61, 2.7, [
        P(T("740 of 2,648 labelled variants (28%) get exactly one pathogenic call.", 13, True), after=8),
        P(T("Each cell shows the reference labels: P pathogenic, B benign.", 13), after=8),
        P(T("Most disagreements are ESM1b-only, 658 against 82.", 13), after=8),
        P(T("The labels are not ground truth. 1,743 of the 1,803 benign labels come from gnomAD, "
            "and AlphaMissense uses population data.", 13), after=0),
    ], name="bullets")
    textbox(s7, 0.34, 4.72, 9.32, 0.3, [P(T("Published cutoffs: AlphaMissense ≥ 0.564 (ambiguous band counted as not pathogenic), ESM1b ≤ −7.5.",
                                           10, False, MID), after=0)], name="caption")
    set_notes(s7, """
The two predictors disagree on 740 of the 2,648 labelled variants, 28%. The split is uneven: 658 are called pathogenic by ESM1b only, and 82 by AlphaMissense only. Each cell also shows the reference labels. Of the 82 AlphaMissense-only variants, 40 are labelled pathogenic and 42 benign; of the 658 ESM1b-only variants, 188 are labelled pathogenic and 470 benign.

Those labels are not ground truth. Nearly all the benign labels come from gnomAD, a population database, and AlphaMissense uses population data. So disagreement alone cannot tell us which call is correct. Instead I ask what kind of variant ends up on each side.
""")

    # ---- 9. Methodology: modelling only ---------------------------------------------------
    s9 = S[8]
    remove_named(s9, "h_cohort", "flow0", "flow1", "flow2", "flow3", "Right Arrow 148",
                 "Right Arrow 150", "Right Arrow 152", "split")
    move(one(s9, "h_model"), y=1.22)
    top, hh = 1.6, 1.62
    for nm, x in (("wf0", None), ("wf1", None), ("wf2", None)):
        move(one(s9, nm), y=top, h=hh)
    for nm in ("Right Arrow 157", "Right Arrow 159", "Right Arrow 161"):
        move(one(s9, nm), y=top + hh / 2 - 0.14)
    wf0 = one(s9, "wf0").text_frame.paragraphs
    for p in wf0:
        for r in p.runs:
            r.text = r.text.replace("131 properties → 5,", "131 candidate features → 5,")
    vh, vgap = 0.36, 0.06
    for i, nm in enumerate(("val0", "val1", "val2")):
        move(one(s9, nm), y=top + i * (vh + vgap), h=vh)
    val3 = copy.deepcopy(one(s9, "val2")._element)
    # A copied shape keeps its source's id; PowerPoint treats duplicate ids as damage to repair.
    val3.find(".//" + qn("p:cNvPr")).set("id", str(s9.shapes._next_shape_id))
    one(s9, "val2")._element.addnext(val3)
    v3 = [sh for sh in s9.shapes if sh._element is val3][0]
    v3.name = "val3"
    move(v3, y=top + 3 * (vh + vgap), h=vh)
    v3.text_frame.paragraphs[0].runs[0].text = "Ablation: drop each feature"
    for r in v3.text_frame.paragraphs[0].runs[1:]:
        r._r.getparent().remove(r._r)
    textbox(s9, 0.34, 3.45, 9.32, 1.0, [
        P(T("Held-out checks beyond ROC-AUC: ", 12, True), T("balanced accuracy, precision and MCC at a probability of 0.5, "
          "and SHAP values from the five fold models, each on the positions it never saw.", 12), after=6),
        P(T("Modelled: ", 12, True), T("237 disagreements from outside gnomAD, at 190 positions; 28 positions carry an "
          "AlphaMissense-only variant.", 12), after=0)], name="extras")
    set_notes(s9, """
I selected five features, one per hypothesised mechanism, without using the outcome. The model is an L2-penalised logistic regression, with AlphaMissense-only as the outcome of interest.

Every check counts protein positions, because variants at the same position share most of their properties. I used nested cross-validation grouped by position, 1,000 position-level bootstrap resamples, 200 label permutations, and ablation, where each feature is removed in turn and the model refitted. Beyond ROC-AUC, I report balanced accuracy, precision and MCC on held-out positions, and SHAP values from the cross-validation models.

The model uses 237 disagreements from outside gnomAD, at 190 positions. Only 28 of those positions carry an AlphaMissense-only variant, which is what limits the number of features.
""")

    # ---- 12. Both tools against the labels (absorbs the deleted ESM1b slide) -------------
    s12 = S[11]
    set_title(s12, "How do the two tools compare with the labels?")
    replace_chart(s12, "chart", ["Recall", "Specificity", "Precision"],
                  [("AlphaMissense", (0.637, 0.818, 0.621)), ("ESM1b", (0.812, 0.581, 0.476))])
    set_notes(s12, """
These performance measures are context rather than the main result. On the 2,648 labelled variants, ESM1b has 81% recall, 58% specificity, 48% precision and an MCC of 0.37. It calls 1,442 variants pathogenic, including 756 labelled benign. AlphaMissense has 64% recall, 82% specificity, 62% precision and an MCC of 0.45. It flags fewer labelled benign variants but misses more labelled pathogenic ones.

This is not a fair head-to-head test. 97% of the benign labels, 1,743 of 1,803, come from gnomAD, a population database, and AlphaMissense itself uses population information. That overlap makes the specificity comparison hard to read on its own.
""")

    # ---- 13. Confusion matrices: labels against each tool ---------------------------------
    s13 = S[12]
    remove_named(s13, "colhdr", "c1", "c2", "r1", "r2", "cell00", "cell01", "cell10", "cell11", "text")
    set_title(s13, "Each tool against the reference labels")
    takeaway(s13, "AlphaMissense misses more labelled-pathogenic variants; ESM1b flags more labelled-benign ones.")
    rows = ["labelled pathogenic (845)", "labelled benign (1,803)"]
    cols = ["called pathogenic", "called benign"]
    matrix(s13, 0.2, 1.85, "AlphaMissense", TEAL_D,
           [[("538", "correct", TEAL_T, DARK), ("307", "missed", LIGHT, DARK)],
            [("328", "false alarm", LIGHT, DARK), ("1,475", "correct", TEAL_T, DARK)]], rows, cols, "am")
    matrix(s13, 4.95, 1.85, "ESM1b", AMBER_D,
           [[("686", "correct", AMBER_T, DARK), ("159", "missed", LIGHT, DARK)],
            [("756", "false alarm", LIGHT, DARK), ("1,047", "correct", AMBER_T, DARK)]], rows, cols, "esm")
    textbox(s13, 1.35, 3.95, 2.7, 0.3, [P(T("recall 64% · specificity 82% · MCC 0.45", 10, True, TEAL_D), after=0, align=PP_ALIGN.CENTER)], name="am_stats", inset=0)
    textbox(s13, 6.1, 3.95, 2.7, 0.3, [P(T("recall 81% · specificity 58% · MCC 0.37", 10, True, AMBER_D), after=0, align=PP_ALIGN.CENTER)], name="esm_stats", inset=0)
    textbox(s13, 0.34, 4.45, 9.32, 0.6, [P(T("2,648 labelled variants, published cutoffs. 1,743 of the 1,803 benign labels come from gnomAD, "
                                           "so these tables describe agreement with this dataset, not which tool is right.", 10, False, MID), after=0)],
            name="caption")
    set_notes(s13, """
These are the same 2,648 labelled variants, split by each tool's call. AlphaMissense calls 538 of the 845 labelled-pathogenic variants pathogenic and misses 307. It raises 328 false alarms among the 1,803 labelled-benign variants. ESM1b finds more of the pathogenic ones, 686, and misses 159, but raises 756 false alarms.

So the two tools fail in opposite ways. Again, the benign labels mostly come from gnomAD, so these tables describe agreement with this dataset rather than which tool is right.
""")

    # ---- 14. Model performance: metrics beyond ROC-AUC, and held-out SHAP ----------------
    s14 = S[13]
    remove_named(s14, "highlight", "fhdr", "Connector 179", "axl", "axr", "fcap",
                 *[f"{k}{i}" for i in range(5) for k in ("flab", "dot", "fver")],
                 "Connector 181", "Connector 185", "Connector 189", "Connector 193", "Connector 197")
    set_title(s14, "Model performance and what drives each call")
    takeaway(s14, "The five-feature model predicts the direction of disagreement on held-out positions; destabilisation carries most of it.")
    auc, perm = one(s14, "auc"), one(s14, "perm")
    move(auc, x=0.34, y=1.9, w=3.1, h=1.0)
    fill(auc.text_frame, [P(T("0.75", 26, True, TEAL_D), T("  ROC-AUC", 12, True, TEAL_D), after=2),
                          P(T("± 0.11 across 5 outer folds; nested CV grouped by position.", 11), after=0)],
         MSO_ANCHOR.TOP)
    card(s14, 0.34, 3.0, 3.1, 1.12, LIGHT, [
        P(T("Held-out calls at 0.5", 11, True), after=2),
        P(T("Balanced accuracy 0.70 · MCC 0.32", 11), after=2),
        P(T("Precision 0.33 · average precision 0.48", 11), after=2),
        P(T("(chance: 0.5, 0, and 0.17 for both precisions)", 10, False, MID), after=0)],
        anchor=MSO_ANCHOR.TOP, name="metrics")
    move(perm, x=0.34, y=4.22, w=3.1, h=0.85)
    fill(perm.text_frame, [P(T("0 / 200", 20, True, "1A56B8"), T("  shuffles", 12, True, "1A56B8"), after=2),
                           P(T("Permutation test: shuffled labels never matched it (p < 0.005).", 10), after=0)],
         MSO_ANCHOR.TOP)
    # Drawn into a temporary folder: the image lives inside the deck, not beside it.
    import tempfile
    picture(s14, slide_shap_png(tempfile.mkdtemp()), 3.6, 1.8, 6.06, 3.35, "shap")
    set_notes(s14, """
This slide uses the 237 variants at 190 positions. First, the whole five-feature model. On held-out positions it reaches an ROC-AUC of 0.75, plus or minus 0.11. None of 200 permutations reached that value, so p is below 0.005. Beyond ROC-AUC, at a probability of 0.5 the model finds 27 of the 40 AlphaMissense-only variants and leaves 143 of the 197 ESM1b-only variants alone: balanced accuracy 0.70 and MCC 0.32. Precision is only 0.33, because one variant in six is AlphaMissense-only, but that is still twice the chance level.

On the right are SHAP values from the five cross-validation models, each on the positions it never saw. Each dot is a variant. Destabilisation dominates: more destabilising variants are pushed towards the AlphaMissense side, which is the prediction, and its bootstrap interval excludes zero. The other four properties are not confirmed, so I read no direction from them. For a linear model SHAP restates the coefficients, so it adds no evidence of its own.

Keeping the ambiguous band made this harder than before: on the earlier cohort of 131 the ROC-AUC was 0.82. The verdicts are the same in both. Grouping the cross-validation by blocks of 31 neighbouring residues lowers ROC-AUC by 0.03, inside the margin set beforehand.
""")

    # ---- 15. ECD1: new cohort, and ECD1 as a feature --------------------------------------
    s15 = S[14]
    replace_chart(s15, "chart", ["ECD1", "ECD2", "NBD1", "NBD2", "All other regions"],
                  [("% positions", (44.2, 7.4, 5.9, 5.6, 0.0))])
    fill(one(s15, "text").text_frame, [
        P(T("44.2% of ECD1's positions have an AlphaMissense-only variant, compared with 3.6% elsewhere "
            "(about 21 times the odds).", 12), bullet=True, after=5),
        P(T("ECD2, the other large lumenal domain, is 7.4%.", 12), bullet=True, after=5),
        P(T("Added as a feature, ECD1 lifts held-out ROC-AUC from 0.75 to 0.91. Each fold, choosing a region "
            "from its own training data, picks ECD1. AlphaFold confidence barely changes it.", 12), bullet=True, after=5),
        P(T("Found after the main analysis, so it needs a test planned in advance.", 12, True), bullet=True, after=0)])
    for nm, txt in (("mECD1", "ECD1 · 44.2%"), ("mECD2", "ECD2 · 7.4%")):
        p = one(s15, nm).text_frame.paragraphs[0]
        p.runs[0].text = txt
        for r in p.runs[1:]:
            r._r.getparent().remove(r._r)
    cap = one(s15, "caption").text_frame.paragraphs[0]
    cap.runs[0].text = "% of each region's positions with an AlphaMissense-only variant (190 positions). UniProt P78363."
    for r in cap.runs[1:]:
        r._r.getparent().remove(r._r)
    set_notes(s15, """
This observation is exploratory, made after the main analysis, and it is counted in positions. 23 of the 28 AlphaMissense-only positions are in ECD1. That is 44.2% of ECD1's 52 positions, compared with 3.6% of the other 138; ECD2 is 7.4%.

My supervisor asked me to add ECD1 as a feature and retrain. It lifts held-out ROC-AUC from 0.75 to 0.91. That number is optimistic, because I chose ECD1 after seeing these outcomes. So each fold also chose a region from its own training data, and all five chose ECD1. Allowing for AlphaFold's confidence barely changes the ECD1 effect. It still needs a test planned in advance.
""")

    # ---- 16. Every selected feature against each tool's score -----------------------------
    s16 = S[15]
    remove_named(s16, "chart", "text", "caption")
    set_title(s16, "How closely each property tracks each tool's score")
    takeaway(s16, "Stability, conservation and packing track AlphaMissense's score more closely than ESM1b's; two properties track neither.")
    # A table, not a bar chart: negative correlations must show their sign in every viewer, and
    # LibreOffice drew python-pptx's negative bars as positive with the minus sign dropped.
    G = TEAL_D
    rows16 = [[("Property", True, DARK), ("ρ with AlphaMissense", True, TEAL_D), ("ρ with ESM1b", True, AMBER_D),
               ("Difference, 95% CI", True, DARK), ("Tracks more closely", True, DARK)]]
    for lab, am, esm, diff, lo, hi, closer in [
            ("Destabilising (DDmut)", -0.472, -0.382, -0.090, -0.122, -0.057, "AlphaMissense"),
            ("Conservation (ConSurf)", -0.716, -0.659, -0.057, -0.083, -0.032, "AlphaMissense"),
            ("Constraint (MTR)", 0.041, 0.001, 0.040, 0.007, 0.078, "neither (both near 0)"),
            ("Packing (HH:1.50)", 0.390, 0.333, 0.057, 0.023, 0.088, "AlphaMissense"),
            ("Charge change (ΔpI)", 0.025, -0.047, 0.072, 0.044, 0.100, "neither (both near 0)"),
            ("H-bond change", 0.090, 0.073, 0.016, -0.015, 0.047, "no clear difference"),
            ("Disorder (IUPred)", -0.187, -0.189, 0.003, -0.029, 0.036, "no clear difference"),
            ("Substitution (DeMaSk)", -0.414, -0.384, -0.030, -0.061, 0.000, "no clear difference")]:
        f = lambda v: f"{v:+.2f}".replace("-", "−")                     # noqa: E731
        clear = (lo > 0) == (hi > 0) and lo != 0 and hi != 0
        rows16.append([(lab, False, DARK), (f(am), False, DARK), (f(esm), False, DARK),
                       (f"{f(diff)}  [{f(lo)}, {f(hi)}]", clear, DARK),
                       (closer, closer == "AlphaMissense", TEAL_D if closer == "AlphaMissense" else MID)])
    table(s16, 0.34, 1.82, [2.2, 1.75, 1.25, 2.12, 2.0], 0.3, rows16, name="table")
    textbox(s16, 0.34, 4.58, 9.32, 0.62, [
        P(T("Spearman ρ, 2,648 labelled variants; ESM1b's score flipped so higher means more pathogenic for both. Negative ρ for "
            "DDmut and ConSurf comes from their scales: low means destabilising and conserved. Bold: interval clear of zero. "
            "Stability + packing explain 9.9 percentage points more of AlphaMissense's scores than ESM1b's (R², 95% CI 6.8 to 13.2).",
            9, False, MID), after=0)], name="caption")
    set_notes(s16, """
My supervisor asked for every property the model uses to be correlated with both tools' scores. This uses all 2,648 labelled variants, including those the tools agree on. ESM1b's score is flipped, so for both tools a higher score means more pathogenic.

Stability, conservation and packing track AlphaMissense's score more closely than ESM1b's, and the gap is clear of zero. The negative bars for stability and conservation are just their scales: a low DDmut means destabilising, and a low ConSurf means conserved. Two properties, regional constraint and charge change, barely correlate with either tool. They stay in the model because I chose features without looking at the scores that define the outcome.

This describes the scores. It does not show that AlphaMissense uses structure.
""")

    # ---- 17. Findings -----------------------------------------------------------------------
    s17 = S[16]
    fill(one(s17, "col_findings").text_frame, [
        P(T("Findings", 16, True, TEAL_D), after=8),
        P(T("The five-feature model predicts the direction of disagreement: ROC-AUC 0.75 on held-out positions "
            "(permutation p < 0.005), balanced accuracy 0.70.", 12), bullet=True, after=6),
        P(T("Destabilisation: direction supported, and the one feature the model can't do without (ablation).", 12), bullet=True, after=6),
        P(T("Stability, conservation and packing track AlphaMissense's score more closely than ESM1b's.", 12), bullet=True, after=8),
        P(T("Exploratory (post hoc)", 12, True, AMBER_D), after=4),
        P(T("23 of the 28 AlphaMissense-only positions are in ECD1; as a feature it lifts ROC-AUC to 0.91. "
            "It needs a test planned in advance.", 12), bullet=True, after=0)], MSO_ANCHOR.TOP, inset=0.14)
    fill(one(s17, "col_questions").text_frame, [
        P(T("Questions for discussion", 16, True, "1A56B8"), after=8),
        P(T("Is the 658 vs 82 asymmetry about the variants, or about ESM1b's −7.5 cutoff for ABCA4?", 12), bullet=True, after=6),
        P(T("What can 237 variants at 190 positions support, when only 28 positions carry an AlphaMissense-only "
            "variant? The effect size ranges from 0.39 to 1.16.", 12), bullet=True, after=6),
        P(T("What does the gap in how stability and packing track the two scores mean?", 12), bullet=True, after=6),
        P(T("Why ECD1 and not ECD2?", 12), bullet=True, after=0)], MSO_ANCHOR.TOP, inset=0.14)
    set_notes(s17, """
The findings are on the left. The five-feature model predicts the direction of disagreement, with an ROC-AUC of 0.75 on held-out positions and a balanced accuracy of 0.70. Destabilisation is the one confirmed property, and the ablation shows it is the one the model can't do without. Stability, conservation and packing track AlphaMissense's score more closely than ESM1b's. The ECD1 clustering is exploratory only. The questions I would like to discuss are on the right.
""")

    # ---- 19. Backup: robustness of destabilisation -----------------------------------------
    s19 = S[18]
    x0, per_unit = 3566813, 1402932          # EMU at 0, EMU per unit, measured from the v16 slide
    rows19 = [(0.67, 0.11, 1.66), (0.58, 0.12, 1.46), (0.69, 0.09, 1.47), (0.64, 0.07, 1.31),
              (0.70, 0.06, 1.34), (0.80, 0.11, 1.72), (0.39, 0.04, 0.82), (1.16, 0.60, 1.73)]
    conns = ["Connector 4", "Connector 8", "Connector 12", "Connector 16", "Connector 20",
             "Connector 24", "Connector 28", "Connector 32"]
    for i, (m_, lo, hi) in enumerate(rows19):
        ln = one(s19, conns[i])
        ln.begin_x, ln.end_x = Emu(int(x0 + lo * per_unit)), Emu(int(x0 + hi * per_unit))
        dot = one(s19, f"bdot{i}")
        dot.left = Emu(int(x0 + m_ * per_unit - dot.width / 2))
        p = one(s19, f"bval{i}").text_frame.paragraphs[0]
        p.runs[0].text = f"{m_:.2f} [{lo:.2f}, {hi:.2f}]"
        for r in p.runs[1:]:
            r._r.getparent().remove(r._r)
    bcap = one(s19, "bcap").text_frame.paragraphs[0]
    bcap.runs[0].text = ("Destabilising change (DDmut, sign flipped so positive means the AlphaMissense direction): "
                         "bootstrap mean and 95% CI, 1,000 position resamples. Every interval excludes zero.")
    for r in bcap.runs[1:]:
        r._r.getparent().remove(r._r)
    set_notes(s19, """
The direction of the destabilisation association held in every check: five ESM1b cutoffs, the feature swap, a stronger penalty and the Firth fit. Every interval excludes zero. The estimated size varies from 0.39 to 1.16, so the evidence supports the direction rather than the magnitude.
""")

    # ---- New slides: ablation (after 14) and graph signatures (backup, at the end) ---------
    layout_body, layout_title_only = S[11].slide_layout, S[18].slide_layout
    abl = prs.slides.add_slide(layout_body)
    set_title(abl, "What each property adds: ablation")
    takeaway(abl, "Only destabilisation carries the model: without it, ROC-AUC falls in all five held-out folds.")
    # Drawn with shapes, not a native chart, so negative changes show their sign in every viewer.
    # Bars are the mean change over the five folds; dots are the five folds (abca4_core.ablation).
    lo_v, hi_v, px0, pw = -0.40, 0.07, 2.45, 2.85
    X = lambda v: px0 + (v - lo_v) / (hi_v - lo_v) * pw        # noqa: E731
    abl_rows = [("Destabilising (DDmut)", -0.181, [-0.097, -0.362, -0.176, -0.112, -0.157], BLUE),
                ("Constraint (MTR)", -0.003, [-0.003, 0.047, 0.000, -0.038, -0.022], GREY),
                ("Packing (HH:1.50)", -0.002, [0.038, -0.022, -0.003, -0.016, -0.006], GREY),
                ("Conservation (ConSurf)", 0.013, [0.006, 0.003, 0.003, 0.000, 0.054], GREY),
                ("Charge change (ΔpI)", 0.019, [0.041, -0.003, 0.029, -0.016, 0.045], GREY)]
    ry, rh = 1.95, 0.52
    line(abl, X(0), ry - 0.08, X(0), ry + len(abl_rows) * rh - 0.05, color=MID, width=1, dash=True, name="zero")
    for i, (lab, m_, folds, col) in enumerate(abl_rows):
        yc = ry + i * rh + rh / 2 - 0.05
        textbox(abl, 0.2, yc - 0.18, 2.2, 0.36, [P(T(lab, 11, col == BLUE), after=0, align=PP_ALIGN.RIGHT)],
                anchor=MSO_ANCHOR.MIDDLE, name=f"alab{i}", inset=0)
        x_a, x_b = sorted((X(0), X(m_)))
        card(abl, x_a, yc - 0.11, max(x_b - x_a, 0.02), 0.22, col, shape=MSO_SHAPE.RECTANGLE, name=f"abar{i}")
        for k, d in enumerate(folds):
            card(abl, X(d) - 0.04, yc - 0.04, 0.08, 0.08, DARK, shape=MSO_SHAPE.OVAL, name=f"afold{i}{k}")
        txt = f"{m_:+.3f}".replace("-", "−")
        textbox(abl, X(0.07) + 0.02, yc - 0.13, 0.62, 0.26, [P(T(txt, 10, True, DARK), after=0)],
                anchor=MSO_ANCHOR.MIDDLE, name=f"aval{i}", inset=0)
    axis_y = ry + len(abl_rows) * rh - 0.02
    textbox(abl, X(0) - 1.6, axis_y, 1.55, 0.25, [P(T("← lower without it", 10, False, MID), after=0, align=PP_ALIGN.RIGHT)], name="axl", inset=0)
    textbox(abl, X(0) + 0.05, axis_y, 1.0, 0.25, [P(T("higher →", 10, False, MID), after=0)], name="axr", inset=0)
    textbox(abl, 6.05, 1.85, 3.61, 2.95, [
        P(T("Each property is removed in turn, the model refitted, and tested on the same five held-out folds.", 12), bullet=True, after=6),
        P(T("Rule set in advance: removal costs discrimination if ROC-AUC falls by at least 0.02 on average and in "
            "at least 4 of 5 folds.", 12), bullet=True, after=6),
        P(T("Destabilisation: −0.18, lower in 5 of 5 folds.", 12, True), bullet=True, after=6),
        P(T("The other four change it by 0.02 or less; none meets the rule.", 12), bullet=True, after=6),
        P(T("Ablation measures what each chosen property adds. It did not choose them.", 12, False, MID), bullet=True, after=0)],
        name="text")
    textbox(abl, 0.34, 4.85, 9.32, 0.3, [P(T("Change in held-out ROC-AUC when the property is removed: bar = mean of the five folds, dots = each fold (full model 0.75). 237 variants.",
                                           10, False, MID), after=0)], name="caption")
    set_notes(abl, """
Ablation asks what each property adds. I removed each one in turn, refitted the model and tested it on the same five held-out folds. The rule was fixed beforehand: removing a property counts as costing discrimination only if ROC-AUC falls by at least 0.02 on average and falls in at least four of the five folds.

Only destabilisation meets it. Without it, ROC-AUC falls by 0.18, and it falls in every fold. The other four change it by 0.02 or less. Removing conservation or charge change even improves it slightly. Ablation measures what each chosen property adds; the properties themselves were chosen without looking at the outcome.
""")

    graph = prs.slides.add_slide(layout_title_only)
    set_title(graph, "Backup: graph-based packing signatures")
    picture(graph, GRAPH_PNG, 0.34, 1.3, 9.32, 3.3, "graph")
    textbox(graph, 0.34, 4.7, 9.32, 0.45, [P(T("Spearman ρ of the HH, PP and HP graph signatures at every distance cutoff, 2,648 variants. "
                                             "All 66 correlate more strongly with AlphaMissense's score than ESM1b's; HH:1.50, the one in the model, "
                                             "is the weakest of the HH series. Point values only.", 10, False, MID), after=0)], name="caption")
    set_notes(graph, """
Backup, for questions. My supervisor asked about graph-based burial signatures. These are the hydrophobic, polar and mixed contact counts at every distance from 1.5 to 12 ångström. Every one correlates more strongly with AlphaMissense's score than with ESM1b's, by 0.04 to 0.10. The model uses HH at 1.5 ångström, the weakest of its series, because the feature selection picked it without looking at the outcome.
""")

    # ---- Slide order: delete 11, ablation after 14, graph backup last ----------------------
    lst = prs.slides._sldIdLst
    ids = list(lst)
    # ids: 19 originals then ablation, graph
    orig, abl_id, graph_id = ids[:19], ids[19], ids[20]
    rid11 = orig[10].get(qn("r:id"))
    lst.remove(orig[10])
    prs.part.drop_rel(rid11)
    lst.remove(abl_id)
    orig[13].addnext(abl_id)                  # after the old slide 14

    # ---- Checks, then save ------------------------------------------------------------------
    for n, xml in untouched.items():
        assert etree.tostring(S[n - 1]._element) == xml, f"slide {n} changed but should not have"
    prs.save(str(out))
    assert sha256(src) == SOURCE_SHA256, "the source deck changed during the run"

    new = Presentation(str(out))
    report = [f"{out.name}: {len(new.slides)} slides"]
    for i, s in enumerate(new.slides, 1):
        t = next((sh.text_frame.text for sh in s.placeholders
                  if sh.placeholder_format.type in (PH.TITLE, PH.CENTER_TITLE)), "")
        report.append(f"  {i:>2}. {t.strip()}")
    print("\n".join(report))

    # Notes diff for the user, who rewrote most notes by hand.
    import difflib
    diff_path = out.with_suffix(".notes_diff.txt")
    lines = []
    for n in sorted(old_notes):
        if n == 11:
            lines.append("=== slide 11 (ESM1b performance) deleted; its facts moved to the comparison slide ===\n")
            continue
        new_text = notes_text(S[n - 1])
        if new_text != old_notes[n]:
            lines.append(f"=== original slide {n} ===\n")
            lines += difflib.unified_diff(old_notes[n].splitlines(True), new_text.splitlines(True),
                                          "before", "after", n=0)
            lines.append("\n")
    diff_path.write_text("".join(lines))
    print(f"notes diff: {diff_path}")


if __name__ == "__main__":
    main()
