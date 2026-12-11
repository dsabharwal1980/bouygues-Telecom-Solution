"""Combined demo script – all personas (Bouygues Telecom Entreprises agentic ESM demo)."""
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

NAVY = RGBColor(0x02, 0x2C, 0x5F); MUTED = RGBColor(0x5C, 0x6C, 0x82); ORANGE = RGBColor(0xC2, 0x5E, 0x10)
OUT = '/workspace/Atlas/deliverables/Bouygues_Combined_Demo_Script.docx'
SH = '/workspace/Atlas/video/shots_intel/'; SV = '/workspace/Atlas/video/shots/'; SD = '/workspace/Atlas/deliverables/screens/'

d = Document()
st = d.styles['Normal']; st.font.name = 'Calibri'; st.font.size = Pt(10.5)
for s in d.sections: s.left_margin = s.right_margin = Cm(1.8); s.top_margin = s.bottom_margin = Cm(1.6)
for lvl, size in ((1, 16), (2, 13), (3, 11.5)):
    h = d.styles[f'Heading {lvl}']; h.font.name = 'Calibri'; h.font.size = Pt(size); h.font.color.rgb = NAVY

def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr(); sh = OxmlElement('w:shd'); sh.set(qn('w:val'), 'clear'); sh.set(qn('w:color'), 'auto'); sh.set(qn('w:fill'), hexcolor); tcPr.append(sh)
def widths(t, ws):
    t.autofit = False
    for gc, w in zip(t._tbl.tblGrid.findall(qn('w:gridCol')), ws): gc.set(qn('w:w'), str(int(Cm(w).twips)))
    for r in t.rows:
        for c, w in zip(r.cells, ws): c.width = Cm(w)
def p(text='', bold_lead=None, size=None, color=None, italic=False, after=4):
    x = d.add_paragraph()
    if bold_lead: r = x.add_run(bold_lead + ' '); r.bold = True
    r = x.add_run(text); r.italic = italic
    if size: r.font.size = Pt(size)
    if color: r.font.color.rgb = color
    x.paragraph_format.space_after = Pt(after); return x
def bullets(items):
    for it in items: d.add_paragraph(it, style='List Bullet').paragraph_format.space_after = Pt(1)
def say(text):
    """What to type in an agent window – shaded box."""
    t = d.add_table(rows=1, cols=1); t.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = t.rows[0].cells[0]; shade(c, 'EAF2FB'); c.text = ''
    r = c.paragraphs[0].add_run('Type:  '); r.bold = True; r.font.color.rgb = NAVY; r.font.size = Pt(9.5)
    r = c.paragraphs[0].add_run(text); r.font.size = Pt(9.5)
    widths(t, [17.4]); d.add_paragraph().paragraph_format.space_after = Pt(0)
def steps(rows):
    t = d.add_table(rows=1, cols=4); t.style = 'Table Grid'
    hdr = ['#', 'Who · where', 'Do', 'The audience sees / talk track']
    for i, h in enumerate(hdr):
        c = t.rows[0].cells[i]; c.text = ''; r = c.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(9); r.font.color.rgb = RGBColor(255, 255, 255); shade(c, '022C5F')
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ''; para = cells[i].paragraphs[0]
            if i == 2 and v.startswith('» '):
                r = para.add_run('Type: '); r.bold = True; r.font.size = Pt(9); r.font.color.rgb = NAVY; v = v[2:]
            r = para.add_run(v); r.font.size = Pt(9)
    widths(t, [0.8, 3.2, 7.2, 6.2]); d.add_paragraph().paragraph_format.space_after = Pt(0)
def img(path, w=15.5, cap=None):
    try: d.add_picture(path, width=Cm(w)); d.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    except Exception as e: p(f'[screenshot missing: {path}]', color=MUTED); return
    if cap: c = p(cap, size=8.5, color=MUTED, italic=True); c.alignment = WD_ALIGN_PARAGRAPH.CENTER

# ---------- cover ----------
t = d.add_paragraph(); r = t.add_run('Bouygues Telecom Entreprises'); r.font.size = Pt(12); r.font.color.rgb = MUTED
t = d.add_paragraph(); r = t.add_run('Agentic quote-to-order on Salesforce ESM'); r.bold = True; r.font.size = Pt(24); r.font.color.rgb = NAVY
t = d.add_paragraph(); r = t.add_run('Combined demo script – all personas, with what to click and what to type'); r.font.size = Pt(13)
p('Org esm264 · version of 11 December 2026 · about 60 minutes (a 30-minute cut is given at the end)', size=10, color=MUTED, after=12)

d.add_heading('The story in one paragraph', 2)
p('Groupe Altea, a new enterprise customer, asks Bouygues for a mobile fleet and site connectivity. The seller builds a profile-based offer with the Bouygues Deal Agent, '
  'the deal desk reviews the profile price adjustment with the agent\'s counter-proposal, the framework contract is created and activated, and the customer\'s order templates appear by themselves. '
  'Hélène, Altea\'s telecom manager, orders lines in the Bouygues Pro portal and later asks for more seats and a better package – both run as contract amendments. '
  'Groupe Horizon, an existing customer with 1,500 lines, shows the run phase: the fleet advisor tells Sophie what to change and why, the order check catches mistakes, '
  'and a change request is approved by the Bouygues back office and executed as a standard ESM change order.')

d.add_heading('Personas and how to open each screen', 2)
tp = d.add_table(rows=1, cols=4); tp.style = 'Table Grid'
for i, h in enumerate(['Persona', 'Role', 'Played by / how to open', 'Where they work']):
    c = tp.rows[0].cells[i]; c.text = ''; r = c.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(9); r.font.color.rgb = RGBColor(255, 255, 255); shade(c, '022C5F')
for row in [
    ['Thomas Martin', 'Bouygues seller', 'Admin login (Alex Morgan)', 'Enterprise Sales app · Agentforce panel → Bouygues Deal Agent'],
    ['Claire Moreau', 'Bouygues deal desk', 'Admin login (approver of the deal desk approval process)', 'Enterprise Sales app · quote approval · Bouygues Deal Agent'],
    ['Bouygues back office', 'Approves customer change requests', 'Admin login', 'Enterprise Sales app → Cases → "Bouygues – Change requests to approve" · Change request approval panel'],
    ['Hélène Marchand', 'Groupe Altea – Responsable Télécoms (customer admin)', 'Contacts → Hélène Marchand → ▾ → Log in to Experience as User', 'Bouygues Pro portal · Assistant Bouygues Pro · chat'],
    ['Julien Lefèvre', 'Groupe Altea – deputy admin (optional)', 'Contacts → Julien Lefèvre → Log in to Experience as User', 'Bouygues Pro portal'],
    ['Sophie Durand', 'Groupe Horizon – Responsable Télécoms', 'Contacts → Sophie Durand → Log in to Experience as User', 'Bouygues Pro portal (Advisor tab, chat)'],
    ['Marc Dubois', 'Groupe Horizon – deputy admin', 'Contacts → Marc Dubois → Log in to Experience as User', 'Bouygues Pro portal (orders, line changes)']]:
    cells = tp.add_row().cells
    for i, v in enumerate(row): cells[i].text = ''; r = cells[i].paragraphs[0].add_run(v); r.font.size = Pt(9)
