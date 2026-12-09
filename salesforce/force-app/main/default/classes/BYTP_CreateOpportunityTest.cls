@IsTest
private class BYTP_CreateOpportunityTest {
    @IsTest static void createsOpportunityByNameAndId() {
        Account a = new Account(Name = 'BYTP Opp Test Co'); insert a;
        BYTP_CreateOpportunity.Input i = new BYTP_CreateOpportunity.Input();
        i.account = 'BYTP Opp Test Co'; i.needs = 'Discovery notes: 50 sales lines.'; i.closeDate = '2027-01-15'; i.amount = 120000;
        BYTP_CreateOpportunity.Output o = BYTP_CreateOpportunity.create(new List<BYTP_CreateOpportunity.Input>{ i })[0];
        System.assertNotEquals(null, o.opportunityId, o.result);
        Opportunity opp = [SELECT AccountId, StageName, CloseDate, Description, Name FROM Opportunity WHERE Id = :o.opportunityId];
        System.assertEquals(a.Id, opp.AccountId);
        System.assertEquals('Qualification', opp.StageName);
        System.assertEquals(Date.newInstance(2027, 1, 15), opp.CloseDate);
        System.assert(opp.Description.contains('50 sales lines'));
        BYTP_CreateOpportunity.Input j = new BYTP_CreateOpportunity.Input();
        j.account = a.Id; j.opportunityName = 'Named deal'; j.closeDate = 'not a date';
        BYTP_CreateOpportunity.Output p = BYTP_CreateOpportunity.create(new List<BYTP_CreateOpportunity.Input>{ j })[0];
        System.assertEquals('Named deal', [SELECT Name FROM Opportunity WHERE Id = :p.opportunityId].Name);
        BYTP_CreateOpportunity.Input k = new BYTP_CreateOpportunity.Input(); k.account = 'Nobody at all xyz';
        System.assertEquals(null, BYTP_CreateOpportunity.create(new List<BYTP_CreateOpportunity.Input>{ k })[0].opportunityId);
    }
}
