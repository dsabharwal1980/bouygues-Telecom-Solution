/** Agent action: profitability KPIs per profile (margin, ARPU, contract value, phone subsidy payback) and approval need. */
public with sharing class BYTP_DealKpis {
    public class Input { @InvocableVariable(label='Quote ID' required=true) public String quoteId; }
    public class Output {
        @InvocableVariable public String summary;
        @InvocableVariable public String kpisJson;
        @InvocableVariable public Boolean approvalRequired;
    }
    public static Map<String, Object> compute(Id quoteId) {
        Map<String, Object> k = BYTP_Deal.kpis(quoteId);
        update new Quote(Id = quoteId, BYTP_Deal_Margin__c = (Decimal) k.get('margin'), BYTP_Max_Profile_Discount__c = (Decimal) k.get('maxDiscount'),
            BYTP_Contract_Value__c = (Decimal) k.get('contractValue'), BYTP_KPI_Summary__c = JSON.serialize(k).left(32000),
            BYTP_Approval_Status__c = (Boolean) k.get('approvalRequired') ? 'Required' : 'Not required');
        return k;
    }
    @InvocableMethod(label='BYTP Deal KPIs' description='Computes profitability per profile and whether deal desk approval is needed.')
    public static List<Output> run(List<Input> inputs) {
        List<Output> res = new List<Output>();
        for (Input i : inputs) {
            Map<String, Object> k = compute(i.quoteId);
            Output o = new Output();
            o.kpisJson = JSON.serialize(k);
            o.approvalRequired = (Boolean) k.get('approvalRequired');
            List<String> lines = new List<String>();
            for (Object r : (List<Object>) k.get('profiles')) {
                Map<String, Object> m = (Map<String, Object>) r;
                String qty = m.get('profile') == 'Site Pro' ? m.get('sites') + ' site(s)' : ((Decimal) m.get('lines')).intValue() + ' lines';
                lines.add(m.get('profile') + ': ' + qty + ', €' + m.get('monthly') + '/month, price adjustment ' + m.get('discount') + ' %, margin ' + m.get('margin') + ' %');
            }
            o.summary = String.join(lines, '\n') + '\nDeal: €' + k.get('monthly') + '/month, contract value €' + k.get('contractValue') + ', margin ' + k.get('margin')
                + ' %. ' + ((Boolean) k.get('approvalRequired') ? 'Deal desk approval required because ' + String.join((List<String>) k.get('approvalReasons'), ' and ') + '. ' : 'No approval needed. ') + k.get('rules');
            res.add(o);
        }
        return res;
    }
}