widths(tp, [3.0, 3.6, 5.2, 5.6]); d.add_paragraph()
p('One admin login is enough: the Bouygues personas are played by the admin user; customer personas are opened with "Log in to Experience as User" (use a second browser window or tab for the portal; log out of the portal to come back to the admin).', size=9.5, color=MUTED)

d.add_heading('Before the demo (10 minutes)', 2)
bullets(['Ten more customers are ready for the same journey (Appendix A): use one per demo run, or one per audience.',
         'Groupe Altea starts clean: no opportunity, quote, contract, order or line (checked on 9 Dec). Sites: Lille (12 rue Nationale), Nantes (5 quai de la Fosse), Toulouse (40 allée Jean Jaurès); billing account Groupe Altea – Facturation.',
         'Groupe Horizon: contract 00000106 active, about 1,510 active lines with 3 months of usage; change request 00001027 (Suspend – Lucie Legrand) is waiting for approval.',
         'Open tabs: Enterprise Sales app (Opportunities), the Agentforce panel with Bouygues Deal Agent selected, and a second window for the portal.',
         'Do not open the Groupe Horizon Account page during the demo (it shows a component that is not part of the story). Start from Opportunities.',
         'Agent answers with a record (opportunity, quote) show a clickable card: click it to open the record.'])

# ---------- sample data used in the acts and appendix ----------
import re as _re
def _fit(title):
    t=' '+title.lower()+' '
    rules=[('Directeur','directeur|directrice|director| ceo | cfo | coo | cto |président|president|dg |pdg|general manager|vp |vice president|head of|chief'),
           ('Commercial',"commercial|commerciale|sales|vente|account manager|business developer|ingénieur d'affaires|ingénieure d'affaires|key account|chargé d'affaires|chargée d'affaires|conseiller|conseillère|boutique|événementiel"),
           ('Technicien','technicien|technicienne|technician|engineer|ingénieur|field|terrain|maintenance|installateur|réseau|network|support|chauffeur|livreur|mécanicien|chef de chantier|conducteur|biomédical|infirmi|consultant|logistique'),
           ('Bureau','assistant|assistante|comptable|accountant|office|accueil|receptionist|réception|gouvernante|rh|hr |gestionnaire|administrati|secrétaire|analyste|exploitant')]
    for p,rx in rules:
        if _re.search('('+rx+')',t): return p
    return '–'
OPS=[('01','Orange'),('02','SFR'),('04','Free Mobile')]
def _num(i,j): return f'06 39 98 {i:02d} {j:02d}'
def _rio(i,j):
    op,_=OPS[(i+j)%3]; body=f'{(i*7+j*13)%1000000:06d}'; key='ABCDEFGHJKLMNPQRSTUVWXYZ'[(i+j)%24]+'K'+str((i*j)%10)
    return op+'E'+body+key
def _tbl(header, rows, w):
    t = d.add_table(rows=1, cols=len(header)); t.style = 'Table Grid'
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]; c.text = ''; r = c.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(8.5); r.font.color.rgb = RGBColor(255, 255, 255); shade(c, '022C5F')
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row): cells[i].text = ''; r = cells[i].paragraphs[0].add_run(v); r.font.size = Pt(8.5)
    widths(t, w); d.add_paragraph()

ALT=[('Paul','Garnier','Technicien logistique','Technicien'),('Inès','Roussel','Technicienne de maintenance','Technicien'),('Camille','Henry','Assistante administrative','Bureau'),
     ('Lina','Moreau','Responsable grands comptes – Sales','Commercial'),('Yanis','Lefort','Chargé d\'affaires','Commercial'),('Mathis','Perrot','Directeur logistique','Directeur'),
     ('Zoé','Lemaire','Comptable','Bureau'),('Théo','Charpentier','Technicien entrepôt','Technicien')]
def _alt(k): a,b,t,pf=ALT[k]; port=k%2==0; return (f'{a} {b}',t,pf,_num(10,k) if port else '', _rio(10,k) if port else '', OPS[(10+k)%3][1] if port else '')
HZ=[('Jade','Mallet','Technicienne réseau','Technicien'),('Nathan','Collin','Business developer','Commercial'),('Léna','Picard','Office manager','Bureau'),('Sacha','Renaud','Technicien fibre','Technicien')]
SUBH=['Subscriber','Job title','Profile','Mobile to port','RIO','Current operator']; SUBW=[3.0,3.6,2.2,2.9,2.9,2.8]
def _subrows(rows): return [[n,t,pf,m or '— new number',r or '—',o or '—'] for n,t,pf,m,r,o in rows]
def talk(text):
    """Brief talk track for the act – orange box."""
    t = d.add_table(rows=1, cols=1); c = t.rows[0].cells[0]; shade(c, 'FDF1E7'); c.text = ''
    r = c.paragraphs[0].add_run('Talk track  '); r.bold = True; r.font.color.rgb = ORANGE; r.font.size = Pt(10)
    r = c.paragraphs[0].add_run(text); r.italic = True; r.font.size = Pt(10)
    widths(t, [17.4]); d.add_paragraph().paragraph_format.space_after = Pt(0)
def data(title):
    x = p(title, size=10, color=NAVY, after=2); x.runs[0].bold = True

