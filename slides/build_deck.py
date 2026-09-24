"""Build the lay-audience BIOX7011 presentation from the supervisor's slide template.

    python slides/build_deck.py TEMPLATE.pptx OUTPUT.pptx

The template is not in the repo (slide 18 carries a team photo); the working copy is
~/Downloads/ABCA4_ESMvsAM_Matthew.pptx. The script never overwrites an existing output file.
Slide 18 (Acknowledgement) keeps the template's text and adds one line (Ms. Diya Choudhary).

Needs python-pptx (installed in the project environment but not in requirements.txt, because
nothing in the analysis or CI uses it).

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
    LAYOUT_BOXES.append((slide_no, name, x, y, w, h, [], 0, "CHART"))
    return ch


from pptx.enum.shapes import PP_PLACEHOLDER as PH

# ======================================================================================
# 1. Title
# ======================================================================================
t = placeholder(1, PH.CENTER_TITLE)
fill(t.text_frame, [P(T("When two AI tools disagree: what decides which one calls an ABCA4 variant harmful?",
                        34, True, DARK), after=0)], MSO_ANCHOR.BOTTOM)
LAYOUT_BOXES.append((1, "title", 0.34, 0.81, 9.32, 2.24, [P(T("When two AI tools disagree: what decides which one calls an ABCA4 variant harmful?", 34, True))], 0.08, None))
# Subtitle text kept from the template; supervisor names bold (hand edit, v5).
_sub = placeholder(1, PH.SUBTITLE).text_frame.paragraphs[2]
_run = _sub.runs[0]
assert _run.text == "Supervisors: Prof. David Ascher, Ms. Diya Choudhary", _run.text
_run.text = "Supervisors: "
_names = _sub.add_run(); _names.text = "Prof. David Ascher, Ms. Diya Choudhary"; _names.font.bold = True
notes(1, """
Hello, I'm Matthew Kabiotis. This is my BIOX7011 research project, supervised by Prof. David Ascher and Ms. Diya Choudhary.

In one sentence: two widely used AI tools, AlphaMissense and ESM1b, often disagree about whether a change in the ABCA4 protein is harmful. I asked whether the physical properties of the change can predict WHICH of the two tools raises the alarm.

One thing to hold on to throughout: this project models which tool calls a variant harmful when they disagree. It does not say which tool is right — there isn't yet a large enough set of lab-tested ABCA4 variants to settle that.
""")

# ======================================================================================
# 2. Background (divider)
# ======================================================================================
st = placeholder(2, PH.SUBTITLE)
fill(st.text_frame, [P(T("An inherited eye disease, the protein behind it, and the AI tools used to judge its variants",
                         20, False, MID), after=0)])
_t2 = placeholder(2, PH.CENTER_TITLE)                     # raised (hand edit, v5)
_t2.left, _t2.top, _t2.width, _t2.height = Emu(311700), Emu(348343), Emu(8520600), Emu(913946)
st.top = Emu(2175450)
LAYOUT_BOXES.append((2, "subtitle", 0.34, 3.10, 9.32, 0.87, [P(T("An inherited eye disease, the protein behind it, and the AI tools used to judge its variants", 20))], 0.08, None))
notes(2, """
First, some background, in three steps: the disease and the protein behind it; the kinds of genetic change we are dealing with; and the two AI tools that try to predict whether those changes are harmful.

No genetics or machine-learning knowledge is assumed — every technical term gets a plain explanation the first time it appears.
""")

# ======================================================================================
# 3. ABCA4 Protein Biology — domain map from UniProt P78363
# ======================================================================================
takeaway(3, "ABCA4 is a large transport protein in the eye. Faults in it cause Stargardt disease.")
textbox(3, 0.34, 1.78, 9.32, 1.55, [
    P(T("A protein is a chain of building blocks called amino acids. ABCA4's chain is ", 14),
      T("2,273", 14, True), T(" amino acids long.", 14), bullet=True, after=6),
    P(T("It works in the light-sensing cells of the retina, moving a vitamin-A by-product of the visual cycle across membranes so it doesn't build up into toxic deposits.", 14),
      bullet=True, after=6),
    P(T("Inheriting two faulty copies, one from each parent, causes Stargardt disease: a progressive loss of central vision.", 14),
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
    P(T("ECD", 11, True, TEAL), T(" = large loops on the far side of the membrane      ", 11, False, MID),
      T("NBD", 11, True, "B26A00"), T(" = the 'engines' that power transport", 11, False, MID), after=1),
    P(T("Dark bars", 11, True, DARK), T(" = 12 membrane-crossing segments", 11, False, MID), after=0)],
    name="legend")
textbox(3, 0.34, 4.72, 9.32, 0.3, [P(T("Map of the ABCA4 chain, amino acid 1 to 2,273. Source: UniProt entry P78363.", 10, False, MID), after=0)],
        name="caption")
notes(3, """
ABCA4 is a protein — a molecular machine built as one long chain of 2,273 amino acids, which are the building blocks of every protein.

It sits in the light-sensing cells of the retina, at the back of the eye, in the membranes of the stacked discs where light is captured. Each time light is detected, a vitamin A-derived molecule (all-trans-retinal) is released and combines with a membrane fat to form a compound called N-Ret-PE inside the disc. ABCA4's job is to flip that compound across the disc membrane so it can be cleared and the vitamin A re-used. When ABCA4 fails, N-Ret-PE lingers and reacts further into toxic by-products that build up as deposits (lipofuscin) in the retina's support layer, damaging it and then the light-sensing cells themselves.

Stargardt disease is inherited recessively: a person needs two faulty copies of the gene, one from each parent, to be affected. The result is a gradual loss of central vision.

