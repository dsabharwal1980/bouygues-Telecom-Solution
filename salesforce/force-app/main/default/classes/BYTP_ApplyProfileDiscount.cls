/** Agent action: apply a deal discount (%) to one profile of an enterprise quote, (re-price afterwards with BYTP Reprice Cart). */
public with sharing class BYTP_ApplyProfileDiscount {
    public class Input {
        @InvocableVariable(label='Quote ID' required=true) public String quoteId;
        @InvocableVariable(label='Profile name' description='Directeur, Commercial, Technicien, Bureau or Site Pro' required=true) public String profileName;
        @InvocableVariable(label='Discount percent' description='Deal discount on the monthly price, for example 10' required=true) public Decimal discountPercent;
    }
    public class Output {
        @InvocableVariable public String result;
        @InvocableVariable public String kpisJson;
        @InvocableVariable public String quoteId;
    }
    @InvocableMethod(label='BYTP Apply Profile Discount' description='Sets a deal discount on a profile; reprice the quote afterwards.')
    public static List<Output> apply(List<Input> inputs) {
        List<Output> res = new List<Output>();
        for (Input i : inputs) {
            Output o = new Output(); o.quoteId = i.quoteId;
            Integer n = BYTP_Deal.setDiscount(i.quoteId, i.profileName, i.discountPercent);
            if (n == 0) { o.result = 'No profile named "' + i.profileName + '" on this quote.'; res.add(o); continue; }
            o.result = i.discountPercent + ' % set on ' + i.profileName + '. Repricing and KPIs follow.';
            res.add(o);
        }
        return res;
    }
}
