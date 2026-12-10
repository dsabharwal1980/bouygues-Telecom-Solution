@IsTest
private class BYTP_IntelTest {
    @TestSetup static void setup() {
        Account a = new Account(Name = BYTP_Portal.DEMO_ACCOUNT); insert a;
        insert new vlocity_cmt__PriceList__c(Name = 'B2B Pricelist', vlocity_cmt__Code__c = 'BYTP_INT_PL');
        Map<String, Product2> ps = new Map<String, Product2>();
        for (String code : new List<String>{ 'BYTP_MOB_PLAN_5GO', 'BYTP_MOB_BNDL_50GO', 'BYTP_MOB_BNDL_100GO', 'BYTP_MOB_BNDL_MONDE' }) ps.put(code, new Product2(Name = code, ProductCode = code, IsActive = true));
        insert ps.values();
        List<PricebookEntry> pbes = new List<PricebookEntry>();
        for (Product2 p : ps.values()) pbes.add(new PricebookEntry(Pricebook2Id = Test.getStandardPricebookId(), Product2Id = p.Id, UnitPrice = 10, IsActive = true));
        insert pbes;
        Contract c = new Contract(AccountId = a.Id, StartDate = Date.today(), ContractTerm = 36, Status = 'Draft'); insert c;
        Map<String, String> codeOf = new Map<String, String>{ 'Bureau' => 'BYTP_MOB_PLAN_5GO', 'Technicien' => 'BYTP_MOB_BNDL_50GO', 'Commercial' => 'BYTP_MOB_BNDL_100GO', 'Directeur' => 'BYTP_MOB_BNDL_MONDE' };
        Map<String, Decimal> price = new Map<String, Decimal>{ 'Bureau' => 9.6, 'Technicien' => 21.12, 'Commercial' => 29.6, 'Directeur' => 66.45 };
        Map<String, Decimal> seats = new Map<String, Decimal>{ 'Bureau' => 12, 'Technicien' => 12, 'Commercial' => 30, 'Directeur' => 4 };
        List<vlocity_cmt__ContractGroup__c> gs = new List<vlocity_cmt__ContractGroup__c>();
        for (String n : codeOf.keySet()) gs.add(new vlocity_cmt__ContractGroup__c(Name = n, vlocity_cmt__ContractId__c = c.Id));
        insert gs;
        List<vlocity_cmt__ContractLineItem__c> ls = new List<vlocity_cmt__ContractLineItem__c>();
        for (vlocity_cmt__ContractGroup__c g : gs) ls.add(new vlocity_cmt__ContractLineItem__c(Name = g.Name, vlocity_cmt__ContractId__c = c.Id, vlocity_cmt__ContractGroupId__c = g.Id,
            vlocity_cmt__Product2Id__c = ps.get(codeOf.get(g.Name)).Id, vlocity_cmt__Quantity__c = seats.get(g.Name), vlocity_cmt__RecurringCharge__c = price.get(g.Name), vlocity_cmt__LineStatus__c = 'Active'));
        insert ls;
        // usage: heavy Technicien, roaming Commercial, idle Directeur, light Commercial, heavy Bureau
        List<Account> svc = new List<Account>();
        for (Integer i = 0; i < 30; i++) svc.add(new Account(Name = 'User ' + i, ParentId = a.Id));
        svc.add(new Account(Name = 'Karim Benali', ParentId = a.Id));
        insert svc;
        List<Asset> as2 = new List<Asset>();
        for (Integer i = 0; i < 30; i++) {
            String prof = i < 6 ? 'Technicien' : i < 9 ? 'Commercial' : i < 11 ? 'Directeur' : i < 25 ? 'Commercial' : 'Bureau';
            Asset x = new Asset(Name = prof + ' line', AccountId = a.Id, Product2Id = ps.get(codeOf.get(prof)).Id, Status = 'Installed', vlocity_cmt__ServiceAccountId__c = svc[i].Id,
                BYTP_Avg_Data_GB__c = 20, BYTP_Months_Over_Allowance__c = 0, BYTP_Overage_EUR__c = 0, BYTP_Roaming_Days_World__c = 0, BYTP_Last_Usage_Date__c = Date.today());
            if (prof == 'Technicien') { x.BYTP_Avg_Data_GB__c = 65; x.BYTP_Months_Over_Allowance__c = 3; x.BYTP_Overage_EUR__c = 14; }
            else if (i < 9) { x.BYTP_Roaming_Days_World__c = 8; x.BYTP_Overage_EUR__c = 34; }
            else if (prof == 'Directeur') { x.BYTP_Avg_Data_GB__c = 0; x.BYTP_Last_Usage_Date__c = Date.today().addDays(-90); }
            else if (prof == 'Commercial') x.BYTP_Avg_Data_GB__c = 4;
            else { x.BYTP_Avg_Data_GB__c = 8; x.BYTP_Months_Over_Allowance__c = 3; x.BYTP_Overage_EUR__c = 6; }
            as2.add(x);
        }
        as2.add(new Asset(Name = 'Technicien line', AccountId = a.Id, Product2Id = ps.get('BYTP_MOB_BNDL_50GO').Id, Status = 'Installed', vlocity_cmt__ServiceAccountId__c = svc[30].Id));
        insert as2;
        insert new List<Contact>{ new Contact(AccountId = a.Id, FirstName = 'Hugo', LastName = 'Martin', Title = 'Technicien réseau terrain'),
            new Contact(AccountId = a.Id, FirstName = 'Emma', LastName = 'Petit', Title = 'Chargée d\'affaires grands comptes') };
    }
    static Id acc() { return [SELECT Id FROM Account WHERE Name = :BYTP_Portal.DEMO_ACCOUNT].Id; }

