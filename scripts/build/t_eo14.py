import json,requests,time
from lib import REG
o=json.load(open('org.json'))['result'];B=o['instanceUrl'];H={'Authorization':'Bearer '+o['accessToken'],'Content-Type':'application/json'}
D=B+'/services/data/v66.0'
def ip(name,body): return requests.post(B+'/services/apexrest/vlocity_cmt/v1/integrationprocedure/'+name,headers=H,json=body).json()
Q=lambda s: requests.get(D+'/query',headers=H,params={'q':s}).json().get('records')
subs=Q(f"SELECT Id, OrderNumber FROM Order WHERE vlocity_cmt__ParentOrderId__c='{REG['DEMO:MO_TEST2']}' ORDER BY OrderNumber")
for s in subs: print(s['OrderNumber'], json.dumps(ip('b2bExpress_SubmitSubOrder',{'ContextId':s['Id']}))[:500])
time.sleep(30)
print([(x['OrderNumber'],x['Status'],x['vlocity_cmt__OrderStatus__c']) for x in Q(f"SELECT OrderNumber, Status, vlocity_cmt__OrderStatus__c FROM Order WHERE vlocity_cmt__ParentOrderId__c='{REG['DEMO:MO_TEST2']}'")])
print([(a['Name'],a['Status'],(a['vlocity_cmt__ServiceAccountId__r'] or {}).get('Name')) for a in Q("SELECT Name, Status, vlocity_cmt__ServiceAccountId__r.Name FROM Asset WHERE AccountId='%s' AND CreatedDate = TODAY"%REG['DEMO:ACC'])])
