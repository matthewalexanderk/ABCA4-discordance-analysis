"""Render the publication manuscript and supplement from verified frozen evidence."""
from pathlib import Path
import hashlib
import html
import importlib.metadata
import json
import os
import platform
import re
import subprocess

from PIL import Image as PILImage
import pdfplumber
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                               TableStyle, Image, KeepTogether, PageBreak)

from verify_documents import verify_documents

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def inline(text):
    text = html.escape(text.replace('–', '-').replace('—', '-').replace('\u2011', '-'))
    text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)
    return re.sub(r'`(.+?)`', r'\1', text)


def render(stem):
    supplement = stem.endswith('supplement')
    source = (OUT / (stem + '.md')).read_text()
    fontdir = Path(os.environ.get('ABCA4_FONT_DIR', '/usr/share/fonts/truetype/dejavu'))
    for name, filename in [('Paper', 'DejaVuSerif.ttf'), ('Paper-Bold', 'DejaVuSerif-Bold.ttf'),
                           ('Sans', 'DejaVuSans.ttf'), ('Sans-Bold', 'DejaVuSans-Bold.ttf')]:
        pdfmetrics.registerFont(TTFont(name, str(fontdir / filename)))
    pdfmetrics.registerFontFamily('Paper', normal='Paper', bold='Paper-Bold', italic='Paper', boldItalic='Paper-Bold')
    pdfmetrics.registerFontFamily('Sans', normal='Sans', bold='Sans-Bold', italic='Sans', boldItalic='Sans-Bold')
    body = ParagraphStyle('body', fontName='Paper', fontSize=10.2, leading=14.0,
                          alignment=TA_LEFT, spaceAfter=8, allowWidows=0, allowOrphans=0)
    title = ParagraphStyle('title', parent=body, fontName='Sans-Bold', fontSize=19,
                           leading=25, spaceAfter=18, keepWithNext=True)
    h2 = ParagraphStyle('h2', parent=body, fontName='Sans-Bold', fontSize=12,
                        leading=17, spaceBefore=12, spaceAfter=8, keepWithNext=True)
    h3 = ParagraphStyle('h3', parent=h2, fontSize=10.5, leading=15, spaceBefore=9)
    small = ParagraphStyle('small', parent=body, fontName='Sans', fontSize=8.6, leading=12)
    cell = ParagraphStyle('cell', parent=small, fontSize=8.2, leading=11.2, spaceAfter=0)
    caption = ParagraphStyle('caption', parent=small, spaceAfter=9)
    reference = ParagraphStyle('reference', parent=body, fontSize=9, leading=11.0, spaceAfter=2)
    page_w, page_h = A4
    width = page_w - 108
    blocks = [b.strip() for b in re.split(r'\n\s*\n', source.strip()) if b.strip()]
    story = []
    table_number = 0
    in_refs = False
    i = 0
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
            rows = [[v.strip() for v in line.strip('|').split('|')] for line in block.splitlines()]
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
                          2: [.42, .13, .27, .18],
                          3: [.28, .18, .18, .18, .18],
                          4: [.26, .20, .22, .32]}[table_number]
            table = Table([[Paragraph(inline(c), cell) for c in row] for row in rows],
                          colWidths=[width * v for v in ratios], repeatRows=1, hAlign='LEFT')
            table.setStyle(TableStyle([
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
            story.extend([table, Spacer(1, 7)])
        elif block.startswith('!['):
            imagepath = OUT / re.search(r'\]\((.+?)\)', block).group(1)
            iw, ih = PILImage.open(imagepath).size
            height = min(width * ih / iw, 360)
            imagewidth = min(width, height * iw / ih)
            figure = Image(str(imagepath), width=imagewidth, height=height)
            following = blocks[i + 1]
            assert following.startswith('**Figure '), following
            story.append(KeepTogether([figure, Spacer(1, 7), Paragraph(inline(following), caption)]))
            i += 1
        else:
            style = reference if in_refs else body
            if block.startswith('**Keywords:**'):
                style = small
            elif block.startswith('**Table '):
                style = ParagraphStyle('table_caption' + str(i), parent=caption, keepWithNext=True)
            para = Paragraph(inline(block.replace('\n', ' ')), style)
            story.append(KeepTogether([para]) if in_refs else para)
        i += 1

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor('#bcc7cd'))
        canvas.setLineWidth(.35)
        canvas.line(54, 42, page_w - 54, 42)
        canvas.setFont('Sans', 7.5)
        canvas.drawString(54, 29, 'ABCA4 | ' + ('Supplementary information' if supplement else 'Discordance direction'))
        canvas.drawRightString(page_w - 54, 29, str(doc.page))
        canvas.restoreState()

    path = OUT / (stem + '.pdf')
    SimpleDocTemplate(str(path), pagesize=A4, rightMargin=54, leftMargin=54,
                      topMargin=48, bottomMargin=57,
                      title=('Supplementary information: ' if supplement else '') +
                      'Regional variation in AlphaMissense-ESM1b discordance direction in ABCA4',
                      author='', subject='Exploratory computational research').build(
                          story, onFirstPage=footer, onLaterPages=footer)
    with pdfplumber.open(path) as pdf:
        text = '\n'.join(p.extract_text() or '' for p in pdf.pages)
        compact = ' '.join(text.split())
        assert not re.search(r'supervisor|this draft|this revision|Figure S1', text, re.I)
        assert 'Kovacs AS,' in text
        assert 'Walsh I, Fishman D, Garcia-Gasulla D,' in compact
        assert 'Supplementary Table S5' in compact
        assert all((p.extract_text() or '').strip() for p in pdf.pages)
        if supplement:
            assert compact.count('[to complete:') == 6
        for n, page in enumerate(pdf.pages, 1):
            assert not [c for c in page.chars if c['x0'] < 40 or c['x1'] > page.width - 40
                        or c['top'] < 35 or c['bottom'] > page.height - 20], (stem, n, 'outside page bounds')
        pages = len(pdf.pages)
    print(f'{path.name}: {pages} pages; PDF text and bounds checks passed')
    return dict(file=path.name, pages=pages, sha256=sha(path),
                source_sha256=sha(OUT / (stem + '.md')), source_words=len(source.split()))


def main():
    assert importlib.metadata.version('reportlab') == '4.4.9'
    checks, sources = verify_documents()
    before = {p: sha(ROOT / p) for p in sources}
    documents = [render(stem) for stem in ['ABCA4_manuscript', 'ABCA4_supplement']]
    assert before == {p: sha(ROOT / p) for p in sources}
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    manifest = dict(
        prepared_date_local='2026-10-18', timezone='Australia/Brisbane',
        editorial_base_commit=revision,
        analysis_source_commit='65bab8b51192e8e254c40a90ad97f69d7f90f4bb',
        document_status='publication manuscript; author information and release arrangements unresolved',
        target_journal=None, new_analyses=False, scientific_results_changed=False,
        full_length_pdf_rebuilt=False, historical_documents_changed=False,
        verify_combined_rerun=False, checks=checks, source_report_hashes=before,
        documents=documents, renderer_sha256=sha(__file__),
        verifier_sha256=sha(OUT / 'verify_documents.py'),
        python=platform.python_version(),
        document_packages={p: importlib.metadata.version(p) for p in ['reportlab', 'pdfplumber', 'Pillow', 'matplotlib']},
        figure_hashes={p.name: sha(p) for p in sorted((OUT / 'figures').glob('*.png'))},
        editorial_source_hashes={p.name: sha(p) for p in sorted(OUT.glob('*.md'))},
        audit_source_hashes={p.name: sha(p) for p in sorted(OUT.glob('*.csv'))},
    )
    (OUT / 'document_manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print('Frozen-record checks: 42; publication checks passed; no analysis or refit executed.')


if __name__ == '__main__':
    main()