OPP = 'Groupe Altea – Mobile & Fixed Fleet 2027'; Q1 = OPP; CN = '00000109'
AMD1 = f'Groupe Altea – Avenant contrat {CN} (+12 Technicien)'; AMD2 = f'Groupe Altea – Avenant contrat {CN} (Technicien → Commercial)'
# ---------- Act 0 ----------
d.add_page_break()
d.add_heading('Act 0 – Design time: catalog, rules and templates (8 min)', 1)
talk('"Everything the agents do is driven by the Bouygues catalog and its rules – one data model for sellers, customers and agents. Nothing is hard-coded in the agents: change the catalog or a rule and the seller, the portal and the agents all follow."')
steps([
 ['1', 'Admin · App Launcher → Vlocity Product Designer → tab Catalogs → list view "Bouygues – Catalogs"', 'Open Mobile Offers → its sub-catalogs Plans, Plan with Device, Handsets; then Add On; then Enterprise Catalog → Fixe → Internet Pro, Voix Pro, Réseau Pro. Each catalog shows its description and products.', 'How Bouygues sells: SIM-only plans, plan + smartphone bundles, phones and options for mobile; Internet, voice and network offers per site for fixed.'],
 ['2', 'Same app → tab Products → list view "Bouygues – Mobile plans, phones, options"', 'Open "Forfait Pro 5G 100 Go + Smartphone" → STRUCTURE tab.', 'Bundle structure: the plan Forfait Pro 5G 100 Go, SIM card, mobile services, phone number, roaming, options group and "Choisissez votre smartphone" (handset choice).'],
 ['3', 'Same product → DETAILS tab, then open the child plan "Forfait Pro 5G 100 Go" from STRUCTURE', 'Show the attributes: voice, SMS/MMS, data, network, roaming zone, commitment (24/36 months); on a handset: make, model, colour, storage.', 'Attributes drive configuration and price. Attribute definitions: tab Attributes → "Bouygues – Attributes"; their groups: tab Attribute Categories → "Bouygues – Attribute categories".'],
 ['4', 'Plan "Forfait Pro 5G 100 Go" → PRICING tab (and the bundle\'s PRICING tab)', 'Show the monthly price by commitment (1 year 25 €, 2 years 37 €, 3 years 33 €) on the plan, the SIM card fee and the handset price; on the bundle the entries say "priced on the plan and options" / "one-time fees on the SIM card and handset".', 'Prices come from pricing elements on the components; the bundle adds them up. Price list: App Launcher → Vlocity Pricing Designer → tab Price Lists → "Bouygues – B2B price list" (entries and volume tiers); promotions: tab Promotions → "Bouygues – Promotions".'],
 ['5', 'Vlocity Product Designer → tab Product Relationships → list view "Bouygues – Site Accès rules" (or "Bouygues – All product rules")', 'Open "VPN MPLS sur Fibre relies on Accès (même site)" and "BSIP sur Fibre relies on Accès (même site)"; show the "Modify Attributes" rules per access type (FTTE / FTTH / FTTO).', 'Rule: every fixed offer relies on the Accès of the same site and inherits its access type. The Deal Agent links them automatically; the rules check verifies it.'],
 ['6', 'App Launcher → Enterprise Sales → tab Sales Config Templates → list view "Templates – Bouygues Profiles"', 'Open "Profil Technicien" (quote template): Category, Status Approved, Template Quote link → open it (record type Template Quote) and show its lines; back on the template, the Tags related list. Then open "Profil Technicien (commande)" (order template, Template Order).', 'The profiles the seller (quote templates) and the customer portal (order templates) use. Tags: tab Sales Config Template Tags → "Bouygues – Template tags".'],
 ['7', 'Same list view', 'Open a customer template "Groupe Horizon – Profil Technicien (commande)".', 'Customer, Framework Contract and Profile fields, tags "Groupe Horizon" and "Contrat 00000106": built automatically from the framework contract (Act 2 shows it live).'],
 ['8', 'Talk track', '—', 'Bouygues rules on top of the catalog: deal desk approval when a profile price adjustment is above 7 % or the overall deal margin is below 30 %; seats per profile from the framework contract; changes approved by the back office.']])

d.add_heading('Where to find things (list views built for the demo)', 2)
tw = d.add_table(rows=1, cols=3); tw.style = 'Table Grid'
for i, h in enumerate(['App → tab', 'List view', 'What it shows']):
    c = tw.rows[0].cells[i]; c.text = ''; r = c.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(8.5); r.font.color.rgb = RGBColor(255, 255, 255); shade(c, '022C5F')
for row in [
  ['Vlocity Product Designer → Catalogs', 'Bouygues – Catalogs', 'Mobile Offers, Plans, Plan with Device, Handsets, Add On, Enterprise Catalog, Fixe, Internet Pro, Voix Pro, Réseau Pro'],
  ['Vlocity Product Designer → Products', 'Bouygues – All products · Mobile plans, phones, options · Fixed offers (Fixe)', 'The 77 Bouygues products (code BYTP_…)'],
  ['Vlocity Product Designer → Attributes', 'Bouygues – Attributes', 'Plan, handset, access and service attributes'],
  ['Vlocity Product Designer → Attribute Categories', 'Bouygues – Attribute categories', 'Bouygues Mobile Plan / Access / Fixed Service details, Contract and Other details'],
  ['Vlocity Product Designer → Product Relationships', 'Bouygues – Site Accès rules · All product rules', 'Relies-on and modify-attribute rules (fixed offers ↔ site Accès, options ↔ plans)'],
  ['Vlocity Pricing Designer → Price Lists / Promotions', 'Bouygues – B2B price list · Bouygues – Promotions', 'The B2B price list (entries, volume tiers) and Bouygues promotions'],
  ['Enterprise Sales → Sales Config Templates / Tags', 'Templates – Bouygues Profiles · Bouygues – Template tags', 'Quote and order profile templates, customer order templates; their tags'],
  ['Enterprise Sales → Accounts / Opportunities / Quotes / Orders', 'Bouygues – Demo customers · Demo opportunities · Demo quotes · Demo orders', 'Groupe Horizon, Groupe Altea and the ten demo customers, their deals and orders'],
  ['App Launcher → Contacts / Contracts / Assets', 'Bouygues – Demo contacts · Framework contracts · Groupe Horizon lines', 'Admins and employee directories; framework contracts; Horizon lines with their usage snapshot'],
  ['Enterprise Sales → Cases', 'Bouygues – Change requests to approve · All change requests', 'Customer change requests for the back office']]:
    cells = tw.add_row().cells
    for i, v in enumerate(row): cells[i].text = ''; r = cells[i].paragraphs[0].add_run(v); r.font.size = Pt(8.5)
widths(tw, [4.6, 5.6, 7.2]); d.add_paragraph()

