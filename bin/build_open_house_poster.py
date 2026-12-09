from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
import fitz
root=Path.cwd();out=root/'output/pdf';out.mkdir(parents=True,exist_ok=True)
w,h=1191,1684;c=canvas.Canvas(str(out/'FashionFit_PK_Open_House_Poster_2026-12-01.pdf'),pagesize=(w,h))
navy=colors.HexColor('#142638');green=colors.HexColor('#0f665a');muted=colors.HexColor('#496171')
c.setFillColor(navy);c.rect(0,h-230,w,230,fill=1,stroke=0)
def text(x,y,s,size=22,col=navy,bold=False):
 c.setFillColor(col);c.setFont('Helvetica-Bold' if bold else 'Helvetica',size);c.drawString(x,y,s)
def block(x,y,title,body,width=510):
 text(x,y,title,28,green,True)
 p=Paragraph(body,ParagraphStyle('poster',fontName='Helvetica',fontSize=19,leading=27,textColor=navy));_,hh=p.wrap(width,800);p.drawOn(c,x,y-20-hh);return y-45-hh
text(55,h-80,'FashionFit-PK',56,colors.white,True)
text(55,h-127,'Pakistani clothing segmentation and virtual try-on',29,colors.white)
text(55,h-178,'FYP I research prototype | Information Technology University, Lahore',20,colors.HexColor('#c9ded8'))
x1,x2=55,625;y=h-285
block(x1,y,'Research question','Can better component masks improve Pakistani clothing transfer, and which pretrained route gives a useful front-view preview?')
block(x2,y,'Product scope','Adult kurtas, girls\' ethnic outfits, cross-age appearance transfer and adult bridal diagnostics. Front view is the primary output. Physical sizing and unseen-back reconstruction remain outside validated scope.')
y=h-500
text(x1,y,'Two explicit pipelines',28,green,True)
for i,(title,body) in enumerate([('Product default: FASHN VTON 1.5','Person + original model photo / flat-lay\nPretrained internal mask-free conditioning\nFront preview + evidence archive'),('Research route: CatVTON','Person + fixed donor cutout + target mask\nBaseline / adapted / reviewed manual masks\nControlled front-view comparison')]):
 yy=y-65-i*155;text(x1,yy,title,21,navy,True)
 for j,line in enumerate(body.splitlines()):text(x1,yy-35-j*27,line,17,muted)
text(x2,y,'Reviewed segmentation data',28,green,True)
text(x2,y-60,'192 images',38,navy,True);text(x2,y-96,'133 train / 29 validation / 30 test',20,muted)
for j,(label,val) in enumerate([('Generic baseline',36.51),('Adult Gold',64.48),('Universal adapted',72.64)]):
 yy=y-160-j*70;text(x2,yy,label,19,navy);c.setFillColor(green if j==2 else colors.HexColor('#93afa7'));c.rect(x2,yy-29,val*4,15,fill=1,stroke=0);text(x2+350,yy-30,f'{val:.2f}%',19,navy,True)
text(x2,y-365,'Pooled foreground mIoU, 30 test images',17,muted)
y=790
text(x1,y,'One controlled adult example',28,green,True)
image=root.parent/'FashionFit_Completion_2026-12-01/inspection_C001/outputs_sheet.jpg'
c.drawImage(ImageReader(str(image)),x1,y-435,width=w-110,height=405,preserveAspectRatio=True,anchor='c')
text(x1,y-470,'Agent visual inspection: masks reduce shoulder gaps, while CatVTON still softens the print.',17,muted)
text(x1,y-498,'FASHN transfers a stronger design but changes garment length and lower clothing.',17,muted)
y=235
block(x1,y,'Measured tradeoff','Earlier single-evaluator strict passes: original-photo FASHN 6/20; adapted-mask CatVTON 2/20. These are exploratory ratings, not universal accuracy.',510)
block(x2,y,'Limitations and provenance','Catalog subjects may recur. New full-bridal diagnostics and the full mask comparison require completed outputs and inspection. Segmentation IoU does not measure try-on fidelity.',510)
text(55,38,'Sources: FashionFit-PK recorded study; official FASHN release; CatVTON, ICLR 2025. Evidence snapshot 1 December 2026.',12,muted)
c.save()
doc=fitz.open(out/'FashionFit_PK_Open_House_Poster_2026-12-01.pdf');doc[0].get_pixmap(matrix=fitz.Matrix(.6,.6)).save(root/'tmp/pdfs/poster_preview.png')
print('Poster PDF generated')
