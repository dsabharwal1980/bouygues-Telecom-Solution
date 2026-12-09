from lib import *
fields = [f['name'] for f in describe(N + 'DecompositionRelationship__c')['fields'] if f['createable']]
src_plan = q(f"SELECT {', '.join(fields)} FROM {N}DecompositionRelationship__c WHERE {N}SourceProductId__c='01tWs00000GTW66IAH'")
src_addon = q(f"SELECT {', '.join(fields)} FROM {N}DecompositionRelationship__c WHERE Name LIKE 'B2B 2 GB 30 Days to Add On%'")
print('templates', len(src_plan), len(src_addon), [r['Name'] for r in src_plan + src_addon])
plans = [f'BYTP_MOB_PLAN_{k}' for k in ['5GO', '50GO', '100GO', 'ILLIMITE', 'MONDE']] + [f'BYTP_MOB_SE_{k}' for k in ['5GO', '120GO', '200GO']]
opts = ['BYTP_OPT_5G', 'BYTP_OPT_ANTISPAM', 'BYTP_OPT_2NDSIM15GO']
for codes, tpls in [(plans, src_plan), (opts, src_addon)]:
    for c in codes:
        for t in tpls:
            dest = t['Name'].split(' to ')[-1]
            key = f'DECOMP:{c}:{t[N + "DestinationProductId__c"]}'
            if key in REG: continue
            r = dict(t); r[N + 'SourceProductId__c'] = pid(c); r[N + 'GlobalKey__c'] = gk()
            r['Name'] = f'{c} to {dest}'[:80]
            r = {k: v for k, v in r.items() if v is not None}
            REG[key] = create(N + 'DecompositionRelationship__c', r, key); save()
print('B8 done')
