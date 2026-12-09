/** Agent action (Assistant Bouygues Pro and Bouygues Deal Agent): fleet right-sizing review, or act on one recommendation. */
public with sharing class BYTP_PA_FleetReview {
    public class Input {
        @InvocableVariable(label='Contact ID' description='Messaging end user contact; empty for the demo company') public String contactId;
        @InvocableVariable(label='Account ID or name' description='Customer account ID or name (seller use); empty for the portal customer') public String accountId;
        @InvocableVariable(label='Recommendation' description='Leave empty for the review. To act, the recommendation key or title returned by the review, for example move-Technicien') public String recommendation;
        @InvocableVariable(label='Seller view' description='True when a Bouygues seller asks (adds the revenue view)') public Boolean sellerView;
        @InvocableVariable(label='Requested by') public String requestedBy;
    }
    public class Output {
        @InvocableVariable(label='Result') public String result;
        @InvocableVariable(label='Card') public BYTP_AgentCards.Card card;
    }
    @InvocableMethod(label='BYTP Fleet Review' description='Analyses 3 months of line usage against the contract profiles and recommends profile moves, package changes, roaming fixes and unused lines, with the monthly cost effect. With a recommendation, creates the change request (and seat amendment if needed).')
    public static List<Output> run(List<Input> inputs) {
        List<Output> res = new List<Output>();
        for (Input i : inputs) {
            Output o = new Output();
            Id acc = resolve(i.accountId, i.contactId);
            if (acc == null) { o.result = 'No customer found for "' + i.accountId + '".'; res.add(o); continue; }
            if (String.isBlank(i.recommendation)) {
                BYTP_FleetAdvisor.Report r = BYTP_FleetAdvisor.analyse(acc);
                o.result = BYTP_FleetAdvisor.text(r, i.sellerView == true);
                o.card = BYTP_AgentCards.of(BYTP_PortalCards.card('insights', 'Fleet review – ' + r.company, r.summary, r));
            } else {
                BYTP_Portal.ChangeResult c = BYTP_FleetAdvisor.act(acc, i.recommendation.trim(), i.requestedBy);
                o.result = c.message;
                o.card = BYTP_AgentCards.of(BYTP_PortalCards.card('change', c.ok ? 'Recommendation requested' : 'Not requested', c.message, c));
            }
            res.add(o);
        }
        return res;
    }
    static Id resolve(String accountOrName, String contactId) {
        if (String.isNotBlank(accountOrName) && !Pattern.matches('001[a-zA-Z0-9]{12}([a-zA-Z0-9]{3})?', accountOrName.trim())) {
            List<Account> a = [SELECT Id FROM Account WHERE Name = :accountOrName.trim() LIMIT 1];
            if (a.isEmpty()) a = [SELECT Id FROM Account WHERE Name LIKE :('%' + accountOrName.trim() + '%') AND ParentId = null ORDER BY CreatedDate LIMIT 1];
            return a.isEmpty() ? null : a[0].Id;
        }
        return BYTP_Portal.accountId(accountOrName, contactId);
    }
}
