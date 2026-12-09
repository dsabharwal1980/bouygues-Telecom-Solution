"""Simplified guide: Bouygues Telecom Pro catalog in Communications Cloud (modeling, pricing, configuration, ESM journey)."""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

S = '/workspace/Atlas/design/shots'
OUT = '/workspace/Atlas/deliverables/Bouygues_Telecom_Pro_Simple_Guide.docx'
NAVY = RGBColor(0x06, 0x2B, 0x3F); BLUE = RGBColor(0x00, 0x55, 0xA4); GREY = RGBColor(0x5C, 0x5C, 0x5C)

doc = Document()
sec = doc.sections[0]; sec.left_margin = sec.right_margin = Cm(2); sec.top_margin = sec.bottom_margin = Cm(1.8)
st = doc.styles['Normal']; st.font.name = 'Calibri'; st.font.size = Pt(10.5)
for lvl, size in [(1, 17), (2, 13), (3, 11)]:
    h = doc.styles[f'Heading {lvl}']; h.font.name = 'Calibri'; h.font.size = Pt(size); h.font.color.rgb = NAVY if lvl < 3 else BLUE

n_fig = [0]


def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr(); sh = OxmlElement('w:shd')
    sh.set(qn('w:val'), 'clear'); sh.set(qn('w:color'), 'auto'); sh.set(qn('w:fill'), hexcolor); tcPr.append(sh)


def table(headers, rows, widths=None, fs=9.5):
    t = doc.add_table(rows=1, cols=len(headers)); t.style = 'Table Grid'; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]; c.text = ''; r = c.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(fs)
        r.font.color.rgb = RGBColor(255, 255, 255); shade(c, '062B3F')
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ''; r = cells[i].paragraphs[0].add_run(str(v)); r.font.size = Pt(fs)
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths): row.cells[i].width = Cm(w)
    doc.add_paragraph()


def p(text, bold_lead=None, size=None, color=None):
    para = doc.add_paragraph()
    if bold_lead:
        r = para.add_run(bold_lead + ' '); r.bold = True
    r = para.add_run(text)
    if size: r.font.size = Pt(size)
    if color: r.font.color.rgb = color
    return para


def bullet(text, lead=None):
    para = doc.add_paragraph(style='List Bullet')
    if lead:
        r = para.add_run(lead + ' '); r.bold = True
    para.add_run(text)


def step(n, text):
    para = doc.add_paragraph(); para.paragraph_format.left_indent = Cm(0.4)
    r = para.add_run(f'Step {n}. '); r.bold = True; r.font.color.rgb = BLUE
    para.add_run(text)


def shot(name, caption, width=16.5):
    path = os.path.join(S, name)
    if not os.path.exists(path):
        return
    n_fig[0] += 1
    doc.add_picture(path, width=Cm(width)); doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    c = doc.add_paragraph(); c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = c.add_run(f'Figure {n_fig[0]} – {caption}'); r.italic = True; r.font.size = Pt(9); r.font.color.rgb = GREY


def note(text, title='Good to know'):
    t = doc.add_table(rows=1, cols=1); t.style = 'Table Grid'; c = t.rows[0].cells[0]; shade(c, 'EEF5FD'); c.text = ''
    r = c.paragraphs[0].add_run(title + ': '); r.bold = True; r.font.color.rgb = BLUE
    c.paragraphs[0].add_run(text)
    doc.add_paragraph()


# ---------------------------------------------------------------- cover
t = doc.add_paragraph(); r = t.add_run('Bouygues Telecom Pro'); r.bold = True; r.font.size = Pt(26); r.font.color.rgb = NAVY
t = doc.add_paragraph(); r = t.add_run('Catalog, pricing and sales journey – the simple guide'); r.font.size = Pt(15); r.font.color.rgb = BLUE
p('Communications Cloud · Enterprise Product Catalog (EPC) · Enterprise Sales Management (ESM) · B2B Pricelist', size=10, color=GREY)
p('Version 2 – December 2026. Uses the standard ESM Relies-On feature (Summary tab and Working Cart).', size=10, color=GREY)
doc.add_paragraph()
doc.add_heading('What this guide is for', 2)
p('This guide explains, in plain words, how the Bouygues Telecom Pro offers were set up in the org and how a sales rep quotes them in the ESM journey. '
  'Every section has screenshots taken from the org. Read it from top to bottom the first time; after that, use it as a reference.')
