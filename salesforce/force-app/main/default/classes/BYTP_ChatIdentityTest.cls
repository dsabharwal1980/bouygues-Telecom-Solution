@IsTest
private class BYTP_ChatIdentityTest {
    @IsTest static void ignoresInvalidInput() {
        System.assertEquals(false, BYTP_ChatIdentity.linkOne(null, null));
        System.assertEquals(false, BYTP_ChatIdentity.linkOne('0MwWs00000Mq1xqKAB', 'not-an-id'));
        Account a = new Account(Name = 'Chat Identity Test'); insert a;
        Contact c = new Contact(LastName = 'NoPortal', AccountId = a.Id); insert c;
        System.assertEquals(false, BYTP_ChatIdentity.linkOne('0MwWs00000Mq1xqKAB', c.Id));   // not a portal user
        BYTP_ChatIdentity.Input i = new BYTP_ChatIdentity.Input(); i.sessionId = '0MwWs00000Mq1xqKAB'; i.contactId = c.Id;
        BYTP_ChatIdentity.link(new List<BYTP_ChatIdentity.Input>{ i });
    }
    @IsTest static void portalContactWithoutSession() {
        List<User> u = [SELECT ContactId FROM User WHERE ContactId != null AND IsActive = true LIMIT 1];
        if (u.isEmpty()) return;
        System.assertEquals(false, BYTP_ChatIdentity.linkOne('0MwWs00000Mq1xqKAB', u[0].ContactId));   // no such session in the test context
    }
}
