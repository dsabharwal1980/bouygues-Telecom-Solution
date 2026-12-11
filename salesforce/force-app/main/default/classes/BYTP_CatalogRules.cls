/**
 * Bouygues Telecom Pro catalog checks, run inside the ESM validation (ESM_MRO_Service.validate).
 * Messages use the ESM message shape so they show in the cart and block submit like the existing ESM checks.
 *  BYTP-001  Same fixed offer more than once on one site (any offer that relies on the Accès).
 *  BYTP-002  Plan inside a "+ Smartphone" bundle must be on 24 or 36 months.
 *  BYTP-003  Forfaits Pro sans engagement: maximum 9 lines per company (quote).
 * Only lines of BYTP_ products are checked; other products are never affected.
 */
public with sharing class BYTP_CatalogRules {

    public static final Integer MAX_NO_COMMITMENT_LINES = 9;
    public static final String ACCESS_CODE = 'BYTP_FIX_ACCESS';
    public static final Integer MAX_PER_SITE = 1;
    static final Set<String> BUNDLE_TERMS = new Set<String>{ '2 Years', '3 Years' };
    static final Set<String> INACTIVE = new Set<String>{ 'Disconnect', 'Deleted' };

    public static List<Map<String, Object>> validate(Id cartId) {
        List<Map<String, Object>> out = new List<Map<String, Object>>();
        if (cartId == null || cartId.getSObjectType() != Quote.SObjectType) return out;
        Quote q = [SELECT Id, vlocity_cmt__ParentQuoteId__c FROM Quote WHERE Id = :cartId];
        Id root = q.vlocity_cmt__ParentQuoteId__c != null ? q.vlocity_cmt__ParentQuoteId__c : q.Id;
        List<QuoteLineItem> lines = [
            SELECT Id, Quantity, Product2Id, Product2.Name, Product2.ProductCode, vlocity_cmt__Action__c, vlocity_cmt__ProvisioningStatus__c,
                   vlocity_cmt__QuoteMemberId__c, vlocity_cmt__QuoteMemberId__r.Name, vlocity_cmt__RootItemId__c, vlocity_cmt__ParentItemId__c,
                   vlocity_cmt__AttributeSelectedValues__c
            FROM QuoteLineItem
            WHERE (QuoteId = :root OR Quote.vlocity_cmt__ParentQuoteId__c = :root) AND Product2.ProductCode LIKE 'BYTP_%'];
        if (lines.isEmpty()) return out;
        Map<Id, QuoteLineItem> byId = new Map<Id, QuoteLineItem>(lines);
        out.addAll(oncePerSite(lines));
        out.addAll(bundleTerms(lines, byId));
        out.addAll(noCommitmentLimit(lines));
        return out;
    }

    static Boolean active(QuoteLineItem l) {
        return !INACTIVE.contains(l.vlocity_cmt__Action__c) && !INACTIVE.contains(l.vlocity_cmt__ProvisioningStatus__c);
    }

    static Map<String, Object> msg(String code, String text, Id lineId) {
        return new Map<String, Object>{ 'code' => code, 'severity' => 'ERROR', 'message' => text, 'lineId' => lineId,
            'candidates' => new List<Object>(), 'multiple' => false, 'action' => 'Add' };
    }

    /** BYTP-001: an offer that relies on the Accès can be ordered once per site (the Accès itself is shared by all of them). */
    @TestVisible static List<Map<String, Object>> oncePerSite(List<QuoteLineItem> lines) {
        List<Map<String, Object>> out = new List<Map<String, Object>>();
        Map<Id, Decimal> maxByProduct = new Map<Id, Decimal>();
        for (vlocity_cmt__ProductRelationship__c r : [
                SELECT vlocity_cmt__Product2Id__c FROM vlocity_cmt__ProductRelationship__c
                WHERE vlocity_cmt__RelationshipType__c = 'ReliesOn' AND vlocity_cmt__RelatedProductId__r.ProductCode = :ACCESS_CODE
                AND vlocity_cmt__Product2Id__r.ProductCode LIKE 'BYTP_%']) {
            maxByProduct.put(r.vlocity_cmt__Product2Id__c, MAX_PER_SITE);
        }
        Map<String, Decimal> count = new Map<String, Decimal>();
        Map<String, QuoteLineItem> sample = new Map<String, QuoteLineItem>();
        for (QuoteLineItem l : lines) {
            if (!active(l) || l.vlocity_cmt__ParentItemId__c != null || !maxByProduct.containsKey(l.Product2Id)) continue;
            // lines staged in the ESM working cart have no location yet (it is assigned when they move to the quote): nothing to compare per site
            if (l.vlocity_cmt__QuoteMemberId__c == null) continue;
            String k = l.Product2Id + '|' + l.vlocity_cmt__QuoteMemberId__c;
            count.put(k, (count.containsKey(k) ? count.get(k) : 0) + (l.Quantity == null ? 1 : l.Quantity));
            sample.put(k, l);
        }
        for (String k : count.keySet()) {
            QuoteLineItem l = sample.get(k);
            Decimal mx = maxByProduct.get(l.Product2Id);
            if (count.get(k) > mx) {
                String site = l.vlocity_cmt__QuoteMemberId__r != null ? l.vlocity_cmt__QuoteMemberId__r.Name : 'this site';
                out.add(msg('BYTP-001', l.Product2.Name + ' can be ordered only ' + mx.intValue() + ' time(s) per site (' + site + '). Remove the duplicate.', l.Id));
            }
        }
        return out;
    }

    /** BYTP-002: a plan sold inside a "+ Smartphone" bundle must be on a 24 or 36 month commitment. */
    @TestVisible static List<Map<String, Object>> bundleTerms(List<QuoteLineItem> lines, Map<Id, QuoteLineItem> byId) {
        List<Map<String, Object>> out = new List<Map<String, Object>>();
        for (QuoteLineItem l : lines) {
            if (!active(l) || !l.Product2.ProductCode.startsWith('BYTP_MOB_PLAN_') || l.vlocity_cmt__ParentItemId__c == null) continue;
            QuoteLineItem rootLine = l.vlocity_cmt__RootItemId__c != null ? findRoot(l, byId) : null;
            if (rootLine == null || !rootLine.Product2.ProductCode.startsWith('BYTP_MOB_BNDL_')) continue;
            String term = termOf(l);
            if (term != null && !BUNDLE_TERMS.contains(term)) {
                out.add(msg('BYTP-002', l.Product2.Name + ' with a smartphone must be on a 24 or 36 month commitment (selected: ' + term + ').', l.Id));
            }
        }
        return out;
    }

    static QuoteLineItem findRoot(QuoteLineItem l, Map<Id, QuoteLineItem> byId) {
        for (QuoteLineItem c : byId.values()) {
            if (c.vlocity_cmt__ParentItemId__c == null && c.vlocity_cmt__RootItemId__c == l.vlocity_cmt__RootItemId__c) return c;
        }
        return null;
    }

    @TestVisible static String termOf(QuoteLineItem l) {
        if (String.isBlank(l.vlocity_cmt__AttributeSelectedValues__c)) return null;
        try {
            Map<String, Object> m = (Map<String, Object>) JSON.deserializeUntyped(l.vlocity_cmt__AttributeSelectedValues__c);
            Object v = m.get('VEPC_ATTR_CONTRACT_TERM');
            return v == null ? null : String.valueOf(v);
        } catch (Exception e) {
            return null;
        }
    }

    /** BYTP-003: no-commitment range limited to 9 lines per company (whole quote). */
    @TestVisible static List<Map<String, Object>> noCommitmentLimit(List<QuoteLineItem> lines) {
        List<Map<String, Object>> out = new List<Map<String, Object>>();
        Decimal total = 0; Id first;
        for (QuoteLineItem l : lines) {
            if (!active(l) || !l.Product2.ProductCode.startsWith('BYTP_MOB_SE_')) continue;
            total += (l.Quantity == null ? 1 : l.Quantity);
            if (first == null) first = l.Id;
        }
        if (total > MAX_NO_COMMITMENT_LINES) {
            out.add(msg('BYTP-003', 'Forfaits Pro sans engagement are limited to ' + MAX_NO_COMMITMENT_LINES + ' lines per company (quote has ' + total.intValue() + ').', first));
        }
        return out;
    }
}
