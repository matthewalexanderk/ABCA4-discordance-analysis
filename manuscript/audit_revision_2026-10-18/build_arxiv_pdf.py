"""Build one review-only, non-TeX arXiv PDF without modifying checkpoints.

Run with the bundled document Python runtime. This is a local preparation tool;
it neither submits a paper nor establishes scientific/submission readiness.
"""
from pathlib import Path
import hashlib
import html
import json
import os
import re
import unicodedata

from PIL import Image as PILImage
import pdfplumber
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image,
    KeepTogether, PageBreak,
)

OUT = Path(__file__).resolve().parent
TITLE = 'Regional variation in AlphaMissense-ESM1b discordance direction in ABCA4'
PDF = OUT / 'ABCA4_arxiv_review.pdf'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def ascii_metadata(text):
    replacements = {
        '\u2013': '-', '\u2014': '--', '\u2011': '-', '\u2019': "'",
        '\u2018': "'", '\u201c': '"', '\u201d': '"',
        '\u2265': '>=', '\u2264': '<=', '\u00c5': 'angstrom',
        '\u2212': '-', '\u00d7': 'x', '\u03b1': r'$\alpha$',
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    text = unicodedata.normalize('NFKD', text)
    text = ''.join(c for c in text if not unicodedata.combining(c))
    text.encode('ascii')  # Fail rather than silently dropping an unknown symbol.
    return ' '.join(text.split())


def update_metadata(main_source):
    path = OUT / 'arxiv_metadata.json'
    metadata = json.loads(path.read_text())
    title = re.search(r'^# (.+)$', main_source, re.M).group(1)
    abstract = re.search(r'^## Abstract\s*\n(.*?)(?=\n\*\*Keywords:|\n## )',
                         main_source, re.M | re.S).group(1).strip()
    metadata.update(title=ascii_metadata(title), abstract=ascii_metadata(abstract),
                    submission_ready=False, status='draft_for_author_review',
                    source_sha256=sha(OUT / 'ABCA4_manuscript.md'))
    path.write_text(json.dumps(metadata, indent=2, ensure_ascii=True) + '\n')
    return metadata


def font_directory():
    names = ['DejaVuSerif.ttf', 'DejaVuSerif-Bold.ttf',
             'DejaVuSerif-Italic.ttf', 'DejaVuSerif-BoldItalic.ttf',
             'DejaVuSans.ttf', 'DejaVuSans-Bold.ttf',
             'DejaVuSans-Oblique.ttf', 'DejaVuSans-BoldOblique.ttf']
    # Set ABCA4_FONT_DIR to a folder holding the DejaVu fonts when they
    # are not installed in a system font folder.
    candidates = []
    if os.environ.get('ABCA4_FONT_DIR'):
        candidates.append(Path(os.environ['ABCA4_FONT_DIR']))
    candidates += [Path('/usr/share/fonts/truetype/dejavu'),
                   Path.home() / 'Library/Fonts', Path('/Library/Fonts')]
    for candidate in candidates:
        if all((candidate / name).is_file() for name in names):
            return candidate
    raise FileNotFoundError('Set ABCA4_FONT_DIR to a complete DejaVu font directory')


def register_fonts():
    directory = font_directory()
    for family, prefix, italic in [('Paper', 'DejaVuSerif', 'Italic'),
                                   ('Sans', 'DejaVuSans', 'Oblique')]:
        for suffix, filename in [('', prefix + '.ttf'),
                                 ('-Bold', prefix + '-Bold.ttf'),
                                 ('-Italic', prefix + '-' + italic + '.ttf'),
                                 ('-BoldItalic', prefix + '-Bold' + italic + '.ttf')]:
            pdfmetrics.registerFont(TTFont(family + suffix, str(directory / filename)))
        pdfmetrics.registerFontFamily(family, normal=family, bold=family + '-Bold',
                                      italic=family + '-Italic', boldItalic=family + '-BoldItalic')
    return directory


def inline(text):
    text = html.escape(text)
    text = re.sub(r'\[([^\]]+)\]\((https?://[^\s)]+)\)',
                  r'<link href="\2" color="#18394b">\1</link>', text)
    text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)
    text = re.sub(r'(?<!\*)\*([^*]+)\*(?!\*)', r'<i>\1</i>', text)
    return re.sub(r'`(.+?)`', r'\1', text)


