from ootb import *
from lib import REG
import time
Q=lambda s: requests.get(BASE+'/query',headers=H,params={'q':s}).json().get('records')
mid=REG['DEMO:MO_TEST2']
s=Q(f"SELECT Id, OrderNumber FROM Order WHERE vlocity_cmt__ParentOrderId__c='{mid}' ORDER BY OrderNumber LIMIT 1")[0]
r=act('CpqCartSubmitDraftOrderInvocable',cartId=s['Id']); print(json.dumps(r)[:700])
time.sleep(20)
print(Q(f"SELECT OrderNumber, Status, vlocity_cmt__OrderStatus__c FROM Order WHERE Id='{s['Id']}'"))
print(Q("SELECT Name, Status, vlocity_cmt__ServiceAccountId__r.Name FROM Asset WHERE AccountId='%s' AND CreatedDate = TODAY"%REG['DEMO:ACC']))
