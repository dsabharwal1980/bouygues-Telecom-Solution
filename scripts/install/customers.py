"""Stage 5: copy the demo customers (accounts, sites, billing, contacts, premises) and
Groupe Horizon's live fleet (framework contract, contract lines, line assets with usage, change requests)."""
import sys
from sf import Org, NS, log
from clone import Cloner
N = NS
CUSTOMERS = ['Groupe Altea', 'Groupe Horizon', 'Groupe Méridien', 'Atelier Navarre', 'Clinéa Santé', 'Batiloire Construction',
             'Verdance Énergie', 'Hôtels Riviera Azur', 'TransAlpes Logistique', 'Banque Solidaire du Nord',
             'Agrinova Coopérative', 'Numéria Services']


def q_in(vals):
    return "'" + "','".join(v.replace("'", "\\'") for v in vals) + "'"


def run(src, tgt):
    c = Cloner(src, tgt)
    names = q_in(CUSTOMERS)
    top = f"Name IN ({names}) AND ParentId = null"
    log('customers')
    c.copy('Account', top, label='Customer accounts', skip=(f'{N}PremisesId__c',))
    c.copy('Account', f"Parent.Name IN ({names}) AND Parent.ParentId = null", label='Billing / site / subscriber accounts',
           skip=(f'{N}PremisesId__c',))
    c.copy(f'{N}Premises__c', f"Id IN (SELECT {N}PremisesId__c FROM Account WHERE ({top}) OR (Parent.Name IN ({names}) AND Parent.ParentId = null))", label='Premises')
    from catalog_fix import relink
    relink(c, 'Account', f"({top}) OR (Parent.Name IN ({names}) AND Parent.ParentId = null)", [f'{N}PremisesId__c'])
    c.copy('Contact', f"Account.Name IN ({names}) OR Account.Parent.Name IN ({names})", label='Contacts')
    log('Groupe Horizon: framework contract and fleet')
    hz = "Account.Name = 'Groupe Horizon' AND Account.ParentId = null"
    c.copy('Contract', hz, label='Contracts', fixed={'Status': 'Draft'})
    c.copy(f'{N}ContractGroup__c', f"{N}ContractId__r.Account.Name = 'Groupe Horizon'", label='Contract groups')
    c.copy(f'{N}ContractLineItem__c', f"{N}ContractId__r.Account.Name = 'Groupe Horizon'", label='Contract lines',
           self_refs=(f'{N}OriginalLineItemId__c',))
    c.copy('Asset', "Account.Name = 'Groupe Horizon' AND Account.ParentId = null", label='Line assets', self_refs=('ParentId', 'RootAssetId'))
    relink(c, 'Asset', "Account.Name = 'Groupe Horizon' AND Account.ParentId = null", [f'{N}BillingAccountId__c', f'{N}ServiceAccountId__c'])
    activate_contracts(c, hz)
    log('Groupe Horizon: change requests')
    c.copy('Case', hz, label='Cases')
    c.copy('CaseComment', "Parent.Account.Name = 'Groupe Horizon'", label='Case comments')
    return c


LIFECYCLE = ['Awaiting Approval', 'Negotiating', 'Awaiting Signature', 'Signed', 'Activated']


def activate_contracts(c, where):
    """Contracts are copied as Draft (lines need an editable parent). Activate the ones active in the source through
    the org's contract lifecycle, keep the source activation date (the portal picks the latest activated contract),
    then ask the Bouygues template sync to build the customer order templates."""
    done = []
    for r in c.s.q(f"SELECT Id, Status, ActivatedDate FROM Contract WHERE {where} ORDER BY ActivatedDate"):
        tid = c.mapped(r['Id'])
        if not tid or r['Status'] != 'Activated':
            continue
        cur = c.t.q(f"SELECT Status FROM Contract WHERE Id = '{tid}'")[0]['Status']
        steps = LIFECYCLE[LIFECYCLE.index(cur) + 1:] if cur in LIFECYCLE else LIFECYCLE
        for st in steps:
            try:
                c._update('Contract', [{'Id': tid, 'Status': st}])
            except Exception as e:   # orgs without the lifecycle validation accept a direct jump
                log(f'    contract {tid} -> {st}: {e}')
        if r.get('ActivatedDate'):
            c._update('Contract', [{'Id': tid, 'ActivatedDate': r['ActivatedDate']}])
        done.append(tid)
    if done:
        c.t.apex("BYTP_TemplateSync.requestSync(new Set<Id>{'" + "','".join(done) + "'});")
    log(f'  activated contracts: {len(done)} (template sync requested)')


if __name__ == '__main__':
    run(Org(sys.argv[1]), Org(sys.argv[2]))
