/** Agent action: submits the quote to deal desk approval with the agent's justification. */
public with sharing class BYTP_SubmitDealApproval {
    public class Input {
        @InvocableVariable(label='Quote ID' required=true) public String quoteId;
        @InvocableVariable(label='Justification' description='Why the profile price adjustment is needed (volume, competitor price, margin)') public String justification;
    }
    public class Output { @InvocableVariable public String result; }
    @InvocableMethod(label='BYTP Submit Deal Approval' description='Submits the quote for deal desk approval with a justification.')
    public static List<Output> submit(List<Input> inputs) {
        List<Output> res = new List<Output>();
        for (Input i : inputs) {
            Output o = new Output();
            try {
                update new Quote(Id = i.quoteId, BYTP_Approval_Status__c = 'Required');
                Approval.ProcessSubmitRequest r = new Approval.ProcessSubmitRequest();
                r.setObjectId(i.quoteId);
                r.setComments((i.justification == null ? 'Submitted by the Bouygues Deal Agent.' : i.justification).left(4000));
                Approval.ProcessResult pr = Approval.process(r);
                o.result = pr.isSuccess() ? 'Submitted for deal desk approval.' : 'Not submitted: ' + pr.getErrors();
            } catch (Exception e) {
                o.result = 'Not submitted: ' + e.getMessage();
            }
            res.add(o);
        }
        return res;
    }
}
