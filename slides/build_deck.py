"""Build the BIOX7011 presentation from the supervisor's slide template.

AUDIENCE. SCMB at UQ, mostly honours, masters and PhD students (2026-09-27). Standard molecular
biology and statistics terms are used without definition; only project-specific ideas are explained.

    python slides/build_deck.py TEMPLATE.pptx OUTPUT.pptx

The template is not in the repo (slide 18 carries a team photo); the working copy is
~/Downloads/ABCA4_ESMvsAM_Matthew.pptx. The script never overwrites an existing output file.
Slide 18 (Acknowledgement) keeps the template's text and adds one line (Ms. Diya Choudhary).

Needs python-pptx (installed in the project environment but not in requirements.txt, because
nothing in the analysis or CI uses it).

SPEAKER NOTES (2026-09-27): three sections per slide. SAY is plain read-aloud sentences; CUES are
presentation cues (Q, Point, State, Limit, Next, Denominator, only where useful); BACKUP is for
questions and is not part of the talk. SAY and CUES carry the same content and figures.

NUMBERS ARE TRANSCRIBED, NOT COMPUTED. Every figure on the slides and in the speaker notes was
rechecked on 2026-09-25, for the cohort redefined on 2026-09-24, against reference_fingerprint.json,
the executed publication notebook, analysis_plan.md, or a fresh abca4_core computation. If any result changes, re-check the numbers
here before rebuilding: prose copies of numbers are this project's most frequent source of drift.

WHAT THIS REPRODUCES. ABCA4_ESMvsAM_Matthew_v5.pptx including the edits made to it by hand in
PowerPoint (saved 2026-09-22 15:25), which are folded in here and marked "hand edit, v5": bold
supervisor names (slide 1), raised titles (slides 2, 6, 10), "the visual cycle" (slide 3),
"one-nucleotide", Benign on its own line and the lab-testing line removed (slide 4), no subtitle
(slide 8), and Ms. Diya Choudhary added (slide 18). Edit this script, not the deck, so a rebuild
keeps every change.

QA: validate the output, render it with LibreOffice (soffice --headless --convert-to pdf) and
look at every slide. slides/qa_render.py is a rough fallback renderer for machines without
LibreOffice; it approximates PowerPoint's text layout and is not a substitute.
"""
import sys
import copy
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.oxml.ns import qn
from lxml import etree

from pathlib import Path

if len(sys.argv) != 3:
    sys.exit("usage: python slides/build_deck.py TEMPLATE.pptx OUTPUT.pptx")
SRC, OUT = sys.argv[1], sys.argv[2]
if Path(OUT).exists():
    sys.exit(f"{OUT} already exists; choose a new name (decks are versioned, never overwritten)")

# Template (Google "Simple Light") theme colours
TEAL, AMBER, GREY, BLUE = "0097A7", "FFAB40", "78909C", "4285F4"
DARK, MID, LIGHT = "212121", "595959", "EEEEEE"
TEAL_T, AMBER_T, BLUE_T = "E0F4F6", "FFF3E0", "E8F0FE"   # light tints of theme accents
FONT = "Arial"

prs = Presentation(SRC)
S = prs.slides
LAYOUT_BOXES = []   # (slide_no, name, x, y, w, h, paras) for the QA renderer


def rgb(h):
    return RGBColor.from_string(h)


def style_run(run, size, bold=False, color=DARK, italic=False):
    f = run.font
    f.size, f.bold, f.italic, f.name = Pt(size), bold, italic, FONT
    f.color.rgb = rgb(color)


def set_bullet(p, on, char="•"):
    pPr = p._p.get_or_add_pPr()
    for tag in ("a:buNone", "a:buChar", "a:buAutoNum", "a:buFont"):
        for el in pPr.findall(qn(tag)):
            pPr.remove(el)
    if on:
        pPr.set("marL", str(Emu(Inches(0.22))))
        pPr.set("indent", str(-Emu(Inches(0.18))))
        f = etree.SubElement(pPr, qn("a:buFont")); f.set("typeface", FONT)
        c = etree.SubElement(pPr, qn("a:buChar")); c.set("char", char)
    else:
        pPr.set("marL", "0"); pPr.set("indent", "0")
        etree.SubElement(pPr, qn("a:buNone"))


def fill(tf, paras, anchor=None, inset=0.08):
    """paras: list of dicts {runs:[(text, size, bold, color)], bullet, after, align}."""
    tf.word_wrap = True
    bp = tf._txBody.find(qn("a:bodyPr"))
    for side in ("lIns", "rIns"):
        bp.set(side, str(Emu(Inches(inset))))
    for side in ("tIns", "bIns"):
        bp.set(side, str(Emu(Inches(0.04))))
    for el in list(bp):                       # no autofit: we size boxes explicitly and check them
        if el.tag in (qn("a:normAutofit"), qn("a:spAutoFit"), qn("a:noAutofit")):
            bp.remove(el)
    etree.SubElement(bp, qn("a:noAutofit"))
    if anchor:
        tf.vertical_anchor = anchor
    # clear existing paragraphs
    for p in list(tf.paragraphs)[1:]:
        p._p.getparent().remove(p._p)
    first = tf.paragraphs[0]
    for r in list(first.runs):
        r._r.getparent().remove(r._r)
    for i, para in enumerate(paras):
        p = first if i == 0 else tf.add_paragraph()
        set_bullet(p, para.get("bullet", False))
        p.alignment = para.get("align", PP_ALIGN.LEFT)
        p.space_after = Pt(para.get("after", 4))
        p.space_before = Pt(0)
        p.line_spacing = 1.0
        for text, size, bold, color in para["runs"]:
            r = p.add_run(); r.text = text
            style_run(r, size, bold, color)
    return paras


def P(*runs, bullet=False, after=4, align=PP_ALIGN.LEFT):
    """P(("text", size, bold, colour), ...)"""
    return {"runs": list(runs),
            "bullet": bullet, "after": after, "align": align}


def T(text, size=14, bold=False, color=DARK):
    return (text, size, bold, color)


def textbox(slide_no, x, y, w, h, paras, anchor=MSO_ANCHOR.TOP, name="text", inset=0.08):
    sl = S[slide_no - 1]
    tb = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tb.name = name
    fill(tb.text_frame, paras, anchor, inset)
    LAYOUT_BOXES.append((slide_no, name, x, y, w, h, paras, inset, None))
    return tb


def card(slide_no, x, y, w, h, color, paras=None, anchor=MSO_ANCHOR.MIDDLE, name="card",
         shape=MSO_SHAPE.ROUNDED_RECTANGLE, line=None, inset=0.12):
    sl = S[slide_no - 1]
    sh = sl.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.name = name
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        sh.adjustments[0] = 0.08
    sh.fill.solid(); sh.fill.fore_color.rgb = rgb(color)
    if line:
        sh.line.color.rgb = rgb(line); sh.line.width = Pt(1)
    else:
        sh.line.fill.background()
    sh.shadow.inherit = False
    if paras:
        fill(sh.text_frame, paras, anchor, inset)
    LAYOUT_BOXES.append((slide_no, name, x, y, w, h, paras or [], inset, color))
    return sh


def arrow(slide_no, x, y, w, h, color=GREY):
    sl = S[slide_no - 1]
    sh = sl.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid(); sh.fill.fore_color.rgb = rgb(color); sh.line.fill.background()
    sh.shadow.inherit = False
    LAYOUT_BOXES.append((slide_no, "arrow", x, y, w, h, [], 0, color))
    return sh


def line(slide_no, x1, y1, x2, y2, color=DARK, width=1.0, dash=False):
    sl = S[slide_no - 1]
    c = sl.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = rgb(color); c.line.width = Pt(width)
    if dash:
        ln = c.line._get_or_add_ln()
        d = etree.SubElement(ln, qn("a:prstDash")); d.set("val", "dash")
    LAYOUT_BOXES.append((slide_no, "line", x1, y1, x2 - x1, y2 - y1, [], 0, color))
    return c


def placeholder(slide_no, ph_type):
    for sh in S[slide_no - 1].placeholders:
        if sh.placeholder_format.type == ph_type:
            return sh
    raise KeyError(ph_type)


def body(slide_no, paras, x=0.34, y=1.2, w=9.32, h=0.5, anchor=MSO_ANCHOR.TOP):
    """Reuse the template's body placeholder, resized, for the slide's takeaway text."""
    from pptx.enum.shapes import PP_PLACEHOLDER
    ph = placeholder(slide_no, PP_PLACEHOLDER.BODY)
    ph.left, ph.top, ph.width, ph.height = Inches(x), Inches(y), Inches(w), Inches(h)
    fill(ph.text_frame, paras, anchor)
    LAYOUT_BOXES.append((slide_no, "body", x, y, w, h, paras, 0.08, None))
    return ph


def takeaway(slide_no, text, h=0.5, y=1.18):
    return body(slide_no, [P(T(text, 16, True, DARK), after=0)], y=y, h=h)


