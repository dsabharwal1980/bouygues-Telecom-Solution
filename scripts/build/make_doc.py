"""Build the Word design document from design/model.json + images."""
import json, os, csv, collections, datetime
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

D = '/workspace/Atlas/design'; IMG = os.path.join(D, 'img')
M = json.load(open(os.path.join(D, 'model.json')))
ST = json.load(open(os.path.join(D, 'test_status.json')))
P = {p['code']: p for p in M['products']}
NAVY = RGBColor(0x06, 0x2B, 0x3F); BLUE = RGBColor(0x00, 0x55, 0xA4)
doc = Document()
sec = doc.sections[0]; sec.left_margin = sec.right_margin = Cm(2); sec.top_margin = sec.bottom_margin = Cm(1.8)
st = doc.styles['Normal']; st.font.name = 'Calibri'; st.font.size = Pt(10)
for lvl, size in [(1, 16), (2, 13), (3, 11)]:
    h = doc.styles[f'Heading {lvl}']; h.font.name = 'Calibri'; h.font.size = Pt(size); h.font.color.rgb = NAVY if lvl < 3 else BLUE


def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr(); sh = OxmlElement('w:shd')
    sh.set(qn('w:val'), 'clear'); sh.set(qn('w:color'), 'auto'); sh.set(qn('w:fill'), hexcolor); tcPr.append(sh)


def table(headers, rows, widths=None, fs=8.5):
    t = doc.add_table(rows=1, cols=len(headers)); t.style = 'Table Grid'; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]; c.text = ''; r = c.paragraphs[0].add_run(str(h)); r.bold = True; r.font.size = Pt(fs); r.font.color.rgb = RGBColor(255, 255, 255); shade(c, '062B3F')
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ''; r = cells[i].paragraphs[0].add_run('' if v is None else str(v)); r.font.size = Pt(fs)
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths): row.cells[i].width = Cm(w)
    doc.add_paragraph()
    return t


def img(name, width=17, caption=None):
    doc.add_picture(os.path.join(IMG, name), width=Cm(width)); doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    if caption:
        p = doc.add_paragraph(caption); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.runs[0].italic = True; p.runs[0].font.size = Pt(8.5)


def para(text, bold=False, size=None):
    p = doc.add_paragraph(); r = p.add_run(text); r.bold = bold
    if size: r.font.size = Pt(size)
    return p


def bullets(items):
    for i in items: doc.add_paragraph(i, style='List Bullet')


def money(v):
    try: return f"€{float(v):,.2f}".replace('.00', '')
    except Exception: return v


# ---------------- cover ----------------
t = doc.add_paragraph(); t.alignment = WD_ALIGN_PARAGRAPH.LEFT
r = t.add_run('Bouygues Telecom Pro\nEnterprise Product Catalog – Product Model Design'); r.bold = True; r.font.size = Pt(24); r.font.color.rgb = NAVY
para('Mobile 5G, no-commitment plans, smartphones and fixed Internet / Voix / Réseau offers modeled in Communications Cloud EPC for the ESM (Enterprise Sales Management) journey.', size=11)
para(f'Version 1.0 · {datetime.date.today().strftime("%d %B %Y")} · As-built design (generated from the org)', size=9)
doc.add_page_break()

# 1 Document control
doc.add_heading('1. Document control', 1)
table(['Item', 'Value'], [['Org', 'salesforce-1zm7lm (Communications Cloud vlocity_cmt Winter 2027, OmniStudio, ESM enabled)'],
                          ['Price list', 'B2B Pricelist (EUR) – all new price entries, pricing elements and promotions'],
                          ['Record code prefix', 'BYTP_ (all new records)'], ['Source of values', 'Bouygues Telecom Pro public website and published Conditions Particulières (see Appendix C)'],
                          ['Status', 'Built, compiled for the B2B Pricelist and tested in the ESM cart'], ['Prepared by', 'MeshMesh'], ['Approvers', '(to be completed)']], [4, 13])
table(['Version', 'Date', 'Change'], [['1.0', datetime.date.today().isoformat(), 'Initial as-built design after build and test']], [2, 3, 12])

# 2 Executive summary
doc.add_heading('2. Executive summary', 1)
para('The Bouygues Telecom Pro mobile and fixed offers were modeled following EPC best practice and the patterns already used by the ESM journey in this org. '
     'Existing catalogs, object types, attributes, child services, decomposition and pricing matrices were reused wherever possible; new components were created only where nothing suitable existed.')
