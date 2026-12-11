@IsTest
private class BYTP_CatalogRulesTest {

    static Id rt(String sobj, String dev) {
        return [SELECT Id FROM RecordType WHERE SobjectType = :sobj AND DeveloperName = :dev LIMIT 1].Id;
    }

    @TestSetup
    static void setup() {
        Account acc = new Account(Name = 'BYTP Test Co');
        insert acc;
        List<Product2> ps = new List<Product2>{
            new Product2(Name = 'T Access', IsActive = true, ProductCode = 'BYTP_FIX_ACCESS'),
            new Product2(Name = 'T VPN', IsActive = true, ProductCode = 'BYTP_T_VPN'),
            new Product2(Name = 'T Bundle', IsActive = true, ProductCode = 'BYTP_MOB_BNDL_T'),
            new Product2(Name = 'T Plan', IsActive = true, ProductCode = 'BYTP_MOB_PLAN_T'),
            new Product2(Name = 'T No commitment', IsActive = true, ProductCode = 'BYTP_MOB_SE_T')
        };
        insert ps;
        insert new vlocity_cmt__ProductRelationship__c(Name = 'T VPN relies on Access', vlocity_cmt__Product2Id__c = ps[1].Id,
            vlocity_cmt__RelatedProductId__c = ps[0].Id, vlocity_cmt__RelationshipType__c = 'ReliesOn', vlocity_cmt__GlobalKey__c = 'bytp-t-vpn',
            vlocity_cmt__MinQuantity__c = 1,
            vlocity_cmt__MaxQuantity__c = 1, vlocity_cmt__DefaultQuantity__c = 1);
        Id pb = Test.getStandardPricebookId();
        List<PricebookEntry> pbes = new List<PricebookEntry>();
        for (Product2 p : ps) pbes.add(new PricebookEntry(Pricebook2Id = pb, Product2Id = p.Id, UnitPrice = 10, IsActive = true));
        insert pbes;
    }

    static Map<String, Product2> prods() {
        Map<String, Product2> m = new Map<String, Product2>();
        for (Product2 p : [SELECT Id, ProductCode FROM Product2 WHERE ProductCode LIKE 'BYTP_%']) m.put(p.ProductCode, p);
        return m;
    }

    static Quote newQuote() {
        Account acc = [SELECT Id FROM Account WHERE Name = 'BYTP Test Co'];
        Opportunity o = new Opportunity(Name = 'BYTP Opp', AccountId = acc.Id, StageName = 'Prospecting', CloseDate = Date.today().addDays(30), Pricebook2Id = Test.getStandardPricebookId());
        insert o;
        Quote q = new Quote(Name = 'BYTP Q', OpportunityId = o.Id, Pricebook2Id = Test.getStandardPricebookId(), RecordTypeId = rt('Quote', 'EnterpriseQuote'));
        insert q;
        return q;
    }

    static QuoteLineItem qli(Id quoteId, Product2 p, Decimal qty, Id member) {
        Id pbe = [SELECT Id FROM PricebookEntry WHERE Product2Id = :p.Id LIMIT 1].Id;
        return new QuoteLineItem(QuoteId = quoteId, Product2Id = p.Id, PricebookEntryId = pbe, Quantity = qty, UnitPrice = 10,
            vlocity_cmt__Action__c = 'Add', vlocity_cmt__QuoteMemberId__c = member);
    }

    static Set<String> codes(List<Map<String, Object>> msgs) {
        Set<String> s = new Set<String>();
        for (Map<String, Object> m : msgs) s.add((String) m.get('code'));
        return s;
    }

    @IsTest static void oncePerSiteBlocksDuplicateOnSameSiteOnly() {
        Map<String, Product2> p = prods();
        Quote q = newQuote();
        vlocity_cmt__QuoteMember__c paris = new vlocity_cmt__QuoteMember__c(Name = 'Paris', vlocity_cmt__QuoteId__c = q.Id);
        vlocity_cmt__QuoteMember__c lyon = new vlocity_cmt__QuoteMember__c(Name = 'Lyon', vlocity_cmt__QuoteId__c = q.Id);
        insert new List<vlocity_cmt__QuoteMember__c>{ paris, lyon };
        insert new List<QuoteLineItem>{ qli(q.Id, p.get('BYTP_T_VPN'), 1, paris.Id), qli(q.Id, p.get('BYTP_T_VPN'), 1, lyon.Id) };
        Test.startTest();
        System.assert(!codes(BYTP_CatalogRules.validate(q.Id)).contains('BYTP-001'), 'one per site is allowed');
        insert qli(q.Id, p.get('BYTP_T_VPN'), 1, paris.Id);
        System.assert(codes(BYTP_CatalogRules.validate(q.Id)).contains('BYTP-001'), 'second on the same site is blocked');
        Test.stopTest();
    }

    @IsTest static void workingCartLinesWithoutLocationAreNotDuplicates() {
        Map<String, Product2> p = prods();
        Quote q = newQuote();
        insert new List<QuoteLineItem>{ qli(q.Id, p.get('BYTP_T_VPN'), 1, null), qli(q.Id, p.get('BYTP_T_VPN'), 1, null) };
        Test.startTest();
        System.assert(!codes(BYTP_CatalogRules.validate(q.Id)).contains('BYTP-001'), 'staged lines without a location are not compared per site');
        Test.stopTest();
    }

    @IsTest static void bundlePlanMustBe24or36Months() {
        Map<String, Product2> p = prods();
        Quote q = newQuote();
        QuoteLineItem b = qli(q.Id, p.get('BYTP_MOB_BNDL_T'), 1, null);
        insert b;
        QuoteLineItem plan = qli(q.Id, p.get('BYTP_MOB_PLAN_T'), 1, null);
        plan.vlocity_cmt__ParentItemId__c = b.Id; plan.vlocity_cmt__RootItemId__c = b.Id;
        plan.vlocity_cmt__AttributeSelectedValues__c = '{"VEPC_ATTR_CONTRACT_TERM":"1 Year"}';
        insert plan;
        b.vlocity_cmt__RootItemId__c = b.Id; update b;
        Test.startTest();
        System.assert(codes(BYTP_CatalogRules.validate(q.Id)).contains('BYTP-002'), '12 months in a bundle is blocked');
        plan.vlocity_cmt__AttributeSelectedValues__c = '{"VEPC_ATTR_CONTRACT_TERM":"2 Years"}'; update plan;
        System.assert(!codes(BYTP_CatalogRules.validate(q.Id)).contains('BYTP-002'), '24 months is allowed');
        Test.stopTest();
        System.assertEquals(null, BYTP_CatalogRules.termOf(new QuoteLineItem()));
        System.assertEquals(null, BYTP_CatalogRules.termOf(new QuoteLineItem(vlocity_cmt__AttributeSelectedValues__c = 'not json')));
    }

    @IsTest static void noCommitmentLimitedToNineLines() {
        Map<String, Product2> p = prods();
        Quote q = newQuote();
        insert qli(q.Id, p.get('BYTP_MOB_SE_T'), 9, null);
        Test.startTest();
        System.assert(!codes(BYTP_CatalogRules.validate(q.Id)).contains('BYTP-003'), '9 lines allowed');
        insert qli(q.Id, p.get('BYTP_MOB_SE_T'), 1, null);
        System.assert(codes(BYTP_CatalogRules.validate(q.Id)).contains('BYTP-003'), '10 lines blocked');
        Test.stopTest();
        System.assertEquals(0, BYTP_CatalogRules.validate(null).size());
    }
}
