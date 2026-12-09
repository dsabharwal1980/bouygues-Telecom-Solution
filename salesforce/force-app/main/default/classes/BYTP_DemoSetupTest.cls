@IsTest
private class BYTP_DemoSetupTest {
    static BYTP_DemoSetup.Spec spec() {
        BYTP_DemoSetup.Spec s = new BYTP_DemoSetup.Spec(); s.name = 'Test Méridien'; s.industry = 'Transportation'; s.employees = 300; s.notes = 'Notes';
        BYTP_DemoSetup.Site a = new BYTP_DemoSetup.Site(); a.city = 'Lyon'; a.street = '1 rue A'; a.postalCode = '69001'; s.sites.add(a);
        BYTP_DemoSetup.Person p = new BYTP_DemoSetup.Person(); p.firstName = 'Élodie'; p.lastName = 'Rousseau'; p.title = 'Responsable Télécoms'; s.admin = p;
        BYTP_DemoSetup.Person e = new BYTP_DemoSetup.Person(); e.firstName = 'Paul'; e.lastName = 'Garnier'; e.title = 'Technicien'; s.directory.add(e);
        return s;
    }
    @IsTest static void createAndReset() {
        Id acc = BYTP_DemoSetup.createCustomer(spec());
        System.assertEquals(acc, BYTP_DemoSetup.createCustomer(spec()), 'idempotent');
        System.assertEquals(2, [SELECT COUNT() FROM Account WHERE ParentId = :acc]);
        System.assertEquals('elodie.rousseau@test-meridien.bytpdemo.com', [SELECT Email FROM Contact WHERE AccountId = :acc AND Title = 'Responsable Télécoms'].Email);
        Account sub = new Account(Name = 'Paul Garnier', ParentId = acc); insert sub;
        Opportunity o = new Opportunity(Name = 'O', AccountId = acc, StageName = 'Prospecting', CloseDate = Date.today()); insert o;
        insert new Quote(Name = 'Q', OpportunityId = o.Id);
        insert new Contract(AccountId = acc, Status = 'Draft', StartDate = Date.today(), ContractTerm = 12);
        insert new Case(AccountId = acc, Subject = 'MACD – Suspend – x');
        Test.startTest();
        String r = BYTP_DemoSetup.resetCustomer(acc, true);
        Test.stopTest();
        System.assert(r.contains('reset'), r);
        System.assertEquals(0, [SELECT COUNT() FROM Opportunity WHERE AccountId = :acc]);
        System.assertEquals(0, [SELECT COUNT() FROM Account WHERE Id = :sub.Id]);
        System.assertEquals(2, [SELECT COUNT() FROM Account WHERE ParentId = :acc]);
        System.assertEquals('No active portal user.', BYTP_DemoSetup.releasePortalUsers(acc));
        System.assertEquals('a-b', BYTP_DemoSetup.slug(' A b '));
        BYTP_DemoSetup.copyAccess(UserInfo.getUserId(), UserInfo.getUserId());
        try { BYTP_DemoSetup.enablePortalUser([SELECT Id FROM Contact WHERE AccountId = :acc LIMIT 1].Id, UserInfo.getUserId()); } catch (Exception e) { System.debug(e.getMessage()); }
    }
}
