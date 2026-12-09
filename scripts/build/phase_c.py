"""Phase C – fixed catalog (Fixe → Internet / Voix / Réseau), Accès, options, pricing, rules."""
from lib import *
import hashlib

OT['access'] = REG.get('OT:access') or q1(f"SELECT Id FROM {N}ObjectClass__c WHERE Name='BYTP Fixed Access Spec'")['Id']
OT['fixed'] = REG.get('OT:fixed') or q1(f"SELECT Id FROM {N}ObjectClass__c WHERE Name='BYTP Fixed Offer Spec'")['Id']
TECH = ['Fibre Dédiée (FTTO)', 'Fibre Entreprise (FTTH)', 'Fibre Garantie (FTTE)', 'Routeur 4G', 'ADSL', 'SDSL']
FTTO, FTTH, FTTE, R4G, ADSL, SDSL = TECH
FIBRES = [FTTO, FTTE, FTTH]
TECH_FIELD = 'Bouygues Access Details:BYTP_ATTR_CAT_ACCESS.Technologie:BYTP_ATTR_TECHNOLOGY'
ESM_SITE = {'ESM_MRO_AllowCrossRecipient__c': False, 'ESM_MRO_EnforcementStage__c': 'Both'}

# ---------- C1 catalogs ----------
def catalog(name, code, desc, root=True):
    key = 'CAT:' + name
    if key in REG:
        return REG[key]
    REG[key] = get_or_create(N + 'Catalog__c', f"{N}CatalogCode__c='{code}'", {
        'Name': name, N + 'CatalogCode__c': code, N + 'Description__c': desc, N + 'DefaultPriceListId__c': PRICELIST,
        N + 'IsActive__c': True, N + 'IsCatalogRoot__c': root, N + 'StartDateTime__c': NOW, N + 'GlobalKey__c': gk()}, code)
    save(); return REG[key]


def catrel(parent, child, seq):
    key = f'CATREL:{parent}>{child}'
    if key in REG:
        return
    REG[key] = create(N + 'CatalogRelationship__c', {'Name': f'{parent} to {child}'[:80], N + 'ParentCatalogId__c': catalog_id(parent),
                      N + 'ChildCatalogId__c': catalog_id(child), N + 'SequenceNumber__c': seq}, key); save()


catalog('Fixe', 'BYTP_CAT_FIXE', 'Bouygues Telecom Pro – Catalogue Fixe (N1) : Internet, Voix, Réseau')
catalog('Internet Pro', 'BYTP_CAT_FIXE_INTERNET', 'Bouygues Telecom Pro – Offres Internet (N2)', root=False)
catalog('Voix Pro', 'BYTP_CAT_FIXE_VOIX', 'Bouygues Telecom Pro – Offres Voix (N2)', root=False)
catalog('Réseau Pro', 'BYTP_CAT_FIXE_RESEAU', 'Bouygues Telecom Pro – Offres Réseau (N2)', root=False)
catrel('Enterprise Catalog', 'Fixe', 140)
catrel('Fixe', 'Internet Pro', 10)
catrel('Fixe', 'Voix Pro', 20)
catrel('Fixe', 'Réseau Pro', 30)
print('C1 catalogs done')

# ---------- object-type attribute assignments ----------
for i, a in enumerate(['BYTP_ATTR_TECHNOLOGY', 'BYTP_ATTR_LINK_TYPE', 'BYTP_ATTR_GTR', 'BYTP_ATTR_DOWNLOAD', 'BYTP_ATTR_UPLOAD',
                       'BYTP_ATTR_ACCESS_ROLE', 'BYTP_ATTR_PARTNER_NETWORK', 'BYTP_ATTR_ELIG_REF']):
    assign(OT['access'], a, objtype='ObjectClass', seq=(i + 1) * 10, required=a in ('BYTP_ATTR_TECHNOLOGY', 'BYTP_ATTR_DOWNLOAD'))
assign(OT['fixed'], 'BYTP_ATTR_TECHNOLOGY', objtype='ObjectClass', seq=10, required=True)
assign(OT['fixed'], 'VEPC_ATTR_CONTRACT_TERM', objtype='ObjectClass', seq=20, required=True)

