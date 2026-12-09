"""Shared EPC builders (products, structure, attributes, pricing) with a persistent registry."""
import json, os, datetime
from sfh import *

N = 'vlocity_cmt__'
REGF = os.path.join(os.path.dirname(__file__), 'reg.json')
REG = json.load(open(REGF)) if os.path.exists(REGF) else {}
TODAY = datetime.date.today().isoformat()
NOW = datetime.datetime.utcnow().strftime('%Y-%m-%dT00:00:00.000+0000')

PRICELIST = 'a47Ws000000ukbFIAQ'      # B2B Pricelist
STD_PB = '01sWs000003n5fFIAQ'
RT_PRODUCT = '012Ws000003ZznAIAS'
OT = {'plan': 'a2vWs00000BYcZWIA1', 'base': 'a2vWs00000BYcZBIA1', 'handset': 'a2vWs00000BYcZLIA1',
      'supp': 'a2vWs00000BYcZDIA1', 'addon': 'a2vWs00000BYcZJIA1'}
PE_OT = {'Charge': 'a2vWs00000BYcZaIAL', 'Discount': 'a2vWs00000BYcZXIA1'}
PV = {}


def save():
    json.dump(REG, open(REGF, 'w'), indent=1)


def pv(code):
    if code not in PV:
        PV[code] = q1(f"SELECT Id FROM {N}PricingVariable__c WHERE {N}Code__c='{code}' AND {N}IsActive__c=true")['Id']
    return PV[code]


# ---------------- products ----------------
def product(code, name, spec='Offer', subtype=None, ot='base', family='Mobile', ptype='None', orderable=True,
            configurable=False, desc='', extra=None):
    key = 'P:' + code
    if key in REG:
        return REG[key]
    ex = q1(f"SELECT Id, {N}GlobalGroupKey__c, {N}GlobalKey__c FROM Product2 WHERE ProductCode='{code}'")
    if ex:
        REG[key] = ex['Id']; REG['GGK:' + code] = ex[N + 'GlobalGroupKey__c']; REG['GK:' + code] = ex[N + 'GlobalKey__c']; save()
        return ex['Id']
    ggk, gkey = gk(), gk()
    rec = {'Name': name, 'ProductCode': code, 'IsActive': True, 'Family': family, 'Description': desc[:4000],
           'RecordTypeId': RT_PRODUCT, N + 'SpecificationType__c': spec, N + 'ObjectTypeId__c': OT.get(ot, ot),
           N + 'Type__c': ptype, N + 'SubType__c': 'None', N + 'IsOrderable__c': orderable, N + 'IsConfigurable__c': configurable,
           N + 'Status__c': 'Active', N + 'LifecycleStatus__c': 'Deployed', N + 'Scope__c': 'Order Item',
           N + 'EffectiveDate__c': TODAY, N + 'SellingStartDate__c': NOW, N + 'FulfilmentStartDate__c': NOW,
           N + 'JeopardySafetyIntervalUnit__c': 'Seconds', N + 'VersionLabel__c': 'V1',
           N + 'GlobalKey__c': gkey, N + 'GlobalGroupKey__c': ggk, 'IsAssetizable': True}
    if subtype:
        rec[N + 'SpecificationSubType__c'] = subtype
    if extra:
        rec.update(extra)
    pid = create('Product2', rec, code)
    REG[key] = pid; REG['GGK:' + code] = ggk; REG['GK:' + code] = gkey; save()
    return pid


def pid(code):
    if 'P:' + code not in REG:
        r = q1(f"SELECT Id, {N}GlobalGroupKey__c, {N}GlobalKey__c FROM Product2 WHERE ProductCode='{code}'")
        REG['P:' + code] = r['Id']; REG['GGK:' + code] = r[N + 'GlobalGroupKey__c']; REG['GK:' + code] = r[N + 'GlobalKey__c']; save()
    return REG['P:' + code]