# ---------- Act 1 ----------
d.add_heading('Act 1 – New customer Groupe Altea: from email to approved deal (15 min)', 1)
talk('"Thomas has just met Groupe Altea. Watch the Deal Agent turn his meeting notes into an opportunity, recommend the right profile for each group of people – with the reason – build a standard ESM quote and check it against the Bouygues rules. Then Claire, on the deal desk, gets a reasoned recommendation, not just a margin figure. The agent proposes; Thomas and Claire decide."')
data('The Bouygues rules used in this act (what "check against the Bouygues rules" means)')
_tbl(['Rule','What it says','Where you see it'], [
 ['Profile fit','Each group of people gets the profile that fits its use: travel outside Europe → Directeur (Monde roaming); heavy data, hotspot or video → Commercial; field staff → Technicien; office staff → Bureau; one Profil Site Pro (fixed access) per site.','Step 2 – the agent gives the reason for each profile'],
 ['BYTP-001 · One fixed offer per site','An offer that relies on the site\'s Accès (e.g. Box Pro Fibre, Internet sur Fibre Entreprise, Pack Pro Fixe Maxi) can be ordered only once per site; the Accès itself is shared. Each fixed offer must also be linked to its Accès.','Step 4 – quote check (error shown in the cart, blocks submission)'],
 ['BYTP-002 · Smartphone = commitment','A plan sold inside a "+ Smartphone" bundle must be on a 24- or 36-month commitment (the phone is subsidised).','Step 4 – quote check'],
 ['BYTP-003 · No-commitment cap','"Forfaits Pro sans engagement" are limited to 9 lines per company (whole quote).','Step 4 – quote check'],
 ['Seller authority: 7 %','A price adjustment above 7 % below list on any profile needs deal desk approval.','Step 5 – the KPIs say "Approval required" for 12 % on Technicien'],
 ['Deal margin floor: 30 %','If the margin of the whole deal is below 30 %, the deal needs approval (the floor applies to the deal, not to one profile).','Step 5 – KPIs; step 6 – submitted for approval'],
 ['Profile margin floor: 20 %','At the deal desk no profile should fall below a 20 % margin; the agent computes the highest safe price adjustment per profile and, if needed, a counter-proposal (e.g. keep the price with a longer commitment).','Step 7 – deal desk review'],
], [3.4,9.0,5.0])
p('Tip (optional, to show a rule firing): add a second Box Pro Fibre on the Lille site, or set a "+ Smartphone" plan to no commitment, then re-run step 4 – the check returns the BYTP-001 / BYTP-002 message; undo it before continuing. Thresholds are illustrative demo values that Bouygues can change.', size=9.5, italic=True, color=MUTED)
data('Names to copy into the agent window (the agent finds the record by its name – always paste the full name with the quotes)')
_tbl(['Record','Exact name'], [['Opportunity (step 1)', OPP], ['Quote (step 3 onwards, Acts 1–2)', Q1], ['Amendment quote – more seats (Act 4a)', AMD1], ['Amendment quote – package change (Act 4b)', AMD2]], [5.4,12.0])
p(f'The steps below already contain these names – copy the whole "Type:" text. The contract number ({CN}) is the one in the prepared org; after a reset and a new Act 2 it changes: take the number from the quote name in the bell notification or the Changes tab.', size=9.5, italic=True, color=MUTED)
d.add_heading('Thomas, seller · Enterprise Sales → Opportunities · Agentforce panel: Bouygues Deal Agent', 3)
steps([
 ['1', 'Thomas · Enterprise Sales → tab Opportunities → list view "Bouygues – Demo opportunities" · Agentforce panel', f'» Create an opportunity named "{OPP}" for Groupe Altea from my meeting notes:' + ' Groupe Altea, logistics group, 110 employees to equip, 36-month framework contract. 10 directors who travel to the US and Asia; 50 sales people on the road, heavy data, Samsung; 30 field technicians on warehouses, moderate data; 20 office staff SIM only. Three sites to connect: Lille, Nantes and Toulouse (VPN, guaranteed fibre internet, IP telephony). Budget about 3,500 euros per month. Decision by 31 January 2027.',
  'The opportunity "Groupe Altea – … 2027" is created (stage Qualification, close date, amount) and shown as a card. Click it.'],
 ['2', 'Thomas · on the opportunity', f'» Recommend the profiles for the opportunity "{OPP}" and explain why.',
  'Intelligence: the agent maps the people to profiles with a reason for each (travel outside Europe → Directeur/Monde, heavy data → Commercial), adds a Site Pro per site, the list price, the price adjustment the budget implies and what to clarify.'],
 ['3', 'Thomas', f'» Yes, build the quote "{Q1}" for the opportunity "{OPP}": Directeur 10 lines, Commercial 50, Technicien 30, Bureau 20, and Profil Site Pro on Lille, Nantes and Toulouse.',
  'ESM quote with the sites, one quote group per profile with its slots, fixed offers on each site linked to the Accès, repriced. If the agent pauses: "Continue." Click the quote card.'],
 ['4', 'Thomas · on the quote', f'» Check the quote "{Q1}" against the Bouygues rules.', '"No issue: the quote follows the Bouygues rules."'],
 ['5', 'Thomas', f'» Give me the KPIs of the quote "{Q1}", then apply a 12% price adjustment on the Technicien profile.', 'The agent confirms "Profile price adjustment of 12 % applied to the Technicien monthly plan price (Technicien lines only)" and shows margin, ARPU and contract value per profile (Site Pro in sites). Approval: "required because the Technicien price adjustment of 12 % is above the 7 % seller authority" – the overall margin stays above 30 %.'],
 ['6', 'Thomas', f'» Submit the quote "{Q1}" for deal desk approval: Altea has a competing offer on field technicians.', 'The quote goes to the deal desk (approval process).']])
d.add_heading('Claire, deal desk · same quote · Bouygues Deal Agent', 3)
steps([
 ['7', 'Claire · on the quote', f'» Review the quote "{Q1}" for the deal desk: should I approve the 12% price adjustment on Technicien?',
  'Intelligence: margin per profile against the guardrails, the highest safe price adjustment per profile, a benchmark with accepted deals, and a recommendation – approve, counter, or keep the price with a longer commitment – explained in a few sentences.'],
 ['8', 'Claire · Deal Agent on the quote (or quote → Approval History → Approve)', f'» Approve the quote "{Q1}" with the comment "Approved – technician competitor price confirmed".', 'The agent records the decision on the real Approval Request: the request shows Approved with the comment in the approval history, and the quote status moves to Approved (BYTP Approval Status: Approved). "Reject it, margin too low" works the same way (a comment is required).'],
 ['9', 'Thomas', f'» Generate the customer proposal for the quote "{Q1}".', 'Proposal PDF attached to the quote.']])

# ---------- Act 2 ----------
d.add_heading('Act 2 – Contract signed and activated; order templates appear by themselves (7 min)', 1)
talk('"Signature is where the thread is usually lost between sales and delivery. Here the quote becomes a framework contract in one step, and the contract immediately drives what the customer can order: one order template per profile, with the contract price and the seats – nobody re-keys anything. The back office sees each new contract as a bell notification."')
steps([
 ['1', 'Thomas · on the quote', f'» The customer has signed the quote "{Q1}". Create the framework contract from this quote and activate it.',
  'Framework contract created and activated: one contract group per profile (Directeur, Commercial, Technicien, Bureau, Site Pro) with the contracted lines, prices and price adjustments. Open the contract.'],
 ['2', 'Admin · App Launcher → Contracts → list view "Bouygues – Framework contracts" → contract → related lists Contract Groups / Contract Line Items', 'Show the Technicien line (30 seats, contract price €23.76 = 12 % below list).', 'The contract is the source of truth for the portal: seats per profile and contract price.'],
 ['3', 'Enterprise Sales → tab Sales Config Templates → "Templates – Bouygues Profiles" (1–2 minutes after activation)', 'Search "Groupe Altea".', 'Four customer order templates "Groupe Altea – Profil … (commande)", Approved, tagged with the customer and "Contrat <n°>", linked to the contract lines. Built with standard ESM actions (Create Cart, Apply Template, Save Template).'],
 ['4', 'Talk track', '—', 'If the contract changes later (amendment), the template is rebuilt and the old one becomes Obsolete – Act 4 shows it.']])

