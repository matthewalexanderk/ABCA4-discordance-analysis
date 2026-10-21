"""Build the editable article and supplement from the same Markdown as the PDF.

Run with the bundled document Python runtime. No scientific data or caches are loaded.
"""
from pathlib import Path
import re, json, hashlib
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT


def main():
    SRC=Path(__file__).resolve().parent
    OUT=SRC/'ABCA4_manuscript_and_supplement.docx'
    doc=Document()
    sec=doc.sections[0]
    sec.page_width=Inches(8.27); sec.page_height=Inches(11.69)
    sec.top_margin=sec.bottom_margin=Inches(.75)
    sec.left_margin=sec.right_margin=Inches(.7)
    # Continuous line numbers, which the journal recommends for review.
    numbering=OxmlElement('w:lnNumType');numbering.set(qn('w:countBy'),'1')
    numbering.set(qn('w:restart'),'continuous')
    # The schema orders lnNumType after the page margins in sectPr.
    sec._sectPr.find(qn('w:pgMar')).addnext(numbering)
    width=6.87
    for name in ['Normal','Title','Heading 1','Heading 2','Heading 3','Caption']:
     s=doc.styles[name];s.font.name='Cambria';s.font.color.rgb=RGBColor(0,0,0)
     s.paragraph_format.widow_control=True
    normal=doc.styles['Normal'];normal.font.size=Pt(11)
    normal.paragraph_format.space_after=Pt(6)
    normal.paragraph_format.line_spacing=1.08
    doc.styles['Title'].font.size=Pt(19)
    doc.styles['Title'].paragraph_format.space_after=Pt(12)
    for name,size in [('Heading 1',14),('Heading 2',12),('Heading 3',11)]:
     s=doc.styles[name];s.font.size=Pt(size);s.font.bold=True
     s.paragraph_format.space_before=Pt(12);s.paragraph_format.space_after=Pt(6)
     s.paragraph_format.keep_with_next=True
    doc.styles['Caption'].font.size=Pt(10)
    for border in list(doc.styles.element.iter(qn('w:pBdr'))):
     border.getparent().remove(border)
    doc.core_properties.title='Regional variation in AlphaMissense–ESM1b discordance direction in ABCA4'
    doc.core_properties.author=''
    doc.core_properties.subject='Manuscript and supplementary methods and results'
    footer=sec.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
    r=footer.add_run();r.font.size=Pt(9)
    field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');r._r.addnext(field)

    def inline(p,text):
     for token in re.split(r'(\*\*.*?\*\*|`[^`]+`|\[[^\]]+\]\([^\)]+\))',text):
      if not token:continue
      if token.startswith('**'):
       r=p.add_run(token[2:-2]);r.bold=True
      elif token.startswith('`'):
       r=p.add_run(token[1:-1]);r.font.name='Consolas';r.font.size=Pt(9)
      elif re.fullmatch(r'\[([^\]]+)\]\(([^\)]+)\)',token):
       # Markdown links only; numbered citations such as [1] stay plain text.
       m=re.match(r'\[([^\]]+)\]\(([^\)]+)\)',token)
       link=OxmlElement('w:hyperlink');link.set(qn('r:id'),p.part.relate_to(m[2],RT.HYPERLINK,is_external=True))
       run=OxmlElement('w:r');value=OxmlElement('w:t');value.text=m[1];run.append(value);link.append(run);p._p.append(link)
      else:p.add_run(token)

    def table(lines):
     rows=[[v.strip() for v in l.strip().strip('|').split('|')] for l in lines]
     rows=[row for row in rows if not all(re.fullmatch(r':?-+:?',v) for v in row)]
     expected_tables.append(rows)
     n=len(rows[0]);t=doc.add_table(rows=0,cols=n);t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
     widths=([1.3,width-1.3] if n==2 else [1.75]+[(width-1.75)/(n-1)]*(n-1))
     if n==4:widths=[2.35,1.1,1.95,1.47]
     if n==5:widths=[2.15]+[(width-2.15)/4]*4
     for col,w in zip(t.columns,widths):col.width=Inches(w)
     for ri,row in enumerate(rows):
      cells=t.add_row().cells
      trpr=t.rows[-1]._tr.get_or_add_trPr()
      cant=OxmlElement('w:cantSplit');trpr.append(cant)
      if ri==0:
       repeat=OxmlElement('w:tblHeader');trpr.append(repeat)
      for ci,(cell,value) in enumerate(zip(cells,row)):
       cell.width=Inches(widths[ci]);cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
       pr=cell._tc.get_or_add_tcPr()
       # Human Mutation forbids vertical rules: draw only horizontal rules
       # above and below the header row and below the last row.
       borders=OxmlElement('w:tcBorders')
       edges=(['top','bottom'] if ri==0 else [])+(['bottom'] if ri==len(rows)-1 else [])
       for edge in ['top','left','bottom','right']:
        el=OxmlElement('w:'+edge)
        if edge in edges:el.set(qn('w:val'),'single');el.set(qn('w:sz'),'6');el.set(qn('w:color'),'000000')
        else:el.set(qn('w:val'),'nil')
        borders.append(el)
       pr.append(borders)
       margins=OxmlElement('w:tcMar')
       for edge,v in [('top',65),('bottom',65),('left',75),('right',75)]:
        el=OxmlElement('w:'+edge);el.set(qn('w:w'),str(v));el.set(qn('w:type'),'dxa');margins.append(el)
       pr.append(margins)
       if ri==0:
        fill=OxmlElement('w:shd');fill.set(qn('w:fill'),'E7EDF2');pr.append(fill)
       p=cell.paragraphs[0];inline(p,value)
       p.paragraph_format.space_after=Pt(0);p.paragraph_format.line_spacing=1.0
       if len(rows)<=8:p.paragraph_format.keep_with_next=(ri<len(rows)-1)
       if ci and n>2:p.alignment=WD_ALIGN_PARAGRAPH.CENTER
       for r in p.runs:r.font.size=Pt(8 if n>=7 else 9.5);r.bold=(ri==0 or r.bold)
     doc.add_paragraph().paragraph_format.space_after=Pt(1)

    expected_tables=[]
    expected=[]
    for fi,name in enumerate(['ABCA4_manuscript.md','ABCA4_supplement.md']):
     if fi:doc.add_page_break()
     lines=(SRC/name).read_text().splitlines();i=0
     while i<len(lines):
      line=lines[i].strip();i+=1
      if not line:continue
      if line.startswith('|'):
       block=[line]
       while i<len(lines) and lines[i].strip().startswith('|'):block.append(lines[i].strip());i+=1
       table(block);continue
      image=re.match(r'!\[(.*?)\]\((.*?)\)',line)
      if image:
       p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER
       p.paragraph_format.keep_with_next=True
       shape=p.add_run().add_picture(str(SRC/image[2]),width=Inches(6.6))
       shape._inline.docPr.set('descr',image[1]);continue
      heading=re.match(r'^(#{1,4}) (.*)',line)
      if heading:
       level=len(heading[1]);text=heading[2]
       p=doc.add_paragraph(style='Title' if level==1 else 'Heading '+str(level-1));inline(p,text)
      else:
       p=doc.add_paragraph();inline(p,line)
       if line.startswith('**Table') or line.startswith('**Figure'):
        p.style='Caption'
        p.paragraph_format.keep_together=True
        if line.startswith('**Table'):p.paragraph_format.keep_with_next=True
      expected.append(p.text)
    OUT.parent.mkdir(exist_ok=True)
    doc.save(OUT)
    read=Document(OUT)
    actual=[p.text for p in read.paragraphs if p.text]
    assert actual==expected,(len(actual),len(expected))
    assert len(read.inline_shapes)==2
    assert [[[c.text for c in row.cells] for row in t.rows] for t in read.tables]==expected_tables
    sources={name:hashlib.sha256((SRC/name).read_bytes()).hexdigest() for name in ['ABCA4_manuscript.md','ABCA4_supplement.md']}
    summary={'sources':sources,'paragraphs_verified':len(actual),'tables':len(read.tables),'figures':len(read.inline_shapes),'output_sha256':hashlib.sha256(OUT.read_bytes()).hexdigest(),'scope':'Editorial Markdown conversion; paragraph and table text checked against parsed sources; human approval remains pending','output':OUT.name,'builder_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'python':__import__('platform').python_version(),'document_package_version':__import__('docx').__version__}
    (SRC/'word_manifest.json').write_text(json.dumps(summary,indent=2))
    print(json.dumps(summary,indent=2))


if __name__ == "__main__":
    main()
