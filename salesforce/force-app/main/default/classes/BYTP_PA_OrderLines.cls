/** Assistant Bouygues Pro action: BYTP Portal Order Lines. */
public with sharing class BYTP_PA_OrderLines {
    public class Input {
        @InvocableVariable(label='Contact ID' description='Messaging end user contact; empty for the demo company') public String contactId;
        @InvocableVariable(label='Account ID') public String accountId;
        @InvocableVariable(label='Profile name' description='Directeur, Commercial, Technicien or Bureau' required=true) public String profileName;
        @InvocableVariable(label='Subscribers' description='Names separated by semicolons, for example Karim Benali; Julie Martin, or a JSON array with firstName, lastName, title, email, msisdn' required=true) public String subscribers;
        @InvocableVariable(label='Confirmed' description='True only after the customer has seen the order review warnings and confirmed the order as it is') public Boolean confirmed;
    }
    public class Output {
        @InvocableVariable(label='Result') public String result;
        @InvocableVariable(label='Card') public BYTP_AgentCards.Card card;
        @InvocableVariable(label='Needs amendment') public Boolean needAmendment;
        @InvocableVariable(label='Extra lines needing an amendment') public Integer extraLines;
        @InvocableVariable(label='Enterprise order ID') public String enterpriseOrderId;
        @InvocableVariable(label='Needs confirmation' description='True when the order review found points to check: nothing was ordered yet') public Boolean needsConfirmation;
    }
    @InvocableMethod(label='BYTP Portal Order Lines' description='Orders new lines on a contract profile for named subscribers (ESM enterprise order, one final order per subscriber). Says when an amendment is needed.')
    public static List<Output> run(List<Input> inputs) {
        List<Output> res = new List<Output>();
        for (Input i : inputs) {
            Output o = new Output();
            Id acc = BYTP_Portal.accountId(i.accountId, i.contactId);
            List<BYTP_Portal.Subscriber> subs = BYTP_PortalCards.parseSubscribers(i.subscribers);
            o.needsConfirmation = false;
            if (i.confirmed != true) {
                BYTP_OrderReview.Review rv = BYTP_OrderReview.review(acc, i.profileName, subs);
                if (!rv.ok) {
                    o.needsConfirmation = true; o.needAmendment = false;
                    o.result = rv.message + ' Ask the customer whether to change the profile or names, or to place the order as it is (then call order_lines again with confirmed = true).';
                    o.card = BYTP_AgentCards.of(BYTP_PortalCards.card('review', 'Please check this order', rv.message, rv));
                    res.add(o); continue;
                }
            }
            BYTP_Portal.OrderResult r = BYTP_Portal.orderLines(acc, i.profileName, subs);
            o.result = r.message; o.needAmendment = r.needAmendment; o.enterpriseOrderId = r.enterpriseOrderId;
            o.extraLines = r.needAmendment == true && r.left != null ? subs.size() - r.left.intValue() : 0;
            o.card = BYTP_AgentCards.of(BYTP_PortalCards.card(r.needAmendment ? 'amend' : 'order', r.ok ? (String.isBlank(r.orderNumber) ? 'Order request received' : 'Order ' + r.orderNumber + ' placed') : (r.needAmendment ? 'Profile ' + i.profileName + ' is full' : 'Order not placed'), r.message, r));
            res.add(o);
        }
        return res;
    }
}
