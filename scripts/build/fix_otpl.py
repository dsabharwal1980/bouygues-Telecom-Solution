from lib import *
import requests
Q=lambda s: requests.get(BASE+'/query',headers=H,params={'q':s}).json().get('records',[])
F='Product2.ProductCode, vlocity_cmt__LineNumber__c, vlocity_cmt__ParentItemId__c, vlocity_cmt__RootItemId__c, vlocity_cmt__AssetReferenceId__c, vlocity_cmt__ProductHierarchyPath__c, vlocity_cmt__ProductHierarchyGroupKeyPath__c'
for k in ['TECHNICIEN','DIRECTEUR','COMMERCIAL']:
    t=Q(f"SELECT vlocity_cmt__TemplateOrderId__c FROM vlocity_cmt__SalesConfigTemplate__c WHERE Id='{REG['DEMO:OSCT:'+k]}'")[0]['vlocity_cmt__TemplateOrderId__c']
    ql=Q(f"SELECT Id, {F} FROM QuoteLineItem WHERE QuoteId='{REG['DEMO:SRC:'+k]}'")
    qref={l['vlocity_cmt__AssetReferenceId__c']:l for l in ql}
    ol=Q(f"SELECT Id, {F} FROM OrderItem WHERE OrderId='{t}'")
    oby={l['Product2']['ProductCode']:l for l in ol}
    for l in ol:
        if l['vlocity_cmt__ParentItemId__c']: continue
        code=l['Product2']['ProductCode']
        q=next((x for x in ql if x['Product2']['ProductCode']==code),None)
        if not q or not q['vlocity_cmt__ParentItemId__c']: continue
        pcode=qref[q['vlocity_cmt__ParentItemId__c']]['Product2']['ProductCode']; rcode=qref[q['vlocity_cmt__RootItemId__c']]['Product2']['ProductCode']
        body={'vlocity_cmt__ParentItemId__c':oby[pcode]['vlocity_cmt__AssetReferenceId__c'],'vlocity_cmt__RootItemId__c':oby[rcode]['vlocity_cmt__AssetReferenceId__c'],
              'vlocity_cmt__LineNumber__c':q['vlocity_cmt__LineNumber__c'],'vlocity_cmt__ProductHierarchyPath__c':q['vlocity_cmt__ProductHierarchyPath__c'],'vlocity_cmt__ProductHierarchyGroupKeyPath__c':q['vlocity_cmt__ProductHierarchyGroupKeyPath__c']}
        r=requests.patch(BASE+'/sobjects/OrderItem/'+l['Id'],headers=H,json=body)
        print(k,code,'->',pcode,q['vlocity_cmt__LineNumber__c'],r.status_code,r.text[:200])