# ---------- Accès ----------
product('BYTP_FIX_ACCESS', 'Accès', spec='Product', ot=OT['access'], family='Fixed', ptype='None', configurable=True,
        desc='Accès fixe du site (produit partagé). Ajouté automatiquement par site lorsqu\'une offre fixe le requiert. '
             'Liaison Standard (ADSL, FTTH, 4G) ou Garantie (SDSL, FTTO/FTTE).')
assign('BYTP_FIX_ACCESS', 'BYTP_ATTR_TECHNOLOGY', value=FTTH, allowed=TECH, required=True, seq=10)
assign('BYTP_FIX_ACCESS', 'BYTP_ATTR_LINK_TYPE', value='Standard', readonly=True, seq=20)
assign('BYTP_FIX_ACCESS', 'BYTP_ATTR_GTR', value='Aucune', seq=30)
assign('BYTP_FIX_ACCESS', 'BYTP_ATTR_DOWNLOAD', value='1 Gb', required=True, seq=40)
assign('BYTP_FIX_ACCESS', 'BYTP_ATTR_UPLOAD', value='500 Mb', seq=50)
assign('BYTP_FIX_ACCESS', 'BYTP_ATTR_ACCESS_ROLE', value='Principal', seq=60)
assign('BYTP_FIX_ACCESS', 'BYTP_ATTR_PARTNER_NETWORK', value='Bouygues Telecom', seq=70)
assign('BYTP_FIX_ACCESS', 'BYTP_ATTR_ELIG_REF', hidden=True, seq=80)
price('BYTP_FIX_ACCESS', 0.0)
print('Accès done')

# ---------- options ----------
OPTS = {  # code: (name, amount, var, desc)
    'BYTP_FIX_OPT_INSTALL': ('Installation sur site', 299.0, 'OT_STD_PRC', 'Un technicien installe et configure la box sur site (jusqu\'à 5 postes) – 299 € HT.'),
    'BYTP_FIX_OPT_EXPRESS_FIBRE': ('Activation Express', 50.0, 'OT_STD_PRC', 'Connexion 4G activable en attendant la fibre – 50 € HT.'),
    'BYTP_FIX_OPT_EXPRESS_EVOL': ('Activation Express 5 jours', 99.0, 'OT_STD_PRC', 'Activation des services via le réseau 5G sans attendre le déploiement fibre – 99 € HT.'),
    'BYTP_FIX_OPT_8GBPS': ('Ultra haut débit 8 Gbps', 10.0, 'REC_MNTH_STD_PRC', 'Débit jusqu\'à 8 Gbps (XGS-PON), GTR 10h incluse – 10 € HT/mois.'),
    'BYTP_FIX_OPT_SAV': ('SAV Proactif', 21.65, 'REC_MNTH_STD_PRC', 'Supervision et appel proactif par le support – 21,65 € HT/mois/accès.'),
    'BYTP_FIX_OPT_ASSIST': ('Assistance pro 24/7', 14.90, 'REC_MNTH_STD_PRC', 'Passez en priorité et bénéficiez de l\'aide d\'un expert technique – 14,90 € HT/mois.'),
    'BYTP_FIX_OPT_LIGNE': ('Ligne supplémentaire', 9.99, 'REC_MNTH_STD_PRC', 'Ligne fixe ou mobile supplémentaire – 9,99 € HT/mois, engagement 12 mois.'),
    'BYTP_FIX_OPT_STANDARD_IA': ('Option Mon Standard Intelligent', 25.0, 'REC_MNTH_STD_PRC', 'Standard téléphonique IA qui décroche et répond aux appels – 25 € HT/mois.'),
    'BYTP_FIX_OPT_GTR4H': ('GTR 4h SD-WAN', 0.0, 'REC_MNTH_STD_PRC', 'Garantie de Temps de Rétablissement 4h ouvrées sur équipement SD-WAN – prix sur devis.'),
}
for c, (n, amt, var, d) in OPTS.items():
    product(c, n, ot='supp', family='Fixed', ptype='Service', orderable=False, desc=d)
    price(c, amt, var, display='Sur devis' if amt == 0 else None)