c = M['counts']
table(['Measure', 'Count'], [['Products (offers, products, options, phones, virtual groups)', c['products']], ['Catalog placements', c['catalog_items']],
                            ['Offer structure items (child items)', c['children']], ['Product attribute assignments', c['attributes']], ['Attributes used (reused + new)', c['attr_defs']],
                            ['Price list entries (incl. offer-specific overrides)', c['prices']], ['Pricing matrix rows (commitment, BFLEX, multi-line)', c['matrix_rows']],
                            ['Promotions', c['promotions']], ['Product relationships / rules', c['relationships']], ['Decomposition links (CFS / RFS)', c['decomposition']],
                            ['Attribute overrides (bundle context)', c['overrides']], ['Test scenarios executed', len(ST)]], [12, 5])
doc.add_heading('Key design decisions', 2)
bullets(['Mobile products are placed in the existing ESM sub-catalogs by type: SIM-only plans in Plans, plan + smartphone bundles in Plan with Device, phones in Handsets, options in Add On.',
         'Fixed offers follow the reference diagram: new Fixe (N1) catalog with Internet Pro, Voix Pro and Réseau Pro (N2), under Enterprise Catalog, with a shared Accès product per site.',
         'Commitment pricing (12 / 24 / 36 months) uses one plan per tier with the reused Contract Term attribute and the existing AttributePricingMatrix – the same pattern as Business Internet.',
         'The existing SIM Card, Mobile Services, Phone Number, Roaming and International Calls services are reused, so the existing order decomposition keeps working. They are priced at €0 inside the new offers (all-inclusive Bouygues prices) and the SIM activation fee is €10.',
         'Diagram rules are implemented with the org\'s ESM per-site "relies on" engine (validation, auto-link, cross-site option).',
         'Only real published Bouygues values are used. Enterprise offers without a public price are mapped to the closest public Pro price, or priced on the quote.'])
doc.add_heading('Open points', 2)
table(['#', 'Topic', 'Status', 'Next step'], [
    ['1', 'Multi-line discount (5/10/15/20 % from 3 lines)', 'Designed and built (BYTP table, procedure, pricing step) – not yet applied by the pricing engine', 'Pricing step parameter RangeFields not picked up from cache; investigate pricing plan caching. Interim: manual discount on the quote'],
    ['2', 'Same fixed offer twice on one site', 'Modeled (reverse max quantity = 1) – not enforced by the ESM relies-on engine', 'Extend ESM_MRO_Service to read ReverseMaxQuantity, or add a validation rule'],
    ['3', 'Illimité –€6 discount', 'Applied through the 24/36-month matrix prices (€48 / €44)', 'Change matrix rows back to €54 / €50 on 01/01/2027'],
    ['4', 'Promotions (Box Pro setup fee, existing access)', 'Work when applied by the sales rep; auto-apply does not fire in this org (also true for existing promotions)', 'Review promotion auto-apply settings'],
    ['5', 'Bundle Contract Term list', 'Defaults to 24 months; the picklist still shows all term values inside the bundle', 'Restrict with a validation rule if needed'],
    ['6', 'No-commitment: max 9 lines per company', 'Documented on the products; not enforced', 'Add a cart validation rule if required']], [0.7, 4, 6, 6.3])
doc.add_page_break()

# 3 Modeling principles
doc.add_heading('3. Modeling principles', 1)
para('The model uses the standard Communications Cloud Enterprise Product Catalog (EPC) objects. The diagram below shows the entities used and how they relate.')
img('01_erd.png', 17, 'Figure 1 – EPC entities used')
table(['Reference diagram element', 'EPC implementation'], [
    ['Catalog SFI N1 (Fixe)', 'Catalog "Fixe" (root, child of Enterprise Catalog)'], ['Catalog SFI N2 (Internet / Voix / Réseau)', 'Catalogs "Internet Pro", "Voix Pro", "Réseau Pro" (Catalog Relationship to Fixe)'],
    ['Offre commerciale SFI', 'Product2 with Specification Type = Offer, object type "BYTP Fixed Offer Spec"'], ['Product SFI (Accès)', 'Product2 "Accès", Specification Type = Product, object type "BYTP Fixed Access Spec"'],
    ['Attribute SFI (Technologie)', 'Attribute BYTP_ATTR_TECHNOLOGY (picklist) on the Accès and on every fixed offer'], ['Promo', 'Promotion BYTP_PROMO_ACCES_EXISTANT (setup fee waived when an access exists)'],
    ['Vlocity rules', 'Product Relationships (ReliesOn with ESM per-site settings, Modify Attributes) and configuration rules'],
    ['Eligibility return (Technologie, Débits, Réseaux partenaires)', 'Accès attributes Technologie, Débit descendant / montant, Réseau partenaire, Référence éligibilité']], [7, 10])
