/** Agent action: checks the quote against the Bouygues rules (BYTP-001/002/003) and missing Accès links. */
public with sharing class BYTP_CheckQuote {
    public class Input { @InvocableVariable(label='Quote ID' required=true) public String quoteId; }
    public class Output {
        @InvocableVariable public Boolean ok;
        @InvocableVariable public String issues;
    }
    @InvocableMethod(label='BYTP Check Quote' description='Lists rule violations and fixed offers without an Accès link.')
    public static List<Output> check(List<Input> inputs) {
        List<Output> res = new List<Output>();
        for (Input i : inputs) {
            List<String> msgs = new List<String>();
            for (Map<String, Object> m : BYTP_CatalogRules.validate(i.quoteId)) msgs.add(m.get('code') + ': ' + m.get('message'));
            Set<Id> linked = new Set<Id>();
            for (vlocity_cmt__QuoteLineItemRelationship__c r : [SELECT vlocity_cmt__QuoteLineItemId__c FROM vlocity_cmt__QuoteLineItemRelationship__c WHERE vlocity_cmt__QuoteId__c = :i.quoteId AND vlocity_cmt__RelationshipType__c = 'ReliesOn'])
                linked.add(r.vlocity_cmt__QuoteLineItemId__c);
            Set<Id> needs = new Set<Id>();
            for (vlocity_cmt__ProductRelationship__c pr : [SELECT vlocity_cmt__Product2Id__c FROM vlocity_cmt__ProductRelationship__c WHERE vlocity_cmt__RelationshipType__c = 'ReliesOn' AND vlocity_cmt__Product2Id__r.ProductCode LIKE 'BYTP_FIX_%'])
                needs.add(pr.vlocity_cmt__Product2Id__c);
            for (QuoteLineItem l : [SELECT Id, Product2Id, Product2.Name, vlocity_cmt__QuoteMemberId__r.Name FROM QuoteLineItem WHERE QuoteId = :i.quoteId AND vlocity_cmt__ParentItemId__c = null AND Product2Id IN :needs])
                if (!linked.contains(l.Id)) msgs.add('LINK: ' + l.Product2.Name + (l.vlocity_cmt__QuoteMemberId__r == null ? '' : ' on ' + l.vlocity_cmt__QuoteMemberId__r.Name) + ' is not linked to its Accès yet.');
            Output o = new Output();
            o.ok = msgs.isEmpty();
            o.issues = msgs.isEmpty() ? 'No issue: the quote follows the Bouygues rules.' : String.join(msgs, '\n');
            res.add(o);
        }
        return res;
    }
}
