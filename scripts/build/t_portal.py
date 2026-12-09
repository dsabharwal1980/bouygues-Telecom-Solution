import json,requests,time
o=json.load(open('org.json'))['result'];B=o['instanceUrl']+'/services/data/v66.0';H={'Authorization':'Bearer '+o['accessToken'],'Content-Type':'application/json'}
def a(name,**inp):
    r=requests.post(B+'/actions/custom/apex/'+name,headers=H,json={'inputs':[inp]}).json(); x=r[0] if isinstance(r,list) else r
    return x.get('outputValues') if x.get('isSuccess') else x
p=a('BYTP_PA_Profiles'); print(p['result'][:900])
r=a('BYTP_PA_OrderLines',profileName='Commercial',subscribers='Nadia Haddad; Lucas Moreau'); print(r['result'], r.get('enterpriseOrderId'))
Q=lambda s: (lambda j: j.get('records') if isinstance(j,dict) else print(j) or [])(requests.get(B+'/query',headers=H,params={'q':s}).json())
eo=r.get('enterpriseOrderId')
for t in range(10):
    time.sleep(30)
    m=Q(f"SELECT Id FROM Order WHERE vlocity_cmt__EnterpriseOrderId__c='{eo}'")
    subs=Q(f"SELECT OrderNumber, Status FROM Order WHERE vlocity_cmt__ParentOrderId__r.vlocity_cmt__EnterpriseOrderId__c='{eo}'") if m else []
    print(t, len(m), [(s['OrderNumber'],s['Status']) for s in subs])
    if subs and all(s['Status']=='Activated' for s in subs): break
print(a('BYTP_PA_Orders')['result'][:500])
print(a('BYTP_PA_Lines',profileName='Technicien')['result'][:500])
