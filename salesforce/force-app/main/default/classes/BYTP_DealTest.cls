@IsTest
private class BYTP_DealTest {
    class Mock implements HttpCalloutMock {
        public HttpResponse respond(HttpRequest req) { HttpResponse r = new HttpResponse(); r.setStatusCode(200); r.setBody('{}'); return r; }
    }
    @TestSetup static void setup() {
        Account a = new Account(Name = 'BYTP Deal Test'); insert a;
        Id pb = Test.getStandardPricebookId();
        List<Product2> ps = new List<Product2>{
            new Product2(Name = 'Bundle', ProductCode = 'BYTP_MOB_BNDL_50GO', IsActive = true),
            new Product2(Name = 'Plan', ProductCode = 'BYTP_MOB_PLAN_50GO', IsActive = true),
            new Product2(Name = 'Phone', ProductCode = 'BYTP_HS_PIXEL10A', IsActive = true),
            new Product2(Name = 'Box', ProductCode = 'BYTP_FIX_BOXPRO_FIBRE', IsActive = true) };
        insert ps;
        List<PricebookEntry> pbes = new List<PricebookEntry>();
        for (Product2 p : ps) pbes.add(new PricebookEntry(Pricebook2Id = pb, Product2Id = p.Id, UnitPrice = 1, IsActive = true));
        insert pbes;
        Opportunity o = new Opportunity(Name = 'O', AccountId = a.Id, StageName = 'Prospecting', CloseDate = Date.today(), Pricebook2Id = pb); insert o;
        Quote q = new Quote(Name = 'Q', OpportunityId = o.Id, Pricebook2Id = pb); insert q;
        vlocity_cmt__QuoteGroup__c g = new vlocity_cmt__QuoteGroup__c(Name = 'Technicien', vlocity_cmt__QuoteId__c = q.Id); insert g;
        insert new QuoteLineItem(QuoteId = q.Id, PricebookEntryId = pbes[0].Id, Product2Id = ps[0].Id, Quantity = 300, UnitPrice = 1,
            vlocity_cmt__QuoteGroupId__c = g.Id, vlocity_cmt__RootItemId__c = 'R1', vlocity_cmt__AssetReferenceId__c = 'R1',
            vlocity_cmt__RecurringTotal__c = 7200, vlocity_cmt__OneTimeTotal__c = 3300);
        insert new QuoteLineItem(QuoteId = q.Id, PricebookEntryId = pbes[1].Id, Product2Id = ps[1].Id, Quantity = 1, UnitPrice = 1,
            vlocity_cmt__ParentItemId__c = 'R1', vlocity_cmt__RootItemId__c = 'R1', vlocity_cmt__AssetReferenceId__c = 'P1',
            vlocity_cmt__AttributeSelectedValues__c = '{"VEPC_ATTR_CONTRACT_TERM":"2 Years"}');
        insert new QuoteLineItem(QuoteId = q.Id, PricebookEntryId = pbes[2].Id, Product2Id = ps[2].Id, Quantity = 1, UnitPrice = 1,
            vlocity_cmt__ParentItemId__c = 'R1', vlocity_cmt__RootItemId__c = 'R1', vlocity_cmt__AssetReferenceId__c = 'H1');
        insert new QuoteLineItem(QuoteId = q.Id, PricebookEntryId = pbes[3].Id, Product2Id = ps[3].Id, Quantity = 1, UnitPrice = 1,
            vlocity_cmt__RootItemId__c = 'F1', vlocity_cmt__AssetReferenceId__c = 'F1', vlocity_cmt__RecurringTotal__c = 34.99);
    }
    static Id qid() { return [SELECT Id FROM Quote LIMIT 1].Id; }

