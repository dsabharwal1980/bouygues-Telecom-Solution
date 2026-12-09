"""Per-site ESM rule tests (R-F1 relies-on Accès, R-F6 Cloud Connect -> VPN MPLS) on the 2-site test quote."""
from lib import *
import requests, time, datetime, re
qt = __import__('os').environ.get('QT') or REG['TEST:QUOTE']
AR = BASE.replace('/services/data/v60.0', '/services/apexrest/vlocity_cmt/v2/cpq')
TB = BASE + '/tooling'
_P = 'TEST:QMREG:' if __import__('os').environ.get('QT') else 'TEST:QM:'
PARIS, LYON = REG[_P + 'Site Paris'], REG[_P + 'Site Lyon']
RESULTS = []


def trace_on():
    uid = requests.get(BASE + '/chatter/users/me', headers=H).json()['id']
    dl = q("SELECT Id FROM DebugLevel WHERE DeveloperName='BYTP_Debug'", tooling=True)[0]['Id']
    requests.patch(TB + f'/sobjects/DebugLevel/{dl}', headers=H, json={'ApexCode': 'DEBUG', 'System': 'NONE'})
    now = datetime.datetime.utcnow()
    r = requests.post(TB + '/sobjects/TraceFlag', headers=H, json={'TracedEntityId': uid, 'DebugLevelId': dl, 'LogType': 'USER_DEBUG',
                      'StartDate': now.strftime('%Y-%m-%dT%H:%M:%S.000+0000'), 'ExpirationDate': (now + datetime.timedelta(minutes=20)).strftime('%Y-%m-%dT%H:%M:%S.000+0000')})
    if r.status_code < 300:
        log('TraceFlag', r.json()['id'], 'TEST:TRACE')


def clear():
    for r in q(f"SELECT Id FROM QuoteLineItem WHERE QuoteId='{qt}' AND {N}ParentItemId__c = null"):
        requests.delete(f'{AR}/carts/{qt}/items', headers=H, params={'id': r['Id']})


def add(code, member):
    before = {r['Id'] for r in q(f"SELECT Id FROM QuoteLineItem WHERE QuoteId='{qt}'")}
    requests.post(f'{AR}/carts/{qt}/items', headers=H, json={'items': [{'itemId': REG['PBE:' + code]}], 'price': False, 'validate': False})
    new = [r['Id'] for r in q(f"SELECT Id FROM QuoteLineItem WHERE QuoteId='{qt}'") if r['Id'] not in before]
    for i in new:
        update('QuoteLineItem', i, {N + 'QuoteMemberId__c': member})
    return new


def apex_result(action):
    code = ("Map<String,Object> o=(Map<String,Object>)new ESM_MRO_Service().call('" + action + "', new Map<String,Object>{'cartId'=>'" + qt +
            "','stage'=>'FinalSummary'}); update new Quote(Id='" + qt + "', Description=JSON.serialize(o).left(31000));")
    r = apex(code)
    if not r.get('success'):
        return {'error': r.get('compileProblem') or r.get('exceptionMessage')}
    o = json.loads(q1(f"SELECT Description FROM Quote WHERE Id='{qt}'")['Description'] or '{}')
    if not o.get('success'):
        return {'error': o.get('error')}
    return o.get('result')


def unlink():
    for r in q(f"SELECT Id FROM {N}QuoteLineItemRelationship__c WHERE {N}QuoteId__c='{qt}' AND {N}RelationshipType__c='ReliesOn'"):
        delete(N + 'QuoteLineItemRelationship__c', r['Id'])


def issues():
    unlink()
    res = apex_result('validate')
    if isinstance(res, dict) and res.get('error'):
        raise Exception(res['error'])
    return [(x.get('code'), x.get('dependent'), x.get('underlying'), x.get('severity')) for x in res]


def check(name, cond, detail):
    RESULTS.append((name, 'PASS' if cond else 'FAIL', str(detail)))
    print(('PASS' if cond else 'FAIL'), '|', name, '|', detail)


clear()
if __name__ == '__main__':
    # A: VPN MPLS on Paris, no Accès anywhere -> MRO-003 missing
    add('BYTP_FIX_VPN_MPLS', PARIS)
    iss = issues()
    check('R-F1a VPN MPLS sans accès sur le site -> bloqué', any(i[0] == 'MRO-003' and i[1] == 'VPN MPLS sur Fibre' for i in iss), iss)
    # B: add Accès on Paris -> MRO-001 (candidate found) -> autoLink -> no issue
    add('BYTP_FIX_ACCESS', PARIS)
    iss = issues()
    check('R-F1b Accès ajouté sur le même site -> détecté', any(i[0] == 'MRO-001' and i[1] == 'VPN MPLS sur Fibre' for i in iss), iss)
    n = apex_result('autoLink')
    iss = [(x.get('code'), x.get('dependent'), x.get('underlying'), x.get('severity')) for x in apex_result('validate')]
    check('R-F1c Lien automatique VPN MPLS -> Accès (Paris)', not any(i[1] == 'VPN MPLS sur Fibre' for i in iss), f'autoLink={n} remaining={iss}')
    # C: VPN MPLS on Lyon while the only Accès is on Paris -> blocked (per site)
    add('BYTP_FIX_VPN_MPLS', LYON)
    iss = issues()
    check('R-F1d VPN MPLS sur Lyon avec accès uniquement à Paris -> bloqué', any(i[0] == 'MRO-003' and i[1] == 'VPN MPLS sur Fibre' for i in iss), iss)
    clear()
    # D: Cloud Connect without any VPN MPLS -> blocked; with VPN MPLS on another site -> allowed (enterprise-wide)
    add('BYTP_FIX_CLOUD_CONNECT', LYON)
    iss = issues()
    check('R-F6a Cloud Connect sans VPN MPLS -> bloqué', any(i[0] == 'MRO-003' and i[1] == 'Cloud Connect' for i in iss), iss)
    add('BYTP_FIX_VPN_MPLS', PARIS)
    add('BYTP_FIX_ACCESS', PARIS)
    unlink(); apex_result('autoLink')
    iss = [(x.get('code'), x.get('dependent'), x.get('underlying'), x.get('severity')) for x in apex_result('validate')]
    check('R-F6b Cloud Connect (Lyon) avec VPN MPLS sur Paris -> autorisé', not any(i[1] == 'Cloud Connect' for i in iss), iss)
    clear()
    json.dump(RESULTS, open('test_results_site.json', 'w'), ensure_ascii=False, indent=1)
    print(sum(r[1] == 'PASS' for r in RESULTS), '/', len(RESULTS), 'passed')