assign('BYTP_FIX_OPT_8GBPS', 'BYTP_ATTR_DOWNLOAD', value='8 Gb', allowed=['8 Gb'], readonly=True, seq=10)
assign('BYTP_FIX_OPT_8GBPS', 'BYTP_ATTR_GTR', value='10h ouvrées', allowed=['10h ouvrées'], readonly=True, seq=20)
assign('BYTP_FIX_OPT_GTR4H', 'BYTP_ATTR_GTR', value='4h ouvrées', allowed=['4h ouvrées'], readonly=True, seq=10)

product('BYTP_FIX_FEE_GESTION', 'Contribution aux frais de gestion', ot='supp', family='Fixed', ptype='Service', orderable=False,
        desc='Contribution aux frais de gestion : 5 % du prix du Pack Pro Fixe.')
price('BYTP_FIX_FEE_GESTION', 0.0)
print('options done')

# ---------- commercial offers ----------
# code: (name, catalog, techs, default tech, terms, default term, MRC, OTC setup, options, desc, needs_access)
Q = None  # priced on quote
OFFERS = {
    'BYTP_FIX_INT_FTTO': ('Service Internet sur Fibre Dédiée', 'Internet Pro', [FTTO], FTTO, ['1 Year', '3 Years'], '3 Years', Q, None, ['BYTP_FIX_OPT_SAV'],
                          'Internet sur liaison garantie Fibre Dédiée (FTTO), débit garanti, GTR 4h ouvrées. Prix sur devis.', True),
    'BYTP_FIX_INT_FTTH': ('Internet sur Fibre Entreprise', 'Internet Pro', [FTTH], FTTH, ['1 Year'], '1 Year', 34.99, 50.0, ['BYTP_FIX_OPT_INSTALL', 'BYTP_FIX_OPT_SAV'],
                          'Internet sur fibre mutualisée (FTTH, liaison Standard). Tarif public Box Pro Fibre : 34,99 € HT/mois, frais d\'accès 50 € HT, engagement 12 mois.', True),
    'BYTP_FIX_INT_FTTE': ('Internet sur Fibre Garantie', 'Internet Pro', [FTTE], FTTE, ['1 Year'], '1 Year', 59.99, None, ['BYTP_FIX_OPT_INSTALL', 'BYTP_FIX_OPT_SAV'],
                          'Internet fibre avec GTR 10h incluse (XGS-PON 8 Gbps). Tarif public Box Pro Évolutive 49,99 € + Ultra haut débit 8 Gbps 10 € HT/mois.', True),
    'BYTP_FIX_INT_4G': ('Internet sur Routeur 4G', 'Internet Pro', [R4G], R4G, ['1 Year', '3 Years'], '1 Year', Q, None, ['BYTP_FIX_OPT_SAV'],
                        'Accès internet via routeur 4G/5G sur le réseau mobile Bouygues Telecom (liaison Standard). Prix sur devis.', True),
    'BYTP_FIX_INT_ADSL': ('Internet sur ADSL', 'Internet Pro', [ADSL], ADSL, ['1 Year', '3 Years'], '3 Years', Q, None, ['BYTP_FIX_OPT_SAV'],
                          'Internet sur liaison ADSL (liaison Standard). Prix sur devis.', True),
    'BYTP_FIX_INT_SDSL': ('Internet sur SDSL', 'Internet Pro', [SDSL], SDSL, ['1 Year', '3 Years'], '3 Years', Q, None, ['BYTP_FIX_OPT_SAV'],
                          'Internet sur liaison garantie SDSL, débit symétrique garanti, GTR 4h ouvrées. Prix sur devis.', True),
    'BYTP_FIX_BOXPRO_FIBRE': ('Box Pro Fibre', 'Internet Pro', [FTTH], FTTH, ['1 Year'], '1 Year', 34.99, 50.0,
                              ['BYTP_FIX_OPT_EXPRESS_FIBRE', 'BYTP_FIX_OPT_INSTALL', 'BYTP_FIX_OPT_LIGNE', 'BYTP_FIX_OPT_ASSIST', 'BYTP_FIX_OPT_SAV'],
                              'Box Pro Fibre dès 34,99 € HT/mois, engagement 12 mois. Location du modem-routeur comprise, connexion de secours 4G intégrée. Frais d\'accès 50 € HT (offerts pour une première souscription). Frais de résiliation 50 € HT.', True),
    'BYTP_FIX_BOXPRO_EVOL': ('Box Pro Évolutive', 'Internet Pro', [FTTH], FTTH, ['1 Year'], '1 Year', 49.99, None,
                             ['BYTP_FIX_OPT_8GBPS', 'BYTP_FIX_OPT_EXPRESS_EVOL', 'BYTP_FIX_OPT_INSTALL', 'BYTP_FIX_OPT_LIGNE', 'BYTP_FIX_OPT_ASSIST', 'BYTP_FIX_OPT_STANDARD_IA'],
                             'Box Pro Évolutive dès 49,99 € HT/mois, engagement 12 mois. Options : Ultra haut débit 8 Gbps, Activation Express, cybersécurité, standard IA. Frais de résiliation 100 € HT.', True),
    'BYTP_FIX_BFLEX_FIBRE': ('BFLEX sur Fibre', 'Voix Pro', FIBRES, FTTO, ['1 Year', '3 Years'], '3 Years', 9.90, None, ['BYTP_FIX_OPT_STANDARD_IA'],
                             'Lignes fixes IP sur accès fibre. Prix par ligne selon formule : Mini 9,90 € / Maxi 19,90 € HT/mois (tarifs Pack Pro Fixe).', True),
    'BYTP_FIX_BFLEX_ADSL': ('BFLEX sur ADSL', 'Voix Pro', [ADSL], ADSL, ['1 Year', '3 Years'], '3 Years', 9.90, None, ['BYTP_FIX_OPT_STANDARD_IA'],
                            'Lignes fixes IP sur accès ADSL. Prix par ligne : Mini 9,90 € / Maxi 19,90 € HT/mois.', True),
    'BYTP_FIX_BFLEX_SDSL': ('BFLEX sur SDSL', 'Voix Pro', [SDSL], SDSL, ['1 Year', '3 Years'], '3 Years', 9.90, None, ['BYTP_FIX_OPT_STANDARD_IA'],
                            'Lignes fixes IP sur accès SDSL. Prix par ligne : Mini 9,90 € / Maxi 19,90 € HT/mois.', True),
    'BYTP_FIX_BSIP_FIBRE': ('BSIP sur Fibre', 'Voix Pro', FIBRES, FTTO, ['1 Year', '3 Years'], '3 Years', 9.90, None, [],
                            'Trunk SIP pour PABX sur accès fibre. Prix par canal voix : 9,90 € HT/mois (tarif Pack Pro Fixe Mini).', True),
    'BYTP_FIX_BSIP_ADSL': ('BSIP sur ADSL', 'Voix Pro', [ADSL], ADSL, ['1 Year', '3 Years'], '3 Years', 9.90, None, [],
                           'Trunk SIP pour PABX sur accès ADSL. Prix par canal voix : 9,90 € HT/mois.', True),
    'BYTP_FIX_BSIP_SDSL': ('BSIP sur SDSL', 'Voix Pro', [SDSL], SDSL, ['1 Year', '3 Years'], '3 Years', 9.90, None, [],
                           'Trunk SIP pour PABX sur accès SDSL. Prix par canal voix : 9,90 € HT/mois.', True),
    'BYTP_FIX_PACK_MINI': ('Pack Pro Fixe Mini', 'Voix Pro', [FTTH], FTTH, ['1 Year'], '1 Year', 9.90, None, ['BYTP_FIX_OPT_STANDARD_IA'],
                           'Pack Pro Fixe Mini 9,90 € HT/mois + contribution aux frais de gestion 5 % (0,50 €) = 10,40 € HT/mois.', True),
    'BYTP_FIX_PACK_MAXI': ('Pack Pro Fixe Maxi', 'Voix Pro', [FTTH], FTTH, ['1 Year'], '1 Year', 19.90, None, ['BYTP_FIX_OPT_STANDARD_IA'],
                           'Pack Pro Fixe Maxi 19,90 € HT/mois + contribution aux frais de gestion 5 % (1,00 €) = 20,90 € HT/mois. Présentation du numéro, renvoi d\'appels, conférence, enregistrement d\'appel.', True),
    'BYTP_FIX_STANDARD_IA': ('Mon Standard Intelligent', 'Voix Pro', None, None, ['Month-to-Month'], 'Month-to-Month', 39.90, None, [],
                             'Standard téléphonique IA : confiez votre accueil téléphonique à l\'IA. Sans engagement, 39,90 € HT/mois.', False),
    'BYTP_FIX_LAN2LAN': ('LAN2LAN sur Fibre Dédiée', 'Réseau Pro', [FTTO], FTTO, ['1 Year', '3 Years'], '3 Years', Q, None, ['BYTP_FIX_OPT_SAV'],
                         'Interconnexion de sites sur liaisons garanties Fibre Dédiée (point à point ou any to any). Prix sur devis.', True),
    'BYTP_FIX_VPN_MPLS': ('VPN MPLS sur Fibre', 'Réseau Pro', FIBRES, FTTO, ['1 Year', '3 Years'], '3 Years', Q, None, ['BYTP_FIX_OPT_SAV'],
                          'Réseau privé virtuel MPLS interconnectant les sites du client. Prix sur devis.', True),
    'BYTP_FIX_CLOUD_CONNECT': ('Cloud Connect', 'Réseau Pro', None, None, ['1 Year', '3 Years'], '3 Years', Q, None, [],
                               'Accès dédié à un Cloud Service Provider via le VPN MPLS Bouygues Telecom (nécessite un VPN MPLS et une étude d\'éligibilité). Prix sur devis.', False),
    'BYTP_FIX_SDWAN': ('B SDWAN', 'Réseau Pro', [FTTO, FTTE, FTTH, ADSL, SDSL], FTTO, ['1 Year', '3 Years'], '3 Years', Q, None, ['BYTP_FIX_OPT_GTR4H'],
                       'SD-WAN Bouygues Telecom. Accès principal FTTO, FTTE, FTTH ou DSL ; accès de secours FTTH, routeur 4G/5G ou DSL. Prix sur devis.', True),
}
for i, (c, (n, cat, techs, dtech, terms, dterm, mrc, otc, opts, d, needs)) in enumerate(OFFERS.items()):
    product(c, n, ot=OT['fixed'], family='Fixed', configurable=True, desc=d)
    if techs:
        assign(c, 'BYTP_ATTR_TECHNOLOGY', value=dtech, allowed=techs, required=True, readonly=len(techs) == 1, seq=10)
    assign(c, 'VEPC_ATTR_CONTRACT_TERM', value=dterm, allowed=terms, required=True, readonly=len(terms) == 1, seq=20, label='Contract Term')
    if mrc is None:
        price(c, 0.0, display='Sur devis')
    else:
        price(c, float(mrc))
    if otc:
        price(c, float(otc), 'OT_STD_PRC')
    if opts:
        g = c.replace('BYTP_FIX_', 'BYTP_FIX_OPTIONS_')
        product(g, f'Options {n}', ot='base', family='None', orderable=False, desc=f'Virtual Product - Options {n}')
        price(g, 0.0)
        for j, o in enumerate(opts):
            pci(g, o, (j + 1) * 10, 0, 1, 0)
        pci(c, g, 20, 0, 1, 0, virtual=True)
    cpr(cat, c, 100 + i * 10)
