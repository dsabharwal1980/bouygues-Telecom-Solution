/** Agent action: apply a deal discount (%) to one profile of an enterprise quote, (re-price afterwards with BYTP Reprice Cart). */
public with sharing class BYTP_ApplyProfileDiscount {
    public class Input {
        @InvocableVariable(label='Quote ID' required=true) public String quoteId;
        @InvocableVariable(label='Profile name' description='Directeur, Commercial, Technicien, Bureau or Site Pro' required=true) public String profileName;
        @InvocableVariable(label='Price adjustment percent' description='Profile price adjustment: percent off the monthly plan price of this profile only, for example 10' required=true) public Decimal discountPercent;
    }
    public class Output {
        @InvocableVariable public String result;
        @InvocableVariable public String kpisJson;
        @InvocableVariable public String quoteId;
    }
    @InvocableMethod(label='BYTP Apply Profile Price Adjustment' description='Sets a profile price adjustment (percent off the monthly plan price, on the lines of one profile group only – not a quote or product discount); reprice the quote afterwards.')
    public static List<Output> apply(List<Input> inputs) {
        List<Output> res = new List<Output>();
        for (Input i : inputs) {
            Output o = new Output(); o.quoteId = i.quoteId;
            Integer n = BYTP_Deal.setDiscount(i.quoteId, i.profileName, i.discountPercent);
            if (n == 0) { o.result = 'No profile named "' + i.profileName + '" on this quote.'; res.add(o); continue; }
            o.result = 'Profile price adjustment of ' + i.discountPercent + ' % set on the ' + i.profileName + ' monthly plan price (' + i.profileName + ' lines only; other profiles, phones and options unchanged). Repricing and KPIs follow.';
            res.add(o);
        }
        return res;
    }
}