def notes(slide_no, text):
    S[slide_no - 1].notes_slide.notes_text_frame.text = text.strip()


def style_chart(chart, legend=False):
    chart.font.name = FONT; chart.font.size = Pt(11); chart.font.color.rgb = rgb(MID)
    chart.has_legend = legend
    if legend:
        chart.legend.position = XL_LEGEND_POSITION.TOP
        chart.legend.include_in_layout = False
        chart.legend.font.size = Pt(11)


def bar_chart(slide_no, x, y, w, h, cats, series, colors, horizontal=False, fmt='0.00',
              maxv=None, legend=False, gap=60, label_size=11, name="chart"):
    cd = CategoryChartData(); cd.categories = cats
    for sname, vals in series:
        cd.add_series(sname, vals)
    kind = XL_CHART_TYPE.BAR_CLUSTERED if horizontal else XL_CHART_TYPE.COLUMN_CLUSTERED
    gf = S[slide_no - 1].shapes.add_chart(kind, Inches(x), Inches(y), Inches(w), Inches(h), cd)
    gf.name = name
    ch = gf.chart
    style_chart(ch, legend)
    ch.has_title = False          # suppress the automatic series-name title
    plot = ch.plots[0]
    plot.gap_width = gap
    if len(series) > 1:
        plot.overlap = -10
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.number_format, dl.number_format_is_linked = fmt, False
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    dl.font.size = Pt(label_size); dl.font.bold = True; dl.font.color.rgb = rgb(DARK)
    for s, col in zip(plot.series, colors):
        s.format.fill.solid(); s.format.fill.fore_color.rgb = rgb(col)
        s.format.line.fill.background()
    va = ch.value_axis
    va.has_major_gridlines = False
    va.visible = False
    va.minimum_scale = 0
    if maxv is not None:
        va.maximum_scale = maxv
    ca = ch.category_axis
    ca.tick_labels.font.size = Pt(11); ca.tick_labels.font.color.rgb = rgb(DARK)
    ca.format.line.color.rgb = rgb("BDBDBD")
    ca.has_major_gridlines = False
    if horizontal:
        ca.reverse_order = True          # first category at the top
        # reverse_order moves the value axis crossing; keep it at the minimum
    # Show every category label: renderers otherwise skip alternate labels when they judge
    # them crowded (seen on slide 15). Schema order puts tickLblSkip before noMultiLvlLbl.
    skip = etree.Element(qn("c:tickLblSkip")); skip.set("val", "1")
    nml = ca._element.find(qn("c:noMultiLvlLbl"))
    if nml is not None:
        nml.addprevious(skip)
    else:
        ca._element.append(skip)
    LAYOUT_BOXES.append((slide_no, name, x, y, w, h, [], 0, "CHART"))
    return ch


def stacked_bar(slide_no, x, y, w, h, cats, series, colors, name="chart"):
    """Horizontal stacked bars with counts on the segments and a legend on top."""
    cd = CategoryChartData(); cd.categories = cats
    for sname, vals in series:
        cd.add_series(sname, vals)
    gf = S[slide_no - 1].shapes.add_chart(XL_CHART_TYPE.BAR_STACKED, Inches(x), Inches(y), Inches(w), Inches(h), cd)
    gf.name = name
    ch = gf.chart
    style_chart(ch, legend=True)
    ch.has_title = False
    plot = ch.plots[0]
    plot.gap_width = 45; plot.overlap = 100
    for s, col in zip(plot.series, colors):
        s.format.fill.solid(); s.format.fill.fore_color.rgb = rgb(col)
        s.format.line.fill.background()
    va = ch.value_axis
    va.has_major_gridlines = False; va.visible = False; va.minimum_scale = 0
    ca = ch.category_axis
    ca.tick_labels.font.size = Pt(11); ca.tick_labels.font.color.rgb = rgb(DARK)
    ca.format.line.color.rgb = rgb("BDBDBD"); ca.reverse_order = True
    LAYOUT_BOXES.append((slide_no, name, x, y, w, h, [], 0, "CHART"))
    return ch


def set_title(slide_no, text):
    """Replace a template title's text, keeping the template's own run formatting."""
    ph = [sh for sh in S[slide_no - 1].placeholders
          if sh.placeholder_format.type in (PH.TITLE, PH.CENTER_TITLE)][0]
    para = ph.text_frame.paragraphs[0]
    for extra in list(ph.text_frame.paragraphs)[1:]:
        extra._p.getparent().remove(extra._p)
    runs = para.runs
    if not runs:                        # a freshly added slide's title has no run yet
        para.add_run().text = text
        return
    runs[0].text = text
    for r in runs[1:]:
        r._r.getparent().remove(r._r)


from pptx.enum.shapes import PP_PLACEHOLDER as PH

# ======================================================================================
# 1. Title
# ======================================================================================
t = placeholder(1, PH.CENTER_TITLE)
fill(t.text_frame, [P(T("What decides which AI tool calls an ABCA4 variant pathogenic?",
                        34, True, DARK), after=0)], MSO_ANCHOR.BOTTOM)
LAYOUT_BOXES.append((1, "title", 0.34, 0.81, 9.32, 2.24, [P(T("What decides which AI tool calls an ABCA4 variant pathogenic?", 34, True))], 0.08, None))
# Subtitle text kept from the template; supervisor names bold (hand edit, v5).
_sub = placeholder(1, PH.SUBTITLE).text_frame.paragraphs[2]
_run = _sub.runs[0]
assert _run.text == "Supervisors: Prof. David Ascher, Ms. Diya Choudhary", _run.text
_run.text = "Supervisors: "
_names = _sub.add_run(); _names.text = "Prof. David Ascher, Ms. Diya Choudhary"; _names.font.bold = True
notes(1, """
SAY
My project is supervised by Professor David Ascher and Ms Diya Choudhary. AlphaMissense and ESM1b are two variant effect predictors. In this dataset they disagree on 28% of labelled ABCA4 variants, 739 of 2,644. My question is whether, when they disagree, a variant's biophysical properties predict which one calls it pathogenic. This explains the disagreement. It does not establish which predictor is correct, because there is no large functional dataset for ABCA4.

CUES
Supervisors: Professor David Ascher, Ms Diya Choudhary
Q: When AlphaMissense and ESM1b (two variant effect predictors) disagree on ABCA4, do biophysical properties predict which one calls a variant pathogenic?
State: they disagree on 28% of labelled variants (739 of 2,644)
Limit: this explains the disagreement; it does not establish which predictor is correct (no large functional ABCA4 dataset)
""")

# ======================================================================================
# 2. Background (divider)
# ======================================================================================
# Subtitle removed: the supervisor asked for it to go (comments on v5, 2026-09-27).
st = placeholder(2, PH.SUBTITLE)
st._element.getparent().remove(st._element)
_t2 = placeholder(2, PH.CENTER_TITLE)                     # raised (hand edit, v5)
_t2.left, _t2.top, _t2.width, _t2.height = Emu(311700), Emu(348343), Emu(8520600), Emu(913946)
notes(2, """
""")

# ======================================================================================
# 3. ABCA4 Protein Biology — domain map from UniProt P78363
# ======================================================================================
takeaway(3, "ABCA4 is the transporter behind Stargardt disease.")
textbox(3, 0.34, 1.78, 9.32, 1.55, [
    P(T("2,273-residue ABC transporter in photoreceptor outer-segment disc membranes.", 14), bullet=True, after=6),
    P(T("Flips N-retinylidene-PE across the disc membrane, clearing a visual-cycle by-product; loss of function leads to lipofuscin build-up in the RPE.", 14),
      bullet=True, after=6),
    P(T("Autosomal recessive: biallelic variants cause Stargardt disease (STGD1), a progressive loss of central vision.", 14),
      bullet=True, after=0),
], name="bullets")

# Domain map: x from 0.6 to 9.4 inches across 2,273 residues
L, R, N = 0.6, 9.4, 2273
X = lambda pos: L + (pos - 1) / (N - 1) * (R - L)
BAR_Y, BAR_H = 3.95, 0.34
card(3, L, BAR_Y, R - L, BAR_H, LIGHT, shape=MSO_SHAPE.RECTANGLE, name="chain")
TMS = [(22, 42), (647, 667), (700, 720), (731, 751), (760, 780), (836, 856), (1377, 1397),
       (1728, 1748), (1760, 1780), (1793, 1813), (1832, 1852), (1874, 1894)]
for s_, e_ in TMS:   # transmembrane spans implied by UniProt topology (gaps between topological domains)
    card(3, X(s_), BAR_Y - 0.06, max(X(e_) - X(s_), 0.05), BAR_H + 0.12, DARK, shape=MSO_SHAPE.RECTANGLE, name="tm")