The strip along the bottom is a map of the protein, drawn from the UniProt database entry P78363. The teal blocks, ECD1 and ECD2, are two large loops on the far side of the membrane. In these cells that side faces into the discs — the flattened stacks of membrane inside the light-sensing cells where light is captured. (The UniProt database labels this side 'extracellular', but in the retina it faces into the discs, not out of the cell.) The amber blocks, NBD1 and NBD2, are the parts that use energy to drive transport. The dark ticks are the 12 segments that cross the membrane. ECD1 will come back in Result #2.
""")

# ======================================================================================
# 4. Missense mutation landscape — our dataset composition (NEW)
# ======================================================================================
takeaway(4, "About a quarter of the ABCA4 variants in our dataset have no clinical verdict yet.")
textbox(4, 0.34, 1.78, 4.6, 3.2, [
    # hand edits, v5: "one-nucleotide"; Benign on its own line; the lab-testing line removed
    P(T("Missense variant: ", 14, True), T("a one-nucleotide change in the DNA that swaps one amino acid for another.", 14), after=10),
    P(T("Pathogenic", 14, True), T(" = judged to cause disease.  ", 14), after=10),
    P(T("Benign", 14, True), T(" = judged harmless.", 14), after=10),
    P(T("VUS", 14, True), T(" (variant of uncertain significance) = not yet known either way.", 14), after=0),
], name="defs")
bar_chart(4, 5.1, 1.75, 4.56, 2.95, ["Benign", "Pathogenic", "Uncertain (VUS)"],
          [("Variants", (1803, 841, 812))], [GREY], fmt='#,##0', maxv=2100, gap=55)
# colour the points individually
ch4 = S[3].shapes[-1].chart
for i, col in enumerate([GREY, DARK, AMBER]):
    pt = ch4.plots[0].series[0].points[i]
    pt.format.fill.solid(); pt.format.fill.fore_color.rgb = rgb(col)
textbox(4, 5.1, 4.72, 4.56, 0.3, [P(T("Of 3,456 curated variants, the 812 VUS are set aside: 2,644 are analysed", 10, False, MID), after=0, align=PP_ALIGN.CENTER)],
        name="caption")
notes(4, """
A missense variant is a one-letter change in the DNA that swaps one amino acid for another in the protein chain.

Each variant can carry a clinical label: pathogenic, meaning experts judge it to cause disease; benign, meaning it is judged harmless; or VUS — a variant of uncertain significance — meaning nobody can yet say. These labels are expert and database judgements, not certainties, and they can change as evidence accumulates.

Our dataset, curated by my supervisor, holds 3,456 ABCA4 missense variants after quality filters. 1,803 are labelled benign, 841 pathogenic, and 812 — about a quarter — are VUS. The variants come from four sources: gnomAD, a large catalogue of variants seen in the general population; ClinVar, a public clinical database; LOVD, a disease-variant database; and 51 variants classified by hand by expert curators (Cornelis et al.).

The filters: we started from 3,915 variants with measured properties, kept the 3,911 scored by both AI tools, and removed 455 from a cancer database (COSMIC), because a cancer label means something different from an inherited-disease one.

Then we set the 812 VUS aside, on my supervisor's instruction. Asking which tool called a variant harmful only means something when we know what the variant actually is — and for a VUS we don't. So everything from here on uses the 2,644 variants that do have a label.

The point of this slide: many variants are unresolved, lab testing is slow, so computer predictions matter — which is why it matters when they disagree.
""")

# ======================================================================================
# 5. How do AlphaMissense and ESM interpret variants?
# ======================================================================================
takeaway(5, "Both are AI 'predictors' of harm, but they learn from different information.",
         h=0.4, y=1.3)
card(5, 0.34, 1.9, 4.55, 2.3, AMBER_T, [
    P(T("ESM1b", 16, True, "B26A00"), after=4),
    P(T("A protein language model: it learned from a vast collection of natural protein sequences, a bit like predictive text for proteins.", 12), bullet=True, after=4),
    P(T("Scores how 'unexpected' the new amino acid is. Published cutoff: harmful at or below ", 12), T("−7.5", 12, True), T(".", 12), bullet=True, after=4),
    P(T("Reads long proteins in windows of 1,022 amino acids, so ABCA4 has to be read in overlapping pieces.", 12), bullet=True, after=0),
], anchor=MSO_ANCHOR.TOP, name="esm_card")
card(5, 5.11, 1.9, 4.55, 2.3, TEAL_T, [
    P(T("AlphaMissense", 16, True, "00707C"), after=4),
    P(T("Also learns from protein sequences, but adds the protein's predicted 3D shape, and is tuned using how common variants are in people and other primates.", 12), bullet=True, after=4),
    P(T("Gives a score from 0 to 1. Published cutoff: harmful at or above ", 12), T("0.564", 12, True), T("; 0.34 to 0.564 it calls 'ambiguous'.", 12), bullet=True, after=0),
], anchor=MSO_ANCHOR.TOP, name="am_card")
card(5, 0.34, 4.32, 9.32, 0.5, LIGHT, [
    P(T("On our 2,644 labelled variants:  ESM1b calls ", 13), T("54%", 13, True, "B26A00"), T(" harmful;  AlphaMissense calls ", 13),
      T("33%", 13, True, "00707C"), T(".", 13), after=0, align=PP_ALIGN.CENTER)], name="stat")
textbox(5, 0.34, 4.9, 9.32, 0.3, [P(T("Cutoffs are the tools' published ones, not chosen for this project: ESM1b, Brandes et al. 2023 (Nature Genetics); AlphaMissense, Cheng et al. 2023 (Science).",
                                     9, False, MID), after=0)], name="footnote")
notes(5, """
A predictor is a computer program that looks at a variant and outputs a score for how likely it is to be harmful. Both tools here are AI models, trained on enormous amounts of biological data.

ESM1b is a protein language model. In the same way predictive text learns which word tends to come next, ESM1b learned which amino acids tend to appear where, from a vast number of natural protein sequences. If a variant puts an amino acid somewhere evolution rarely allows, ESM1b finds it 'unexpected' and gives it a very negative score. Its published cutoff, from Brandes et al. 2023 in Nature Genetics, calls a variant harmful at −7.5 or below; the authors placed it where the score distributions of known disease-causing and harmless variants cross on their cross-gene benchmark. One practical quirk: it reads at most 1,022 amino acids at a time, so a 2,273-long protein like ABCA4 is read in overlapping windows.

AlphaMissense also learns from sequences, but it additionally uses the protein's predicted 3D shape. It is then fine-tuned using how common variants are in people and in other primates: variants seen in human or primate populations serve as its examples of 'harmless'. It gives a score between 0 and 1; its authors, Cheng et al. 2023 in Science, call 0.564 and above likely harmful and 0.34 to 0.564 'ambiguous' — cutoffs they set to reach 90% precision on ClinVar.

Important: neither cutoff was chosen for this project. We use each tool exactly as its authors published it.

