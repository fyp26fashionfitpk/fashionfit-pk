from pathlib import Path
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,PageBreak,KeepTogether
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from xml.sax.saxutils import escape
import re,fitz
root=Path.cwd();out=root/'output/pdf';out.mkdir(parents=True,exist_ok=True)
styles=getSampleStyleSheet();styles.add(ParagraphStyle(name='Body',fontName='Helvetica',fontSize=9.5,leading=14,spaceAfter=7,textColor=colors.HexColor('#263449')));styles.add(ParagraphStyle(name='Cell',fontName='Helvetica',fontSize=8,leading=11));styles['Heading1'].textColor=colors.HexColor('#0f665a');styles['Heading2'].textColor=colors.HexColor('#0f665a')
def para(s,style='Body'):
 s=escape(s);s=re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',s);return Paragraph(s,styles[style])
lines=(root/'docs/FYP1_REPORT_2026-12-01.md').read_text(encoding='utf-8-sig').splitlines();story=[];i=0
while i<len(lines):
 line=lines[i].strip();i+=1
 if not line:continue
 if line.startswith('|'):
  rows=[line]
  while i<len(lines) and lines[i].strip().startswith('|'):rows.append(lines[i].strip());i+=1
  data=[[para(c.strip(),'Cell') for c in r.strip('|').split('|')] for r in rows if not re.match(r'^\|[\s:|\-]+\|$',r)]
  if data:
   count=len(data[0]);widths=[490/count]*count
   if count==4:widths=[70,90,165,165]
   table=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT');table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e1efeb')),('VALIGN',(0,0),(-1,-1),'TOP'),('LINEBELOW',(0,0),(-1,0),.7,colors.HexColor('#0f665a')),('LINEBELOW',(0,1),(-1,-1),.3,colors.HexColor('#d9e0df')),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7)]));story.extend([table,Spacer(1,12)])
 elif line.startswith('# '):story.extend([para(line[2:],'Title'),Spacer(1,10)])
 elif line.startswith('## '):story.append(para(line[3:],'Heading1'))
 elif line.startswith('- '):story.append(para(line[2:]))
 else:story.append(para(line))
def footer(c,d):
 c.setStrokeColor(colors.HexColor('#cfdad6'));c.line(48,40,547,40);c.setFont('Helvetica',8);c.setFillColor(colors.HexColor('#576879'));c.drawString(48,27,'FashionFit-PK | FYP I | Evidence snapshot 1 December 2026');c.drawRightString(547,27,str(d.page))
pdf=out/'FashionFit_PK_FYP1_Report_2026-12-01.pdf';SimpleDocTemplate(str(pdf),pagesize=A4,leftMargin=50,rightMargin=50,topMargin=48,bottomMargin=54).build(story,onFirstPage=footer,onLaterPages=footer)
doc=fitz.open(pdf);preview=root/'tmp/pdfs';preview.mkdir(parents=True,exist_ok=True)
for j,page in enumerate(doc):page.get_pixmap(matrix=fitz.Matrix(1,1)).save(preview/f'report_{j+1}.png')
from PIL import Image,ImageOps,ImageDraw
thumbs=[]
for p in sorted(preview.glob('report_*.png')):
 im=Image.open(p).convert('RGB');im.thumbnail((297,421));thumbs.append(im.copy())
sheet=Image.new('RGB',(297*3,445*((len(thumbs)+2)//3)),'#d9dedb')
for j,im in enumerate(thumbs):sheet.paste(im,((j%3)*297,(j//3)*445))
sheet.save(preview/'report_contact_sheet.jpg')
print(str(pdf),len(doc),'pages')