# ---------------- structure ----------------
def root_pci(parent_code):
    key = 'ROOTPCI:' + parent_code
    if key in REG:
        return
    p = pid(parent_code)
    ex = q1(f"SELECT Id FROM {N}ProductChildItem__c WHERE {N}ParentProductId__c='{p}' AND {N}IsRootProductChildItem__c=true")
    if not ex:
        create(N + 'ProductChildItem__c', {'Name': 'Root PCI', N + 'ParentProductId__c': p, N + 'ChildLineNumber__c': '1',
               N + 'IsRootProductChildItem__c': True, N + 'MaxQuantity__c': 99999, N + 'MaximumChildItemQuantity__c': 99999,
               N + 'Quantity__c': 1, N + 'RelationshipType__c': 'Child', N + 'GlobalKey__c': gk()}, key)
    REG[key] = 1; save()


def pci(parent_code, child_code, line, mn, mx, dq, virtual=False):
    key = f'PCI:{parent_code}>{child_code}'
    if key in REG:
        return REG[key]
    root_pci(parent_code)
    g = gk()
    rec = {'Name': g, N + 'ParentProductId__c': pid(parent_code), N + 'ChildProductId__c': pid(child_code),
           N + 'ChildLineNumber__c': str(line), N + 'MinQuantity__c': mn, N + 'MaxQuantity__c': mx,
           N + 'Quantity__c': dq, N + 'MaximumChildItemQuantity__c': 99999, N + 'RelationshipType__c': 'Child',
           N + 'IsVirtualItem__c': virtual, N + 'GlobalKey__c': g}
    REG[key] = create(N + 'ProductChildItem__c', rec, key); save()
    return REG[key]


# ---------------- attributes ----------------
_ATTR = {}


def attr(code):
    if code not in _ATTR:
        a = q1(f"SELECT Id, Name, {N}AttributeCategoryId__c, {N}ValueType__c, {N}PicklistId__c FROM {N}Attribute__c WHERE {N}Code__c='{code}'")
        vals = []
        if a[N + 'PicklistId__c']:
            vals = q(f"SELECT Id, Name, {N}GlobalKey__c, {N}Sequence__c FROM {N}PicklistValue__c WHERE {N}PicklistId__c='{a[N + 'PicklistId__c']}' AND {N}IsActive__c=true ORDER BY {N}Sequence__c")
        a['vals'] = vals
        _ATTR[code] = a
    return _ATTR[code]


def assign(obj_code_or_id, acode, value=None, allowed=None, required=False, readonly=False, configurable=True,
           hidden=False, seq=10, objtype='Product2', label=None):
    """Assign attribute to a product (code) or object type (id). allowed restricts picklist values."""
    oid = obj_code_or_id if objtype != 'Product2' else pid(obj_code_or_id)
    key = f'AA:{oid}:{acode}'
    if key in REG:
        return REG[key]
    a = attr(acode)
    vt = a[N + 'ValueType__c']
    rec = {'Name': label or a['Name'], N + 'AttributeId__c': a['Id'], N + 'AttributeCategoryId__c': a[N + 'AttributeCategoryId__c'],
           N + 'ObjectId__c': oid, N + 'ObjectType__c': objtype if objtype == 'Product2' else N + 'ObjectClass__c',
           N + 'ValueDataType__c': vt, N + 'IsActiveAssignment__c': True, N + 'IsConfigurable__c': configurable and not readonly,
           N + 'IsRequired__c': required, N + 'IsReadOnly__c': readonly, N + 'IsHidden__c': hidden, N + 'IsNotAssetizable__c': False,
           N + 'DisplaySequence__c': str(seq), N + 'AttributeDisplaySequence__c': str(seq),
           N + 'AttributeDisplayNameOverride__c': label or a['Name'], N + 'GlobalKey__c': gk()}
    if vt == 'Picklist':
        vals = [v for v in a['vals'] if (allowed is None or v['Name'] in allowed)]
        if allowed:
            vals.sort(key=lambda v: allowed.index(v['Name']))
        if value is None and vals:
            value = vals[0]['Name']
        vv = [{'displayText': v['Name'], 'id': v[N + 'GlobalKey__c'], 'isDefault': v['Name'] == value, 'isEditable': False,
               'sequence': int(v[N + 'Sequence__c'] or (i + 1) * 10), 'value': v['Name']} for i, v in enumerate(vals)]
        rec.update({N + 'PicklistId__c': a[N + 'PicklistId__c'], N + 'UIDisplayType__c': 'Dropdown',
                    N + 'ValidValuesData__c': json.dumps(vv)})
        d = [v for v in vals if v['Name'] == value]
        if d:
            rec[N + 'DefaultPicklistValueId__c'] = d[0]['Id']
    elif vt == 'Number':
        rec[N + 'UIDisplayType__c'] = 'Single Value'
    elif vt == 'Text':
        rec[N + 'UIDisplayType__c'] = 'Text'
    if value is not None:
        rec[N + 'Value__c'] = str(value).lower() if vt == 'Checkbox' else str(value)
    REG[key] = create(N + 'AttributeAssignment__c', rec, key); save()
    return REG[key]


