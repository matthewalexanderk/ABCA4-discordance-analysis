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
fill(t.text_frame, [P(T("What decides which AI tool calls an ABCA4 variant harmful?",
                        34, True, DARK), after=0)], MSO_ANCHOR.BOTTOM)
LAYOUT_BOXES.append((1, "title", 0.34, 0.81, 9.32, 2.24, [P(T("What decides which AI tool calls an ABCA4 variant harmful?", 34, True))], 0.08, None))
# Subtitle text kept from the template; supervisor names bold (hand edit, v5).
_sub = placeholder(1, PH.SUBTITLE).text_frame.paragraphs[2]
_run = _sub.runs[0]
assert _run.text == "Supervisors: Prof. David Ascher, Ms. Diya Choudhary", _run.text
_run.text = "Supervisors: "
_names = _sub.add_run(); _names.text = "Prof. David Ascher, Ms. Diya Choudhary"; _names.font.bold = True
notes(1, """
Hi, I'm Matthew Kabiotis. This is my BIOX7011 research project, supervised by Prof. David Ascher and Ms. Diya Choudhary.

AlphaMissense and ESM1b are two AI tools that predict whether a change in a protein is harmful. For the ABCA4 protein they often disagree. I looked at whether the physical properties of a change can predict which of the two tools calls it harmful.

This project looks at which tool flags a variant when they disagree. It doesn't tell us which tool is right. For that we'd need a large set of lab-tested ABCA4 variants, and there isn't one yet.
""")

# ======================================================================================
# 2. Background (divider)
# ======================================================================================
st = placeholder(2, PH.SUBTITLE)
fill(st.text_frame, [P(T("Stargardt disease, the ABCA4 protein and the two AI tools that judge its variants",
                         20, False, MID), after=0)])