doc.add_heading('Principles applied', 2)
bullets(['Reuse before create: existing catalogs, object types, attributes, picklists, child services, decomposition, pricing variables and pricing elements were reused.',
         'Attributes are defined once (attribute + picklist), inherited from the object type and assigned/overridden per product; picklists carry a default value; attributes that drive price are required; descriptive plan features are read-only.',
         'Prices live on the B2B Pricelist; pricing elements are reusable by amount; offer-specific price list entries override the price of a child inside a given offer.',
         'Time-limited offers carry their end dates (catalog placement and promotion) so they leave the catalog automatically.',
         'All new records use the BYTP_ prefix and a global key, and every created record ID is logged (Appendix D) for traceability and rollback.'])

# 4 Catalog architecture
doc.add_heading('4. Catalog architecture', 1)
img('02_catalog_tree.png', 17, 'Figure 2 – Catalog hierarchy')
img('03_products_per_catalog.png', 13, 'Figure 3 – BYTP items per catalog')
rows = []
for ci in sorted(M['catalog_items'], key=lambda x: (x['catalog'], x['seq'] or 0)):
    rows.append([ci['catalog'], P[ci['code']]['name'] if ci['code'] else 'Promotion: ' + (ci['promo'] or ''), ci['code'] or '', (ci['end'] or '')[:10]])
table(['Catalog', 'Item', 'Code', 'Ends'], rows, [3.2, 7, 5.3, 1.8], fs=7.5)
doc.add_page_break()

# 5 Mobile offer models
doc.add_heading('5. Mobile offer models', 1)
para('Three offer patterns are used: committed SIM-only plans, plan + smartphone bundles and no-commitment plans. All share the reused mobile services.')
img('04_struct_plan.png', 16, 'Figure 4 – Committed plan')
img('05_struct_bundle.png', 16, 'Figure 5 – Plan + smartphone bundle')
img('06_struct_noncommit.png', 16, 'Figure 6 – No-commitment plan')
img('08_option_matrix.png', 13, 'Figure 7 – Option availability')
mob = [p for p in M['products'] if p['code'].startswith(('BYTP_MOB_PLAN', 'BYTP_MOB_SE', 'BYTP_MOB_BNDL', 'BYTP_OPT', 'BYTP_HS'))]
table(['Code', 'Name', 'Type', 'Object type', 'Description'], [[p['code'], p['name'], (p['sub'] or p['spec']), p['ot'], (p['desc'] or '')[:160]] for p in mob], [3.5, 3.5, 1.6, 2.8, 6], fs=7)
doc.add_page_break()

# 6 Fixed offer models
doc.add_heading('6. Fixed offer models', 1)
para('Fixed commercial offers rely on a shared Accès product per site, as in the reference diagram. Liaison Standard = ADSL, shared fibre (FTTH) or mobile access; '
     'Liaison Garantie = SDSL or Fibre Dédiée (FTTO / FTTE) with a guaranteed minimum bandwidth (Bouygues Conditions Particulières, Internet Réseaux & Sécurité).')
img('07_fixed_access.png', 17, 'Figure 8 – Fixed catalog, shared Accès and rules')
img('09_tech_matrix.png', 14, 'Figure 9 – Allowed technologies per offer')
fix = [p for p in M['products'] if p['code'].startswith('BYTP_FIX') and not p['code'].startswith('BYTP_FIX_OPTIONS')]
table(['Code', 'Name', 'Spec', 'Object type', 'Description'], [[p['code'], p['name'], p['spec'], p['ot'], (p['desc'] or '')[:170]] for p in fix], [3.6, 3.4, 1.3, 2.8, 6.3], fs=7)
doc.add_page_break()

