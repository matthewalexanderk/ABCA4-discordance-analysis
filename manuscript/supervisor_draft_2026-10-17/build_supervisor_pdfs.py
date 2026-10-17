"""Render both supervisor PDFs and verify transcribed saved results. No new analysis."""
import sys
if len(sys.argv)==1:
    import subprocess,json,hashlib,platform
    import importlib.metadata
    from pathlib import Path
    import pandas as pd
    import pdfplumber
    root=Path.cwd();out=root/'manuscript/supervisor_draft_2026-10-17'
    from verify_dome_summary import verify_dome_summary
    dome_checks,dome_sources=verify_dome_summary(root)
    main=(out/'ABCA4_supervisor_draft.md').read_text()
    primary=pd.read_csv(root/'report_extended/performance.csv',index_col=0).loc['joint']
    baseline=pd.read_csv(root/'report/performance.csv',index_col=0).loc['joint']
    penal=pd.read_csv(root/'report_penalised/penalised_performance.csv',index_col=0)
    for r in [primary,baseline,penal.loc[133],penal.loc[148]]:
        expected=f"{r['ROC-AUC mean']:.3f} ({r['ROC-AUC SD']:.3f}) | {r.AP:.3f}"
        assert expected in main,expected
    reports=root/'revision/results/report_robustness_2026_10_16'
    sub=pd.read_csv(reports/'saved_primary_subgroups.csv')
    for region,label in [('all','All'),('ECD1','ECD1'),('outside_ECD1','Outside ECD1')]:
        r=sub.loc[sub.region==region].iloc[0]
        expected=f"| {label} | {int(r.am_only)} / {int(r.variants)} | {r.auc:.3f} | {r.ap:.3f} / {r.prevalence:.3f} |"
        assert expected in main,expected
    contrasts=pd.read_csv(reports/'contrasts.csv')
    for contrast in ['D_ECD1','D_N_C']:
        r=contrasts.loc[(contrasts.scenario=='S04_B0_grid_0.564_-7.5')&(contrasts.contrast==contrast)].iloc[0]
        a=f'{r.variant_difference:.3f} ({r.variant_ci_low:.3f}-{r.variant_ci_high:.3f})'
        b=f'{r.variant_difference:.3f} (conditional position-cluster interval {r.variant_ci_low:.3f}-{r.variant_ci_high:.3f})'
        assert a in main or b in main,(a,b)
        assert f'{r.position_difference:.3f} ({r.position_ci_low:.3f}-{r.position_ci_high:.3f})' in main
    bins=pd.read_csv(root/'report_ecd1_followup/directions_along_ecd1.csv')
    assert list(bins.am_only)==[10,14,8,1,0,2]
    assert list(bins.variants)==[12,16,9,8,10,14]
    score_table=pd.read_csv(root/'report_ecd1_followup/score_shift_by_region.csv')
    row=score_table.loc[(score_table.variants=='AM-only')&(score_table.region=='ECD1')].iloc[0]
    assert row['AlphaMissense median (IQR)']=='0.74 (0.68 to 0.82)'
    assert row['ESM1b median (IQR)']=='-4.68 (-5.63 to -4.06)'
    assert '-4.68 (IQR -5.63 to -4.06)' in main
    assert '0.74 (0.68-0.82)' in main
    # Reuse the frozen figure for editorial rebuilds; draw only if absent.
    if not (out/'figure1_ecd1.png').exists():
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        import re
        plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False,'savefig.facecolor':'white'})
        fig,ax=plt.subplots(figsize=(7.1,2.85))
        xs=list(range(len(bins)))
        am=bins.am_only.to_numpy();esm=bins.esm1b_only.to_numpy()
        labels=[]
        for value in bins.bin:
            a,b=map(int,re.findall(r'\d+',value));labels.append(f'{a}-{b-1}')
        ax.axvspan(-.6,2.5,color='#edf2f6',zorder=0)
        ax.bar(xs,am,width=.66,color='#203c5a',label='AlphaMissense-only',zorder=2)
        ax.bar(xs,esm,bottom=am,width=.66,color='#bcc7d3',label='ESM1b-only',zorder=2)
        for x,a,e in zip(xs,am,esm):
            if a==1:
                ax.annotate('1',xy=(x,.5),xytext=(x-.50,2.4),ha='center',va='center',fontsize=9,color='#203c5a',
                            arrowprops={'arrowstyle':'-','color':'#203c5a','lw':.8},bbox={'facecolor':'white','edgecolor':'none','pad':.5},clip_on=False,zorder=4)
            elif a>0:ax.text(x,a/2,str(int(a)),ha='center',va='center',color='white',fontsize=9,clip_on=False,zorder=3)
            if e==1:
                ax.annotate('1',xy=(x,a+.5),xytext=(x,a+e+1.3),ha='center',va='center',fontsize=9,
                            arrowprops={'arrowstyle':'-','color':'#596777','lw':.8},clip_on=False,zorder=4)
            elif e>0:ax.text(x,a+e/2,str(int(e)),ha='center',va='center',color='#253343',fontsize=9,clip_on=False,zorder=3)
        ax.axvline(2.5,color='#7b8792',ls=':',lw=1)
        ax.text(1,20.1,'N-terminal half',ha='center',fontsize=9)
        ax.text(4,20.1,'C-terminal half',ha='center',fontsize=9)
        ax.set(ylim=(0,21.5),xlim=(-.6,5.6),xticks=xs,xticklabels=labels,yticks=[0,5,10,15,20],xlabel='ECD1 residue interval',ylabel='Discordant variants (count)')
        ax.legend(frameon=False,ncol=2,loc='upper center',bbox_to_anchor=(.5,1.23),fontsize=8.5)
        ax.grid(axis='y',color='#e6e6e6',zorder=0)
        fig.tight_layout();fig.savefig(out/'figure1_ecd1.png',dpi=300,bbox_inches='tight');plt.close(fig)
    paths=['report_ecd1_followup/score_shift_by_region.csv','report_extended/performance.csv','report/performance.csv','report_penalised/penalised_performance.csv','report_ecd1_followup/directions_along_ecd1.csv','revision/results/report_robustness_2026_10_16/contrasts.csv','revision/results/report_robustness_2026_10_16/saved_primary_subgroups.csv']
    paths=sorted(set(paths+dome_sources))
    def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
    before={p:sha(root/p) for p in paths}
    docs=[]
    for stem in ['ABCA4_supervisor_draft','ABCA4_supervisor_supplement']:
        subprocess.run([sys.executable,__file__,stem],check=True)
        pdf=out/(stem+'.pdf')
        with pdfplumber.open(pdf) as reader:n=len(reader.pages)
        docs.append(dict(file=pdf.name,pages=n,sha256=sha(pdf),source_sha256=sha(out/(stem+'.md')),source_words=len((out/(stem+'.md')).read_text().split())))
    assert before=={p:sha(root/p) for p in paths}
    result=dict(editorial_source_commit='65bab8b51192e8e254c40a90ad97f69d7f90f4bb',prepared_date_local='2026-10-17',timezone='Australia/Brisbane',new_analyses=False,scientific_results_changed=False,numeric_checks='passed',source_reports_unchanged=True,source_report_hashes=before,renderer_sha256=sha(Path(__file__)),python=platform.python_version(),figure_sha256=sha(out/'figure1_ecd1.png'),document_packages={p:importlib.metadata.version(p) for p in ['reportlab','pdfplumber','Pillow','matplotlib']},documents=docs)
    result.update(document_update_date_local='2026-10-18',document_update_base_commit='7889288',dome_numeric_checks=dome_checks,dome_verifier_sha256=sha(out/'verify_dome_summary.py'))
    (out/'document_manifest.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2));sys.exit(0)

import html
import sys
import re
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, KeepTogether
from PIL import Image as PILImage
import pdfplumber

ROOT=Path.cwd()
OUT=ROOT/'manuscript/supervisor_draft_2026-10-17'
STEM=sys.argv[1]
SUPPLEMENT=STEM.endswith('supplement')
text=(OUT/(STEM+'.md')).read_text()
import os
font_root=Path(os.environ.get('ABCA4_FONT_DIR','/usr/share/fonts/truetype/dejavu'))
for name,file in [('Paper','DejaVuSerif.ttf'),('Paper-Bold','DejaVuSerif-Bold.ttf'),('Sans','DejaVuSans.ttf'),('Sans-Bold','DejaVuSans-Bold.ttf')]:
    pdfmetrics.registerFont(TTFont(name,str(font_root/file)))
pdfmetrics.registerFontFamily('Paper',normal='Paper',bold='Paper-Bold',italic='Paper',boldItalic='Paper-Bold')
pdfmetrics.registerFontFamily('Sans',normal='Sans',bold='Sans-Bold',italic='Sans',boldItalic='Sans-Bold')
body=ParagraphStyle('body',fontName='Paper',fontSize=10,leading=14.4,alignment=TA_JUSTIFY,spaceAfter=8,allowWidows=0,allowOrphans=0)
title=ParagraphStyle('title',parent=body,fontName='Sans-Bold',fontSize=18,leading=23,alignment=TA_LEFT,spaceAfter=14)
h2=ParagraphStyle('h2',parent=body,fontName='Sans-Bold',fontSize=12,leading=17,spaceBefore=12,spaceAfter=7,keepWithNext=True,alignment=TA_LEFT)
h3=ParagraphStyle('h3',parent=h2,fontSize=10.5,leading=14,spaceBefore=9)
small=ParagraphStyle('small',parent=body,fontName='Sans',fontSize=8.5,leading=11.5,alignment=TA_LEFT)
tablebody=ParagraphStyle('table',parent=small,fontSize=8,leading=10.8,spaceAfter=0)
caption=ParagraphStyle('caption',parent=small,spaceAfter=7)
reference=ParagraphStyle('reference',parent=body,fontSize=9,leading=12,alignment=TA_LEFT)

def inline(s):
    s=html.escape(s.replace('–','-').replace('—','-').replace('\u2011','-'))
    s=re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',s)
    return re.sub(r'`(.+?)`',r'\1',s)

page_w,page_h=A4
width=page_w-108
story=[];number=0;in_refs=False
for block in re.split(r'\n\s*\n',text.strip()):
    block=block.strip()
    if not block:continue
    if block.startswith('# '):story.append(Paragraph(inline(block[2:]),title))
    elif block.startswith('## '):
        heading=block[3:]
        if heading=='References' or heading.startswith('Supplementary Table S5.'):
            story.append(PageBreak())
        if heading.startswith('Preparation record'):story.append(PageBreak())
        in_refs=heading=='References'
        story.append(Paragraph(inline(heading),h2))
    elif block.startswith('### '):story.append(Paragraph(inline(block[4:]),h3))
    elif block.startswith('| '):
        number+=1
        rows=[[p.strip() for p in line.strip('|').split('|')] for line in block.splitlines()]
        rows=[rows[0]]+rows[2:]
        ratios=([.22,.78] if SUPPLEMENT and number>=5 else
                ({1:[.34,.15,.12,.25,.14],2:[.16,.12,.07,.33,.32],3:[.10,.31,.30,.29],4:[.25,.20,.22,.33]} if SUPPLEMENT else {1:[.46,.17,.20,.17],2:[.42,.13,.27,.18],3:[.26,.20,.22,.32]})[number])
        t=Table([[Paragraph(inline(c),tablebody) for c in row] for row in rows],colWidths=[width*r for r in ratios],repeatRows=1,hAlign='LEFT')
        t.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6),('LEFTPADDING',(0,0),(-1,-1),5),('RIGHTPADDING',(0,0),(-1,-1),5),('LINEABOVE',(0,0),(-1,0),.7,colors.black),('LINEBELOW',(0,0),(-1,0),.4,colors.black),('LINEBELOW',(0,-1),(-1,-1),.7,colors.black),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#eef1f4'))]))
        story.extend([t,Spacer(1,6)])
    elif block.startswith('!['):
        path=OUT/re.search(r'\]\((.+?)\)',block).group(1)
        iw,ih=PILImage.open(path).size
        figure=Image(str(path),width=width,height=width*ih/iw)
        figure.keepWithNext=True
        gap=Spacer(1,5)
        gap.keepWithNext=True
        story.extend([figure,gap])
    else:
        style=reference if in_refs else body
        if block.startswith('Supervisor review draft'):style=small
        elif block.startswith('**Table '):style=ParagraphStyle('caption'+str(number),parent=caption,keepWithNext=True)
        elif block.startswith('**Figure '):style=caption
        para=Paragraph(inline(block.replace('\n',' ')),style)
        story.append(KeepTogether([para]) if in_refs else para)

