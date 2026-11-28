import json
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit

with open('datasheet.json', encoding='utf8') as f: d=json.load(f)
pdfmetrics.registerFont(TTFont('DV','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))
pdfmetrics.registerFont(TTFont('DVB','/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'))
c=canvas.Canvas('out.pdf',pagesize=A4, pageCompression=1)
W,H=A4; left=42; right=W-42; width=right-left
ink=HexColor('#172d3a'); muted=HexColor('#526873'); teal=HexColor('#087d80'); line=HexColor('#d9e3e5'); pale=HexColor('#edf4f4')
def text(x,y,s,size=9,font='DV',color=ink):
 c.setFillColor(color); c.setFont(font,size); c.drawString(x,y,s)
def section(y,title):
 text(left,y,title,11,'DVB'); c.setStrokeColor(teal); c.setLineWidth(1.2); c.line(left,y-6,right,y-6)
def table(y, headers, rows, fractions, rowh=17, fs=8.5):
 xs=[left+width*x for x in fractions]
 c.setFillColor(pale); c.rect(left,y-rowh,width,rowh,fill=1,stroke=0)
 for x,h in zip(xs,headers): text(x+6,y-rowh+5,h,8,'DVB',muted)
 y-=rowh
 for row in rows:
  for i,(x,v) in enumerate(zip(xs,row)):
   end=xs[i+1] if i+1<len(xs) else right
   assert pdfmetrics.stringWidth(v,'DV',fs)<=end-x-12, (v,end-x)
   text(x+6,y-rowh+5,v,fs)
  c.setStrokeColor(line); c.setLineWidth(.4); c.line(left,y-rowh,right,y-rowh)
  y-=rowh
 return y
text(left, H-52,d['product'],17,'DVB')
text(left,H-70,d['tagline'],9.2,color=muted)
text(left,H-87,d['revision'],8.5,color=teal)
section(H-115,'Specifications')
y=table(H-127,['Parameter','Value'],[[r['parameter'],r['value']] for r in d['specifications']],[0,.43],17,9)
section(y-24,'Technical contacts')
y=table(y-36,['Name','Location','Role'],[[r['name'],r['location'],r['role']] for r in d['contacts']],[0,.36,.66],18,8.2)
section(y-24,'Price per unit')
y=table(y-36,['Quantity','EUR','GBP','JPY'],[[r['quantity'],r['eur'],r['gbp'],r['jpy']] for r in d['prices']],[0,.34,.56,.78],18,9)
assert y>85, y
c.setStrokeColor(line); c.line(left,70,right,70)
lines=simpleSplit(d['note'],'DV',7.5,width)
assert len(lines)<=2
for i,s in enumerate(lines): text(left,55-i*10,s,7.5,color=muted)
c.showPage(); c.save()
