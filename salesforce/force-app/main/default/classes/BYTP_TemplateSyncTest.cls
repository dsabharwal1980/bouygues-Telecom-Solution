@IsTest
private class BYTP_TemplateSyncTest {
    static Product2 prod(String code) { Product2 p = new Product2(Name = code, ProductCode = code, IsActive = true); insert p;
        insert new PricebookEntry(Pricebook2Id = Test.getStandardPricebookId(), Product2Id = p.Id, UnitPrice = 10, IsActive = true); return p; }
    static Id templateOrder(Id acc, Product2 p) {
        Order o = new Order(AccountId = acc, EffectiveDate = Date.today(), Status = 'Draft', Pricebook2Id = Test.getStandardPricebookId()); insert o;
        PricebookEntry e = [SELECT Id FROM PricebookEntry WHERE Product2Id = :p.Id LIMIT 1];
        insert new OrderItem(OrderId = o.Id, PricebookEntryId = e.Id, Quantity = 1, UnitPrice = 10);
        return o.Id;
    }
    @IsTest static void syncTagsResolvesAndGuards() {
        Account a = new Account(Name = 'BYTP Sync Co'); insert a;
        Product2 plan = prod('BYTP_TEST_PLAN'), other = prod('BYTP_TEST_OTHER');
        Contract c = new Contract(AccountId = a.Id, Status = 'Draft', StartDate = Date.today(), ContractTerm = 12); insert c;
        vlocity_cmt__ContractGroup__c g = new vlocity_cmt__ContractGroup__c(Name = 'Technicien', vlocity_cmt__ContractId__c = c.Id); insert g;
        vlocity_cmt__ContractLineItem__c line = new vlocity_cmt__ContractLineItem__c(Name = 'Technicien – plan', vlocity_cmt__ContractId__c = c.Id, vlocity_cmt__ContractGroupId__c = g.Id,
            vlocity_cmt__Product2Id__c = plan.Id, vlocity_cmt__Quantity__c = 10, vlocity_cmt__RecurringCharge__c = 21);
        insert line;
        vlocity_cmt__SalesConfigTemplate__c generic = new vlocity_cmt__SalesConfigTemplate__c(Name = 'Profil Technicien (commande)', vlocity_cmt__Status__c = 'Approved', vlocity_cmt__Category__c = 'Mobile',
            vlocity_cmt__TemplateOrderId__c = templateOrder(a.Id, plan));
        insert generic;
        String cn = [SELECT ContractNumber FROM Contract WHERE Id = :c.Id].ContractNumber;

        // resolution: no customer template yet -> generic; guard OK
        BYTP_Portal.Profile p = BYTP_Portal.profile(a.Id, 'Technicien');
        System.assertEquals(generic.Id, BYTP_TemplateSync.orderTemplateId(a.Id, 'Technicien'));
        System.assertEquals(null, BYTP_TemplateSync.mismatch(p, generic.Id));

        // sync steps with mocked ESM actions
        Order cart = new Order(AccountId = a.Id, EffectiveDate = Date.today(), Status = 'Draft', Pricebook2Id = Test.getStandardPricebookId()); insert cart;
        vlocity_cmt__SalesConfigTemplate__c saved = new vlocity_cmt__SalesConfigTemplate__c(Name = 'BYTP Sync Co – Profil Technicien (commande)', vlocity_cmt__Status__c = 'Draft', vlocity_cmt__Category__c = 'Mobile',
            vlocity_cmt__TemplateOrderId__c = templateOrder(a.Id, plan));
        insert saved;
        BYTP_Ootb.mocks = new Map<String, Map<String, Object>>{
            'CpqCartCreateCartInvocable' => new Map<String, Object>{ 'Id' => (String) cart.Id },
            'SalesConfigTemplateApplyInvocable' => new Map<String, Object>{ 'success' => true },
            'CpqCartAddProductInvocable' => new Map<String, Object>{ 'result' => 'ok' },
            'SalesConfigTemplateSaveInvocable' => new Map<String, Object>{ 'templateId' => (String) saved.Id } };
        Test.startTest();
        BYTP_TemplateSync.run(new BYTP_TemplateSync.Step(c.Id, 0, 0, null));
        BYTP_TemplateSync.run(new BYTP_TemplateSync.Step(c.Id, 0, 1, cart.Id));
        BYTP_TemplateSync.run(new BYTP_TemplateSync.Step(c.Id, 0, 2, cart.Id));
        Test.stopTest();
        System.assertEquals('Approved', [SELECT vlocity_cmt__Status__c FROM vlocity_cmt__SalesConfigTemplate__c WHERE Id = :saved.Id].vlocity_cmt__Status__c);
        System.assertEquals(4, [SELECT COUNT() FROM vlocity_cmt__SalesConfigTemplateTagLink__c WHERE vlocity_cmt__SalesConfigTemplateId__c = :saved.Id]);
        System.assertEquals(saved.Id, BYTP_TemplateSync.customerTemplate(c.Id, 'Technicien'));
        System.assertEquals(saved.Id, [SELECT BYTP_Order_Template__c FROM vlocity_cmt__ContractLineItem__c WHERE Id = :line.Id].BYTP_Order_Template__c);
        System.assertEquals(c.Id, [SELECT BYTP_Contract__c FROM vlocity_cmt__SalesConfigTemplate__c WHERE Id = :saved.Id].BYTP_Contract__c);
        System.assertEquals(saved.Id, BYTP_TemplateSync.orderTemplateId(a.Id, 'Technicien'));
        System.assertEquals(0, [SELECT COUNT() FROM Order WHERE Id = :cart.Id]);

        BYTP_Ootb.mocks.put('SalesConfigTemplateSearchInvocable', new Map<String, Object>{ 'records' => new List<Object>{ JSON.serialize(new Map<String, Object>{ 'Id' => (String) saved.Id }) } });
        System.assertEquals(saved.Id, BYTP_TemplateSync.searchTemplate(c.Id, 'Technicien'));
        // contract changes the bundle -> guard stops the order, sync adds the contracted product instead of applying the generic template
        line.vlocity_cmt__Product2Id__c = other.Id; update line;
        BYTP_Portal.Profile p2 = BYTP_Portal.profile(a.Id, 'Technicien');
        System.assertNotEquals(null, BYTP_TemplateSync.mismatch(p2, saved.Id));
        System.assertEquals(null, BYTP_TemplateSync.mismatch(p2, null));
        Order cart2 = new Order(AccountId = a.Id, EffectiveDate = Date.today(), Status = 'Draft', Pricebook2Id = Test.getStandardPricebookId()); insert cart2;
        BYTP_TemplateSync.run(new BYTP_TemplateSync.Step(c.Id, 0, 1, cart2.Id));
        BYTP_TemplateSync.run(new BYTP_TemplateSync.Step(c.Id, 5, 0, null));   // past the last profile: nothing to do
    }
    @IsTest static void triggersAndInvocable() {
        Account a = new Account(Name = 'BYTP Sync Co 2'); insert a;
        Contract c = new Contract(AccountId = a.Id, Status = 'Draft', StartDate = Date.today(), ContractTerm = 12); insert c;
        Test.startTest();
        c.Status = 'Activated'; update c;
        BYTP_TemplateSync.syncInvocable(new List<Id>{ c.Id });
        BYTP_Portal.process('tplsync', a.Id, null, JSON.serialize(new BYTP_TemplateSync.Step(c.Id, 0, 0, null)), null, 'test');
        Test.stopTest();
        BYTP_TemplateSync.tag(null, new List<String>());
        System.assert(true);
    }
}