    @IsTest static void advisor() {
        BYTP_FleetAdvisor.Report r = BYTP_FleetAdvisor.analyse(acc());
        Set<String> kinds = new Set<String>();
        for (BYTP_FleetAdvisor.Insight i : r.insights) kinds.add(i.kind);
        System.assert(kinds.contains('roaming') && kinds.contains('move') && kinds.contains('release') && kinds.contains('downsize'), kinds + ' ' + r.summary);
        System.assertNotEquals(null, BYTP_FleetAdvisor.text(r, true));
        BYTP_Portal.forceUnlicensed = true;   // seat amendment goes through the back-office request path
        Test.startTest();
        for (BYTP_FleetAdvisor.Insight i : r.insights) if (i.kind != 'upgrade') System.assert(BYTP_FleetAdvisor.act(acc(), i.key, 'Sophie').ok, i.key);
        Test.stopTest();
        System.assert(!BYTP_FleetAdvisor.act(acc(), 'nothing', 'Sophie').ok);
        System.assert([SELECT COUNT() FROM Case WHERE Subject LIKE 'MACD – %(fleet advisor)'] >= 2);
        System.assertEquals(1, [SELECT COUNT() FROM Case WHERE Subject LIKE 'Contract review – %']);
    }
    @IsTest static void actionsAndPortal() {
        BYTP_PA_FleetReview.Input i = new BYTP_PA_FleetReview.Input(); i.sellerView = true; i.accountId = BYTP_Portal.DEMO_ACCOUNT;
        BYTP_PA_FleetReview.Output o = BYTP_PA_FleetReview.run(new List<BYTP_PA_FleetReview.Input>{ i })[0];
        System.assert(o.result.contains('Bouygues view'), o.result);
        i.accountId = 'No Such Company'; System.assert(BYTP_PA_FleetReview.run(new List<BYTP_PA_FleetReview.Input>{ i })[0].result.startsWith('No customer'));
        i.accountId = null; i.recommendation = 'release-Directeur';
        System.assert(BYTP_PA_FleetReview.run(new List<BYTP_PA_FleetReview.Input>{ i })[0].result.contains('created'));
        BYTP_FleetAdvisor.Report after = BYTP_PortalController.fleetReview();
        System.assert(after.inProgress.size() > 0, 'the request just made is shown as in progress');
        System.assert(!BYTP_PortalController.actOnInsight('release-Directeur').ok, 'a recommendation already requested is not offered again');
        BYTP_OrderReview.Review rv = BYTP_PortalController.reviewOrder('Commercial', '[{"firstName":"Hugo","lastName":"Martin"},{"firstName":"Hugo","lastName":"Martin"},{"firstName":"Karim","lastName":"Benali","msisdn":"0612345678"}]');
        Set<String> kinds = new Set<String>();
        for (BYTP_OrderReview.Warning w : rv.warnings) kinds.add(w.kind);
        System.assert(kinds.containsAll(new Set<String>{ 'profile', 'duplicate', 'existing', 'rio' }), kinds);
        System.assert(BYTP_PortalController.reviewOrder('Technicien', 'Hugo Martin').ok);
        System.assertEquals('Directeur', BYTP_OrderReview.profileForTitle('Directrice commerciale'));
        System.assertEquals('Bureau', BYTP_OrderReview.profileForTitle('Comptable'));
        System.assertEquals(null, BYTP_OrderReview.profileForTitle(null));
        // agent order action stops on review warnings
        BYTP_PA_OrderLines.Input oi = new BYTP_PA_OrderLines.Input(); oi.profileName = 'Commercial'; oi.subscribers = 'Hugo Martin';
        System.assert(BYTP_PA_OrderLines.run(new List<BYTP_PA_OrderLines.Input>{ oi })[0].needsConfirmation);
    }
    @IsTest static void assistant() {
        String st = '';
        BYTP_AssistantController.Reply r;
        Test.startTest();
        for (String m : new List<String>{ 'Can you review our fleet and recommend savings?', 'Do recommendation 3', 'Order 1 Commercial line for Hugo Martin', 'Use the Technicien profile instead' }) {
            r = BYTP_AssistantController.ask(m, st); st = r.stateJson;
            System.assertNotEquals(null, r.text, m);
        }
        Test.stopTest();
        r = BYTP_AssistantController.ask('Order 1 Commercial line for Hugo Martin', '');
        System.assertEquals('review', r.card.kind, r.text);
        r = BYTP_AssistantController.ask('Place it anyway', r.stateJson);
        System.assertNotEquals(null, r.text);
    }

