import csv, re, html
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
pdfmetrics.registerFont(TTFont('Lato','/usr/share/fonts/truetype/lato/Lato-Regular.ttf'))
pdfmetrics.registerFont(TTFont('LatoBold','/usr/share/fonts/truetype/lato/Lato-Bold.ttf'))
pdfmetrics.registerFont(TTFont('LatoHeavy','/usr/share/fonts/truetype/lato/Lato-Heavy.ttf'))
navy=colors.HexColor('#142c3c'); muted=colors.HexColor('#526977'); teal=colors.HexColor('#147c7a'); pale=colors.HexColor('#eff5f4'); line=colors.HexColor('#d5e1e2')
styles={
 'title':ParagraphStyle('title',fontName='LatoHeavy',fontSize=25,leading=29,textColor=navy,spaceAfter=7),
 'sub':ParagraphStyle('sub',fontName='Lato',fontSize=12,leading=16,textColor=navy,spaceAfter=5),
 'date':ParagraphStyle('date',fontName='Lato',fontSize=9,leading=13,textColor=muted,spaceAfter=18),
 'heading':ParagraphStyle('heading',fontName='LatoBold',fontSize=13,leading=17,textColor=navy,spaceBefore=13,spaceAfter=6,keepWithNext=True),
 'body':ParagraphStyle('body',fontName='Lato',fontSize=10,leading=14.5,textColor=navy,spaceAfter=9,allowWidows=0,allowOrphans=0),
 'figure':ParagraphStyle('figure',fontName='LatoHeavy',fontSize=18,leading=22,textColor=teal),
 'label':ParagraphStyle('label',fontName='Lato',fontSize=8,leading=10,textColor=muted),
 'th':ParagraphStyle('th',fontName='LatoBold',fontSize=8,leading=10,textColor=colors.white),
 'thr':ParagraphStyle('thr',fontName='LatoBold',fontSize=8,leading=10,textColor=colors.white,alignment=TA_RIGHT),
 'cell':ParagraphStyle('cell',fontName='Lato',fontSize=9,leading=11,textColor=navy),
 'num':ParagraphStyle('num',fontName='Lato',fontSize=9,leading=11,textColor=navy,alignment=TA_RIGHT),
}
class NumberedCanvas(canvas.Canvas):
 def __init__(self,*args,**kwargs):
  canvas.Canvas.__init__(self,*args,**kwargs); self.pages=[]
 def showPage(self):
  self.pages.append(dict(self.__dict__)); self._startPage()
 def save(self):
  n=len(self.pages)
  for state in self.pages:
   self.__dict__.update(state); self.decorate(n); canvas.Canvas.showPage(self)
  canvas.Canvas.save(self)
 def decorate(self,n):
  w,h=letter
  if self._pageNumber>1:
   self.setFont('LatoBold',8); self.setFillColor(muted); self.drawString(48,h-32,'Quarterly Operations Review')
   self.setStrokeColor(line); self.line(48,h-39,w-48,h-39)
  self.setStrokeColor(line); self.line(48,37,w-48,37)
  self.setFont('Lato',8); self.setFillColor(muted); self.drawRightString(w-48,24,f'{self._pageNumber} / {n}')
text=open('report.md',encoding='utf-8').read()
lines=text.splitlines(); story=[]
story += [Paragraph(html.escape(lines[0][2:]),styles['title']),Paragraph(html.escape(lines[2].removeprefix('Subtitle: ')),styles['sub']),Paragraph(html.escape(lines[4].removeprefix('Date line: ')),styles['date'])]
figures=[]
for l in lines:
 if l.startswith('- '):
  value,label=l[2:].split(' — '); figures.append([Paragraph(html.escape(value),styles['figure']),Paragraph(html.escape(label),styles['label'])])
cards=Table([[Table([[v],[l]],colWidths=[108],style=TableStyle([('LEFTPADDING',(0,0),(-1,-1),0),('RIGHTPADDING',(0,0),(-1,-1),0),('TOPPADDING',(0,0),(-1,-1),0),('BOTTOMPADDING',(0,0),(-1,-1),3)])) for v,l in figures]],colWidths=[129]*4)
cards.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),pale),('BOX',(0,0),(-1,-1),0.5,line),('INNERGRID',(0,0),(-1,-1),0.5,colors.white),('LEFTPADDING',(0,0),(-1,-1),10),('RIGHTPADDING',(0,0),(-1,-1),10),('TOPPADDING',(0,0),(-1,-1),11),('BOTTOMPADDING',(0,0),(-1,-1),9)]))
story.extend([cards,Spacer(1,8)])
with open('metrics.csv',newline='',encoding='utf-8') as f: rows=list(csv.reader(f))
widths=[114,103,105,98,96]
tabledata=[]
for i,row in enumerate(rows):
 tabledata.append([Paragraph(html.escape(x),styles[('th' if j==0 else 'thr') if i==0 else ('cell' if j==0 else 'num')]) for j,x in enumerate(row)])
table=Table(tabledata,colWidths=widths,repeatRows=1,hAlign='LEFT')
table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),navy),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f2f6f6')]),('LINEBELOW',(0,-1),(-1,-1),0.6,line),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,0),7),('BOTTOMPADDING',(0,0),(-1,0),7),('TOPPADDING',(0,1),(-1,-1),4),('BOTTOMPADDING',(0,1),(-1,-1),4)]))
sections=re.split(r'(?m)^## (?=\d+\. )',text)[1:]
for section in sections:
 heading,body=section.split('\n',1)
 story.append(Paragraph(html.escape(heading.strip()),styles['heading']))
 for para in body.strip().split('\n\n'):
  if para.strip()=='[The table from metrics.csv goes here.]': story.extend([table,Spacer(1,10)])
  else: story.append(Paragraph(html.escape(' '.join(para.splitlines())),styles['body']))
doc=SimpleDocTemplate('out.pdf',pagesize=letter,leftMargin=48,rightMargin=48,topMargin=57,bottomMargin=53,title='Quarterly Operations Review',author='')
doc.build(story,canvasmaker=NumberedCanvas)
