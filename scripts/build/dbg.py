from lib import *
import requests, re, sys
kws=sys.argv[1:] or ['No calculation matrix','BYTPQuantityBasedDiscounts__','REC_MNTH_STD_PRC_ADJ_PCT','PricingPlanHelperException','calcProcResult','EXCEPTION_THROWN']
logs=q("SELECT Id, Operation, StartTime FROM ApexLog ORDER BY StartTime DESC LIMIT 12", tooling=True)
for l in logs:
    body=requests.get(BASE+f"/tooling/sobjects/ApexLog/{l['Id']}/Body",headers=H).text
    if 'BYTPQuantity' not in body: continue
    print('=== log', l['StartTime'], l['Operation'][:50], len(body))
    for kw in kws:
        ms=list(re.finditer(re.escape(kw),body))
        print(f'  [{kw}] x{len(ms)}')
        for m in ms[:2]: print('     ', body[max(0,m.start()-200):m.end()+250].replace('\n',' ')[:450])
    break