doc.add_heading('In one page', 2)
table(['Topic', 'What was built'], [
    ['Offers', 'Mobile 5G plans (12/24/36 months), no-commitment plans, plan + smartphone bundles, 6 smartphones, options, '
               'and fixed offers for Internet, Voix (voice) and Réseau (network).'],
    ['Catalogs', 'Mobile offers go in the existing Mobile catalogs (Plans, Plan with Device, Handsets, Add On). '
                 'Fixed offers go in a new Fixe catalog with three sub-catalogs: Internet Pro, Voix Pro, Réseau Pro.'],
    ['Prices', 'All prices are on the B2B Pricelist. The monthly price of a plan depends on the commitment (price matrix). '
               'There is a discount from 3 lines on the same plan. SIM €10, smartphone prices and setup fees are one-time charges.'],
    ['Promotions', 'Illimité –€6/month (until 31/12/2026), Box Pro Fibre setup fee waived (until 20/12/2026), '
                   'setup fee waived when the site already has an access.'],
    ['Site rule', 'Every fixed offer needs the Accès (the site access line) on the same site. The rep links them with the standard '
                  'ESM Relies-On feature. One Accès per site is shared by all fixed offers on that site.'],
    ['Business checks', 'Same fixed offer only once per site; smartphone bundles only on 24 or 36 months; maximum 9 no-commitment lines per company.'],
], widths=[3.5, 13])

# ---------------------------------------------------------------- 1 catalog
doc.add_page_break()
doc.add_heading('1. Where the offers live (catalogs)', 1)
p('A catalog is a folder of offers. The sales rep sees these folders on the left side of the product picker in ESM.')
table(['Catalog', 'What is inside', 'Examples'], [
    ['Mobile Offers › Plans', 'Mobile plans without a phone', 'Forfait Pro 5G 5 Go / 50 Go / 100 Go / Illimité / Monde Idéal, Forfaits sans engagement'],
    ['Mobile Offers › Plan with Device', 'Plan + smartphone bundles (24 or 36 months)', 'Forfait Pro 5G Illimité + Smartphone'],
    ['Mobile Offers › Handsets', 'Smartphones', 'iPhone 18 Pro, iPhone 17 Pro, iPhone 17, Galaxy S26 EE, Galaxy S25 Ultra, Pixel 10a'],
    ['Add On', 'Mobile options', 'Option 5G, Anti-Spam, 2nd SIM + 15 Go'],
    ['Fixe › Internet Pro', 'Internet access offers', 'Box Pro Fibre, Box Pro Évolutive, Internet sur Fibre Entreprise / Garantie / Dédiée, ADSL, SDSL, 4G'],
    ['Fixe › Voix Pro', 'Fixed voice', 'Pack Pro Fixe Mini / Maxi, BFLEX, BSIP, Mon Standard Intelligent'],
    ['Fixe › Réseau Pro', 'Company network', 'VPN MPLS sur Fibre, LAN2LAN, Cloud Connect, B SDWAN'],
], widths=[4.2, 4.5, 7.8])
shot('c01_catalog_fixe.png', 'The Fixe catalog and its three sub-catalogs (Internet Pro, Voix Pro, Réseau Pro), on the B2B Pricelist')
shot('c02_catalog_reseau.png', 'Réseau Pro catalog with its offers: LAN2LAN, VPN MPLS, Cloud Connect, B SDWAN')

