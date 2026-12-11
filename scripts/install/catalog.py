"""Stage 3: copy the Bouygues EPC catalog (attributes, products, structure, catalogs, pricing, rules)."""
import sys
from sf import Org, NS, log
from clone import Cloner
N = NS


def run(src, tgt):
    c = Cloner(src, tgt)
    log('catalog: picklists and attributes')
    c.copy(f'{N}Picklist__c', f"{N}Code__c LIKE 'BYTP%'", key=f'{N}Code__c')
    c.copy(f'{N}PicklistValue__c', f"{N}PicklistId__r.{N}Code__c LIKE 'BYTP%'")
    c.copy(f'{N}AttributeCategory__c', f"{N}Code__c LIKE 'BYTP%'", key=f'{N}Code__c')
    c.copy(f'{N}Attribute__c', f"{N}Code__c LIKE 'BYTP%'", key=f'{N}Code__c')
    log('catalog: object types and products')
    c.copy(f'{N}ObjectClass__c', "Name LIKE 'BYTP%'", key='Name')
    c.copy('Product2', "ProductCode LIKE 'BYTP_%'", key='ProductCode')
    pids = [r['Id'] for r in src.q("SELECT Id FROM Product2 WHERE ProductCode LIKE 'BYTP_%'")]
    oids = [r['Id'] for r in src.q(f"SELECT Id FROM {N}ObjectClass__c WHERE Name LIKE 'BYTP%'")]
    ids = "','".join(pids + oids)
    c.copy(f'{N}AttributeAssignment__c', f"{N}ObjectId__c IN ('{ids}')", label='AttributeAssignment')
    c.copy(f'{N}ProductChildItem__c', f"{N}ParentProductId__r.ProductCode LIKE 'BYTP_%'", label='ProductChildItem')
    log('catalog: catalogs')
    c.copy(f'{N}Catalog__c', f"{N}CatalogCode__c LIKE 'BYTP%'", key=f'{N}CatalogCode__c')
    c.copy(f'{N}CatalogRelationship__c', f"{N}ChildCatalogId__r.{N}CatalogCode__c LIKE 'BYTP%' OR {N}ParentCatalogId__r.{N}CatalogCode__c LIKE 'BYTP%'", label='CatalogRelationship')
    c.copy(f'{N}CatalogProductRelationship__c', f"{N}Product2Id__r.ProductCode LIKE 'BYTP_%'", label='CatalogProductRelationship')
    log('catalog: pricing')
    c.copy(f'{N}PricingElement__c', f"Id IN (SELECT {N}PricingElementId__c FROM {N}PriceListEntry__c WHERE {N}ProductId__r.ProductCode LIKE 'BYTP_%')", label='PricingElement')
    c.copy('PricebookEntry', "Product2.ProductCode LIKE 'BYTP_%' AND Pricebook2.IsStandard = true", label='PricebookEntry (standard)')
    c.copy('PricebookEntry', "Product2.ProductCode LIKE 'BYTP_%' AND Pricebook2.IsStandard = false", label='PricebookEntry (other)')
    c.copy(f'{N}PriceListEntry__c', f"{N}ProductId__r.ProductCode LIKE 'BYTP_%'", label='PriceListEntry')
    log('catalog: rules and overrides')
    c.copy(f'{N}ProductRelationship__c', f"{N}Product2Id__r.ProductCode LIKE 'BYTP_%'", label='ProductRelationship')
    c.copy(f'{N}OverrideDefinition__c', f"{N}ProductId__r.ProductCode LIKE 'BYTP_%'", label='OverrideDefinition')
    log('catalog: remap ids held in product JSON')
    tp = "ProductCode LIKE 'BYTP_%'"
    jf = [f for f in (f'{N}JSONAttribute__c', f'{N}AttributeMetadata__c', f'{N}AttributeDefaultValues__c',
                      f'{N}AttributeRules__c', f'{N}CategoryData__c')
          if f in {x['name'] for x in c.desc(tgt, 'Product2')['fields']}]
    c.remap_text('Product2', jf, tp)
    return c


if __name__ == '__main__':
    run(Org(sys.argv[1]), Org(sys.argv[2]))
