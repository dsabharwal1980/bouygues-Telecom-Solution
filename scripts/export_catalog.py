"""Exports the Bouygues Telecom Pro product model, rules, pricing and ESM templates from the demo org to JSON (data/)."""
import json, subprocess, os, sys
ORG = sys.argv[1] if len(sys.argv) > 1 else 'salesforce-1zm7lm'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')
def q(soql):
    r = subprocess.run(['sf', 'data', 'query', '--target-org', ORG, '--query', soql, '--json'], capture_output=True, text=True)
    j = json.loads(r.stdout)
    if j.get('status') != 0: raise RuntimeError(soql[:120] + ' -> ' + str(j.get('message'))[:300])
    return j['result']['records']
def clean(o):
    if isinstance(o, dict): return {k: clean(v) for k, v in o.items() if k != 'attributes'}
    if isinstance(o, list): return [clean(x) for x in o]
    return o
def all_fields(obj, where, order='Id'):
    rows, last = [], None
    while True:
        w = where + ((" AND Id > '%s'" % last) if last else '')
        page = q(f'SELECT FIELDS(ALL) FROM {obj} WHERE {w} ORDER BY Id LIMIT 200')
        rows += page
        if len(page) < 200: break
        last = page[-1]['Id']
    return clean(rows)
def ids(rows): return "('" + "','".join(r['Id'] for r in rows) + "')" if rows else "('')"
def save(name, rows, folder):
    d = os.path.join(OUT, folder); os.makedirs(d, exist_ok=True)
    json.dump(rows, open(os.path.join(d, name + '.json'), 'w'), indent=1, ensure_ascii=False, default=str)
    print(f'{folder}/{name}: {len(rows)}')
prods = all_fields('Product2', "ProductCode LIKE 'BYTP_%'"); save('products', prods, 'catalog')
P = ids(prods)
save('product_child_items', all_fields('vlocity_cmt__ProductChildItem__c', f'vlocity_cmt__ParentProductId__c IN {P}'), 'catalog')
aa = all_fields('vlocity_cmt__AttributeAssignment__c', f'vlocity_cmt__ObjectId__c IN {P}'); save('attribute_assignments', aa, 'catalog')
attr_ids = sorted({a.get('vlocity_cmt__AttributeId__c') for a in aa if a.get('vlocity_cmt__AttributeId__c')})
save('attributes', all_fields('vlocity_cmt__Attribute__c', "Id IN ('" + "','".join(attr_ids) + "')") if attr_ids else [], 'catalog')
save('catalog_product_relationships', all_fields('vlocity_cmt__CatalogProductRelationship__c', f'vlocity_cmt__Product2Id__c IN {P}'), 'catalog')
cats = all_fields('vlocity_cmt__Catalog__c', "Name LIKE '%Bouygues%' OR Name LIKE '%Enterprise%' OR Name LIKE '%Fixe%'"); save('catalogs', cats, 'catalog')
save('override_definitions', all_fields('vlocity_cmt__OverrideDefinition__c', f'vlocity_cmt__ProductId__c IN {P}'), 'catalog')
save('promotions', all_fields('vlocity_cmt__Promotion__c', "Name LIKE '%BYTP%' OR vlocity_cmt__Code__c LIKE 'BYTP%'"), 'catalog')
# rules
save('product_relationships', all_fields('vlocity_cmt__ProductRelationship__c', f'vlocity_cmt__Product2Id__c IN {P}'), 'rules')
# pricing
pl = all_fields('vlocity_cmt__PriceList__c', "Name = 'B2B Pricelist'"); save('price_lists', pl, 'pricing')
save('price_list_entries', all_fields('vlocity_cmt__PriceListEntry__c', f'vlocity_cmt__ProductId__c IN {P}'), 'pricing')
save('pricing_elements', all_fields('vlocity_cmt__PricingElement__c', "vlocity_cmt__PriceListId__r.Name = 'B2B Pricelist'"), 'pricing')
save('pricebook_entries', all_fields('PricebookEntry', f'Product2Id IN {P}'), 'pricing')
# ESM templates
tpl = all_fields('vlocity_cmt__SalesConfigTemplate__c', "vlocity_cmt__Status__c != 'Obsolete' AND (Name LIKE 'Profil%' OR BYTP_Account__c != null)"); save('sales_config_templates', tpl, 'templates')
T = ids(tpl)
links = all_fields('vlocity_cmt__SalesConfigTemplateTagLink__c', f'vlocity_cmt__SalesConfigTemplateId__c IN {T}'); save('template_tag_links', links, 'templates')
tag_ids = sorted({l['vlocity_cmt__SalesConfigTemplateTagId__c'] for l in links})
save('template_tags', all_fields('vlocity_cmt__SalesConfigTemplateTag__c', "Id IN ('" + "','".join(tag_ids) + "')") if tag_ids else [], 'templates')
qids = [t['vlocity_cmt__TemplateQuoteId__c'] for t in tpl if t.get('vlocity_cmt__TemplateQuoteId__c')]
oids = [t['vlocity_cmt__TemplateOrderId__c'] for t in tpl if t.get('vlocity_cmt__TemplateOrderId__c')]
save('template_quote_lines', clean(q("SELECT Id, QuoteId, Quote.Name, Product2.Name, Product2.ProductCode, Quantity, vlocity_cmt__LineNumber__c, vlocity_cmt__ParentItemId__c, vlocity_cmt__RecurringCharge__c, vlocity_cmt__OneTimeCharge__c, vlocity_cmt__AttributeSelectedValues__c FROM QuoteLineItem WHERE QuoteId IN ('" + "','".join(qids) + "') ORDER BY QuoteId, vlocity_cmt__LineNumber__c")) if qids else [], 'templates')
save('template_order_items', clean(q("SELECT Id, OrderId, Order.Name, Product2.Name, Product2.ProductCode, Quantity, vlocity_cmt__LineNumber__c, vlocity_cmt__ParentItemId__c, vlocity_cmt__RecurringCharge__c, vlocity_cmt__AttributeSelectedValues__c FROM OrderItem WHERE OrderId IN ('" + "','".join(oids) + "') ORDER BY OrderId, vlocity_cmt__LineNumber__c")) if oids else [], 'templates')
# demo framework contract (Groupe Horizon) – the profile model the portal and the agents read
c = clean(q("SELECT Id, ContractNumber, Status, StartDate, EndDate, ContractTerm, Account.Name, vlocity_cmt__IsFrameContract__c FROM Contract WHERE Account.Name = 'Groupe Horizon' AND Status = 'Activated'"))
save('contracts', c, 'contract')
C = "('" + "','".join(x['Id'] for x in c) + "')"
save('contract_lines', clean(q("SELECT Id, Name, vlocity_cmt__ContractId__r.ContractNumber, vlocity_cmt__ContractGroupId__r.Name, vlocity_cmt__Product2Id__r.ProductCode, vlocity_cmt__Quantity__c, vlocity_cmt__RecurringCharge__c, vlocity_cmt__RecurringManualDiscount__c, vlocity_cmt__LineStatus__c, vlocity_cmt__EffectiveStartDate__c, vlocity_cmt__EffectiveEndDate__c, vlocity_cmt__OriginalLineItemId__c, BYTP_Order_Template__r.Name FROM vlocity_cmt__ContractLineItem__c WHERE vlocity_cmt__ContractId__c IN " + C)), 'contract')