_t2 = placeholder(2, PH.CENTER_TITLE)                     # raised (hand edit, v5)
_t2.left, _t2.top, _t2.width, _t2.height = Emu(311700), Emu(348343), Emu(8520600), Emu(913946)
st.top = Emu(2175450)
LAYOUT_BOXES.append((2, "subtitle", 0.34, 3.10, 9.32, 0.87, [P(T("Stargardt disease, the ABCA4 protein and the two AI tools that judge its variants", 20))], 0.08, None))
notes(2, """
I'll start with some background on the disease and the protein behind it, the kinds of genetic change involved, and the two AI tools.

I'm not assuming any genetics or machine learning background, so I'll explain each technical term when it first comes up.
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
ABCA4 is a protein, which is a long chain of building blocks called amino acids. ABCA4's chain is 2,273 amino acids long.

It sits in the light-sensing cells of the retina, in the membranes of the stacked discs where light is captured. Each time light is detected, a molecule made from vitamin A (all-trans-retinal) is released and combines with a membrane fat to form a compound called N-Ret-PE inside the disc. ABCA4 flips that compound across the disc membrane so it can be cleared and the vitamin A reused. When ABCA4 doesn't work, N-Ret-PE builds up and turns into toxic deposits (lipofuscin) in the retina's support layer. That damages the support layer first and then the light-sensing cells.

Stargardt disease is recessive, so a person needs two faulty copies of the gene, one from each parent. It causes a gradual loss of central vision.

The strip along the bottom is a map of the protein from UniProt entry P78363. The teal blocks, ECD1 and ECD2, are two large loops on the far side of the membrane. In these cells that side faces into the discs. UniProt calls it 'extracellular', but in the retina it faces into the discs rather than out of the cell. The amber blocks, NBD1 and NBD2, use energy to drive the transport, and the dark ticks are the 12 segments that cross the membrane. ECD1 comes up again in Result #2.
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
textbox(4, 5.1, 4.72, 4.56, 0.3, [P(T("3,456 curated variants; 812 VUS set aside; 2,644 analysed", 10, False, MID), after=0, align=PP_ALIGN.CENTER)],
        name="caption")
notes(4, """
A missense variant is a one-letter change in the DNA that swaps one amino acid for another in the protein.

Variants can have a clinical label. Pathogenic means experts think it causes disease, benign means they think it's harmless, and VUS, a variant of uncertain significance, means nobody can say yet. These labels are expert and database judgements, so they can change as more evidence comes in.

The dataset was curated by my supervisor. After quality filters it has 3,456 ABCA4 missense variants. 1,803 are labelled benign, 841 pathogenic and 812 VUS, so about a quarter are VUS. They come from four sources. gnomAD is a large catalogue of variants seen in the general population, ClinVar is a public clinical database, LOVD is a disease-variant database, and 51 variants were classified by hand by expert curators (Cornelis et al.).

To get there I started from 3,915 variants with measured properties, kept the 3,911 that both tools had scored, and removed 455 from a cancer database (COSMIC), because a cancer label means something different from an inherited-disease label.

Then, on my supervisor's instruction, I set the 812 VUS aside. Asking which tool called a variant harmful only makes sense if we know what the variant actually is, and for a VUS we don't. Everything from here on uses the 2,644 variants that have a label.

This slide matters because a lot of variants are still unresolved and lab testing is slow, so people rely on computer predictions. That's why it matters when the predictions disagree.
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
A predictor is a program that takes a variant and gives a score for how likely it is to be harmful. Both of these are AI models trained on huge amounts of biological data.

ESM1b is a protein language model. Predictive text learns which word tends to come next, and in a similar way ESM1b learned which amino acids tend to appear where, from a very large number of natural protein sequences. If a variant puts an amino acid somewhere evolution rarely allows, ESM1b finds it unexpected and gives it a very negative score. Brandes et al. 2023 in Nature Genetics put its cutoff at −7.5 or below for harmful, where the scores of known disease-causing and harmless variants cross over on their benchmark. It can only read 1,022 amino acids at a time, so a 2,273-long protein like ABCA4 has to be read in overlapping windows.

AlphaMissense also learns from sequences, but it uses the protein's predicted 3D shape as well. It's then tuned using how common variants are in people and other primates, with variants seen in human or primate populations used as examples of harmless ones. It gives a score from 0 to 1. Its authors, Cheng et al. 2023 in Science, call 0.564 and above likely harmful and 0.34 to 0.564 ambiguous, and they picked those cutoffs to reach 90% precision on ClinVar.

I didn't choose either cutoff. I used each tool exactly as its authors published it.

On the 2,644 labelled variants, with those cutoffs, ESM1b calls 54.5% harmful and AlphaMissense calls 32.7%. That gap already suggests they'll disagree a lot.
""")

# ======================================================================================
# 6. AIM (divider)
# ======================================================================================
_t6 = placeholder(6, PH.TITLE)                           # raised (hand edit, v5)
_t6.left, _t6.top = Emu(312504), Emu(609600)
textbox(6, 0.34, 2068830 / 914400, 9.32, 1.1, [
    P(T("When AlphaMissense and ESM1b disagree about a variant, can the variant's physical properties predict which tool calls it harmful?",
        18, False, DARK), after=8),
    P(T("This looks at which tool flags a variant. It can't say which tool is right.", 14, True, "00707C"), after=0)],
    name="aim")
notes(6, """
The aim is to see whether, when the two tools disagree about a variant, the physical properties of the change can predict which tool is the one calling it harmful. For example, whether the change destabilises the protein or sits buried in its core.

This explains the pattern of disagreement. Working out which tool is right would need lab-tested variants, and there aren't enough of those for ABCA4 yet.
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
    P(T("Discordance", 14, True), T(" means one tool says harmful and the other says harmless.", 14), bullet=True, after=8),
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
The disagreement is large. Of the 2,644 labelled variants, the two tools disagree on 739, about 28%. I'll call that discordance, where one tool says harmful and the other says harmless.

It's also lopsided. In 657 of the 739 cases ESM1b says harmful and AlphaMissense says harmless, and only 82 go the other way.

If you're using these tools on a variant nobody understands yet, that's a real problem, because you don't know which one to trust. We can't settle that without lab tests. What I can look at is what kind of change makes each tool flag a variant. That tells us where each tool's judgement comes from and when to be careful with it.
""")

# ======================================================================================
# 8. Methodology (divider)
# ======================================================================================
# no subtitle (hand edit, v5)
notes(8, """
The method has three parts. First I narrowed the variants down to the clearest disagreements. Then, before fitting any model, I wrote down which properties to use and what I expected them to do. Then I tested the result in several separate ways.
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
         ("2  Predict", "Wrote down in advance which tool each property should be linked to."),
         ("3  Test", "A statistical model, checked on data it hadn't seen and against shuffled data.")]
