import json,requests,time
from lib import REG
o=json.load(open('org.json'))['result'];B=o['instanceUrl'];H={'Authorization':'Bearer '+o['accessToken'],'Content-Type':'application/json'}
def ip(name,body): return requests.post(B+'/services/apexrest/vlocity_cmt/v1/integrationprocedure/'+name,headers=H,json=body).json()
Q=lambda s: requests.get(B+'/services/data/v66.0/query',headers=H,params={'q':s}).json().get('records')
oid=REG['DEMO:EO_TEST2']; acc=REG['DEMO:ACC']
root=Q(f"SELECT Id FROM OrderItem WHERE OrderId='{oid}' AND vlocity_cmt__ParentItemId__c=null")[0]['Id']
print(requests.patch(B+'/services/data/v66.0/sobjects/OrderItem/'+root,headers=H,json={'Quantity':3}).status_code)
print(requests.get(B+f'/services/apexrest/vlocity_cmt/v2/cpq/carts/{oid}/price',headers=H,params={'price':'true'}).status_code)
print(Q(f"SELECT vlocity_cmt__EffectiveRecurringTotal__c FROM Order WHERE Id='{oid}'"))
r=ip('ESM_CreateSalesOrder',{'Source':{'Id':oid,'ObjectType':'Order','AccountId':acc}}); print(r)
time.sleep(40)
for s in Q(f"SELECT OrderNumber, Status, (SELECT Product2.ProductCode, Quantity, vlocity_cmt__OrderMemberId__r.Name, vlocity_cmt__ServiceAccountId__r.Name, vlocity_cmt__EffectiveRecurringTotal__c FROM OrderItems) FROM Order WHERE vlocity_cmt__ParentOrderId__c='{r['MasterOrderId']}'"):
    print(s['OrderNumber'],s['Status'],[(x['Product2']['ProductCode'],x['Quantity'],(x.get('vlocity_cmt__ServiceAccountId__r') or {}).get('Name'),x['vlocity_cmt__EffectiveRecurringTotal__c']) for x in s['OrderItems']['records'] if x['Product2']['ProductCode'].startswith('BYTP')])
