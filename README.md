# Bouygues Telecom Entreprises – Agentic ESM demo

End-to-end agentic quote-to-order demo for Bouygues Telecom Entreprises on Salesforce Communications Cloud / Enterprise Sales Management (ESM):
profile-based enterprise quote → deal desk approval → framework contract → contract-driven order templates → customer portal ordering → Order Management → assets → changes (MACD) and contract amendments,
with two Agentforce agents (Agent Script) and four "agent intelligence" use cases.

Demo org: `esm264` (shared trial org). Customer personas: Groupe Horizon (live fleet, contract 00000106), Groupe Altea (new customer for the live contract flow) and ten more demo customers ready for the same journey (`BYTP_DemoSetup` creates, enables the portal login of, and resets a demo customer).

## Contents

| Folder | What it holds |
|---|---|
| `salesforce/` | Salesforce DX project with all demo metadata: Apex, triggers, LWC (portal, assistant, card renderers), custom fields, list views, sharing rules, permission sets, app, flows, approval process, Lightning types, Agent Script bundles, planner bundles, Enhanced Chat deployment, Experience site (Bouygues Pro) |
| `data/catalog/` | Product model export: products, bundle structure (child items), attributes and assignments, catalogs, catalog links, override definitions, promotions |
| `data/rules/` | Product relationships (Relies On / Requires / Excludes) |
| `data/pricing/` | B2B price list, price list entries (incl. volume tiers), pricing elements, pricebook entries |
| `data/templates/` | ESM Sales Config Templates (quote and order profile templates, customer order templates), tags, tag links, template quote lines and template order items |
| `data/demo_customers/` | Ten demo customers (accounts, sites, admin, deputy, directory, meeting notes, expected profiles) created with `BYTP_DemoSetup` |
| `data/contract/` | Groupe Horizon framework contract and its profile lines (current and end-dated) |
| `docs/` | Combined demo script for all personas (docx/pdf), E2E demo story (docx/pdf), product model design and simple guide, use-case deck (pptx/pdf), business video and narration script, ESM agent recording script, screenshots |
| `scripts/` | Data export script, deck and video generators, build and test scripts used during the build |

Data exports keep the org record IDs so the relationships between records can be followed.

## Solution overview

**Product model (EPC).** Bouygues Telecom Pro catalog: mobile plans, plan + smartphone bundles, options, fixed offers per site (Accès, Internet, VPN MPLS, BSIP), attributes, B2B price list with volume tiers, relationship rules (each fixed offer relies on the site Accès).

**Profiles as ESM templates.** Profil Directeur / Commercial / Technicien / Bureau / Site Pro quote templates (record type Template Quote) and order templates (Template Order), categories and tags.

**Seller – Bouygues Deal Agent (Agent Script, employee agent, v6).** Opportunity from meeting notes; profile recommendation from a customer email or tender (with reasoning and points to clarify); quote from templates with groups and slots; Accès linking and rules check; profile discounts, KPIs and deal desk approval; deal desk review with counter-proposal; proposal and framework contract; signed amendments; account fleet review (upsell and retention).

**Framework contract → order templates.** On activation (and on any contract line change) a customer order template per profile is built with standard ESM actions (Create Cart, Apply Template / Add Product, Save Template), approved, tagged (customer, contract, profile, Mobile) and linked to the contract line; the previous version becomes Obsolete. The portal resolves the template via the contract line, then the standard Search Template, then the generic profile template, with a consistency guard.

**Customer – Bouygues Pro portal (Experience Cloud) and Assistant Bouygues Pro (service agent, v11, Enhanced Chat).** Profiles, prices and seats; ordering lines for named subscribers (one Enterprise Order, one sub-order per subscriber, Order Management); subscriber and RIO checks; lines and orders; changes (suspend, reactivate, disconnect, change profile, replace device) approved by the back office and executed as ESM change orders; seat amendments and package (content) amendments.

**Contract amendments.** Seats: the contract line quantity is increased at the contract price. Content: the profile's contract line is end-dated (Inactive) and a new line with the new bundle is added in the same group (Original Line Item = old line); the customer order template is rebuilt.