On our 2,644 labelled variants, using only those published cutoffs, ESM1b calls 54.5% harmful and AlphaMissense calls 32.7%. That gap is the first hint that they will disagree a lot.
""")

# ======================================================================================
# 6. AIM (divider)
# ======================================================================================
_t6 = placeholder(6, PH.TITLE)                           # raised (hand edit, v5)
_t6.left, _t6.top = Emu(312504), Emu(609600)
textbox(6, 0.34, 2068830 / 914400, 9.32, 1.1, [
    P(T("When AlphaMissense and ESM1b disagree about a variant, can the variant's physical properties predict which tool calls it harmful?",
        18, False, DARK), after=8),
    P(T("We model which tool raises the alarm, not which tool is right.", 14, True, "00707C"), after=0)],
    name="aim")
notes(6, """
The aim, in one sentence: when the two tools disagree about a variant, can the physical properties of that change — for example, whether it destabilises the protein, or sits buried in its core — predict which of the two tools is the one calling it harmful?

Please keep the second line in mind: we are explaining the pattern of disagreement, not refereeing it. Deciding which tool is right would need lab-tested variants, which don't yet exist in enough numbers for ABCA4.
""")

# ======================================================================================
# 7. Why this aim? — 739 / 2,644 discordant (FP), direction split (NEW)
# ======================================================================================
takeaway(7, "The two tools disagree on more than a quarter of variants, and the disagreement on its own doesn't say which one to trust.", h=0.62)
card(7, 0.34, 1.95, 3.3, 2.1, TEAL_T, [
    P(T("739", 44, True, "00707C"), after=0, align=PP_ALIGN.CENTER),
    P(T("of 2,644 variants (28%)", 14, True), after=4, align=PP_ALIGN.CENTER),
    P(T("exactly one tool says 'harmful'", 12, False, MID), after=0, align=PP_ALIGN.CENTER)], name="bigstat")
textbox(7, 3.9, 1.95, 5.76, 1.95, [
    P(T("Discordance", 14, True), T(" simply means disagreement: one tool says harmful, the other says harmless.", 14), bullet=True, after=8),
    P(T("Without lab results we can't say who is right, but we can ask what kind of change each tool reacts to.", 14), bullet=True, after=8),
    P(T("That shows where each tool's judgement comes from, and when a user should be cautious.", 14), bullet=True, after=0),
], name="bullets")
# split bar 657 vs 82 (NEW)
tot = 739
x0, wbar = 0.34, 9.32
card(7, x0, 4.3, wbar * 657 / tot, 0.42, AMBER, [P(T("ESM1b alone says harmful: 657", 12, True, DARK), after=0)],
     shape=MSO_SHAPE.RECTANGLE, name="split_esm")
card(7, x0 + wbar * 657 / tot, 4.3, wbar * 82 / tot, 0.42, TEAL, [P(T("82", 12, True, "FFFFFF"), after=0, align=PP_ALIGN.CENTER)],
     shape=MSO_SHAPE.RECTANGLE, name="split_am", inset=0.02)
textbox(7, 5.66, 3.98, 4.0, 0.3, [P(T("AlphaMissense alone says harmful: 82 ↓", 11, True, "00707C"), after=0, align=PP_ALIGN.RIGHT)],
        name="am_label", inset=0)
textbox(7, 0.34, 4.74, 9.32, 0.28, [P(T("How the 739 disagreements split: 657 one way, 82 the other.", 10, False, MID), after=0)],
        name="caption")
notes(7, """
Why ask this question at all? Because the disagreement is large. Of our 2,644 labelled variants, the two tools disagree on 739 — about 28%. That is 'discordance': one tool says harmful, the other says harmless.

And the disagreement is lopsided: in 657 of those 739 cases it is ESM1b saying harmful and AlphaMissense saying harmless; only 82 go the other way.

For someone using these tools on a variant nobody understands yet, that is a real problem: which one do you trust? We can't answer that without lab tests. But we can ask a question that is answerable: what kind of change makes each tool raise the alarm? That tells us where each tool's judgement comes from — and so when to be cautious about it.
""")

# ======================================================================================
# 8. Methodology (divider)
# ======================================================================================
# no subtitle (hand edit, v5)
notes(8, """
The method in three moves: first, narrow the variants down to the clearest disagreements; second, write down — before fitting any model — which properties to use and what we expect them to do; third, test the result in several independent ways.
""")

# ======================================================================================
# 9. Methodology breakdown — cohort flow (FP counts) + three steps
# ======================================================================================
takeaway(9, "We studied 131 clear-cut disagreements, with the method written down in advance.", h=0.5)
flow = [("2,644", "labelled variants\nscored by both tools"), ("739", "of them disagree"),
        ("477", "left after removing 262\n'ambiguous' AlphaMissense scores"), ("131", "focus set, after setting aside\n346 population-database\n(gnomAD) variants")]
bw, gapw, fy, fh = 1.92, 0.55, 1.8, 1.25
for i, (num, lab) in enumerate(flow):
    fx = 0.34 + i * (bw + gapw)
    last = i == len(flow) - 1
    card(9, fx, fy, bw, fh, TEAL if last else LIGHT, [
        P(T(num, 24, True, "FFFFFF" if last else DARK), after=2, align=PP_ALIGN.CENTER),
        P(T(lab, 10, False, "FFFFFF" if last else MID), after=0, align=PP_ALIGN.CENTER)], name=f"flow{i}", inset=0.06)
    if not last:
        arrow(9, fx + bw + 0.1, fy + fh / 2 - 0.15, gapw - 0.2, 0.3)
textbox(9, 0.34 + 3 * (bw + gapw) + bw - 3.2, fy + fh + 0.03, 3.2, 0.3,
        [P(T("40 AlphaMissense-only · 91 ESM1b-only", 10, True, "00707C"), after=0, align=PP_ALIGN.RIGHT)], name="split", inset=0)
steps = [("1  Choose", "131 measured properties narrowed to 5, one per type of mechanism, without looking at the outcome."),
         ("2  Predict", "Wrote down in advance which tool's alarms each property should be linked to."),
         ("3  Test", "A statistical model, checked on data it hadn't seen and against shuffled data.")]
sw = (9.32 - 2 * 0.25) / 3
for i, (h_, txt) in enumerate(steps):
    card(9, 0.34 + i * (sw + 0.25), 3.42, sw, 1.3, BLUE_T, [
        P(T(h_, 14, True, "1A56B8"), after=4), P(T(txt, 12), after=0)], anchor=MSO_ANCHOR.TOP, name=f"step{i}")
textbox(9, 0.34, 4.8, 9.32, 0.3, [P(T("The unit throughout is the protein position, not the single variant: variants at one position share most of their properties.",
                                     10, False, MID), after=0)], name="footnote")
notes(9, """
Top row: how we got from 2,644 labelled variants to the 131 we modelled.

