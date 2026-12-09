from ootb import *
from lib import REG, save, q1, N
oid=REG['DEMO:EO_TEST']
subs=[{'Name':'Karim Benali','vlocity_cmt__FirstName__c':'Karim','vlocity_cmt__LastName__c':'Benali','vlocity_cmt__Title__c':'Technicien réseau','vlocity_cmt__Email__c':'karim.benali@groupe-horizon.fr','vlocity_cmt__MemberType__c':'Subscriber'},
      {'Name':'Julie Martin','vlocity_cmt__FirstName__c':'Julie','vlocity_cmt__LastName__c':'Martin','vlocity_cmt__Title__c':'Technicienne réseau','vlocity_cmt__Email__c':'julie.martin@groupe-horizon.fr','vlocity_cmt__MemberType__c':'Subscriber'},
      {'Name':'Thomas Leroy','vlocity_cmt__FirstName__c':'Thomas','vlocity_cmt__LastName__c':'Leroy','vlocity_cmt__Title__c':'Technicien réseau','vlocity_cmt__Email__c':'thomas.leroy@groupe-horizon.fr','vlocity_cmt__MemberType__c':'Subscriber'}]
r=act('B2BCmexCreateQuoteMembersInvocable',quoteId=oid,members=json.dumps(subs),checkAsyncJobStatus=False); print('members',json.dumps(r)[:700])
