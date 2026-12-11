"""Map record ids from the source org (esm264) to the target org, by natural key.

The data exports reference the source org's baseline records (object types, record types,
catalogs, price lists, attribute categories). For each referenced id we read its natural key
in the source org and look the same key up in the target, so the loader can remap safely.
"""
import json, os, re, sys
from sf import Org, NS, log

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.abspath(os.path.join(HERE, '..', '..', 'data'))

# sobject -> (natural key field(s), extra filter) used to match across orgs
KEYS = {
    f'{NS}ObjectClass__c': (['Name'], None),
    f'{NS}Catalog__c': ([f'{NS}CatalogCode__c'], None),
    f'{NS}PriceList__c': (['Name'], None),
    f'{NS}AttributeCategory__c': ([f'{NS}Code__c', 'Name'], None),
    'Product2': (['ProductCode'], None),
    'Pricebook2': (['Name'], None),
    'RecordType': (['DeveloperName', 'SobjectType'], None),
    f'{NS}PricingVariable__c': ([f'{NS}Code__c'], None),
    f'{NS}PricingElement__c': ([f'{NS}Code__c'], None),
    f'{NS}TimePlan__c': (['Name'], None),
    f'{NS}TimePolicy__c': (['Name'], None),
}
PREFIX_HINT = {}      # filled from the source org: 3-char id prefix -> sobject


def id_prefixes(src: Org):
    if PREFIX_HINT:
        return PREFIX_HINT
    for obj in KEYS:
        d = src.q1(f'SELECT Id FROM {obj} LIMIT 1')
        if d:
            PREFIX_HINT[d['Id'][:3]] = obj
    return PREFIX_HINT


def collect_ids(paths):
    """Every 15/18 char id that appears as a value in the exports."""
    ids = set()
    pat = re.compile(r'^[a-zA-Z0-9]{15}([a-zA-Z0-9]{3})?$')
    for p in paths:
        for row in json.load(open(os.path.join(DATA, p))):
            for k, v in row.items():
                if k == 'Id' or not isinstance(v, str):
                    continue
                if pat.match(v):
                    ids.add(v)
    return ids


def build(src: Org, tgt: Org, paths):
    pref = id_prefixes(src)
    ids = collect_ids(paths)
    by_obj = {}
    for i in ids:
        obj = pref.get(i[:3])
        if obj:
            by_obj.setdefault(obj, set()).add(i)
    idmap = tgt.reg.setdefault('_idmap', {})
    unresolved = {}
    for obj, group in by_obj.items():
        fields, _ = KEYS[obj]
        sel = ', '.join(['Id'] + fields)
        src_rows = {}
        group = list(group)
        for i in range(0, len(group), 200):
            inlist = "','".join(group[i:i + 200])
            for r in src.q(f"SELECT {sel} FROM {obj} WHERE Id IN ('{inlist}')"):
                src_rows[r['Id'][:15]] = r
        if not src_rows:
            continue
        tgt_rows = {}
        for r in tgt.q(f'SELECT {sel} FROM {obj}'):
            key = tuple(str(r.get(f)) for f in fields)
            tgt_rows[key] = r['Id']
        hit = miss = 0
        for sid, r in src_rows.items():
            key = tuple(str(r.get(f)) for f in fields)
            if key in tgt_rows:
                idmap[sid] = tgt_rows[key]
                hit += 1
            else:
                unresolved.setdefault(obj, []).append(key)
                miss += 1
        log(f'  {obj:38} mapped {hit:4}  unmatched {miss:3}')
    tgt.save()
    return unresolved


CATALOG_FILES = ['catalog/products.json', 'catalog/product_child_items.json',
                 'catalog/attributes.json', 'catalog/attribute_assignments.json',
                 'catalog/catalogs.json', 'catalog/catalog_product_relationships.json',
                 'catalog/override_definitions.json', 'catalog/promotions.json',
                 'rules/product_relationships.json']

if __name__ == '__main__':
    src = Org(sys.argv[1]); tgt = Org(sys.argv[2])
    files = [f for f in CATALOG_FILES if os.path.exists(os.path.join(DATA, f))]
    log(f'cross-mapping {len(files)} export files: {src.alias} -> {tgt.alias}')
    un = build(src, tgt, files)
    for obj, keys in un.items():
        print(f'\nUNMATCHED in target {obj}:')
        for k in sorted(set(map(str, keys)))[:20]:
            print('   ', k)