Of the 2,644, the tools disagree on 739. Next we removed 262 variants that AlphaMissense itself labels 'ambiguous' — its own scores between 0.34 and 0.564 — because AlphaMissense's authors say those scores are less reliable, so treating them as a confident 'harmless' would be unfair. That leaves 477. Finally, we set aside 346 variants that come from gnomAD, the general-population database, leaving 131 for the main analysis.

Why set the gnomAD variants aside? AlphaMissense learned what 'harmless' looks like partly from variants seen in human populations — exactly the kind of variant gnomAD collects. So for gnomAD variants, AlphaMissense has a built-in lean towards 'harmless', which would push them towards the ESM1b-only group for reasons unrelated to their physical properties. The data show that lean: AlphaMissense calls 18.8% of gnomAD variants harmful, against 59.0% of variants from the LOVD disease database. So the plan defined the main analysis without them, and treated 'with versus without gnomAD' as a robustness check. We re-ran everything with the gnomAD variants included, and no property changed direction.

The 131 split into 40 where only AlphaMissense says harmful and 91 where only ESM1b does. They sit at 110 different positions in the protein, and 28 of those positions carry an AlphaMissense-only variant.

A note on size. These numbers are smaller than in earlier versions of this work because in September my supervisor redefined the dataset: the expert-curated Cornelis classifications were brought in, and the VUS were removed from everything. That left 28 positions for the rarer group, fewer than the usual rule of thumb asks for five properties. We kept all five anyway, because cutting to three would have dropped one of the properties that had shown an effect — deciding what to keep based on what it showed is exactly what pre-registration forbids. Instead we added two checks, written down before running, that guard against small-sample problems without dropping anything.

The independent unit throughout is the protein position, not the individual variant. Several different variants can occur at the same position, and they share most of their measured properties — how buried that spot is, how conserved it is, and so on. Counting them as separate pieces of evidence would be like counting one witness several times: it would overstate how much evidence we have. So every test works on whole positions: cross-validation keeps all variants at a position together in the same split, the bootstrap resamples positions rather than variants, and the permutation test shuffles labels between whole positions.

Bottom row, the three steps:
1. Choose. Our dataset has 131 usable measured properties per variant. We removed near-duplicates and overlapping ones, then kept one representative for each type of mechanism — stability, evolutionary conservation, tolerance to variation in the population, burial inside the protein, and change in chemical charge. Crucially, this was done without looking at which tool called what.
2. Predict. Before fitting any model, we wrote down which tool's alarms each property should be linked to. Writing predictions down first is called pre-registration, and it stops us telling a story after the fact.

An honest caveat about that: the plan was written before any model was fitted, but the project was only put under version control (a dated, tamper-evident record of every change) after the analysis was complete. So nobody outside the project can independently verify that the predictions came first — you have to take our word for it, and a strict reader would treat the main results as exploratory. The exceptions are the checks added later — different ESM1b cutoffs, swapping one property, the dataset redefinition itself, and the two small-sample checks that came with it: their designs were committed to version control before they were run, so for those the order is verifiable.
3. Test. The model was always scored on variants it had not been trained on (cross-validation), compared against deliberately shuffled data, and re-run on 1,000 resampled versions of the data to see how stable each result is. The next section explains each of these.
""")

# ======================================================================================
# 10. Results (divider)
# ======================================================================================
_t10 = placeholder(10, PH.TITLE)                         # raised (hand edit, v5)
_t10.top = Emu(615964)
textbox(10, 0.34, 2205990 / 914400, 9.32, 0.8, [
    P(T("First each tool on its own, then what drives their disagreements", 18, False, DARK), after=0)], name="sub")
notes(10, """
Results come in two parts. First, how each tool performs on its own against the clinical labels we do have. Then the main analysis: what drives their disagreements.
""")

# ======================================================================================
# 11. ESM1b performance (NEW, labelled n = 2,644)
# ======================================================================================
takeaway(11, "ESM1b flags most variants labelled pathogenic, but also many labelled benign.")
bar_chart(11, 0.34, 1.75, 4.2, 2.95, ["Recall", "Specificity", "Precision", "MCC"],
          [("ESM1b", (0.813, 0.581, 0.475, 0.368))], [AMBER], fmt='0.00', maxv=1.0, gap=50)
textbox(11, 4.75, 1.75, 4.91, 3.0, [
    P(T("Recall 0.81: ", 13, True), T("of the 841 variants labelled pathogenic, it flagged 684.", 13), after=7),
    P(T("Specificity 0.58: ", 13, True), T("of the 1,803 labelled benign, it cleared 1,047.", 13), after=7),
    P(T("Precision 0.48: ", 13, True), T("of the 1,440 it flagged, fewer than half were labelled pathogenic.", 13), after=7),
    P(T("MCC 0.37: ", 13, True), T("one overall score of agreement with the labels, from −1 to 1, where 0 is no better than chance and 1 is perfect.", 13), after=0),
], name="defs")
textbox(11, 0.34, 4.72, 9.32, 0.3, [P(T("2,644 labelled variants (841 pathogenic, 1,803 benign). Published cutoff only (≤ −7.5); none of our measured properties.",
                                       10, False, MID), after=0)], name="caption")
notes(11, """
Before looking at disagreement, it's worth seeing how each tool does on its own. We used only the tool's published score and cutoff — for ESM1b, harmful at −7.5 or below — and none of our own measured properties. We compared its calls against the 2,644 variants that have a clinical label: 841 pathogenic and 1,803 benign. VUS are not part of the analysis, because they have no label to compare with. Remember these labels are clinical and database judgements, not certainties, so every measure here is agreement with the labels, not with the truth.