# ---------------- pricing ----------------
def pe(amount, var='REC_MNTH_STD_PRC', adjust=False, pct=False):
    """Get or create a reusable pricing element on the B2B price list."""
    if adjust:
        kind = ('MRC' if var.startswith('REC') else 'OTC') + ('-ADJ-PCT' if pct else '-ADJ-ABS')
        name = f"{kind}-{abs(amount):.2f}-{'PCT' if pct else 'EUR'}"
    else:
        kind = 'MRC' if var.startswith('REC') else 'OTC'
        name = f'{kind}-{amount:.2f}-EUR'
    key = f'PE:{name}:{var}'
    if key in REG:
        return REG[key]
    ex = q1(f"SELECT Id, {N}GlobalKey2__c FROM {N}PricingElement__c WHERE Name='{name}' AND {N}PriceListId__c='{PRICELIST}' AND {N}PricingVariableId__c='{pv(var)}' AND {N}IsActive__c=true LIMIT 1")
    if ex:
        REG[key] = [ex['Id'], ex[N + 'GlobalKey2__c']]; save(); return REG[key]
    g2 = gk()
    code = 'BYTP_PLE_' + ('ADJUSTMENT_' if adjust else 'CHARGE_') + name.replace('-', '_').replace('.', '_')
    rec = {'Name': name, N + 'Code__c': code, N + 'PriceListId__c': PRICELIST, N + 'PricingVariableId__c': pv(var),
           N + 'CurrencyCode__c': 'EUR', N + 'CalculationType__c': 'Simple', N + 'IsActive__c': True, N + 'IsReusable__c': True,
           N + 'LoyaltyCode__c': 'PTS', N + 'ObjectTypeId__c': PE_OT['Discount' if adjust else 'Charge'],
           N + 'GlobalKey__c': gk(), N + 'GlobalKey2__c': g2, N + 'VersionNumber__c': gk(), N + 'EffectiveFromDate__c': NOW}
    if adjust:
        rec[N + 'AdjustmentValue__c'] = -abs(amount)
        rec[N + 'DisplayText__c'] = f"{abs(amount):.2f}{'%  Off' if pct else 'EUR Off'}"
    else:
        rec[N + 'Amount__c'] = amount
        rec[N + 'DisplayText__c'] = f'{amount:g}'
    REG[key] = [create(N + 'PricingElement__c', rec, key), g2]; save()
    return REG[key]


def pbe(code):
    key = 'PBE:' + code
    if key in REG:
        return REG[key]
    p = pid(code)
    ex = q1(f"SELECT Id FROM PricebookEntry WHERE Product2Id='{p}' AND Pricebook2Id='{STD_PB}'")
    REG[key] = ex['Id'] if ex else create('PricebookEntry', {'Pricebook2Id': STD_PB, 'Product2Id': p, 'UnitPrice': 0,
                                                            'IsActive': True, 'UseStandardPrice': False}, key)
    save()
    return REG[key]


