/** Assistant Bouygues Pro action: BYTP Portal Check RIO. */
public with sharing class BYTP_PA_CheckRio {
    public class Input {
        @InvocableVariable(label='Contact ID' description='Messaging end user contact; empty for the demo company') public String contactId;
        @InvocableVariable(label='Account ID') public String accountId;
        @InvocableVariable(label='Mobile number' required=true) public String msisdn;
        @InvocableVariable(label='RIO' required=true) public String rio;
    }
    public class Output {
        @InvocableVariable(label='Result') public String result;
        @InvocableVariable(label='Card') public BYTP_AgentCards.Card card;
        @InvocableVariable(label='Valid') public Boolean valid;
    }
    @InvocableMethod(label='BYTP Portal Check RIO' description='Checks a mobile number and its RIO code for number portability.')
    public static List<Output> run(List<Input> inputs) {
        List<Output> res = new List<Output>();
        for (Input i : inputs) {
            Output o = new Output();
            Id acc = BYTP_Portal.accountId(i.accountId, i.contactId);
            BYTP_Portal.Check r = BYTP_Portal.checkRio(i.msisdn, i.rio);
            o.result = r.message; o.valid = r.ok;
            o.card = BYTP_AgentCards.of(BYTP_PortalCards.card('check', r.ok ? 'RIO valid' : 'RIO check failed', r.message, r));
            res.add(o);
        }
        return res;
    }
}
