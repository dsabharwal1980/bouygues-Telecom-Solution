# Bouygues Telecom Entreprises – Agentic quote-to-order on Salesforce

Narration script – voice en-US-AndrewNeural

## s01 – Agentic quote-to-order for enterprise mobile
Welcome. In the next few minutes we walk through how Bouygues Telecom Entreprises can sell and deliver enterprise mobile fleets with profiles, end to end in Salesforce, with Agentforce agents doing the heavy lifting.

## s02 – What you will see
We start with the product model and the rules that protect it. Then we meet the people involved, and follow the story in order: the opportunity, the profile quote and the contract on the seller side; then the portal order, the enterprise order, the sub-orders and the active lines on the customer side. We finish with changes and amendments.

## c1 – The product model
Chapter one: the product model.

## p1 – Vlocity Product Console – one place for products, pricing and rules
Everything starts in the Vlocity Product Console. From here the catalog team manages products, promotions and volume pricing, price lists and pricing plans, rules, and the attributes that describe every offer. The Bouygues Telecom Pro catalog holds the public enterprise offers: mobile plans from five gigabytes to unlimited, plans with a smartphone, options, and the fixed and fibre offers for sites.

## p2 – Product Designer – Forfait Pro 5G 100 Go + Smartphone bundle structure
In the Product Designer, each commercial offer is a bundle. Forfait Pro 5G one hundred gigabytes plus smartphone contains the plan, with its SIM card, mobile services, phone number and roaming, an optional set of plan options, and a mandatory smartphone choice. The minimum, maximum and default quantities on every row decide what is mandatory and what is optional.

## p3 – Attributes on the plan – calls, data, SMS, MMS
Attributes describe each product. On the plan we find the calls, the data volume in France, SMS and MMS, as well as the commitment period, roaming allowances and network technology.

## p4 – Attributes on the device – make, model, colour, storage
On the device, the attributes are the make, the model, the colour and the storage capacity. These attributes drive pricing and rules, and they travel all the way to the order and the asset.

## p5 – Pricing – plan charges on the B2B price list (25 € per month)
Prices are set on the B2B price list. Here the one hundred gigabyte plan carries a monthly recurring charge of twenty-five euros and a one-time charge.

## p6 – Pricing Designer – B2B Pricelist, 207 price list entries
The Pricing Designer shows the whole B2B price list: two hundred and seven entries, each with its pricing element and effective dates. Negotiated prices per profile are applied on top in the contract, so the catalog stays clean while every deal stays specific.

## p7 – Profiles as ESM templates – Directeur, Commercial, Technicien, Bureau, Site Pro
Finally, the profiles. Each profile, such as Directeur, Commercial, Technicien, Bureau or Site Pro, is an Enterprise Sales Management template: a pre-configured line for a role, with a quote version for the seller and an order version for the portal. The customer's employees are simply counted against these profiles.

## c2 – The rules
Chapter two, and an important one: the rules. They are what keep every quote, every order and every change valid, whoever or whatever builds it.

## r1 – Four layers of rules, all configured
The Bouygues catalog is protected by four layers of rules. Sixty-one product relationships: twenty-one Relies On and forty Modify Attributes. Forty configuration rules, with their conditions and actions, evaluated live in the cart. Three Enterprise Sales Management validation checks that block submission. And two deal desk thresholds on price adjustment and margin.

## r2 – Modify Attributes – plan + smartphone forces a 24 or 36 month commitment
Here is a Modify Attributes relationship. When a seller picks the one hundred gigabyte plan with a smartphone, the rule sets the commitment on the plan to twenty-four or thirty-six months. The subsidised phone always comes with a commitment, automatically.

## r3 – Relies On – Internet sur Fibre Entreprise needs an Accès on the same site
And here is a Relies On relationship. Internet sur Fibre Entreprise relies on an access on the same site. It is part of Enterprise Sales Management's mandatory relies-on groups: you cannot quote or order the service without its access, and if the access is later disconnected, the platform shows exactly which dependent services are affected.

## r4 – Relies On – the second SIM option needs the unlimited plan
Relationships also protect the mobile offers. The second SIM plus fifteen gigabytes option relies on the unlimited plan, so it can only be sold where it makes sense.

## r5 – Bouygues validation checks in ESM
On top of the catalog, three Bouygues checks run inside the standard Enterprise Sales Management validation. The same fixed offer only once per site. A plan inside a smartphone bundle must be on twenty-four or thirty-six months. And no more than nine no-commitment lines per company. They show in the cart like any standard check and block submission until fixed.

## r6 – Deal desk rule in action – the agent flags the 12 % Technicien price adjustment
Business rules apply to the agents too. When the seller asks for the quote KPIs, the Deal Agent computes margin and contract value per profile, and applies the deal desk rule: a profile price adjustment above seven percent, or a margin below thirty percent, needs approval. Here, the twelve percent Technicien price adjustment is flagged for Claire's approval.