**Back-office approval.** Customer change requests (MACD cases) are reviewed in the Enterprise Sales app (Cases → "Bouygues – Change requests to approve") with the Change request approval panel: lines, contract checks, comment, Approve or Reject. Approve runs the standard ESM change order; Reject records the reason, shown to the customer in the portal.

**Agent intelligence.**
1. Fleet right-sizing advisor – usage vs profiles, priced recommendations, seat checks across recommendations, one-click action (portal Advisor tab, assistant, chat, seller account review).
2. Customer email / tender → reasoned profile proposal (Deal Agent).
3. Deal desk counter-proposal – margin guardrails, safe discount per profile, benchmark, term trade (Deal Agent).
4. Order check – job title vs profile (company directory), existing line, duplicates, RIO (portal, assistant, chat).

## Data model additions

| Object | Field | Purpose |
|---|---|---|
| Sales Config Template | `BYTP_Account__c`, `BYTP_Contract__c`, `BYTP_Profile__c` | Customer order template ↔ customer, framework contract, profile |
| Contract Line Item | `BYTP_Order_Template__c` | Order template of the contract profile |
| Asset | `BYTP_Avg_Data_GB__c`, `BYTP_Months_Over_Allowance__c`, `BYTP_Overage_EUR__c`, `BYTP_Roaming_Days_World__c`, `BYTP_Last_Usage_Date__c` | 3-month usage snapshot (stands in for the billing / mediation feed) |
| Quote | `BYTP_Deal_Margin__c`, `BYTP_Max_Profile_Discount__c`, `BYTP_Contract_Value__c`, `BYTP_KPI_Summary__c`, `BYTP_Approval_Status__c` | Deal KPIs and approval |
| Platform event | `BYTP_Portal_Request__e` | Back-office handoff (submit, template sync, amendments) |

## Apex classes