# ---------- Act 3 ----------
d.add_heading('Act 3 – Hélène orders in the Bouygues Pro portal (8 min)', 1)
talk('"Now the customer side. Hélène, Altea’s telecom admin, orders lines herself – at her contract price, within her seats, keeping her people’s numbers with the RIO. Before anything is submitted the order check catches mistakes: wrong profile for the job title, a line that already exists, a bad RIO. The order flows into standard Order Management and the lines are active in under a minute."')
p('Open the portal as Hélène Marchand (Contacts → Hélène Marchand → Log in to Experience as User).', size=9.5, color=MUTED)
data('Data for this act – Groupe Altea subscribers (no warning expected; mobile numbers are from the 06 39 98 range reserved for fiction)')
_tbl(SUBH, _subrows([_alt(k) for k in range(len(ALT))]), SUBW)
P0,P1,P2=_alt(0),_alt(1),_alt(2)
steps([
 ['1', 'Hélène · portal Overview / Profiles & prices', 'Show the profiles.', 'Her contract: profiles, benefits, contract price per line, seats used and left – straight from the framework contract.'],
 ['2', 'Hélène · Profiles → Technicien → Order lines', f'+ Add subscriber twice:\n• {P0[0]} – job "{P0[1]}" – mobile to port {P0[3]} – RIO {P0[4]} ({P0[5]}) → Check\n• {P1[0]} – job "{P1[1]}" – leave number and RIO empty (new number) → Check\n→ Place order.',
  'Check shows "RIO valid: … can be ported from ' + P0[5] + ' (business line)" for ' + P0[0] + ' and "a new Bouygues number will be assigned" for ' + P1[0] + '. One Enterprise Order with one sub-order per subscriber, at the contract price, built from the customer order template. Before placing, the order check runs (job title, existing line, duplicates, RIO).'],
 ['3', 'Hélène · Orders tab, then Lines tab', 'Follow the order.', 'Sub-orders submitted to Order Management automatically; ' + P0[0] + ' and ' + P1[0] + ' appear as active lines in about 40 seconds (the portal refreshes every 10 seconds).'],
 ['4', 'Hélène · Assistant Bouygues Pro (bottom left) or chat (bottom right)', f'» Order 1 Bureau line for {P2[0]}, keeping her number {P2[3]} with RIO {P2[4]}.', 'Same order from the assistant, with a card (Bureau profile fits her job "' + P2[1] + '").']])

# ---------- Act 4 ----------
d.add_heading('Act 4 – The customer asks for a contract amendment (8 min)', 1)
talk('"Contracts change during their life. When Hélène needs more lines than her contract allows, the agent tells her exactly how many are left and how many need an amendment – at the same price, same end date – and starts it. For a better package she decides whether existing lines move or stay; every change is dated and kept in the history, and the order template follows by itself. Each amendment quote raises a bell notification for Bouygues."')
d.add_heading('4a · More seats', 3)
steps([
 ['1', 'Hélène · chat (new conversation)', '» We need 40 more Technicien lines.', 'The agent checks the seats left and answers with the exact figures, e.g. "You have 28 Technicien line(s) left in contract … at €23.76/line/month. For 40 lines, 12 extra line(s) need a contract amendment at the same price, co-terminated with your contract … Shall I request the amendment for 12 line(s)?" Answer "Yes, please request it". (The numbers depend on the lines Hélène ordered in Act 3.)'],
 ['2', 'Thomas · Agentforce panel (any page)', f'» The customer has signed the amendment quote "{AMD1}". Apply it to the framework contract.', 'Contract line quantity updated with the extra lines (e.g. Technicien 30 → 42); the portal shows the new seats. Bouygues gets a bell notification for the amendment quote.'],
 ['2b', 'Hélène · Profiles → Technicien → Order lines (optional)', '+ Add subscriber: ' + _alt(7)[0] + ' – job "' + _alt(7)[1] + '" – new number (leave number and RIO empty) → Place order.', 'The order is accepted against the new seats.']])
d.add_heading('4b · A better package for a whole profile (content change)', 3)
steps([
 ['3', 'Hélène · Profiles & prices → Technicien → Change package', 'Choose "Package Commercial", then what happens to the existing lines: "Keep their current package" (only the free seats get the new one) or "Move them to the new package" (from the date Bouygues approves; they keep their phone) → Request the change. Chat alternative: "Upgrade the Technicien package to Commercial" – the agent asks the same question.',
  'The dialog shows the seats in use and free and the indicative price at her contract rate. Confirmation: "Package change requested … Bouygues prepares the amendment quote now". Within a minute the back office has built one amendment quote (free seats for keep, all seats for move) – it appears under Changes as "Avenant contrat … (Technicien → Commercial)". Clicking again does not create a second one.'],
 ['4', 'Thomas · Agentforce panel (any page)', f'» The customer has signed the amendment quote "{AMD2}". Apply it to the framework contract.',
  'Keep: the 50 Go contract line keeps the seats in use, a new Forfait Pro 5G 100 Go + Smartphone line takes the free seats (same group, same end date); the profile still counts all seats. Move: the 50 Go line is end-dated on the switch date (history: who was on which package and until when), the new line takes all seats, and a change request "MACD – Change package – N lines Technicien" is created for the existing lines.'],
 ['4b', 'Back office · Cases → "Bouygues – Change requests to approve" (move only)', 'Open the "Change package" request → Approve change.',
  'Each existing line gets a SIM-only 100 Go plan line from the approval date (same subscriber and number, phone kept), and the old 50 Go line is disconnected – the asset history shows the old plan until that date and the new one from it.'],
 ['5', 'Sales Config Templates (1–2 minutes later)', 'Filter on "Groupe Altea – Profil Technicien".', 'The order template is rebuilt with the new bundle; the previous version is Obsolete. New portal orders get the new package.']])

data('4b – what happens with each choice (Groupe Altea today: Technicien 42 seats, 2 in use – Paul Garnier, Inès Roussel – 40 free)')
_tbl(['','"Keep their current package"','"Move them to the new package"'], [
 ['Amendment quote (step 3)', f'1 quote, 40 × Forfait Pro 5G 100 Go + Smartphone (free seats only): "{AMD2}"', f'1 quote, 42 × Forfait Pro 5G 100 Go + Smartphone (all seats), same name'],
 ['Contract after step 4', 'Forfait Pro 5G 50 Go + Smartphone: 42 → 2 seats (still active). New line Forfait Pro 5G 100 Go + Smartphone: 40 seats from today, same end date, linked to the old line. Profile still 42 seats.', 'Forfait Pro 5G 50 Go + Smartphone end-dated today (kept for history). New 100 Go + Smartphone line: 42 seats, same end date.'],
 ['Existing lines (Paul, Inès)', 'Unchanged: same plan, phone and price until the end of the contract.', 'Change request "MACD – Change package – 2 lines Technicien" → step 4b: back office approves → SIM-only 100 Go plan from the approval date, same number and phone; old plan disconnected (asset history shows both).'],
 ['Back office approval (step 4b)', 'Not needed – skip 4b.', 'Needed.'],
 ['Order template (step 5)', 'Rebuilt with 100 Go + Smartphone: every new Technicien line gets the new package.', 'Same.'],
 ['Bell notifications', 'Amendment quote created.', 'Amendment quote created + change request to approve.'],
], [3.4,7.0,7.0])
p('Talk track for "Keep": "The customer chose. Lines in use keep their package until the end of the contract, every new line gets the better package at the contracted price – one amendment, no line-by-line approval, and the history stays on the contract."', size=9.5, italic=True, color=MUTED)

