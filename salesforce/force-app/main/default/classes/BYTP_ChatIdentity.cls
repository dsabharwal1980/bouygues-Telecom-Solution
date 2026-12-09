/**
 * Bouygues Pro portal chat: links the anonymous Enhanced Chat end user to the logged-in portal admin's contact.
 * The portal passes the contact as the hidden pre-chat parameter BYTP_Contact_Id; the inbound routing flow calls this
 * before routing to the Assistant, whose ContactId variable (MessagingEndUser.ContactId) then resolves the right company.
 */
public without sharing class BYTP_ChatIdentity {
    public class Input {
        @InvocableVariable(label='Messaging session ID' required=true) public String sessionId;
        @InvocableVariable(label='Portal contact ID') public String contactId;
    }
    @InvocableMethod(label='BYTP Link Chat To Portal Contact' description='Links the messaging end user of a portal chat to the logged-in portal contact.')
    public static void link(List<Input> inputs) {
        for (Input i : inputs) {
            try { linkOne(i.sessionId, i.contactId); }
            catch (Exception e) { System.debug(LoggingLevel.WARN, 'BYTP chat identity: ' + e.getMessage()); }
        }
    }
    public static Boolean linkOne(String sessionId, String contactId) {
        if (String.isBlank(sessionId) || String.isBlank(contactId) || !Pattern.matches('003[a-zA-Z0-9]{12}([a-zA-Z0-9]{3})?', contactId.trim())) return false;
        // only contacts of active portal users can be linked
        List<User> u = [SELECT ContactId FROM User WHERE ContactId = :contactId.trim() AND IsActive = true LIMIT 1];
        if (u.isEmpty()) return false;
        List<MessagingSession> s = [SELECT MessagingEndUserId FROM MessagingSession WHERE Id = :sessionId LIMIT 1];
        if (s.isEmpty() || s[0].MessagingEndUserId == null) return false;
        update new MessagingEndUser(Id = s[0].MessagingEndUserId, ContactId = u[0].ContactId);
        return true;
    }
}