# ---------------------------------------------------------------- 2 products
doc.add_page_break()
doc.add_heading('2. How an offer is built (products and attributes)', 1)
p('Each offer is a product. Some products are simple (for example a smartphone). Others are bundles that contain several products.')
doc.add_heading('2.1 The building blocks', 2)
table(['Type', 'Meaning', 'Example'], [
    ['Offer', 'What the customer buys. Has its own price.', 'Forfait Pro 5G 100 Go'],
    ['Bundle', 'An offer that groups other products.', 'Forfait Pro 5G Illimité + Smartphone = the plan + one smartphone + SIM'],
    ['Product', 'A part of an offer.', 'SIM Card, Accès'],
    ['Attribute', 'A choice or a fact about a product, shown as a field in the cart.', 'Contract Term, Technologie, Débit descendant'],
], widths=[2.5, 6, 8])
doc.add_heading('2.2 Main attributes', 2)
table(['Attribute', 'Used on', 'Values'], [
    ['Contract Term', 'Mobile plans, fixed offers', '12 months, 24 months, 36 months (no commitment for the sans engagement range)'],
    ['Data / Voice / SMS', 'Mobile plans', 'For example 100 Go, unlimited calls and SMS in France and Europe'],
    ['Technologie', 'Accès and fixed offers', 'Fibre Entreprise (FTTH), Fibre Garantie (FTTE), Fibre Dédiée (FTTO), SDSL, ADSL, 4G'],
    ['Type de liaison / GTR', 'Accès', 'Standard (no guaranteed repair time) or Garantie (4 h repair time)'],
    ['Débit descendant / montant', 'Accès', 'Download / upload speed, for example 1 Gb / 500 Mb'],
    ['Classe de service', 'Réseau offers', 'Standard, Premium'],
    ['Fournisseur Cloud', 'Cloud Connect', 'Microsoft Azure, AWS, Google Cloud'],
], widths=[4, 4, 8.5])
shot('c03_product_100go.png', 'A mobile plan: Forfait Pro 5G 100 Go (offer, Mobile family, default attribute values)')
shot('c04_bundle_illimite.png', 'A bundle: Forfait Pro 5G Illimité + Smartphone (24 or 36 months)')
shot('c05_product_acces.png', 'The Accès: one shared access line per site, with technology, speed and link type')
shot('j07_bundle_config.png', 'In the cart, attributes are simple fields. Here the plan inside the bundle, with Contract Term = 2 Years')
shot('j14_access_config.png', 'The Accès in the cart: Technologie, GTR, speeds, role and partner network')

# ---------------------------------------------------------------- 3 pricing
doc.add_page_break()
doc.add_heading('3. How prices work', 1)
p('All Bouygues prices are on the B2B Pricelist. Prices are excluding VAT (HT). There are four simple ideas:')
bullet('the plan price depends on the commitment you choose (12, 24 or 36 months);', '1. Commitment price –')
bullet('from 3 lines of the same plan, the monthly price goes down;', '2. Multi-line discount –')
bullet('SIM activation, smartphones and setup fees are paid once;', '3. One-time charges –')
bullet('some prices are reduced for a limited time.', '4. Promotions –')
doc.add_heading('3.1 Monthly price by commitment (per line)', 2)
table(['Plan', '12 months', '24 months (with smartphone)', '36 months (with smartphone)'], [
    ['Forfait Pro 5G 5 Go', '€12', '€14', '€13'],
    ['Forfait Pro 5G 50 Go', '€22', '€30', '€27'],
    ['Forfait Pro 5G 100 Go', '€25', '€37', '€33'],
    ['Forfait Pro 5G Illimité', '€42', '€48 (€54 – €6 promo)', '€44 (€50 – €6 promo)'],
    ['Forfait Pro 5G Monde Idéal', '€69', '€81', '€77'],
    ['Forfait Pro sans engagement 5 Go / 120 Go / 200 Go', '€5.99 / €9.99 / €9.99, no commitment', '–', '–'],
], widths=[5.5, 3.5, 3.8, 3.8])
note('The 24 and 36 month prices include the smartphone offer, which is why they are higher than the 12 month price. '
     'From 1 January 2027 the Illimité prices go back to €54 / €50 automatically (a dated version of the price matrix is already scheduled).')
