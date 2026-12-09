import requests,json,uuid,time,sys
S='https://esm264.my.salesforce-scrt.com'; ORG='00DWs00000SvIZZ'; ES='Bouygues_Pro_Chat'
tok=requests.post(S+'/iamessage/api/v2/authorization/unauthenticated/access-token',json={'orgId':ORG,'esDeveloperName':ES,'capabilitiesVersion':'1','platform':'Web'},timeout=30).json()['accessToken']
H={'Authorization':'Bearer '+tok,'X-Org-Id':ORG,'Content-Type':'application/json'}
cid=str(uuid.uuid4())
requests.post(S+'/iamessage/api/v2/conversation',headers=H,json={'conversationId':cid,'esDeveloperName':ES,'routingAttributes':{}},timeout=30)
seen=set()
def drain(wait):
    end=time.time()+wait; got=False
    while time.time()<end:
        r=requests.get(S+f'/iamessage/api/v2/conversation/{cid}/entries',headers=H,timeout=30).json()
        for e in sorted(r.get('conversationEntries',[]),key=lambda x:x.get('clientTimestamp',0)):
            k=e.get('identifier') or e.get('entryId')
            if k in seen: continue
            seen.add(k)
            if e.get('sender',{}).get('role')=='EndUser': continue
            p=e.get('entryPayload'); p=json.loads(p) if isinstance(p,str) else p
            ab=(p or {}).get('abstractMessage',{}); sm=ab.get('staticContent',{}) or {}
            t=sm.get('text') or sm.get('formatType') or (p or {}).get('entryType')
            if e.get('entryType')=='Message': print('AGENT:',str(t)[:1500]); got=True
        if got: time.sleep(4); 
        time.sleep(3)
drain(20)
for m in sys.argv[1:]:
    print('\nUSER:',m)
    requests.post(S+f'/iamessage/api/v2/conversation/{cid}/message',headers=H,json={'message':{'id':str(uuid.uuid4()),'messageType':'StaticContentMessage','staticContent':{'formatType':'Text','text':m}},'esDeveloperName':ES,'isNewMessagingSession':False},timeout=30)
    drain(45)
