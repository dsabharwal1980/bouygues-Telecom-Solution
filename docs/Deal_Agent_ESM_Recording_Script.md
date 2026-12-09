# Recording script – agent screens in ESM and in the portal

Org: esm264 · App: **Enterprise Sales** · Agents: **Bouygues Deal Agent** (v8, active) in the Agentforce panel, **Assistant Bouygues Pro** (v11) in the portal chat

## Before you start
- Browser window about 1600 × 900 (or full HD); close other console tabs if possible.
- Do **not** start from the Groupe Horizon *Account* page: it shows the "Mandatory Relies-On groups (MACD)" component that we keep out of the video. Start from the **Opportunities** tab.
- Open the Agentforce panel (Agentforce icon, top right) → click the agent name with ▾ in the panel header → choose **Bouygues Deal Agent** → **Select**.
- Take a screenshot (or keep a screen recording running) after every agent answer. Name them 01, 02, 03…
- Records in the agent answers (opportunity, quote) are clickable cards: click them to open the record.

---

## Part 1 – Seller (Thomas Martin) · Bouygues Deal Agent

### Scene A – Opportunity from the meeting notes (Opportunities tab)
> Create an opportunity for Groupe Horizon from my meeting notes. Discovery notes – Groupe Horizon (meeting 28 Nov 2026 with Sophie Durand, Responsable Télécoms). Industrial group, 2,400 employees, 36-month framework contract. Mobile population: 100 directors who travel to the US and Asia every month and want the latest iPhone; 1,000 sales people on the road all day, heavy data use, Samsung; 300 technicians on industrial sites, sturdy low-cost smartphone, moderate data; 200 office staff, calls and email on Wi-Fi, keep their own phones (SIM only). Phones only with a 24 or 36 month commitment. Sites: Paris La Défense, Lyon and Marseille – connect the 3 sites (VPN), guaranteed fibre internet and IP telephony on each site. Budget around 50,000 euros per month for mobile. Decision by 15 January 2027.

Expected: "Groupe Horizon – … 2027" created (Qualification, close date 2027-01-15, amount about €1.8M) as a clickable card. **Click it** to open the opportunity.

### Scene B – Intelligence: profiles reasoned from the customer's own words (on the new opportunity)
> Recommend the profiles for this opportunity and explain why.

Expected: a table with the reason for each profile – Directeur 100 (travel outside Europe → Monde), Commercial 1,000 (heavy data, roaming in Europe), Technicien 300, Bureau 200, Site Pro × 3 – the list price, how far below list price the €50k budget is (the price adjustment it implies), and the points to clarify.

Variant (shows the reasoning on a raw customer email – paste it as is):
> Here is the customer's email, recommend the profiles: "Hello, we are 120 field engineers, 40 sales people who travel across Europe and sometimes to the Middle East, a board of 6 and 25 office staff, with offices in Lille, Nantes and Toulouse. Some engineers share video from the sites. Our budget is about 7k per month."

Expected: Directeur 6, Commercial 55 (40 sales + 15 heavy data users), Technicien 105, Bureau 25, Site Pro × 3, list price about €6,160/month, no price adjustment needed, and a question: how many travel outside Europe (they need Directeur).

### Scene C – Build the enterprise quote
> Yes, build the quote with these profiles: Directeur 100 lines, Commercial 1000 lines, Technicien 300 lines, Bureau 200 lines, and Profil Site Pro on Paris La Défense, Lyon and Marseille.

The agent works step by step (quote with the sites, each profile placed, fixed offers linked to the Accès, reprice, check). If it stops midway: **"Continue."** Then click the quote card.

### Scene D – Rules check (on the quote)
> Check this quote against the Bouygues rules.

Expected: "No issue: the quote follows the Bouygues rules" (or the issues it fixed).

### Scene E – Pricing and deal desk rule
> Give me the KPIs of this quote.

