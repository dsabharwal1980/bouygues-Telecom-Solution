@IsTest
private class BYTP_PA_CapacityTest {
    @IsTest static void unknownProfile() {
        Account a = new Account(Name = 'Capacity Test'); insert a;
        BYTP_PA_Capacity.Input i = new BYTP_PA_Capacity.Input(); i.accountId = a.Id; i.profileName = 'Nope'; i.requested = 5;
        BYTP_PA_Capacity.Output o = BYTP_PA_Capacity.run(new List<BYTP_PA_Capacity.Input>{ i })[0];
        System.assert(o.result.contains('No mobile profile'));
    }
}
