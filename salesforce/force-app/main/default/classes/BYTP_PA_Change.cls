/** Assistant Bouygues Pro action: BYTP Portal Request Change. */
public with sharing class BYTP_PA_Change {
    public class Input {
        @InvocableVariable(label='Contact ID' description='Messaging end user contact; empty for the demo company') public String contactId;
        @InvocableVariable(label='Account ID') public String accountId;
        @InvocableVariable(label='Subscriber' description='Subscriber name, mobile number or asset ID; empty for a whole profile') public String subscriber;
        @InvocableVariable(label='Profile name' description='For a change on all lines of a profile') public String profileName;
        @InvocableVariable(label='Change type' description='Suspend, Reactivate, Disconnect, Change profile, Replace device' required=true) public String changeType;
        @InvocableVariable(label='New profile') public String newProfile;
        @InvocableVariable(label='Details') public String details;
    }
    public class Output {
        @InvocableVariable(label='Result') public String result;
        @InvocableVariable(label='Card') public BYTP_AgentCards.Card card;

    }
    @InvocableMethod(label='BYTP Portal Request Change' description='Creates a change request (suspend, reactivate, disconnect, change profile, replace device) for one subscriber or a whole profile.')
    public static List<Output> run(List<Input> inputs) {
        List<Output> res = new List<Output>();
        for (Input i : inputs) {
            Output o = new Output();
            Id acc = BYTP_Portal.accountId(i.accountId, i.contactId);
            BYTP_Portal.ChangeResult r = BYTP_Portal.requestChange(acc, i.subscriber, i.profileName, i.changeType, i.newProfile, i.details);
            o.result = r.message;
            o.card = BYTP_AgentCards.of(BYTP_PortalCards.card('change', r.ok ? 'Change request ' + r.caseNumber : 'No change created', r.message, r));
            res.add(o);
        }
        return res;
    }
}
