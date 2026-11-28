import json
D=json.load(open('datasheet.json'))
def n(t,s=None,*c,**p):
 if s: p['style']=s
 return {'type':t,'properties':p,'children':list(c)}
def txt(x,s=None): return n('text',s,x)
def section(title, headers, rows, widths):
 def row(vals,head=False,i=0):
  cells=[txt(str(v),{'width':w,'fontWeight':'bold' if head else 'normal','color':'#31536a' if head else '#182d3a'}) for v,w in zip(vals,widths)]
  return n('view',{'flexDirection':'row','paddingVertical':4.5,'paddingHorizontal':7,'backgroundColor':'#eaf2f5' if head else ('#f7fafb' if i%2==0 else '#ffffff'),'borderBottomWidth':0.35,'borderBottomColor':'#d9e3e8'},*cells,wrap=False)
 return n('view',{'marginTop':11},txt(title,{'fontSize':11,'fontWeight':'bold','color':'#123e56','marginBottom':4}),row(headers,True),*[row(r,i=i) for i,r in enumerate(rows)])
children=[txt(D['product'],{'fontSize':21,'fontWeight':'bold','color':'#123e56'}),txt(D['tagline'],{'fontSize':10,'color':'#355b6c','marginTop':3}),txt(D['revision'],{'fontSize':8.5,'color':'#617782','marginTop':5}),n('view',{'height':2,'backgroundColor':'#1a8792','marginTop':9}),section('Specifications',['Parameter','Value'],[[x['parameter'],x['value']] for x in D['specifications']],['44%','56%']),section('Technical contacts',['Name','Location','Role'],[[x['name'],x['location'],x['role']] for x in D['contacts']],['34%','31%','35%']),section('Price per unit',['Quantity','EUR','GBP','JPY'],[[x['quantity'],x['eur'],x['gbp'],x['jpy']] for x in D['prices']],['31%','23%','23%','23%']),txt(D['note'],{'fontSize':8,'color':'#526b77','position':'absolute','bottom':35,'left':35,'right':35})]
page=n('page',{'padding':35,'fontSize':10,'lineHeight':1.2,'fontFamily':'Archivo'},*children,size='A4')
json.dump(n('document',None,page,title=D['product']),open('doc.json','w'),ensure_ascii=False)