for (s_, e_, lab, col, fcol) in [(43, 646, "ECD1", TEAL, "FFFFFF"), (1398, 1727, "ECD2", TEAL, "FFFFFF"),
                                 (929, 1160, "NBD1", AMBER, DARK), (1938, 2170, "NBD2", AMBER, DARK)]:
    card(3, X(s_), BAR_Y, X(e_) - X(s_), BAR_H, col,
         [P(T(lab, 11, True, fcol), after=0, align=PP_ALIGN.CENTER)], shape=MSO_SHAPE.RECTANGLE,
         name=f"dom_{lab}", inset=0.02)
for pos, al in [(1, PP_ALIGN.LEFT), (2273, PP_ALIGN.RIGHT)]:
    textbox(3, X(pos) - (0 if al == PP_ALIGN.LEFT else 0.8), BAR_Y + BAR_H + 0.06, 0.8, 0.25,
            [P(T(f"{pos:,}", 10, False, MID), after=0, align=al)], name="tick", inset=0)
textbox(3, 0.34, 3.24, 9.32, 0.6, [
    P(T("ECD", 11, True, TEAL), T(" = exocytoplasmic domain (faces the disc lumen)      ", 11, False, MID),
      T("NBD", 11, True, "B26A00"), T(" = nucleotide-binding domain", 11, False, MID), after=1),
    P(T("Dark bars", 11, True, DARK), T(" = 12 transmembrane helices", 11, False, MID), after=0)],
    name="legend")
textbox(3, 0.34, 4.72, 9.32, 0.3, [P(T("Map of the ABCA4 chain, amino acid 1 to 2,273. Source: UniProt entry P78363.", 10, False, MID), after=0)],
        name="caption")
notes(3, """
SAY
ABCA4 flips N-retinylidene-PE across the photoreceptor disc membrane so that the retinal can be recycled. Loss of function leads to lipofuscin in the RPE, RPE degeneration and progressive photoreceptor loss. Stargardt disease is autosomal recessive. The map shows the domains from UniProt. ECD1, on the left, comes up again later.

CUES
Point: domain map, ECD1
State: ABCA4 flips N-retinylidene-PE across the disc membrane so the retinal can be recycled
State: loss of function → lipofuscin in the RPE → RPE degeneration → progressive photoreceptor loss; STGD1 is autosomal recessive
Next: note where ECD1 is (returns on slide 15; not a prediction)

BACKUP
- UniProt P78363: ECD1 43-646, ECD2 1398-1727, NBD1 929-1160, NBD2 1938-2170, 12 TM helices
- UniProt labels the ECDs "extracellular"; in photoreceptors they face the disc lumen
- The ECD1 observation was exploratory, noticed after the main analysis
""")

# ======================================================================================
# 4. Missense mutation landscape — our dataset composition (NEW)
# ======================================================================================
# Rebuilt 2026-09-27 from the supervisor's comments on v5: say what the dataset contains, show
# the sources so gnomAD and Cornelis et al. are introduced before they come up, and show the
# filters. Counts: abca4_core.build_cohorts with the VUS filter off (3,456), by Source.
takeaway(4, "The dataset: 3,456 curated ABCA4 missense variants from four sources.")
# Definitions of missense / pathogenic / benign / VUS dropped: the audience knows them.
textbox(4, 0.34, 1.9, 4.1, 2.6, [
    P(T("gnomAD", 13, True), T(": population variation database. Source of 1,743 of the 1,803 benign labels.", 13), after=8),
    P(T("ClinVar", 13, True), T(": clinical submissions. All 812 VUS come from here.", 13), after=8),
    P(T("LOVD", 13, True), T(": locus-specific disease-variant database.", 13), after=8),
    P(T("Cornelis et al. 2023", 13, True), T(": 51 variants reclassified by expert curation.", 13), after=0),
], name="sources")
stacked_bar(4, 4.6, 1.62, 5.06, 2.95, ["gnomAD", "ClinVar", "LOVD", "Cornelis et al."],
            [("Benign", (1743, 26, 20, 14)), ("Pathogenic", (0, 573, 231, 37)), ("VUS", (0, 812, 0, 0))],
            [GREY, DARK, AMBER], name="sources_chart")
textbox(4, 4.6, 4.6, 5.06, 0.45, [
    P(T("3,915 → −4 unscored → −455 COSMIC → ", 11, False, MID),
      T("3,456", 11, True, DARK), T(" → −812 VUS → ", 11, False, MID), T("2,644 analysed", 11, True, DARK), after=0)],
    name="filters")
notes(4, """
SAY
The dataset started with 3,915 ABCA4 missense variants with biophysical features. I removed 4 that AlphaMissense does not score and 455 from COSMIC, because somatic cancer labels answer a different question from inherited disease. That leaves 3,456 curated variants from the four sources in the chart. gnomAD is included because it supplies 1,743 of the 1,803 benign labels. I set aside the 812 VUS, all from ClinVar, because they have no settled classification to compare the predictors against. That leaves 2,644 labelled variants.

CUES
Point: source chart, then the filter line
State: 3,915 → 3,456 curated (−4 not scored by AlphaMissense, −455 COSMIC) → 2,644 labelled (−812 VUS, all from ClinVar)
State: COSMIC removed: somatic cancer labels answer a different question from inherited disease
Limit: VUS set aside because they have no settled classification to compare the predictors against
Next: gnomAD supplies 1,743 of the 1,803 benign labels (why it is included; without it, 60 benign)

BACKUP
- 3,915 → −4 (position 1) → 3,911 → −455 COSMIC → 3,456 (1,803 benign / 841 pathogenic / 812 VUS) → −812 VUS → 2,644
- gnomAD 1,743 (all benign) · ClinVar 1,411 (26 B / 573 P / 812 VUS) · LOVD 251 (20 B / 231 P) · Cornelis et al. 51 (14 B / 37 P)
- Setting VUS aside was a supervisor decision (September)
""")

# ======================================================================================
# 5. How do AlphaMissense and ESM interpret variants?
# ======================================================================================
# Rebuilt 2026-09-27 from the supervisor's comments on v5: use the field's term, "variant
# effect predictor", define it, and replace the two text columns with a diagram of what each
# tool reads and what it outputs.
takeaway(5, "Variant effect predictors score how likely an amino-acid change is to be pathogenic.",
         h=0.4, y=1.25)
textbox(5, 0.34, 1.68, 1.9, 0.28, [P(T("What it reads", 11, True, MID), after=0, align=PP_ALIGN.CENTER)], name="h_in", inset=0)
textbox(5, 3.1, 1.68, 2.7, 0.28, [P(T("Model", 11, True, MID), after=0, align=PP_ALIGN.CENTER)], name="h_model", inset=0)
textbox(5, 6.55, 1.68, 3.11, 0.28, [P(T("Output and published cutoff", 11, True, MID), after=0, align=PP_ALIGN.CENTER)], name="h_out", inset=0)
# ESM1b row
card(5, 0.34, 2.0, 1.9, 0.8, LIGHT, [P(T("Protein sequence", 11, True), after=1, align=PP_ALIGN.CENTER),
                                     P(T("in 1,022-residue windows", 10, False, MID), after=0, align=PP_ALIGN.CENTER)], name="esm_in", inset=0.05)
arrow(5, 2.35, 2.25, 0.6, 0.3)
card(5, 3.1, 2.0, 2.7, 0.8, AMBER_T, [P(T("ESM1b", 14, True, "B26A00"), after=1, align=PP_ALIGN.CENTER),
                                      P(T("protein language model", 10, False, DARK), after=0, align=PP_ALIGN.CENTER)], name="esm_model", inset=0.05)
arrow(5, 5.9, 2.25, 0.55, 0.3)
card(5, 6.55, 2.0, 3.11, 0.8, AMBER_T, [P(T("Log-likelihood ratio", 11, True), after=1, align=PP_ALIGN.CENTER),
                                        P(T("pathogenic at ≤ −7.5", 11, True, "B26A00"), after=0, align=PP_ALIGN.CENTER)], name="esm_out", inset=0.05)
# AlphaMissense row: three inputs feeding one model
for i, lab in enumerate(["Protein sequence", "Predicted 3D structure", "Population frequency"]):
    card(5, 0.34, 3.0 + i * 0.44, 1.9, 0.38, LIGHT, [P(T(lab, 10, True), after=0, align=PP_ALIGN.CENTER)],
         name=f"am_in{i}", inset=0.03)
arrow(5, 2.35, 3.5, 0.6, 0.3)
card(5, 3.1, 3.12, 2.7, 1.06, TEAL_T, [P(T("AlphaMissense", 14, True, "00707C"), after=1, align=PP_ALIGN.CENTER),
                                       P(T("built on AlphaFold", 10, False, DARK), after=0, align=PP_ALIGN.CENTER)], name="am_model", inset=0.05)
arrow(5, 5.9, 3.5, 0.55, 0.3)
card(5, 6.55, 3.12, 3.11, 1.06, TEAL_T, [P(T("Score from 0 to 1", 11, True), after=1, align=PP_ALIGN.CENTER),
                                         P(T("pathogenic at ≥ 0.564", 11, True, "00707C"), after=1, align=PP_ALIGN.CENTER),
                                         P(T("0.34 to 0.564 = ambiguous", 10, False, MID), after=0, align=PP_ALIGN.CENTER)], name="am_out", inset=0.05)
