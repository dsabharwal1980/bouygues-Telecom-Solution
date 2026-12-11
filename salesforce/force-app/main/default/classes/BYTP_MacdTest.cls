@IsTest
private class BYTP_MacdTest {
    @IsTest static void approvedSuspendBecomesChangeOrder() {
        Account a = new Account(Name = 'BYTP Macd Test'); insert a;
        Id pb = Test.getStandardPricebookId();
        Product2 p = new Product2(Name = 'Plan', ProductCode = 'BYTP_TEST', IsActive = true); insert p;
        PricebookEntry pbe = new PricebookEntry(Pricebook2Id = pb, Product2Id = p.Id, UnitPrice = 1, IsActive = true); insert pbe;
        Asset line = new Asset(Name = 'Line', AccountId = a.Id, Product2Id = p.Id); insert line;
        Opportunity o = new Opportunity(Name = 'O', AccountId = a.Id, StageName = 'Prospecting', CloseDate = Date.today(), Pricebook2Id = pb); insert o;
        Quote q = new Quote(Name = 'Q', OpportunityId = o.Id, Pricebook2Id = pb); insert q;
        Order mo = new Order(AccountId = a.Id, EffectiveDate = Date.today(), Status = 'Draft', Pricebook2Id = pb); insert mo;
        BYTP_Ootb.mocks = new Map<String, Map<String, Object>>{
            'B2BCmexCreateQuoteInvocable' => new Map<String, Object>{ 'quoteId' => (String) q.Id },
            'B2BCmexAssetToQuoteInBatchInvocable' => new Map<String, Object>{ 'batchJobId' => 'x' } };
        BYTP_Portal.mocks.put('ESM_CreateSalesOrder', new Map<String, Object>{ 'MasterOrderId' => (String) mo.Id });

        Case c = new Case(AccountId = a.Id, Subject = 'MACD – Suspend – Lea Martin', Status = 'New',
            Description = 'Lines (1):\n- Lea Martin\n' + BYTP_Macd.ASSET_TAG + line.Id);
        insert c;
        System.assert(BYTP_Macd.executable(c));
        System.assertEquals('Suspend', BYTP_Macd.changeType(c));
        Test.startTest();
        c.Status = 'Closed'; update c;   // approval -> step 1 (quote from assets)
        insert new QuoteLineItem(QuoteId = q.Id, PricebookEntryId = pbe.Id, Product2Id = p.Id, Quantity = 1, UnitPrice = 1, vlocity_cmt__AssetId__c = line.Id);
        new BYTP_Macd.Step2(c.Id, q.Id, 0).execute(null);
        Test.stopTest();
        System.assertEquals('Suspend', [SELECT vlocity_cmt__Action__c FROM QuoteLineItem WHERE QuoteId = :q.Id LIMIT 1].vlocity_cmt__Action__c);
        Case after = [SELECT Subject, Description FROM Case WHERE Id = :c.Id];
        System.assert(after.Description.contains(BYTP_Macd.APPLIED_TAG), after.Description);
        System.assert(!BYTP_Macd.executable(after));
        // unsupported types and empty quotes are left to the back office
        Case c2 = new Case(AccountId = a.Id, Subject = 'MACD – Port out – X', Description = BYTP_Macd.ASSET_TAG + line.Id); insert c2;
        System.assert(!BYTP_Macd.executable(c2));
        Quote q2 = new Quote(Name = 'Q2', OpportunityId = o.Id, Pricebook2Id = pb); insert q2;
        new BYTP_Macd.Step2(c.Id, q2.Id, 5).execute(null);
        System.assertEquals(2, [SELECT COUNT() FROM CaseComment WHERE ParentId = :c.Id]);
    }

    @IsTest static void swapAndProfileChangeRules() {
        Account a = new Account(Name = 'BYTP Macd Test 2'); insert a;
        Product2 p = new Product2(Name = 'Phone', ProductCode = 'BYTP_HS_TEST', IsActive = true); insert p;
        Asset line = new Asset(Name = 'Line', AccountId = a.Id, Product2Id = p.Id); insert line;
        Case swap = new Case(AccountId = a.Id, Subject = 'MACD – Replace device – X', Description = BYTP_Macd.ASSET_TAG + line.Id); insert swap;
        System.assert(BYTP_Macd.executable(swap));
        Case noTarget = new Case(AccountId = a.Id, Subject = 'MACD – Change profile – X', Description = BYTP_Macd.ASSET_TAG + line.Id); insert noTarget;
        System.assert(!BYTP_Macd.executable(noTarget));
        Case chg = new Case(AccountId = a.Id, Subject = 'MACD – Change profile – X', Description = 'Change requested: Change profile to profile Technicien\n' + BYTP_Macd.ASSET_TAG + line.Id); insert chg;
        System.assertEquals('Technicien', BYTP_Macd.newProfile(chg));
        System.assert(BYTP_Macd.executable(chg));
        Test.startTest();
        chg.Status = 'Closed'; update chg;   // no contract for this account -> order refused -> old line kept, comment logged
        Test.stopTest();
        System.assertEquals(1, [SELECT COUNT() FROM CaseComment WHERE ParentId = :chg.Id]);
    }
    @IsTest static void applyDirectWhenChangeOrderHasNoLines() {
        Account a = new Account(Name = 'Direct Apply SA'); insert a;
        Asset root = new Asset(Name = 'Line', AccountId = a.Id, vlocity_cmt__AssetReferenceId__c = 'ref-direct-1', Status = 'Installed', vlocity_cmt__ProvisioningStatus__c = 'Active');
        insert root;
        insert new Asset(Name = 'Phone', AccountId = a.Id, vlocity_cmt__RootItemId__c = 'ref-direct-1', Status = 'Installed', vlocity_cmt__ProvisioningStatus__c = 'Active');
        Set<Id> ids = new Set<Id>{ root.Id };
        System.assert(BYTP_Macd.applyDirect(ids, 'Suspend').contains('suspended'));
        System.assertEquals(2, [SELECT COUNT() FROM Asset WHERE AccountId = :a.Id AND vlocity_cmt__ProvisioningStatus__c = 'Suspended']);
        BYTP_Macd.applyDirect(ids, 'Resume');
        System.assertEquals(2, [SELECT COUNT() FROM Asset WHERE AccountId = :a.Id AND vlocity_cmt__ProvisioningStatus__c = 'Active']);
        BYTP_Macd.applyDirect(ids, 'Disconnect');
        System.assertEquals(2, [SELECT COUNT() FROM Asset WHERE AccountId = :a.Id AND Status = 'Obsolete']);
        System.assert(BYTP_Macd.applyDirect(ids, 'Change').contains('logistics'));
    }
}