sw = (9.32 - 2 * 0.25) / 3
for i, (h_, txt) in enumerate(steps):
    card(9, 0.34 + i * (sw + 0.25), 3.42, sw, 1.3, BLUE_T, [
        P(T(h_, 14, True, "1A56B8"), after=4), P(T(txt, 12), after=0)], anchor=MSO_ANCHOR.TOP, name=f"step{i}")
textbox(9, 0.34, 4.8, 9.32, 0.3, [P(T("Each protein position counts once, because variants at the same position share most of their properties.",
                                     10, False, MID), after=0)], name="footnote")
notes(9, """
The top row shows how I got from 2,644 labelled variants to the 131 I modelled.

The tools disagree on 739 of the 2,644. I then removed 262 variants that AlphaMissense itself labels ambiguous, with scores between 0.34 and 0.564. Its authors say those scores are less reliable, so it wouldn't be fair to treat them as a confident 'harmless'. That leaves 477. Finally I set aside 346 variants from gnomAD, the general-population database, which leaves 131 for the main analysis.

I set the gnomAD variants aside because AlphaMissense partly learned what 'harmless' looks like from variants seen in human populations, which is exactly what gnomAD collects. That gives AlphaMissense a built-in lean towards calling gnomAD variants harmless, which would push them into the ESM1b-only group for reasons that have nothing to do with their physical properties. You can see it in the data. AlphaMissense calls 18.8% of gnomAD variants harmful, compared with 59.0% of variants from the LOVD disease database. So the plan left them out of the main analysis and used them as a robustness check. When I re-ran everything with them included, no property changed direction.

The 131 split into 40 where only AlphaMissense says harmful and 91 where only ESM1b does. They sit at 110 positions in the protein, and 28 of those positions have an AlphaMissense-only variant.

These numbers are smaller than in earlier versions of this work. In September my supervisor redefined the dataset. The Cornelis classifications were brought in and the VUS were removed from everything. That left 28 positions for the rarer group, which is fewer than the usual rule of thumb for five properties. I kept all five anyway. Cutting to three would have dropped one of the properties that had shown an effect, and choosing what to keep based on the results is what pre-registration is meant to stop. Instead I added two extra checks, written down before running, that deal with small samples without dropping anything.

Each position counts as one unit, not each variant. Several variants can occur at the same position and they share most of their measured properties, like how buried or how conserved that spot is. Counting them separately would be like counting one witness several times, and it would overstate the evidence. So every test works on whole positions. Cross-validation keeps all variants at a position in the same split, the bootstrap resamples positions, and the permutation test shuffles labels between whole positions.

The bottom row is the three steps.
1. Choose. The dataset has 131 usable measured properties per variant. I removed near-duplicates and overlapping ones, then kept one for each type of mechanism: stability, evolutionary conservation, tolerance to variation in the population, burial inside the protein, and change in charge. I did this without looking at which tool called what.
2. Predict. Before fitting any model, I wrote down which tool each property should be linked to. Writing predictions down first is called pre-registration, and it stops you making up a story afterwards.

There is one problem with that. The plan was written before any model was fitted, but I only started using version control, a dated record of every change, after the analysis was done. So nobody outside the project can check that the predictions came first, and a strict reader would treat the main results as exploratory. The later checks are different. The ESM1b cutoffs, the property swap, the dataset redefinition and the two small-sample checks were all committed to version control before they were run, so their order can be checked.
3. Test. The model was always scored on variants it hadn't been trained on (cross-validation), compared against shuffled data, and re-run on 1,000 resampled versions of the data to see how stable each result is. I'll go through these in the next section.
""")

# ======================================================================================
# 10. Results (divider)
# ======================================================================================
_t10 = placeholder(10, PH.TITLE)                         # raised (hand edit, v5)
_t10.top = Emu(615964)
textbox(10, 0.34, 2205990 / 914400, 9.32, 0.8, [
    P(T("First each tool on its own, then what drives their disagreements", 18, False, DARK), after=0)], name="sub")