card(5, 0.34, 4.36, 9.32, 0.46, LIGHT, [
    P(T("On our 2,644 labelled variants:  ESM1b calls ", 13), T("54%", 13, True, "B26A00"), T(" pathogenic;  AlphaMissense calls ", 13),
      T("33%", 13, True, "00707C"), T(".", 13), after=0, align=PP_ALIGN.CENTER)], name="stat")
textbox(5, 0.34, 4.9, 9.32, 0.3, [P(T("Published cutoffs: Brandes et al. 2023, Nat Genet (ESM1b); Cheng et al. 2023, Science (AlphaMissense).",
                                     10, False, MID), after=0)], name="footnote")
notes(5, """
SAY
A variant effect predictor scores how likely an amino-acid substitution is to be pathogenic. ESM1b uses sequence only. AlphaMissense adds predicted structure and population frequency from humans and other primates. I used the published cutoffs: −7.5 or below for ESM1b, and 0.564 or above for AlphaMissense. On the 2,644 variants, ESM1b calls 54.5% pathogenic and AlphaMissense 32.7%.

CUES
Point: the input column of the diagram
State: ESM1b uses sequence only; AlphaMissense adds predicted structure and population frequency (humans and other primates)
State: published cutoffs, not tuned here: ESM1b ≤ −7.5; AlphaMissense ≥ 0.564 (0.34-0.564 ambiguous)
State: pathogenic calls on the 2,644: ESM1b 54.5%, AlphaMissense 32.7%

BACKUP
- ESM1b: log-likelihood ratio (Brandes et al. 2023, Nat Genet); 1,022-residue context, so ABCA4 is scored in overlapping windows
- AlphaMissense: cutoffs set for 90% precision on ClinVar (Cheng et al. 2023, Science)
""")

# ======================================================================================
# 6. AIM (divider)
# ======================================================================================
_t6 = placeholder(6, PH.TITLE)                           # raised (hand edit, v5)
_t6.left, _t6.top = Emu(312504), Emu(609600)
textbox(6, 0.34, 2068830 / 914400, 9.32, 1.1, [
    P(T("When AlphaMissense and ESM1b disagree about a variant, can the variant's physical properties predict which tool calls it pathogenic?",
        18, False, DARK), after=8),
    P(T("This looks at which tool flags a variant. It can't say which tool is right.", 14, True, "00707C"), after=0)],
    name="aim")
notes(6, """
SAY
The aim is to test whether, when the two predictors disagree about an ABCA4 variant, its biophysical properties predict which one calls it pathogenic. An association may give a clue to what each predictor responds to. It does not reveal how the predictors reach their calls.

CUES
Q: when the two predictors disagree about an ABCA4 variant, can its biophysical properties predict which one calls it pathogenic?
Limit: an association may give a clue to what each predictor responds to; it does not reveal their internal reasoning
""")

# ======================================================================================
# 7. Why this aim? — 739 / 2,644 discordant (FP), direction split (NEW)
# ======================================================================================
takeaway(7, "The two tools disagree on more than a quarter of variants, and the disagreement on its own doesn't say which one to trust.", h=0.62)
card(7, 0.34, 1.95, 3.3, 2.1, TEAL_T, [
    P(T("739", 44, True, "00707C"), after=0, align=PP_ALIGN.CENTER),
    P(T("of 2,644 variants (28%)", 14, True), after=4, align=PP_ALIGN.CENTER),
    P(T("exactly one tool says 'pathogenic'", 12, False, MID), after=0, align=PP_ALIGN.CENTER)], name="bigstat")
textbox(7, 3.9, 1.95, 5.76, 1.95, [
    P(T("Discordance", 14, True), T(" means one tool says pathogenic and the other says benign.", 14), bullet=True, after=8),
    P(T("Without lab results we can't say who is right, but we can ask what kind of change each tool reacts to.", 14), bullet=True, after=8),
    P(T("That may give a clue to what each tool responds to.", 14), bullet=True, after=0),
], name="bullets")
# split bar 657 vs 82 (NEW)
tot = 739
x0, wbar = 0.34, 9.32
card(7, x0, 4.3, wbar * 657 / tot, 0.42, AMBER, [P(T("ESM1b alone says pathogenic: 657", 12, True, DARK), after=0)],
     shape=MSO_SHAPE.RECTANGLE, name="split_esm")
card(7, x0 + wbar * 657 / tot, 4.3, wbar * 82 / tot, 0.42, TEAL, [P(T("82", 12, True, "FFFFFF"), after=0, align=PP_ALIGN.CENTER)],
     shape=MSO_SHAPE.RECTANGLE, name="split_am", inset=0.02)
textbox(7, 5.66, 3.98, 4.0, 0.3, [P(T("AlphaMissense alone says pathogenic: 82 ↓", 11, True, "00707C"), after=0, align=PP_ALIGN.RIGHT)],
        name="am_label", inset=0)
# Caption cut: the split bar already shows 657 vs 82 (less text, per the supervisor's comments).
notes(7, """
SAY
The two predictors disagree on 739 of the 2,644 labelled variants, 28%. The split is uneven: 657 are called pathogenic by ESM1b only, and 82 by AlphaMissense only. Disagreement alone cannot identify the correct call. That needs other evidence, such as functional data.

CUES
Point: the split bar
State: 739 of 2,644 (28%) disagree; 657 ESM1b-only vs 82 AlphaMissense-only
Limit: disagreement alone cannot identify the correct call; that needs other evidence, such as functional data
""")

# ======================================================================================
# 8. Methodology (divider)
# ======================================================================================
# no subtitle (hand edit, v5)
notes(8, """
""")

# ======================================================================================
# 9. Methodology breakdown — cohort flow (FP counts) + three steps
# ======================================================================================
# Rebuilt 2026-09-27 from the supervisor's comments on v5: the old "Choose / Predict / Test"
# boxes were unclear, and the slide had no picture of the method. Top row: cohort selection.
# Bottom row: the modelling workflow, in standard terms.
textbox(9, 0.34, 1.22, 9.32, 0.3, [P(T("Cohort selection", 12, True, MID), after=0)], name="h_cohort", inset=0)
flow = [("2,644", "labelled variants\nscored by both tools"), ("739", "of them disagree\n657 ESM1b-only :\n82 AlphaMissense-only"),
        ("477", "left after removing 262\n'ambiguous' AlphaMissense scores"), ("131", "focus set, after setting aside\n346 population-database\n(gnomAD) variants")]
bw, gapw, fy, fh = 1.92, 0.55, 1.55, 1.15
for i, (num, lab) in enumerate(flow):
    fx = 0.34 + i * (bw + gapw)
    last = i == len(flow) - 1
    card(9, fx, fy, bw, fh, TEAL if last else LIGHT, [
        P(T(num, 24, True, "FFFFFF" if last else DARK), after=2, align=PP_ALIGN.CENTER),
        P(T(lab, 10, False, "FFFFFF" if last else MID), after=0, align=PP_ALIGN.CENTER)], name=f"flow{i}", inset=0.06)
    if not last:
        arrow(9, fx + bw + 0.1, fy + fh / 2 - 0.15, gapw - 0.2, 0.3)
textbox(9, 0.34, fy + fh + 0.03, 9.32, 0.3,
        [P(T("91 ESM1b-only : 40 AlphaMissense-only · 110 positions, 28 with an AlphaMissense-only variant", 10, True, "00707C"), after=0, align=PP_ALIGN.RIGHT)], name="split", inset=0)
textbox(9, 0.34, 3.0, 9.32, 0.3, [P(T("Modelling", 12, True, MID), after=0)], name="h_model", inset=0)
wf = [("Feature selection", "131 properties → 5,\none per mechanism;\noutcome not used"),
      ("Hypotheses and sign conventions", "which tool each property should favour; coefficient signs mapped from each feature's documented scale"),
      ("Logistic regression", "L2-penalised;\nAlphaMissense-only (1)\nvs ESM1b-only (0)")]
ww, wg = 2.05, 0.3
for i, (h_, txt) in enumerate(wf):
    wx = 0.34 + i * (ww + wg)
    card(9, wx, 3.32, ww, 1.25, BLUE_T, [P(T(h_, 12, True, "1A56B8"), after=3, align=PP_ALIGN.CENTER),
                                         P(T(txt, 10, False, DARK), after=0, align=PP_ALIGN.CENTER)], name=f"wf{i}", inset=0.05)
    arrow(9, wx + ww + 0.04, 3.8, wg - 0.08, 0.28)
