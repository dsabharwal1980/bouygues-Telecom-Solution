/** Assistant Bouygues Pro action: BYTP Portal Check Subscriber. */
public with sharing class BYTP_PA_CheckSubscriber {
    public class Input {
        @InvocableVariable(label='Contact ID' description='Messaging end user contact; empty for the demo company') public String contactId;
        @InvocableVariable(label='Account ID') public String accountId;
        @InvocableVariable(label='Name or number' required=true) public String search;
    }
    public class Output {
        @InvocableVariable(label='Result') public String result;
        @InvocableVariable(label='Card') public BYTP_AgentCards.Card card;

    }
    @InvocableMethod(label='BYTP Portal Check Subscriber' description='Checks whether a person already has a line and returns the line details.')
    public static List<Output> run(List<Input> inputs) {
        List<Output> res = new List<Output>();
        for (Input i : inputs) {
            Output o = new Output();
            Id acc = BYTP_Portal.accountId(i.accountId, i.contactId);
            BYTP_Portal.Check r = BYTP_Portal.checkSubscriber(acc, i.search);
            o.result = r.message;
            o.card = BYTP_AgentCards.of(BYTP_PortalCards.card('lines', 'Lines for ' + i.search, r.message, BYTP_Portal.lines(acc, i.search, null, 5)));
            res.add(o);
        }
        return res;
    }
}
