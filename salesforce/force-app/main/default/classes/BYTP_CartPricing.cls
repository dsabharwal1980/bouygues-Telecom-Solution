/**
 * Bouygues demo: re-prices a cart through the CPQ REST pricing endpoint (the same path the ESM screens use),
 * so Bouygues volume tiers and profile discounts are applied after agent actions.
 */
public with sharing class BYTP_CartPricing {

    public class Input {
        @InvocableVariable(label='Quote or order ID' required=true)
        public String cartId;
    }
    public class Output {
        @InvocableVariable public Boolean success;
        @InvocableVariable public String message;
    }

    @InvocableMethod(label='BYTP Reprice Cart' description='Re-prices a quote or order with the full ESM pricing (volume tiers and profile price adjustments).')
    public static List<Output> reprice(List<Input> inputs) {
        List<Output> res = new List<Output>();
        for (Input i : inputs) res.add(repriceOne(i.cartId));
        return res;
    }

    public static Output repriceOne(String cartId) {
        Output o = new Output();
        try {
            HttpRequest req = new HttpRequest();
            req.setEndpoint(URL.getOrgDomainUrl().toExternalForm() + '/services/apexrest/vlocity_cmt/v2/cpq/carts/' + EncodingUtil.urlEncode(cartId, 'UTF-8') + '/price?price=true');
            req.setMethod('GET');
            req.setTimeout(120000);
            req.setHeader('Authorization', 'Bearer ' + sessionId());
            HttpResponse r = new Http().send(req);
            o.success = r.getStatusCode() < 300;
            o.message = o.success ? 'Cart repriced.' : ('Pricing failed: ' + r.getStatusCode() + ' ' + r.getBody().left(300));
        } catch (Exception e) {
            o.success = false;
            o.message = 'Pricing failed: ' + e.getMessage();
        }
        return o;
    }

    @TestVisible static String sessionId() {
        if (Test.isRunningTest()) return 'TEST';
        String s = Page.BYTP_ApiSession.getContent().toString().trim();
        return String.isBlank(s) ? UserInfo.getSessionId() : s;
    }
}