    @IsTest static void profilesAndKpis() {
        List<BYTP_Deal.Profile> ps = BYTP_Deal.profiles(qid());
        System.assertEquals(2, ps.size());
        BYTP_DealKpis.Input i = new BYTP_DealKpis.Input(); i.quoteId = qid();
        BYTP_DealKpis.Output o = BYTP_DealKpis.run(new List<BYTP_DealKpis.Input>{ i })[0];
        System.assert(o.summary.contains('Technicien'), o.summary);
        System.assertNotEquals(null, [SELECT BYTP_Deal_Margin__c FROM Quote WHERE Id = :qid()].BYTP_Deal_Margin__c);
    }
    @IsTest static void discountThenReprice() {
        BYTP_ApplyProfileDiscount.Input i = new BYTP_ApplyProfileDiscount.Input(); i.quoteId = qid(); i.profileName = 'Technicien'; i.discountPercent = 10;
        Test.startTest();
        BYTP_ApplyProfileDiscount.Output o = BYTP_ApplyProfileDiscount.apply(new List<BYTP_ApplyProfileDiscount.Input>{ i })[0];
        Test.stopTest();
        System.assert(o.result.contains('10'), o.result);
        System.assertEquals(10, [SELECT vlocity_cmt__RecurringManualDiscount__c FROM QuoteLineItem WHERE Product2.ProductCode = 'BYTP_MOB_PLAN_50GO'].vlocity_cmt__RecurringManualDiscount__c);
        i.profileName = 'Nobody';
        System.assert(BYTP_ApplyProfileDiscount.apply(new List<BYTP_ApplyProfileDiscount.Input>{ i })[0].result.contains('No profile'));
    }
    @IsTest static void contractWithGroups() {
        BYTP_CreateFrameContract.Input i = new BYTP_CreateFrameContract.Input(); i.quoteId = qid(); i.activateContract = false;
        BYTP_CreateFrameContract.Output o = BYTP_CreateFrameContract.create(new List<BYTP_CreateFrameContract.Input>{ i })[0];
        System.assertEquals(2, [SELECT COUNT() FROM vlocity_cmt__ContractGroup__c WHERE vlocity_cmt__ContractId__c = :o.contractId]);
        System.assertEquals(2, [SELECT COUNT() FROM vlocity_cmt__ContractLineItem__c WHERE vlocity_cmt__ContractId__c = :o.contractId]);
    }
    @IsTest static void proposal() {
        BYTP_GenerateProposal.Input i = new BYTP_GenerateProposal.Input(); i.quoteId = qid();
        System.assertNotEquals(null, BYTP_GenerateProposal.generate(new List<BYTP_GenerateProposal.Input>{ i })[0].documentId);
        PageReference pg = Page.BYTP_Proposal; pg.getParameters().put('id', qid()); Test.setCurrentPage(pg);
        BYTP_ProposalController c = new BYTP_ProposalController();
        System.assertEquals(2, c.rows.size());
    }
    @IsTest static void agentActions() {
        Account a = [SELECT Id FROM Account LIMIT 1];
        insert new Account(Name = 'BYTP Deal Test – Paris', ParentId = a.Id, ShippingStreet = '1 rue', ShippingCity = 'Paris', RecordTypeId = [SELECT Id FROM RecordType WHERE SobjectType = 'Account' AND DeveloperName = 'Service' LIMIT 1].Id);
        Opportunity o = [SELECT Id FROM Opportunity LIMIT 1];
        BYTP_GetDealContext.Input gi = new BYTP_GetDealContext.Input(); gi.recordId = o.Id;
        System.assert(BYTP_GetDealContext.get(new List<BYTP_GetDealContext.Input>{ gi })[0].sites.contains('Paris'));
        gi.recordId = qid();
        System.assertEquals(o.Id, BYTP_GetDealContext.get(new List<BYTP_GetDealContext.Input>{ gi })[0].opportunityId);
        insert new vlocity_cmt__PriceList__c(Name = 'B2B Pricelist', vlocity_cmt__Code__c = 'BYTP_TEST_PL');
        BYTP_Ootb.mocks = new Map<String, Map<String, Object>>{ 'B2BCmexCreateQuoteInvocable' => new Map<String, Object>{ 'quoteId' => (String) qid() } };
        BYTP_StartProfileQuote.Input si = new BYTP_StartProfileQuote.Input(); si.opportunityId = o.Id;
        System.assertEquals(qid(), BYTP_StartProfileQuote.start(new List<BYTP_StartProfileQuote.Input>{ si })[0].quoteId);
        BYTP_PlaceProfileTemplate.Input pi = new BYTP_PlaceProfileTemplate.Input(); pi.quoteId = qid(); pi.templateName = 'Nope';
        System.assert(BYTP_PlaceProfileTemplate.place(new List<BYTP_PlaceProfileTemplate.Input>{ pi })[0].result.contains('No approved template'));
        insert new vlocity_cmt__SalesConfigTemplate__c(Name = 'Profil Test', vlocity_cmt__Status__c = 'Approved', vlocity_cmt__Category__c = 'Test');
        BYTP_Ootb.mocks.put('SalesConfigTemplateApplyInvocable', new Map<String, Object>());
        BYTP_Ootb.mocks.put('B2BCmexCreateGroupInvocable', new Map<String, Object>());
        pi.templateName = 'Profil Test'; pi.profileName = 'Technicien'; pi.slots = 20;
        System.assert(BYTP_PlaceProfileTemplate.place(new List<BYTP_PlaceProfileTemplate.Input>{ pi })[0].result.contains('no lines'));
        List<QuoteLineItem> roots = [SELECT Id, vlocity_cmt__ParentItemId__c, vlocity_cmt__RootItemId__c FROM QuoteLineItem WHERE QuoteId = :qid() AND vlocity_cmt__ParentItemId__c = null];
        BYTP_PlaceProfileTemplate.Output po = BYTP_PlaceProfileTemplate.placeLines(pi, roots, new BYTP_PlaceProfileTemplate.Output());
        System.assert(po.result.contains('20 lines'), po.result);
        insert new vlocity_cmt__QuoteGroup__c(Name = 'Commercial', vlocity_cmt__QuoteId__c = qid());
        pi.profileName = 'Commercial';
        System.assert(BYTP_PlaceProfileTemplate.placeLines(pi, roots, new BYTP_PlaceProfileTemplate.Output()).result.contains('Commercial'));
        insert new vlocity_cmt__QuoteMember__c(Name = 'Lyon', vlocity_cmt__QuoteId__c = qid(), vlocity_cmt__City__c = 'Lyon');
        pi.profileName = null; pi.siteName = 'Lyon';
        System.assert(BYTP_PlaceProfileTemplate.placeLines(pi, roots, new BYTP_PlaceProfileTemplate.Output()).result.contains('Lyon'));
        pi.siteName = 'Nowhere';
        System.assert(BYTP_PlaceProfileTemplate.placeLines(pi, roots, new BYTP_PlaceProfileTemplate.Output()).result.contains('No site'));
        pi.siteName = null;
        System.assert(BYTP_PlaceProfileTemplate.placeLines(pi, roots, new BYTP_PlaceProfileTemplate.Output()).result.contains('added'));
        try { BYTP_Ootb.call('SalesConfigTemplateSearchInvocable', new Map<String, Object>{ 'searchJson' => '{"fields":"Name","value":"x"}' }); } catch (Exception e) { System.debug(e.getMessage()); }
        BYTP_LinkSiteAccess.Input li = new BYTP_LinkSiteAccess.Input(); li.quoteId = qid();
        System.assertNotEquals(null, BYTP_LinkSiteAccess.link(new List<BYTP_LinkSiteAccess.Input>{ li })[0].result);
        pi.profileName = null; pi.siteName = 'Atlantis';
        System.assert(BYTP_PlaceProfileTemplate.place(new List<BYTP_PlaceProfileTemplate.Input>{ pi })[0].result.contains('No site matching'));
        BYTP_CheckQuote.Input ci = new BYTP_CheckQuote.Input(); ci.quoteId = qid();
        System.assertNotEquals(null, BYTP_CheckQuote.check(new List<BYTP_CheckQuote.Input>{ ci })[0].issues);
    }
    @IsTest static void dealDeskDecision() {
        BYTP_DealDecision.Input i = new BYTP_DealDecision.Input(); i.quoteId = qid(); i.decision = 'maybe';
        System.assert(!BYTP_DealDecision.run(new List<BYTP_DealDecision.Input>{ i })[0].success);
        i.decision = 'Reject';
        System.assert(BYTP_DealDecision.run(new List<BYTP_DealDecision.Input>{ i })[0].result.contains('comment'));
        i.decision = 'Approve'; i.comment = 'Approved – competitor price confirmed';
        BYTP_DealDecision.Output none = BYTP_DealDecision.run(new List<BYTP_DealDecision.Input>{ i })[0];
        System.assert(!none.success && none.result.contains('no pending'), none.result);
        // with a pending request (when the test data meets the approval process criteria)
        update new Quote(Id = qid(), BYTP_Approval_Status__c = 'Required');
        Approval.ProcessSubmitRequest sr = new Approval.ProcessSubmitRequest(); sr.setObjectId(qid()); sr.setSubmitterId(UserInfo.getUserId());
        Boolean pending = false;
        try { pending = Approval.process(sr).isSuccess(); } catch (Exception e) { pending = false; }
        if (pending) {
            BYTP_DealDecision.Output ok = BYTP_DealDecision.run(new List<BYTP_DealDecision.Input>{ i })[0];
            System.assert(ok.success, ok.result);
            System.assertEquals('Approved', [SELECT Status FROM Quote WHERE Id = :qid()].Status, 'the quote moves to Approved');
        }
    }
    @IsTest static void approvalSubmitHandlesMissingProcess() {
        BYTP_SubmitDealApproval.Input i = new BYTP_SubmitDealApproval.Input(); i.quoteId = qid(); i.justification = 'Volume';
        System.assertNotEquals(null, BYTP_SubmitDealApproval.submit(new List<BYTP_SubmitDealApproval.Input>{ i })[0].result);
    }
    @isTest static void linkSiteAccess() {
        Id q = qid();
        Product2 box = [SELECT Id FROM Product2 WHERE ProductCode = 'BYTP_FIX_BOXPRO_FIBRE'];
        Product2 acc = new Product2(Name = 'Acces', ProductCode = 'BYTP_FIX_ACCESS', IsActive = true); insert acc;
        PricebookEntry pbe = new PricebookEntry(Pricebook2Id = Test.getStandardPricebookId(), Product2Id = acc.Id, UnitPrice = 1, IsActive = true); insert pbe;
        insert new vlocity_cmt__ProductRelationship__c(Name = 'Box relies on Acces', vlocity_cmt__Product2Id__c = box.Id, vlocity_cmt__RelatedProductId__c = acc.Id, vlocity_cmt__RelationshipType__c = 'ReliesOn', vlocity_cmt__MinQuantity__c = 0, vlocity_cmt__MaxQuantity__c = 1, vlocity_cmt__DefaultQuantity__c = 1);
        vlocity_cmt__QuoteMember__c m1 = new vlocity_cmt__QuoteMember__c(Name = 'Lyon', vlocity_cmt__QuoteId__c = q, vlocity_cmt__City__c = 'Lyon');
        vlocity_cmt__QuoteMember__c m2 = new vlocity_cmt__QuoteMember__c(Name = 'Nice', vlocity_cmt__QuoteId__c = q, vlocity_cmt__City__c = 'Nice');
        insert new List<vlocity_cmt__QuoteMember__c>{ m1, m2 };
        QuoteLineItem b = [SELECT Id, PricebookEntryId FROM QuoteLineItem WHERE QuoteId = :q AND Product2Id = :box.Id LIMIT 1];
        b.vlocity_cmt__QuoteMemberId__c = m1.Id; update b;
        insert new QuoteLineItem(QuoteId = q, PricebookEntryId = b.PricebookEntryId, Product2Id = box.Id, Quantity = 1, UnitPrice = 1, vlocity_cmt__QuoteMemberId__c = m2.Id);
        insert new QuoteLineItem(QuoteId = q, PricebookEntryId = pbe.Id, Product2Id = acc.Id, Quantity = 1, UnitPrice = 1, vlocity_cmt__QuoteMemberId__c = m1.Id);
        BYTP_LinkSiteAccess.Input li = new BYTP_LinkSiteAccess.Input(); li.quoteId = q;
        String r = BYTP_LinkSiteAccess.link(new List<BYTP_LinkSiteAccess.Input>{ li })[0].result;
        System.assert(r.startsWith('1 fixed') && r.contains('1 offers have no'), r);
        System.assertEquals('Lyon', BYTP_PlaceProfileTemplate.findSite(q, 'Lyo').Name);
    }

