from ootb import *
from lib import REG
Q=lambda s: requests.get(BASE+'/query',headers=H,params={'q':s}).json().get('records')
s=Q(f"SELECT Id FROM Order WHERE vlocity_cmt__ParentOrderId__c='{REG['DEMO:MO_TEST2']}' ORDER BY OrderNumber LIMIT 1")[0]
for v in (True,False): print(v, json.dumps(act('CpqCartSubmitDraftOrderInvocable',cartId=s['Id'],validate=v))[:300])
