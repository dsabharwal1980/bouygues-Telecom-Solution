"""Order versions of the profile templates (ESM requires Order templates for Order carts)."""
from ootb import act
from tpl import *
import tpl
def oroot(oid, code):
    return q1(f"SELECT Id FROM OrderItem WHERE OrderId='{oid}' AND Product2.ProductCode='{code}' AND {N}ParentItemId__c=null ORDER BY CreatedDate DESC LIMIT 1")['Id']
tpl.root = oroot
def srclines(k):
    return requests.get(BASE+'/query',headers=H,params={'q':f"SELECT Product2.ProductCode, {N}ParentItemId__c, {N}AttributeSelectedValues__c FROM QuoteLineItem WHERE QuoteId='{REG['DEMO:SRC:'+k]}' ORDER BY {N}LineNumber__c"}).json()['records']
def build(k, label):
    key='DEMO:OSCT:'+k
    if key in REG: return REG[key]
    r=act('CpqCartCreateCartInvocable',AccountId=REG['DEMO:ACC'],Name='BYTP source order – '+label,objectType='Order',recordTypeName='EnterpriseOrder',priceListName='B2B Pricelist')
    oid=r['out']['Id']; REG['DEMO:OSRC:'+k]=oid; save()
    ls=srclines(k); rootc=ls[0]['Product2']['ProductCode']
    print(k,'add',str(add(oid,rootc))[:120])
    have={l['Product2']['ProductCode'] for l in requests.get(BASE+'/query',headers=H,params={'q':f"SELECT Product2.ProductCode FROM OrderItem WHERE OrderId='{oid}'"}).json()['records']}
    for l in ls[1:]:
        c=l['Product2']['ProductCode']
        if c not in have: print(' child',c,str(add_child(oid,rootc,c))[:100])
    vals={}
    for l in ls:
        a=json.loads(l[N+'AttributeSelectedValues__c'] or '{}')
        a={x:y for x,y in a.items() if y is not None}
        if a: vals[l['Product2']['ProductCode']]=a
    r=set_attrs(oid,rootc,vals); print(' attrs',str(r.get('messages',''))[:200])
    s=act('SalesConfigTemplateSaveInvocable',cartId=oid,templateName='Profil '+label+' (commande)',category='Mobile',description='Order template for the '+label+' profile (portal orders)')
    print(' save',s['out'].get('formattedOutput','')[:200] if s.get('out') else s)
    REG[key]=s['out']['templateId']; save(); return REG[key]
if __name__=='__main__':
    for k,l in [('TECHNICIEN','Technicien'),('DIRECTEUR','Directeur'),('COMMERCIAL','Commercial'),('BUREAU','Bureau')]: build(k,l)