# specific attributes
for c in ['BYTP_FIX_BFLEX_FIBRE', 'BYTP_FIX_BFLEX_ADSL', 'BYTP_FIX_BFLEX_SDSL']:
    assign(c, 'BYTP_ATTR_VOICE_PACK', value='Mini', required=True, seq=30)
    assign(c, 'BYTP_ATTR_VOICE_LINES', value=1, required=True, seq=40)
for c in ['BYTP_FIX_BSIP_FIBRE', 'BYTP_FIX_BSIP_ADSL', 'BYTP_FIX_BSIP_SDSL']:
    assign(c, 'BYTP_ATTR_VOICE_CHANNELS', value=2, required=True, seq=30)
for c in ['BYTP_FIX_VPN_MPLS', 'BYTP_FIX_LAN2LAN', 'BYTP_FIX_SDWAN', 'BYTP_FIX_CLOUD_CONNECT']:
    assign(c, 'BYTP_ATTR_COS', value='Standard', required=True, seq=30)
assign('BYTP_FIX_CLOUD_CONNECT', 'BYTP_ATTR_CSP', value='Microsoft Azure', required=True, seq=40)
assign('BYTP_FIX_LAN2LAN', 'BYTP_ATTR_TOPOLOGY', value='Point à point', required=True, seq=40)
assign('BYTP_FIX_BOXPRO_FIBRE', 'BYTP_ATTR_TERMINATION_FEE', value='50 € HT', readonly=True, seq=90)
assign('BYTP_FIX_BOXPRO_EVOL', 'BYTP_ATTR_TERMINATION_FEE', value='100 € HT', readonly=True, seq=90)
# management fee child on Packs (5 %)
for c, fee in [('BYTP_FIX_PACK_MINI', 0.50), ('BYTP_FIX_PACK_MAXI', 1.00)]:
    pci(c, 'BYTP_FIX_FEE_GESTION', 30, 1, 1, 1)
    price('BYTP_FIX_FEE_GESTION', fee, offer=c, override=True)