# ---------- Act 5 ----------
d.add_page_break()
d.add_heading('Act 5 – Run phase at Groupe Horizon: the agent advises (8 min)', 1)
talk('"A year later, at Groupe Horizon with 1,500 lines. The advisor reads the contract, the lines and their real usage and tells Sophie where she is overpaying or under-served – in euros, with the action ready to request. The same intelligence serves Bouygues: Thomas gets an account review with upsell and retention signals. Rules do the maths, the agent explains and ranks."')
p('Open the portal as Sophie Durand.', size=9.5, color=MUTED)
data('Data for this act – order check at Groupe Horizon (step 4: warnings expected)')
_tbl(['Type in the chat (or order in the portal)','What the order check says'],
 [['Order 1 Commercial line for Hugo Martin','He is "Technicien réseau terrain" in the directory (fits Technicien) and already has a line → answer "Use the Technicien profile instead" or "Place it anyway"'],
  ['Order 1 Technicien line for Emma Petit','She already has a line and is "Chargée d\'affaires grands comptes" (fits Commercial)'],
  ['Order 1 Bureau line for Clara Benoit','She already has an active line'],
  ['Order 1 Technicien line for Adam Fleury, number 06 39 98 21 01, RIO 03E123456ABC','RIO starting with 03 = already a Bouygues number: transfer the line instead of porting'],
  ['Order 1 Bureau line for Manon Gilles, number 01 45 00 00 00, RIO 01E123456ABC','Not a French mobile number (must start with 06 or 07)']], [7.0,10.4])
data('New Groupe Horizon subscribers that pass the check (optional, to contrast)')
_tbl(SUBH, _subrows([(f'{a} {b}',t,pf,_num(20,k),_rio(20,k),OPS[(20+k)%3][1]) for k,(a,b,t,pf) in enumerate(HZ)]), SUBW)
steps([
 ['1', 'Sophie · portal → Advisor tab', 'Show the summary and the five recommendations.',
  'Intelligence: 1,509 lines analysed (Lucie Legrand\'s line is left out: her suspension, prepared for Act 6, is shown under "In progress"), €1,337/month out of bundle. Roaming outside Europe on Commercial → Directeur (about cost-neutral, 17 seats by amendment); 34 heavy Technicien users → Commercial (−€155/month, rather than +€3,023 for the whole package); 6 unused Directeur lines; rebalance 190 light Commercial seats at renewal; heavy Bureau users.'],
 ['2', 'Sophie · chat', '» Are our profiles still right for us? Where are we wasting money?', 'The fleet review; the agent explains in its own words: about €553/month can be saved now (move only the heavy users to the right profile, suspend unused lines – not whole profiles), and €1,611/month more at renewal by moving 190 light Commercial users to Technicien.'],
 ['3', 'Sophie · chat', '» Do the recommendation to move the heavy Technicien users to Commercial.', 'One change request "MACD – Change profile – 34 lines Technicien → Commercial (fleet advisor)" – only the 34 heavy users, not the 303 Technicien lines. It appears in Changes as "Awaiting Bouygues approval" and in the back-office list (Act 6). Open the Advisor tab again: the request is listed under "In progress" and the recommendation is no longer offered (its 34 lines are not counted twice).'],
 ['4', 'Sophie · chat', '» Order 1 Commercial line for Hugo Martin.', 'Intelligence – order check: Hugo Martin is "Technicien réseau terrain" in the company directory and already has a line. The agent asks: switch profile or place anyway? Answer "Use the Technicien profile instead".']])
img(SH + 'portal_advisor_cards.png', 15, 'Portal – Fleet advisor')
d.add_heading('Thomas prepares the account review', 3)
steps([['5', 'Thomas · Enterprise Sales → Opportunities · Deal Agent', '» Prepare my account review for Groupe Horizon: where are the upsell and retention opportunities?',
        'Same analysis with the Bouygues view: upsell (roaming users to Directeur), revenue at risk (unused and light lines), and what to lead with at renewal.']])

d.add_heading('If asked: "Where does this intelligence come from?"', 2)
p('The agent reasons over three things Bouygues already has – the customer\'s contract, their lines and each line\'s monthly usage. Rules price every option at the customer\'s own contract rates; the agent explains, prioritises and acts. It never makes up a number.', bold_lead='One-line answer:', size=10)
def _src_tbl(rows):
    t = d.add_table(rows=1, cols=4); t.style = 'Table Grid'
    for i, h in enumerate(['Data', 'What the advisor uses', 'Where it is stored in the demo', 'Where it comes from in production']):
        c = t.rows[0].cells[i]; c.text = ''; r = c.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(9); r.font.color.rgb = RGBColor(255, 255, 255); shade(c, '022C5F')
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ''; r = cells[i].paragraphs[0].add_run(v); r.font.size = Pt(9)
    widths(t, [2.6, 4.6, 5.4, 4.8]); d.add_paragraph().paragraph_format.space_after = Pt(0)
_src_tbl([
 ['Contract', 'Profiles, seats, contract price per line, commitment and end dates', 'ESM framework contract 00000106 (Contract and its contract lines, one group per profile)', 'Same – created by the quote-to-contract flow in Acts 1–2'],
 ['Fleet (lines)', 'Subscriber, profile, plan, phone, status of every line', 'Assets of Groupe Horizon (one asset per mobile line, with its plan and phone as child assets)', 'Same – created by Order Management when orders are fulfilled'],
 ['Usage', 'Average data per month (GB), months over the allowance, out-of-bundle € per month, roaming days outside Europe, last usage date', 'Five usage fields on each line asset: "Avg data per month (GB)", "Months over allowance", "Out-of-bundle per month (EUR)", "Roaming days outside Europe", "Last usage date". Loaded as sample data for the demo (3-month snapshot)', 'Bouygues usage / billing systems (rated usage per line), loaded monthly – e.g. through MuleSoft or a scheduled load, or Data Cloud if Bouygues unifies usage there'],
 ['Company directory', 'Job titles used by the order check (e.g. Hugo Martin = "Technicien réseau terrain")', 'Contacts of the customer account (title field)', 'The customer\'s HR directory or the portal admin\'s upload'],
])
p('How the advice is produced:', bold_lead='', size=10)
bullets([
 'Rules do the maths (no guessing): each line\'s usage is compared with what its package includes and with the contract prices – heavy data users on a small plan → bigger profile; frequent roaming outside Europe → Directeur (Monde); no traffic for months → free or reassign the line; oversized at renewal → reduce. Every recommendation is priced at the customer\'s contract rates.',
 'The agent adds the judgement: it ranks the recommendations by value, explains them in plain language, answers follow-up questions ("why these 34 people?") and, on request, creates the change request – which the Bouygues back office approves as usual (Act 6).',
 'The same analysis serves both sides: Sophie (customer) sees savings and better-fitting profiles; Thomas (seller) sees upsell, revenue at risk and what to lead with at renewal.',
])
p('To show the data live (optional): open any Groupe Horizon line (asset) – section "Line usage (fleet advisor)" shows the five usage fields – or App Launcher → Assets → list view "Bouygues – Groupe Horizon lines". The columns show the five usage fields for each line; sort by "Out-of-bundle per month (EUR)" or "Roaming days outside Europe" to see the lines behind the recommendations.', size=10)
p('Be transparent: the usage figures are sample data loaded for the demo. In production only the source changes – the contract, the lines, the advisor rules and the agent stay the same.', size=10, italic=True, color=MUTED)

