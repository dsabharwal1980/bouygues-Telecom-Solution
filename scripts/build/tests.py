"""Phase E2 – cart test suite on the test Enterprise Quote."""
from lib import *
import requests, time
qt = __import__('os').environ.get('QT') or REG['TEST:QUOTE']
AR = BASE.replace('/services/data/v60.0', '/services/apexrest/vlocity_cmt/v2/cpq')
RESULTS = []


def clear():
    for r in q(f"SELECT Id FROM QuoteLineItem WHERE QuoteId='{qt}' AND {N}ParentItemId__c = null"):
        requests.delete(f'{AR}/carts/{qt}/items', headers=H, params={'id': r['Id']})
    for r in q(f"SELECT Id FROM {N}QuoteAppliedPromotion__c WHERE {N}QuoteId__c='{qt}'"):
        delete(N + 'QuoteAppliedPromotion__c', r['Id'])


def add(code, qty=1):
    r = requests.post(f'{AR}/carts/{qt}/items', headers=H, json={'items': [{'itemId': REG['PBE:' + code], 'quantity': qty}], 'price': True, 'validate': True})
    return r.json()


def reprice():
    requests.get(f'{AR}/carts/{qt}/price', headers=H, params={'price': 'true'})


def line(code):
    return q1(f"SELECT Id, Quantity, {N}RecurringCharge__c, {N}RecurringTotal__c, {N}EffectiveRecurringTotal__c, {N}OneTimeCharge__c, {N}OneTimeTotal__c, "
              f"{N}EffectiveOneTimeTotal__c, {N}AttributeSelectedValues__c, {N}RecurringDiscountPrice__c FROM QuoteLineItem WHERE QuoteId='{qt}' "
              f"AND Product2.ProductCode='{code}' ORDER BY CreatedDate DESC LIMIT 1")


def _walk(rec, code, acode, value):
    if rec.get('ProductCode') == code and rec.get('attributeCategories'):
        for c in rec['attributeCategories']['records']:
            for p in c['productAttributes']['records']:
                if p['code'] == acode:
                    p['userValues'] = value
                    return True
    for k in ('lineItems', 'childProducts', 'productGroups'):
        for ch in (rec.get(k) or {}).get('records', []):
            if _walk(ch, code, acode, value):
                return True
    return False


def set_attr(code, acode, value, root=None):
    lid = line(root or code)['Id']
    j = requests.get(f'{AR}/carts/{qt}/items', headers=H, params={'id': lid}).json()
    rec = j['records'][0]
    _walk(rec, code, acode, value)
    return requests.put(f'{AR}/carts/{qt}/items', headers=H, json={'items': {'records': [rec]}, 'price': True, 'validate': True}).json()


def check(test, expected, actual):
    ok = (abs(float(actual or 0) - float(expected)) < 0.005) if isinstance(expected, (int, float)) else (expected == actual)
    RESULTS.append((test, expected, actual, 'PASS' if ok else 'FAIL'))
    print(f"{'PASS' if ok else 'FAIL'} | {test} | expected {expected} | actual {actual}")


