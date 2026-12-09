import json,requests,time
from lib import REG, save
o=json.load(open('org.json'))['result'];B=o['instanceUrl'];H={'Authorization':'Bearer '+o['accessToken'],'Content-Type':'application/json'}
D=B+'/services/data/v66.0'
def ip(name,body): return requests.post(B+'/services/apexrest/vlocity_cmt/v1/integrationprocedure/'+name,headers=H,json=body).json()
Q=lambda s: requests.get(D+'/query',headers=H,params={'q':s}).json().get('records')
mid='801Ws00006CjTzxIAF'; REG['DEMO:MO_TEST2']=mid; save()
print(ip('b2bExpress_SubmitSubOrders',{'cartId':mid}))
for t in range(8):
    time.sleep(30)
    s=Q(f"SELECT OrderNumber, Status, vlocity_cmt__OrderStatus__c, vlocity_cmt__FulfilmentStatus__c FROM Order WHERE vlocity_cmt__ParentOrderId__c='{mid}'")
    print([(x['OrderNumber'],x['Status'],x['vlocity_cmt__OrderStatus__c'],x['vlocity_cmt__FulfilmentStatus__c']) for x in s])
    a=Q("SELECT Name, Product2.ProductCode, vlocity_cmt__ServiceAccountId__r.Name, Status FROM Asset WHERE AccountId='%s' AND CreatedDate = TODAY AND Product2.ProductCode LIKE 'BYTP_MOB_BNDL%%'"%REG['DEMO:ACC'])
    print(len(a),[(x['vlocity_cmt__ServiceAccountId__r'] or {}).get('Name') for x in a])
    if len(a)>=3: break
