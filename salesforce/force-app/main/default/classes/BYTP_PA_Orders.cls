/** Assistant Bouygues Pro action: BYTP Portal Orders. */
public with sharing class BYTP_PA_Orders {
    public class Input {
        @InvocableVariable(label='Contact ID' description='Messaging end user contact; empty for the demo company') public String contactId;
        @InvocableVariable(label='Request' description='What the customer asked, in their own words') public String request;
        @InvocableVariable(label='Account ID') public String accountId;

    }
    public class Output {
        @InvocableVariable(label='Result') public String result;
        @InvocableVariable(label='Card') public BYTP_AgentCards.Card card;

    }
    @InvocableMethod(label='BYTP Portal Orders' description='Lists the recent orders of the company with their progress.')
    public static List<Output> run(List<Input> inputs) {
        List<Output> res = new List<Output>();
        for (Input i : inputs) {
            Output o = new Output();
            Id acc = BYTP_Portal.accountId(i.accountId, i.contactId);
            List<BYTP_Portal.OrderInfo> os = BYTP_Portal.orders(acc, 10);
            List<String> s = new List<String>();
            for (BYTP_Portal.OrderInfo x : os) s.add(x.orderNumber + ' ' + (x.profile == null ? '' : x.profile + ' ') + x.lines + ' line(s): ' + x.status);
            o.result = os.isEmpty() ? 'No orders yet.' : String.join(s, ' | ');
            o.card = BYTP_AgentCards.of(BYTP_PortalCards.card('orders', 'Your orders', os.size() + ' recent', os));
            res.add(o);
        }
        return res;
    }
}