def section_story(source, supplement, styles, width):
    body, title, h2, h3, small, cell, caption, reference = styles
    blocks = [b.strip() for b in re.split(r'\n\s*\n', source.strip()) if b.strip()]
    story, table_number, in_refs, i = [], 0, False, 0
    while i < len(blocks):
        block = blocks[i]
        if block.startswith('# '):
            story.append(Paragraph(inline(block[2:]), title))
        elif block.startswith('## '):
            heading = block[3:]
            if (heading == 'References' and supplement) or heading.startswith('Supplementary Table S5.'):
                story.append(PageBreak())
            in_refs = heading == 'References'
            story.append(Paragraph(inline(heading), h2))
        elif block.startswith('### '):
            story.append(Paragraph(inline(block[4:]), h3))
        elif block.startswith('| '):
            table_number += 1
            rows = [[v.strip() for v in line.strip('|').split('|')]
                    for line in block.splitlines()]
            rows = [rows[0]] + rows[2:]
            if len(rows[0]) == 2:
                ratios = [.22, .78]
            elif supplement:
                ratios = {1: [.34, .15, .12, .25, .14],
                          2: [.16, .12, .07, .33, .32],
                          3: [.10, .31, .30, .29],
                          4: [.25, .20, .22, .33]}[table_number]
            else:
                ratios = {1: [.46, .17, .20, .17],
                          2: [.29, .12, .39, .20],
                          3: [.29, .12, .07, .07, .12, .12, .10, .11],
                          4: [.26, .20, .22, .32]}[table_number]
            if any(len(row) != len(ratios) for row in rows):
                raise ValueError(f'Unexpected columns in table {table_number}')
            table = Table([[Paragraph(inline(c), cell) for c in row] for row in rows],
                          colWidths=[width * v for v in ratios], repeatRows=1, hAlign='LEFT')
            table.setStyle(TableStyle([
                ('FONTNAME', (0, 0), (-1, -1), 'Sans'),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('TOPPADDING', (0, 0), (-1, -1), 6),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                ('LEFTPADDING', (0, 0), (-1, -1), 5),
                ('RIGHTPADDING', (0, 0), (-1, -1), 5),
                ('LINEABOVE', (0, 0), (-1, 0), .7, colors.HexColor('#18394b')),
                ('LINEBELOW', (0, 0), (-1, 0), .4, colors.HexColor('#18394b')),
                ('LINEBELOW', (0, -1), (-1, -1), .5, colors.HexColor('#18394b')),
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#edf2f5')),
            ]))
            # A KeepTogether table alone can strand its caption on the prior page.
            if not supplement:
                caption_block = []
                if story and isinstance(story[-1], Paragraph) and story[-1].style.name == 'table_caption':
                    caption_block = [story.pop()]
                story.append(KeepTogether(caption_block + [table, Spacer(1, 7)]))
            else:
                story.extend([table, Spacer(1, 7)])
        elif block.startswith('!['):
            imagepath = OUT / re.search(r'\]\((.+?)\)', block).group(1)
            with PILImage.open(imagepath) as image:
                iw, ih = image.size
            height = min(width * ih / iw, 360)
            figure = Image(str(imagepath), width=min(width, height * iw / ih), height=height)
            description = re.search(r'^!\[(.*?)\]\(', block).group(1)
            following = blocks[i + 1]
            if not following.startswith('**Figure '):
                raise ValueError('Figure requires its adjacent caption')
            story.append(KeepTogether([figure, Spacer(1, 7), Paragraph(inline(following), caption), Paragraph('Figure description: ' + inline(description), styles[4])]))
            i += 1
        else:
            style = reference if in_refs else body
            if block.startswith('**Keywords:**'):
                style = small
            elif block.startswith('**Table '):
                style = ParagraphStyle('table_caption', parent=caption, keepWithNext=True)
            para = Paragraph(inline(block.replace('\n', ' ')), style)
            story.append(KeepTogether([para]) if in_refs else para)
        i += 1
    return story


