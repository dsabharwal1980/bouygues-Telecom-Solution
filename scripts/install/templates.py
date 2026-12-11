"""Stage 4: copy the generic Bouygues profile templates (quote + order) with their lines and tags."""
import sys
from sf import Org, NS, log
from clone import Cloner
N = NS


def run(src, tgt):
    c = Cloner(src, tgt)
    tpl = src.q(f"SELECT Id, Name, {N}TemplateQuoteId__c, {N}TemplateOrderId__c FROM {N}SalesConfigTemplate__c WHERE Name LIKE 'Profil %'")
    tq = [r[f'{N}TemplateQuoteId__c'] for r in tpl if r.get(f'{N}TemplateQuoteId__c')]
    to = [r[f'{N}TemplateOrderId__c'] for r in tpl if r.get(f'{N}TemplateOrderId__c')]
    qin, oin = "','".join(tq), "','".join(to)
    # the ESM template account / opportunity exist in every ESM org: match them by name
    for obj, where in (('Account', f"Id IN (SELECT AccountId FROM Quote WHERE Id IN ('{qin}'))"),
                       ('Opportunity', f"Id IN (SELECT OpportunityId FROM Quote WHERE Id IN ('{qin}'))")):
        for r in src.q(f'SELECT Id, Name FROM {obj} WHERE {where}'):
            t = tgt.q1(f"SELECT Id FROM {obj} WHERE Name = '{r['Name']}' LIMIT 1")
            if t:
                c.note(r['Id'], t['Id']); log(f'  {obj} "{r["Name"]}" matched in the target')
            else:
                log(f'  {obj} "{r["Name"]}" not in the target: copying it')
                c.copy(obj, f"Id = '{r['Id']}'")
    tgt.save()
    # baseline products used inside the Bouygues bundles: match their standard price book entries by product code
    tpbe = {r['Product2']['ProductCode']: r['Id'] for r in tgt.q("SELECT Id, Product2.ProductCode FROM PricebookEntry WHERE Pricebook2.IsStandard = true AND IsActive = true")}
    hit = 0
    for r in src.q(f"SELECT PricebookEntryId, Product2.ProductCode FROM QuoteLineItem WHERE QuoteId IN ('{qin}')") + \
             src.q(f"SELECT PricebookEntryId, Product2.ProductCode FROM OrderItem WHERE OrderId IN ('{oin}')"):
        code = r['Product2']['ProductCode']
        if not c.mapped(r['PricebookEntryId']) and code in tpbe:
            c.note(r['PricebookEntryId'], tpbe[code]); hit += 1
    tgt.save(); log(f'  baseline price book entries matched by product code: {hit}')
    log('template quotes and lines')
    c.copy('Quote', f"Id IN ('{qin}')", label='Template quotes')
    c.copy('QuoteLineItem', f"QuoteId IN ('{qin}')", label='Template quote lines')
    log('template orders and lines')
    c.copy('Order', f"Id IN ('{oin}')", fixed={'Status': 'Draft'}, label='Template orders')
    c.copy('OrderItem', f"OrderId IN ('{oin}')", label='Template order lines')
    log('templates, tags and links')
    c.copy(f'{N}SalesConfigTemplate__c', "Name LIKE 'Profil %'", label='SalesConfigTemplate')
    tin = "','".join(r['Id'] for r in tpl)
    c.copy(f'{N}SalesConfigTemplateTag__c', f"Id IN (SELECT {N}SalesConfigTemplateTagId__c FROM {N}SalesConfigTemplateTagLink__c WHERE {N}SalesConfigTemplateId__c IN ('{tin}'))",
           key='Name', label='Template tags')
    c.copy(f'{N}SalesConfigTemplateTagLink__c', f"{N}SalesConfigTemplateId__c IN ('{tin}')", label='Template tag links')
    from catalog_fix import relink
    relink(c, f'{N}SalesConfigTemplate__c', "Name LIKE 'Profil %'", [f'{N}TemplateQuoteId__c', f'{N}TemplateOrderId__c'])
    for r in tgt.q(f"SELECT Id, Name, {N}Status__c, {N}TemplateQuoteId__c, {N}TemplateOrderId__c FROM {N}SalesConfigTemplate__c WHERE Name LIKE 'Profil %' ORDER BY Name"):
        q, od = r.get(f'{N}TemplateQuoteId__c'), r.get(f'{N}TemplateOrderId__c')
        n = len(tgt.q(f"SELECT Id FROM QuoteLineItem WHERE QuoteId = '{q}'")) if q else len(tgt.q(f"SELECT Id FROM OrderItem WHERE OrderId = '{od}'")) if od else 0
        tags = len(tgt.q(f"SELECT Id FROM {N}SalesConfigTemplateTagLink__c WHERE {N}SalesConfigTemplateId__c = '{r['Id']}'"))
        log(f"  {r['Name']:32} {r[f'{N}Status__c']:9} {'quote' if q else 'order' if od else 'NONE '} lines {n:3}  tags {tags}")
    return c


if __name__ == '__main__':
    run(Org(sys.argv[1]), Org(sys.argv[2]))
