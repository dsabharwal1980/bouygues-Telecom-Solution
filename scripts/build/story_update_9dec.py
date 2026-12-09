import copy, sys
from docx import Document
from docx.shared import Cm, Pt
SRC='/workspace/Atlas/deliverables/Bouygues_Agentic_E2E_Demo_Story.docx'
d=Document(SRC)
paras=d.paragraphs
if any('Update – 9 Dec 2026' in p.text for p in paras): print('already'); sys.exit()
ref=[p for p in paras if p.text.startswith('Why. Portal orders')][0]
tref=d.tables[-1]
def para(lead, text):
    p=d.add_paragraph(style=ref.style)
    if lead: r=p.add_run(lead+' '); r.bold=True
    p.add_run(text); return p
def table(rows, widths=None):
    t=d.add_table(rows=0, cols=len(rows[0])); t.style=tref.style
    for i,row in enumerate(rows):
        cells=t.add_row().cells
        for j,v in enumerate(row):
            cells[j].text=''; r=cells[j].paragraphs[0].add_run(v); r.font.size=Pt(9); r.bold=(i==0)
    if widths:
        for row in t.rows:
            for j,w in enumerate(widths): row.cells[j].width=Cm(w)
    d.add_paragraph()
def img(path, w=15.5, cap=None):
    d.add_picture(path, width=Cm(w))
    if cap: c=d.add_paragraph(style=ref.style); r=c.add_run(cap); r.italic=True; r.font.size=Pt(9)
d.add_heading('Update – 9 Dec 2026: content-change amendment, end-to-end dry run and agent intelligence', level=2)
para('Content-change amendment.', 'A customer can now change the package of a whole profile (for example Technicien moves from 50 Go + Pixel to 100 Go + Samsung). '
     'The portal "Change package" button on each profile card, the Assistant Bouygues Pro and the chat agent show the other approved packages with an indicative price at the current contract discount. '
     'The request creates an amendment opportunity and quote linked to the framework contract (quote description tagged [CONTENT CHANGE]) with the chosen package template placed for all seats of the profile.')
para('How the contract changes.', 'When the amendment is signed, the profile\'s contract line is set to Inactive and end-dated today (kept for history), and a new line is added in the same contract group with the new bundle, '
     'the same seats, the repriced quote price and the current discount, linked to the old line (Original Line Item). The new line triggers the order template sync, which rebuilds the customer order template from the package template (phone kept) '
     'and sets the previous version Obsolete. Seats are counted by profile across current and end-dated lines, and the benefits shown follow the package actually contracted. Seat (+N lines) amendments are unchanged.')
para('End-to-end dry run (new customer "BYTP Dry Run SA").', 'Profiles Directeur 10, Commercial 50, Technicien 30, Bureau 20 and Site Pro on Lille, Nantes and Toulouse placed from templates; Accès links; rules check passed; 12 % on Technicien '
     '(deal desk approval required and approved); framework contract 00000107 created and activated (5 groups, 16 lines); four customer order templates created automatically; a portal order used the customer Technicien template at €23.76 (contract price); '
     'seat amendment Technicien 30 → 35; content amendment Technicien → 100 Go package at €29.30/line (ESM volume pricing), old line end-dated, new line active, order template rebuilt and guard clear. The dry-run templates were then set Obsolete.')
d.add_heading('Agent intelligence – four use cases beyond automation', level=3)
para('', 'Most agent steps automate clicks. These four show judgement: the agent interprets, compares options and recommends, and the human decides.')
table([['Use case','Who / where','What the agent works out','Action that follows'],
 ['1. Fleet right-sizing advisor','Sophie in the portal (Advisor tab, Assistant, chat); Thomas in ESM (account review)','Reads 3 months of usage per line against the contract profiles: users over their data allowance, roaming outside Europe, unused lines, light users. Prices each option, compares moving only some users with changing the whole package, checks seats left in the target profile and shares them across recommendations.','Change request (MACD) for the lines, seat amendment if seats are short, package change amendment, or a renewal rebalance request to the account manager'],
 ['2. Customer email / tender to a reasoned proposal','Thomas, Deal Agent in ESM','The agent reads the free text (roles, head counts, travel, data needs, sites, budget, commitment); the catalog rules turn it into profiles and line counts with the reason for each, the list price, the discount the budget implies and the points to clarify (e.g. travel beyond Europe mentioned without a number).','Builds the quote from the plan with the existing quote actions'],
 ['3. Deal desk counter-proposal','Claire (deal desk), Deal Agent in ESM','Margin per profile against the guardrails (profile floor 20 %, deal floor 30 %, seller authority 7 %), the highest safe discount per profile, benchmark with accepted deals, and the effect of a longer commitment on margin.','Approve, counter with safe discounts, or keep the price for a longer term'],
 ['4. Order consistency check','Sophie / Marc in the portal, Assistant, chat','Before ordering: job title (entered or from the company directory) that fits another profile, subscriber who already has a line, duplicates, number to port without a valid RIO.','Place anyway, switch profile, or fix the names']],
 widths=[3.2,3.4,6.4,3.8])
para('Figures on Groupe Horizon (seeded usage).', '1,510 active lines analysed, €1,337/month of out-of-bundle charges. Recommendations: 24 Commercial users roam outside Europe (€768/month roaming) → Directeur, about cost-neutral (+€116/month) and 17 Directeur seats short (amendment); '
     '34 heavy Technicien users → Commercial, −€155/month and no bill shock (moving the whole Technicien package would cost +€3,023/month); 6 unused Directeur lines → suspend, −€399/month; 190 light Commercial users → rebalance seats to Technicien at renewal, −€1,611/month; '
     '21 heavy Bureau users → Technicien (+€116/month; 17 seats left after the other moves, 4 more by amendment). Total about €553/month saved now and €1,611/month at renewal.')
para('Data model.', 'Asset: five usage snapshot fields (average data per month, months over allowance, out-of-bundle charges per month, roaming days outside Europe, last usage date), standing in for the billing/mediation feed. '
     'Groupe Horizon contacts: a small employee directory with job titles, used by the order check.')
para('Agents.', 'Assistant Bouygues Pro version 11 (active, chat deployment republished): new advisor topic (fleet review and act on a recommendation, package change) and an order confirmation step when the review finds points to check. '
     'Bouygues Deal Agent version 6 (active): recommend_profiles in discovery, deal_desk_review in pricing, and a new account_review topic (fleet review with the Bouygues revenue view and the customer view).')
para('What to type.', 'Portal assistant or chat: "Are our profiles still right for us? Where are we wasting money?", then "Do recommendation 2"; "Order 1 Commercial line for Hugo Martin" (flags that he is a field technician and already has a line). '
     'Deal Agent: paste the customer email and ask "Recommend the profiles"; on a submitted quote "Review this deal for the deal desk"; on Groupe Horizon "Prepare my account review".')
S='/workspace/Atlas/video/shots_intel/'
img(S+'portal_advisor_cards.png', cap='Portal – Fleet advisor with priced recommendations and the action for each')
img(S+'portal_order_review.png', cap='Portal – order check before placing an order')
img(S+'portal_upgrade_menu.png', cap='Portal – change the package of a whole profile (content-change amendment)')
img(S+'chat_fleet_review.png', w=11, cap='Assistant Bouygues Pro in Enhanced Chat – fleet review card')
para('Tests.', 'New test classes BYTP_UpgradeTest and BYTP_IntelTest; with BYTP_PortalTest, BYTP_TemplateSyncTest, BYTP_MacdTest and BYTP_DealTest all pass.')
d.save(SRC); print('saved')
