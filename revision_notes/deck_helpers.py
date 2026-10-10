"""Helpers for editing the hand-edited deck with python-pptx. Same look as the deck: Arial, teal for
AlphaMissense, amber for ESM1b, grey and blue-tint boxes, slides 10 x 5.625 in. No autofit: every
box is sized and then checked in a render."""
import copy
import hashlib
from pathlib import Path

from lxml import etree
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.shapes import PP_PLACEHOLDER as PH
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

TEAL, AMBER, GREY, BLUE = "0097A7", "FFAB40", "78909C", "4285F4"
DARK, MID, LIGHT = "212121", "595959", "EEEEEE"
TEAL_T, AMBER_T, BLUE_T = "E0F4F6", "FFF3E0", "E8F0FE"
TEAL_D, AMBER_D = "00707C", "B26A00"
FONT = "Arial"


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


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
    """Replace a text frame's contents."""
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


def arrow(sl, x, y, w=0.28, h=0.26, color=GREY, name="arrow", down=False):
    shape = MSO_SHAPE.DOWN_ARROW if down else MSO_SHAPE.RIGHT_ARROW
    sh = sl.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.name = name
    sh.fill.solid(); sh.fill.fore_color.rgb = rgb(color)
    sh.line.fill.background()
    sh.shadow.inherit = False
    return sh


def line(sl, x1, y1, x2, y2, color=DARK, width=1.0, dash=False, name="line"):
    c = sl.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = rgb(color); c.line.width = Pt(width)
    if dash:
        d = etree.SubElement(c.line._get_or_add_ln(), qn("a:prstDash")); d.set("val", "dash")
    c.name = name
    return c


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


def clear_extra_shapes(sl, keep_names=()):
    """Remove every shape that is not a placeholder and not in keep_names."""
    for sh in list(sl.shapes):
        if sh.is_placeholder or sh.name in keep_names:
            continue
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


def set_notes(sl, text):
    sl.notes_slide.notes_text_frame.text = text.strip()


def notes_text(sl):
    return sl.notes_slide.notes_text_frame.text


def picture(sl, path, x, y, max_w, max_h, name):
    """Insert a PNG scaled to fit the box, keeping its aspect ratio."""
    from PIL import Image
    w_px, h_px = Image.open(path).size
    scale = min(max_w / w_px, max_h / h_px)
    pic = sl.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w_px * scale), Inches(h_px * scale))
    pic.name = name
    return pic


def table(sl, x, y, col_w, row_h, rows, name="table", font=10):
    """A plain table: header row bold on light grey, body rows white.
    rows[i][j] = (text, bold, colour) or (text, bold, colour, fill_hex)."""
    gf = sl.shapes.add_table(len(rows), len(col_w), Inches(x), Inches(y),
                             Inches(sum(col_w)), Inches(row_h * len(rows)))
    gf.name = name
    tbl = gf.table
    tbl.first_row = False; tbl.horz_banding = False
    for j, w in enumerate(col_w):
        tbl.columns[j].width = Inches(w)
    for i, row in enumerate(rows):
        tbl.rows[i].height = Inches(row_h)
        for j, cell in enumerate(row):
            text, bold, color = cell[:3]
            c = tbl.cell(i, j)
            c.fill.solid(); c.fill.fore_color.rgb = rgb(cell[3] if len(cell) > 3 else (LIGHT if i == 0 else "FFFFFF"))
            c.margin_left = c.margin_right = Inches(0.06)
            c.margin_top = c.margin_bottom = Inches(0.02)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = c.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            for r in list(p.runs):
                r._r.getparent().remove(r._r)
            r = p.add_run(); r.text = text
            r.font.size, r.font.bold, r.font.name = Pt(font), bold, FONT
            r.font.color.rgb = rgb(color)
            p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
    return gf


# ---- slide order ----
def move_slide(prs, old_index, new_index):
    lst = prs.slides._sldIdLst
    el = list(lst)[old_index]
    lst.remove(el)
    lst.insert(new_index, el)


def delete_slide(prs, index):
    lst = prs.slides._sldIdLst
    el = list(lst)[index]
    prs.part.drop_rel(el.get(qn("r:id")))
    lst.remove(el)


def add_slide(prs, layout_name):
    layout = next(l for l in prs.slide_layouts if l.name == layout_name)
    return prs.slides.add_slide(layout)
