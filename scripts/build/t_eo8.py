import json,requests,time
from lib import REG, save
o=json.load(open('org.json'))['result'];B=o['instanceUrl'];H={'Authorization':'Bearer '+o['accessToken'],'Content-Type':'application/json; charset=UTF-8'}
def ip(name,body): return requests.post(B+'/services/apexrest/vlocity_cmt/v1/integrationprocedure/'+name,headers=H,data=json.dumps(body,ensure_ascii=False).encode('utf-8')).json()
Q=lambda s: requests.get(B+'/services/data/v66.0/query',headers=H,params={'q':s}).json().get('records')
oid=REG['DEMO:EO_TEST2']
for m in Q(f"SELECT Id, vlocity_cmt__FirstName__c FROM vlocity_cmt__OrderMember__c WHERE vlocity_cmt__OrderId__c='{oid}'"):
    requests.patch(B+'/services/data/v66.0/sobjects/vlocity_cmt__OrderMember__c/'+m['Id'],headers=H,data=json.dumps({'vlocity_cmt__Title__c':'Technicienne réseau' if m['vlocity_cmt__FirstName__c']=='Julie' else 'Technicien réseau'},ensure_ascii=False).encode('utf-8'))
g=ip('ESM_CreateOrderGroupAssignMembers',{'GroupName':'Technicien','SalesEntityId':oid,'ExpectedMemberCount':3,'MemberType':'Subscriber'}); print('group',json.dumps(g)[:400])
gid=Q(f"SELECT Id FROM vlocity_cmt__OrderGroup__c WHERE vlocity_cmt__OrderId__c='{oid}' AND Name='Technicien'")[0]['Id']; print(gid)
for it in Q(f"SELECT Id FROM OrderItem WHERE OrderId='{oid}'"):
    requests.patch(B+'/services/data/v66.0/sobjects/OrderItem/'+it['Id'],headers=H,json={'vlocity_cmt__OrderGroupId__c':gid})
ms=[{'Id':m['Id']} for m in Q(f"SELECT Id FROM vlocity_cmt__OrderMember__c WHERE vlocity_cmt__OrderId__c='{oid}'")]
a=ip('ESM_CreateOrderGroupAssignMembers',{'GroupId':gid,'GroupName':'Technicien','SalesEntityId':oid,'ExpectedMemberCount':3,'MemberType':'Subscriber','Members':ms}); print('assign',json.dumps(a)[:600])
time.sleep(5)
for l in Q(f"SELECT Product2.ProductCode, Quantity, vlocity_cmt__OrderGroupId__c, vlocity_cmt__OrderMemberId__r.Name, vlocity_cmt__ParentItemId__c, vlocity_cmt__EffectiveRecurringTotal__c FROM OrderItem WHERE OrderId='{oid}' ORDER BY vlocity_cmt__LineNumber__c"):
    if not l['vlocity_cmt__ParentItemId__c'] or 'HS' in l['Product2']['ProductCode']: print(l['Product2']['ProductCode'],l['Quantity'],(l.get('vlocity_cmt__OrderMemberId__r') or {}).get('Name'),l['vlocity_cmt__EffectiveRecurringTotal__c'])
print(Q(f"SELECT Name, vlocity_cmt__MemberCount__c, vlocity_cmt__ExpectedMemberCount__c, vlocity_cmt__GroupCartId__c FROM vlocity_cmt__OrderGroup__c WHERE Id='{gid}'"))
