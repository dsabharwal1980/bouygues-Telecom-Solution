"""Phase B1-B4 – mobile products, structure, attributes, prices."""
from lib import *

FR_EU = 'Illimités France & Europe'
# code, name, data FR, roaming data, zone, intl, network, anti-overage, prices {term: MRC}
PLANS = [
    ('5GO', '5 Go', '5 Go', '5 Go France & Europe (enveloppe partagée)', 'Europe', 'Aucun', '4G', False, {'1 Year': 12, '2 Years': 14, '3 Years': 13},
     'Pour des besoins ponctuels en France et en Europe. Appels, SMS et MMS illimités en France et Europe. 5 Go en France et Europe. Option 5G à 2 € HT/mois. Compatible option Anti-Spam.'),
    ('50GO', '50 Go', '50 Go', '50 Go France & Europe (enveloppe partagée)', 'Europe', 'Aucun', '4G', False, {'1 Year': 22, '2 Years': 30, '3 Years': 27},
     'Pour travailler régulièrement en mobilité. Appels, SMS et MMS illimités en France et Europe. 50 Go en France et Europe. Option 5G à 2 € HT/mois. Compatible option Anti-Spam.'),
    ('100GO', '100 Go', '100 Go', '100 Go France & Europe (enveloppe partagée)', 'Europe', 'Aucun', '5G', False, {'1 Year': 25, '2 Years': 37, '3 Years': 33},
     'Pour un usage data quotidien et intensif. Forfait 5G. Appels, SMS et MMS illimités en France et Europe. 100 Go en France et Europe. Compatible option Anti-Spam.'),
    ('ILLIMITE', 'Illimité', 'Illimité', '75 Go Europe + Zone Business 1 (Amérique du Nord)', 'Europe + Zone Business 1', 'Aucun', '5G', False, {'1 Year': 42, '2 Years': 54, '3 Years': 50},
     'Pour un usage illimité en France et Europe. Forfait 5G. Appels, SMS et MMS illimités en France et Europe. Data illimitée en France + 75 Go en Europe et Zone Business 1. Option 2e SIM avec 15 Go à 2,09 € HT/mois.'),
    ('MONDE', 'Monde Idéal', 'Illimité', '50 Go dans 180 destinations', 'Monde (180 destinations)', '5 h d\'appels + SMS/MMS illimités vers 136 destinations', '5G', True, {'1 Year': 69, '2 Years': 81, '3 Years': 77},
     'Pour étendre vos communications à l\'échelle mondiale. Forfait 5G. Appels, SMS et MMS illimités en France et Europe. 5 h d\'appels, SMS et MMS illimités dans 136 destinations. Data illimitée en France et 50 Go dans 180 destinations. Débit réduit pour éviter le hors-forfait.'),
]
SE_PLANS = [  # no-commitment
    ('5GO', '5 Go', '5 Go', '5 Go Europe & DOM', 5.99),
    ('120GO', '120 Go', '120 Go', '20 Go Europe & DOM', 9.99),
    ('200GO', '200 Go', '200 Go', '30 Go Europe & DOM', 9.99),
]
OPTIONS = [
    ('BYTP_OPT_5G', 'Option 5G', 2.00, 'Accès au réseau 5G Bouygues Telecom – 2 € HT/mois/ligne, option engageante, équipement compatible requis.'),
    ('BYTP_OPT_ANTISPAM', 'Option Anti-Spam', 1.00, 'Détection et alerte des appels indésirables ou frauduleux (VoLTE/VoWiFi) – 1 € HT/mois/ligne sans engagement.'),
    ('BYTP_OPT_2NDSIM15GO', 'Option 2e SIM + 15 Go', 2.09, 'Deuxième carte SIM avec 15 Go supplémentaires – 2,09 € HT/mois (forfait Illimité).'),
]
OPT_BY_PLAN = {'5GO': ['BYTP_OPT_5G', 'BYTP_OPT_ANTISPAM'], '50GO': ['BYTP_OPT_5G', 'BYTP_OPT_ANTISPAM'],
               '100GO': ['BYTP_OPT_ANTISPAM'], 'ILLIMITE': ['BYTP_OPT_ANTISPAM', 'BYTP_OPT_2NDSIM15GO'],
               'MONDE': ['BYTP_OPT_ANTISPAM'], 'SE': ['BYTP_OPT_ANTISPAM']}
