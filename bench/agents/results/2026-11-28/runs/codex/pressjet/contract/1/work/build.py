import json,re
s=open('agreement.md').read()
def n(t,style=None,*children,**p):
 if style:p['style']=style
 return {'type':t,'properties':p,'children':list(children)}
def txt(s,style=None): return n('text',style,s)
parts=re.split(r'\n## ',s)
title,opening=parts[0].split('\n\n',1)
children=[n('text',{'position':'absolute','top':27,'left':54,'right':54,'fontSize':8,'color':'#555555','textAlign':'center'},'Master Services Agreement — Confidential',fixed=True),n('text',{'position':'absolute','bottom':25,'left':54,'right':54,'fontSize':8,'textAlign':'center'},fixed=True,pageNumberText='Page {pageNumber} of {totalPages}'),txt(title[2:],{'fontSize':16,'fontWeight':'bold','textAlign':'center','marginBottom':16})]
sp=re.split(r'(\*\*.*?\*\*)',opening.strip())
children.append(n('text',{'textAlign':'justify','marginBottom':10},*[n('text',{'fontWeight':'bold'},x[2:-2]) if x.startswith('**') else x for x in sp]))
for part in parts[1:-1]:
 heading,body=part.split('\n\n',1)
 paras=body.strip().split('\n\n')
 children.append(n('view',{'marginBottom':8},txt(heading,{'fontWeight':'bold','marginBottom':4}),txt(paras[0],{'textAlign':'justify','marginBottom':5}),wrap=False))
 for p in paras[1:]: children.append(txt(p,{'textAlign':'justify','marginBottom':10}))
sig=parts[-1].splitlines()
rows=[x for x in sig if x.startswith('|')][2:]
cols=list(zip(*[[v.strip() for v in row.strip('|').split('|')] for row in rows]))
columns=[]
for i,col in enumerate(cols):
 lines=['For the Provider' if i==0 else 'For the Client']+list(col)
 columns.append(n('view',{'flex':1},*[txt(line,{'fontWeight':'bold' if j==0 else 'normal','marginBottom':8}) for j,line in enumerate(lines)]))
children.append(n('view',{'marginTop':3},txt('Signatures',{'fontWeight':'bold','marginBottom':6}),txt('IN WITNESS WHEREOF the parties have signed this Agreement on the Effective Date.',{'marginBottom':14}),n('view',{'flexDirection':'row','gap':20},*columns),wrap=False))
page=n('page',{'paddingTop':60,'paddingBottom':58,'paddingLeft':60,'paddingRight':60,'fontSize':10,'fontFamily':'Times-Roman','lineHeight':1.3},*children,size='LETTER')
json.dump(n('document',None,page,title='Master Services Agreement'),open('doc.json','w'),ensure_ascii=False)
