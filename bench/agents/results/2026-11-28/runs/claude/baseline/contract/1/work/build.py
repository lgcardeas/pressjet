import re
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle, KeepTogether
d='/usr/share/fonts/truetype/liberation/LiberationSerif-'
for n,f in [('S','Regular'),('S-B','Bold'),('S-I','Italic'),('S-BI','BoldItalic')]:
    pdfmetrics.registerFont(TTFont(n,d+f+'.ttf'))
pdfmetrics.registerFontFamily('S',normal='S',bold='S-B',italic='S-I',boldItalic='S-BI')
body=ParagraphStyle('b',fontName='S',fontSize=11,leading=15,alignment=TA_JUSTIFY,spaceAfter=8,allowOrphans=0,allowWidows=0)
h=ParagraphStyle('h',parent=body,fontName='S-B',alignment=0,spaceBefore=6,spaceAfter=4,keepWithNext=1)
title=ParagraphStyle('t',parent=body,fontName='S-B',fontSize=20,leading=26,alignment=TA_CENTER,spaceAfter=14)
cell=ParagraphStyle('c',parent=body,alignment=0,spaceAfter=0)
def md(t):
    t=t.replace('&','&amp;').replace('<','&lt;')
    return re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',t)
lines=open('agreement.md',encoding='utf-8').read().split('\n')
fl=[];i=0;sig=[]
while i<len(lines):
    l=lines[i]
    if l.startswith('# '): fl.append(Paragraph(md(l[2:]),title))
    elif l.startswith('## Signatures'):
        sig.append(Paragraph('Signatures',h))
    elif l.startswith('## '): fl.append(Paragraph(md(l[3:]),h))
    elif l.startswith('|'):
        rows=[]
        while i<len(lines) and lines[i].startswith('|'):
            c=[x.strip() for x in lines[i].strip().strip('|').split('|')]
            if not set(c[0])<=set('-'): rows.append(c)
            i+=1
        data=[[Paragraph('<b>%s</b>'%md(x) if r==0 else md(x),cell) for x in row] for r,row in enumerate(rows)]
        t=Table(data,colWidths=[3.25*inch,3.25*inch])
        t.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7),('LEFTPADDING',(0,0),(-1,-1),0)]))
        sig.append(Spacer(1,8)); sig.append(t); continue
    elif l.strip():
        if l.startswith('IN WITNESS'): sig.append(Paragraph(md(l),body))
        else: fl.append(Paragraph(md(l),body))
    i+=1
fl.append(KeepTogether(sig))
class C(canvas.Canvas):
    def __init__(s,*a,**k): super().__init__(*a,**k); s.pg=[]
    def showPage(s): s.pg.append(dict(s.__dict__)); s._startPage()
    def save(s):
        n=len(s.pg)
        for p in s.pg:
            s.__dict__.update(p)
            s.setFont('S',9)
            s.drawCentredString(letter[0]/2,letter[1]-0.55*inch,'Master Services Agreement — Confidential')
            s.line(inch,letter[1]-0.65*inch,letter[0]-inch,letter[1]-0.65*inch)
            s.drawCentredString(letter[0]/2,0.55*inch,'Page %d of %d'%(s._pageNumber,n))
            super().showPage()
        super().save()
doc=BaseDocTemplate('out.pdf',pagesize=letter,title='Master Services Agreement')
doc.addPageTemplates([PageTemplate(frames=[Frame(inch,0.9*inch,letter[0]-2*inch,letter[1]-1.9*inch,leftPadding=0,rightPadding=0)])])
doc.build(fl,canvasmaker=C)
