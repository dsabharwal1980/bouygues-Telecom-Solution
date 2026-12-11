"""Resolve the baseline records the Bouygues layer sits on, by name, in the target org.

Every id the build scripts used to hardcode is looked up here instead, so the installer
runs against any Comms ESM trial org with the standard baseline.
"""
from sf import Org, NS, log

# label -> (sobject, name field, name)
ANCHORS = {
    'pricelist':   (f'{NS}PriceList__c', 'Name', 'B2B Pricelist'),
    'catalog_ent': (f'{NS}Catalog__c', 'Name', 'Enterprise Catalog'),
    'catalog_mob': (f'{NS}Catalog__c', 'Name', 'Mobile Offers'),
    'catalog_plans': (f'{NS}Catalog__c', 'Name', 'Plans'),
    'catalog_pwd': (f'{NS}Catalog__c', 'Name', 'Plan with Device'),
    'catalog_hs':  (f'{NS}Catalog__c', 'Name', 'Handsets'),
    'catalog_addon': (f'{NS}Catalog__c', 'Name', 'Add On'),
}

OBJECT_TYPES = {   # registry key -> object type Name in the baseline
    'ot_plan': 'Mobile Plan Product Spec',
    'ot_handset': 'Handset Object Type',
}


def resolve(o: Org):
    """Fill the registry with the baseline anchors. Returns a dict of what was found."""
    found = {}
    for key, (obj, field, name) in ANCHORS.items():
        r = o.q1(f"SELECT Id FROM {obj} WHERE {field} = '{name}' LIMIT 1")
        if r:
            found[key] = o.put(key, r['Id'])
        else:
            log(f'MISSING anchor {key}: {obj} {field}={name}')
    # standard pricebook
    pb = o.q1("SELECT Id FROM Pricebook2 WHERE IsStandard = true LIMIT 1")
    if pb:
        found['pricebook_std'] = o.put('pricebook_std', pb['Id'])
    # record types
    for key, sobj, dev in [('rt_product', 'Product2', None),
                           ('rt_quote_enterprise', 'Quote', 'EnterpriseQuote'),
                           ('rt_quote_working', 'Quote', 'WorkingCart'),
                           ('rt_quote_group', 'Quote', 'GroupCart'),
                           ('rt_quote_tmplq', 'Quote', 'TemplateQuote'),
                           ('rt_order_tmpl', 'Order', 'TemplateOrder'),
                           ('rt_order_enterprise', 'Order', 'EnterpriseOrder'),
                           ('rt_order_sub', 'Order', 'SubOrder'),
                           ('rt_acct_business', 'Account', 'Business'),
                           ('rt_acct_service', 'Account', 'Service'),
                           ('rt_acct_billing', 'Account', 'Billing')]:
        if dev is None:
            continue
        r = o.q1(f"SELECT Id FROM RecordType WHERE SobjectType = '{sobj}' AND DeveloperName = '{dev}' LIMIT 1")
        if r:
            found[key] = o.put(key, r['Id'])
        else:
            log(f'MISSING record type {sobj}.{dev}')
    # object types used by the Bouygues products
    for key, name in OBJECT_TYPES.items():
        r = o.q1(f"SELECT Id FROM {NS}ObjectClass__c WHERE Name = '{name}' LIMIT 1")
        if r:
            found[key] = o.put(key, r['Id'])
    return found


if __name__ == '__main__':
    import sys
    o = Org(sys.argv[1] if len(sys.argv) > 1 else None)
    f = resolve(o)
    for k in sorted(f):
        print(f'{k:24} {f[k]}')
    print(f'\n{len(f)} anchors resolved into {o.regf}')