def footer(canvas,doc):
    canvas.saveState();canvas.setStrokeColor(colors.HexColor('#bbbbbb'));canvas.setLineWidth(.35)
    canvas.line(54,42,page_w-54,42);canvas.setFont('Sans',7.5)
    canvas.drawString(54,29,'ABCA4 discordance | Supervisor review draft, 17 October 2026')
    canvas.drawRightString(page_w-54,29,str(doc.page));canvas.restoreState()

path=OUT/(STEM+'.pdf')
SimpleDocTemplate(str(path),pagesize=A4,rightMargin=54,leftMargin=54,topMargin=48,bottomMargin=57,
                  title='ABCA4 predictor discordance: supervisor review '+('supplement' if SUPPLEMENT else 'manuscript'),
                  author='',subject='Research manuscript draft; not externally validated').build(story,onFirstPage=footer,onLaterPages=footer)
with pdfplumber.open(path) as pdf:
    rendered='\n'.join(p.extract_text() or '' for p in pdf.pages)
    for required in ['0.867','0.477','0.607','0.400','44 scenarios','31 offsets']:
        assert required in rendered,required
    assert '{{' not in rendered
    assert 'Kovacs AS,' in rendered
    assert 'Walsh I, Fishman D, Garcia-Gasulla D,' in rendered
    assert 'Supplementary Table S5' in rendered
    if SUPPLEMENT:
        assert ' '.join(rendered.split()).count('[to complete:')==text.count('[to complete:')==6
    for n,page in enumerate(pdf.pages,1):
        assert page.chars,(STEM,n,'empty page')
        assert not [c for c in page.chars if c['x0']<40 or c['x1']>page.width-40 or c['top']<35 or c['bottom']>page.height-20],(STEM,n,'text outside layout bounds')
    print(f'{path}; {len(pdf.pages)} pages; text checks passed')
