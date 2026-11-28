import json
from xml.sax.saxutils import escape
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether

with open('invoice.json', encoding='utf-8') as f: d=json.load(f)
pdfmetrics.registerFont(TTFont('DejaVu','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))
pdfmetrics.registerFont(TTFont('DejaVuBold','/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'))
W,H=A4
class NumberedCanvas(canvas.Canvas):
 def __init__(self,*a,**kw):
  canvas.Canvas.__init__(self,*a,**kw); self.states=[]
 def showPage(self):
  self.states.append(dict(self.__dict__)); self._startPage()
 def save(self):
  n=len(self.states)
  for state in self.states:
   self.__dict__.update(state); self.footer(n); canvas.Canvas.showPage(self)
  canvas.Canvas.save(self)
 def footer(self,n):
  self.setStrokeColor(colors.HexColor('#d5dce4')); self.line(40,42,W-40,42)
  self.setFont('DejaVu',8); self.setFillColor(colors.HexColor('#58687a'))
  self.drawString(40,27,d['invoiceNumber']); self.drawRightString(W-40,27,f'Page {self._pageNumber} of {n}')
styles={
 'title':ParagraphStyle('title',fontName='DejaVuBold',fontSize=23,leading=28,textColor=colors.HexColor('#14283e')),
 'normal':ParagraphStyle('normal',fontName='DejaVu',fontSize=9,leading=14,textColor=colors.HexColor('#23364a')),
 'label':ParagraphStyle('label',fontName='DejaVuBold',fontSize=8,leading=12,textColor=colors.HexColor('#52687e')),
 'cell':ParagraphStyle('cell',fontName='DejaVu',fontSize=8,leading=11,textColor=colors.HexColor('#23364a')),
 'head':ParagraphStyle('head',fontName='DejaVuBold',fontSize=8,leading=10,textColor=colors.white),
 'right':ParagraphStyle('right',fontName='DejaVu',fontSize=9,leading=15,alignment=2,textColor=colors.HexColor('#23364a')),
 'total':ParagraphStyle('total',fontName='DejaVuBold',fontSize=10,leading=16,alignment=2,textColor=colors.HexColor('#14283e')),
}
def p(s,style='normal'): return Paragraph(escape(str(s)),styles[style])
doc=SimpleDocTemplate('out.pdf',pagesize=A4,leftMargin=40,rightMargin=40,topMargin=38,bottomMargin=58,title='Invoice '+d['invoiceNumber'])
story=[p('Invoice','title'),Spacer(1,5)]
meta=Table([[p('Invoice number','label'),p(d['invoiceNumber']),p('Issued','label'),p(d['issued']),p('Due','label'),p(d['due'])]],colWidths=[77,113,43,85,32,85])
meta.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),0),('RIGHTPADDING',(0,0),(-1,-1),4)])); story += [meta,Spacer(1,18)]
def address(who):
 return [p(who['name']),*[p(a) for a in who['address']],p('Tax ID: '+who['taxId'])]
parties=Table([[p('SELLER','label'),p('BUYER','label')],[address(d['seller']),address(d['buyer'])]],colWidths=[257,258])
parties.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),0),('RIGHTPADDING',(0,0),(-1,-1),10),('BOTTOMPADDING',(0,0),(-1,0),5)])); story += [parties,Spacer(1,18),p('Currency: '+d['currency'],'label'),Spacer(1,6)]
heads=['#','SKU','Description','Qty','Unit price','Amount']
rows=[[p(x,'head') for x in heads]]
for x in d['items']:
 rows.append([p(x['line'],'cell'),p(x['sku'],'cell'),p(x['description'],'cell'),p(x['quantity'],'cell'),p(x['unitPrice'],'cell'),p(x['amount'],'cell')])
t=Table(rows,colWidths=[29,77,222,34,74,79],repeatRows=1,splitByRow=1,hAlign='LEFT')
t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#233e58')),('VALIGN',(0,0),(-1,-1),'TOP'),('ALIGN',(0,1),(0,-1),'RIGHT'),('ALIGN',(3,1),(-1,-1),'RIGHT'),('LEFTPADDING',(0,0),(-1,-1),5),('RIGHTPADDING',(0,0),(-1,-1),5),('TOPPADDING',(0,0),(-1,0),8),('BOTTOMPADDING',(0,0),(-1,0),8),('TOPPADDING',(0,1),(-1,-1),5),('BOTTOMPADDING',(0,1),(-1,-1),5),('LINEBELOW',(0,1),(-1,-1),0.35,colors.HexColor('#dce3ea'))]))
# Paragraphs need their own alignment, regardless of the table cell alignment.
for row in rows[1:]:
 for i in (0,3,4,5): row[i].style=ParagraphStyle('num',parent=styles['cell'],alignment=2)
for i in (0,3,4,5): rows[0][i].style=ParagraphStyle('headnum',parent=styles['head'],alignment=2)
story += [t,Spacer(1,13)]
tot=Table([[p('Subtotal','right'),p(d['subtotal'],'right')],[p('Tax ('+d['taxRate']+')','right'),p(d['tax'],'right')],[p('Total due','total'),p(d['total'],'total')]],colWidths=[390,125])
tot.setStyle(TableStyle([('LEFTPADDING',(0,0),(-1,-1),0),('RIGHTPADDING',(0,0),(-1,-1),5),('TOPPADDING',(0,0),(-1,-1),2),('BOTTOMPADDING',(0,0),(-1,-1),2),('LINEABOVE',(0,2),(-1,2),0.8,colors.HexColor('#233e58'))]))
story += [KeepTogether([tot,Spacer(1,15),p(d['paymentNote'])])]
doc.build(story,canvasmaker=NumberedCanvas)