vx = 0.34 + 3 * (ww + wg)
for i, (h_, txt) in enumerate([("Nested CV", "grouped by position"),
                               ("Bootstrap", "1,000 resamples"),
                               ("Permutation", "200 shuffles")]):
    card(9, vx, 3.32 + i * 0.43, 9.66 - vx, 0.39, LIGHT, [P(T(h_ + ": ", 10, True), T(txt, 10, False, DARK), after=0)],
         name=f"val{i}", inset=0.05)
textbox(9, 0.34, 4.72, 9.32, 0.3, [P(T("Variants at the same protein position share most properties, so every step counts positions, not variants.",
                                     10, False, MID), after=0)], name="footnote")
notes(9, """
SAY
The top row shows how the 739 disagreements became the modelled set. At this point the split is 657 ESM1b-only to 82 AlphaMissense-only. I removed 262 variants in AlphaMissense's ambiguous band, 0.34 to 0.564, because those are not confident calls. I then set aside 346 gnomAD variants. AlphaMissense uses population information and gnomAD is a population database, so I checked those separately. The focus set is 131 variants: 91 ESM1b-only and 40 AlphaMissense-only. They sit at 110 residue positions, and 28 of those positions carry an AlphaMissense-only variant. So the exclusions change the balance of the outcome, and only 28 positions carry the rarer outcome.

The bottom row shows the model. I selected five features, one per mechanism, without using the outcome. The hypotheses state which tool each property should favour, and the coefficient signs are mapped from each feature's documented scale. The model is an L2-penalised logistic regression. Validation is grouped by position in the cross-validation folds, the bootstrap and the permutations.

CUES
Q: how do the 739 disagreements become the 131 modelled, and how is the model validated?
Point: top row, left to right
State: 739 disagreements, 657 ESM1b-only : 82 AlphaMissense-only
State: −262 in AlphaMissense's ambiguous band (0.34-0.564): not confident calls
State: −346 gnomAD: AlphaMissense uses population information and gnomAD is a population database, so checked separately
State: focus set of 131, 91 ESM1b-only : 40 AlphaMissense-only, at 110 positions; 28 of those positions carry an AlphaMissense-only variant
Point: bottom row
State: five features, one per mechanism, selected without using the outcome
State: hypotheses = which tool each property should favour; coefficient signs mapped from each feature's documented scale
State: L2 logistic regression; validation grouped by position (CV folds, bootstrap resamples, permutations)
Limit: the exclusions change the outcome balance, from 657:82 to 91:40
Limit: only 28 positions carry the rarer outcome
Next: slides 11-13 return to all 2,644 labelled variants

BACKUP
How the hypotheses were evaluated (state this in full if asked)
- The biological hypotheses (which tool each property should favour) are documented in the analysis plan as preceding model fitting. That timing cannot be independently verified, because version control began only after the analysis was complete.
- The mapping from feature values to coefficient signs was wrong for DDmut, ConSurf and MTR. It was corrected from the tools' documentation on 17 September 2026: DDmut negative = destabilising; ConSurf negative = more conserved; MTR high = more tolerant. The biological hypotheses did not change.
- Original cohort (the analysis as first run, before the 24 September redefinition): the correction changed three verdicts, two of them towards the hypotheses. DDmut went from contradicted to confirmed and MTR from contradicted to inconclusive. The third went against them: ConSurf from apparently matching to contradicted.
- Current cohort: the correction changes one verdict, DDmut from contradicted to confirmed, towards the hypothesis.

Cohort and small-sample detail
- Intermediate step: after removing the ambiguous band, 395 ESM1b-only : 82 AlphaMissense-only (all 262 removed were ESM1b-only)
- gnomAD removal took out 304 ESM1b-only and 42 AlphaMissense-only variants
- AlphaMissense calls 18.8% of gnomAD variants pathogenic vs 59.0% of LOVD; with gnomAD included (477 variants), no coefficient changes sign
- EPV as defined in the plan: events = distinct positions carrying an AlphaMissense-direction variant (28); 28 / 5 features = 5.6. No position holds both directions (0 of 110). Counting variants instead would give 40.
- Feature selection: |r| ≥ 0.99, iterative VIF > 5, one per mechanism group from a fixed order; outcome never used
- Validation: nested CV (5 outer / 3 inner) grouped by position; 1,000 position bootstrap resamples with C re-chosen each time; 200 position-level permutations
""")

# ======================================================================================
# 10. Results (divider)
# ======================================================================================
_t10 = placeholder(10, PH.TITLE)                         # raised (hand edit, v5)
_t10.top = Emu(615964)
# Subtitle removed at the supervisor's request (comments on v5).
notes(10, """
""")

# ======================================================================================
# 11. ESM1b performance (NEW, labelled n = 2,644)
# ======================================================================================
takeaway(11, "ESM1b flags most variants labelled pathogenic, but also many labelled benign.")
# Percentages at the supervisor's request (comments on v5). MCC is a correlation, not a
# proportion, so it is shown as a number beside the chart rather than as a percentage bar.
bar_chart(11, 0.34, 1.75, 4.2, 2.95, ["Recall", "Specificity", "Precision"],
          [("ESM1b", (0.813, 0.581, 0.475))], [AMBER], fmt='0%', maxv=1.0, gap=50)
card(11, 4.95, 1.9, 2.3, 1.3, AMBER_T, [P(T("0.37", 30, True, "B26A00"), after=2, align=PP_ALIGN.CENTER),
                                        P(T("MCC", 13, True), after=0, align=PP_ALIGN.CENTER)], name="mcc")
textbox(11, 4.95, 3.35, 4.71, 1.2, [
    P(T("Called pathogenic: ", 13, True), T("1,440 of 2,644 (54%)", 13), after=6),
    P(T("Labelled benign but called pathogenic: ", 13, True), T("756 of 1,803", 13), after=0),
], name="facts")
textbox(11, 0.34, 4.72, 9.32, 0.3, [P(T("2,644 labelled variants (841 pathogenic, 1,803 benign). Published cutoff only (≤ −7.5); none of our measured properties.",
                                       10, False, MID), after=0)], name="caption")
notes(11, """
SAY
These two slides are context: agreement with this dataset's labels, not an explanation of the disagreement. On all 2,644 labelled variants, ESM1b has recall of 81%, specificity of 58%, precision of just under half, and an MCC of 0.37. The labels are clinical and database classifications, not ground truth.

CUES
Context: agreement with this dataset's labels, not an explanation of the disagreement
Denominator: all 2,644 labelled variants
State: recall 81%, specificity 58%, precision just under half (47.5%), MCC 0.37
Limit: clinical and database labels are not ground truth

BACKUP
- Recall 684/841 · specificity 1,047/1,803 · precision 684/1,440 (47.5%, displayed as 48%) · MCC 0.37
- 756 benign-labelled variants called pathogenic
- Q: Brier score? ESM1b's score isn't a probability, so it would need a calibration model first.
""")

# ======================================================================================
# 12. AlphaMissense performance (NEW) + comparison + label caveat (PLAN §3, NEW 1,743/1,803)
# ======================================================================================
takeaway(12, "AlphaMissense flags fewer variants labelled benign, but misses more labelled pathogenic.", h=0.62)
bar_chart(12, 0.34, 1.88, 5.3, 2.2, ["Recall", "Specificity", "Precision"],
          [("AlphaMissense", (0.639, 0.818, 0.621)), ("ESM1b", (0.813, 0.581, 0.475))],
          [TEAL, AMBER], fmt='0%', maxv=1.05, legend=True, gap=70, label_size=10)
textbox(12, 5.85, 1.9, 3.81, 2.2, [
    P(T("Recall ", 13), T("64%", 13, True), T(" (ESM1b 81%)", 13), after=7),
    P(T("Specificity ", 13), T("82%", 13, True), T(" (ESM1b 58%)", 13), after=7),
    P(T("Precision ", 13), T("62%", 13, True), T(" (ESM1b 48%)", 13), after=7),
    P(T("MCC ", 13), T("0.45", 13, True), T(" (ESM1b 0.37)", 13), after=0),
], name="facts")
card(12, 0.34, 4.18, 9.32, 0.82, AMBER_T, [
    P(T("97% of the benign labels (1,743 of 1,803) come from gnomAD, a population database, and AlphaMissense is tuned with population data. "
        "That makes the specificity comparison hard to interpret as a fair head-to-head test.", 12),
      after=0)], name="caveat")
notes(12, """
SAY
On the same variants, AlphaMissense has recall of 64%, specificity of 82%, precision of 62%, and an MCC of 0.45. 97% of the benign labels come from gnomAD, and AlphaMissense uses population data, so the specificity comparison is not a fair head-to-head test.

CUES
Context: as slide 11, same 2,644 labelled variants
State: recall 64%, specificity 82%, precision 62%, MCC 0.45
Limit: 97% of benign labels are from gnomAD and AlphaMissense uses population data, so the specificity comparison is not a fair head-to-head test

BACKUP
- Recall 537/841 (missed 304) · specificity 1,475/1,803 · MCC 0.45
- 1,743 of the 1,803 benign labels are from gnomAD
""")

