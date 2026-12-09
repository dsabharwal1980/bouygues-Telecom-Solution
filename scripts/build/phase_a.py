"""Phase A – picklists, attribute categories, attributes, fixed object types."""
import json
from sfh import *

N = 'vlocity_cmt__'
reg = {}  # code -> id registry saved to reg_a.json

# ---------- A1 picklists ----------
NEW_PICKLISTS = {
    'BYTP_PL_ROAMING_ZONE': ('Bouygues Roaming Zone Picklist', ['Europe', 'Europe & DOM', 'Europe + Zone Business 1', 'Monde (180 destinations)']),
    'BYTP_PL_NETWORK': ('Bouygues Network Technology Picklist', ['4G', '5G']),
    'BYTP_PL_TECHNOLOGY': ('Bouygues Technologie Picklist', ['Fibre Dédiée (FTTO)', 'Fibre Entreprise (FTTH)', 'Fibre Garantie (FTTE)', 'Routeur 4G', 'ADSL', 'SDSL']),
    'BYTP_PL_LINK_TYPE': ('Bouygues Type de liaison Picklist', ['Standard', 'Garantie']),
    'BYTP_PL_GTR': ('Bouygues GTR Picklist', ['Aucune', '10h ouvrées', '4h ouvrées']),
    'BYTP_PL_DOWNLOAD': ('Bouygues Débit descendant Picklist', ['20 Mb', '100 Mb', '500 Mb', '1 Gb', '2 Gb', '8 Gb', '10 Gb']),
    'BYTP_PL_UPLOAD': ('Bouygues Débit montant Picklist', ['1 Mb', '20 Mb', '100 Mb', '500 Mb', '1 Gb', '2 Gb', '8 Gb', '10 Gb']),
    'BYTP_PL_ACCESS_ROLE': ('Bouygues Rôle accès Picklist', ['Principal', 'Secours']),
    'BYTP_PL_PARTNER': ('Bouygues Réseau partenaire Picklist', ['Bouygues Telecom', 'Orange', 'SFR', 'Covage', 'Altitude']),
    'BYTP_PL_VOICE_PACK': ('Bouygues Formule téléphonie Picklist', ['Mini', 'Maxi']),
    'BYTP_PL_COS': ('Bouygues Classe de service Picklist', ['Standard', 'Premium', 'Temps réel']),
    'BYTP_PL_CSP': ('Bouygues Fournisseur Cloud Picklist', ['Microsoft Azure', 'AWS', 'Google Cloud', 'OVHcloud']),
    'BYTP_PL_TOPOLOGY': ('Bouygues Topologie Picklist', ['Point à point', 'Any to Any']),
}
ADD_TO_EXISTING = {
    'VPL_PICKLIST_HANDSET_MAKE': ['Google'],
    'VPL_PICKLIST_HANDSET_MODEL': ['iPhone 18 Pro', 'iPhone 17 Pro', 'iPhone 17', 'Galaxy S26 Entreprise Edition', 'Galaxy S25 Ultra', 'Pixel 10a'],
    'VPL_PICKLIST_HANDSET_COLOR': ['Blue', 'Silver', 'Grey'],
}


def vcode(plcode, v):
    import re, unicodedata
    s = unicodedata.normalize('NFKD', v).encode('ascii', 'ignore').decode()
    return (plcode.replace('_PL_', '_PLV_') + '_' + re.sub(r'[^A-Za-z0-9]+', '_', s).strip('_')).upper()[:80]


def ensure_values(plid, plcode, values, start_seq=10, step=10, code_style='prefixed'):
    existing = {v['Name']: v for v in q(f"SELECT Id, Name, {N}Sequence__c FROM {N}PicklistValue__c WHERE {N}PicklistId__c='{plid}'")}
    seq = max([e[N + 'Sequence__c'] or 0 for e in existing.values()] + [start_seq - step])
    for v in values:
        if v in existing:
            continue
        seq += step
        create(N + 'PicklistValue__c', {
            'Name': v, N + 'PicklistId__c': plid, N + 'Code__c': vcode(plcode, v) if code_style == 'prefixed' else v,
            N + 'TextValue__c': v, N + 'Abbreviation__c': v, N + 'Sequence__c': seq,
            N + 'IsActive__c': True, N + 'GlobalKey__c': gk()}, f'{plcode}:{v}')