> Apply a 12% price adjustment on the Technicien profile.

Expected: "Profile price adjustment of 12 % applied to the Technicien monthly plan price (Technicien lines only)", new price and margin per profile (Site Pro in sites), and "approval required because the Technicien price adjustment of 12 % is above the 7 % seller authority".

> Submit it for deal desk approval: the customer expects about 8% lower prices on field technicians to match the incumbent.

---

## Part 2 – Deal desk (Claire Moreau) · Bouygues Deal Agent (same quote)

### Scene F – Intelligence: deal desk counter-proposal
> Review this deal for the deal desk: should I approve the 12% price adjustment on Technicien?

Expected: margin per profile against the guardrails (profile floor 20 %, deal floor 30 %), the highest safe price adjustment per profile, a benchmark with the deals Bouygues already accepted, and a recommendation (approve, counter with a safe price adjustment, or keep the price with 48 months instead of 36) explained in a few sentences.

Then approve from the quote's approval history (Approve), or ask: *"What would you counter with?"*

### Scene G – Proposal
> Generate the customer proposal.

**Stop here for this quote** – do not create or activate a framework contract for it: Groupe Horizon already has active contract 00000106, used by the portal. (The live contract flow uses the new customer Groupe Altea – see the combined demo script.)

---

## Part 3 – Seller account review (Thomas Martin) · Bouygues Deal Agent (Opportunities tab)

### Scene H – Intelligence: fleet review with the Bouygues view
> Prepare my account review for Groupe Horizon: where are the upsell and retention opportunities?

Expected: a short table – roaming users outside Europe (move to Directeur, +€116/month, 17 seats by amendment), heavy Technicien users (move 34 to Commercial), 6 unused Directeur lines (revenue at risk €399/month, propose reassigning), 190 light Commercial users (offer the rebalance at renewal to protect the contract) – with advice on what to lead with.

---

## Part 4 – Bouygues back office · Enterprise Sales app

### Scene I – Approve a customer change request
1. App launcher → **Enterprise Sales** → tab **Cases** → list view **Bouygues – Change requests to approve**.
2. Open **00001027 – MACD – Suspend – Lucie Legrand**.
3. The **Change request approval** panel shows the customer, the line, and the checks (active contract, line belongs to the customer, line state, standard ESM change order).
4. Type a comment ("Approved – line suspended during leave") → **Approve change**.
5. After about a minute the panel shows the change order; the line becomes Suspended and the portal shows the request as Done.

(Reject needs a comment; the customer then sees "Rejected" and the reason.)

---

## Part 5 – Customer (Sophie Durand) · portal and Assistant Bouygues Pro

Open the portal as Sophie: Contacts → Sophie Durand → ▾ → **Log in to Experience as User**.

### Scene J – Intelligence: fleet advisor
- Tab **Advisor**: the five priced recommendations, each with its action button.
- Chat (**Ask Me Anything**, bottom right):
> Are our profiles still right for us? Where are we wasting money?

Expected: the fleet review card; the agent explains the most valuable change. Then:
> Do the recommendation to move the heavy Technicien users to Commercial.

(Creates the change request – it appears in Changes as "Awaiting Bouygues approval" and in the back office list view.)

### Scene K – Intelligence: order check
> Order 1 Commercial line for Hugo Martin.

Expected: the agent stops before ordering – Hugo Martin is "Technicien réseau terrain" in the company directory and already has a line – and asks whether to switch to Technicien or place it anyway. Answer: *"Use the Technicien profile instead."*

### Scene L – Change the package of a profile
Tab **Profiles & prices** → Technicien → **Change package** → choose **Package Commercial** → **Request the change** (or in the chat: *"Upgrade the Technicien package to Commercial"*).

---

## Afterwards
Upload the screenshots / recording here. I will place them in the video (seller, deal desk, back office and customer chapters) and re-render. I can delete the test opportunities, quotes and change requests afterwards.