Four measures, each answering a plain question:
- Recall: of the variants labelled pathogenic, what share did the tool flag? ESM1b flagged 684 of 841, so 0.81.
- Specificity: of the variants labelled benign, what share did it leave unflagged? 1,047 of 1,803, so 0.58 — it flagged the other 756 as harmful, against their label.
- Precision: when the tool says 'harmful', how often does the label agree? 684 of the 1,440 it flagged, so 0.48.
- MCC, the Matthews correlation coefficient: a single overall score that balances all four kinds of outcome. It runs from −1 to 1; 0 means no better than chance, 1 means perfect agreement with the labels. ESM1b scores 0.37.

So ESM1b is sensitive but trigger-happy: it rarely misses a variant labelled pathogenic, but it also flags many labelled benign.

The template also asked for a Brier score. It is not included, because it is not computed anywhere in the analysis, and ESM1b's score is not a probability, so a Brier score would first need an extra calibration model.
""")

# ======================================================================================
# 12. AlphaMissense performance (NEW) + comparison + label caveat (PLAN §3, NEW 1,743/1,803)
# ======================================================================================
takeaway(12, "AlphaMissense flags fewer variants labelled benign, but misses more labelled pathogenic.", h=0.62)
bar_chart(12, 0.34, 1.88, 5.3, 2.2, ["Recall", "Specificity", "Precision", "MCC"],
          [("AlphaMissense", (0.639, 0.818, 0.621, 0.453)), ("ESM1b", (0.813, 0.581, 0.475, 0.368))],
          [TEAL, AMBER], fmt='0.00', maxv=1.05, legend=True, gap=70, label_size=10)
textbox(12, 5.85, 1.9, 3.81, 2.2, [
    P(T("Flagged ", 13), T("537 of 841", 13, True), T(" labelled pathogenic (missed 304).", 13), after=7),
    P(T("Cleared ", 13), T("1,475 of 1,803", 13, True), T(" labelled benign.", 13), after=7),
    P(T("Higher overall score: MCC ", 13), T("0.45", 13, True), T(" vs 0.37.", 13), after=0),
], name="facts")
card(12, 0.34, 4.18, 9.32, 0.82, AMBER_T, [
    P(T("Handle with care: ", 12, True, "B26A00"),
      T("1,743 of the 1,803 'benign' labels (97%) come from a population database, and AlphaMissense is tuned with population data. "
        "That favours AlphaMissense here, so these scores describe the tools on this dataset; they don't settle which is better.", 12),
      after=0)], name="caveat")
notes(12, """
Same test, same 2,644 labelled variants, using only AlphaMissense's published cutoff of 0.564.

AlphaMissense flagged 537 of the 841 variants labelled pathogenic — a recall of 0.64, so it missed 304. But it cleared 1,475 of the 1,803 labelled benign — a specificity of 0.82, flagging far fewer benign-labelled variants than ESM1b. When it says 'harmful', the label agrees 62% of the time (precision 0.62), and its overall MCC is 0.45 against ESM1b's 0.37.

So the two tools have opposite personalities: ESM1b is sensitive and trigger-happy; AlphaMissense is more cautious.

An important caution, shown in the box. 1,743 of the 1,803 benign labels — 97% — come from gnomAD, a database of variants seen in the general population, where a variant counts as benign largely because it is common. AlphaMissense is tuned partly using exactly that kind of population information. That gives AlphaMissense a built-in advantage on specificity here. These numbers describe how the tools behave on this dataset; they are not a verdict on which tool is better.

As on the previous slide, a Brier score is not included.
""")

# ======================================================================================
# 13. Discordance analysis — 2x2 agreement grid (NEW)
# ======================================================================================
takeaway(13, "When they disagree, nearly 9 times out of 10 it is ESM1b saying harmful and AlphaMissense saying harmless.", h=0.62)
gx, gy, cw, chh = 1.85, 2.42, 1.75, 1.0
textbox(13, gx, gy - 0.55, 2 * cw + 0.1, 0.3, [P(T("AlphaMissense says…", 12, True, "00707C"), after=0, align=PP_ALIGN.CENTER)], name="colhdr", inset=0)
textbox(13, gx, gy - 0.27, cw, 0.25, [P(T("harmful", 11, False, MID), after=0, align=PP_ALIGN.CENTER)], name="c1", inset=0)
textbox(13, gx + cw + 0.1, gy - 0.27, cw, 0.25, [P(T("harmless", 11, False, MID), after=0, align=PP_ALIGN.CENTER)], name="c2", inset=0)
textbox(13, 0.34, gy + 0.1, 1.45, 0.8, [P(T("ESM1b says…", 12, True, "B26A00"), after=2, align=PP_ALIGN.RIGHT),
                                       P(T("harmful", 11, False, MID), after=0, align=PP_ALIGN.RIGHT)], name="r1", inset=0.02)
textbox(13, 0.34, gy + chh + 0.35, 1.45, 0.4, [P(T("harmless", 11, False, MID), after=0, align=PP_ALIGN.RIGHT)], name="r2", inset=0.02)
cells = [(0, 0, "783", "both: harmful", LIGHT, DARK), (0, 1, "657", "ESM1b only", AMBER, DARK),
         (1, 0, "82", "AlphaMissense only", TEAL, "FFFFFF"), (1, 1, "1,122", "both: harmless", LIGHT, DARK)]
for r_, c_, num, lab, col, fc in cells:
    card(13, gx + c_ * (cw + 0.1), gy + r_ * (chh + 0.1), cw, chh, col,
         [P(T(num, 22, True, fc), after=0, align=PP_ALIGN.CENTER), P(T(lab, 10, False, fc), after=0, align=PP_ALIGN.CENTER)],
         name=f"cell{r_}{c_}", inset=0.04)
textbox(13, 5.75, 1.9, 3.91, 3.1, [
    P(T("The coloured squares are the 739 disagreements.", 13), after=8),
    P(T("In our focus set of 131: ", 13), T("91 ESM1b-only vs 40 AlphaMissense-only", 13, True), T(" (2.3 to 1).", 13), after=8),
    P(T("Our question: what makes a variant land in the rarer ", 13), T("AlphaMissense-only", 13, True, "00707C"), T(" group?", 13), after=8),
    P(T("This tells us which tool raises the alarm, not which one is right.", 13, True), after=0),
], name="text")
notes(13, """
This grid shows all 2,644 labelled variants sorted by what each tool says. In 783 both say harmful; in 1,122 both say harmless. The coloured squares are the disagreements: 657 where only ESM1b says harmful, and 82 where only AlphaMissense does.