print('C2 offers done')

# ---------- BFLEX formula pricing (AttributePricingMatrix) ----------
vers = {r['Name']: r['Id'] for r in q(f"SELECT Id, Name FROM {N}CalculationMatrixVersion__c WHERE Name IN ('AttributePricingMatrix v9','AttributePricingMatrix v4')")}
for ver, vid in vers.items():
    for c in ['BYTP_FIX_BFLEX_FIBRE', 'BYTP_FIX_BFLEX_ADSL', 'BYTP_FIX_BFLEX_SDSL']:
        for f, p in [('Mini', '9.9'), ('Maxi', '19.9')]:
            inp = {'Characteristic Name': 'Formule téléphonie', 'Characteristic Value': f, 'Source Product Code': c, 'Source Product Name': OFFERS[c][0]}
            s = json.dumps(inp, ensure_ascii=False, separators=(',', ':'))
            key = f'CMR:{ver}:{s}'
            if key in REG: continue
            REG[key] = create(N + 'CalculationMatrixRow__c', {'Name': hashlib.md5(s.encode()).hexdigest(), N + 'CalculationMatrixVersionId__c': vid,
                              N + 'InputData__c': s, N + 'OutputData__c': json.dumps({'MRC': p, 'NRC': '0'}), N + 'StartDateTime__c': NOW, N + 'GlobalKey__c': gk()}, key)
            save()
