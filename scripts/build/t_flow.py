import json,requests,sys
o=json.load(open('org.json'))['result']; B=o['instanceUrl']+'/services/data/v62.0'; H={'Authorization':'Bearer '+o['accessToken'],'Content-Type':'application/json'}
reg=json.load(open('reg.json'))
def a(name,**inp):
    r=requests.post(B+'/actions/custom/apex/'+name,headers=H,json={'inputs':[inp]}).json()
    x=r[0] if isinstance(r,list) else r
    return x.get('outputValues') if x.get('isSuccess') else x
q=a('BYTP_StartProfileQuote',opportunityId=reg['DEMO:OPP'],quoteName='Groupe Horizon – Test flux agent 2'); print(q)
qid=q['quoteId']; reg['DEMO:AGENT_TEST_Q']=qid; json.dump(reg,open('reg.json','w'),indent=1)
for t,p,n in [('Directeur','Directeur',100),('Commercial','Commercial',1000),('Technicien','Technicien',300),('Bureau','Bureau',200)]:
    print(a('BYTP_PlaceProfileTemplate',quoteId=qid,templateName='Profil '+t,profileName=p,slots=n))
for s in ['Paris La Défense','Lyon','Marseille']: print(a('BYTP_PlaceProfileTemplate',quoteId=qid,templateName='Profil Site Pro',siteName=s))
print(a('BYTP_LinkSiteAccess',quoteId=qid))
print(a('BYTP_CartPricing',cartId=qid))
print(a('BYTP_CheckQuote',quoteId=qid))
print(a('BYTP_DealKpis',quoteId=qid))