if __name__=='__main__': pass
if __name__=='__main__':
    clear()
    
    # ---- T1 committed plan: 50 Go, 1/2/3 years, all-in price ----
    add('BYTP_MOB_PLAN_50GO'); reprice()
    l = line('BYTP_MOB_PLAN_50GO')
    check('T1a 50 Go SIM-only 12 mois – mensuel tout compris', 22, l[N + 'RecurringTotal__c'])
    check('T1b 50 Go – activation SIM (OTC)', 10, l[N + 'OneTimeTotal__c'])
    set_attr('BYTP_MOB_PLAN_50GO', 'VEPC_ATTR_CONTRACT_TERM', '2 Years'); reprice()
    check('T1c 50 Go 24 mois', 30, line('BYTP_MOB_PLAN_50GO')[N + 'RecurringTotal__c'])
    set_attr('BYTP_MOB_PLAN_50GO', 'VEPC_ATTR_CONTRACT_TERM', '3 Years'); reprice()
    check('T1d 50 Go 36 mois', 27, line('BYTP_MOB_PLAN_50GO')[N + 'RecurringTotal__c'])
    if __name__=='__main__': pass
    if False: clear()
    # ---- T2 bundle Illimité + smartphone ----
    add('BYTP_MOB_BNDL_ILLIMITE'); reprice()
    l = line('BYTP_MOB_PLAN_ILLIMITE')
    check('T2a Bundle Illimité – durée par défaut', '2 Years', json.loads(l[N + 'AttributeSelectedValues__c']).get('VEPC_ATTR_CONTRACT_TERM'))
    check('T2b Bundle Illimité 24 mois (remise -6 € jusqu\'au 31/12/26)', 48, line('BYTP_MOB_BNDL_ILLIMITE')[N + 'RecurringTotal__c'])
    set_attr('BYTP_MOB_PLAN_ILLIMITE', 'VEPC_ATTR_CONTRACT_TERM', '3 Years', root='BYTP_MOB_BNDL_ILLIMITE'); reprice()
    check('T2c Bundle Illimité 36 mois (remise -6 €)', 44, line('BYTP_MOB_BNDL_ILLIMITE')[N + 'RecurringTotal__c'])
    if __name__=='__main__': pass
    if False: clear()
    # ---- T3 Monde Idéal – international included ----
    add('BYTP_MOB_PLAN_MONDE'); reprice()
    check('T3 Monde Idéal 12 mois – international inclus', 69, line('BYTP_MOB_PLAN_MONDE')[N + 'RecurringTotal__c'])
    if __name__=='__main__': pass
    if False: clear()
    # ---- T4 no-commitment ----
    add('BYTP_MOB_SE_120GO'); reprice()
    l = line('BYTP_MOB_SE_120GO')
    check('T4a Sans engagement 120 Go', 9.99, l[N + 'RecurringTotal__c'])
    check('T4b Sans engagement – activation SIM', 10, l[N + 'OneTimeTotal__c'])
    if __name__=='__main__': pass
    if False: clear()
    # ---- T5 multi-line discount (3 lines) ----
    from t_vol import add_qty
    l = add_qty(REG['PBE:BYTP_MOB_PLAN_100GO'], 'BYTP_MOB_PLAN_100GO', 3)
    check('T5 100 Go x3 lignes – remise 5 % (3 x 25 € x 0,95)', 71.25, l[N + 'EffectiveRecurringTotal__c'] or l[N + 'RecurringTotal__c'])
    if __name__=='__main__': pass
    if False: clear()
    # ---- T6 options ----
    add('BYTP_OPT_ANTISPAM'); add('BYTP_OPT_5G'); reprice()
    check('T6a Option Anti-Spam', 1, line('BYTP_OPT_ANTISPAM')[N + 'RecurringTotal__c'])
    check('T6b Option 5G', 2, line('BYTP_OPT_5G')[N + 'RecurringTotal__c'])
    if __name__=='__main__': pass
    if False: clear()
    # ---- T7 phone ----
    add('BYTP_HS_IPHONE17PRO'); reprice()
    check('T7 iPhone 17 Pro (avec Illimité 24 mois)', 611, line('BYTP_HS_IPHONE17PRO')[N + 'OneTimeTotal__c'])
    if __name__=='__main__': pass
    if False: clear()
    # ---- T8 fixed public offers ----
    add('BYTP_FIX_BOXPRO_FIBRE'); reprice()
    l = line('BYTP_FIX_BOXPRO_FIBRE')
    check('T8a Box Pro Fibre – mensuel', 34.99, l[N + 'RecurringTotal__c'])
    check('T8b Box Pro Fibre – frais d\'accès offerts jusqu\'au 20/12/26 (prix daté)', 0, l[N + 'OneTimeTotal__c'])
    add('BYTP_FIX_PACK_MAXI'); reprice()
    check('T8c Pack Pro Fixe Maxi + frais de gestion', 20.90, line('BYTP_FIX_PACK_MAXI')[N + 'RecurringTotal__c'])
    add('BYTP_FIX_INT_FTTE'); reprice()
    check('T8d Internet sur Fibre Garantie', 59.99, line('BYTP_FIX_INT_FTTE')[N + 'RecurringTotal__c'])
    if __name__=='__main__': pass
    if False: clear()
    # ---- T9 BFLEX formule ----
    add('BYTP_FIX_BFLEX_FIBRE'); reprice()
    check('T9a BFLEX sur Fibre – Mini', 9.90, line('BYTP_FIX_BFLEX_FIBRE')[N + 'RecurringTotal__c'])
    set_attr('BYTP_FIX_BFLEX_FIBRE', 'BYTP_ATTR_VOICE_PACK', 'Maxi'); reprice()
    check('T9b BFLEX sur Fibre – Maxi', 19.90, line('BYTP_FIX_BFLEX_FIBRE')[N + 'RecurringTotal__c'])
    if __name__=='__main__': pass
    if False: clear()
    json.dump(RESULTS, open('test_results.json', 'w'), ensure_ascii=False, indent=1)
    print(sum(r[3] == 'PASS' for r in RESULTS), '/', len(RESULTS), 'passed')