# 7 Attribute model
doc.add_heading('7. Attribute model', 1)
img('12_object_types.png', 17, 'Figure 10 – Object type inheritance')
img('11_reuse.png', 17, 'Figure 11 – Reuse of existing components')
defs = sorted(M['attr_defs'], key=lambda d: (not d['new'], d['cat'], d['code']))
vals = collections.defaultdict(set)
for a in M['attributes']:
    vals[a['code']].update(v for v in a['values'] if v)
table(['Code', 'Name', 'Category', 'Type', 'Values', 'Status'], [[d['code'], d['name'], d['cat'], d['type'], ', '.join(sorted(vals[d['code']]))[:120], 'New' if d['new'] else 'Reused'] for d in defs], [3.6, 3, 3, 1.4, 5, 1.2], fs=7)
img('10_attribute_coverage.png', 17, 'Figure 12 – Attribute coverage per product')
doc.add_page_break()

# 8 Pricing model
doc.add_heading('8. Pricing model', 1)
img('13_plan_prices.png', 16, 'Figure 13 – Plan prices by commitment')
apm = collections.defaultdict(dict)
for r in M['matrix_rows']:
    if r['matrix'] == 'AttributePricingMatrix v9':
        apm[r['input']['Source Product Code']][r['input']['Characteristic Value']] = r['output'].get('MRC')
table(['Plan', '12 months / Month-to-Month', '24 months', '36 months'], [[P[k]['name'], money(v.get('1 Year') or v.get('Month-to-Month')), money(v.get('2 Years', '')) if v.get('2 Years') else '–', money(v.get('3 Years', '')) if v.get('3 Years') else '–'] for k, v in sorted(apm.items()) if k.startswith('BYTP_MOB')], [7, 3.5, 3, 3])
para('Illimité 24 / 36 months: €48 / €44 including the –€6 Bouygues discount valid until 31/12/2026 (list price €54 / €50).', size=9)
table(['Item', 'Price', 'Basis'], [['SIM activation (all BYTP plans)', '€10 one-time', 'Offer-specific override on SIM Card'],
                                   ['Mobile Services, Phone Number, Roaming (and International Calls on Monde Idéal)', '€0 inside BYTP offers', 'Offer-specific overrides (all-inclusive Bouygues price)'],
                                   ['Option 5G / Anti-Spam / 2e SIM + 15 Go', '€2 / €1 / €2.09 per month', 'Public price'], ['Early termination (no-commitment plans)', '€30 per line', 'Informational attribute'],
                                   ['BFLEX Mini / Maxi (per line)', '€9.90 / €19.90 per month', 'AttributePricingMatrix on Formule téléphonie'],
                                   ['Pack Pro Fixe management fee', '€0.50 (Mini) / €1.00 (Maxi)', 'Mandatory fee child with offer-specific price']], [7, 4, 6])
phones = [p for p in M['products'] if p['code'].startswith('BYTP_HS')]
price_of = collections.defaultdict(list)
for pr in M['prices']:
    if pr['active'] and not pr['promo']: price_of[(pr['product'], pr['offer'])].append((pr['variable'], pr['amount']))
table(['Smartphone', 'One-time price (with Illimité 24 months)'], [[p['name'], money([a for v, a in price_of[(p['code'], None)] if v == 'OT_STD_PRC'][0])] for p in phones], [9, 8])
img('15_fixed_price_source.png', 11, 'Figure 14 – Price source of the fixed offers')
fixed_rows = []
for p in fix:
    if p['ot'] != 'BYTP Fixed Offer Spec': continue
    mrc = [a for v, a in price_of[(p['code'], None)] if v == 'REC_MNTH_STD_PRC']; otc = [a for v, a in price_of[(p['code'], None)] if v == 'OT_STD_PRC']
    m = mrc[0] if mrc else None
    fixed_rows.append([p['name'], 'Priced on the quote' if not m else money(m), money(otc[0]) if otc else '–'])
table(['Fixed offer', 'Monthly', 'One-time'], fixed_rows, [9, 4, 4])
img('14_multiline.png', 16, 'Figure 15 – Designed multi-line tiers (known gap – not yet active)')
doc.add_heading('Promotions', 2)
table(['Code', 'Name', 'Ends', 'Auto-apply', 'Description'], [[x['code'], x['name'], (x['end'] or '')[:10], 'Yes' if x['auto'] else 'No (sales rep)', (x['desc'] or '')[:150]] for x in M['promotions']], [3.5, 3.5, 1.8, 2, 6.2], fs=7.5)
doc.add_page_break()

