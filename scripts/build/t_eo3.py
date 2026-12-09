from ootb import *
from lib import REG
oid=REG['DEMO:EO_TEST']
tries=[
 [{'vlocity_cmt__FirstName__c':'Karim','vlocity_cmt__LastName__c':'Benali','vlocity_cmt__MemberType__c':'Subscriber'}],
 [{'FirstName__c':'Karim','LastName__c':'Benali','MemberType__c':'Subscriber'}],
 [{'Name':'Karim Benali','vlocity_cmt__FirstName__c':'Karim','vlocity_cmt__LastName__c':'Benali','vlocity_cmt__MemberType__c':'Subscriber','vlocity_cmt__OrderId__c':oid}],
]
for t in tries:
    r=act('B2BCmexCreateQuoteMembersInvocable',quoteId=oid,members=json.dumps(t),checkAsyncJobStatus=False,checkDuplicate=False)
    print(json.dumps(r)[:400])
    if r.get('out',{}).get('isSuccess'): break