print('C3 matrix done')

# ---------- promotions ----------
promotion('BYTP_PROMO_BOXPRO_FAS', 'Box Pro Fibre – Frais d\'accès offerts',
          'Frais d\'accès aux services de 50 € offerts pour toute première souscription d\'une Bbox Pro Fibre (01/12/26 – 20/12/26).',
          end='2026-12-20T23:59:59.000+0000')
it = promo_item('BYTP_PROMO_BOXPRO_FAS', 'BYTP_FIX_BOXPRO_FIBRE')
price('BYTP_FIX_BOXPRO_FIBRE', 100.0, 'OT_STD_PRC_ADJ_PCT', offer='BYTP_FIX_BOXPRO_FIBRE', promo=REG['PROMO:BYTP_PROMO_BOXPRO_FAS'],
      promo_item=it, adjust=True, pct=True, display='Frais d\'accès offerts')
cpr('Internet Pro', promo_code='BYTP_PROMO_BOXPRO_FAS', seq=500, name='Box Pro Fibre – Frais d\'accès offerts', end='2026-12-20T23:59:59.000+0000')
# R-F2: existing access on the same site -> setup fee waived (applied by the sales rep, not auto-applied)
pr = promotion('BYTP_PROMO_ACCES_EXISTANT', 'Frais d\'accès offerts – accès existant sur le site',
               'Lorsque le site dispose déjà d\'un accès de même technologie (devis, commande ou parc), les frais d\'accès du nouveau service ne sont pas refacturés.')