# 9 Rules & ESM behavior
doc.add_heading('9. Rules and ESM behavior', 1)
img('16_site_flow.png', 17, 'Figure 16 – ESM multi-site check')
table(['Rule', 'Implementation', 'Behavior in the ESM cart'], [
    ['R-F1 Fixed offer needs an Accès on the same site', 'ReliesOn → Accès, mandatory, same site, Child→Parent, enforced Both', 'Missing → MRO-003 blocks; one Accès on the site → linked automatically; Accès on another site does not count'],
    ['R-F2 Existing Accès → setup fee waived', 'Promotion BYTP_PROMO_ACCES_EXISTANT (–100 % on setup)', 'Applied by the sales rep'],
    ['R-F3 Same offer not twice on a site', 'Reverse max quantity = 1 on the ReliesOn link', 'Not enforced by the ESM engine (known gap)'],
    ['R-F4 Link type and GTR follow technology', 'Modify Attributes rules on the Accès (6 technologies)', 'FTTO/FTTE/SDSL → Garantie, 4 h; FTTH → Standard, none/10 h; ADSL/4G → Standard'],
    ['R-F6 Cloud Connect requires VPN MPLS', 'ReliesOn → VPN MPLS, mandatory, cross-site allowed', 'Without VPN MPLS → blocked; VPN on another site → allowed'],
    ['R-M1 2e SIM + 15 Go only with Illimité', 'ReliesOn → Forfait Pro 5G Illimité (Final Summary)', 'Validated at Final Summary'],
    ['Bundle: 24 / 36 months only', 'Attribute override on the plan inside each bundle (default 2 Years)', 'Plan defaults to 24 months in the bundle']], [4.5, 6, 6.5], fs=8)
rel_counts = collections.Counter(r['type'] for r in M['relationships'])
para('Product relationships created: ' + ', '.join(f'{k} {v}' for k, v in rel_counts.items()), size=9)

# 10 Decomposition
doc.add_heading('10. Fulfilment / decomposition', 1)
img('17_decomposition.png', 16, 'Figure 17 – Commercial to technical decomposition')
para('Each new plan decomposes to B2B Mobile Billing CFS, Provisioning RFS and Activation RFS (cloned from the existing PRO+ plan). Options decompose to the Add On Billing Item. '
     'Reused child services keep their existing decomposition to Billing, Shipping, Inventory, Interconnect and Activation specifications.')
doc.add_page_break()

# 11 Test evidence
doc.add_heading('11. Test evidence', 1)
img('18_tests.png', 13, 'Figure 18 – Test results')
rows = []
detail = {t[0]: t for t in M['tests']}
for name, s in ST:
    t = detail.get(name)
    rows.append([name, t[1] if t else '', t[2] if t else '', s])
table(['Scenario', 'Expected', 'Actual', 'Result'], rows, [8.5, 2.5, 2.5, 1.5], fs=7.5)
para('PASS*: Box Pro Fibre setup fee (€50) is €0 once the promotion is applied by the sales rep. GAP: multi-line discount not yet applied by the pricing engine. '
     'Per-site rule scenarios were run with the org\'s own ESM validation (Final Summary) on a 2-site test quote (Paris, Lyon).', size=8.5)

# 12 Operations & maintenance
doc.add_heading('12. Operations and maintenance', 1)
table(['Change', 'Steps'], [
    ['Change a plan price', 'Update the AttributePricingMatrix rows (v9 and v4) for the plan code and term; update the base price list entry for the 12-month price; run Generate Compile Data (B2B Pricelist).'],
    ['Illimité discount ends (01/01/2027)', 'Set the Illimité 2 Years / 3 Years matrix rows to €54 / €50 and recompile (B2B Pricelist).'],
    ['Add a smartphone', 'Create Product2 (Handset Object Type), assign Make/Model/Color/Storage, add OTC price list entry and price book entry, add child item under "Choisissez votre smartphone" and Handsets catalog placement; run attribute JSON job and compile.'],
    ['Add a commitment term', 'Allow the value on the Contract Term assignment, add matrix rows, recompile.'],
    ['Any catalog change', '1) Product attribute JSON job, 2) Product Hierarchy Maintenance, 3) Generate Compile Data (B2B Pricelist only), 4) Clear Managed Platform Cache.'],
    ['Time-limited offers', 'No-commitment range ends 20/12/2026 (catalog placement end date); Box Pro setup-fee promotion ends 20/12/2026.']], [4, 13], fs=8)
