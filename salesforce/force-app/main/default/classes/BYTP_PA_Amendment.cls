/** Assistant Bouygues Pro action: BYTP Portal Request Amendment. */
public with sharing class BYTP_PA_Amendment {
    public class Input {
        @InvocableVariable(label='Contact ID' description='Messaging end user contact; empty for the demo company') public String contactId;
        @InvocableVariable(label='Account ID') public String accountId;
        @InvocableVariable(label='Profile name' required=true) public String profileName;
        @InvocableVariable(label='Extra lines' description='Number of extra lines needed' required=true) public Integer extraLines;
        @InvocableVariable(label='Requested by') public String requestedBy;
    }
    public class Output {
        @InvocableVariable(label='Result') public String result;
        @InvocableVariable(label='Card') public BYTP_AgentCards.Card card;
        @InvocableVariable(label='Quote ID') public String quoteId;
    }
    @InvocableMethod(label='BYTP Portal Request Amendment' description='Requests an amendment quote for extra lines on a full profile, at the contracted price and co-terminated with the contract.')
    public static List<Output> run(List<Input> inputs) {
        List<Output> res = new List<Output>();
        for (Input i : inputs) {
            Output o = new Output();
            Id acc = BYTP_Portal.accountId(i.accountId, i.contactId);
            BYTP_Portal.AmendmentResult r = BYTP_Portal.requestAmendment(acc, i.profileName, i.extraLines, i.requestedBy);
            o.result = r.message; o.quoteId = r.quoteId;
            o.card = BYTP_AgentCards.of(BYTP_PortalCards.card('amendSent', r.ok ? 'Amendment requested' : 'Amendment not created', r.message, r));
            res.add(o);
        }
        return res;
    }
}