# code, name, make, model, colors, storages, OTC
PHONES = [
    ('BYTP_HS_IPHONE18PRO', 'Apple iPhone 18 Pro', 'Apple', 'iPhone 18 Pro', ['Black', 'Silver', 'Blue'], ['256', '512'], 99),
    ('BYTP_HS_IPHONE17PRO', 'Apple iPhone 17 Pro', 'Apple', 'iPhone 17 Pro', ['Silver', 'Blue', 'Black'], ['256', '512'], 611),
    ('BYTP_HS_IPHONE17', 'Apple iPhone 17', 'Apple', 'iPhone 17', ['Black', 'White', 'Blue', 'Green', 'Purple'], ['256', '512'], 1),
    ('BYTP_HS_GS26EE', 'Samsung Galaxy S26 Entreprise Edition', 'Samsung', 'Galaxy S26 Entreprise Edition', ['Black', 'Silver', 'Blue'], ['128', '256'], 382),
    ('BYTP_HS_GS25ULTRA', 'Samsung Galaxy S25 Ultra', 'Samsung', 'Galaxy S25 Ultra', ['Black', 'Grey', 'Silver', 'Blue'], ['256', '512'], 785),
    ('BYTP_HS_PIXEL10A', 'Google Pixel 10a', 'Google', 'Pixel 10a', ['Black', 'White', 'Purple'], ['128', '256'], 1),
]
SIM, SVC, NUM, ROAM, INTL = 'VPL_OFFERING_SIM_CARD', 'VPL_OFFERING_MOBILE_SERVICES', 'VPL_OFFERING_PHONE_NUMBER', 'VPL_OFFERING_ROAMING', 'VPL_OFFERING_INTERNATIONAL_CALLLS'


def plan_attrs(code, data, roam, zone, intl, net, anti, terms, default_term, priority=True, termination=None):
    assign(code, 'VEPC_ATTR_CONTRACT_TERM', value=default_term, allowed=terms, required=True, seq=10, label='Durée d\'engagement')
    assign(code, 'VPL_ATTR_DATA', value=data, readonly=True, seq=20, label='Data France')
    assign(code, 'VPL_ATTR_VOICE', value=FR_EU, readonly=True, seq=30, label='Appels')
    assign(code, 'VPL_ATTR_SMS', value=FR_EU, readonly=True, seq=40, label='SMS')
    assign(code, 'VPL_ATTR_MMS', value=FR_EU, readonly=True, seq=50, label='MMS')
    assign(code, 'BYTP_ATTR_ROAMING_DATA', value=roam, readonly=True, seq=60)
    assign(code, 'BYTP_ATTR_ROAMING_ZONE', value=zone, allowed=[zone], readonly=True, seq=70)
    assign(code, 'BYTP_ATTR_INTL_VOICE', value=intl, readonly=True, seq=80)
    assign(code, 'BYTP_ATTR_NETWORK', value=net, readonly=True, seq=90)
    assign(code, 'BYTP_ATTR_ANTI_OVERAGE', value=anti, readonly=True, seq=100)
    if priority:
        assign(code, 'BYTP_ATTR_PRIORITY_ACCESS', value=True, readonly=True, seq=110)
    if termination:
        assign(code, 'BYTP_ATTR_TERMINATION_FEE', value=termination, readonly=True, seq=120)


def mobile_children(code, opt_group, intl_included=False):
    pci(code, SIM, 10, 1, 1, 1)
    pci(code, SVC, 20, 1, 1, 1)
    pci(code, NUM, 30, 1, 1, 1)
    pci(code, ROAM, 40, 1, 1, 1)
    if intl_included is not None:
        pci(code, INTL, 50, 1 if intl_included else 0, 1, 1 if intl_included else 0)
    pci(code, opt_group, 60, 0, 1, 0, virtual=True)
    # included services: SIM activation fee, roaming / international at 0 for this offer
    price(SIM, 10.0, 'OT_STD_PRC', offer=code, override=True)
    price(ROAM, 0.0, 'REC_MNTH_STD_PRC', offer=code, override=True)
    if intl_included is not None:
        price(INTL, 0.0, 'REC_MNTH_STD_PRC', offer=code, override=True)


# ---- options + option groups ----
for code, name, mrc, desc in OPTIONS:
    product(code, name, ot='supp', ptype='Service', desc=desc)
    price(code, mrc)