doc.add_heading('Changes to existing org components', 2)
table(['Component', 'Change'], [['Roaming (VPL_OFFERING_ROAMING)', 'Selling end date extended from 22/09/2026 to 31/12/2030 (requested), end of life 31/12/2031'],
                               ['Handset picklists', 'Added make Google, 6 models, 3 colors'], ['AttributePricingMatrix v9 / v4', 'Added BYTP rows (no existing row changed)'],
                               ['Default Pricing Plan', 'Added step "BYTP Volume Discount" (sequence 2) – affects BYTP products only'],
                               ['B2BQuantityBasedDiscounts v2', 'Unchanged (BYTP rows moved to the dedicated BYTPQuantityBasedDiscounts table)'],
                               ['Maintenance jobs run', 'Product attribute JSON, Product Hierarchy Maintenance, Product Category Data, Generate Compile Data (B2B Pricelist only), Clear Managed Platform Cache']], [5, 12], fs=8)

# 13 Appendices
doc.add_page_break(); doc.add_heading('13. Appendices', 1)
doc.add_heading('A. Product list', 2)
table(['Code', 'Name', 'Family', 'Spec', 'Object type', 'Orderable'], [[p['code'], p['name'], p['family'], p['sub'] or p['spec'], p['ot'], 'Yes' if p['orderable'] else 'No'] for p in M['products']], [4.2, 4.6, 1.5, 1.6, 3.8, 1.3], fs=7)
doc.add_heading('B. Attribute assignments per product', 2)
table(['Product', 'Attribute', 'Default', 'Allowed values', 'Req.', 'R/O'], [[P[a['product']]['name'], a['name'], a['value'], ', '.join(v for v in a['values'] if v)[:70], 'Y' if a['req'] else '', 'Y' if a['ro'] else ''] for a in sorted(M['attributes'], key=lambda x: (x['product'], x['code']))], [4, 3.6, 2.6, 4.8, 0.9, 0.9], fs=6.5)
doc.add_heading('C. Value sources', 2)
bullets(['bouyguestelecom-pro.fr/telephonie-mobile/forfait-pro-5g (12/24/36-month prices, with/without smartphone, options, Illimité –€6 terms)',
         'bouyguestelecom-pro.fr/telephonie-mobile/forfait-pro-5g/forfait-entreprise, -data, -illimite, -integral-monde (plan details, roaming zones, options)',
         'bouyguestelecom-pro.fr/telephonie-mobile/forfait-pro-sans-engagement (no-commitment range, SIM fee €10, termination €30, max 9 lines)',
         'bouyguestelecom-pro.fr/telephonie-mobile/smartphone-pro/apple and /samsung (smartphone prices with Illimité 24 months)',
         'bouyguestelecom-pro.fr/acces-internet/box-pro/fibre, /evolutive, /box-pro-tout-en-un, /acces-internet/fibre-optique (Box Pro prices, options, SAV Proactif)',
         'bouyguestelecom-pro.fr/telephonie-fixe/pack-telephonie-pro and /standard-telephonique/standard-intelligent (Pack Pro Fixe, management fee, Standard IA)',
         'Bouygues Telecom Conditions Particulières – Internet Réseaux & Sécurité, Téléphonie Mobile, Téléphonie Fixe (link types, GTR, Cloud Connect, LAN2LAN, SD-WAN rules)'])
doc.add_heading('D. Record register', 2)
cnt = collections.Counter()
for r in csv.DictReader(open('/workspace/Atlas/build/created_ids.csv')):
    if r['ts'] == 'deleted': cnt[r['sobject']] -= 0
    else: cnt[r['sobject'].replace('vlocity_cmt__', '')] += 1
table(['Object', 'Records created'], sorted(cnt.items()), [9, 4])
para('The full list of record IDs is kept in the build register (created_ids.csv) for traceability and rollback.', size=8.5)

out = os.path.join(D, 'Bouygues_Telecom_Pro_EPC_Product_Model_Design.docx')
doc.save(out); print(out, os.path.getsize(out))