for code, (name, vals) in NEW_PICKLISTS.items():
    plid = get_or_create(N + 'Picklist__c', f"{N}Code__c='{code}'", {
        'Name': name, N + 'Code__c': code, N + 'DataType__c': 'Text', N + 'IsActive__c': True,
        N + 'LifecycleStatus__c': 'Draft', N + 'VersionLabel__c': 'V1', N + 'GlobalKey__c': gk(), N + 'GlobalGroupKey__c': gk()}, code)
    reg[code] = plid
    ensure_values(plid, code, vals)

for code, vals in ADD_TO_EXISTING.items():
    plid = q1(f"SELECT Id FROM {N}Picklist__c WHERE {N}Code__c='{code}'")['Id']
    reg[code] = plid
    ensure_values(plid, code, vals, code_style='plain')
print('A1 picklists done')

# ---------- A2 categories + attributes ----------
CATS = {
    'BYTP_ATTR_CAT_MOBILE': ('Bouygues Mobile Plan Details', 6400, 'Caractéristiques des forfaits mobiles Bouygues Telecom Pro'),
    'BYTP_ATTR_CAT_ACCESS': ('Bouygues Access Details', 6410, 'Caractéristiques des accès fixes Bouygues Telecom Pro'),
    'BYTP_ATTR_CAT_FIXED_SVC': ('Bouygues Fixed Service Details', 6420, 'Caractéristiques des services fixes Bouygues Telecom Pro'),
}
for code, (name, seq, desc) in CATS.items():
    reg[code] = get_or_create(N + 'AttributeCategory__c', f"{N}Code__c='{code}'", {
        'Name': name, N + 'Code__c': code, N + 'ApplicableTypes__c': 'Any;Product2', N + 'ApplicableSubType__c': 'Product Attribute',
        N + 'DisplaySequence__c': seq, N + 'Description__c': desc, N + 'IsActive__c': True, N + 'UIControlType__c': 'On-Off',
        N + 'ShouldIncludeInTrimMode__c': True, N + 'GlobalKey__c': gk()}, code)

