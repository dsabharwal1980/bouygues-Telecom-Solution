"""Stage 3b: link reused baseline pricing elements, promotions and picklist defaults."""
import sys
from sf import Org, NS, log
import clone
from clone import Cloner
clone.NATURAL[NS + 'PricingPlan__c'] = ['Name']
N = NS


def relink(c, obj, where, fields):
    """For records already copied, set lookups that could not be resolved at copy time."""
    src = c.s.q(f"SELECT Id, {', '.join(fields)} FROM {obj} WHERE {where}")
    upd = []
    for r in src:
        tid = c.mapped(r['Id'])
        if not tid:
            continue
        body = {}
        for f in fields:
            v = r.get(f)
            if v and c.mapped(v):
                body[f] = c.mapped(v)
        if body:
            upd.append(dict(body, Id=tid))
    if upd:
        c._update(obj, upd)
    log(f'  relinked {obj:38} {len(upd)} record(s) ({", ".join(fields)})')


def run(src, tgt):
    c = Cloner(src, tgt)
    log('pricing elements: reuse the baseline ones by code, copy the rest')
    c.copy(f'{N}PricingElement__c', f"Id IN (SELECT {N}PricingElementId__c FROM {N}PriceListEntry__c WHERE {N}ProductId__r.ProductCode LIKE 'BYTP_%')",
           key=f'{N}Code__c', label='PricingElement')
    log('promotions used by the Bouygues price entries')
    c.copy(f'{N}Promotion__c', f"Id IN (SELECT {N}PromotionId__c FROM {N}PriceListEntry__c WHERE {N}ProductId__r.ProductCode LIKE 'BYTP_%')",
           key=f'{N}Code__c', label='Promotion')
    c.copy(f'{N}PromotionItem__c', f"Id IN (SELECT {N}PromotionItemId__c FROM {N}PriceListEntry__c WHERE {N}ProductId__r.ProductCode LIKE 'BYTP_%')",
           label='PromotionItem')
    relink(c, f'{N}PriceListEntry__c', f"{N}ProductId__r.ProductCode LIKE 'BYTP_%'",
           [f'{N}PricingElementId__c', f'{N}PromotionId__c', f'{N}PromotionItemId__c'])
    log('picklist defaults on attribute assignments')
    # source picklist value -> target, matched on (picklist code, value code)
    sv = c.s.q(f"SELECT Id, {N}Code__c, {N}PicklistId__r.{N}Code__c FROM {N}PicklistValue__c WHERE Id IN "
               f"(SELECT {N}DefaultPicklistValueId__c FROM {N}AttributeAssignment__c WHERE {N}DefaultPicklistValueId__c != null)")
    tv = {(r[f'{N}PicklistId__r'][f'{N}Code__c'] if r.get(f'{N}PicklistId__r') else None, r[f'{N}Code__c']): r['Id']
          for r in c.t.q(f"SELECT Id, {N}Code__c, {N}PicklistId__r.{N}Code__c FROM {N}PicklistValue__c")}
    hit = 0
    for r in sv:
        k = (r[f'{N}PicklistId__r'][f'{N}Code__c'] if r.get(f'{N}PicklistId__r') else None, r[f'{N}Code__c'])
        if k in tv and not c.mapped(r['Id']):
            c.note(r['Id'], tv[k]); hit += 1
    c.t.save()
    log(f'  picklist values matched by code: {hit}')
    pids = [r['Id'] for r in c.s.q("SELECT Id FROM Product2 WHERE ProductCode LIKE 'BYTP_%'")]
    oids = [r['Id'] for r in c.s.q(f"SELECT Id FROM {N}ObjectClass__c WHERE Name LIKE 'BYTP%'")]
    relink(c, f'{N}AttributeAssignment__c', f"{N}ObjectId__c IN ('" + "','".join(pids + oids) + "')", [f'{N}DefaultPicklistValueId__c'])
    c.remap_text('Product2', [f'{N}JSONAttribute__c', f'{N}AttributeMetadata__c'], "ProductCode LIKE 'BYTP_%'")
    log('volume-tier pricing step')
    c.copy(f'{N}PricingPlanStep__c', "Name = 'BYTP Volume Discount'", label='PricingPlanStep (volume tiers)')
    # check
    t = c.t
    log(f"check: price entries without pricing element: {len(t.q(f'''SELECT Id FROM {N}PriceListEntry__c WHERE {N}ProductId__r.ProductCode LIKE 'BYTP_%' AND {N}PricingElementId__c = null'''))}")


if __name__ == '__main__':
    run(Org(sys.argv[1]), Org(sys.argv[2]))
