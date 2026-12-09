import json,requests,time
from lib import REG
o=json.load(open('org.json'))['result'];B=o['instanceUrl'];H={'Authorization':'Bearer '+o['accessToken'],'Content-Type':'application/json'}
D=B+'/services/data/v66.0'
def ip(name,body): return requests.post(B+'/services/apexrest/vlocity_cmt/v1/integrationprocedure/'+name,headers=H,json=body).json()
Q=lambda s: requests.get(D+'/query',headers=H,params={'q':s}).json().get('records')
def delorders(ids):
    for i in range(0,len(ids),200):
        print('del',requests.delete(D+'/composite/sobjects',headers=H,params={'ids':','.join(ids[i:i+200]),'allOrNone':'false'}).status_code)
oid=REG['DEMO:EO_TEST2']; acc=REG['DEMO:ACC']
for m in Q(f"SELECT Id FROM Order WHERE vlocity_cmt__EnterpriseOrderId__c='{oid}' AND RecordType.DeveloperName='MasterOrder'"):
    delorders([s['Id'] for s in Q(f"SELECT Id FROM Order WHERE vlocity_cmt__ParentOrderId__c='{m['Id']}'")]+[m['Id']])
root=Q(f"SELECT Id FROM OrderItem WHERE OrderId='{oid}' AND vlocity_cmt__ParentItemId__c=null")[0]['Id']
requests.patch(D+'/sobjects/OrderItem/'+root,headers=H,json={'Quantity':1})
requests.get(B+f'/services/apexrest/vlocity_cmt/v2/cpq/carts/{oid}/price',headers=H,params={'price':'true'})
r=ip('ESM_CreateSalesOrder',{'Source':{'Id':oid,'ObjectType':'Order','AccountId':acc}}); print(r)
time.sleep(40)
for s in Q(f"SELECT Id, OrderNumber, Status, (SELECT Product2.ProductCode, Quantity, vlocity_cmt__ServiceAccountId__r.Name, vlocity_cmt__EffectiveRecurringTotal__c FROM OrderItems) FROM Order WHERE vlocity_cmt__ParentOrderId__c='{r['MasterOrderId']}'"):
    print(s['Id'],s['OrderNumber'],[(x['Product2']['ProductCode'],x['Quantity'],(x.get('vlocity_cmt__ServiceAccountId__r') or {}).get('Name'),x['vlocity_cmt__EffectiveRecurringTotal__c']) for x in s['OrderItems']['records'] if x['Product2']['ProductCode'].startswith('BYTP')])