In our focused set of 131 clear-cut disagreements, it is 91 against 40 — about 2.3 to 1.

So the question becomes concrete. Call the rarer group 'AlphaMissense-direction' — only AlphaMissense says harmful — and the common group 'ESM1b-direction'. What properties of a variant make it more likely to fall in the AlphaMissense-direction group?

Once more: this is a model of which tool raises the alarm. It is not a model of which tool is right.
""")

# ======================================================================================
# 14. Result #1 — AUC (FP), permutation (FP + NB), coefficients & CIs (NB; means = FP)
# ======================================================================================
takeaway(14, "Disagreement is predictable: changes that destabilise the protein are linked to AlphaMissense-only alarms.",
         h=0.62)
card(14, 0.34, 1.92, 3.25, 1.45, TEAL_T, [
    P(T("0.82", 30, True, "00707C"), T("  ROC-AUC", 13, True, "00707C"), after=3),
    P(T("How well the model sorts the two groups: 0.5 is a coin toss, 1.0 is perfect.", 12), after=0)],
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
textbox(14, fx0, 1.9, lab_w + plot_w + ver_w, 0.3, [P(T("Which tool's alarms is each property linked to?", 12, True), after=0)], name="fhdr", inset=0)
line(14, PX(0), ry0 - 0.05, PX(0), ry0 + len(rows) * rh - 0.05, color=MID, width=1, dash=True)
for i, (lab, pred, m_, lo, hi, ver, col) in enumerate(rows):
    yc = ry0 + i * rh + rh / 2 - 0.05
    textbox(14, fx0, yc - 0.21, lab_w, 0.42, [P(T(lab, 11, True), after=0), P(T(f"predicted: {pred}", 9, False, MID), after=0)],
            anchor=MSO_ANCHOR.MIDDLE, name=f"flab{i}", inset=0)
    line(14, PX(lo), yc, PX(hi), yc, color=col, width=3)
    dot = card(14, PX(m_) - 0.07, yc - 0.07, 0.14, 0.14, col, shape=MSO_SHAPE.OVAL, name=f"dot{i}")
    textbox(14, px0 + plot_w + 0.08, yc - 0.13, ver_w - 0.08, 0.26, [P(T(ver, 10, True, "1A56B8" if col == BLUE else MID), after=0)],
            anchor=MSO_ANCHOR.MIDDLE, name=f"fver{i}", inset=0)
axis_y = ry0 + len(rows) * rh - 0.02
textbox(14, PX(0) - 1.25, axis_y, 1.2, 0.25, [P(T("← ESM1b-direction", 9, False, "B26A00"), after=0, align=PP_ALIGN.RIGHT)], name="axl", inset=0)
textbox(14, PX(0) + 0.05, axis_y, 1.6, 0.25, [P(T("AlphaMissense-direction →", 9, False, "00707C"), after=0)], name="axr", inset=0)
textbox(14, fx0, axis_y + 0.3, lab_w + plot_w + ver_w, 0.3, [P(T("Bar crossing the dashed line = direction unclear.", 11, False, MID), after=0)], name="fcap", inset=0)
notes(14, """
This is the main result — the one we made predictions for in advance. The takeaway: disagreement between the tools is not random. It can be predicted from the variant's physical properties, and the stability property we predicted in advance behaves as expected. Burial points the predicted way but, on the redefined and smaller dataset, is no longer clear-cut.

Left, top — ROC-AUC. (On the slide the explanations are cut short; the full versions are here.) Imagine picking one AlphaMissense-direction variant and one ESM1b-direction variant at random: the ROC-AUC is the chance the model ranks them the right way round. 0.5 is a coin toss, 1.0 is perfect. Our model scores 0.82 (plus or minus 0.075 across the five test splits), always measured on variants it was not trained on.

Left, bottom — permutation test: the card says the shuffled labels never matched the real result. In full: to check the method can't manufacture a good score out of nothing, we shuffled which variants were labelled AlphaMissense-direction — shuffling whole protein positions, not single variants — 200 times, and re-fitted and re-scored the model each time. The shuffled runs averaged 0.49 — chance, as they should — and the best of the 200 reached only 0.73. None reached the real model's 0.82, which gives p < 0.005: less than a 1-in-200 chance of a result this strong by luck.

For the shuffle test, the model's one tuning setting (how strongly it is held back from overfitting) was fixed at a single value, so all 201 runs were identical apart from the labels; in the main result that setting is chosen afresh inside each cross-validation split. On this dataset the two procedures happen to give the same real-data score, 0.821.

Right — which tool's alarms each property is linked to. In the model, a property on the right shifts the predicted direction toward AlphaMissense; one on the left, toward ESM1b. This is an association, not proof of cause. The slide carries only one reading instruction, so here is the rest. The dot is the best estimate of the property's effect; the bar is the 95% confidence interval, found by re-running the analysis on 1,000 resampled versions of the data (a bootstrap) and taking the middle 95% of results. If the bar crosses the dashed zero line, we can't tell which way that property leans.

- Destabilising change (predicted stability change): predicted to be linked to AlphaMissense-only alarms — confirmed, the whole bar is on the right.
- Buried inside the protein (packing density): predicted toward AlphaMissense — not confirmed on this dataset. The estimate still points toward AlphaMissense, but the bar just crosses zero. On the larger dataset used before the September redefinition it was confirmed; with fewer examples the evidence is weaker, which is the risk we flagged when we decided to keep all five properties.
- Conserved in evolution: predicted toward ESM1b — not confirmed. Its bar crosses zero, so the data can't tell the direction. That is not the same as proving the prediction wrong.
  If asked: the estimate actually leaned the opposite way to the prediction (toward AlphaMissense), and that reversal became statistically clear once the gnomAD variants were included (the interval then excludes zero) — both in the full five-property model and in smaller models with fewer properties, all fitted with gnomAD included. Other ways of measuring conservation pointed the same way. Because it did not reach significance in the main 131-variant analysis, by the rule set in advance it is reported as exploratory, not as a finding. (Publication notebook §6.2–6.3.)
- Constrained in the human population: predicted toward ESM1b — also not confirmed; the bar crosses zero.
- Charge change: no valid prediction was made in advance, so it confirms nothing, and its bar crosses zero.

