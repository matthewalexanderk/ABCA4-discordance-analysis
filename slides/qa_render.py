"""Approximate slide renderer for QA when LibreOffice is unavailable.

Reads the real .pptx with python-pptx: shape geometry, fills, run sizes, bold, insets, and chart
data. Wraps text with real Arial metrics (PIL) and reports every text frame whose wrapped height
exceeds its box. It is NOT PowerPoint: line heights are estimated at 1.2 x font size, and chart
internals (axis/label layout) are sketched, not reproduced.
"""
import sys
from pptx import Presentation
from pptx.util import Emu
from pptx.enum.shapes import MSO_SHAPE_TYPE, MSO_SHAPE
from PIL import Image, ImageDraw, ImageFont

DPI = 110
REG = "/System/Library/Fonts/Supplemental/Arial.ttf"
BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
_fc = {}


def font(pt, bold):
    k = (round(pt * DPI / 72), bold)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(BOLD if bold else REG, k[0])
    return _fc[k]


def px(emu):
    return int(round(Emu(emu).inches * DPI))


def hexcol(shape):
    try:
        if shape.fill.type == 1:
            return "#" + str(shape.fill.fore_color.rgb)
    except Exception:
        pass
    return None


def para_runs(p, default_pt):
    runs = []
    for r in p.runs:
        sz = r.font.size.pt if r.font.size else default_pt
        b = bool(r.font.bold)
        try:
            col = "#" + str(r.font.color.rgb)
        except Exception:
            col = "#212121"
        runs.append((r.text, sz, b, col))
    return runs


def wrap(runs, width_px):
    """Greedy word wrap across mixed-style runs. Returns lines of [(text, font, colour)]."""
    tokens = []
    for text, sz, b, col in runs:
        for i, part in enumerate(text.split("\n")):
            if i:
                tokens.append(("\n", None, None, sz))
            for w in part.split(" "):
                tokens.append((w, font(sz, b), col, sz))
                tokens.append((" ", font(sz, b), col, sz))
    lines, cur, curw, maxsz = [], [], 0, max([r[1] for r in runs] or [12])
    for w, f, col, sz in tokens:
        if w == "\n":
            lines.append(cur); cur, curw = [], 0; continue
        ww = f.getlength(w)
        if w != " " and curw + ww > width_px and cur:
            while cur and cur[-1][0] == " ":
                curw -= cur[-1][1].getlength(" "); cur.pop()
            lines.append(cur); cur, curw = [], 0
        if w == " " and not cur:
            continue
        cur.append((w, f, col)); curw += ww
    if cur:
        lines.append(cur)
    return lines or [[]], maxsz


def render_text(draw, shape, x, y, w, h, default_pt, report, sno):
    tf = shape.text_frame
    bp = tf._txBody.find("{http://schemas.openxmlformats.org/drawingml/2006/main}bodyPr")
    ins = lambda k, d: px(int(bp.get(k))) if bp is not None and bp.get(k) else px(d)
    li, ri, ti, bi = ins("lIns", 91440), ins("rIns", 91440), ins("tIns", 45720), ins("bIns", 45720)
    blocks, total = [], 0
    for p in tf.paragraphs:
        runs = para_runs(p, default_pt)
        if not runs:
            blocks.append(([], default_pt, 0, 0, p)); total += default_pt * 1.2 * DPI / 72; continue
        pPr = p._p.pPr
        marL = px(int(pPr.get("marL"))) if pPr is not None and pPr.get("marL") else 0
        lines, msz = wrap(runs, w - li - ri - marL)
        lh = msz * 1.2 * DPI / 72
        after = (p.space_after.pt if p.space_after is not None else 0) * DPI / 72
        blocks.append((lines, msz, lh, after, p))
        total += lh * len(lines) + after
    avail = h - ti - bi
    if total > avail + 1:
        report.append(f"slide {sno}: '{shape.name}' text needs {total / DPI:.2f}in, box has {avail / DPI:.2f}in "
                      f"(over by {(total - avail) / DPI:.2f}in)")
    anchor = tf.vertical_anchor
    yy = y + ti
    if anchor is not None and int(anchor) == 3:     # middle
        yy = y + ti + (avail - total) / 2
    elif anchor is not None and int(anchor) == 4:   # bottom
        yy = y + h - bi - total
    for lines, msz, lh, after, p in blocks:
        pPr = p._p.pPr
        marL = px(int(pPr.get("marL"))) if pPr is not None and pPr.get("marL") else 0
        bullet = pPr is not None and pPr.find("{http://schemas.openxmlformats.org/drawingml/2006/main}buChar") is not None
        algn = pPr.get("algn") if pPr is not None else None
        for j, ln in enumerate(lines):
            lw = sum(f.getlength(t) for t, f, c in ln)
            xx = x + li + marL
            if algn == "ctr":
                xx = x + li + (w - li - ri - lw) / 2
            elif algn == "r":
                xx = x + w - ri - lw
            if bullet and j == 0 and ln:
                draw.text((xx - px(137160), yy), "•", font=ln[0][1], fill=ln[0][2])
            for t, f, c in ln:
                draw.text((xx, yy), t, font=f, fill=c); xx += f.getlength(t)
            yy += lh
        yy += after


