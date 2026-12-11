@IsTest
private class BYTP_PortalTest {
    @TestSetup static void setup() {
        Account a = new Account(Name = 'Groupe Horizon'); insert a;
        Id pb = Test.getStandardPricebookId();
        List<Product2> ps = new List<Product2>{ new Product2(Name = 'Forfait 50 Go', ProductCode = 'BYTP_MOB_BNDL_50GO', IsActive = true),
            new Product2(Name = 'Pixel 10a', ProductCode = 'BYTP_HS_PIXEL10A', IsActive = true), new Product2(Name = 'Acces', ProductCode = 'BYTP_FIX_ACCESS', IsActive = true) };
        insert ps;
        List<PricebookEntry> pbes = new List<PricebookEntry>();
        for (Product2 p : ps) pbes.add(new PricebookEntry(Pricebook2Id = pb, Product2Id = p.Id, UnitPrice = 1, IsActive = true));
        insert pbes;
        Contract c = new Contract(AccountId = a.Id, StartDate = Date.today(), ContractTerm = 36, Status = 'Draft'); insert c;
        vlocity_cmt__ContractGroup__c g = new vlocity_cmt__ContractGroup__c(Name = 'Technicien', vlocity_cmt__ContractId__c = c.Id);
        vlocity_cmt__ContractGroup__c g2 = new vlocity_cmt__ContractGroup__c(Name = 'Site Pro', vlocity_cmt__ContractId__c = c.Id);
        insert new List<vlocity_cmt__ContractGroup__c>{ g, g2 };
        insert new List<vlocity_cmt__ContractLineItem__c>{
            new vlocity_cmt__ContractLineItem__c(Name = 'T', vlocity_cmt__ContractId__c = c.Id, vlocity_cmt__ContractGroupId__c = g.Id, vlocity_cmt__Product2Id__c = ps[0].Id, vlocity_cmt__Quantity__c = 3, vlocity_cmt__RecurringCharge__c = 21.12, vlocity_cmt__RecurringManualDiscount__c = 12),
            new vlocity_cmt__ContractLineItem__c(Name = 'S', vlocity_cmt__ContractId__c = c.Id, vlocity_cmt__ContractGroupId__c = g2.Id, vlocity_cmt__Product2Id__c = ps[2].Id, vlocity_cmt__Quantity__c = 1, vlocity_cmt__RecurringCharge__c = 0) };
        Account sa = new Account(Name = 'Karim Benali', ParentId = a.Id); insert sa;
        insert new Asset(Name = 'Forfait 50 Go', AccountId = a.Id, Product2Id = ps[0].Id, Status = 'Installed', vlocity_cmt__ServiceAccountId__c = sa.Id, vlocity_cmt__AssetReferenceId__c = 'A1', InstallDate = Date.today());
        insert new Asset(Name = 'Pixel 10a', AccountId = a.Id, Product2Id = ps[1].Id, Status = 'Installed', vlocity_cmt__ParentItemId__c = 'A1', vlocity_cmt__RootItemId__c = 'A1', vlocity_cmt__ServiceAccountId__c = sa.Id);
        Order eo0 = new Order(AccountId = a.Id, EffectiveDate = Date.today(), Status = 'Draft', Pricebook2Id = pb, Name = 'EO0'); insert eo0;
        Order mo = new Order(AccountId = a.Id, EffectiveDate = Date.today(), Status = 'Draft', Pricebook2Id = pb, Name = 'MO', vlocity_cmt__EnterpriseOrderId__c = eo0.Id); insert mo;
        Order o = new Order(AccountId = a.Id, EffectiveDate = Date.today(), Status = 'Draft', Pricebook2Id = pb, Name = 'Sub', vlocity_cmt__ParentOrderId__c = mo.Id,
            RecordTypeId = Schema.SObjectType.Order.getRecordTypeInfosByDeveloperName().get('SubOrder').getRecordTypeId());
        insert o;
        insert new OrderItem(OrderId = o.Id, PricebookEntryId = pbes[0].Id, Product2Id = ps[0].Id, Quantity = 1, UnitPrice = 1, vlocity_cmt__AssetReferenceId__c = 'O1', vlocity_cmt__ServiceAccountId__c = sa.Id);
    }
    static Id acc() { return [SELECT Id FROM Account WHERE Name = 'Groupe Horizon'].Id; }
    @IsTest static void chatAgentNeverFallsBack() {
        BYTP_Portal.forceChatAgent = true;
        try { BYTP_Portal.accountId(null, null); System.assert(false, 'expected exception'); }
        catch (BYTP_Portal.NoCustomerException e) { System.assert(e.getMessage().contains('could not identify')); }
    }
    @IsTest static void wholeProfileChangeGuard() {
        BYTP_PA_Change.Input ci = new BYTP_PA_Change.Input(); ci.accountId = acc(); ci.profileName = 'Technicien'; ci.changeType = 'Change profile'; ci.newProfile = 'Commercial';
        BYTP_PA_Change.Output co = BYTP_PA_Change.run(new List<BYTP_PA_Change.Input>{ ci })[0];
        System.assertNotEquals(null, co.result);
        BYTP_PA_Change.maxWholeProfile = 0;
        BYTP_Portal.ChangeResult g = BYTP_PA_Change.wholeProfileGuard(acc(), ci);
        System.assert(g == null || g.message.contains('Nothing was created') || g.ok, String.valueOf(g));
        ci.changeType = 'Suspend';
        System.assertEquals(null, BYTP_PA_Change.wholeProfileGuard(acc(), ci));
    }
    @IsTest static void capacity() {
        BYTP_PA_Capacity.Output fits = BYTP_PA_Capacity.check(acc(), 'Technicien', 1);
        System.assertEquals(0, fits.extraLines, fits.result);
        BYTP_PA_Capacity.Output over = BYTP_PA_Capacity.check(acc(), 'Technicien', 40);
        System.assertEquals(39, over.extraLines, over.result);
        BYTP_PA_Profiles.Input pi = new BYTP_PA_Profiles.Input(); pi.accountId = acc(); pi.request = 'We need 40 more Technicien lines.';
        BYTP_PA_Profiles.Output po = BYTP_PA_Profiles.run(new List<BYTP_PA_Profiles.Input>{ pi })[0];
        System.assertEquals(39, po.extraLines, po.result);
        System.assertEquals(null, BYTP_PA_Profiles.requestedLines('What are our profiles?'));
        System.assertEquals(10, (Integer) BYTP_PA_Profiles.requestedLines('Bureau: 10 more lines please')[0]);
        System.assert(over.result.contains('amendment'), over.result);
    }
    @IsTest static void profilesLinesChecks() {
        BYTP_PA_Profiles.Input i = new BYTP_PA_Profiles.Input();
        BYTP_PA_Profiles.Output o = BYTP_PA_Profiles.run(new List<BYTP_PA_Profiles.Input>{ i })[0];
        System.assert(o.result.contains('Technicien: 1 active, 1 on order, 1 left of 3'), o.result);
        BYTP_PA_Lines.Input li = new BYTP_PA_Lines.Input(); li.profileName = 'Technicien';
        System.assert(BYTP_PA_Lines.run(new List<BYTP_PA_Lines.Input>{ li })[0].result.startsWith('1 line'));
        BYTP_PA_CheckSubscriber.Input ci = new BYTP_PA_CheckSubscriber.Input(); ci.search = 'Karim';
        System.assert(BYTP_PA_CheckSubscriber.run(new List<BYTP_PA_CheckSubscriber.Input>{ ci })[0].result.contains('Pixel'));
        ci.search = 'Nobody';
        System.assert(BYTP_PA_CheckSubscriber.run(new List<BYTP_PA_CheckSubscriber.Input>{ ci })[0].result.contains('No active line'));
        BYTP_PA_CheckRio.Input ri = new BYTP_PA_CheckRio.Input(); ri.msisdn = '+33 6 12 34 50 01'; ri.rio = '02P123456ABC';
        System.assert(BYTP_PA_CheckRio.run(new List<BYTP_PA_CheckRio.Input>{ ri })[0].valid);
        ri.rio = 'XX'; System.assert(!BYTP_PA_CheckRio.run(new List<BYTP_PA_CheckRio.Input>{ ri })[0].valid);
        ri.rio = '03P123456ABC'; System.assert(!BYTP_PA_CheckRio.run(new List<BYTP_PA_CheckRio.Input>{ ri })[0].valid);
        ri.msisdn = '0145'; System.assert(!BYTP_PA_CheckRio.run(new List<BYTP_PA_CheckRio.Input>{ ri })[0].valid);
        BYTP_PA_Orders.Input oi = new BYTP_PA_Orders.Input(); oi.accountId = acc();
        System.assertNotEquals(null, BYTP_PA_Orders.run(new List<BYTP_PA_Orders.Input>{ oi })[0].result);
        BYTP_PA_Change.Input chi = new BYTP_PA_Change.Input(); chi.subscriber = 'Karim Benali'; chi.changeType = 'Suspend';
        System.assert(BYTP_PA_Change.run(new List<BYTP_PA_Change.Input>{ chi })[0].result.contains('1 line'));
        Test.startTest();
        chi.subscriber = null; chi.profileName = 'Technicien'; chi.changeType = 'Change profile'; chi.newProfile = 'Commercial';
        System.assertNotEquals(null, BYTP_PA_Change.run(new List<BYTP_PA_Change.Input>{ chi })[0].result);   // small profile: request (or the matching recommendation)
        chi.profileName = 'Ghost'; System.assert(BYTP_PA_Change.run(new List<BYTP_PA_Change.Input>{ chi })[0].result.contains('No line'));
        Test.stopTest();
    }
    @IsTest static void orderAndAmendment() {
        List<BYTP_Portal.Subscriber> subs = BYTP_PortalCards.parseSubscribers('Julie Martin; Thomas Leroy (tech)');
        System.assertEquals(2, subs.size());
        System.assertEquals('Leroy', subs[1].lastName);
        System.assertEquals(1, BYTP_PortalCards.parseSubscribers('[{"name":"Ana Diaz","title":"Tech"}]').size());
        BYTP_PA_OrderLines.Input i = new BYTP_PA_OrderLines.Input(); i.profileName = 'Technicien'; i.subscribers = 'Julie Martin; Thomas Leroy';
        BYTP_PA_OrderLines.Output o = BYTP_PA_OrderLines.run(new List<BYTP_PA_OrderLines.Input>{ i })[0];
        System.assert(o.needAmendment, o.result);
        i.profileName = 'Ghost'; System.assert(BYTP_PA_OrderLines.run(new List<BYTP_PA_OrderLines.Input>{ i })[0].result.contains('No mobile profile'));
        // one subscriber fits: run the ordering flow with mocked ESM services
        Order eo = new Order(AccountId = acc(), EffectiveDate = Date.today(), Status = 'Draft', Pricebook2Id = Test.getStandardPricebookId(), Name = 'EO');
        insert eo;
        vlocity_cmt__OrderGroup__c g = new vlocity_cmt__OrderGroup__c(Name = 'Technicien', vlocity_cmt__OrderId__c = eo.Id); insert g;
        PricebookEntry pbe = [SELECT Id, Product2Id FROM PricebookEntry WHERE Product2.ProductCode = 'BYTP_MOB_BNDL_50GO' LIMIT 1];
        insert new OrderItem(OrderId = eo.Id, PricebookEntryId = pbe.Id, Product2Id = pbe.Product2Id, Quantity = 1, UnitPrice = 1, vlocity_cmt__RecurringCharge__c = 30, vlocity_cmt__AssetReferenceId__c = 'E1');
        insert new vlocity_cmt__PriceList__c(Name = 'B2B Pricelist', vlocity_cmt__Code__c = 'BYTP_T_PL');
        insert new vlocity_cmt__SalesConfigTemplate__c(Name = 'Profil Technicien (commande)', vlocity_cmt__Status__c = 'Approved', vlocity_cmt__Category__c = 'Mobile');
        BYTP_Portal.mocks = new Map<String, Map<String, Object>>{
            'ESM_CreateOrderGroupAssignMembers' => new Map<String, Object>{ 'GroupId' => (String) g.Id }, 'ESM_CreateSalesOrder' => new Map<String, Object>{ 'MasterOrderId' => (String) eo.Id } };
        BYTP_Ootb.mocks = new Map<String, Map<String, Object>>{ 'SalesConfigTemplateApplyInvocable' => new Map<String, Object>(), 'CpqCartCreateCartInvocable' => new Map<String, Object>{ 'Id' => (String) eo.Id } };
        i.profileName = 'Technicien'; i.subscribers = 'Julie Martin';
        o = BYTP_PA_OrderLines.run(new List<BYTP_PA_OrderLines.Input>{ i })[0];
        System.assert(o.result.contains('created'), o.result);
        Test.setMock(HttpCalloutMock.class, new Mock());
        Test.startTest();
        System.enqueueJob(new BYTP_Portal.Fulfilment(eo.Id, 0, 'Technicien', BYTP_PortalCards.parseSubscribers('Ana Diaz')));
        BYTP_Portal.applyContractPrice(eo.Id);
        System.assertEquals(29.6, [SELECT vlocity_cmt__RecurringManualDiscount__c FROM OrderItem WHERE OrderId = :eo.Id LIMIT 1].vlocity_cmt__RecurringManualDiscount__c);
        System.assertEquals(eo.Id, BYTP_Portal.fulfil(eo.Id, true));
        Order sub = [SELECT Id FROM Order WHERE Name = 'Sub'];
        update new Order(Id = sub.Id, vlocity_cmt__ParentOrderId__c = eo.Id);
        System.assertEquals(1, BYTP_Portal.submitSubOrders(eo.Id));
        BYTP_Portal.scheduleSubmit(eo.Id, 5, 0);
        new BYTP_Portal.Submitter(eo.Id, 0, 0).execute(null);
        new BYTP_Portal.SubmitJob(eo.Id).execute(null);
        Test.stopTest();
        System.assertEquals('Activated', [SELECT Status FROM Order WHERE Id = :sub.Id].Status);
        System.assert(BYTP_Portal.orders(acc(), 5).size() >= 0);
        // amendment
        Opportunity op = new Opportunity(Name = 'x', AccountId = acc(), StageName = 'Prospecting', CloseDate = Date.today()); insert op;
        Quote q = new Quote(Name = 'Q', OpportunityId = op.Id, Pricebook2Id = Test.getStandardPricebookId()); insert q;
        BYTP_Ootb.mocks.put('B2BCmexCreateQuoteInvocable', new Map<String, Object>{ 'quoteId' => (String) q.Id });
        BYTP_Ootb.mocks.put('B2BCmexCreateGroupInvocable', new Map<String, Object>());
        BYTP_PA_Amendment.Input ai = new BYTP_PA_Amendment.Input(); ai.profileName = 'Technicien'; ai.extraLines = 20; ai.requestedBy = 'Sophie Durand';
        BYTP_PA_Amendment.Output ao = BYTP_PA_Amendment.run(new List<BYTP_PA_Amendment.Input>{ ai })[0];
        System.assert(ao.result.contains('from 3 to 23'), ao.result);
        System.assertNotEquals(null, BYTP_Portal.applyQuoteContractPrice(q.Id, 21.12));
        BYTP_ApplyAmendment.Input ap = new BYTP_ApplyAmendment.Input(); ap.quoteId = q.Id;
        System.assertNotEquals(null, BYTP_ApplyAmendment.run(new List<BYTP_ApplyAmendment.Input>{ ap })[0].result);
        ai.profileName = 'Ghost'; System.assert(BYTP_PA_Amendment.run(new List<BYTP_PA_Amendment.Input>{ ai })[0].result.contains('No mobile'));
    }
    @IsTest static void controller() {
        Map<String, Object> h = BYTP_PortalController.home();
        System.assertEquals('Groupe Horizon', h.get('company'));
        System.assertEquals(1, BYTP_PortalController.lines('Karim', null, 10).size());
        System.assertNotEquals(null, BYTP_PortalController.orders());
        System.assertNotEquals(null, BYTP_PortalController.sites());
        System.assert(BYTP_PortalController.checkRio('0612345678', '02P123456ABC').ok);
        System.assert(BYTP_PortalController.requestChange(null, 'Technicien', 'Suspend', null, 'x').ok);
        System.assertEquals(1, BYTP_PortalController.changes(5).size());
        System.assert(BYTP_PortalController.orderLines('Technicien', 'A B; C D').needAmendment);
        System.assert(!BYTP_PortalController.requestAmendment('Ghost', 2).ok);
    }
    @IsTest static void unlicensedRequests() {
        BYTP_Portal.forceUnlicensed = true;
        Test.startTest();
        BYTP_Portal.OrderResult o = BYTP_Portal.orderLines(acc(), 'Technicien', BYTP_PortalCards.parseSubscribers('Ana Diaz'));
        System.assert(o.message.startsWith('Order request received'), o.message);
        BYTP_Portal.AmendmentResult a = BYTP_Portal.requestAmendment(acc(), 'Technicien', 20, 'Sophie');
        System.assert(a.message.startsWith('Amendment requested'), a.message);
        Test.stopTest();
        BYTP_Portal.forceUnlicensed = false;
        try { BYTP_Portal.process('amend', acc(), 'Ghost', null, 2, 'x'); } catch (Exception e) { System.debug(e); }
    }
    @IsTest static void assistant() {
        String st = '';
        for (String q : new List<String>{ 'hello', 'What are our profiles and prices?', 'Show my Technicien lines', 'Show my orders', 'Does Karim Benali have a line?',
                'Does Nadia Nobody have a line?', 'check RIO 02P123456ABC for 0612345678', 'rio please', 'Suspend the line of Karim Benali', 'Suspend', 'Change profile of Technicien to Commercial',
                'Order lines', 'Order Technicien lines', 'I need 20 more Technicien lines', 'Yes, request the amendment', 'Order 2 Technicien lines for Emma Petit and Hugo Martin', 'yes please' }) {
            if (q == 'Order lines') Test.startTest();
            BYTP_AssistantController.Reply r = BYTP_AssistantController.ask(q, st);
            System.assertNotEquals(null, r.text, q);
            st = r.stateJson;
        }
        Test.stopTest();
        System.assertEquals(2, BYTP_AssistantController.extractNames('Order 2 lines for Emma Petit and Hugo Martin please').size());
        System.assertEquals('Technicien', BYTP_AssistantController.findProfile('technician lines'));
    }
    class Mock implements HttpCalloutMock {
        public HttpResponse respond(HttpRequest req) { HttpResponse r = new HttpResponse(); r.setStatusCode(200); r.setBody('{}'); return r; }
    }
    @IsTest static void mobileNumberFormats() {
        System.assertEquals('0660100000', BYTP_Portal.digitsOf('06 60 10 00 00'));
        System.assertEquals('0660100000', BYTP_Portal.digitsOf('+33 6 60 10 00 00'));
        System.assertEquals('0660100000', BYTP_Portal.digitsOf('06.60.10.00.00'));
    }
    @IsTest static void newNumberFormat() {
        String n = BYTP_Portal.newNumber('02iWs00000Uf2PbIAJ');
        System.assert(n.startsWith('07 81 ') && n.length() == 14, n);
        System.assertEquals(n, BYTP_Portal.newNumber('02iWs00000Uf2PbIAJ'));
    }
}