Technical note for questions: the plotted values are standardised model coefficients, with signs oriented to the property as named — for example the raw stability score is negative when destabilising, so its coefficient of −1.02 is shown as +1.02 for 'destabilising change'.

Robustness: the confirmed stability result held under all four checks planned in advance — at all five ESM1b cutoffs (−7.0 to −9.0); with the charge property swapped for a volume-change property (the effect barely moved, −1.02 to −1.03); with a stronger penalty on the model (a smaller effect, −0.40, still clear of zero); and with Firth's small-sample correction (−1.49, further from zero). Including the gnomAD variants changed no directions.
""")

# ======================================================================================
# 15. Result #2 — ECD1 (NB §6.9, EXPLORATORY)
# ======================================================================================
card(15, 7.55, 0.1, 2.11, 0.4, AMBER, [P(T("EXPLORATORY", 13, True, DARK), after=0, align=PP_ALIGN.CENTER)], name="tag", inset=0.04)
takeaway(15, "AlphaMissense-only alarms cluster in one region: ECD1, the first large loop on the far side of the membrane.", h=0.62)
bar_chart(15, 0.34, 1.8, 4.7, 2.2, ["ECD1", "ECD2", "NBD1", "NBD2", "Membrane segments", "Small far-side loops", "Cell-interior side"],
          [("% positions", (60.5, 11.8, 11.1, 9.1, 0.0, 0.0, 0.0))], [GREY], horizontal=True, fmt='0.0"%"', maxv=74, gap=35, label_size=9)
ch15 = S[14].shapes[-1].chart
pt = ch15.plots[0].series[0].points[0]; pt.format.fill.solid(); pt.format.fill.fore_color.rgb = rgb(TEAL)
textbox(15, 5.2, 1.8, 4.46, 2.25, [
    P(T("60.5% of ECD1's positions", 12, True), T(" have an AlphaMissense-only variant, against 6.9% elsewhere: about 20 times the odds.", 12), after=5),
    P(T("23 of the 28", 12, True), T(" AlphaMissense-only positions lie in ECD1.", 12), after=5),
    P(T("ECD2, a similar far-side loop, is only 11.8%. The 3D shape is less certain in ECD1, which explains part of the pattern, not all.", 12), after=5),
    P(T("Spotted after the main analysis: needs confirming in a test designed in advance.", 12, True, "B26A00"), after=0),
], name="text")
# Mini version of slide 3's map (same UniProt boundaries), ECD1 highlighted, ECD2 marked for contrast
mL, mR = 0.6, 9.4
MX = lambda pos: mL + (pos - 1) / (2273 - 1) * (mR - mL)
MY, MH = 4.42, 0.26
card(15, mL, MY, mR - mL, MH, LIGHT, shape=MSO_SHAPE.RECTANGLE, name="mchain")
for s_, e_ in TMS:
    card(15, MX(s_), MY - 0.04, max(MX(e_) - MX(s_), 0.04), MH + 0.08, "9E9E9E", shape=MSO_SHAPE.RECTANGLE, name="mtm")
card(15, MX(929), MY, MX(1160) - MX(929), MH, "FFE0B2", [P(T("NBD1", 9, False, MID), after=0, align=PP_ALIGN.CENTER)],
     shape=MSO_SHAPE.RECTANGLE, name="mNBD1", inset=0.01)
card(15, MX(1938), MY, MX(2170) - MX(1938), MH, "FFE0B2", [P(T("NBD2", 9, False, MID), after=0, align=PP_ALIGN.CENTER)],
     shape=MSO_SHAPE.RECTANGLE, name="mNBD2", inset=0.01)
card(15, MX(1398), MY, MX(1727) - MX(1398), MH, TEAL_T, [P(T("ECD2 · 11.8%", 10, True, "00707C"), after=0, align=PP_ALIGN.CENTER)],
     shape=MSO_SHAPE.RECTANGLE, line=TEAL, name="mECD2", inset=0.01)
card(15, MX(43), MY - 0.05, MX(646) - MX(43), MH + 0.1, TEAL, [P(T("ECD1 · 60.5%", 11, True, "FFFFFF"), after=0, align=PP_ALIGN.CENTER)],
     shape=MSO_SHAPE.RECTANGLE, name="mECD1", inset=0.01)
textbox(15, 0.34, 4.12, 9.32, 0.26, [P(T("Where ECD1 sits on the ABCA4 chain (the map from slide 3):", 10, True, MID), after=0)], name="mhdr", inset=0.02)
textbox(15, 0.34, 4.8, 9.32, 0.3, [P(T("% = share of that region's positions (110 in the focus set) with at least one AlphaMissense-only variant. Regions from UniProt P78363.",
                                     9, False, MID), after=0)], name="caption")
notes(15, """
Please note the label: this result is EXPLORATORY. We noticed it after the main analysis was finished; it was not predicted in advance, so it is a lead to follow up, not a confirmed finding.

The chart shows, for each region of the protein, the share of positions in our focus set that carry at least one AlphaMissense-direction variant. ECD1 — the first large loop on the far side of the membrane, facing into the discs, shown highlighted on the same protein map as slide 3 — stands out: 23 of its 38 positions, 60.5%, carry an AlphaMissense-only variant, against 5 of 72 positions everywhere else, 6.9%. Put the other way round, 23 of the 28 positions with an AlphaMissense-only variant (82%) lie in ECD1. Careful with the wording: it is not that ECD1 'accounts for 60.5% of positions' — 60.5% is the share of ECD1's own positions affected. That is roughly twenty times the odds (odds ratio 20.5; Fisher's exact test p ≈ 2 × 10⁻⁹). Because we went looking after the fact, that p-value overstates the evidence somewhat, which is another reason to treat it as a lead.

It is not just about being on the far side of the membrane: ECD2, the other large far-side loop, is only 11.8% (2 of 17; odds ratio 11.5 comparing ECD1 with ECD2).

One possible explanation is technical. AlphaFold — the structure predictor AlphaMissense is built on — is less confident about ECD1's shape: 31.5% of its positions fall below AlphaFold's usual confidence threshold of 70, against 3.9% in NBD1. When we allow for that confidence in the model, the ECD1 effect shrinks but remains — in model-fit terms, adding ECD1 improves the fit by 7.9 log-likelihood units on its own and still by 5.8 after allowing for confidence.