    @IsTest static void backOfficeApproval() {
        BYTP_Portal.ChangeResult c1 = BYTP_Portal.requestChange(acc(), null, 'Technicien', 'Suspend', null, 'Leave');
        BYTP_Portal.ChangeResult c2 = BYTP_Portal.requestChange(acc(), null, 'Bureau', 'Change profile', 'Technicien', 'Promotion');
        Id k1 = [SELECT Id FROM Case WHERE CaseNumber = :c1.caseNumber].Id, k2 = [SELECT Id FROM Case WHERE CaseNumber = :c2.caseNumber].Id;
        BYTP_ChangeApproval.Review r = BYTP_ChangeApproval.review(k1);
        System.assert(r.isChange && r.canDecide && r.decision == 'Pending', r.decision);
        System.assert(!r.checks.isEmpty());
        System.assert(BYTP_ChangeApproval.review(k2).checks.size() >= 3);
        try { BYTP_ChangeApproval.reject(k1, ''); System.assert(false); } catch (AuraHandledException e) { System.assert(true); }
        System.assertEquals('Rejected', BYTP_ChangeApproval.reject(k1, 'Line is needed for the audit').decision);
        try { BYTP_ChangeApproval.approve(k1, 'x'); System.assert(false); } catch (AuraHandledException e) { System.assert(true); }
        BYTP_Ootb.mocks = new Map<String, Map<String, Object>>{ 'B2BCmexCreateQuoteInvocable' => new Map<String, Object>() };
        Test.startTest();
        System.assertEquals('Approved', BYTP_ChangeApproval.approve(k2, 'OK').decision);
        Test.stopTest();
        Case other = new Case(AccountId = acc(), Subject = 'Question'); insert other;
        System.assert(!BYTP_ChangeApproval.review(other.Id).isChange);
        List<Map<String, Object>> ch = BYTP_PortalController.changes(10);
        Set<Object> st = new Set<Object>(); for (Map<String, Object> m : ch) st.add(m.get('status'));
        System.assert(st.contains('Rejected'), st);
    }
}
