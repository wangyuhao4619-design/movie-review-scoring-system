from pathlib import Path
from xml.sax.saxutils import escape
from docx import Document
from docx.shared import Cm,Pt
from docx.oxml.ns import qn
from reportlab.platypus import SimpleDocTemplate,Paragraph
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
R=Path(__file__).resolve().parents[1];O=R/'阶段汇报_2026-11-30'
d=Document();sec=d.sections[0];sec.top_margin=sec.bottom_margin=Cm(1.6);sec.left_margin=sec.right_margin=Cm(1.8)
for n,size in [('Normal',10),('Title',20),('Heading 1',12)]:
 st=d.styles[n];st.font.name='Microsoft YaHei';st.element.rPr.rFonts.set(qn('w:eastAsia'),'Microsoft YaHei');st.font.size=Pt(size)
pdfmetrics.registerFont(TTFont('CN','C:/Windows/Fonts/msyh.ttc',subfontIndex=0))
styles={k:ParagraphStyle(k,fontName='CN',fontSize=z,leading=l,spaceAfter=a,wordWrap='CJK',keepWithNext=k!='body') for k,z,l,a in [('title',20,28,15),('heading',12,19,9),('body',10,15.5,7)]};story=[]
for line in (O/'三次更新逐页汇报稿.md').read_text(encoding='utf8').splitlines():
 if not line.strip():continue
 kind='heading' if line.startswith('## ') else 'title' if line.startswith('# ') else 'body';text=line[3:] if kind=='heading' else line[2:] if kind=='title' else line
 d.add_paragraph(text,'Heading 1' if kind=='heading' else 'Title' if kind=='title' else 'Normal');story.append(Paragraph(escape(text),styles[kind]))
d.save(O/'三次更新逐页汇报稿.docx')
def footer(c,doc):c.setFont('CN',8);c.drawRightString(545,23,str(doc.page))
SimpleDocTemplate(str(O/'三次更新逐页汇报稿.pdf'),pagesize=(595.28,841.89),leftMargin=49,rightMargin=49,topMargin=39,bottomMargin=39).build(story,onFirstPage=footer,onLaterPages=footer)
print('Speech PDF and editable DOCX updated')