notes(10, """
The results come in two parts. First, how each tool does on its own against the clinical labels. Then the main analysis of what drives their disagreements.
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
Before looking at disagreement, it's useful to see how each tool does on its own. I used only the tool's published score and cutoff, which for ESM1b is harmful at −7.5 or below, and none of the measured properties. I compared its calls with the 2,644 variants that have a clinical label, 841 pathogenic and 1,803 benign. These labels are clinical and database judgements, so everything here measures agreement with the labels rather than with the truth.

There are four measures.
- Recall is the share of variants labelled pathogenic that the tool flagged. ESM1b flagged 684 of 841, so 0.81.
- Specificity is the share of variants labelled benign that it didn't flag. That's 1,047 of 1,803, so 0.58. It flagged the other 756 as harmful even though they're labelled benign.
- Precision is how often the label agrees when the tool says harmful. That's 684 of the 1,440 it flagged, so 0.48.
- MCC, the Matthews correlation coefficient, is one overall score that takes all four kinds of outcome into account. It runs from −1 to 1, where 0 is no better than chance and 1 is perfect agreement with the labels. ESM1b scores 0.37.

So ESM1b is sensitive but trigger-happy. It rarely misses a variant labelled pathogenic, but it also flags a lot of variants labelled benign.

The template asked for a Brier score as well. I haven't included one because it isn't computed in the analysis, and ESM1b's score isn't a probability, so a Brier score would need an extra calibration model first.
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
    P(T("1,743 of the 1,803 'benign' labels (97%) come from a population database, and AlphaMissense is tuned with population data. "
        "That favours AlphaMissense here, so these scores describe the tools on this dataset and don't show which is better.", 12),
      after=0)], name="caveat")
notes(12, """
This is the same test on the same 2,644 labelled variants, using AlphaMissense's published cutoff of 0.564.

AlphaMissense flagged 537 of the 841 variants labelled pathogenic, a recall of 0.64, so it missed 304. It cleared 1,475 of the 1,803 labelled benign, a specificity of 0.82, so it flags far fewer benign-labelled variants than ESM1b. When it says harmful the label agrees 62% of the time (precision 0.62), and its MCC is 0.45 compared with 0.37 for ESM1b.

So the two tools behave very differently. ESM1b is sensitive and trigger-happy, and AlphaMissense is more cautious.

The box at the bottom is an important caveat. 1,743 of the 1,803 benign labels, 97%, come from gnomAD, the general-population database, where a variant counts as benign largely because it's common. AlphaMissense is tuned partly on that same kind of population information, which gives it a built-in advantage on specificity here. So these numbers describe how the tools behave on this dataset. They don't tell us which tool is better.

As on the last slide, I haven't included a Brier score.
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
    P(T("This tells us which tool flags a variant. It doesn't say which one is right.", 13, True), after=0),
], name="text")
notes(13, """
This grid sorts all 2,644 labelled variants by what each tool says. In 783 both say harmful and in 1,122 both say harmless. The coloured squares are the disagreements, 657 where only ESM1b says harmful and 82 where only AlphaMissense does.

In the focus set of 131 clear-cut disagreements it's 91 against 40, about 2.3 to 1.

I'll call the rarer group 'AlphaMissense-direction', where only AlphaMissense says harmful, and the common group 'ESM1b-direction'. The question is which properties make a variant more likely to end up in the AlphaMissense-direction group.

Again, this is a model of which tool flags a variant. It doesn't tell us which tool is right.
""")