shot('c07_matrix_commitment.png', 'The commitment price matrix: one row per plan and commitment')
doc.add_heading('3.2 Multi-line discount', 2)
p('The more lines of the same plan on the quote, the lower the price per line. The cart applies it by itself.')
table(['Number of lines', 'Discount', 'Example: Forfait Pro 5G 100 Go on 12 months (€25)'], [
    ['1 – 2', '0 %', '€25 per line'],
    ['3 – 20', '5 %', '€23.75 per line → 3 lines = €71.25'],
    ['21 – 50', '10 %', '€22.50 per line'],
    ['51 – 100', '15 %', '€21.25 per line'],
    ['101 and more', '20 %', '€20 per line'],
], widths=[3.5, 2.5, 10.5])
shot('c08_matrix_volume.png', 'The volume price matrix: final price per plan, commitment and number of lines')
doc.add_heading('3.3 One-time charges', 2)
table(['Charge', 'Amount'], [
    ['SIM activation (each mobile line)', '€10'],
    ['Smartphones (with a 24-month plan)', 'iPhone 18 Pro €99 · iPhone 17 Pro €611 · iPhone 17 €1 · Galaxy S26 EE €382 · Galaxy S25 Ultra €785 · Pixel 10a €1'],
    ['Setup fee for fixed Internet (for example Box Pro Fibre)', '€50 (€0 until 20/12/2026)'],
    ['Termination fee (shown as attribute)', '€50'],
], widths=[6.5, 10])
doc.add_heading('3.4 Promotions', 2)
table(['Promotion', 'What it does', 'How it applies'], [
    ['Remise Illimité –€6/month', 'Illimité with a smartphone is €48 (24 m) / €44 (36 m) instead of €54 / €50', 'Automatic, until 31/12/2026'],
    ['Box Pro Fibre – setup fee offered', 'Setup fee €0 instead of €50', 'Automatic, until 20/12/2026'],
    ['Setup fee offered – existing access on the site', 'No setup fee when the site already has an access', 'Added by the sales rep when it applies'],
], widths=[5, 7, 4.5])
shot('c09_promo_illimite.png', 'Promotion record: Remise Illimité –€6 HT/mois on the B2B Pricelist')
shot('c11_pricelist_b2b.png', 'All new prices, pricing elements and promotions are on the B2B Pricelist')

# ---------------------------------------------------------------- 4 rules
doc.add_page_break()
doc.add_heading('4. Rules', 1)
doc.add_heading('4.1 The site rule: fixed offers rely on the Accès (standard Relies-On)', 2)
p('A fixed offer (Internet, voice or network) only works if the site has an access line. In the catalog this is a Relies On relationship: '
  '“VPN MPLS sur Fibre relies on Accès (même site)”. There is one rule for each fixed offer (19 rules), plus “Cloud Connect relies on VPN MPLS sur Fibre”.')
table(['Setting', 'Value', 'In simple words'], [
    ['Relationship type', 'Relies On', 'This offer needs the other product'],
    ['Cardinality', 'Min 1, Max 1', 'Each fixed offer is linked to exactly one Accès'],
    ['Reverse cardinality', 'Min 0, no max', 'One Accès can serve several offers on the same site (Internet + voice + VPN)'],
], widths=[4, 3.5, 9])
shot('c06_relationship_vpn_acces.png', 'The Relies On rule “VPN MPLS sur Fibre relies on Accès (même site)”')
note('The rep links the offer to its Accès in ESM using the standard screens (see section 5.3). '
     'With the standard feature, a missing link shows as a warning (orange triangle). It does not stop the quote.', 'How it behaves')