# ---------- Act 6 ----------
d.add_heading('Act 6 – Changes (MACD): the customer asks, the back office approves (6 min)', 1)
talk('"Day-to-day changes stay simple for the customer and controlled for Bouygues: Marc requests a change in the portal, the back office is notified in the bell, approves with a comment, and a standard ESM change order from the existing assets does the rest. The customer sees the status and the reason throughout."')
data('Data for this act – existing Groupe Horizon lines (search by mobile number: some names appear on more than one line)')
_tbl(['Subscriber','Profile','Offer','Mobile number','Change to show'],
 [['Lucie Legrand','Technicien','Forfait Pro 5G 50 Go + Smartphone','06 40 10 00 00','Suspend (prepared request 00001027)'],
  ['Sarah Vincent','Bureau','Forfait Pro 5G 5 Go','06 60 10 00 00','Suspend, then Reactivate (step 1)'],
  ['Isabelle Martin','Technicien','Forfait Pro 5G 50 Go + Google Pixel 10a','06 40 10 02 40','Replace device'],
  ['Camille Laine','Commercial','Forfait Pro 5G 100 Go + Galaxy S26 EE','06 20 10 09 20','Change profile → Directeur'],
  ['Valérie Leroux','Bureau','Forfait Pro 5G 5 Go','06 60 10 01 20','Disconnect'],
  ['Olivier Lacroix','Directeur','Forfait Pro 5G Monde Idéal + iPhone 17 Pro','06 10 10 00 40','Replace device']], [3.0,2.2,5.2,2.8,4.2])
p('Chat alternatives (Marc in the portal chat or assistant; numbers can be typed with or without spaces, or +33…): "Suspend the line 06 60 10 00 00, Sarah Vincent is on leave" · "Replace the device of 06 40 10 02 40" · "Change the profile of 06 20 10 09 20 to Directeur". Each request raises a bell notification for the back office.', size=9.5, italic=True, color=MUTED)
steps([
 ['1', 'Marc · portal → Lines', 'Search 06 60 10 00 00 (Sarah Vincent, Bureau) → Actions → Suspend → comment "On leave until March" → Send request. (Other changes: see the table above.)', 'A change request "MACD – Suspend – Sarah Vincent" with the lines concerned; status "Awaiting Bouygues approval" in Changes.'],
 ['2', 'Back office · Enterprise Sales → Cases → "Bouygues – Change requests to approve"', 'Open 00001027 – MACD – Suspend – Lucie Legrand (prepared) or the request Marc just created.',
  'Change request approval panel: customer, lines, checks (active contract, lines belong to the customer, line state, target-profile seats for a profile change, standard ESM change order).'],
 ['3', 'Back office · same panel', 'Comment "Approved – line suspended during leave" → Approve change.', 'The standard ESM change order runs (Asset to Quote → Suspend → Create Final Orders → Order Management). After about a minute the line is Suspended and the portal shows the request as Done.'],
 ['4', 'Back office (optional)', 'On another request: comment → Reject.', 'The customer sees "Rejected" and the reason in the portal; no change order is created.']])
img(SH + 'backoffice_approval.png', 15, 'Enterprise Sales – Change request approval panel (back office)')

# ---------- wrap-up ----------
d.add_heading('Close (2 min)', 1)
talk('"One platform, one data model, agents that reason with the Bouygues rules – and people who stay in control."')
bullets(['One platform and one data model: catalog, profiles, quote, contract, order, fulfilment and changes – no separate custom application.',
         'Agents that automate and agents that reason: the email to proposal, the deal desk counter-proposal, the fleet advisor and the order check show judgement; people decide.',
         'Rules everywhere: catalog relationships, Bouygues pricing guardrails, contract seats and back-office approval apply to people and agents alike.',
         'Standard ESM: quote and order templates, groups and slots, Create Final Orders, Order Management, Asset to Quote for changes – configured, not rebuilt.'])
d.add_heading('30-minute cut', 2)
p('Act 0 steps 1, 2, 5, 6 (4 min) · Act 1 steps 1–3, 5, 7, 8 (10 min) · Act 2 steps 1 and 3 (3 min) · Act 3 step 2 (4 min) · Act 4b steps 3–4 (4 min) · Act 5 steps 1 and 4 (3 min) · Act 6 steps 2–3 (3 min).')
d.add_heading('If something does not respond', 2)
bullets(['Agent pauses in a multi-step task: type "Continue."',
         'New lines are usually active about 40 seconds after the order (plus a few seconds per extra line) and the portal refreshes itself every 10 seconds; if an order still shows "In progress" after a few minutes, refresh the Orders tab.',
         'Template not yet visible after the contract activation: wait one or two minutes and refresh the list view (it is built step by step in the background).',
         'Agentforce panel does not show the agent: panel header ▾ → Bouygues Deal Agent → Select.',
         'Portal chat reopens an earlier conversation (or one from another customer tested in the same browser): ⋮ → End chat → New Conversation. Use a new conversation after any change to the assistant.',
         'Portal chat says it cannot identify your company: reload the portal page and open the chat again (the logged-in customer is passed to the chat when the page loads).',
         'ESM quote screen shows "TypeError: Cannot read properties of undefined (reading \'0\')" or Preview Cart keeps spinning when adding products by hand: this is a Vlocity package issue in the org (the cart summary asks for a field the org does not have: vlocity_cmt__EffQuoteTotHighPrcs__c) – it affects every Enterprise Quote, not the Bouygues data. The demo does not depend on it: quotes are built by the Deal Agent and orders come from the portal. Avoid adding products manually in the ESM cart during the demo; a Salesforce case is needed to fix it.',
         'Advisor still shows a recommendation you just requested: click Refresh on the Advisor tab – requests in progress are listed separately and not recommended again.'])
d.add_heading('After the demo', 2)
p('Groupe Altea (and any customer of Appendix A) can be reset – opportunity, quotes, contract, orders, lines, change requests and customer templates – to run the live flow again. Groupe Horizon keeps its contract, fleet, usage data and the prepared request 00001027; only what a run created is removed (change requests, change orders, new lines, change quotes), so Act 5 and Act 6 show the same figures again. Ask MeshMesh for the reset.')

