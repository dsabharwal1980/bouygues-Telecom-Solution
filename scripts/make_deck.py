from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from PIL import Image

S = '/workspace/Atlas/video/shots/'
NAVY = RGBColor(2, 44, 95); NAVY2 = RGBColor(0, 30, 72); SKY = RGBColor(143, 207, 253)
WHITE = RGBColor(255, 255, 255); INK = RGBColor(24, 38, 62); MUTED = RGBColor(92, 108, 130)
ORANGE = RGBColor(240, 128, 40); PANEL = RGBColor(235, 239, 245)
prs = Presentation(); prs.slide_width = Inches(13.333); prs.slide_height = Inches(7.5)
BL = prs.slide_layouts[6]
W, H = prs.slide_width, prs.slide_height

def rect(sl, x, y, w, h, fill, shape=MSO_SHAPE.RECTANGLE):
    r = sl.shapes.add_shape(shape, x, y, w, h); r.fill.solid(); r.fill.fore_color.rgb = fill; r.line.fill.background(); r.shadow.inherit = False
    return r

def text(sl, x, y, w, h, runs, size=16, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.1):
    tb = sl.shapes.add_textbox(x, y, w, h); tf = tb.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    for i, r in enumerate(runs if isinstance(runs, list) else [runs]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        if isinstance(r, tuple): t, opt = r
        else: t, opt = r, {}
        p.alignment = align; p.line_spacing = spacing; p.space_after = Pt(opt.get('after', 6))
        run = p.add_run(); run.text = t
        f = run.font; f.size = Pt(opt.get('size', size)); f.bold = opt.get('bold', bold); f.color.rgb = opt.get('color', color); f.name = 'Calibri'
    return tb

def header(sl, num, title, sub=None):
    rect(sl, 0, 0, W, Inches(1.15), NAVY)
    rect(sl, 0, Inches(1.15), W, Inches(0.06), SKY)
    if num: text(sl, Inches(0.5), Inches(0.18), Inches(1.6), Inches(0.8), [(num, {'size': 34, 'bold': True, 'color': SKY})], anchor=MSO_ANCHOR.MIDDLE)
    text(sl, Inches(1.45 if num else 0.5), Inches(0.14), Inches(11.5), Inches(0.6), [(title, {'size': 28, 'bold': True, 'color': WHITE})])
    if sub: text(sl, Inches(1.45 if num else 0.5), Inches(0.66), Inches(11.5), Inches(0.4), [(sub, {'size': 15, 'color': SKY})])
    text(sl, Inches(9.3), Inches(7.08), Inches(3.8), Inches(0.3), [('Bouygues Telecom Entreprises · Salesforce demo', {'size': 10, 'color': MUTED})], align=PP_ALIGN.RIGHT)

def picture(sl, f, x, y, maxw, maxh, border=True):
    im = Image.open(S + f); r = min(maxw / im.width, maxh / im.height)
    w, h = int(im.width * r), int(im.height * r)
    px, py = x + (maxw - w) // 2, y + (maxh - h) // 2
    if border: rect(sl, px - Emu(25400), py - Emu(25400), w + Emu(50800), h + Emu(50800), RGBColor(205, 214, 226))
    sl.shapes.add_picture(S + f, px, py, w, h)

def caption(sl, x, y, w, t):
    text(sl, x, y, w, Inches(0.35), [(t, {'size': 11, 'color': MUTED})], align=PP_ALIGN.CENTER)

def bullets(sl, x, y, w, h, items, size=15):
    runs = []
    for it in items:
        if isinstance(it, tuple) and it[0] == 'h': runs.append((it[1], {'size': size + 1, 'bold': True, 'color': NAVY, 'after': 4}))
        else: runs.append(('•  ' + it, {'size': size, 'after': 7}))
    return text(sl, x, y, w, h, runs)

# 1 Title
sl = prs.slides.add_slide(BL)
rect(sl, 0, 0, W, H, NAVY)
c = rect(sl, Inches(9.9), Inches(-3.6), Inches(6.8), Inches(6.8), SKY, MSO_SHAPE.OVAL)
text(sl, Inches(0.8), Inches(2.4), Inches(10), Inches(0.5), [('Bouygues Telecom Entreprises  |  Communications Cloud ESM + Agentforce', {'size': 16, 'color': SKY})])
text(sl, Inches(0.8), Inches(2.9), Inches(9.0), Inches(1.6), [('Agentic quote-to-order for enterprise mobile', {'size': 40, 'bold': True, 'color': WHITE})], spacing=0.95)
text(sl, Inches(0.8), Inches(4.65), Inches(9), Inches(1), [('Demo use cases – Groupe Horizon, Groupe Altea and ten demo customers (fictional)', {'size': 20, 'color': WHITE}),
     ('From product model to active line, inside Salesforce', {'size': 16, 'color': SKY})])

# 2 Why / journey
sl = prs.slides.add_slide(BL); header(sl, None, 'Why this demo – and the journey we show')
text(sl, Inches(0.5), Inches(1.45), Inches(12.3), Inches(1.1), [('Bouygues sells mobile fleets to large companies by profile: one pre-configured line per role (directors, sales, technicians, office staff) and only a quantity per profile. '
     'The demo shows that journey end to end inside Salesforce, with Agentforce agents for the seller and for the customer – instead of a separate custom application.', {'size': 16})])
steps = [('Design', 'Catalog, bundles, attributes, pricing, rules, profile templates'), ('Opportunity', 'Created by the agent from the meeting notes'),
         ('Profile quote', 'Agent builds, checks, prices; deal desk approval'), ('Contract', 'Framework contract keeps profiles, quantities, prices'),
         ('Portal order', 'Customer orders lines for named subscribers'), ('Fulfilment', 'Enterprise order → sub-orders → active assets'), ('Changes', 'MACD change orders and amendments')]
bw, gap, x0, y0 = Inches(1.68), Inches(0.12), Inches(0.5), Inches(2.85)
for i, (t, d) in enumerate(steps):
    x = x0 + i * (bw + gap)
    rect(sl, x, y0, bw, Inches(2.95), PANEL, MSO_SHAPE.ROUNDED_RECTANGLE)
    rect(sl, x, y0, bw, Inches(0.12), ORANGE if i in (1, 2, 4) else SKY)
    text(sl, x + Inches(0.1), y0 + Inches(0.25), bw - Inches(0.2), Inches(0.5), [(f'{i+1}', {'size': 26, 'bold': True, 'color': NAVY})])
    text(sl, x + Inches(0.1), y0 + Inches(0.85), bw - Inches(0.2), Inches(0.5), [(t, {'size': 13.5, 'bold': True, 'color': INK})])
    text(sl, x + Inches(0.1), y0 + Inches(1.45), bw - Inches(0.2), Inches(1.2), [(d, {'size': 12.5, 'color': MUTED})])
text(sl, Inches(0.5), Inches(6.0), Inches(12.3), Inches(0.9), [('Orange = steps driven by an Agentforce agent (Bouygues Deal Agent for the seller, Assistant Bouygues Pro for the customer). Everything else is standard Communications Cloud: EPC catalog, ESM quoting and ordering, Order Management.', {'size': 13, 'color': MUTED})])

# 3 Personas
sl = prs.slides.add_slide(BL); header(sl, None, 'People and agents')
ppl = [('Thomas Martin', 'Account Executive, Bouygues', 'Builds the deal with the Bouygues Deal Agent in the ESM screens'),
       ('Claire Moreau', 'Sales Manager, Bouygues', 'Approves profile price adjustments with a clear profitability view'),
       ('Sophie Durand', 'Customer Admin, Groupe Horizon', 'Manages the fleet in the Bouygues Pro portal'),
       ('Marc Dubois', 'Deputy Customer Admin', 'Orders lines for new hires in the Bouygues Pro portal'),
       ('Bouygues back office', 'Order Management', 'Fulfils sub-orders, activates lines, approves changes')]
cols = [RGBColor(1, 112, 211), RGBColor(6, 165, 154), ORANGE, RGBColor(218, 159, 1), MUTED]
cw, x0 = Inches(2.35), Inches(0.5)
for i, (n, r, j) in enumerate(ppl):
    x = x0 + i * (cw + Inches(0.14)); y = Inches(1.55)
    rect(sl, x, y, cw, Inches(3.3), PANEL, MSO_SHAPE.ROUNDED_RECTANGLE)
    o = rect(sl, x + cw / 2 - Inches(0.45), y + Inches(0.25), Inches(0.9), Inches(0.9), cols[i], MSO_SHAPE.OVAL)
    text(sl, x + cw / 2 - Inches(0.45), y + Inches(0.25), Inches(0.9), Inches(0.9), [(''.join(p[0] for p in n.split()[:2]).upper(), {'size': 22, 'bold': True, 'color': WHITE})], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(sl, x + Inches(0.1), y + Inches(1.3), cw - Inches(0.2), Inches(1.9), [(n, {'size': 16, 'bold': True}), (r, {'size': 12, 'color': RGBColor(1, 112, 211)}), (j, {'size': 12, 'color': MUTED})], align=PP_ALIGN.CENTER)
for i, (a, d) in enumerate([('Bouygues Deal Agent (seller)', 'Employee agent in the Agentforce panel on ESM opportunity and quote pages: creates the opportunity from meeting notes, recommends profiles, builds and checks the quote, prices and price adjustments, submits for approval, proposal, contract and amendments.'),
                            ('Assistant Bouygues Pro (customer)', 'Service agent in the Bouygues Pro portal (Enhanced Chat with rich cards, plus the in-portal assistant): profiles and seats, subscriber lines, number checks, orders, change requests and amendments – always within the contract.')]):
    x = Inches(0.5) + i * Inches(6.25)
    rect(sl, x, Inches(5.05), Inches(6.05), Inches(1.9), NAVY, MSO_SHAPE.ROUNDED_RECTANGLE)
    text(sl, x + Inches(0.2), Inches(5.15), Inches(5.7), Inches(1.75), [(a, {'size': 15, 'bold': True, 'color': SKY}), (d, {'size': 12, 'color': WHITE})])

def table_slide(num, title, sub, cols, rows, widths, note=None, size=12):
    sl = prs.slides.add_slide(BL); header(sl, num, title, sub)
    x0, y = Inches(0.5), Inches(1.5); tw = Inches(12.3)
    t = sl.shapes.add_table(len(rows) + 1, len(cols), x0, y, tw, Inches(0.5) * (len(rows) + 1)).table
    for i, w in enumerate(widths): t.columns[i].width = int(tw * w)
    for j, c in enumerate(cols):
        cell = t.cell(0, j); cell.text = c; cell.fill.solid(); cell.fill.fore_color.rgb = NAVY
        p = cell.text_frame.paragraphs[0]; p.runs[0].font.size = Pt(size + 1); p.runs[0].font.bold = True; p.runs[0].font.color.rgb = WHITE
    for i, r in enumerate(rows):
        for j, v in enumerate(r):
            cell = t.cell(i + 1, j); cell.text = v; cell.fill.solid(); cell.fill.fore_color.rgb = PANEL if i % 2 == 0 else WHITE
            for p in cell.text_frame.paragraphs:
                for run in p.runs: run.font.size = Pt(size); run.font.color.rgb = INK; run.font.bold = (j == 0)
    if note: text(sl, Inches(0.5), Inches(6.55), Inches(12.3), Inches(0.5), [(note, {'size': 12, 'color': MUTED})])
    return sl


def uc(num, title, sub, items, shots, caps):
    sl = prs.slides.add_slide(BL); header(sl, num, title, sub)
    bullets(sl, Inches(0.5), Inches(1.45), Inches(4.6), Inches(5.5), items, size=12.5)
    n = len(shots); x0, y0, aw, ah = Inches(5.3), Inches(1.5), Inches(7.6), Inches(5.3)
    if n == 1:
        picture(sl, shots[0], x0, y0, aw, ah - Inches(0.4)); caption(sl, x0, y0 + ah - Inches(0.35), aw, caps[0])
    else:
        hh = (ah - Inches(0.9)) // 2
        for i, f in enumerate(shots[:2]):
            yy = y0 + i * (hh + Inches(0.45)); picture(sl, f, x0, yy, aw, hh); caption(sl, x0, yy + hh + Inches(0.03), aw, caps[i])
    return sl

uc('1', 'Design time: product model and profile templates', 'Vlocity Product Console · Product Designer · Pricing Designer · ESM templates',
   [('h', 'What we show'), 'Catalogs: Mobile Offers (Plans, Plan with Device, Handsets) and Add On for mobile; Enterprise Catalog → Fixe (Internet Pro, Voix Pro, Réseau Pro) for fixed offers',
    'Bundle structure, e.g. Forfait Pro 5G 100 Go + Smartphone: plan, SIM, services, options, smartphone choice',
    'Attributes: calls, data, SMS/MMS, commitment; device make, model, colour, storage', 'Prices from pricing elements on the components: plan by commitment (e.g. 100 Go: 25 / 37 / 33 €), SIM card fee, handset, options; B2B price list with volume tiers; contract price per profile on top',
    'Profiles as ESM templates: 5 quote templates (source = Template Quote) and 4 order templates (source = Template Order), categories "Mobile / Fixe Grands Comptes", tags by role, offer type and segment',
    ('h', 'Why it matters'), 'One governed catalog; profiles are reusable templates, not spreadsheets'],
   ['raw_pd_structure2.png', 'raw_dt_tquote_details.png'], ['Product Designer – bundle structure', 'Quote template source: record type "Template Quote" on the B2B price list'])

uc('2', 'Rules that keep every quote and order valid', '61 product relationships · 40 configuration rules · Bouygues checks · deal desk thresholds',
   [('h', 'What we show'), 'Relies On (21): internet service needs an Accès on the same site; 2nd SIM option needs the unlimited plan',
    'Modify Attributes (40): plan + smartphone forces a 24 or 36 month commitment', '40 configuration rules with conditions and actions, evaluated live in the cart',
    'Bouygues checks run by the Deal Agent on every quote: one fixed offer per site · 24/36 months in smartphone bundles · max 9 no-commitment lines',
    'Deal desk: approval when any profile price adjustment is above 7 % (seller authority) or the overall deal margin is below 30 %; no profile below a 20 % margin', 'Contract rules in the portal: contracted profiles and prices only, seat limits, number checks, Bouygues approval of changes',
    ('h', 'Why it matters'), 'Agents and people follow exactly the same rules'],
   ['crop_rel_modify.png', 'crop_rel_relies.png'], ['Modify Attributes – commitment rule', 'Relies On – service needs the site access'])

# Where to show it
table_slide('W', 'Where to show it in Salesforce', 'List views built for the demo – all named "Bouygues – …"',
    ['App → tab', 'List view', 'What it shows'],
    [['Vlocity Product Designer → Catalogs', 'Bouygues – Catalogs', 'Mobile Offers (Plans, Plan with Device, Handsets), Add On, Enterprise Catalog → Fixe (Internet Pro, Voix Pro, Réseau Pro)'],
     ['Vlocity Product Designer → Products', 'All products · Mobile plans, phones, options · Fixed offers', 'Bundle STRUCTURE, DETAILS (attributes), PRICING tabs'],
     ['Vlocity Product Designer → Attributes / Attribute Categories', 'Bouygues – Attributes · Attribute categories', 'Plan, handset, access and service attributes and their groups'],
     ['Vlocity Product Designer → Product Relationships', 'Site Accès rules · All product rules', 'Relies On and Modify Attributes rules'],
     ['Vlocity Pricing Designer → Price Lists / Promotions', 'B2B price list · Promotions', 'Entries, volume tiers, promotions'],
     ['Enterprise Sales → Sales Config Templates / Tags', 'Templates – Bouygues Profiles · Template tags', 'Quote and order profile templates, customer order templates'],
     ['Enterprise Sales → Opportunities / Quotes / Orders / Cases', 'Demo opportunities · Demo quotes · Demo orders · Change requests to approve', 'The deals, orders and change requests of the demo customers'],
     ['App Launcher → Accounts / Contacts / Contracts / Assets', 'Demo customers · Demo contacts · Framework contracts · Groupe Horizon lines', 'Customers, admins and directories, contracts, lines with usage']],
    [0.27, 0.33, 0.40], size=10)

uc('3', 'Seller: from meeting notes to profile quote', 'Bouygues Deal Agent in the Agentforce panel on the ESM screens',
   [('h', 'Flow'), 'Paste the meeting notes → the agent creates the opportunity (stage, close date, amount, sites)',
    'Recommends profiles and line counts: Directeur 100 · Commercial 1,000 · Technicien 300 · Bureau 200 · Site Pro × 3 sites',
    'Builds the enterprise quote with standard ESM actions: sites as members, one quote group per profile with planned lines',
    'Links fixed offers to the site Accès, reprices, runs the Bouygues checks', 'KPIs per profile, 12 % Technicien price adjustment → flagged for deal desk approval → submitted (quote In Review) → approved by the deal desk (quote Approved)',
    ('h', 'Why it matters'), 'Days of spreadsheet work become minutes, inside the rules'],
   ['raw_st_quote.png', '04_deal_agent_quote_panel.png'], ['Enterprise quote built by the agent from the profile templates', 'Deal Agent on the quote: KPIs and deal desk flag'])

uc('4', 'Proposal, framework contract and amendment', 'The contract keeps the profiles',
   [('h', 'Flow'), 'Proposal PDF generated by the agent and attached to the quote', 'Signed quote → framework contract 00000106 (36 months), one line per profile with quantity and negotiated price',
    'Customer: "We need 40 more Technicien lines" → agent: 27 left at the contract price, 13 need an amendment → yes → amendment quote at the contracted price → agent applies it (30 → 43)',
    ('h', 'Why it matters'), 'Every later order and change is checked against the contract'],
   ['raw_st_contract.png', '14_seller_applies_amendment.png'], ['Framework contract – one line per profile', 'Deal Agent applies the signed amendment'])

uc('5', 'Customer: portal ordering to active lines', 'Bouygues Pro portal (Experience Cloud) – customer admin Marc Dubois',
   [('h', 'Flow'), 'Marc signs in: active lines, monthly spend, seats left per profile, framework contract',
    'Orders 2 Bureau lines in one order – one row per subscriber, contract price shown',
    'Real ESM Enterprise Order under his own user: template applied, subscribers grouped in the profile',
    'Create Final Orders → master order + one sub-order per subscriber, billed to Groupe Horizon – Facturation',
    'Order Management activates each sub-order → active assets, about 8 minutes, no manual step',
    ('h', 'Why it matters'), 'Self-service ordering on the same data model as the seller'],
   ['raw_po_order_form.png', 'raw_st_master.png'], ['Order new lines – several subscribers in one order', 'Master order with one sub-order per subscriber'])

uc('6', 'Customer assistant and changes (MACD)', 'Assistant Bouygues Pro · ESM change orders',
   [('h', 'Assistant Bouygues Pro'), 'Rich cards in Enhanced Chat: profiles and seats, subscriber lines, orders, number check, change requests, amendments',
    ('h', 'Changes'), 'Suspend · reactivate · device swap · profile change · disconnect', 'Customer requests → Bouygues approves → standard change order from the existing assets → Order Management updates the line',
    ('h', 'Why it matters'), 'The customer self-serves; Bouygues keeps control'],
   ['16_chat_cards.png', 'raw_po_changes2.png'], ['Profiles card in Enhanced Chat', 'Change requests and amendments in the portal'])


def persona(num, name, role, login, steps, shot, cap):
    sl = prs.slides.add_slide(BL); header(sl, num, name, role)
    rect(sl, Inches(0.5), Inches(1.45), Inches(4.6), Inches(1.05), NAVY, MSO_SHAPE.ROUNDED_RECTANGLE)
    text(sl, Inches(0.65), Inches(1.5), Inches(4.35), Inches(0.95), [('How to log in', {'size': 12, 'bold': True, 'color': SKY, 'after': 2}), (login, {'size': 11.5, 'color': WHITE})])
    runs = [('What to do in the demo', {'size': 14, 'bold': True, 'color': NAVY, 'after': 6})]
    for i, st in enumerate(steps): runs.append((f'{i+1}.  {st}', {'size': 12.5, 'after': 6}))
    text(sl, Inches(0.5), Inches(2.7), Inches(4.6), Inches(4.3), runs)
    picture(sl, shot, Inches(5.3), Inches(1.5), Inches(7.6), Inches(4.9)); caption(sl, Inches(5.3), Inches(6.5), Inches(7.6), cap)


table_slide('T', 'Order templates follow the framework contract', 'Customer-specific ESM order templates, generated from the contract with standard template actions',
    ['When', 'What happens (standard ESM actions)', 'Result'],
    [['Contract activated', 'For each profile: Create Cart → Apply Template (or Add Product if the bundle changed) → Save Template', '"Groupe Horizon – Profil Technicien (commande)" … Approved'],
     ['Relationship', 'Template fields: Customer Account, Framework Contract, Profile · contract line → Order Template · tags (customer, "Contrat 00000106", profile)', 'Each template is provably the customer\'s and the contract\'s'],
     ['Contract changes a profile (new handset, new plan)', 'Automatic re-sync of that contract: new version Approved, previous version Obsolete (Delete Template to clean up)', 'Next portal order builds the new bundle'],
     ['Portal order', 'Contract line\'s Order Template, or Search Template (Contract + Profile, Approved); generic template only as fallback', 'Order matches what was sold, at the contract price'],
     ['Safety net', 'If template content ≠ contract line product, the order is stopped and a back-office case is opened', 'Nothing wrong is ordered or mispriced']],
    [0.2, 0.5, 0.3], note='Quantity and price changes need no template change: seats and contract prices are read from the contract on every order.', size=11.5)

# Personas: how to log in
table_slide('P', 'How to play each persona', 'One admin login – the portal personas are opened from their contact, no extra passwords',
    ['Persona', 'Plays as', 'How to open', 'Where they work'],
    [['Thomas Martin – Account Executive', 'Admin user (Alex Morgan)', 'Enterprise Sales → Opportunities → "Bouygues – Demo opportunities" → Agentforce panel → Bouygues Deal Agent', 'Opportunities, Quotes (ESM screens)'],
     ['Claire Moreau – Sales Manager (deal desk)', 'Admin user (Alex Morgan)', 'Same session – the quote flagged "Approval required" (Quotes → "Bouygues – Demo quotes")', 'Deal Agent deal desk review → "Approve the deal with the comment …" (or Approval History → Approve)'],
     ['Sophie Durand – Customer Admin', 'Portal user (Partner Community)', 'Contacts → Sophie Durand → ▾ → Log in to Experience as User', 'Bouygues Pro portal + Assistant Bouygues Pro'],
     ['Marc Dubois – Deputy Customer Admin', 'Portal user (Partner Community)', 'Contacts → Marc Dubois → ▾ → Log in to Experience as User', 'Bouygues Pro portal'],
     ['Hélène Marchand (Groupe Altea) and the demo customer admins', 'Portal users (Partner Community)', 'Contacts → "Bouygues – Demo contacts" → admin → ▾ → Log in to Experience as User', 'Bouygues Pro portal (after the contract is activated)'],
     ['Bouygues back office', 'Admin user (Alex Morgan)', 'Enterprise Sales → Cases → "Bouygues – Change requests to approve"', 'Change request approval panel → Approve / Reject; Order Management runs automatically']],
    [0.24, 0.17, 0.37, 0.22], note='Portal URL: https://esm264.my.site.com/bouyguespro/ – log out of the portal (top right) to return to the admin session.', size=10.5)

persona('P1', 'Thomas Martin – Account Executive', 'Seller · Bouygues Deal Agent in the ESM screens',
    'Salesforce (admin user) → Enterprise Sales → Opportunities → Agentforce panel → select "Bouygues Deal Agent"',
    ['Paste the meeting notes: "Create an opportunity named \"Groupe Altea – Mobile & Fixed Fleet 2027\" …"', 'Name the records in every prompt (copy them from the script): "Recommend the profiles for the opportunity \"Groupe Altea – Mobile & Fixed Fleet 2027\""', 'Build the quote "Groupe Altea – Mobile & Fixed Fleet 2027" with the profiles and sites', '"Check the quote \"Groupe Altea – Mobile & Fixed Fleet 2027\" against the Bouygues rules"', '"Give me the KPIs of the quote …", then apply a 12% price adjustment on Technicien', 'Submit for deal desk approval, generate the proposal; later: apply the signed amendment quotes by name'],
    '14_seller_applies_amendment.png', 'Bouygues Deal Agent in the Agentforce panel on the ESM quote')
persona('P2', 'Claire Moreau – Sales Manager', 'Deal desk · approves profile price adjustments with the profitability view',
    'Same admin session → Quotes → "Bouygues – Demo quotes" → the quote with "Approval required"',
    ['Ask the Deal Agent: "Review this deal for the deal desk: should I approve the 12% price adjustment on Technicien?"', 'Rule: any profile price adjustment above 7 %, or an overall deal margin below 30 %, needs approval', 'The agent explains the risk, the highest safe price adjustment, the benchmark and the term trade', 'Ask the agent: "Approve the deal with the comment …" – the Approval Request is approved with the comment and the quote status moves to Approved; the seller then creates and activates the framework contract'],
    '04_deal_agent_quote_panel.png', 'KPIs and the deal desk flag on the quote')
persona('P3', 'Sophie Durand – Customer Admin', 'Groupe Horizon · Bouygues Pro portal',
    'Contacts → Sophie Durand → ▾ → Log in to Experience as User',
    ['Overview: active lines, spend, seats left, framework contract', 'Advisor tab: what to change and why (savings, roaming, unused lines)', 'Profiles & prices: contract price, Change package; Lines → Actions → request a change', 'Chat: "Are our profiles still right for us?" · "Order 1 Commercial line for Hugo Martin" (order check)', 'Profile full? Ask the assistant for more seats (amendment)'],
    'raw_po_home_sophie.png', 'Sophie\'s overview in the Bouygues Pro portal')
persona('P4', 'Marc Dubois – Deputy Customer Admin', 'Groupe Horizon · orders lines for new hires',
    'Contacts → Marc Dubois → ▾ → Log in to Experience as User',
    ['+ Order lines → choose the profile (e.g. Bureau)', '+ Add subscriber for each person; optional number to port', 'Place order: one Enterprise Order, contract price applied', 'Orders tab: follow it to Completed (≈ 8 minutes)', 'Lines tab: the new lines are active'],
    'raw_po_order_form.png', 'Order new lines – several subscribers in one order')
persona('P5', 'Bouygues back office', 'Approves customer change requests · Order Management fulfils',
    'Admin session → Enterprise Sales → Cases → "Bouygues – Change requests to approve"',
    ['A bell notification arrives for every new quote, amendment quote, contract and change request – click it to open the record', 'Open the change request created from the portal or the assistant', 'Change request approval panel: customer, lines and checks (active contract, lines belong to the customer, line state, seats in the target profile)', 'Approve change (with a comment) – the standard ESM change order runs', 'Or Reject with a reason – the customer sees it in the portal', 'Portal status: Awaiting approval → Approved → Done'],
    'intel_backoffice_approval.png', 'Enterprise Sales – Change request approval panel')

# MACD
table_slide('M1', 'Changes (MACD) and amendments', 'Customer requests in the portal or via the assistant · Bouygues approves · standard ESM change order',
    ['Change', 'Customer does', 'ESM change order (from the existing assets)', 'Result on the line'],
    [['Suspend', 'Lines → Actions → Suspend (e.g. employee on leave)', 'Asset to Quote → action Suspend → Create Final Orders → Order Management', 'Status Suspended – number kept'],
     ['Reactivate', 'Lines → Actions → Reactivate', 'Action Resume on the suspended line', 'Status Active again'],
     ['Replace device', 'Lines → Actions → Replace device', 'Action Change with sub-action Replace on the handset line only', 'New handset; plan and number unchanged'],
     ['Change profile', 'Lines → Actions → Change profile → new profile', 'New line ordered in the target profile (same number) + old line disconnected; refused if the target profile is full', 'Subscriber moves profile, seat counts update'],
     ['Disconnect', 'Lines → Actions → Disconnect', 'Action Disconnect (provisioning status Deleted)', 'Line Disconnected – frees a seat in the profile'],
     ['Amendment (+ seats)', '"We need 40 more Technicien lines": the assistant answers with the seats left and the shortfall', 'Amendment quote at the contract price for the shortfall → Deal Agent applies it to the framework contract', 'Contract quantity updated (e.g. Technicien 30 → 42)'],
     ['Change package (whole profile)', 'Profiles & prices → Change package → keep the existing lines or move them', 'Amendment quote; if moving: per line a new plan line (same number, phone kept) + old line disconnected', 'Contract and lines keep the history: old package until the switch date, new one from it']],
    [0.13, 0.25, 0.40, 0.22], note='Approval in the demo: the back office approves or rejects in the Change request approval panel (Enterprise Sales → Cases) – each new request also raises a bell notification; an approved change then runs automatically. In the chat, numbers can be typed as on the phone (06 60 10 00 00, +33 6…) or by subscriber name. Every change is checked against the contract (profiles and seats).', size=10.5)

sl = prs.slides.add_slide(BL); header(sl, 'M2', 'Change flow end to end', 'Example: suspend a line')
for i, (f, c) in enumerate([('raw_po_line_menu.png', '1 · Customer picks the change on the line'), ('raw_po_change_dialog.png', '2 · Request a change (details, new profile…)'),
                            ('raw_macd_case.png', '3 · Bouygues approves – ESM change order created'), ('raw_macd_asset.png', '4 · Line updated by Order Management (Suspended)')]):
    x = Inches(0.5) + (i % 2) * Inches(6.25); y = Inches(1.45) + (i // 2) * Inches(2.85)
    picture(sl, f, x, y, Inches(6.05), Inches(2.4)); caption(sl, x, y + Inches(2.42), Inches(6.05), c)


# Content-change amendment
uc('M3', 'Amendment: change the package of a profile', 'The customer decides what happens to the lines already in use',
   [('h', 'Customer chooses'), '"Keep their current package": lines in use stay, only free seats get the new package',
    '"Move them": lines in use switch on the approval date, phone kept',
    ('h', 'Bouygues'), 'One amendment quote within a minute; repeat requests ignored',
    ('h', 'Contract (Groupe Altea: 42 seats, 2 in use)'), 'Keep: 50 Go line 42 → 2, new 100 Go + Smartphone line for 40 – no back-office approval',
    'Move: old line end-dated (history), new line for 42; back office approves one change request',
    ('h', 'Automatically'), 'Order template rebuilt: new orders get the new package'],
   ['intel_portal_change_package_scope.png'], ['Change the Technicien package – keep or move the existing lines'])

# Agent intelligence
table_slide('I1', 'Agent intelligence – beyond automation', 'The agent interprets, compares options and recommends; people decide',
    ['Use case', 'Who', 'What the agent works out', 'Then'],
    [['Fleet right-sizing advisor', 'Sophie (portal, assistant, chat) · Thomas (account review)', '3 months of usage per line vs the contract: over-allowance, roaming outside Europe, unused and light users; compares moving some users with changing the whole package; checks seats left', 'Change request, seat amendment, package change or renewal rebalance'],
     ['Email / tender → proposal', 'Thomas, Deal Agent', 'Reads the free text (roles, travel, data needs, sites, budget); maps it to profiles with the reason for each, list price, price adjustment implied, what to clarify', 'Quote built from the plan'],
     ['Deal desk counter-proposal', 'Claire, Deal Agent', 'Margin per profile vs guardrails, safe price adjustment per profile, benchmark with accepted deals, effect of a longer commitment', 'Approve, counter or longer term'],
     ['Order check', 'Sophie / Marc, portal and assistant', 'Job title that fits another profile (from the directory), existing line, duplicates, RIO missing', 'Place anyway or switch profile']],
    [0.17, 0.2, 0.43, 0.2], note='Groupe Horizon: 1,509 lines analysed, €1,337/month out of bundle → about €553/month saved now and €1,611/month at renewal, with seat checks across recommendations; requests already raised are shown "In progress" and not counted twice.', size=11.5)

uc('I2', 'Fleet advisor – what to change and why', 'Portal Advisor tab · Assistant Bouygues Pro · Enhanced Chat',
   [('h', 'What the agent found'), '24 Commercial users roam outside Europe (€768/month): move to Directeur, about cost-neutral, 17 seats by amendment',
    '34 heavy Technicien users: move to Commercial (−€155/month) rather than changing the whole package (+€3,023/month)', '6 Directeur lines unused for 60+ days: suspend (−€399/month)',
    '190 light Commercial users: rebalance seats at renewal (−€1,611/month)', ('h', 'Then'), 'One click (or "Do the recommendation to move the heavy Technicien users") creates one change request for those 34 lines only – never the whole profile',
    'The Advisor then lists it "In progress" and stops recommending it until it is completed'],
   ['intel_portal_advisor_cards.png', 'intel_portal_advisor_inprogress.png'], ['Portal – Fleet advisor', 'Requests in progress are not recommended again'])

uc('I3', 'Order check and seller reasoning', 'Portal order check · Deal Agent: tender interpretation and deal desk review',
   [('h', 'Order check (portal / assistant)'), 'Hugo Martin is "Technicien réseau terrain" in the directory and already has a line: the order waits for confirmation',
    ('h', 'Deal Agent – customer email'), '"120 field engineers, 40 sales across Europe and sometimes the Middle East, board of 6, 3 offices, budget 7k" → Directeur 6, Commercial 55 (incl. 15 heavy data users), Technicien 105, Bureau 25, Site Pro × 3; asks how many travel outside Europe',
    ('h', 'Deal Agent – deal desk'), 'Technicien price adjustment 12 % (margin 22.3 %, highest safe 14.5 %), deal margin 48.7 % vs accepted deals 54.4 %: approve, and ask 48 months to lift margin to 60.9 %', 'Claire decides in the chat: the agent records the approval (or rejection) on the real Approval Request with her comment – quote status Approved'],
   ['intel_portal_order_review.png'], ['Order check before the order is placed'])

table_slide('I4', 'Where the intelligence comes from', 'Three things Bouygues already has – the agent reasons over them and never invents a number',
    ['Data', 'What the advisor uses', 'Stored in the demo', 'Source in production'],
    [['Contract', 'Profiles, seats, contract price per line, commitment and end dates', 'ESM framework contract (contract lines, one group per profile)', 'Same – created by quote-to-contract'],
     ['Fleet', 'Subscriber, profile, plan, phone and status of every line', 'Assets of the customer (one per mobile line)', 'Same – created by Order Management'],
     ['Usage', 'Avg data per month, months over allowance, out-of-bundle €, roaming days outside Europe, last usage', 'Five usage fields on each line – section "Line usage (fleet advisor)" on the asset page (sample 3-month data); list view "Bouygues – Groupe Horizon lines"', 'Bouygues usage / billing, loaded monthly (MuleSoft, scheduled load or Data Cloud)'],
     ['Directory', 'Job titles for the order check', 'Contacts of the customer account', 'Customer HR directory or upload']],
    [0.13, 0.33, 0.30, 0.24], note='Rules price every option at the customer\'s contract rates; the agent ranks, explains and acts on request (change request approved by the back office). In production only the usage source changes.', size=11.5)

# Live journey + demo customers
uc('J1', 'Live journey with a new customer', 'Groupe Altea – or any of the ten demo customers – from meeting notes to portal orders',
   [('h', 'Seller and deal desk'), 'Opportunity from the meeting notes; profiles reasoned by the agent; quote from templates with the customer sites', 'Rules check, KPIs, 12 % on Technicien → deal desk review with counter-proposal → approval',
    ('h', 'Contract'), 'Framework contract created and activated; customer order templates built automatically and tagged',
    ('h', 'Customer'), 'The admin logs in to the portal: contract profiles, seats and prices; orders lines; asks for more seats or a better package (amendments)'],
   ['intel_portal_meridien.png'], ['A new customer admin (Groupe Méridien) before the contract'])
table_slide('D1', 'Ten demo customers ready for the journey', 'Accounts, sites, admin, directory · six admins with a portal login · reset and reuse after each run',
    ['Customer', 'Industry', 'Sites', 'Telecom admin'],
    [["Groupe Méridien", "Transportation", "Marseille, Lyon, Lille", "Élodie Rousseau · portal"], ["Atelier Navarre", "Manufacturing", "Paris, Tours", "Margaux Delmas · portal"], ["Clinéa Santé", "Healthcare", "Bordeaux, Toulouse, Montpellier", "Nathalie Vidal · portal"], ["Batiloire Construction", "Construction", "Nantes, Angers, Rennes", "Olivier Leroux · portal"], ["Verdance Énergie", "Energy", "Lyon, Grenoble, Dijon", "Claire Fontaine · portal"], ["Hôtels Riviera Azur", "Hospitality", "Nice, Cannes, Antibes", "Isabelle Ferrand · portal"], ["TransAlpes Logistique", "Transportation", "Grenoble, Chambéry, Annecy", "Patrick Berger"], ["Banque Solidaire du Nord", "Banking", "Lille, Amiens, Rouen", "Anne Dupuis"], ["Agrinova Coopérative", "Agriculture", "Reims, Troyes, Châlons-en-Champagne", "Marc Thibault"], ["Numéria Services", "Technology", "Paris La Défense, Rennes, Sophia Antipolis", "Stéphane Morin"]],
    [0.27, 0.17, 0.34, 0.22], size=9.5)

# 10 Close
sl = prs.slides.add_slide(BL); header(sl, None, 'What the business team should take away')
pts = [('One platform', 'Catalog, profiles, quote, contract, order, fulfilment and changes on one data model – no separate custom application.'),
       ('Agentic where it helps', 'The Deal Agent removes the spreadsheet work and reasons on deals; the assistant lets customers self-serve and tells them what to change.'),
       ('Rules everywhere', 'Relationships, configuration rules, Bouygues checks and contract limits apply to people and agents alike.'),
       ('Standard ESM', 'Quote templates, quote/order groups, Create Final Orders and Order Management – configured, not rebuilt.')]
for i, (t, d) in enumerate(pts):
    x = Inches(0.5) + (i % 2) * Inches(6.25); y = Inches(1.6) + (i // 2) * Inches(2.45)
    rect(sl, x, y, Inches(6.05), Inches(2.2), PANEL, MSO_SHAPE.ROUNDED_RECTANGLE); rect(sl, x, y, Inches(0.12), Inches(2.2), ORANGE if i == 1 else SKY)
    text(sl, x + Inches(0.35), y + Inches(0.25), Inches(5.5), Inches(1.8), [(t, {'size': 20, 'bold': True, 'color': NAVY}), (d, {'size': 14})])
text(sl, Inches(0.5), Inches(6.55), Inches(12.3), Inches(0.4), [('Out of scope for this demo (talk track only): Siebel synchronisation, BSS billing, renewals.', {'size': 12, 'color': MUTED})])

out = '/workspace/Atlas/deck/Bouygues_Demo_Use_Cases.pptx'
prs.save(out); print('saved', out, len(prs.slides), 'slides')
