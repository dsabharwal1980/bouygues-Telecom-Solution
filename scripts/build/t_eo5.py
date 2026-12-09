from ootb import *
from lib import REG, save, q1, N, create
oid=REG['DEMO:EO_TEST']; acc=REG['DEMO:ACC']
Q=lambda s: requests.get(BASE+'/query',headers=H,params={'q':s}).json().get('records')
if not Q(f"SELECT Id FROM OrderItem WHERE OrderId='{oid}' LIMIT 1"):
    r=act('SalesConfigTemplateApplyInvocable',cartId=oid,templateId=REG['DEMO:OSCT:TECHNICIEN']); print('apply',r['out'].get('success'),r['out'].get('messages'))
g=Q(f"SELECT Id FROM vlocity_cmt__OrderGroup__c WHERE vlocity_cmt__OrderId__c='{oid}' AND Name='Technicien'")
gid=g[0]['Id'] if g else create('vlocity_cmt__OrderGroup__c',{'Name':'Technicien','vlocity_cmt__OrderId__c':oid,'vlocity_cmt__MemberType__c':'Subscriber','vlocity_cmt__ExpectedMemberCount__c':3})
print('group',gid)
subs=[('Karim','Benali','33612345001'),('Julie','Martin','33612345002'),('Thomas','Leroy','33612345003')]
have={m['Name'] for m in Q(f"SELECT Name FROM vlocity_cmt__OrderMember__c WHERE vlocity_cmt__OrderId__c='{oid}'")}
for f,l,ms in subs:
    if f+' '+l in have: continue
    print(create('vlocity_cmt__OrderMember__c',{'Name':f+' '+l,'vlocity_cmt__OrderId__c':oid,'vlocity_cmt__OrderGroupId__c':gid,'vlocity_cmt__MemberType__c':'Subscriber','vlocity_cmt__FirstName__c':f,'vlocity_cmt__LastName__c':l,'vlocity_cmt__MSISDN__c':ms,'vlocity_cmt__Title__c':'Technicien réseau','vlocity_cmt__Email__c':f.lower()+'.'+l.lower()+'@groupe-horizon.fr'}))
root=Q(f"SELECT Id FROM OrderItem WHERE OrderId='{oid}' AND vlocity_cmt__ParentItemId__c=null")
for it in Q(f"SELECT Id, vlocity_cmt__ParentItemId__c FROM OrderItem WHERE OrderId='{oid}'"):
    body={'vlocity_cmt__OrderGroupId__c':gid}
    if not it['vlocity_cmt__ParentItemId__c']: body['Quantity']=3
    print(requests.patch(BASE+'/sobjects/OrderItem/'+it['Id'],headers=H,json=body).status_code,end=' ')