doc.add_heading('4.2 Business checks', 2)
table(['Check', 'Rule', 'Message the rep gets'], [
    ['BYTP-001', 'The same fixed offer only once per site', '“VPN MPLS sur Fibre can be ordered only 1 time(s) per site (Site Paris). Remove the duplicate.”'],
    ['BYTP-002', 'A plan inside a “+ Smartphone” bundle must be on 24 or 36 months', '“Forfait Pro 5G Illimité with a smartphone must be on a 24 or 36 month commitment (selected: 1 Year).”'],
    ['BYTP-003', 'Forfaits Pro sans engagement: maximum 9 lines per company', '“Forfaits Pro sans engagement are limited to 9 lines per company (quote has 10).”'],
], widths=[2.2, 5.8, 8.5])
p('These checks only look at Bouygues products. Other products in the org are not affected. The rep sees the messages in the Working Cart (Review messages, see section 5.6), and Create Final Orders is stopped while one of them is on the quote.')

# ---------------------------------------------------------------- 5 journey
doc.add_page_break()
doc.add_heading('5. The sales journey in ESM, step by step', 1)
p('Demo quote: “BYTP Test - Devis Catalogue Pro” for the customer BYTP Test - Client Bouygues Telecom Pro, with two sites: Paris (37-39 rue Boissière) and Lyon (10 quai Perrache).')
doc.add_heading('5.1 Use case 1 – Mobile line with a smartphone on the Paris site', 2)
step(1, 'Open the quote and click Configure Enterprise Quote. Go to the Location tab and tick the Paris site.')
shot('j01_locations.png', 'Location tab: the two customer sites')
step(2, 'Click Add Products. The product picker opens. Catalogs are on the left; each card shows the monthly and one-time price.')
shot('j02_product_picker_all.png', 'Product picker with the Bouygues catalogs')
shot('j03_plan_with_device.png', 'Plan with Device: the bundles show the 24-month price and the €10 SIM activation')
step(3, 'Click +Add to Cart on “Forfait Pro 5G Illimité + Smartphone”, then Add to Configuration Cart.')
shot('j05_preview_cart.png', 'Preview cart: Illimité + Smartphone (€48/month, €10 one-time) and VPN MPLS')
step(4, 'In the configuration cart, open the bundle. The plan is already on 24 months. Choose the smartphone.')
shot('j08_smartphone_choice.png', 'Choose the smartphone: the six current Bouygues phones with their prices')
shot('j09_smartphone_added.png', 'iPhone 17 Pro selected: one-time €621 (€611 phone + €10 SIM), €48 per month')
step(5, 'Click Add Products to 1 Location. The products are now on the Paris site and the quote totals are updated.')
shot('j10_after_add_site.png', 'After adding to the site: one-time €621, monthly €48, Paris has an offer (green tick)')

doc.add_heading('5.2 Use case 2 – Fixed offers on two sites', 2)
p('Paris: VPN MPLS sur Fibre and its Accès. Lyon: Box Pro Fibre and its Accès.', 'What we sell:')
step(1, 'Select the Paris site, Add Products, open Fixe › Réseau Pro and add VPN MPLS sur Fibre.')
shot('j04_fixe_reseau.png', 'Fixe › Réseau Pro in the product picker')
shot('j06_config_cart.png', 'VPN MPLS in the cart: Technologie FTTO, Classe de service Standard, Contract Term 3 Years')
step(2, 'Search “Accès” and add it to the same site. The Accès is free (€0); its fields describe the line.')
shot('j13_access_in_picker.png', 'The Accès in the product picker')
step(3, 'Select the Lyon site and add Box Pro Fibre (€34.99/month, setup fee €0 thanks to the promotion) and an Accès.')
shot('j15_lyon_boxpro_picker.png', 'Box Pro Fibre €34.99/month and Box Pro Évolutive €49.99/month')
shot('j16_lyon_config.png', 'Lyon cart: Accès + Box Pro Fibre, one-time €0 and monthly €34.99. The link icon shows that Box Pro Fibre has a Relies-On rule')

doc.add_heading('5.3 Use case 3 – Link each fixed offer to its Accès (standard Relies-On, Summary tab)', 2)
step(1, 'Go to the Summary tab. In Displaying, choose Product Relationship. The table now shows the Related Product and Product Status columns.')
shot('j18_summary_product_relationship.png', 'Summary › Displaying: Product Relationship. VPN MPLS and Box Pro Fibre show a warning: no Accès linked yet')
step(2, 'Click the pencil in the Related Product column of VPN MPLS. The Edit Product Relationships window opens. '
        'It shows the rule (VPN MPLS sur Fibre relies on Accès) and the Accès lines found on the quote.')