# ---------- appendix: demo customers ----------
import json as _json
CS = _json.load(open('/workspace/Atlas/build/docs/demo_customers.json'))
d.add_page_break()
d.add_heading('Appendix A – Ten more demo customers', 1)
p('Appendices: A – ten more demo customers (A.1 meeting notes to paste, A.2 portal logins and reset) · B – number portability and the RIO (B.0), sample subscribers for the ten customers (B.1). Use the navigation pane / PDF bookmarks to jump between headings.', size=9.5, color=MUTED)
p('Each customer is ready for the full journey of Acts 1–4 (and Act 6 once it has lines): business account, billing account "<name> – Facturation", two or three office sites with addresses, '
  'the telecom admin and a deputy, and an employee directory with job titles (used by the order check). No opportunity, quote or contract yet. '
  'To run the journey with one of them, replace "Groupe Altea" by the customer name in the prompts of Acts 1–4 and paste its meeting notes below in step 1.', size=10)
ta = d.add_table(rows=1, cols=5); ta.style = 'Table Grid'
for i, h in enumerate(['Customer', 'Industry · people', 'Sites', 'Telecom admin (portal login)', 'Profiles the agent should find']):
    c = ta.rows[0].cells[i]; c.text = ''; r = c.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(8.5); r.font.color.rgb = RGBColor(255, 255, 255); shade(c, '022C5F')
for c in CS:
    pr = c['profiles']; w, hv = c['world'], c['heavy']
    exp = f"Directeur {pr['Directeur'] + w if w else pr['Directeur']}, Commercial ~{pr['Commercial'] + hv}, Technicien ~{pr['Technicien'] - hv if hv <= pr['Technicien'] else pr['Technicien']}, Bureau {pr['Bureau']}, Site Pro × {len(c['sites'])}"
    login = f"{c['admin'][0]} {c['admin'][1]} – {'yes' if c['portal'] else 'not yet (see A.2)'}"
    row = [c['name'], f"{c['industry']} · {c['employees']}", ', '.join(x[0] for x in c['sites']), login, exp]
    cells = ta.add_row().cells
    for i, v in enumerate(row): cells[i].text = ''; r = cells[i].paragraphs[0].add_run(v); r.font.size = Pt(8.5)
widths(ta, [3.0, 2.6, 3.6, 3.6, 4.6]); d.add_paragraph()
p('Expected profile counts are indicative: the agent keeps travelling directors on Directeur (worldwide), moves heavy data users (video, hotspot, drone images) to Commercial, and asks when the notes are unclear.', size=9, color=MUTED)
d.add_heading('A.1 Meeting notes to paste (Act 1, step 1)', 2)
for c in CS:
    p(c['name'], bold_lead=None, size=10.5, color=NAVY, after=1).runs[0].bold = True
    say(f"Create an opportunity for {c['name']} from my meeting notes: {c['notes']}")
d.add_heading('A.2 Portal logins, licences and reset', 2)
bullets(['Portal logins exist for the admins of Groupe Méridien, Atelier Navarre, Clinéa Santé, Batiloire Construction, Verdance Énergie and Hôtels Riviera Azur. Open them like Hélène: Contacts → <admin> → ▾ → Log in to Experience as User.',
         'TransAlpes Logistique, Banque Solidaire du Nord, Agrinova Coopérative and Numéria Services are ready for the seller journey (Acts 1–2). The org has portal licences for 10 customer admins in total and they are all assigned; to give one of these customers a portal login, ask MeshMesh to reset a customer you have finished with and move its login.',
         'Reset after a run (ask MeshMesh): the customer\'s opportunity, quotes, contract, orders, lines, change requests and customer templates are removed; sites, billing account, contacts and the portal login stay, so the customer can be used again.',
         'Deputy admins (second contact of each customer) have no portal login; they are there for the story and for change requests in the back office.'])

d.add_page_break()
d.add_heading('Appendix B – Sample subscribers, mobile numbers and RIO codes', 1)
p('Use these when ordering lines in the portal (Profiles & prices → profile → Order lines → + Add subscriber) or in the chat. '
  'Mobile numbers are from the 06 39 98 range reserved for fiction.', size=10)
d.add_heading('B.0 Number portability and the RIO – what to say', 2)
p('When a company moves to Bouygues it usually wants its employees to keep their existing mobile numbers. In France this is number portability, '
  'and each mobile line has a RIO (Relevé d\'Identité Opérateur), a 12-character code that proves the line belongs to the customer and authorises the transfer. '
  'The line holder gets it free of charge by calling 3179 from the phone (or in the current operator\'s customer area). Bouygues sends the request; '
  'the old contract is closed automatically and the number moves about 3 working days after the new line is activated.', size=10)
_tbl(['Part of the RIO','Example (02 E 7K3M9Q 4XA)','Meaning'], [
    ['Characters 1–2','02','Current operator: 01 Orange, 02 SFR, 04 Free Mobile. 03 is Bouygues itself, so it is refused (a Bouygues line is transferred, not ported).'],
    ['Character 3','E','E = business line (contract owned by the company), P = consumer line'],
    ['Characters 4–9','7K3M9Q','Line reference at the current operator'],
    ['Characters 10–12','4XA','Control key computed from the number'],
], [3.0,3.6,9.4])
p('"Current operator: SFR (business line)" in the tables below therefore means the number is with SFR today, on a company contract (02 + E). '
  'In the demo the portal checks the format and consistency only; it does not call the operators.', size=10)
_tbl(['What you enter, then click Check','Message shown'], [
    ['Both fields empty','No number to port: a new Bouygues number will be assigned. (Allowed: the line gets a new number.)'],
    ['Only the number or only the RIO','To keep an existing number, enter both the mobile number and its RIO (or leave both empty for a new number).'],
    ['A number not starting with 06 or 07','… is not a French mobile number (06 or 07).'],
    ['A RIO with the wrong format','… is not valid: it has 12 characters (operator code, P or E, 6 characters, 3-character key). The user gets it by calling 3179.'],
    ['A RIO starting with 03','This number is already with Bouygues Telecom: no portability needed, transfer the line instead.'],
    ['A valid number and RIO','RIO valid: 06 39 98 … can be ported from SFR (business line). Porting takes 3 working days after activation.'],
], [5.2,10.8])
p('The Groupe Altea and Groupe Horizon subscribers, numbers and RIO codes are in the acts themselves (Act 3, Act 5 step 4, Act 6).', size=10, italic=True, color=MUTED)
d.add_heading('B.1 Ten demo customers – directory employees with sample numbers', 2)
p('Ordering a person on the profile that fits their job title passes the order check; ordering them on another profile shows the warning. One table, sorted by customer.', size=10)
_rows=[]
for ci, c in enumerate(CS):
    for k,(a,b,t) in enumerate(c['directory']):
        _rows.append([c['name'] if k==0 else '', f'{a} {b}', t, _fit(t), _num(30+ci,k), _rio(30+ci,k)])
p('Current operator = first two digits of the RIO: 01 Orange, 02 SFR, 04 Free Mobile.', size=9.5, color=MUTED)
_tbl(['Customer','Subscriber','Job title (directory)','Profile that fits','Mobile to port','RIO'], _rows, [2.8,2.8,3.6,2.2,2.9,3.1])
d.save(OUT); print('saved', OUT)