# ======================================================================================
# 13. Discordance analysis — 2x2 agreement grid (NEW)
# ======================================================================================
takeaway(13, "When they disagree, nearly 9 times out of 10 it is ESM1b saying pathogenic and AlphaMissense saying benign.", h=0.62)
gx, gy, cw, chh = 1.85, 2.42, 1.75, 1.0
textbox(13, gx, gy - 0.55, 2 * cw + 0.1, 0.3, [P(T("AlphaMissense says…", 12, True, "00707C"), after=0, align=PP_ALIGN.CENTER)], name="colhdr", inset=0)
textbox(13, gx, gy - 0.27, cw, 0.25, [P(T("pathogenic", 11, False, MID), after=0, align=PP_ALIGN.CENTER)], name="c1", inset=0)
textbox(13, gx + cw + 0.1, gy - 0.27, cw, 0.25, [P(T("benign", 11, False, MID), after=0, align=PP_ALIGN.CENTER)], name="c2", inset=0)
textbox(13, 0.34, gy + 0.1, 1.45, 0.8, [P(T("ESM1b says…", 12, True, "B26A00"), after=2, align=PP_ALIGN.RIGHT),
                                       P(T("pathogenic", 11, False, MID), after=0, align=PP_ALIGN.RIGHT)], name="r1", inset=0.02)
textbox(13, 0.34, gy + chh + 0.35, 1.45, 0.4, [P(T("benign", 11, False, MID), after=0, align=PP_ALIGN.RIGHT)], name="r2", inset=0.02)
cells = [(0, 0, "783", "both: pathogenic", LIGHT, DARK), (0, 1, "657", "ESM1b only", AMBER, DARK),
         (1, 0, "82", "AlphaMissense only", TEAL, "FFFFFF"), (1, 1, "1,122", "both: benign", LIGHT, DARK)]
for r_, c_, num, lab, col, fc in cells:
    card(13, gx + c_ * (cw + 0.1), gy + r_ * (chh + 0.1), cw, chh, col,
         [P(T(num, 22, True, fc), after=0, align=PP_ALIGN.CENTER), P(T(lab, 10, False, fc), after=0, align=PP_ALIGN.CENTER)],
         name=f"cell{r_}{c_}", inset=0.04)
textbox(13, 5.75, 1.9, 3.91, 3.1, [
    P(T("The coloured squares are the 739 disagreements.", 13), after=8),
    P(T("In our focus set of 131: ", 13), T("91 ESM1b-only vs 40 AlphaMissense-only", 13, True), T(" (2.3 to 1).", 13), after=8),
    P(T("Our question: what makes a variant land in the rarer ", 13), T("AlphaMissense-only", 13, True, "00707C"), T(" group?", 13), after=8),
    P(T("This tells us which tool flags a variant. It doesn't say which one is right.", 13, True), after=0),
], name="text")
notes(13, """
SAY
The grid shows all 2,644 labelled variants. The model uses the 131-variant focus set, with 91 ESM1b-only and 40 AlphaMissense-only variants. The outcome is which of these two groups a variant belongs to, and the question is which properties distinguish them.

CUES
Denominator: the grid is all 2,644; the model uses the 131-variant focus set
State: focus set is 91 ESM1b-only vs 40 AlphaMissense-only
Next: outcome = which group a variant is in; question = which properties distinguish the groups

BACKUP
- Coding: AlphaMissense-only = 1, ESM1b-only = 0, so a positive coefficient pushes towards AlphaMissense
- All 2,644: 783 both pathogenic · 1,122 both benign · 657 ESM1b-only · 82 AlphaMissense-only
""")

# ======================================================================================
# 14. Result #1 — AUC (FP), permutation (FP + NB), coefficients & CIs (NB; means = FP)
# ======================================================================================
set_title(14, "Model performance and property associations")
takeaway(14, "The five-feature model predicts the direction of disagreement; destabilisation is the one property whose interval excludes zero.",
         h=0.62)
card(14, 0.34, 1.92, 3.25, 1.45, TEAL_T, [
    P(T("0.82", 30, True, "00707C"), T("  ROC-AUC", 13, True, "00707C"), after=3),
    P(T("Five-feature model · ± 0.075 across 5 outer folds; nested CV grouped by position.", 12), after=0)],
    anchor=MSO_ANCHOR.TOP, name="auc")
card(14, 0.34, 3.5, 3.25, 1.5, BLUE_T, [
    P(T("0 / 200", 26, True, "1A56B8"), T("  shuffles", 14, True, "1A56B8"), after=3),
    P(T("Permutation test: ", 12, True), T("shuffled labels never matched the real result (p < 0.005).", 12), after=0)],
    anchor=MSO_ANCHOR.TOP, name="perm")

# Mini forest plot, oriented to the property as named (right = toward AlphaMissense-direction)
rows = [("Destabilising change", "→ AM", 1.021, 0.079, 2.197, "Confirmed", BLUE),
        ("Buried inside protein", "→ AM", 0.353, -0.056, 1.151, "Not confirmed", GREY),
        ("Conserved in evolution", "→ ESM", 0.165, -0.179, 0.696, "Not confirmed", GREY),
        ("Constrained in people", "→ ESM", -0.048, -0.526, 0.412, "Not confirmed", GREY),
        ("Charge change", "none", 0.200, -0.145, 0.849, "No prediction", "B0BEC5")]
fx0, lab_w, plot_w, ver_w = 3.8, 1.85, 2.55, 1.2
px0 = fx0 + lab_w
lo_v, hi_v = -0.8, 2.4
PX = lambda v: px0 + (v - lo_v) / (hi_v - lo_v) * plot_w
ry0, rh = 2.25, 0.5
textbox(14, fx0, 1.9, lab_w + plot_w + ver_w, 0.3, [P(T("Which tool is each property linked to?", 12, True), after=0)], name="fhdr", inset=0)
# Highlight box behind the confirmed row, moved to the back so the row draws on top of it
# (directs attention without a laser pointer; Grambow & Weinfurt 2024, §3.3).
_hl = card(14, fx0 - 0.05, ry0, lab_w + plot_w + ver_w + 0.05, rh - 0.04, BLUE_T, shape=MSO_SHAPE.RECTANGLE, name="highlight")
_tree = _hl._element.getparent(); _tree.remove(_hl._element); _tree.insert(2, _hl._element)
line(14, PX(0), ry0 - 0.05, PX(0), ry0 + len(rows) * rh - 0.05, color=MID, width=1, dash=True)
for i, (lab, pred, m_, lo, hi, ver, col) in enumerate(rows):
    yc = ry0 + i * rh + rh / 2 - 0.05
    textbox(14, fx0, yc - 0.21, lab_w, 0.42, [P(T(lab, 11, True), after=0), P(T(f"predicted: {pred}", 10, False, MID), after=0)],
            anchor=MSO_ANCHOR.MIDDLE, name=f"flab{i}", inset=0)
    line(14, PX(lo), yc, PX(hi), yc, color=col, width=3)
    dot = card(14, PX(m_) - 0.07, yc - 0.07, 0.14, 0.14, col, shape=MSO_SHAPE.OVAL, name=f"dot{i}")
    textbox(14, px0 + plot_w + 0.08, yc - 0.13, ver_w - 0.08, 0.26, [P(T(ver, 10, True, "1A56B8" if col == BLUE else MID), after=0)],
            anchor=MSO_ANCHOR.MIDDLE, name=f"fver{i}", inset=0)