    @IsTest static void dealDeskReviewAndRecommendation() {
        Quote old = new Quote(Name = 'Won', OpportunityId = [SELECT Id FROM Opportunity LIMIT 1].Id, Status = 'Accepted', BYTP_Deal_Margin__c = 50, BYTP_Max_Profile_Discount__c = 8); insert old;
        BYTP_DealDeskAdvisor.Input i = new BYTP_DealDeskAdvisor.Input(); i.quoteId = qid();
        BYTP_DealDeskAdvisor.Output o = BYTP_DealDeskAdvisor.run(new List<BYTP_DealDeskAdvisor.Input>{ i })[0];
        System.assert(o.result.contains('Benchmark: 1 accepted deal'), o.result);
        BYTP_Deal.setDiscount(qid(), 'Technicien', 60);
        QuoteLineItem root = [SELECT Id FROM QuoteLineItem WHERE Product2.ProductCode = 'BYTP_MOB_BNDL_50GO'];
        update new QuoteLineItem(Id = root.Id, vlocity_cmt__RecurringTotal__c = 1200);
        o = BYTP_DealDeskAdvisor.review(qid(), 60);
        System.assert(o.recommendation == 'counter' || o.recommendation == 'term' || o.recommendation == 'approve', o.result);
        System.assertNotEquals(null, BYTP_DealDeskAdvisor.review(qid(), 36).result);
        // recommendation from the customer needs
        insert new vlocity_cmt__PriceList__c(Name = 'B2B Pricelist', vlocity_cmt__Code__c = 'BYTP_DT_PL');
        BYTP_RecommendProfiles.Input r = new BYTP_RecommendProfiles.Input();
        r.executives = 6; r.salesStaff = 40; r.fieldStaff = 120; r.officeStaff = 25; r.travelOutsideEurope = 4; r.heavyDataUsers = 15; r.sites = 'Lille, Nantes et Toulouse'; r.monthlyBudget = 100; r.termMonths = 36;
        r.notes = 'Field engineers share video; some travel to the Middle East; offices in three cities.';
        BYTP_RecommendProfiles.Output ro = BYTP_RecommendProfiles.run(new List<BYTP_RecommendProfiles.Input>{ r })[0];
        System.assert(ro.result.contains('Directeur 10'), ro.result);
        System.assertEquals(7, ((List<Object>) JSON.deserializeUntyped(ro.planJson)).size(), ro.planJson);
        BYTP_RecommendProfiles.Input r2 = new BYTP_RecommendProfiles.Input(); r2.notes = 'We travel worldwide, use hotspot a lot, and have two sites.';
        System.assert(BYTP_RecommendProfiles.recommend(r2).result.contains('To clarify'));
    }
}