def price(code, amount, var='REC_MNTH_STD_PRC', offer=None, override=False, promo=None, promo_item=None,
          adjust=False, pct=False, display=None):
    key = f'PLE:{code}:{var}:{offer or ""}:{promo or ""}:{amount}'
    if key in REG:
        return REG[key]
    peid, g2 = pe(amount, var, adjust, pct)
    g = gk()
    rec = {'Name': g, N + 'PriceListId__c': PRICELIST, N + 'ProductId__c': pid(code), N + 'PricingElementId__c': peid,
           N + 'PricingElementGlobalKey__c': g2, N + 'PriceBookEntryId__c': pbe(code), N + 'IsActive__c': True,
           N + 'IsBasePrice__c': not bool(promo), N + 'EffectiveFromDate__c': NOW, N + 'GlobalKey__c': g,
           N + 'DisplayText__c': display or (f'{amount:g}' if not adjust else f'{abs(amount):g}{"% Off" if pct else " EUR Off"}')}
    if offer:
        rec[N + 'OfferId__c'] = pid(offer)
    if override:
        rec[N + 'IsOverride__c'] = True
    if promo:
        rec[N + 'PromotionId__c'] = promo
        rec[N + 'PromotionItemId__c'] = promo_item
    REG[key] = create(N + 'PriceListEntry__c', rec, key); save()
    return REG[key]


# ---------------- promotions & catalogs ----------------
RT_PROMO = '012Ws000003ZzndIAC'


def promotion(code, name, desc, end=None, duration=None):
    key = 'PROMO:' + code
    if key in REG:
        return REG[key]
    rec = {'Name': name, N + 'Code__c': code, N + 'Description__c': desc, 'RecordTypeId': RT_PROMO,
           N + 'EffectiveStartDate__c': NOW, N + 'EnableAutoApplyPromotion__c': True, N + 'IsActive__c': True,
           N + 'IsOrderable__c': True, N + 'PriceListId__c': PRICELIST, N + 'DurationUnitOfMeasure__c': 'Month',
           N + 'ServiceContinuation__c': 'Not Applicable', N + 'GlobalKey__c': gk()}
    if end:
        rec[N + 'EffectiveEndDate__c'] = end
    if duration:
        rec[N + 'Duration__c'] = duration
    REG[key] = get_or_create(N + 'Promotion__c', f"{N}Code__c='{code}'", rec, key); save()
    return REG[key]


def promo_item(promo_code, offer_code):
    key = f'PROMOITEM:{promo_code}:{offer_code}'
    if key in REG:
        return REG[key]
    pid(offer_code)
    rec = {'Name': f'{promo_code} - {offer_code}'[:80], N + 'PromotionId__c': REG['PROMO:' + promo_code], N + 'ProductId__c': pid(offer_code),
           N + 'ActionType__c': 'Add/Update', N + 'UpdateScope__c': 'Update Item Only', N + 'MaxQuantity__c': 1, N + 'IsActive__c': True,
           N + 'ProductHierarchyPath__c': pid(offer_code), N + 'ProductHierarchyGlobalKeyPath__c': REG['GK:' + offer_code],
           N + 'ProductHierarchyGroupKeyPath__c': REG['GGK:' + offer_code], N + 'GlobalKey__c': gk(), N + 'GlobalGroupKey__c': gk()}
    REG[key] = create(N + 'PromotionItem__c', rec, key); save()
    return REG[key]


def catalog_id(name):
    key = 'CAT:' + name
    if key not in REG:
        REG[key] = q1(f"SELECT Id FROM {N}Catalog__c WHERE Name='{name}'")['Id']; save()
    return REG[key]


