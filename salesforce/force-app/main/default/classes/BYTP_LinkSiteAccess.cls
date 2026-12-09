/** Agent action: links every fixed offer on each site to the Accès of the same site (Relies-On link, as the ESM Edit Product Relationships screen does). */
public with sharing class BYTP_LinkSiteAccess {
    public class Input { @InvocableVariable(label='Quote ID' required=true) public String quoteId; }
    public class Output { @InvocableVariable public String result; }
    @InvocableMethod(label='BYTP Link Site Access' description='Links each fixed offer to the Accès on the same site.')
    public static List<Output> link(List<Input> inputs) {
        List<Output> res = new List<Output>();
        for (Input i : inputs) {
            Map<Id, vlocity_cmt__ProductRelationship__c> rule = new Map<Id, vlocity_cmt__ProductRelationship__c>();
            for (vlocity_cmt__ProductRelationship__c pr : [SELECT vlocity_cmt__Product2Id__c, vlocity_cmt__GlobalKey__c, vlocity_cmt__RelatedProductId__r.ProductCode
                    FROM vlocity_cmt__ProductRelationship__c WHERE vlocity_cmt__RelationshipType__c = 'ReliesOn' AND vlocity_cmt__RelatedProductId__r.ProductCode = 'BYTP_FIX_ACCESS'])
                rule.put(pr.vlocity_cmt__Product2Id__c, pr);
            Set<Id> linked = new Set<Id>();
            for (vlocity_cmt__QuoteLineItemRelationship__c r : [SELECT vlocity_cmt__QuoteLineItemId__c FROM vlocity_cmt__QuoteLineItemRelationship__c WHERE vlocity_cmt__QuoteId__c = :i.quoteId AND vlocity_cmt__RelationshipType__c = 'ReliesOn'])
                linked.add(r.vlocity_cmt__QuoteLineItemId__c);
            Map<Id, Id> accessBySite = new Map<Id, Id>();
            List<QuoteLineItem> roots = [SELECT Id, Product2Id, Product2.ProductCode, vlocity_cmt__QuoteMemberId__c FROM QuoteLineItem WHERE QuoteId = :i.quoteId AND vlocity_cmt__ParentItemId__c = null AND vlocity_cmt__QuoteMemberId__c != null];
            for (QuoteLineItem l : roots) if (l.Product2.ProductCode == 'BYTP_FIX_ACCESS') accessBySite.put(l.vlocity_cmt__QuoteMemberId__c, l.Id);
            List<vlocity_cmt__QuoteLineItemRelationship__c> ins = new List<vlocity_cmt__QuoteLineItemRelationship__c>();
            Integer missing = 0;
            for (QuoteLineItem l : roots) {
                if (!rule.containsKey(l.Product2Id) || linked.contains(l.Id)) continue;
                Id acc = accessBySite.get(l.vlocity_cmt__QuoteMemberId__c);
                if (acc == null) { missing++; continue; }
                ins.add(new vlocity_cmt__QuoteLineItemRelationship__c(vlocity_cmt__QuoteId__c = i.quoteId, vlocity_cmt__QuoteLineItemId__c = l.Id,
                    vlocity_cmt__RelatedQuoteLineItemId__c = acc, vlocity_cmt__RelationshipType__c = 'ReliesOn', vlocity_cmt__Action__c = 'Add',
                    vlocity_cmt__ProductRelationshipIdentifier__c = rule.get(l.Product2Id).vlocity_cmt__GlobalKey__c));
            }
            insert ins;
            Output o = new Output();
            o.result = ins.size() + ' fixed offers linked to the Accès of their site.' + (missing > 0 ? ' ' + missing + ' offers have no Accès on their site: add one.' : '');
            res.add(o);
        }
        return res;
    }
}
