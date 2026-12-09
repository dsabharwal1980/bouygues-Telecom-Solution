from lib import *
import requests, datetime, time, re
TB=BASE+'/tooling'
uid=requests.get(BASE+'/chatter/users/me',headers=H).json()['id']
dl=q("SELECT Id FROM DebugLevel WHERE DeveloperName='BYTP_Debug'", tooling=True)[0]['Id']
requests.patch(TB+f'/sobjects/DebugLevel/{dl}',headers=H,json={'ApexCode':'FINEST','System':'NONE'})
now=datetime.datetime.utcnow()
for tf in q(f"SELECT Id FROM TraceFlag WHERE TracedEntityId='{uid}'", tooling=True): requests.delete(TB+f"/sobjects/TraceFlag/{tf['Id']}",headers=H)
r=requests.post(TB+'/sobjects/TraceFlag',headers=H,json={'TracedEntityId':uid,'DebugLevelId':dl,'LogType':'USER_DEBUG','StartDate':now.strftime('%Y-%m-%dT%H:%M:%S.000+0000'),'ExpirationDate':(now+datetime.timedelta(minutes=15)).strftime('%Y-%m-%dT%H:%M:%S.000+0000')})
print('trace', r.status_code)
from t_vol import add_qty, clear, line
clear()
t0=datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
l=add_qty(REG['PBE:BYTP_MOB_PLAN_100GO'],'BYTP_MOB_PLAN_100GO',3); print('x3 total', l[N+'RecurringTotal__c'])
time.sleep(4)
for lg in q(f"SELECT Id, Operation, LogLength FROM ApexLog WHERE StartTime >= {t0} AND Operation LIKE '%/price%' ORDER BY StartTime DESC LIMIT 1", tooling=True):
    body=requests.get(TB+f"/sobjects/ApexLog/{lg['Id']}/Body",headers=H).text
    open('price_log.txt','w').write(body); print('log', lg['LogLength'])
    for kw in ['rangeFieldsInput|','BYTPQuantityBasedDiscounts','No calculation matrix','productCodeSet|','rangeFieldMapping|','EXCEPTION_THROWN']:
        ms=[m for m in re.finditer(re.escape(kw),body)]
        print(f'[{kw}] x{len(ms)}')
        for m in ms[:3]: print('   ', body[m.start():m.end()+220].replace('\n',' ')[:260])
clear()