def render_chart(draw, gf, x, y, w, h):
    ch = gf.chart
    draw.rectangle([x, y, x + w, y + h], outline="#DDDDDD")
    plot = ch.plots[0]
    cats = list(plot.categories)
    series = list(plot.series)
    vals = [list(s.values) for s in series]
    cols = []
    for s in series:
        try:
            cols.append("#" + str(s.format.fill.fore_color.rgb))
        except Exception:
            cols.append("#888888")
    vmax = ch.value_axis.maximum_scale or max(max(v) for v in vals) * 1.15
    horizontal = "bar" in str(ch.chart_type).lower() and "column" not in str(ch.chart_type).lower()
    f = font(10, False); fb = font(9, True)
    top = y + (22 if ch.has_legend else 6)
    if ch.has_legend:
        lx = x + 10
        for s, c in zip(series, cols):
            draw.rectangle([lx, y + 6, lx + 10, y + 16], fill=c); draw.text((lx + 14, y + 4), s.name, font=f, fill="#595959")
            lx += 20 + f.getlength(s.name) + 10
    n, k = len(cats), len(series)
    if horizontal:
        labw = max(f.getlength(str(c)) for c in cats) + 8
        band = (y + h - top - 6) / n
        for i, c in enumerate(cats):
            by = top + i * band
            draw.text((x + labw - f.getlength(str(c)) - 4, by + band / 2 - 7), str(c), font=f, fill="#212121")
            bh = band * 0.7 / k
            for j in range(k):
                v = vals[j][i]
                bw = (w - labw - 40) * v / vmax
                yy = by + band * 0.15 + j * bh
                draw.rectangle([x + labw, yy, x + labw + bw, yy + bh - 1], fill=cols[j])
                draw.text((x + labw + bw + 3, yy + bh / 2 - 6), f"{v:g}", font=fb, fill="#212121")
    else:
        band = w / n
        base = y + h - 20
        for i, c in enumerate(cats):
            bx = x + i * band
            draw.text((bx + band / 2 - f.getlength(str(c)) / 2, base + 4), str(c), font=f, fill="#212121")
            bw = band * 0.6 / k
            for j in range(k):
                v = vals[j][i]
                bh = (base - top - 14) * v / vmax
                xx = bx + band * 0.2 + j * bw
                try:
                    pc = "#" + str(series[j].points[i].format.fill.fore_color.rgb)
                except Exception:
                    pc = cols[j]
                draw.rectangle([xx, base - bh, xx + bw - 2, base], fill=pc)
                lab = f"{v:,.0f}" if v >= 10 else f"{v:.2f}"
                draw.text((xx + bw / 2 - fb.getlength(lab) / 2, base - bh - 13), lab, font=fb, fill="#212121")


def main(path, out_prefix, only=None):
    prs = Presentation(path)
    W, H = px(prs.slide_width), px(prs.slide_height)
    report, files = [], []
    for sno, slide in enumerate(prs.slides, 1):
        if only and sno not in only:
            continue
        img = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(img)
        for sh in slide.shapes:
            if sh.left is None:
                continue
            x, y, w, h = px(sh.left), px(sh.top), px(sh.width), px(sh.height)
            if x < 0 or y < 0 or x + w > W + 1 or y + h > H + 1:
                report.append(f"slide {sno}: '{sh.name}' extends past the slide edge")
            if sh.shape_type == MSO_SHAPE_TYPE.PICTURE:
                try:
                    from io import BytesIO
                    im = Image.open(BytesIO(sh.image.blob)).convert("RGB").resize((max(w, 1), max(h, 1)))
                    img.paste(im, (x, y))
                except Exception:
                    d.rectangle([x, y, x + w, y + h], outline="#999999")
                continue
            if sh.has_chart if hasattr(sh, "has_chart") else False:
                render_chart(d, sh, x, y, w, h); continue
            if sh.shape_type == MSO_SHAPE_TYPE.LINE or sh.__class__.__name__ == "Connector":
                try:
                    col = "#" + str(sh.line.color.rgb)
                except Exception:
                    col = "#212121"
                wd = max(1, int((sh.line.width.pt if sh.line.width else 1) * DPI / 72))
                d.line([px(sh.begin_x), px(sh.begin_y), px(sh.end_x), px(sh.end_y)], fill=col, width=wd)
                continue
            col = hexcol(sh) if sh.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE else None
            if col:
                try:
                    kind = sh.auto_shape_type
                except Exception:
                    kind = None
                if kind == MSO_SHAPE.OVAL:
                    d.ellipse([x, y, x + w, y + h], fill=col)
                elif kind == MSO_SHAPE.RIGHT_ARROW:
                    d.polygon([(x, y + h * .3), (x + w * .6, y + h * .3), (x + w * .6, y), (x + w, y + h / 2),
                               (x + w * .6, y + h), (x + w * .6, y + h * .7), (x, y + h * .7)], fill=col)
                elif kind == MSO_SHAPE.ROUNDED_RECTANGLE:
                    d.rounded_rectangle([x, y, x + w, y + h], radius=int(min(w, h) * 0.08), fill=col)
                else:
                    d.rectangle([x, y, x + w, y + h], fill=col)
            if sh.has_text_frame and sh.text_frame.text.strip():
                default = 28 if sh.is_placeholder and "Title" in sh.name else 14
                if sh.is_placeholder:
                    t = sh.placeholder_format.type
                    default = {1: 28, 3: 52, 4: 28}.get(int(t), 18)
                render_text(d, sh, x, y, w, h, default, report, sno)
        f = f"{out_prefix}-{sno:02d}.png"; img.save(f); files.append(f)
    return report, files


if __name__ == "__main__":
    only = set(map(int, sys.argv[3].split(","))) if len(sys.argv) > 3 else None
    rep, files = main(sys.argv[1], sys.argv[2], only)
    print("\n".join(rep) if rep else "no text overflow or off-slide shapes detected")
    print("\n".join(files))
