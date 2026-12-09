@IsTest
private class BYTPPricingPlanStepImplTest {

    static QuoteLineItem line(String code, Decimal qty, String ref, String parentRef) {
        Map<String, Object> m = new Map<String, Object>{
            'attributes' => new Map<String, Object>{ 'type' => 'QuoteLineItem' },
            'Quantity' => qty, 'vlocity_cmt__AssetReferenceId__c' => ref, 'vlocity_cmt__ParentItemId__c' => parentRef,
            'PricebookEntry' => new Map<String, Object>{ 'attributes' => new Map<String, Object>{ 'type' => 'PricebookEntry' },
                'Product2' => new Map<String, Object>{ 'attributes' => new Map<String, Object>{ 'type' => 'Product2' }, 'ProductCode' => code } } };
        return (QuoteLineItem) JSON.deserialize(JSON.serialize(m), QuoteLineItem.class);
    }

    @IsTest static void groupBundleGivesPlanTheGroupQuantity() {
        QuoteLineItem bundle = line('BYTP_MOB_BNDL_50GO', 300, 'B', null);
        QuoteLineItem plan = line('BYTP_MOB_PLAN_50GO', 1, 'P', 'B');
        QuoteLineItem sim = line('VPL_OFFERING_SIM_CARD', 1, 'S', 'P');
        Integer n = BYTPPricingPlanStepImpl.fillEffectiveQuantity(new List<SObject>{ bundle, plan, sim });
        System.assertEquals(2, n, 'only BYTP lines are filled');
        System.assertEquals(300, plan.vlocity_cmt__EffectiveQuantity__c);
        System.assertEquals(300, bundle.vlocity_cmt__EffectiveQuantity__c);
        System.assertEquals(null, sim.vlocity_cmt__EffectiveQuantity__c);
    }

    @IsTest static void plainLineKeepsItsQuantityAndEmptyListIsSafe() {
        QuoteLineItem plan = line('BYTP_MOB_PLAN_100GO', 3, 'X', null);
        BYTPPricingPlanStepImpl.fillEffectiveQuantity(new List<SObject>{ plan });
        System.assertEquals(3, plan.vlocity_cmt__EffectiveQuantity__c);
        System.assertEquals(0, BYTPPricingPlanStepImpl.fillEffectiveQuantity(null));
        QuoteLineItem noProduct = (QuoteLineItem) JSON.deserialize('{"attributes":{"type":"QuoteLineItem"},"Quantity":2}', QuoteLineItem.class);
        System.assertEquals(0, BYTPPricingPlanStepImpl.fillEffectiveQuantity(new List<SObject>{ noProduct }));
    }

    @IsTest static void orphanChildWithoutIdFallsBackToOwnQuantity() {
        QuoteLineItem plan = line('BYTP_MOB_PLAN_50GO', 1, 'P', 'MISSING');
        BYTPPricingPlanStepImpl.fillEffectiveQuantity(new List<SObject>{ plan });
        System.assertEquals(1, plan.vlocity_cmt__EffectiveQuantity__c);
    }

    @IsTest static void stepRunsWithoutPricingContext() {
        Map<String, Object> out = new Map<String, Object>();
        BYTPPricingPlanStepImpl s = new BYTPPricingPlanStepImpl();
        System.assertEquals(true, s.invokeMethod('GetMatrixPrice', new Map<String, Object>(), out, new Map<String, Object>()));
        System.assertEquals(true, s.call('Other', new Map<String, Object>{ 'input' => new Map<String, Object>(), 'output' => out, 'options' => new Map<String, Object>() }));
    }
}