groups = {}
for k in ['5GO', '50GO', '100GO', 'ILLIMITE', 'MONDE', 'SE']:
    g = f'BYTP_MOB_OPTIONS_{k}'
    label = 'Options Forfait Pro sans engagement' if k == 'SE' else f'Options Forfait Pro 5G {dict((p[0], p[1]) for p in PLANS).get(k, k)}'
    product(g, label, ot='base', family='None', orderable=False, desc='Virtual Product - ' + label)
    price(g, 0.0)
    for i, o in enumerate(OPT_BY_PLAN[k]):
        pci(g, o, (i + 1) * 10, 0, 1, 0)
    groups[k] = g
print('options done')

# ---- committed plans ----
for k, label, data, roam, zone, intl, net, anti, prices, desc in PLANS:
    code = f'BYTP_MOB_PLAN_{k}'
    product(code, f'Forfait Pro 5G {label}', ot='plan', ptype='Plan', configurable=True, desc=desc)
    plan_attrs(code, data, roam, zone, intl, net, anti, ['1 Year', '2 Years', '3 Years'], '1 Year')
    mobile_children(code, groups[k], intl_included=(k == 'MONDE'))
    price(code, float(prices['1 Year']))
print('plans done')

# ---- no-commitment plans ----
for k, label, data, roam, mrc in SE_PLANS:
    code = f'BYTP_MOB_SE_{k}'
    product(code, f'Forfait Pro sans engagement {label}', ot='plan', ptype='Plan', configurable=True,
            desc=f'Forfait mobile pro sans engagement. {data} France et {roam}. Appels, SMS/MMS illimités France et Europe. '
                 'Offre réservée aux nouveaux clients Bouygues Telecom Pro, 9 lignes maximum par entreprise, valable du 01/12/26 au 20/12/26. '
                 'Frais d\'activation SIM 10 € HT, frais de résiliation 30 € HT/ligne.')
    plan_attrs(code, data, roam, 'Europe & DOM', 'Aucun', '4G', False, ['Month-to-Month'], 'Month-to-Month', priority=False,
               termination='30 € HT/ligne')
    mobile_children(code, groups['SE'], intl_included=None)
    price(code, mrc)
print('no-commitment done')

# ---- phones + device group ----
product('BYTP_MOB_PICKDEVICE', 'Choisissez votre smartphone', ot='base', family='None', orderable=False,
        desc='Virtual Product - Choisissez votre smartphone')
price('BYTP_MOB_PICKDEVICE', 0.0, 'OT_STD_PRC')
for i, (code, name, make, model, colors, storages, otc) in enumerate(PHONES):
    product(code, name, spec='Offer', subtype='Simple', ot='handset', ptype='Handset',
            desc=f'{name} – prix à partir de {otc} € HT avec le forfait Pro 5G Illimité 24 mois. Garantie 5 ans, remplacement en 24h en cas de panne.')
    assign(code, 'VPL_ATTR_HANDSET_MAKE', value=make, allowed=[make], readonly=True, seq=10)
    assign(code, 'VPL_ATTR_HANDSET_MODEL', value=model, allowed=[model], readonly=True, seq=20)
    assign(code, 'VPL_PICKLIST_HANDSET_COLOR', value=colors[0], allowed=colors, required=True, seq=30)
    assign(code, 'VPL_ATTR_HANDSET_STORAGE_CAPACITY', value=storages[0], allowed=storages, required=True, seq=40)
    assign(code, 'BYTP_ATTR_WARRANTY', value='Garantie 5 ans – remplacement 24h', readonly=True, seq=50)
    price(code, float(otc), 'OT_STD_PRC')
    pci('BYTP_MOB_PICKDEVICE', code, (i + 1) * 10, 0, 1, 0)
print('phones done')

# ---- bundles ----
for k, label, *_ in PLANS:
    code = f'BYTP_MOB_BNDL_{k}'
    product(code, f'Forfait Pro 5G {label} + Smartphone', subtype='Bundle', ot='base', family='Mobile',
            desc=f'Forfait Pro 5G {label} avec smartphone – engagement 24 ou 36 mois. Smartphone garanti 5 ans, remplacé en 24h en cas de panne.')
    pci(code, f'BYTP_MOB_PLAN_{k}', 10, 1, 1, 1)
    pci(code, 'BYTP_MOB_PICKDEVICE', 20, 1, 1, 1, virtual=True)
    price(code, 0.0)
print('bundles done')

# ---- price book entries for every product touched ----
for key in list(REG):
    if key.startswith('P:BYTP_'):
        pbe(key[2:])
print('B1-B4 complete')
