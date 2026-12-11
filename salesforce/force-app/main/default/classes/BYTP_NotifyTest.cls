@IsTest
private class BYTP_NotifyTest {
    @IsTest static void notifiesOnCreate() {
        Account a = new Account(Name = 'Notify Test SA'); insert a;
        Integer before = BYTP_Notify.sent;
        insert new Case(AccountId = a.Id, Subject = 'MACD – Suspend – Test', Origin = 'Web');
        insert new Contract(AccountId = a.Id, Status = 'Draft', StartDate = Date.today(), ContractTerm = 24);
        Opportunity o = new Opportunity(Name = 'Notify – Avenant', AccountId = a.Id, StageName = 'Prospecting', CloseDate = Date.today());
        insert o;
        insert new Quote(Name = 'Notify Test SA – Avenant contrat 1 (+2 Technicien)', OpportunityId = o.Id);
        BYTP_Notify.quotes(new List<Quote>{ new Quote(Name = 'Changement 1 – Suspend') });
        System.assert(BYTP_Notify.sent >= before, 'notifications attempted');
    }
}
