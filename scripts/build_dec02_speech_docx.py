from pathlib import Path
import re
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

root=Path(__file__).resolve().parents[1]
lines=(root/'汇报稿_12月2_逐页口语版.txt').read_text(encoding='utf-8').splitlines()
doc=Document()
sec=doc.sections[0]
sec.page_width=Inches(8.5);sec.page_height=Inches(11)
sec.top_margin=sec.bottom_margin=sec.left_margin=sec.right_margin=Inches(1)
for name in ['Normal','Title','Heading 1','Heading 2','Footer']:
 st=doc.styles[name];st.font.name='Times New Roman'
 st.element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'宋体')
 st.font.color.rgb=RGBColor(0,0,0)
 st.paragraph_format.line_spacing=1.1
 st.paragraph_format.space_after=Pt(6)
doc.styles['Normal'].font.size=Pt(12)
doc.styles['Title'].font.size=Pt(18)
doc.styles['Heading 1'].font.size=Pt(15)
doc.styles['Heading 2'].font.size=Pt(13)
for name in ['Heading 1','Heading 2']:
 doc.styles[name].paragraph_format.space_before=Pt(12)
 doc.styles[name].paragraph_format.keep_with_next=True
for b in doc.styles['Title'].element.xpath('./w:pPr/w:pBdr/w:bottom'):b.set(qn('w:val'),'nil')
backup=False
for i,line in enumerate(lines):
 if not line.strip():continue
 if i==0:doc.add_paragraph(line,'Title');continue
 if line=='正文' or line.startswith('备答区：') or line.startswith('内容依据（'):
  doc.add_page_break();doc.add_heading(line,1)
  if line.startswith('备答区：'):backup=True
 elif line in ['使用说明','上台前核对的四个口径']:
  doc.add_heading(line,1)
 elif re.match(r'^第\d+页',line):doc.add_heading(line,2)
 elif backup and re.match(r'^\d+\. ',line):doc.add_heading(line,2)
 else:
  p=doc.add_paragraph(line)
  p.paragraph_format.widow_control=True
  if line.startswith('['):
   for r in p.runs:r.italic=True
footer=sec.footer.paragraphs[0];footer.alignment=1
footer.add_run('汇报稿  ')
fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');footer._p.append(fld)
out=root/'汇报稿_12月2_逐页口语版.docx'
doc.save(out)
check=Document(out)
assert len([p for p in check.paragraphs if re.match(r'^第\d+页',p.text)])==40
assert all(line in '\n'.join(p.text for p in check.paragraphs) for line in lines if line.strip())
print(out)