update(N + 'Promotion__c', pr, {N + 'EnableAutoApplyPromotion__c': False})
it = promo_item('BYTP_PROMO_ACCES_EXISTANT', 'BYTP_FIX_INT_FTTH')
price('BYTP_FIX_INT_FTTH', 100.0, 'OT_STD_PRC_ADJ_PCT', offer='BYTP_FIX_INT_FTTH', promo=pr, promo_item=it, adjust=True, pct=True, display='Frais d\'accès offerts')
cpr('Fixe', promo_code='BYTP_PROMO_ACCES_EXISTANT', seq=500, name='Frais d\'accès offerts – accès existant')
print('C4 promotions done')

# ---------- rules ----------
ACC = 'BYTP_FIX_ACCESS'
for c, (n, cat, techs, dtech, terms, dterm, mrc, otc, opts, d, needs) in OFFERS.items():
    if needs:
        # R-F1 relies on an Accès on the same site (auto-added if missing)
        prel(f'{n} relies on Accès (même site)', c, 'ReliesOn', related=ACC,
             esm=dict(ESM_SITE, ESM_MRO_IsMandatory__c='Yes', ESM_MRO_Direction__c='Child→Parent'),
             extra={N + 'ReverseMinQuantity__c': 0, N + 'ReverseMaxQuantity__c': 1})
        # R-F3 one instance of this offer per site access (no duplicate offer on the same site)
        update(N + 'ProductRelationship__c', REG[f'PREL:{n} relies on Accès (même site)'], {N + 'ReverseMinQuantity__c': 0, N + 'ReverseMaxQuantity__c': 1})
        # Accès technology follows the offer technology
        for t in techs:
            act = {'BYTP_ATTR_TECHNOLOGY': {'actionsList': [{'action': 'ASSIGN', 'value': t}], 'index': 0}}
            nm = f'{n} - Accès {t}'
            r = prel(nm, c, 'Modify Attributes', related=ACC, context='Cart', action=act)
            config_rule(nm, f'{n} en {t} : l\'accès du site est en {t}', r, [(TECH_FIELD, t)])
# R-F6 Cloud Connect requires VPN MPLS (enterprise-wide)
prel('Cloud Connect relies on VPN MPLS sur Fibre', 'BYTP_FIX_CLOUD_CONNECT', 'ReliesOn', related='BYTP_FIX_VPN_MPLS',
     esm={'ESM_MRO_IsMandatory__c': 'Yes', 'ESM_MRO_Direction__c': 'Child→Parent', 'ESM_MRO_EnforcementStage__c': 'Both', 'ESM_MRO_AllowCrossRecipient__c': True})
# R-F4 link type + GTR follow the access technology
LINK = {FTTO: ('Garantie', ['4h ouvrées']), FTTE: ('Garantie', ['4h ouvrées']), SDSL: ('Garantie', ['4h ouvrées']),
        FTTH: ('Standard', ['Aucune', '10h ouvrées']), ADSL: ('Standard', ['Aucune']), R4G: ('Standard', ['Aucune'])}
for t, (lt, gtrs) in LINK.items():
    acts = [{'action': 'ASSIGN', 'value': gtrs[0]}] + [{'action': 'CONSTRAIN', 'value': g, 'actionType': 'exclude'}
                                                        for g in ['Aucune', '10h ouvrées', '4h ouvrées'] if g not in gtrs]
    act = {'BYTP_ATTR_LINK_TYPE': {'actionsList': [{'action': 'ASSIGN', 'value': lt}], 'index': 0},
           'BYTP_ATTR_GTR': {'actionsList': acts, 'index': 1}}
    nm = f'Accès {t} - liaison {lt}'
    r = prel(nm, ACC, 'Modify Attributes', context='Bundle', action=act)
    config_rule(nm, f'Accès {t} : liaison {lt}, GTR {"/".join(gtrs)}', r, [(TECH_FIELD, t)])
print('C5 rules done')

for key in list(REG):
    if key.startswith('P:BYTP_FIX'):
        pbe(key[2:])
print('Phase C complete')
