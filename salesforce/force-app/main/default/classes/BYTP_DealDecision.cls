/** Bouygues Deal Agent action: records the deal desk decision on the pending quote Approval Request (standard approval process). */
public with sharing class BYTP_DealDecision {
    public class Input {
        @InvocableVariable(label='Quote ID' required=true) public String quoteId;
        @InvocableVariable(label='Decision' description='Approve or Reject' required=true) public String decision;
        @InvocableVariable(label='Comment' description='Comment recorded on the Approval Request') public String comment;
    }
    public class Output {
        @InvocableVariable(label='Result') public String result;
        @InvocableVariable(label='Success') public Boolean success;
        @InvocableVariable(label='Quote status') public String quoteStatus;
    }
    @InvocableMethod(label='BYTP Record Deal Desk Decision' description='Approves or rejects the pending deal desk Approval Request of a quote with a comment. The quote status and the approval history are updated.')
    public static List<Output> run(List<Input> inputs) {
        List<Output> res = new List<Output>();
        for (Input i : inputs) res.add(decide(i.quoteId, i.decision, i.comment));
        return res;
    }
    public static Output decide(String quoteId, String decision, String comment) {
        Output o = new Output(); o.success = false;
        String action = decision != null && decision.trim().toLowerCase().startsWith('rej') ? 'Reject' : (decision != null && decision.trim().toLowerCase().startsWith('app') ? 'Approve' : null);
        if (action == null) { o.result = 'Say whether to approve or reject the deal.'; return o; }
        if (action == 'Reject' && String.isBlank(comment)) { o.result = 'A rejection needs a comment explaining why.'; return o; }
        List<ProcessInstanceWorkitem> wi = [SELECT Id, ActorId, Actor.Name FROM ProcessInstanceWorkitem
            WHERE ProcessInstance.TargetObjectId = :quoteId AND ProcessInstance.Status = 'Pending' ORDER BY CreatedDate DESC LIMIT 1];
        Quote q = [SELECT Id, Name, Status FROM Quote WHERE Id = :quoteId];
        if (wi.isEmpty()) { o.result = 'There is no pending deal desk approval for "' + q.Name + '" (quote status: ' + q.Status + ').'; o.quoteStatus = q.Status; return o; }
        Approval.ProcessWorkitemRequest r = new Approval.ProcessWorkitemRequest();
        r.setWorkitemId(wi[0].Id); r.setAction(action); r.setComments(String.isBlank(comment) ? (action == 'Approve' ? 'Approved by the deal desk.' : null) : comment.left(4000));
        Approval.ProcessResult pr;
        try { pr = Approval.process(r); }
        catch (Exception e) { o.result = 'The decision could not be recorded: ' + e.getMessage(); return o; }
        o.success = pr.isSuccess();
        o.quoteStatus = [SELECT Status FROM Quote WHERE Id = :quoteId].Status;
        o.result = o.success
            ? 'Deal desk decision recorded: ' + (action == 'Approve' ? 'approved' : 'rejected') + ' with the comment "' + r.getComments() + '". The Approval Request is ' + (action == 'Approve' ? 'Approved' : 'Rejected') + ' and the quote status is ' + o.quoteStatus + '.'
            : 'The decision could not be recorded.';
        return o;
    }
}