def cpr(catalog, code=None, seq=10, end=None, promo_code=None, name=None):
    key = f'CPR:{catalog}:{code or promo_code}'
    if key in REG:
        return REG[key]
    rec = {'Name': (name or code or promo_code)[:80], N + 'CatalogId__c': catalog_id(catalog), N + 'IsActive__c': True,
           N + 'SequenceNumber__c': seq, N + 'EffectiveDate__c': NOW}
    if code:
        rec[N + 'Product2Id__c'] = pid(code)
    if promo_code:
        rec[N + 'PromotionId__c'] = REG['PROMO:' + promo_code]
    if end:
        rec[N + 'EndDate__c'] = end
    REG[key] = create(N + 'CatalogProductRelationship__c', rec, key); save()
    return REG[key]


# ---------------- relationships & configuration rules ----------------
def prel(name, src, rtype, related=None, context=None, action=None, esm=None, extra=None, conditional=True):
    key = 'PREL:' + name
    if key in REG:
        return REG[key]
    rec = {'Name': name[:80], N + 'Product2Id__c': pid(src), N + 'RelationshipType__c': rtype, N + 'IsConditional__c': conditional,
           N + 'DefaultQuantity__c': 1, N + 'MinQuantity__c': 1, N + 'MaxQuantity__c': 1, N + 'AddMode__c': 'asSibling',
           N + 'Description__c': name, N + 'GlobalKey__c': gk()}
    if related:
        rec[N + 'RelatedProductId__c'] = pid(related)
    if context:
        rec[N + 'Context__c'] = context
    if action:
        rec[N + 'ActionParameters__c'] = json.dumps(action, ensure_ascii=False)
        rec[N + 'AttributeModificationContext__c'] = context or 'Bundle'
    if esm:
        rec.update(esm)
    if extra:
        rec.update(extra)
    REG[key] = create(N + 'ProductRelationship__c', rec, key); save()
    return REG[key]


def config_rule(name, desc, rel_id, conditions):
    """conditions: list of (fieldName 'Cat:CATCODE.Attr:ATTRCODE', value)."""
    key = 'RULE:' + name
    if key in REG:
        return REG[key]
    rid = create(N + 'Rule__c', {'Name': name[:80], N + 'Description__c': desc, N + 'EffectiveDate__c': TODAY, N + 'IsActive__c': True,
                 N + 'ObjectName__c': 'QuoteLineItem', N + 'Operation__c': 'And', N + 'RuleType__c': 'Qualification',
                 N + 'Type__c': 'Configuration', N + 'GlobalKey__c': gk()}, key)
    ef = create(N + 'EntityFilter__c', {'Name': (name + ' - condition')[:80], N + 'AttributeLookupFieldName__c': N + 'JSONAttribute__c',
                N + 'AttributesMetadataFieldName__c': N + 'AttributeMetadataChanges__c', N + 'AttributesValuesFieldName__c': N + 'AttributeSelectedValues__c',
                N + 'FilterOnObjectName__c': 'QuoteLineItem', N + 'IsActive__c': True, N + 'Type__c': 'Qualification', N + 'GlobalKey__c': gk()}, key + ':EF')
    for i, (fname, val) in enumerate(conditions):
        create(N + 'EntityFilterCondition__c', {N + 'EntityFilterId__c': ef, N + 'FieldName__c': fname, N + 'FieldType__c': 'picklist',
               N + 'Operator__c': '=', N + 'Type__c': 'Attribute', N + 'Value__c': val, N + 'Index__c': i + 1}, key + ':EFC')
    create(N + 'RuleFilter__c', {N + 'RuleId__c': rid, N + 'ActionTaken__c': 'Qualify', N + 'EntityFilterId__c': ef, N + 'Index__c': 1, N + 'Sequence__c': 10}, key + ':RF')
    create(N + 'RuleAction__c', {N + 'RuleId__c': rid, N + 'Index__c': 1, N + 'ProductRelationshipId__c': rel_id}, key + ':RA')
    REG[key] = rid; save()
    return rid


CT_FIELD = 'Contract Details:VEPC_ATTRIBUTE_CATEGORY_CONTRACT_DETAILS.Contract Term:VEPC_ATTR_CONTRACT_TERM'