# code: (name, category, valueType, picklistCode, seq, description)
ATTRS = {
    'BYTP_ATTR_ROAMING_DATA': ('Roaming Data Allowance', 'BYTP_ATTR_CAT_MOBILE', 'Text', None, 10, 'Enveloppe data utilisable hors France'),
    'BYTP_ATTR_ROAMING_ZONE': ('Roaming Zones', 'BYTP_ATTR_CAT_MOBILE', 'Picklist', 'BYTP_PL_ROAMING_ZONE', 20, 'Zones de roaming incluses'),
    'BYTP_ATTR_INTL_VOICE': ('International Voice Allowance', 'BYTP_ATTR_CAT_MOBILE', 'Text', None, 30, 'Appels vers l\'international inclus'),
    'BYTP_ATTR_NETWORK': ('Network Technology', 'BYTP_ATTR_CAT_MOBILE', 'Picklist', 'BYTP_PL_NETWORK', 40, 'Réseau 4G ou 5G'),
    'BYTP_ATTR_ANTI_OVERAGE': ('Anti-Overage (reduced speed)', 'BYTP_ATTR_CAT_MOBILE', 'Checkbox', None, 50, 'Débit réduit pour éviter le hors-forfait'),
    'BYTP_ATTR_PRIORITY_ACCESS': ('Priority Network Access', 'BYTP_ATTR_CAT_MOBILE', 'Checkbox', None, 60, 'Internet mobile prioritaire en cas de saturation'),
    'BYTP_ATTR_WARRANTY': ('Warranty', 'BYTP_ATTR_CAT_MOBILE', 'Text', None, 70, 'Garantie du terminal'),
    'BYTP_ATTR_TERMINATION_FEE': ('Termination Fee', 'BYTP_ATTR_CAT_MOBILE', 'Text', None, 80, 'Frais de résiliation'),
    'BYTP_ATTR_TECHNOLOGY': ('Technologie', 'BYTP_ATTR_CAT_ACCESS', 'Picklist', 'BYTP_PL_TECHNOLOGY', 10, 'Technologie d\'accès'),
    'BYTP_ATTR_LINK_TYPE': ('Type de liaison', 'BYTP_ATTR_CAT_ACCESS', 'Picklist', 'BYTP_PL_LINK_TYPE', 20, 'Liaison Standard ou Garantie'),
    'BYTP_ATTR_GTR': ('GTR (temps de rétablissement)', 'BYTP_ATTR_CAT_ACCESS', 'Picklist', 'BYTP_PL_GTR', 30, 'Garantie de Temps de Rétablissement'),
    'BYTP_ATTR_DOWNLOAD': ('Débit descendant', 'BYTP_ATTR_CAT_ACCESS', 'Picklist', 'BYTP_PL_DOWNLOAD', 40, 'Débit descendant'),
    'BYTP_ATTR_UPLOAD': ('Débit montant', 'BYTP_ATTR_CAT_ACCESS', 'Picklist', 'BYTP_PL_UPLOAD', 50, 'Débit montant'),
    'BYTP_ATTR_ACCESS_ROLE': ('Rôle de l\'accès', 'BYTP_ATTR_CAT_ACCESS', 'Picklist', 'BYTP_PL_ACCESS_ROLE', 60, 'Accès principal ou de secours'),
    'BYTP_ATTR_PARTNER_NETWORK': ('Réseau partenaire', 'BYTP_ATTR_CAT_ACCESS', 'Picklist', 'BYTP_PL_PARTNER', 70, 'Opérateur de collecte (retour éligibilité)'),
    'BYTP_ATTR_ELIG_REF': ('Référence éligibilité', 'BYTP_ATTR_CAT_ACCESS', 'Text', None, 80, 'Référence du test d\'éligibilité'),
    'BYTP_ATTR_VOICE_CHANNELS': ('Nombre de canaux voix', 'BYTP_ATTR_CAT_FIXED_SVC', 'Number', None, 10, 'Canaux voix du Trunk SIP'),
    'BYTP_ATTR_VOICE_LINES': ('Nombre de lignes', 'BYTP_ATTR_CAT_FIXED_SVC', 'Number', None, 20, 'Lignes fixes IP'),
    'BYTP_ATTR_VOICE_PACK': ('Formule téléphonie', 'BYTP_ATTR_CAT_FIXED_SVC', 'Picklist', 'BYTP_PL_VOICE_PACK', 30, 'Pack Pro Fixe Mini ou Maxi'),
    'BYTP_ATTR_COS': ('Classe de service', 'BYTP_ATTR_CAT_FIXED_SVC', 'Picklist', 'BYTP_PL_COS', 40, 'Classe de service réseau'),
    'BYTP_ATTR_CSP': ('Fournisseur Cloud', 'BYTP_ATTR_CAT_FIXED_SVC', 'Picklist', 'BYTP_PL_CSP', 50, 'Cloud Service Provider'),
    'BYTP_ATTR_TOPOLOGY': ('Topologie', 'BYTP_ATTR_CAT_FIXED_SVC', 'Picklist', 'BYTP_PL_TOPOLOGY', 60, 'Topologie LAN2LAN'),
}
for code, (name, cat, vt, pl, seq, desc) in ATTRS.items():
    rec = {'Name': name, N + 'Code__c': code, N + 'AttributeCategoryId__c': reg[cat], N + 'ValueType__c': vt,
           N + 'ActiveFlg__c': True, N + 'Configurable__c': True, N + 'Filterable__c': True, N + 'IsCloneable__c': True,
           N + 'DisplaySequence__c': seq, N + 'Description__c': desc, N + 'ShouldIncludeInTrimMode__c': True, N + 'GlobalKey__c': gk()}
    if pl:
        rec[N + 'PicklistId__c'] = reg[pl]
    reg[code] = get_or_create(N + 'Attribute__c', f"{N}Code__c='{code}'", rec, code)
print('A2 attributes done')

# ---------- A3 object types ----------
base = q1(f"SELECT Id, {N}RootObjectClassId__c FROM {N}ObjectClass__c WHERE Name='Base Product Spec Object Type' AND {N}ObjectApiName__c='Product2' LIMIT 1")
for name, code in [('BYTP Fixed Access Spec', 'BYTP_OT_ACCESS'), ('BYTP Fixed Offer Spec', 'BYTP_OT_FIXED_OFFER')]:
    reg[code] = get_or_create(N + 'ObjectClass__c', f"Name='{name}'", {
        'Name': name, N + 'ObjectApiName__c': 'Product2', N + 'ParentObjectClassId__c': base['Id'],
        N + 'RootObjectClassId__c': base[N + 'RootObjectClassId__c'], N + 'IsActive__c': True, N + 'LifecycleStatus__c': 'Draft',
        N + 'VersionLabel__c': 'V1', N + 'GlobalKey__c': gk(), N + 'GlobalGroupKey__c': gk()}, code)
print('A3 object types done')

json.dump(reg, open('reg_a.json', 'w'), indent=1)
print(len(reg), 'registry entries')
