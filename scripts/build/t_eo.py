from ootb import *
from lib import REG, save
acc=REG['DEMO:ACC']
r=act('CpqCartCreateCartInvocable',AccountId=acc,Name='Groupe Horizon – Commande portail (test)',objectType='Order',recordTypeName='EnterpriseOrder',priceListName='B2B Pricelist'); print(r)
oid=r['out']['Id']; REG['DEMO:EO_TEST']=oid; save()
r=act('SalesConfigTemplateApplyInvocable',cartId=oid,templateId=REG['DEMO:SCT:TECHNICIEN'],pricing=True); print(json.dumps(r)[:800])
q=lambda s: requests.get(BASE+'/query',headers=H,params={'q':s}).json().get('records')
print(q(f"SELECT RecordType.DeveloperName, Status, Pricebook2Id, vlocity_cmt__PriceListId__r.Name FROM Order WHERE Id='{oid}'"))
for l in q(f"SELECT Product2.ProductCode, Quantity, vlocity_cmt__ParentItemId__c, vlocity_cmt__RecurringCharge__c FROM OrderItem WHERE OrderId='{oid}'"): print(l['Product2']['ProductCode'],l['Quantity'],bool(l['vlocity_cmt__ParentItemId__c']),l['vlocity_cmt__RecurringCharge__c'])