axis_y = ry0 + len(rows) * rh - 0.02
textbox(14, PX(0) - 1.25, axis_y, 1.2, 0.25, [P(T("← ESM1b-direction", 10, False, "B26A00"), after=0, align=PP_ALIGN.RIGHT)], name="axl", inset=0)
textbox(14, PX(0) + 0.05, axis_y, 2.1, 0.25, [P(T("AlphaMissense-direction →", 10, False, "00707C"), after=0)], name="axr", inset=0)
textbox(14, fx0, axis_y + 0.3, lab_w + plot_w + ver_w, 0.3, [P(T("Standardised coefficients, 95% position-bootstrap CI (1,000 resamples).", 11, False, MID), after=0)], name="fcap", inset=0)
notes(14, """
SAY
This analysis uses the 131 variants at 110 positions. First, the whole five-feature model. On held-out positions it reaches an ROC-AUC of 0.82, plus or minus 0.075. None of 200 permutations reached that value, so p is below 0.005. Second, the individual properties. The destabilisation coefficient's interval excludes zero, in the expected biological direction. Burial's interval reaches zero, so it is not confirmed. The intervals for conservation and population constraint include zero, and charge change had no prediction. The direction of the destabilisation association is supported, but its size is uncertain: it ranges from 0.40 to 1.49 across the checks on the backup slide. The hypotheses come from the analysis plan, and their timing cannot be independently verified.

CUES
Q: does the five-feature model predict the direction, and which properties are associated with it?
Denominator: 131 variants, 110 positions
Point: the AUC card
State: the five-feature model reaches ROC-AUC 0.82 ± 0.075 on held-out positions; 0 of 200 permutations reached it (p < 0.005)
Point: the forest plot, destabilisation row
State (separate result): the destabilisation coefficient's interval excludes zero, in the expected biological direction
State: burial's interval reaches zero, so not confirmed; conservation and population constraint include zero; charge change had no prediction
Limit: direction supported, size uncertain (0.40-1.49 across the checks on slide 19)
Limit: the hypotheses come from the plan; their timing cannot be independently verified

BACKUP
- Sign convention on the plot: each property is oriented as named. DDmut (negative = destabilising), ConSurf (negative = conserved) and MTR (high = tolerant) are shown with sign flipped. DDmut β −1.02, 95% CI −2.20 to −0.08, displayed as +1.02.
- Permutation: null mean 0.49, max 0.73 (C fixed at 0.03 for the null)
- Burial (HH:1.50): +0.35, CI −0.06 to +1.15 (confirmed before the September redefinition)
- Robustness (slide 19): direction held at 5 ESM1b cutoffs (−7.0 to −9.0), with the feature swap (−1.03), a stronger penalty (−0.40) and Firth (−1.49); gnomAD included: no sign changes
- Q: labels? All 40 AlphaMissense-only and 86 of 91 ESM1b-only are labelled pathogenic.
- Q: how fragile? A VIF cut-off of 2.5 would have removed DDmut before fitting (the cut-off of 5 was fixed in advance).
- Q: conservation? Leaned towards AlphaMissense; clear only with gnomAD included, so exploratory.
- Secondary, not pre-specified: leave-one-feature-out ablation (publication notebook §6.5). Removing DDmut lowers the five-feature model's ROC-AUC from 0.821 to 0.633 (Δ −0.188); the next largest drop is burial (Δ −0.020). It's a single cross-validation run with no interval on the AUC difference. It measures DDmut's unique contribution given the other four features, not its coefficient.
""")

# ======================================================================================
# 15. Result #2 — ECD1 (NB §6.9, EXPLORATORY)
# ======================================================================================
card(15, 7.55, 0.1, 2.11, 0.4, AMBER, [P(T("EXPLORATORY", 13, True, DARK), after=0, align=PP_ALIGN.CENTER)], name="tag", inset=0.04)
set_title(15, "AlphaMissense-only calls cluster in ECD1")
takeaway(15, "ECD1 holds 23 of the 28 positions with an AlphaMissense-only variant.", h=0.62)
# The three regions at 0% (TM helices, small lumenal loops, cytoplasmic side) share one bar:
# seven bars in this height made renderers drop alternate labels.
bar_chart(15, 0.34, 1.8, 4.7, 2.2, ["ECD1", "ECD2", "NBD1", "NBD2", "All other regions"],
          [("% positions", (60.5, 11.8, 11.1, 9.1, 0.0))], [GREY], horizontal=True, fmt='0.0"%"', maxv=74, gap=35, label_size=10)
ch15 = S[14].shapes[-1].chart
pt = ch15.plots[0].series[0].points[0]; pt.format.fill.solid(); pt.format.fill.fore_color.rgb = rgb(TEAL)
textbox(15, 5.2, 1.8, 4.46, 2.25, [
    P(T("60.5% of ECD1's positions", 12, True), T(" have an AlphaMissense-only variant, compared with 6.9% elsewhere (about 20 times the odds).", 12), after=5),
    P(T("23 of the 28", 12, True), T(" AlphaMissense-only positions lie in ECD1.", 12), after=5),
    P(T("ECD2, the other large lumenal domain, is only 11.8%. AlphaFold is less confident about ECD1; allowing for that reduces the association but doesn't remove it.", 12), after=5),
    P(T("I found this after the main analysis, so it needs testing again with a plan made in advance.", 12, True, "B26A00"), after=0),
], name="text")
# Mini version of slide 3's map (same UniProt boundaries), ECD1 highlighted, ECD2 marked for contrast
mL, mR = 0.6, 9.4
MX = lambda pos: mL + (pos - 1) / (2273 - 1) * (mR - mL)
MY, MH = 4.42, 0.26
card(15, mL, MY, mR - mL, MH, LIGHT, shape=MSO_SHAPE.RECTANGLE, name="mchain")
for s_, e_ in TMS:
    card(15, MX(s_), MY - 0.04, max(MX(e_) - MX(s_), 0.04), MH + 0.08, "9E9E9E", shape=MSO_SHAPE.RECTANGLE, name="mtm")
card(15, MX(929), MY, MX(1160) - MX(929), MH, "FFE0B2", [P(T("NBD1", 10, False, MID), after=0, align=PP_ALIGN.CENTER)],
     shape=MSO_SHAPE.RECTANGLE, name="mNBD1", inset=0.01)
card(15, MX(1938), MY, MX(2170) - MX(1938), MH, "FFE0B2", [P(T("NBD2", 10, False, MID), after=0, align=PP_ALIGN.CENTER)],
     shape=MSO_SHAPE.RECTANGLE, name="mNBD2", inset=0.01)
card(15, MX(1398), MY, MX(1727) - MX(1398), MH, TEAL_T, [P(T("ECD2 · 11.8%", 10, True, "00707C"), after=0, align=PP_ALIGN.CENTER)],
     shape=MSO_SHAPE.RECTANGLE, line=TEAL, name="mECD2", inset=0.01)
card(15, MX(43), MY - 0.05, MX(646) - MX(43), MH + 0.1, TEAL, [P(T("ECD1 · 60.5%", 11, True, "FFFFFF"), after=0, align=PP_ALIGN.CENTER)],
     shape=MSO_SHAPE.RECTANGLE, name="mECD1", inset=0.01)
textbox(15, 0.34, 4.12, 9.32, 0.26, [P(T("Where ECD1 sits on the ABCA4 chain (the map from slide 3):", 10, True, MID), after=0)], name="mhdr", inset=0.02)
textbox(15, 0.34, 4.8, 9.32, 0.3, [P(T("% of each region's positions with an AlphaMissense-only variant (110 positions). UniProt P78363.",
                                     10, False, MID), after=0)], name="caption")
notes(15, """
SAY
This observation is exploratory, made after the main analysis, and it is counted in positions. 23 of the 28 AlphaMissense-only positions are in ECD1. That is 60.5% of ECD1's 38 positions, compared with 6.9% of the other 72; ECD2 is 11.8%. Allowing for AlphaFold's lower confidence in ECD1 reduces the association but does not remove it. It does not rule out other explanations, and it needs a pre-planned test.

CUES
Label: exploratory, post hoc
Denominator: positions (110 in the focus set)
Point: the ECD1 bar and the map
State: 23 of the 28 AlphaMissense-only positions are in ECD1; 60.5% of ECD1's 38 positions vs 6.9% of the other 72; ECD2 11.8%
Limit: allowing for AlphaFold confidence reduces the association but does not remove it; it does not rule out other explanations; needs a pre-planned test

BACKUP
- OR 20.5, Fisher p ≈ 2 × 10⁻⁹ (post hoc, so overstated)
- ECD2: 2 of 17 positions
- pLDDT < 70: 31.5% of ECD1 positions vs 3.9% of NBD1
- Log-likelihood gain from ECD1: 7.9 alone, 5.8 after adjusting for pLDDT
""")

# ======================================================================================
# 16. Result #3 — circularity (NEW R² per tool; asymmetry & CI from FP / NB)
# ======================================================================================
set_title(16, "Variation in each tool's scores, by property")
takeaway(16, "Stability and burial account for more variation in AlphaMissense's scores than ESM1b's; conservation accounts for a similar proportion in both.",
         h=0.62)
bar_chart(16, 0.34, 1.82, 5.25, 2.9, ["Conserved in evolution", "Stability + burial", "Destabilising change", "Buried inside protein", "Constrained in people"],
          [("AlphaMissense", (35.1, 30.3, 24.1, 11.4, 0.2)), ("ESM1b", (35.2, 20.3, 15.3, 8.7, 0.1))],
          [TEAL, AMBER], horizontal=True, fmt='0.0"%"', maxv=46, legend=True, gap=45, label_size=9)
textbox(16, 5.8, 1.82, 3.86, 3.2, [
    P(T("Stability + burial account for 9.9 percentage points more of the variation in AlphaMissense's scores (95% CI 6.8 to 13.4).", 13), after=8),
    P(T("Conservation accounts for a similar proportion of variation in both tools' scores (35%), so it does not separate them in this analysis.", 13), after=0),
], name="text")
textbox(16, 0.34, 4.72, 5.25, 0.3, [P(T("% of variation accounted for (R²), all 2,644 labelled variants.", 10, False, MID), after=0)],
        name="caption")
