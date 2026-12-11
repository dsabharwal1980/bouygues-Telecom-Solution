# Bouygues demo installer

Copies the complete Bouygues Telecom Entreprises solution from the reference org (esm264) into another
ESM org that has the same Vlocity CMT package (tested: sfcom7, CMT 900.668).

```
python3 install.py <source-alias> <target-alias> <portal-suffix> [--from <stage>]
```

Stages (each one is idempotent; ids are recorded in `reg_<target>.json`):

| Stage | What it does |
|---|---|
| metadata | Apex, LWC, objects, flows, layouts, permission sets (wave 1), chat (wave 2), agent bundles (wave 3) |
| permsets | Assigns the Bouygues permission sets (incl. BYTP_ESM_Record_Types) to the admin |
| catalog | Attributes, 77 products, structure, catalogs, price list entries, rules |
| catalog_fix | Reuses baseline pricing elements by code, promotions, picklist defaults, volume-tier pricing step |
| pricing_matrix | BYTPVolumePricingMatrix (V1 + V2, 82 rows each) and BYTPVolumePricingProcedure – without them the profile groups price as 1 line |
| templates | 5 quote + 4 order profile templates |
| customers | 12 customers, sites, contacts, Groupe Horizon contracts (activated through the contract lifecycle), 2,969 line assets, cases |
| site | Bouygues Pro experience site (wave 4) |
| portal_users | Portal logins for the customer admins (`<username>.<portal-suffix>`) |

Manual steps after the run:

1. Agentforce Builder: open each agent, Commit Version, Activate (the CLI publish fails on TLS in this environment).
2. Vlocity CMT Administration > Maintenance Jobs: Product Hierarchy Maintenance, then Clear Managed Platform Cache.
3. Experience Builder: publish the Bouygues Pro site if it is not Live.
4. Enhanced Chat and the customer Assistant need Messaging – only if the org is licensed for it.

Verify with the journey runner: `JORG=<target-alias> python3 ../journey/act1a.py` … `act6.py`, then
`resetCustomer` for Groupe Altea and `reset.py` for Groupe Horizon.
