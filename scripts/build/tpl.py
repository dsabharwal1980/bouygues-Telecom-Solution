"""Profile templates (ESM TemplateQuote + SalesConfigTemplate + tags) for the Bouygues agentic demo."""
from lib import *
import requests, json
AR = BASE.replace('/services/data/v60.0', '/services/apexrest/vlocity_cmt/v2/cpq')
RT_TEMPLATE = '012Ws000003ZzoqIAC'; RT_ENT = '012Ws000003ZznfIAC'

def container():
    if 'DEMO:TPL_CONTAINER' not in REG:
        REG['DEMO:TPL_CONTAINER'] = create('Quote', {'Name': 'BYTP Profile Library (templates)', 'OpportunityId': '006Ws00000U6D7lIAF', 'Pricebook2Id': STD_PB,
            'RecordTypeId': RT_ENT, N + 'PriceListId__c': PRICELIST, N + 'DefaultCurrencyPaymentMode__c': 'Currency', 'Status': 'Draft'}); save()
    return REG['DEMO:TPL_CONTAINER']

def tquote(key, name):
    k = 'DEMO:TQ:' + key
    if k not in REG:
        REG[k] = create('Quote', {'Name': name, 'OpportunityId': '006Ws00000U6D7lIAF', 'Pricebook2Id': STD_PB, 'RecordTypeId': RT_TEMPLATE,
            N + 'ParentQuoteId__c': container(), N + 'PriceListId__c': PRICELIST, N + 'DefaultCurrencyPaymentMode__c': 'Currency', 'Status': 'Draft'}); save()
    return REG[k]

def add(qt, code, qty=1):
    return requests.post(f'{AR}/carts/{qt}/items', headers=H, json={'items': [{'itemId': REG['PBE:' + code], 'quantity': qty}], 'price': True, 'validate': True}).json()

def root(qt, code):
    return q1(f"SELECT Id FROM QuoteLineItem WHERE QuoteId='{qt}' AND Product2.ProductCode='{code}' AND {N}ParentItemId__c=null ORDER BY CreatedDate DESC LIMIT 1")['Id']

def item(qt, lid):
    return requests.get(f'{AR}/carts/{qt}/items', headers=H, params={'id': lid}).json()['records'][0]

def pcode(rec):
    c = rec.get('ProductCode')
    return c.get('value') if isinstance(c, dict) else c

def find(rec, code):
    if pcode(rec) == code: return rec
    for k in ('lineItems', 'childProducts', 'productGroups'):
        for ch in (rec.get(k) or {}).get('records', []):
            r = find(ch, code)
            if r: return r
    return None

def set_attrs(qt, rootcode, values):
    """values: {productCode: {attrCode: value}}"""
    rec = item(qt, root(qt, rootcode))
    for pc, av in values.items():
        node = find(rec, pc)
        for c in node['attributeCategories']['records']:
            for p in c['productAttributes']['records']:
                if p['code'] in av: p['userValues'] = av[p['code']]
    return requests.put(f'{AR}/carts/{qt}/items', headers=H, json={'items': {'records': [rec]}, 'price': True, 'validate': True}).json()

def add_child(qt, rootcode, childcode):
    """Add an optional child (e.g. a smartphone or an option) using the add-to-cart action the cart returns for that child."""
    rec = item(qt, root(qt, rootcode))
    node = find(rec, childcode)
    act = node['actions']['addtocart']['rest']
    r = requests.request(act['method'], BASE.split('/services/data')[0] + act['link'], headers=H, json=act['params'])
    return r.json()
