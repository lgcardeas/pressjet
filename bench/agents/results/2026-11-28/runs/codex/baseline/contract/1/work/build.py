import re, html
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import letter
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

pdfmetrics.registerFont(TTFont('DejaVu','/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf'))
pdfmetrics.registerFont(TTFont('DejaVu-Bold','/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'))
pdfmetrics.registerFontFamily('DejaVu',normal='DejaVu',bold='DejaVu-Bold')
body=ParagraphStyle('body',fontName='DejaVu',fontSize=9.5,leading=14,alignment=TA_JUSTIFY,spaceAfter=8,allowWidows=0,allowOrphans=0)
heading=ParagraphStyle('heading',parent=body,fontName='DejaVu-Bold',fontSize=10.5,leading=14,spaceBefore=7,spaceAfter=5,keepWithNext=True)
title=ParagraphStyle('title',parent=heading,fontSize=15,leading=20,alignment=TA_CENTER,spaceBefore=0,spaceAfter=16)
sig=ParagraphStyle('sig',parent=body,alignment=0,fontSize=9,leading=14,spaceAfter=0)
class NumberedCanvas(canvas.Canvas):
 def __init__(self,*a,**kw):
  canvas.Canvas.__init__(self,*a,**kw); self.states=[]
 def showPage(self):
  self.states.append(dict(self.__dict__)); self._startPage()
 def save(self):
  total=len(self.states)
  for state in self.states:
   self.__dict__.update(state); self.setFont('DejaVu',8); self.setFillColor(colors.HexColor('#555555'))
   self.drawCentredString(306,758,'Master Services Agreement — Confidential')
   self.drawCentredString(306,35,f'Page {self._pageNumber} of {total}')
   canvas.Canvas.showPage(self)
  canvas.Canvas.save(self)
def markup(s):
 s=html.escape(s)
 return re.sub(r'\*\*(.*?)\*\*',r'<b>\1</b>',s)
text=open('agreement.md',encoding='utf8').read()
main,signature=text.split('## Signatures')
parts=main.strip().split('\n\n')
story=[]
for p in parts:
 if p.startswith('# '): story.append(Paragraph(markup(p[2:]),title))
 elif p.startswith('## '): story.append(Paragraph(markup(p[3:]),heading))
 else: story.append(Paragraph(markup(p.replace('\n',' ')),body))
lines=signature.strip().splitlines()
sentence=lines[0]
rows=[]
for line in lines[2:]:
 cells=[x.strip() for x in line.strip().strip('|').split('|')]
 if cells[0].startswith('---'): continue
 rows.append([Paragraph(markup(c),sig) for c in cells])
t=Table(rows,colWidths=[234,234],hAlign='LEFT',style=TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),0),('RIGHTPADDING',(0,0),(-1,-1),12),('TOPPADDING',(0,0),(-1,-1),3),('BOTTOMPADDING',(0,0),(-1,-1),3)]))
story.append(KeepTogether([Paragraph('Signatures',heading),Paragraph(markup(sentence),body),Spacer(1,5),t]))
doc=SimpleDocTemplate('out.pdf',pagesize=letter,leftMargin=72,rightMargin=72,topMargin=60,bottomMargin=60,title='Master Services Agreement')
doc.build(story,canvasmaker=NumberedCanvas)