| Class | Purpose |
|---|---|
| `BYTPPricingPlanStepImpl` | Bouygues Telecom Pro – pricing step used ONLY by the "BYTP Volume Discount" step of the Default Pricing Plan. Fills vlocity_cmt__EffectiveQuantity__c in memory on BYTP_ lines (Quantity x parent's effective quantity) so t |
| `BYTP_AgentCards` | Cards returned by the Assistant Bouygues Pro agent actions (custom Lightning type bytpAgentCard, Enhanced Chat). Field names avoid reserved HTML attribute names such as title. |
| `BYTP_ApplyAmendment` | Seller agent action: after the customer signs an amendment quote, adds its lines to the framework contract. |
| `BYTP_ApplyProfileDiscount` | Agent action: apply a deal discount (%) to one profile of an enterprise quote, (re-price afterwards with BYTP Reprice Cart). |
| `BYTP_AssistantController` | In-portal Assistant Bouygues Pro: understands the admin's request (profiles, ordering, RIO, subscriber checks, lines, orders, changes, amendments), runs the same actions as the service agent and returns a reply with a ri |
| `BYTP_CartPricing` | Bouygues demo: re-prices a cart through the CPQ REST pricing endpoint (the same path the ESM screens use), so Bouygues volume tiers and profile discounts are applied after agent actions. |
| `BYTP_CatalogRules` | Bouygues Telecom Pro catalog checks, run inside the ESM validation (ESM_MRO_Service.validate). Messages use the ESM message shape so they show in the cart and block submit like the existing ESM checks. BYTP-001 Same fixe |
| `BYTP_CheckQuote` | Agent action: checks the quote against the Bouygues rules (BYTP-001/002/003) and missing Accès links. |
| `BYTP_CreateFrameContract` | Agent action: creates the framework contract from an accepted quote (contract groups per profile, contract lines) and can activate it. |
| `BYTP_CreateOpportunity` | Agent action: creates the opportunity for a business customer from the seller's request or meeting notes (discovery notes). |
| `BYTP_Deal` | Bouygues demo – deal logic shared by the agent actions: profiles on an enterprise quote, profile discount, profitability KPIs and the framework contract. A "profile" is a quote group (Directeur, Commercial, ...) or, for  |
| `BYTP_DealDeskAdvisor` | Deal desk review of a quote: instead of approve / reject, reasons on margin by profile, the guardrails and past deals, and proposes the best counter-offer: A approve as is when every profile stays above the profile margi |
| `BYTP_DealKpis` | Agent action: profitability KPIs per profile (margin, ARPU, contract value, phone subsidy payback) and approval need. |
| `BYTP_FleetAdvisor` | Fleet right-sizing advisor. Reads the usage snapshot of every mobile line (3 months, from billing) against the framework contract profiles and returns ranked, priced recommendations: move heavy users of a profile who pay |
| `BYTP_GenerateProposal` | Agent action: generates the customer proposal PDF and attaches it to the quote. |
| `BYTP_GetDealContext` | Agent action: reads the opportunity needs (discovery notes), the customer sites and the existing quotes. |
| `BYTP_LinkSiteAccess` | Agent action: links every fixed offer on each site to the Accès of the same site (Relies-On link, as the ESM Edit Product Relationships screen does). |
| `BYTP_Macd` | Executes an approved MACD change request as a standard ESM change order: Enterprise Quote from the existing assets (Asset to Quote) -> change action on the lines -> Create Final Orders -> sub-orders submitted to Order Ma |
| `BYTP_Ootb` | Bouygues demo: calls standard ESM (vlocity_cmt) invocable actions from Apex. |
| `BYTP_OrderReview` | Order review before new lines are ordered on a profile: catches what a careful account manager would notice. - job title (given, or from the company directory) that does not fit the chosen profile - subscriber who alread |
| `BYTP_PA_Amendment` | Assistant Bouygues Pro action: BYTP Portal Request Amendment. |
| `BYTP_PA_Change` | Assistant Bouygues Pro action: BYTP Portal Request Change. |
| `BYTP_PA_CheckRio` | Assistant Bouygues Pro action: BYTP Portal Check RIO. |
| `BYTP_PA_CheckSubscriber` | Assistant Bouygues Pro action: BYTP Portal Check Subscriber. |
| `BYTP_PA_FleetReview` | Agent action (Assistant Bouygues Pro and Bouygues Deal Agent): fleet right-sizing review, or act on one recommendation. |
| `BYTP_PA_Lines` | Assistant Bouygues Pro action: BYTP Portal Lines. |
| `BYTP_PA_OrderLines` | Assistant Bouygues Pro action: BYTP Portal Order Lines. |
| `BYTP_PA_Orders` | Assistant Bouygues Pro action: BYTP Portal Orders. |
| `BYTP_PA_Profiles` | Assistant Bouygues Pro action: BYTP Portal Profiles. |
| `BYTP_PA_Upgrade` | Assistant Bouygues Pro actions: upgrade menu of a profile and content-change amendment request. |
| `BYTP_PlaceProfileTemplate` | Agent action: applies a profile template (standard Apply Quote or Order Template) and places the new lines either on a profile group with N slots (standard Create Group) or on a site. Run "BYTP Reprice Cart" afterwards. |
| `BYTP_Portal` | Bouygues Pro customer portal service (used by the portal LWCs and the Assistant Bouygues Pro agent). Ordering follows the ESM Enterprise Order flow with the standard ESM services: create Enterprise Order -> apply the pro |
| `BYTP_PortalCards` | Rich card returned by the Assistant Bouygues Pro actions (rendered by the bytpCardRenderer LWC in Enhanced Chat and in the portal). |
| `BYTP_PortalController` | Bouygues Pro portal controller (LWC). The company is the logged-in admin's account (demo: Groupe Horizon). |
| `BYTP_ProposalController` | Bouygues demo: data for the customer proposal PDF (profiles, lines, prices; no internal margins). |
| `BYTP_RecommendProfiles` | Deal Agent action: turns the needs the agent understood from a customer email, tender or meeting notes into a priced profile proposal, with the reasoning for each choice, the gaps to clarify and the discount the budget i |
| `BYTP_StartProfileQuote` | Agent action: creates the enterprise quote for an opportunity (standard Create Quote) and adds the customer sites (standard Create Quote Members). |
| `BYTP_SubmitDealApproval` | Agent action: submits the quote to deal desk approval with the agent's justification. |
| `BYTP_TemplateSync` | Keeps the customer's ESM Order templates in line with its framework contract – no data-model change on Sales Config Template. For every mobile profile of the contract, with standard ESM actions only: Create Cart -> Apply |
| `BYTP_Upgrade` | Content-change amendment of a framework contract profile (e.g. Technicien gets the Commercial package: 100 Go + Samsung). options() upgrade menu = the other approved profile packages (catalog templates), list and indicat |
| `CpqNextPricingPlanHelper` | This method is a reference method for custome and not used anywhere, hence commenting out for increasing code coverage private void processOutputAttributeAndVariableMap(Map<String, Object> input,List<Object> procResult,M |
| `CustomPricingPlanStepImpl` | — |
| `ESM_MRO_Service` | [ESM-MRO | R1.0 | Added 2026-11-18 | AC1-AC10, D1-D5] ESM Mandatory Relies-On service. Single place for: validate - missing mandatory links in a cart (working cart, enterprise quote/order) AC2, AC3, AC4 autoLink - link w |

Tests: `BYTPPricingPlanStepImplTest`, `BYTP_CartPricingTest`, `BYTP_CatalogRulesTest`, `BYTP_CreateOpportunityTest`, `BYTP_DealTest`, `BYTP_IntelTest`, `BYTP_MacdTest`, `BYTP_PortalTest`, `BYTP_TemplateSyncTest`, `BYTP_UpgradeTest`

## Triggers

| Trigger | Purpose |
|---|---|
| `BYTP_CaseMacdTrigger` | Bouygues closes (approves) a portal MACD change request -> standard ESM change order on the assets. |
| `BYTP_ContractLineTemplateSync` | Contract profile added or its product changed: refresh the customer's order templates (BYTP_TemplateSync). |
| `BYTP_ContractTemplateSync` | Framework contract activated: refresh the customer's order templates (BYTP_TemplateSync). |
| `BYTP_PortalRequestTrigger` | Processes portal / assistant requests as the licensed ESM user (see PlatformEventSubscriberConfig). |

## Lightning web components

`bytpAgentCardRenderer`, `bytpAssistant`, `bytpCardRenderer`, `bytpPortal`, `bytpProfilesCardRenderer`

## Data export summary

| File | Records |
|---|---|
| `data/catalog/attribute_assignments.json` | 192 |
| `data/catalog/attributes.json` | 31 |
| `data/catalog/catalog_product_relationships.json` | 43 |
| `data/catalog/catalogs.json` | 2 |
| `data/catalog/override_definitions.json` | 5 |
| `data/catalog/product_child_items.json` | 192 |
| `data/catalog/products.json` | 77 |
| `data/catalog/promotions.json` | 3 |
| `data/contract/contract_lines.json` | 17 |
| `data/contract/contracts.json` | 2 |
| `data/pricing/price_list_entries.json` | 98 |
| `data/pricing/price_lists.json` | 1 |
| `data/pricing/pricebook_entries.json` | 77 |
| `data/pricing/pricing_elements.json` | 368 |
| `data/rules/product_relationships.json` | 61 |
| `data/templates/sales_config_templates.json` | 13 |
| `data/templates/template_order_items.json` | 56 |
| `data/templates/template_quote_lines.json` | 32 |
| `data/templates/template_tag_links.json` | 31 |
| `data/templates/template_tags.json` | 10 |

## Deploying to another org

Prerequisites: Communications Cloud with ESM and Order Management, Agentforce with Agent Script (AiAuthoringBundle), Experience Cloud (Partner Community licences for portal personas), Enhanced Chat.

1. Load the product model, rules, pricing and templates from `data/` (EPC DataPacks or a data loader, in dependency order: attributes → products → child items → assignments → relationships → price list → entries → catalogs → templates).
2. Deploy `salesforce/` (custom fields and objects first, then Apex and triggers, LWC, permission sets, sharing rules, app, site, agents).
3. Agents: commit and activate the Agent Script versions; for Assistant Bouygues Pro add the Customer Web Client surface to the planner, activate, then republish the "Bouygues Pro Chat" deployment and the Bouygues Pro site.
4. Portal personas on the partner profile "Bouygues Pro Portal Partner" with the OmniStudio runtime licence and the BYTP permission sets.
5. Optional demo data: usage snapshot on assets, company directory contacts, Groupe Horizon contract.

Shared-org notes: catalog objects were set to external Read for portal ordering; the Mandatory Relies-On customisation built in this org is not part of the demo story.
