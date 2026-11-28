import json,csv,re
from pathlib import Path
s=Path('report.md').read_text()
def n(t,style=None,*children,**p):
 if style: p['style']=style
 return {'type':t,'properties':p,'children':list(children)}
def txt(x,style=None,**p): return n('text',style,x,**p)
body={'fontSize':10,'lineHeight':1.38,'marginBottom':9,'color':'#293849'}
heading={'fontSize':14,'fontWeight':'bold','color':'#15344a','marginBottom':6}
children=[]
children.append(txt('Quarterly Operations Review',{'fontSize':25,'fontWeight':'bold','color':'#102d40','lineHeight':1.1,'marginBottom':5}))
children.append(txt('Freight network performance and outlook',{'fontSize':12,'color':'#416477','marginBottom':5}))
children.append(txt('Third quarter 2026 · Prepared for the operations committee',{'fontSize':9,'color':'#667c89','marginBottom':18}))
cards=[]
for value,label in [('3,770','Loads delivered'),('94.6%','On-time rate'),('$18.8M','Revenue'),('41.2 h','Average transit time')]:
 cards.append(n('view',{'flex':1,'backgroundColor':'#eef4f5','padding':10,'minHeight':58},txt(value,{'fontSize':17,'fontWeight':'bold','color':'#155568','marginBottom':4}),txt(label,{'fontSize':8,'color':'#425d6b'})))
children.append(n('view',{'flexDirection':'row','gap':8,'marginBottom':18},*cards))
sections=re.split(r'^## (\d+\. .+)$',s,flags=re.M)[1:]
rows=list(csv.reader(open('metrics.csv',newline='')))
widths=[110,95,100,103,92]
def row(vals,head=False):
 cells=[txt(v,{'width':w,'fontSize':8,'fontWeight':'bold' if head else 'normal','textAlign':'left' if i==0 else 'right','color':'#ffffff' if head else '#293849'}) for i,(v,w) in enumerate(zip(vals,widths))]
 return n('view',{'flexDirection':'row','paddingVertical':4,'paddingHorizontal':5,'backgroundColor':'#205467' if head else '#ffffff','borderBottomWidth':0.5,'borderBottomColor':'#dce5e8'},*cells,wrap=False,**({'fixed':True} if head else {}))
for title,content in zip(sections[::2],sections[1::2]):
 paras=[p.strip() for p in content.strip().split('\n\n')]
 first=paras.pop(0)
 children.append(n('view',None,txt(title,heading),txt(first,body),wrap=False))
 for p in paras:
  if p=='[The table from metrics.csv goes here.]':
   children.append(n('view',{'marginBottom':10},row(rows[0],True),*[row(r) for r in rows[1:]]))
  else: children.append(txt(p,body))
header=txt('Quarterly Operations Review',{'position':'absolute','top':20,'left':50,'right':50,'fontSize':8,'color':'#81939b'},fixed=True)
footer=n('text',{'position':'absolute','bottom':20,'left':50,'right':50,'fontSize':8,'color':'#72858f','textAlign':'center'},fixed=True,pageNumberText='{pageNumber} / {totalPages}')
page=n('page',{'paddingTop':45,'paddingBottom':48,'paddingHorizontal':50,'fontSize':10,'lineHeight':1.38},header,*children,footer,size='LETTER')
json.dump(n('document',None,page,title='Quarterly Operations Review'),open('doc.json','w'))