shot('j20_select_relied_on.png', 'Edit Product Relationships: the rule, its limits, and the Accès lines of each site')
step(3, 'Tick the Accès of the same site (Paris) and click Save.')
shot('j21_paris_access_selected.png', 'The Paris Accès is selected')
shot('j22_after_link_save.png', 'After saving: VPN MPLS shows Related Product = Accès and a green link icon')
step(4, 'Do the same for Box Pro Fibre on Lyon (tick the Lyon Accès).')
shot('j24_both_linked.png', 'Both fixed offers are linked to the Accès of their own site')
note('The window lists the Accès of every site of the quote. Always pick the one whose Members column shows the same site. '
     'The Members column reads, for example, “Site Lyon, undefined, Auvergne-Rhône-Alpes”: the middle value is not filled by the standard window.',
     'Tip')

doc.add_heading('5.4 Use case 4 – Link products in the Working Cart (Cloud Connect on Lyon)', 2)
p('Cloud Connect needs a VPN MPLS. Here we add both to the Lyon site in the same cart.')
step(1, 'Select Lyon, add Cloud Connect and VPN MPLS sur Fibre, then Add to Configuration Cart.')
step(2, 'Under each product, the Relationship Rules section shows the rule and a Products to Relate field. '
        'Because the VPN MPLS is in the same cart, ESM fills it in by itself: “VPN MPLS sur Fibre (default)”.')
shot('j29_working_cart_default_link.png', 'Working Cart: Cloud Connect is related to VPN MPLS sur Fibre (default)')
step(3, 'Tick the rule and click Link Products to confirm, then Add Products to 1 Location.')
shot('j30_link_products_done.png', 'After Link Products: the link is confirmed')
note('In the Working Cart you can only link products that are in the same cart. If the product you need is already on the quote '
     '(like the Lyon Accès here), link it afterwards on the Summary tab (section 5.3).', 'Good to know')
shot('j31_summary_after_working_cart.png', 'Summary: Cloud Connect is linked to VPN MPLS. The new Lyon VPN MPLS still needs its Accès (warning)')
step(4, 'On the Summary tab, link the Lyon VPN MPLS to the Lyon Accès with the pencil. The Lyon Accès is now shared by Box Pro Fibre and VPN MPLS.')
shot('j33_shared_access_selected.png', 'One Accès can serve several offers on the same site')
shot('j34_all_linked.png', 'All fixed offers are linked: every row has a green link icon')

doc.add_heading('5.5 Use case 5 – Multi-line discount and business checks', 2)
p('These cases were run on a second quote, “BYTP Regression - Tests automatiques”, so that the demo quote stays clean.')
shot('e01_summary_cases.png', 'Test quote: 2 × VPN MPLS on Paris, the bundle on 12 months, 10 no-commitment lines, 3 × 100 Go at €71.25 (5 % multi-line discount)')
table(['Case', 'What the rep does', 'Result in the org'], [
    ['Multi-line discount', 'Adds 3 lines of Forfait Pro 5G 100 Go (12 months)', '€23.75 per line, €71.25 per month – correct'],
    ['Same offer twice on a site', 'Adds a second VPN MPLS on Paris', 'BYTP-001 message in Review messages'],
    ['Smartphone bundle on 12 months', 'Changes Contract Term of the plan inside the bundle to 1 Year', 'BYTP-002 message in Review messages'],
    ['10 no-commitment lines', 'Sets quantity 10 on Forfait Pro sans engagement 5 Go', 'BYTP-003 message in Review messages'],
], widths=[3.8, 6.2, 6.5])
doc.add_heading('5.6 See the business-check messages on screen (standard Working Cart)', 2)
p('The three checks are shown in the standard “Review messages” banner of the Working Cart. This is how to see them:')
step(1, 'On the quote, select a site and click Add Products. Add any product and click Add to Configuration Cart.')
step(2, 'In the Working Cart, change something (for example the quantity) and click Run Pricing & Validation. '
        'A blue “Review messages” banner appears at the top of the page.')