## r7 – Contract rules for the customer
Finally, contract rules protect the customer relationship. In the portal, customers order only contracted profiles at the contract price, never beyond the seats in the contract. Numbers to port are checked first, and every change is approved by Bouygues before it runs. The agents follow exactly the same rules as the screens.

## c3 – The people involved
Now the people. Thomas Martin is the account executive who builds the deal with the Bouygues Deal Agent. Claire Moreau, his sales manager, approves the profile price adjustments. On the customer side, Sophie Durand is the customer admin at Groupe Horizon, and Marc Dubois is her deputy. They manage the fleet in the Bouygues Pro portal, helped by the Assistant Bouygues Pro. And the Bouygues back office, through Order Management, fulfils the orders.

## c4 – The seller's story
Chapter four: the seller's story.

## t1 – Opportunity – Groupe Horizon, mobile fleet and network 2027
It starts with an opportunity: Groupe Horizon wants to renew its mobile fleet and network for twenty twenty-seven. About sixteen hundred lines, across three sites, for one point one million euros.

## t2 – Bouygues Deal Agent – discovery from the opportunity
Thomas opens the Bouygues Deal Agent right on the opportunity and describes the need in plain language. The agent reads the account, its sites and its subscribers, and proposes the profiles and quantities.

## t3 – Enterprise quote – built by the agent from the profile templates
The agent creates the enterprise quote with the standard Enterprise Sales Management actions: the sites become quote members, and each profile template is applied with its quantity. Every line is priced from the catalog and validated by the rules we just saw. What used to take days of spreadsheet work takes minutes.

## t4 – Framework contract 00000106 – one line per profile, quantity and price
Once approved and signed, the quote becomes framework contract one hundred and six, valid for thirty-six months. The contract keeps each profile with its quantity and its negotiated price: one hundred Directeur, one thousand Commercial, three hundred and twenty Technicien, two hundred Bureau, and the sites. From now on, every customer order is checked against it.

## c5 – The customer's story
Chapter five: the customer's story.

## u1 – Bouygues Pro portal – secure sign-in for the customer admin
Marc Dubois, the deputy customer admin, signs in to the Bouygues Pro portal.

## u2 – Overview – active lines, monthly spend, seats left, framework contract
He sees his company's fleet at a glance: fifteen hundred and eleven active lines, the monthly spend at contracted prices, the seats still available, and the framework contract.

## u3 – Profiles & prices – what each role gets, at the contract price
Under profiles and prices, each profile shows what the role gets, the contract price per line and the seats left. The customer admin never sees a catalog he has to understand: only his contracted profiles.

## u4 – Order new lines – one order, several subscribers
Two new office assistants have joined. Marc picks the Bureau profile, adds one row per subscriber with name and role, and can check a number to port. The total is shown before he places one single order.

## u5 – Enterprise Order 00002784 – created by the customer, from the profile template
Behind the scenes, this is a real Enterprise Sales Management enterprise order, created under Marc's own user. The Bureau order template is applied, the two subscribers are uploaded and grouped into the profile, and the contract price is applied.

## u6 – Create Final Orders – master order 00002786 with one sub-order per subscriber
Create Final Orders then splits the enterprise order into a master order and one sub-order per subscriber. Each line sits on the subscriber's own account and is billed to the Groupe Horizon billing account, following the standard data model.

## u7 – Order Management – sub-order activated
The submission to Order Management is a back-office step, handed over automatically to Bouygues. Each sub-order is decomposed, orchestrated and activated, one after the other.

## u8 – The new line is an active asset – ready for billing and future changes
About eight minutes after Marc clicked place order, both lines are active assets, ready for billing and for future changes. Nobody had to touch anything.

## u9 – Orders – the customer follows every order to completion
Back in the portal, Marc follows every order to completion, and every new line appears in his fleet.

## u10 – Assistant Bouygues Pro – profiles card in Enhanced Chat
Customers can also simply ask. In the portal chat, the Assistant Bouygues Pro answers with rich cards: here, the profiles with seats used and left.

## u11 – Assistant Bouygues Pro – subscriber lines card
It lists subscriber lines, checks a number to port, follows orders, and can place an order or a change request on the customer's behalf, always within the contract rules.

## c6 – Changes and amendments
Chapter six: changes and amendments.

## m1 – Customer asks for 20 more Technicien seats
When a profile is full, Sophie asks the assistant for twenty more Technicien seats. The request reaches Bouygues as an amendment.

## m2 – Deal Agent applies the amendment to the framework contract
Thomas asks the Deal Agent to apply it. The agent creates the amendment quote at the contracted price and updates the contract: Technicien goes from three hundred to three hundred and twenty seats.

## m3 – Suspend, reactivate, device swap, profile change, disconnect
Day-to-day changes work the same way: suspend, reactivate, swap a device, move a subscriber to another profile, or disconnect. Once Bouygues approves the request, each change runs as a standard change order from the existing assets, through Order Management.

## s99 – One platform, from catalog to active line
To sum up: one platform from catalog to active line. The profiles, the contract prices and the rules are kept end to end, and both sellers and customers are served by agents, inside Salesforce. Thank you.
