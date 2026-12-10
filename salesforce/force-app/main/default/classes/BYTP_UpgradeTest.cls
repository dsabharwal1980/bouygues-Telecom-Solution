@IsTest
private class BYTP_UpgradeTest {
    static Product2 prod(String name, String code) {
        Product2 p = new Product2(Name = name, ProductCode = code, IsActive = true); insert p;
        insert new PricebookEntry(Pricebook2Id = Test.getStandardPricebookId(), Product2Id = p.Id, UnitPrice = 10, IsActive = true);
        return p;
    }
    static Id templateOrder(Id acc, Product2 p) {
        Order o = new Order(AccountId = acc, EffectiveDate = Date.today(), Status = 'Draft', Pricebook2Id = Test.getStandardPricebookId()); insert o;
        insert new OrderItem(OrderId = o.Id, PricebookEntryId = [SELECT Id FROM PricebookEntry WHERE Product2Id = :p.Id LIMIT 1].Id, Quantity = 1, UnitPrice = 10);
        return o.Id;
    }
    @TestSetup static void setup() {
        Account a = new Account(Name = BYTP_Portal.DEMO_ACCOUNT); insert a;
        insert new vlocity_cmt__PriceList__c(Name = 'B2B Pricelist', vlocity_cmt__Code__c = 'BYTP_UPG_PL');
        Product2 tech = prod('Forfait 50 Go', 'BYTP_MOB_BNDL_50GO'), com = prod('Forfait 100 Go', 'BYTP_MOB_BNDL_100GO');
        Contract c = new Contract(AccountId = a.Id, StartDate = Date.today(), ContractTerm = 36, Status = 'Draft'); insert c;
        vlocity_cmt__ContractGroup__c g = new vlocity_cmt__ContractGroup__c(Name = 'Technicien', vlocity_cmt__ContractId__c = c.Id); insert g;
        insert new vlocity_cmt__ContractLineItem__c(Name = 'Technicien – Forfait 50 Go', vlocity_cmt__ContractId__c = c.Id, vlocity_cmt__ContractGroupId__c = g.Id, vlocity_cmt__Product2Id__c = tech.Id,
            vlocity_cmt__Quantity__c = 10, vlocity_cmt__RecurringCharge__c = 27, vlocity_cmt__RecurringManualDiscount__c = 10, vlocity_cmt__LineStatus__c = 'Active',
            vlocity_cmt__EffectiveStartDate__c = System.now().addDays(-30), vlocity_cmt__EffectiveEndDate__c = System.now().addYears(3));
        Opportunity op = new Opportunity(Name = 'Templates', AccountId = a.Id, StageName = 'Prospecting', CloseDate = Date.today()); insert op;
        List<vlocity_cmt__SalesConfigTemplate__c> ts = new List<vlocity_cmt__SalesConfigTemplate__c>();
        for (String pkg : new List<String>{ 'Commercial', 'Technicien' }) {
            Quote q = new Quote(Name = 'Template ' + pkg, OpportunityId = op.Id, Pricebook2Id = Test.getStandardPricebookId()); insert q;
            ts.add(new vlocity_cmt__SalesConfigTemplate__c(Name = 'Profil ' + pkg, vlocity_cmt__Status__c = 'Approved', vlocity_cmt__Category__c = 'Mobile', vlocity_cmt__TemplateQuoteId__c = q.Id));
            ts.add(new vlocity_cmt__SalesConfigTemplate__c(Name = BYTP_Portal.ORDER_TEMPLATE.get(pkg), vlocity_cmt__Status__c = 'Approved', vlocity_cmt__Category__c = 'Mobile',
                vlocity_cmt__TemplateOrderId__c = templateOrder(a.Id, pkg == 'Commercial' ? com : tech)));
        }
        insert ts;
    }
    static Id acc() { return [SELECT Id FROM Account WHERE Name = :BYTP_Portal.DEMO_ACCOUNT].Id; }