# ======================================================================================
# 14. Result #1 — AUC (FP), permutation (FP + NB), coefficients & CIs (NB; means = FP)
# ======================================================================================
takeaway(14, "Disagreement can be predicted, and changes that destabilise the protein go with AlphaMissense-only calls.",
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
textbox(14, fx0, 1.9, lab_w + plot_w + ver_w, 0.3, [P(T("Which tool is each property linked to?", 12, True), after=0)], name="fhdr", inset=0)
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
This is the main result, the one I made predictions for in advance. Disagreement between the tools isn't random. It can be predicted from the variant's physical properties, and the stability property I predicted in advance behaves as expected. Burial points the predicted way, but on the redefined, smaller dataset it's no longer clear-cut.

At the top left is the ROC-AUC. If you pick one AlphaMissense-direction variant and one ESM1b-direction variant at random, the ROC-AUC is the chance the model ranks them the right way round. 0.5 is a coin toss and 1.0 is perfect. The model scores 0.82, plus or minus 0.075 across the five test splits, and it's always measured on variants it wasn't trained on.

Below that is the permutation test. To check the method can't produce a good score out of nothing, I shuffled which variants were labelled AlphaMissense-direction 200 times, moving whole protein positions rather than single variants, and re-fitted and re-scored the model each time. The shuffled runs averaged 0.49, which is chance, and the best of the 200 reached 0.73. None reached the real model's 0.82, which gives p < 0.005, so less than a 1 in 200 chance of a result this strong by luck.

For the shuffle test the model's tuning setting, which controls how strongly it's held back from overfitting, was fixed at one value so that all 201 runs only differed in the labels. In the main result that setting is chosen fresh inside each cross-validation split. On this dataset both give the same real-data score, 0.821.

On the right is which tool each property is linked to. A property on the right shifts the prediction towards AlphaMissense and one on the left towards ESM1b. This is an association, not proof of cause. The dot is the best estimate of the property's effect. The bar is the 95% confidence interval, from re-running the analysis on 1,000 resampled versions of the data (a bootstrap) and taking the middle 95% of the results. If the bar crosses the dashed zero line, we can't tell which way that property leans.

- Destabilising change (predicted stability change) was predicted to go with AlphaMissense-only calls and is confirmed. The whole bar is on the right.
- Burial inside the protein (packing density) was also predicted towards AlphaMissense, but it isn't confirmed on this dataset. The estimate still points towards AlphaMissense, but the bar just crosses zero. It was confirmed on the larger dataset before the September redefinition. With fewer examples the evidence is weaker, and that was the risk when I decided to keep all five properties.
- Conservation in evolution was predicted towards ESM1b and isn't confirmed. Its bar crosses zero, so the data can't tell the direction, which isn't the same as showing the prediction was wrong. If someone asks, the estimate actually leaned the other way, towards AlphaMissense, and that became statistically clear once the gnomAD variants were included, in the full model and in smaller models, all fitted with gnomAD included. Other ways of measuring conservation pointed the same way. It didn't reach significance in the main 131-variant analysis, so by the rule set in advance it's reported as exploratory rather than as a finding (publication notebook §6.2–6.3).
- Constraint in the human population was predicted towards ESM1b and also isn't confirmed. The bar crosses zero.
- Charge change had no valid prediction, so it doesn't confirm anything, and its bar crosses zero.

The plotted values are standardised model coefficients, with the sign set to match the property's name. For example, the raw stability score is negative when a change is destabilising, so its coefficient of −1.02 is shown as +1.02 for 'destabilising change'.

The stability result held under all four checks planned in advance. It held at all five ESM1b cutoffs from −7.0 to −9.0, and when the charge property was swapped for a volume-change property, where the effect barely moved (−1.02 to −1.03). It also held with a stronger penalty on the model, where the effect was smaller at −0.40 but still clear of zero, and with Firth's small-sample correction, where it was −1.49. Including the gnomAD variants didn't change any directions.

Possible questions.
If asked whether nearly all the variants being labelled pathogenic means we could say which tool is right: in the focus set all 40 AlphaMissense-only variants and 86 of the 91 ESM1b-only variants are labelled pathogenic. But the labels are clinical judgements, and some of them were made with the help of tools like these, so I model which tool flags a variant rather than accuracy.
If asked how fragile the stability result is: it passed all four checks, but its size changes a lot, from −0.4 to −1.5 depending on the method. It also depends on the cut-off for removing overlapping properties. With a stricter cut-off the stability property would have been dropped before any fitting. The cut-off was set before anything was fitted, so it couldn't have been chosen to keep the result.
""")

# ======================================================================================
# 15. Result #2 — ECD1 (NB §6.9, EXPLORATORY)
# ======================================================================================
card(15, 7.55, 0.1, 2.11, 0.4, AMBER, [P(T("EXPLORATORY", 13, True, DARK), after=0, align=PP_ALIGN.CENTER)], name="tag", inset=0.04)
takeaway(15, "AlphaMissense-only calls cluster in ECD1, the first large loop on the far side of the membrane.", h=0.62)
bar_chart(15, 0.34, 1.8, 4.7, 2.2, ["ECD1", "ECD2", "NBD1", "NBD2", "Membrane segments", "Small far-side loops", "Cell-interior side"],
          [("% positions", (60.5, 11.8, 11.1, 9.1, 0.0, 0.0, 0.0))], [GREY], horizontal=True, fmt='0.0"%"', maxv=74, gap=35, label_size=9)
ch15 = S[14].shapes[-1].chart
pt = ch15.plots[0].series[0].points[0]; pt.format.fill.solid(); pt.format.fill.fore_color.rgb = rgb(TEAL)
textbox(15, 5.2, 1.8, 4.46, 2.25, [
    P(T("60.5% of ECD1's positions", 12, True), T(" have an AlphaMissense-only variant, compared with 6.9% elsewhere (about 20 times the odds).", 12), after=5),
    P(T("23 of the 28", 12, True), T(" AlphaMissense-only positions lie in ECD1.", 12), after=5),
    P(T("ECD2, a similar far-side loop, is only 11.8%. The 3D shape is less certain in ECD1, which explains part of the pattern, not all.", 12), after=5),
    P(T("I found this after the main analysis, so it needs testing again with a plan made in advance.", 12, True, "B26A00"), after=0),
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
This result is exploratory. I noticed it after the main analysis was finished and didn't predict it in advance, so it's a lead to follow up rather than a confirmed finding.

The chart shows, for each region of the protein, the share of positions in the focus set with at least one AlphaMissense-direction variant. ECD1 is the first large loop on the far side of the membrane, facing into the discs, and it's highlighted on the same map as slide 3. It stands out. 23 of its 38 positions, 60.5%, have an AlphaMissense-only variant, compared with 5 of 72 positions everywhere else, 6.9%. Looked at the other way, 23 of the 28 positions with an AlphaMissense-only variant (82%) are in ECD1. The 60.5% is the share of ECD1's own positions, not a share of all positions. That works out at roughly twenty times the odds (odds ratio 20.5, Fisher's exact test p ≈ 2 × 10⁻⁹). Because I went looking for this after the fact, that p-value overstates the evidence somewhat, which is another reason to treat it as a lead.

It isn't just about being on the far side of the membrane. ECD2, the other large loop on that side, is only 11.8% (2 of 17, odds ratio 11.5 comparing ECD1 with ECD2).

One possible explanation is technical. AlphaFold, the structure predictor AlphaMissense is built on, is less confident about ECD1's shape. 31.5% of ECD1's positions are below AlphaFold's usual confidence threshold of 70, compared with 3.9% in NBD1. When I allow for that confidence in the model, the ECD1 effect gets smaller but doesn't go away. Adding ECD1 improves the fit by 7.9 log-likelihood units on its own and still by 5.8 after allowing for confidence.

So it's a strong regional pattern that structural uncertainty only partly explains, and it needs an independent test planned in advance.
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
    P(T("Circularity", 13, True), T(" means finding a pattern the tool was built to produce and mistaking it for biology.", 13), after=8),
    P(T("Stability + burial explain 9.9 percentage points more of AlphaMissense's scores (95% CI 6.8 to 13.4).", 13), after=8),
    P(T("Conservation explains both tools equally (35%), so it can't explain which way they disagree.", 13), after=8),
    P(T("Only lab-tested variants can tell whether this comes from design or biology.", 13, True), after=0),
], name="text")
textbox(16, 0.34, 4.72, 5.25, 0.3, [P(T("% of each tool's scores explained, across all 2,644 labelled variants.", 10, False, MID), after=0)],
        name="caption")
notes(16, """
The main worry about Result #1 is circularity. AlphaMissense uses the protein's predicted 3D shape, and stability, the confirmed property, is itself structural, as is burial. So I might just have rediscovered how AlphaMissense was built and mistaken it for biology.

To check, I measured how much of each tool's raw scores each property can explain, across all 2,644 labelled variants and not only the disagreements, so this check doesn't depend on the main analysis. Statistically this is R², the share of variation explained.

- Stability and burial together explain 30.3% of AlphaMissense's scores but only 20.3% of ESM1b's. That's a gap of 9.9 percentage points, with a 95% confidence interval of 6.8 to 13.4 from 1,000 resamples. So the structural properties do line up more with AlphaMissense.
- Stability shows that gap on its own, and so does burial, even though the main model no longer confirms burial. The properties with no gap are all ones the model doesn't confirm.

Two results go the other way, and they're reassuring.
- Evolutionary conservation is the strongest single property. It explains 35% of both tools' scores, but it explains them equally, so it can't tell us which way the tools disagree. It also added almost nothing to the disagreement model's predictions. If the model were secretly just measuring how harmful a variant is, conservation would dominate it.
- Constraint in the human population, a possible back door for population data, explains almost nothing for either tool (0.2% and 0.1%).

So two explanations are still possible. Either the structural pattern reflects how AlphaMissense was designed, or structure really does drive disease, AlphaMissense picks that up, and ESM1b, which only reads sequence, misses it. This analysis can't tell them apart. A large enough set of lab-tested ABCA4 variants could.
""")

# ======================================================================================
# 17. Conclusion and future work
# ======================================================================================
takeaway(17, "The disagreements follow a pattern, and that helps show when each tool's call needs a second look.", h=0.62)
cols = [("What we found", TEAL_T, "00707C", [
            "Disagreement is predictable (ROC-AUC 0.82).",
            "Destabilising changes go with AlphaMissense-only calls.",
            "A hotspot in ECD1 (exploratory)."]),
        ("What it doesn't show", AMBER_T, "B26A00", [
            "Which tool is right. There are too few lab-tested ABCA4 variants.",
            "It may partly mirror AlphaMissense's design.",
            "How big each effect is. It rests on only 28 positions.",
            "Anything beyond one protein.",
            "That the predictions came first. It can't be checked independently."]),
        ("Next steps", BLUE_T, "1A56B8", [
            "Compare with lab-measured ABCA4 variants.",
            "Test the ECD1 pattern with a plan fixed in advance.",
            "Repeat in other proteins."])]
cw3 = (9.32 - 2 * 0.25) / 3
for i, (hdr, bg, fc, items) in enumerate(cols):
    paras = [P(T(hdr, 15, True, fc), after=6)] + [P(T(it, 12), bullet=True, after=5) for it in items]
    card(17, 0.34 + i * (cw3 + 0.25), 1.95, cw3, 3.0, bg, paras, anchor=MSO_ANCHOR.TOP, name=f"col{i}")
notes(17, """
To finish.

When AlphaMissense and ESM1b disagree about an ABCA4 variant, which one flags it can be predicted from the variant's properties, with a ROC-AUC of 0.82, well above chance. Of the two structural predictions I made in advance, stability was confirmed. Changes that destabilise the protein are linked to AlphaMissense being the one to call them harmful, and that held under all four robustness checks. Burial pointed the same way but wasn't confirmed on the redefined, smaller dataset. The two evolutionary predictions weren't confirmed, because the data couldn't tell their direction. As an exploratory lead, AlphaMissense-only calls cluster in ECD1.

There are several things this doesn't show. It doesn't say which tool is right, because there isn't a large set of lab-tested ABCA4 variants to check against. Part of the structural pattern may come from how AlphaMissense is built rather than from biology. The model rests on a small set, 28 positions for the rarer group, so the size of each effect is uncertain. Everything here is about one long, highly structured protein. The predictions were written down before any model was fitted, but version control only started after the analysis was finished, so that order can't be checked independently, and strictly the main results should be read as exploratory. Only the later checks, the robustness analyses and the September dataset redefinition, have a record showing the design came first. The benign labels are also mostly population-based, and the tools behind some of the measured properties are inferred from the data file rather than confirmed.

For next steps, I'd compare against variants whose effect has been measured in the lab, to see which tool is more often right in each situation. I'd test the ECD1 pattern with an analysis designed in advance, ideally on independent data, and repeat the approach in other proteins to see if the structural pattern holds more generally. I'd also record the exact versions of the ClinVar, gnomAD and AlphaMissense data used, and get a proteome-wide ESM1b baseline, to make the comparison tighter.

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

