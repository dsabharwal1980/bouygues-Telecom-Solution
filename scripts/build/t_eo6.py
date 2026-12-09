import json,requests,time,datetime
from lib import REG, save
from ootb import act
o=json.load(open('org.json'))['result'];B=o['instanceUrl'];H={'Authorization':'Bearer '+o['accessToken'],'Content-Type':'application/json'}
acc=REG['DEMO:ACC']
def ip(name,body):
    r=requests.post(B+'/services/apexrest/vlocity_cmt/v1/integrationprocedure/'+name,headers=H,json=body); return r.json()
Q=lambda s: requests.get(B+'/services/data/v66.0/query',headers=H,params={'q':s}).json().get('records')
r=ip('ESM_SelfServiceCreateOrder',{'AccountId':acc,'orderName':'Groupe Horizon – Commande portail test 2','priceList':'a47Ws000000ukbFIAQ','startDate':str(datetime.date.today()),'isBulk':False}); print('order',json.dumps(r)[:400])

oid=r.get('OrderId') or r.get('Id')
REG['DEMO:EO_TEST2']=oid; save(); print('oid',oid)
a=act('SalesConfigTemplateApplyInvocable',cartId=oid,templateId=REG['DEMO:OSCT:TECHNICIEN']); print('apply',a['out'].get('success'))
mem=[{'FirstName':'Karim','LastName':'Benali','MSISDN':'33612345001','Title':'Technicien réseau','Email':'karim.benali@groupe-horizon.fr','MemberType':'Subscriber'},
     {'FirstName':'Julie','LastName':'Martin','MSISDN':'33612345002','Title':'Technicienne réseau','Email':'julie.martin@groupe-horizon.fr','MemberType':'Subscriber'},
     {'FirstName':'Thomas','LastName':'Leroy','MSISDN':'33612345003','Title':'Technicien réseau','Email':'thomas.leroy@groupe-horizon.fr','MemberType':'Subscriber'}]
u=ip('ESM_UploadMembers',{'objectType':'Order','entityId':oid,'members':mem}); print('upload',json.dumps(u)[:500])
print(Q(f"SELECT Id, Name, vlocity_cmt__FirstName__c, vlocity_cmt__MSISDN__c, vlocity_cmt__MemberType__c FROM vlocity_cmt__OrderMember__c WHERE vlocity_cmt__OrderId__c='{oid}'"))
