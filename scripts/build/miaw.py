import requests,json,uuid,time,sys
S='https://esm264.my.salesforce-scrt.com'; ORG='00DWs00000SvIZZ'; ES='Bouygues_Pro_Chat'
t=requests.post(S+'/iamessage/api/v2/authorization/unauthenticated/access-token',json={'orgId':ORG,'esDeveloperName':ES,'capabilitiesVersion':'1','platform':'Web'},timeout=30)
print('token',t.status_code,t.text[:200]); tok=t.json()['accessToken']
H={'Authorization':'Bearer '+tok,'X-Org-Id':ORG,'Content-Type':'application/json'}
cid=str(uuid.uuid4())
c=requests.post(S+'/iamessage/api/v2/conversation',headers=H,json={'conversationId':cid,'esDeveloperName':ES,'routingAttributes':{}},timeout=30); print('conv',c.status_code,c.text[:300])
json.dump({'tok':tok,'cid':cid},open('/tmp/miaw.json','w'))