def main():
    fonts = register_fonts()
    sources = {name: (OUT / (name + '.md')).read_text()
               for name in ['ABCA4_manuscript', 'ABCA4_supplement']}
    metadata = update_metadata(sources['ABCA4_manuscript'])
    body = ParagraphStyle('body', fontName='Paper', fontSize=10.2, leading=14,
                          spaceAfter=8, allowWidows=0, allowOrphans=0)
    title = ParagraphStyle('title', parent=body, fontName='Sans-Bold', fontSize=19,
                           leading=25, spaceAfter=18, keepWithNext=True)
    h2 = ParagraphStyle('h2', parent=body, fontName='Sans-Bold', fontSize=12,
                        leading=17, spaceBefore=12, spaceAfter=8, keepWithNext=True)
    h3 = ParagraphStyle('h3', parent=h2, fontSize=10.5, leading=15, spaceBefore=9)
    small = ParagraphStyle('small', parent=body, fontName='Sans', fontSize=8.6, leading=12)
    cell = ParagraphStyle('cell', parent=small, fontSize=8.2, leading=11.2, spaceAfter=0)
    caption = ParagraphStyle('caption', parent=small, spaceAfter=9)
    reference = ParagraphStyle('reference', parent=body, fontSize=9, leading=11, spaceAfter=2)
    styles = body, title, h2, h3, small, cell, caption, reference
    page_w, page_h = A4
    width = page_w - 108
    story = section_story(sources['ABCA4_manuscript'], False, styles, width)
    story.extend([PageBreak(), Paragraph('Supplementary information', title),
                  Paragraph('Supplement to the article; part of the same review PDF.', small),
                  Spacer(1, 10)])
    supplement_body = ParagraphStyle('supplement_body', parent=body,
                                     fontSize=10, leading=13.5, spaceAfter=7)
    supplement_styles = (supplement_body,) + styles[1:]
    story += section_story(sources['ABCA4_supplement'], True, supplement_styles, width)

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor('#bcc7cd'))
        canvas.setLineWidth(.35)
        canvas.line(54, 42, page_w - 54, 42)
        canvas.setFont('Sans', 7.5)
        canvas.drawString(54, 29, 'ABCA4 | Draft for author review')
        canvas.drawRightString(page_w - 54, 29, str(doc.page))
        canvas.restoreState()

    # Do not invent or infer author identities from the local account name.
    SimpleDocTemplate(str(PDF), pagesize=A4, rightMargin=54, leftMargin=54,
                      topMargin=48, bottomMargin=57, title=metadata['title'],
                      initialFontName='Sans', creator='ABCA4 arXiv review renderer',
                      author='', subject='Exploratory research; draft for author review').build(
                          story, onFirstPage=footer, onLaterPages=footer)
    with pdfplumber.open(PDF) as pdf:
        for number, page in enumerate(pdf.pages, 1):
            if not (page.extract_text() or '').strip():
                raise ValueError(f'Empty/unsearchable page {number}')
            outside = [c for c in page.chars if c['x0'] < 40 or c['x1'] > page.width - 40
                       or c['top'] < 35 or c['bottom'] > page.height - 20]
            if outside:
                raise ValueError(f'Text outside page bounds: {number}')
        pages = len(pdf.pages)
    metadata['comments'] = f'{pages} pages; article and supplementary information in one PDF.'
    (OUT / 'arxiv_metadata.json').write_text(json.dumps(metadata, indent=2, ensure_ascii=True) + '\n')
    print(json.dumps(dict(pdf=str(PDF), pages=pages, sha256=sha(PDF),
                          font_directory=str(fonts), submission_ready=False)))


if __name__ == '__main__':
    main()
