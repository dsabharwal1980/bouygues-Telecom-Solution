import json,requests
from lib import REG, save
o=json.load(open('org.json'))['result'];B=o['instanceUrl'];H={'Authorization':'Bearer '+o['accessToken'],'Content-Type':'application/json'}
def ip(name,body): return requests.post(B+'/services/apexrest/vlocity_cmt/v1/integrationprocedure/'+name,headers=H,json=body).json()
Q=lambda s: requests.get(B+'/services/data/v66.0/query',headers=H,params={'q':s}).json().get('records')
oid=REG['DEMO:EO_TEST2']; N='vlocity_cmt__'
ppl=[('Karim','Benali','33612345001','Technicien réseau'),('Julie','Martin','33612345002','Technicienne réseau'),('Thomas','Leroy','33612345003','Technicien réseau')]
mem=[{'Name':f+' '+l,N+'FirstName__c':f,N+'LastName__c':l,N+'MSISDN__c':m,N+'Title__c':t,N+'Email__c':f.lower()+'.'+l.lower()+'@groupe-horizon.fr',N+'MemberType__c':'Subscriber'} for f,l,m,t in ppl]
u=ip('ESM_UploadMembers',{'objectType':'Order','entityId':oid,'members':mem}); print('upload',json.dumps(u)[:400])
ms=Q(f"SELECT Id, Name FROM vlocity_cmt__OrderMember__c WHERE vlocity_cmt__OrderId__c='{oid}'"); print([m['Name'] for m in ms])