shot('e04_working_cart_validation.png', 'Working Cart after Run Pricing & Validation: the “Review messages” banner')
step(3, 'Click More Details on the banner. The list shows every message for the whole quote.')
shot('e05_review_messages.png', 'More Details: BYTP-001 (VPN MPLS twice on Paris), BYTP-002 (bundle on 12 months), BYTP-003 (more than 9 no-commitment lines)')
table(['Message', 'What the rep should do'], [
    ['BYTP-001 – VPN MPLS sur Fibre can be ordered only 1 time(s) per site (Site Paris)', 'Remove the second VPN MPLS on that site'],
    ['BYTP-002 – Forfait Pro 5G Illimité with a smartphone must be on a 24 or 36 month commitment', 'Set Contract Term of the plan in the bundle to 24 or 36 months'],
    ['BYTP-003 – Forfaits Pro sans engagement are limited to 9 lines per company', 'Reduce the no-commitment lines to 9 or fewer, or use a plan with commitment'],
], widths=[9.5, 7])
note('These messages are errors. While one of them is on the quote, Create Final Orders is stopped, so the order cannot be created '
     'until the rep fixes the quote. The first line “HOOK-MULTI-001 … Sample demo test message” comes from another demo in this org; '
     'it is not a Bouygues message.', 'Good to know')
note('On the Summary tab, Validate and Displaying: Errors do not list these messages. Use the Working Cart (Run Pricing & Validation) to see them.', 'Where not to look')

# ---------------------------------------------------------------- 6 tests
doc.add_page_break()
doc.add_heading('6. Test results', 1)
table(['Area', 'Tests', 'Result'], [
    ['Prices in the cart (plans, terms, bundles, phones, SIM, options, fixed offers, promotions, multi-line discount)', '20', '20 passed'],
    ['Business checks (BYTP-001, BYTP-002, BYTP-003) and the 2027 Illimité price version', '8', '8 passed'],
    ['Business-check messages visible on the standard Working Cart screen (Review messages)', '3', 'All 3 shown'],
    ['Business check code in the org (automatic Apex tests)', '3', '3 passed'],
    ['Standard Relies-On linking in ESM (Summary tab and Working Cart)', '4 links', 'All 4 linked on the demo quote'],
], widths=[10.5, 2.5, 3.5])

# ---------------------------------------------------------------- 7 changes
doc.add_heading('7. What was changed for this demo (and how to undo it)', 1)
table(['Change', 'Why', 'Undo'], [
    ['The “Mandatory Relies-On links” panel was removed from the Quote Record Page', 'So the page looks like the standard UI', 'Backup of the page saved; redeploy it to bring the panel back'],
    ['The 21 Bouygues Relies-On rules were taken off the custom mandatory check (Is Mandatory = No)', 'Use only the standard Relies-On feature for Bouygues', 'Set Is Mandatory back to Yes (old values logged)'],
    ['Reverse Max was cleared on the 19 “relies on Accès” rules', 'Let one Accès serve several offers on the same site', 'Set Reverse Max back to 1 (old values logged)'],
    ['BYTP-001 now looks at every offer that relies on the Accès', 'It no longer depends on Reverse Max', 'Previous version kept'],
    ['Title and region added to the Paris and Lyon test sites', 'Better display in the relationship window', 'Not needed'],
    ['New test quote “BYTP Regression - Tests automatiques”', 'Keep tests away from the demo quote', 'Can be deleted after the demo'],
], widths=[6.5, 5, 5])
p('Other products and the other demo in this org are not changed. The custom feature itself is still installed; only the Bouygues products and the quote page were changed.', size=10, color=GREY)

doc.save(OUT)
print('saved', OUT, n_fig[0], 'figures')
