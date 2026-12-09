from ootb import *
from lib import REG
oid=REG['DEMO:EO_TEST']
print(json.dumps(act('B2BCmexCreateGroupInvocable',quoteId=oid,groupName='Technicien',memberType='Subscriber',expectedMembersCount=3,checkAsyncJobStatus=False))[:500])
print(json.dumps(act('B2BCmexGetMembersInvocable',quoteId=oid,checkAsyncJobStatus=False))[:300])