    @IsTest static void optionsRequestAndApply() {
        List<BYTP_Upgrade.Option> opts = BYTP_Upgrade.options(acc(), 'Technicien');
        System.assertEquals(1, opts.size(), 'only the Commercial package is an upgrade (Technicien is the current content)');
        System.assertEquals('Commercial', opts[0].packageName);
        System.assertEquals(0, BYTP_Upgrade.options(acc(), 'Ghost').size());
        System.assertEquals(1, BYTP_PortalController.upgradeOptions('Technicien').size());

        // request: amendment quote with mocked ESM quote services
        Opportunity op = [SELECT Id FROM Opportunity LIMIT 1];
        Quote q = new Quote(Name = 'Amend', OpportunityId = op.Id, Pricebook2Id = Test.getStandardPricebookId()); insert q;
        BYTP_Ootb.mocks = new Map<String, Map<String, Object>>{ 'B2BCmexCreateQuoteInvocable' => new Map<String, Object>{ 'quoteId' => (String) q.Id },
            'B2BCmexCreateGroupInvocable' => new Map<String, Object>(), 'SalesConfigTemplateApplyInvocable' => new Map<String, Object>(), 'B2BCmexCreateQuoteMembersInvocable' => new Map<String, Object>() };
        Test.startTest();
        System.assert(!BYTP_Upgrade.requestUpgrade(acc(), 'Technicien', 'Directeur', 'Sophie').ok);
        BYTP_PA_Upgrade.Input i = new BYTP_PA_Upgrade.Input(); i.profileName = 'Technicien';
        System.assert(BYTP_PA_Upgrade.run(new List<BYTP_PA_Upgrade.Input>{ i })[0].result.contains('Package Commercial'));
        i.packageName = 'Commercial'; i.requestedBy = 'Sophie Durand';
        BYTP_PA_Upgrade.Output o = BYTP_PA_Upgrade.run(new List<BYTP_PA_Upgrade.Input>{ i })[0];
        System.assertEquals(q.Id, o.quoteId, o.result);
        System.assert(BYTP_Upgrade.isContentChange(q.Id));
        Test.stopTest();

        // the signed amendment quote carries the Commercial bundle on the Technicien group
        Contract c = [SELECT Id FROM Contract LIMIT 1];
        vlocity_cmt__QuoteGroup__c g = new vlocity_cmt__QuoteGroup__c(Name = 'Technicien', vlocity_cmt__QuoteId__c = q.Id); insert g;
        PricebookEntry e = [SELECT Id, Product2Id FROM PricebookEntry WHERE Product2.ProductCode = 'BYTP_MOB_BNDL_100GO' LIMIT 1];
        insert new QuoteLineItem(QuoteId = q.Id, PricebookEntryId = e.Id, Product2Id = e.Product2Id, Quantity = 1, UnitPrice = 10, vlocity_cmt__QuoteGroupId__c = g.Id,
            vlocity_cmt__RecurringTotal__c = 33.3, vlocity_cmt__AssetReferenceId__c = 'R1', vlocity_cmt__RootItemId__c = 'R1');
        String res = BYTP_Portal.applyAmendment(q.Id);
        System.assert(res.contains('Forfait 100 Go'), res);
        List<vlocity_cmt__ContractLineItem__c> ls = [SELECT vlocity_cmt__LineStatus__c, vlocity_cmt__Quantity__c, vlocity_cmt__OriginalLineItemId__c, vlocity_cmt__Product2Id__c
            FROM vlocity_cmt__ContractLineItem__c WHERE vlocity_cmt__ContractId__c = :c.Id ORDER BY CreatedDate, Id];
        System.assertEquals(2, ls.size());
        System.assertEquals('Inactive', ls[0].vlocity_cmt__LineStatus__c);
        System.assertEquals(ls[0].Id, ls[1].vlocity_cmt__OriginalLineItemId__c);
        System.assertEquals(10, ls[1].vlocity_cmt__Quantity__c);
        BYTP_Portal.Profile p = BYTP_Portal.profile(acc(), 'Technicien');
        System.assertEquals(e.Product2Id, (Id) p.productId);
        System.assertEquals(10, p.contracted, 'seats are not doubled by the end-dated line');
        System.assertEquals(2, p.products.size());
        System.assertNotEquals(null, BYTP_TemplateSync.packageTemplate(e.Product2Id));
        System.assertEquals('Accepted', [SELECT Status FROM Quote WHERE Id = :q.Id].Status);
    }
    @IsTest static void portalAndAssistant() {
        Opportunity op = [SELECT Id FROM Opportunity LIMIT 1];
        Quote q = new Quote(Name = 'Amend', OpportunityId = op.Id, Pricebook2Id = Test.getStandardPricebookId()); insert q;
        BYTP_Ootb.mocks = new Map<String, Map<String, Object>>{ 'B2BCmexCreateQuoteInvocable' => new Map<String, Object>{ 'quoteId' => (String) q.Id },
            'B2BCmexCreateGroupInvocable' => new Map<String, Object>(), 'SalesConfigTemplateApplyInvocable' => new Map<String, Object>(), 'B2BCmexCreateQuoteMembersInvocable' => new Map<String, Object>() };
        String st = '';
        BYTP_AssistantController.Reply r;
        Test.startTest();
        for (String m : new List<String>{ 'I want to upgrade a package', 'Upgrade options for Technicien', 'show my orders', 'Upgrade the Technicien package', 'Package Commercial' }) {
            r = BYTP_AssistantController.ask(m, st); st = r.stateJson;
            System.assertNotEquals(null, r.text, m);
        }
        System.assertEquals('amendSent', r.card.kind, r.text);
        Test.stopTest();
        r = BYTP_AssistantController.ask('Upgrade Technicien to Commercial', '');
        System.assertNotEquals(null, r.text);
        System.assertNotEquals(null, BYTP_PortalController.requestUpgrade('Technicien', 'Commercial', 'ALL_LINES'));
    }
    /** One Technicien line in use: the customer must choose what happens to it. */
    static Id lineInUse() {
        Id a = acc();
        Account sa = new Account(Name = 'Inès Roussel', ParentId = a); insert sa;
        Product2 tech = [SELECT Id FROM Product2 WHERE ProductCode = 'BYTP_MOB_BNDL_50GO'];
        Asset x = new Asset(Name = 'Forfait 50 Go', AccountId = a, Product2Id = tech.Id, Status = 'Installed', vlocity_cmt__ServiceAccountId__c = sa.Id,
            vlocity_cmt__AssetReferenceId__c = 'UPG1', InstallDate = Date.today(), SerialNumber = '0639981000');
        insert x; return x.Id;
    }
    static Quote amendQuote(String scope) {
        Opportunity op = [SELECT Id FROM Opportunity LIMIT 1];
        Quote q = new Quote(Name = 'Amend', OpportunityId = op.Id, Pricebook2Id = Test.getStandardPricebookId()); insert q;
        BYTP_Ootb.mocks = new Map<String, Map<String, Object>>{ 'B2BCmexCreateQuoteInvocable' => new Map<String, Object>{ 'quoteId' => (String) q.Id },
            'B2BCmexCreateGroupInvocable' => new Map<String, Object>(), 'SalesConfigTemplateApplyInvocable' => new Map<String, Object>(), 'B2BCmexCreateQuoteMembersInvocable' => new Map<String, Object>() };
        return q;
    }
    static void signedLine(Quote q) {
        vlocity_cmt__QuoteGroup__c g = new vlocity_cmt__QuoteGroup__c(Name = 'Technicien', vlocity_cmt__QuoteId__c = q.Id); insert g;
        PricebookEntry e = [SELECT Id, Product2Id FROM PricebookEntry WHERE Product2.ProductCode = 'BYTP_MOB_BNDL_100GO' LIMIT 1];
        insert new QuoteLineItem(QuoteId = q.Id, PricebookEntryId = e.Id, Product2Id = e.Product2Id, Quantity = 1, UnitPrice = 10, vlocity_cmt__QuoteGroupId__c = g.Id,
            vlocity_cmt__RecurringTotal__c = 33.3, vlocity_cmt__AssetReferenceId__c = 'R1', vlocity_cmt__RootItemId__c = 'R1');
    }
    @IsTest static void keepExistingLines() {
        lineInUse();
        Quote q = amendQuote('NEW_LINES');
        Test.startTest();
        BYTP_Upgrade.Result ask = BYTP_Upgrade.requestUpgrade(acc(), 'Technicien', 'Commercial', 'Sophie');
        System.assert(!ask.ok && ask.message.contains('Choose:'), ask.message);
        BYTP_Upgrade.Result r = BYTP_Upgrade.requestUpgrade(acc(), 'Technicien', 'Commercial', 'Sophie', 'NEW_LINES');
        System.assert(r.ok, r.message);
        System.assertEquals(BYTP_Upgrade.NEW_LINES, BYTP_Upgrade.scopeOf([SELECT Description FROM Quote WHERE Id = :q.Id].Description));
        System.assert(BYTP_Upgrade.requestUpgrade(acc(), 'Technicien', 'Commercial', 'Sophie', 'NEW_LINES').message.contains('already requested'), 'a repeat is not created twice');
        Test.stopTest();
        signedLine(q);
        String res = BYTP_Upgrade.apply(q.Id);
        System.assert(res.contains('stay on'), res);
        List<vlocity_cmt__ContractLineItem__c> ls = [SELECT vlocity_cmt__LineStatus__c, vlocity_cmt__Quantity__c FROM vlocity_cmt__ContractLineItem__c ORDER BY CreatedDate, Id];
        System.assertEquals('Active', ls[0].vlocity_cmt__LineStatus__c, 'the package of the line in use is kept');
        System.assertEquals(1, ls[0].vlocity_cmt__Quantity__c);
        System.assertEquals(9, ls[1].vlocity_cmt__Quantity__c);
        BYTP_Portal.Profile p = BYTP_Portal.profile(acc(), 'Technicien');
        System.assertEquals(10, p.contracted, 'seats are counted across both packages');
        System.assert(p.otherPackages.contains('1 seat(s) stay on'), p.otherPackages);
    }
    @IsTest static void moveEveryone() {
        Id asset = lineInUse();
        Quote q = amendQuote('ALL_LINES');
        Test.startTest();
        BYTP_Upgrade.Result r = BYTP_Upgrade.requestUpgrade(acc(), 'Technicien', 'Commercial', 'Sophie', 'ALL_LINES');
        System.assert(r.ok, r.message);
        Test.stopTest();
        signedLine(q);
        String res = BYTP_Upgrade.apply(q.Id);
        System.assert(res.contains('Change request'), res);
        Case c = [SELECT Id, Subject, Description, AccountId FROM Case WHERE Subject LIKE 'MACD – Change package%' LIMIT 1];
        System.assertEquals('Technicien', BYTP_Macd.packageProfile(c));
        BYTP_FleetAdvisor.Report rep = new BYTP_FleetAdvisor.Report();
        System.assert(BYTP_FleetAdvisor.pendingAssets(acc(), rep).contains(asset), 'lines of an open change request are not recommended again');
        System.assertEquals(1, rep.inProgress.size());
        System.assert(BYTP_Macd.executable(c));
        BYTP_Macd.orderNewPlan(c);   // ESM order services are not available in tests: the case gets a comment either way
        System.assertEquals(1, [SELECT COUNT() FROM CaseComment WHERE ParentId = :c.Id]);
    }
    @IsTest static void portalUserHandsOffToBackOffice() {
        lineInUse();
        Quote q = amendQuote('NEW_LINES');
        BYTP_Portal.forceUnlicensed = true;
        Test.startTest();
        BYTP_Upgrade.Result r = BYTP_Upgrade.requestUpgrade(acc(), 'Technicien', 'Commercial', 'Hélène', 'NEW_LINES');
        System.assert(r.ok && r.message.contains('Bouygues prepares the amendment quote'), r.message);
        BYTP_Portal.forceUnlicensed = false;
        BYTP_Portal.process('upgrade', acc(), 'Technicien', '{"package":"Commercial","scope":"NEW_LINES"}', null, 'Hélène');
        Test.stopTest();
        System.assert(BYTP_Upgrade.isContentChange(q.Id));
    }
}
