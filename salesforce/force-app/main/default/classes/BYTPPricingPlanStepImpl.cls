/**
 * Bouygues Telecom Pro – pricing step used ONLY by the "BYTP Volume Discount" step of the Default Pricing Plan.
 * Fills vlocity_cmt__EffectiveQuantity__c in memory on BYTP_ lines (Quantity x parent's effective quantity) so the
 * BYTP volume matrix can price profile-group lines (e.g. a bundle with 300 slots) on the real number of lines,
 * then delegates to the shared CustomPricingPlanStepImpl unchanged. Other pricing steps and demos are not affected.
 */
global with sharing class BYTPPricingPlanStepImpl implements vlocity_cmt.VlocityOpenInterface, Callable {

    static final String NSP = 'vlocity_cmt__';
    static final String EFF_FIELD = 'vlocity_cmt__EffectiveQuantity__c';

    global Boolean invokeMethod(String methodName, Map<String, Object> input, Map<String, Object> output, Map<String, Object> options) {
        Map<SObject, Decimal> original = new Map<SObject, Decimal>();
        if (methodName == 'GetMatrixPrice') {
            try {
                List<SObject> items = (List<SObject>) vlocity_cmt.PricingPlanService.getFromPricingContext('LineItemList');
                fillEffectiveQuantity(items);
                // the volume matrix is keyed on Quantity: let BYTP lines show their effective quantity during this step only
                for (SObject it : items == null ? new List<SObject>() : items) {
                    Decimal eff = (Decimal) it.get(EFF_FIELD);
                    Decimal qty = (Decimal) it.get('Quantity');
                    if (isBytp(it) && eff != null && qty != null && eff != qty) { original.put(it, qty); it.put('Quantity', eff); }
                }
            } catch (Exception e) {
                System.debug(LoggingLevel.ERROR, 'BYTP effective quantity not applied: ' + e.getMessage());
            }
        }
        try {
            return new CustomPricingPlanStepImpl().invokeMethod(methodName, input, output, options);
        } finally {
            for (SObject it : original.keySet()) it.put('Quantity', original.get(it));
        }
    }

    public Object call(String action, Map<String, Object> args) {
        return invokeMethod(action, (Map<String, Object>) args.get('input'), (Map<String, Object>) args.get('output'), (Map<String, Object>) args.get('options'));
    }

    /** Sets EffectiveQuantity = Quantity x parent's EffectiveQuantity on BYTP_ lines (in memory only). */
    @TestVisible static Integer fillEffectiveQuantity(List<SObject> items) {
        if (items == null || items.isEmpty()) return 0;
        Map<String, SObject> byRef = new Map<String, SObject>();
        for (SObject it : items) {
            String ref = (String) it.get(NSP + 'AssetReferenceId__c');
            if (ref != null) byRef.put(ref, it);
        }
        Map<String, Decimal> memo = new Map<String, Decimal>();
        // partial repricing (e.g. one line updated): parents may be missing from the list -> use the stored effective quantity
        Set<Id> orphanIds = new Set<Id>();
        for (SObject it : items) {
            String parentRef = (String) it.get(NSP + 'ParentItemId__c');
            if (parentRef != null && !byRef.containsKey(parentRef) && it.Id != null && isBytp(it)) orphanIds.add(it.Id);
        }
        Map<Id, Decimal> stored = new Map<Id, Decimal>();
        if (!orphanIds.isEmpty()) {
            for (QuoteLineItem q : [SELECT Id, vlocity_cmt__EffectiveQuantity__c FROM QuoteLineItem WHERE Id IN :orphanIds]) stored.put(q.Id, q.vlocity_cmt__EffectiveQuantity__c);
        }
        Integer n = 0;
        for (SObject it : items) {
            if (!isBytp(it)) continue;
            Decimal eff = (it.Id != null && stored.get(it.Id) != null) ? stored.get(it.Id) : effective(it, byRef, memo, 0);
            if (eff != null) { it.put(EFF_FIELD, eff); n++; }
        }
        return n;
    }

    static Decimal effective(SObject it, Map<String, SObject> byRef, Map<String, Decimal> memo, Integer depth) {
        String ref = (String) it.get(NSP + 'AssetReferenceId__c');
        if (ref != null && memo.containsKey(ref)) return memo.get(ref);
        Decimal qty = (Decimal) it.get('Quantity');
        if (qty == null) qty = 1;
        String parentRef = (String) it.get(NSP + 'ParentItemId__c');
        Decimal eff = qty;
        if (parentRef != null && depth < 10 && byRef.containsKey(parentRef)) {
            eff = qty * effective(byRef.get(parentRef), byRef, memo, depth + 1);
        }
        if (ref != null) memo.put(ref, eff);
        return eff;
    }

    static Boolean isBytp(SObject it) {
        try {
            SObject pbe = it.getSObject('PricebookEntry');
            SObject p = pbe == null ? null : pbe.getSObject('Product2');
            String code = p == null ? null : (String) p.get('ProductCode');
            return code != null && code.startsWith('BYTP_');
        } catch (Exception e) {
            return false;
        }
    }
}
