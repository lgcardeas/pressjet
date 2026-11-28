import json
D=json.load(open('invoice.json'))
def n(t,s=None,*c,**p):
 if s: p['style']=s
 return {'type':t,'properties':p,'children':list(c)}
def txt(v,s=None,**p): return n('text',s,str(v),**p)
def block(title,d):
 return n('view',{'flex':1},txt(title,{'fontSize':9,'fontWeight':'bold','color':'#536777','marginBottom':4}),txt(d['name'],{'fontWeight':'bold'}),txt('\n'.join(d['address'])),txt('Tax ID: '+d['taxId']))
cols=[('#',25,'right'),('SKU',68,'left'),('Description',None,'left'),('Qty',30,'right'),('Unit price',60,'right'),('Amount',65,'right')]
def cell(v,w,a,**s): return txt(v,dict(({'width':w} if w else {'flex':1}),textAlign=a,**s))
def row(vals,header=False):
 return n('view',{'flexDirection':'row','gap':6,'paddingVertical':5,'paddingHorizontal':4,'backgroundColor':'#e8eff2' if header else '#ffffff','borderBottomWidth':0.5,'borderBottomColor':'#d9e1e5'},*[cell(v,w,a,**({'fontWeight':'bold','fontSize':8.5} if header else {})) for v,(_,w,a) in zip(vals,cols)],**({'fixed':True} if header else {'wrap':False}))
items=[row([x['line'],x['sku'],x['description'],x['quantity'],x['unitPrice'],x['amount']]) for x in D['items']]
table=n('view',None,row([x[0] for x in cols],True),*items)
def total(label,value,bold=False):
 return n('view',{'flexDirection':'row','justifyContent':'flex-end','paddingVertical':3},txt(label,{'width':110,'textAlign':'right','fontWeight':'bold' if bold else 'normal'}),txt(value,{'width':90,'textAlign':'right','fontWeight':'bold' if bold else 'normal'}))
summary=n('view',{'marginTop':12},total('Subtotal',D['subtotal']),total('Tax ('+D['taxRate']+')',D['tax']),total('Total due',D['total'],True),wrap=False)
footer=txt('',{'position':'absolute','bottom':22,'left':40,'right':40,'fontSize':8,'color':'#64747d','textAlign':'right'},fixed=True,pageNumberText=D['invoiceNumber']+'  |  Page {pageNumber} of {totalPages}')
page=n('page',{'padding':40,'paddingBottom':52,'fontSize':9,'lineHeight':1.3,'color':'#172b36'},txt('Invoice',{'fontSize':24,'fontWeight':'bold','color':'#153d50'}),txt(D['invoiceNumber'],{'fontSize':12,'fontWeight':'bold','marginBottom':8}),txt('Issued: '+D['issued']+'    Due: '+D['due']+'    Currency: '+D['currency'],{'marginBottom':18}),n('view',{'flexDirection':'row','gap':25,'marginBottom':20},block('SELLER',D['seller']),block('BUYER',D['buyer'])),table,summary,txt(D['paymentNote'],{'marginTop':15}),footer,size='A4')
json.dump(n('document',None,page,title='Invoice '+D['invoiceNumber']),open('doc.json','w'),ensure_ascii=False)