So: a striking regional pattern, partly but not wholly explained by structural uncertainty, and in need of an independent, pre-planned test.
""")

# ======================================================================================
# 16. Result #3 — circularity (NEW R² per tool; asymmetry & CI from FP / NB)
# ======================================================================================
takeaway(16, "The structural properties explain AlphaMissense's own scores better than ESM1b's, so Result #1 may partly reflect how AlphaMissense is built.",
         h=0.62)
bar_chart(16, 0.34, 1.82, 5.25, 2.9, ["Conserved in evolution", "Stability + burial", "Destabilising change", "Buried inside protein", "Constrained in people"],
          [("AlphaMissense", (35.1, 30.3, 24.1, 11.4, 0.2)), ("ESM1b", (35.2, 20.3, 15.3, 8.7, 0.1))],
          [TEAL, AMBER], horizontal=True, fmt='0.0"%"', maxv=46, legend=True, gap=45, label_size=9)
textbox(16, 5.8, 1.82, 3.86, 3.2, [
    P(T("Circularity: ", 13, True), T("finding a pattern the tool was built to produce, then mistaking it for biology.", 13), after=8),
    P(T("Stability + burial explain 9.9 percentage points more of AlphaMissense's scores (95% CI 6.8 to 13.4).", 13), after=8),
    P(T("Conservation explains both tools equally (35%), so it can't explain which way they disagree.", 13), after=8),
    P(T("Design or biology? Only lab-tested variants can tell.", 13, True), after=0),
], name="text")
textbox(16, 0.34, 4.72, 5.25, 0.3, [P(T("% of each tool's scores explained, across all 2,644 labelled variants.", 10, False, MID), after=0)],
        name="caption")
notes(16, """
The honest worry about Result #1 is circularity: AlphaMissense uses the protein's predicted 3D shape, and the confirmed property, stability, is itself structural — as is burial. So maybe we have simply rediscovered how AlphaMissense was built, and mistaken it for biology.

To check, we asked how much of each tool's raw scores each property can explain, across all 2,644 labelled variants — not just the disagreements, so the check is independent of the main analysis. (Statistically, this is R², the share of variation explained.)

- Stability and burial together explain 30.3% of AlphaMissense's scores but only 20.3% of ESM1b's — a gap of 9.9 percentage points, with a 95% confidence interval of 6.8 to 13.4 from 1,000 resamples. So the structural properties do line up more with AlphaMissense.
- The confirmed property, stability, shows such a gap on its own; so does burial, which the main model no longer confirms. The properties with no gap are all among those the model does not confirm.

Two results point the other way, and they are reassuring:
- Evolutionary conservation is the single strongest property — it explains 35% of both tools' scores — yet it explains them equally, so it carries no direction: it can't explain which way the tools disagree. Consistent with that, it contributed essentially nothing to the disagreement model's predictions. A model that was secretly just measuring 'harmfulness' would have been dominated by it.
- Constraint in the human population, a possible back door for population data, explains almost nothing of either tool (0.2% and 0.1%).

So two readings remain open. Either the structural pattern restates AlphaMissense's design, or structure genuinely drives disease, AlphaMissense captures it, and ESM1b — which reads sequence only — has a blind spot. This analysis cannot separate the two; a large enough set of lab-tested ABCA4 variants could.
""")

# ======================================================================================
# 17. Conclusion and future work
# ======================================================================================
takeaway(17, "Where these tools disagree is not random, and knowing why helps show when each tool's call needs extra caution.", h=0.62)
cols = [("What we found", TEAL_T, "00707C", [
            "Disagreement is predictable (ROC-AUC 0.82).",
            "Destabilising changes are linked to AlphaMissense-only alarms.",
            "A hotspot in ECD1 (exploratory)."]),
        ("What it doesn't show", AMBER_T, "B26A00", [
            "Which tool is right: there isn't yet a large set of lab-tested ABCA4 variants to check against.",
            "It may partly mirror AlphaMissense's design.",
            "Anything beyond one protein.",
            "Predictions were written down first, but that order can't be independently verified."]),
        ("Next steps", BLUE_T, "1A56B8", [
            "Compare with lab-measured ABCA4 variants.",
            "Test the ECD1 pattern with a plan fixed in advance.",
            "Repeat in other proteins."])]
cw3 = (9.32 - 2 * 0.25) / 3
for i, (hdr, bg, fc, items) in enumerate(cols):
    paras = [P(T(hdr, 15, True, fc), after=6)] + [P(T(it, 12), bullet=True, after=5) for it in items]
    card(17, 0.34 + i * (cw3 + 0.25), 1.95, cw3, 3.0, bg, paras, anchor=MSO_ANCHOR.TOP, name=f"col{i}")
notes(17, """
To wrap up.

What we found: when AlphaMissense and ESM1b disagree about an ABCA4 variant, which one raises the alarm is predictable from the variant's properties (ROC-AUC 0.82, far above chance). Of the two structural predictions made in advance, stability was confirmed: changes that destabilise the protein are linked to AlphaMissense being the one to call them harmful, and that held under all four robustness checks planned in advance. Burial pointed the same way but was not confirmed on the redefined, smaller dataset. The two evolutionary predictions were not confirmed — the data could not tell their direction. And, as an exploratory lead, AlphaMissense-only alarms cluster in ECD1.

What it doesn't show: which tool is right — there isn't yet a large set of lab-tested ABCA4 variants to check against. Part of the structural pattern may reflect how AlphaMissense is built rather than biology. And everything here is about one unusually long, highly structured protein. The predictions were written down before any model was fitted, but version control only began after the analysis was finished, so that order can't be independently verified — strictly, the main results should be read as exploratory; only the later checks — the robustness analyses and the September dataset redefinition — have a verifiable design-first record. It is also worth saying that the benign labels are mostly population-based, and that the tools that produced some of the measured properties are inferred from the data file rather than confirmed.

Next steps:
- Compare against variants whose effect has been measured in the lab, to find out which tool's alarms are more often correct in each situation.
- Test the ECD1 pattern with an analysis designed in advance, ideally on independent data.
- Repeat the approach in other proteins, to see whether the structural pattern is general.
- Record the exact versions of the ClinVar, gnomAD and AlphaMissense data used, and obtain a proteome-wide ESM1b baseline, to tighten the comparison.

Thank you.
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

prs.save(OUT)
print("saved", OUT)