notes(16, """
SAY
This is separate from the disagreement model. It uses all 2,644 labelled variants, including those the predictors agree on, and asks how much variation in each predictor's continuous scores is associated with each property. Stability and burial together account for 9.9 percentage points more variation in AlphaMissense's scores than in ESM1b's, with a 95% interval of 6.8 to 13.4. Conservation accounts for a similar proportion in both, about 35%, so it does not separate them in this analysis. This is an association with the scores, not a test of mechanism. What the gap means is still open.

CUES
Q: separately from the disagreement model, how much variation in each tool's continuous scores is associated with each property?
Denominator: all 2,644 labelled variants, including those the tools agree on
State: stability + burial account for 9.9 percentage points more variation in AlphaMissense's scores than ESM1b's (95% CI 6.8-13.4)
State: conservation accounts for a similar proportion in both (about 35%), so it does not separate them in this analysis
Limit: association with scores, not a test of mechanism; what the gap means is open

BACKUP
- R²: stability + burial 30.3% vs 20.3%; stability alone 24.1% vs 15.3%; burial alone 11.4% vs 8.7%; each gap's interval excludes zero
- Conservation 35.1% vs 35.2%; population constraint (MTR) 0.2% vs 0.1%
""")

# ======================================================================================
# 17. Conclusion and future work
# ======================================================================================
# Discussion version (2026-09-27), for the research-group meeting. The supervisor asked for
# Matthew's own critical assessment; until that is written, the slide shows only established
# findings, the exploratory ECD1 observation labelled as such, and open questions.
set_title(17, "Findings and questions for discussion")
cw2 = (9.32 - 0.25) / 2
card(17, 0.34, 1.3, cw2, 3.65, TEAL_T, [
    P(T("Findings", 15, True, "00707C"), after=6),
    P(T("The five-feature model predicts the direction of disagreement: ROC-AUC 0.82 on held-out positions (permutation p < 0.005).", 12), bullet=True, after=5),
    P(T("Destabilisation: direction supported; estimated size uncertain.", 12), bullet=True, after=10),
    P(T("Exploratory (post hoc)", 13, True, "B26A00"), after=4),
    P(T("23 of the 28 AlphaMissense-only positions are in ECD1; needs a pre-planned test.", 12), bullet=True, after=0),
], anchor=MSO_ANCHOR.TOP, name="col_findings")
card(17, 0.34 + cw2 + 0.25, 1.3, cw2, 3.65, AMBER_T, [
    P(T("Questions for discussion", 15, True, "B26A00"), after=6),
    P(T("Is the 657 vs 82 asymmetry about the variants, or about ESM1b's −7.5 cutoff for ABCA4?", 12), bullet=True, after=5),
    P(T("What can the focus set support? 131 variants at 110 positions, but only 28 positions carry an AlphaMissense-only variant; the effect size ranges from 0.40 to 1.49.", 12), bullet=True, after=5),
    P(T("What does the stability and burial gap in R² mean?", 12), bullet=True, after=5),
    P(T("Why ECD1 and not ECD2?", 12), bullet=True, after=0),
], anchor=MSO_ANCHOR.TOP, name="col_questions")
notes(17, """
SAY
The findings are on the left. The five-feature model predicts the direction of disagreement, with an ROC-AUC of 0.82 on held-out positions. For destabilisation, the direction is supported and the estimated size is uncertain. The ECD1 clustering is exploratory only. The questions I would like to discuss are on the right.

CUES
Point: left column
State: the five-feature model predicts the direction of disagreement (ROC-AUC 0.82 on held-out positions)
State: destabilisation: direction supported; estimated size uncertain
State: ECD1 clustering is exploratory only
Point: right column
Q: the four discussion questions, as written

BACKUP
- ESM1b calls 61.3% of all possible ABCA4 substitutions pathogenic (median score −8.83)
- Destabilisation size across checks: 0.40 (restricted C) to 1.49 (Firth), as on slide 19
- Other open questions: all 40 AlphaMissense-only and 86 of 91 ESM1b-only variants are labelled pathogenic, so what does "direction" mean in practice? Why does conservation lean towards AlphaMissense? What should someone do with an ABCA4 VUS when the predictors disagree?
""")

# 18: template text kept; Ms. Diya Choudhary added in bold on a line break after
# Dr. Ashar Malik, inside the same paragraph (hand edit, v5).
_ack = [sh for sh in S[17].shapes if sh.name == "Google Shape;201;p42"][0]
_para = [pp for pp in _ack.text_frame.paragraphs if "".join(rr.text for rr in pp.runs) == "Dr. Ashar Malik"]
assert len(_para) == 1
_pp = _para[0]._p
_br = etree.SubElement(_pp, qn("a:br")); _brpr = etree.SubElement(_br, qn("a:rPr")); _brpr.set("lang", "en"); _brpr.set("sz", "1400")
_r = etree.SubElement(_pp, qn("a:r")); _rpr = etree.SubElement(_r, qn("a:rPr")); _rpr.set("lang", "en"); _rpr.set("sz", "1400"); _rpr.set("b", "1")
etree.SubElement(_r, qn("a:t")).text = "Ms. Diya Choudhary"
_end = _pp.find(qn("a:endParaRPr"))
if _end is not None:                                       # endParaRPr must stay last
    _pp.remove(_end); _pp.append(_end)

notes(18, """
SAY
Thank you to Professor Ascher, Ms Choudhary and the Biosig group. I'm happy to take questions.

CUES
Thank: Professor Ascher, Ms Choudhary, the Biosig group
Next: invite questions
""")

# ======================================================================================
# 19. BACKUP (for questions): destabilisation under every robustness check
# ======================================================================================
prs.slides.add_slide(prs.slide_layouts[4])                    # TITLE_ONLY
set_title(19, "Backup: robustness of destabilisation")
brows = [("Primary (published cutoff −7.5)", 1.021, 0.079, 2.197),
         ("ESM1b cutoff −7.0", 0.955, 0.086, 2.233),
         ("ESM1b cutoff −8.0", 1.054, 0.070, 2.128),
         ("ESM1b cutoff −8.5", 0.886, 0.056, 1.732),
         ("ESM1b cutoff −9.0", 0.886, 0.044, 1.656),
         ("Charge feature swapped for volume", 1.032, 0.077, 2.181),
         ("Restricted C (stronger penalty)", 0.401, 0.028, 0.692),
         ("Firth penalised fit", 1.490, 0.774, 2.324)]
bl_w, bp_w = 3.1, 4.3
bpx0 = 0.34 + bl_w
blo, bhi = -0.3, 2.5
BPX = lambda v: bpx0 + (v - blo) / (bhi - blo) * bp_w
by0, bh = 1.45, 0.39
line(19, BPX(0), by0 - 0.05, BPX(0), by0 + len(brows) * bh, color=MID, width=1, dash=True)
for i, (lab, m_, lo, hi) in enumerate(brows):
    yc = by0 + i * bh + bh / 2
    textbox(19, 0.34, yc - 0.15, bl_w - 0.1, 0.3, [P(T(lab, 12, i == 0), after=0)], anchor=MSO_ANCHOR.MIDDLE, name=f"blab{i}", inset=0)
    line(19, BPX(lo), yc, BPX(hi), yc, color=BLUE, width=3)
    card(19, BPX(m_) - 0.07, yc - 0.07, 0.14, 0.14, BLUE, shape=MSO_SHAPE.OVAL, name=f"bdot{i}")
    textbox(19, bpx0 + bp_w + 0.1, yc - 0.15, 9.66 - (bpx0 + bp_w + 0.1), 0.3,
            [P(T(f"{m_:.2f} [{lo:.2f}, {hi:.2f}]", 11, False, DARK), after=0)], anchor=MSO_ANCHOR.MIDDLE, name=f"bval{i}", inset=0)
textbox(19, BPX(0) + 0.05, by0 + len(brows) * bh + 0.02, 2.5, 0.25,
        [P(T("AlphaMissense-direction →", 10, False, "00707C"), after=0)], name="baxr", inset=0)
textbox(19, 0.34, 4.72, 9.32, 0.3, [P(T("Destabilising change (DDmut, sign flipped as on slide 14): bootstrap mean and 95% CI, 1,000 position resamples. Every interval excludes zero.",
                                     10, False, MID), after=0)], name="bcap")
notes(19, """
SAY
(Only if asked.) The direction of the destabilisation association held in every check: five ESM1b cutoffs, the feature swap, a stronger penalty and the Firth fit. Every interval excludes zero. The estimated size varies from 0.40 to 1.49, so the evidence supports the direction rather than the magnitude.

CUES
Backup slide, for questions only
State: the direction of the destabilisation effect held in every check (five ESM1b cutoffs, feature swap, stronger penalty, Firth); every interval excludes zero
Limit: the estimated size varies, from 0.40 (stronger penalty) to 1.49 (Firth)

BACKUP
- Restricted C: grid 0.001-0.03. Firth: no C.
- At −9.0 the selection would pick a different feature set; the set is fixed from the published cutoff, as planned
""")

prs.save(OUT)
print("saved", OUT)

