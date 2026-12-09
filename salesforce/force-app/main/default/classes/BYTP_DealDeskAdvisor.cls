/**
 * Deal desk review of a quote: instead of approve / reject, reasons on margin by profile, the guardrails and past deals,
 * and proposes the best counter-offer:
 *   A  approve as is when every profile stays above the profile margin floor and the deal above the deal floor
 *   B  counter: the highest discount per profile that keeps the floors (customer price gap shown)
 *   C  term trade: keep the requested price with a longer commitment (phone subsidies spread, contract value up)
 * Benchmark: discounts and margins of the deals Bouygues already accepted.
 */
public with sharing class BYTP_DealDeskAdvisor {
    public static final Decimal PROFILE_MARGIN_FLOOR = 20;   // % – no profile below this
    public class Input {
        @InvocableVariable(label='Quote ID' required=true) public String quoteId;
        @InvocableVariable(label='Longer term months' description='Commitment to test for the term trade, default 48') public Integer altTermMonths;
    }
    public class Output {
        @InvocableVariable(label='Review') public String result;
        @InvocableVariable(label='Recommendation' description='approve, counter or term') public String recommendation;
    }
    @InvocableMethod(label='BYTP Deal Desk Review' description='Reviews a quote for the deal desk: margin by profile against the guardrails, benchmark with accepted deals, and a recommended counter-offer (highest safe profile price adjustment or a longer commitment).')
    public static List<Output> run(List<Input> inputs) {
        List<Output> res = new List<Output>();
        for (Input i : inputs) res.add(review(i.quoteId, i.altTermMonths == null ? 48 : i.altTermMonths));
        return res;
    }
    public static Output review(Id quoteId, Integer altTerm) {
        Map<String, Object> k = BYTP_Deal.kpis(quoteId);
        Decimal deal = (Decimal) k.get('margin'), mrr = (Decimal) k.get('monthly');
        List<String> rows = new List<String>(), counter = new List<String>(), breaches = new List<String>();
        Decimal counterMrr = 0, costTotal = 0, termNet = 0, termMrr = 0, gap = 0;
        Integer term = 36;
        for (Object o : (List<Object>) k.get('profiles')) {
            Map<String, Object> p = (Map<String, Object>) o;
            String name = (String) p.get('profile');
            Decimal monthly = (Decimal) p.get('monthly'), disc = nz((Decimal) p.get('discount')), margin = nz((Decimal) p.get('margin')), subsidy = nz((Decimal) p.get('subsidy'));
            term = (Integer) p.get('termMonths');
            Decimal listMonthly = disc >= 100 ? monthly : monthly / (1 - disc / 100);
            Decimal cost = monthly - monthly * margin / 100;                  // network cost + subsidy per month
            Decimal subsidyMonthly = term == 0 ? 0 : subsidy / term;
            costTotal += cost;
            // highest discount keeping the profile margin floor
            Decimal maxDisc = listMonthly == 0 ? 0 : Math.max(0, 100 * (1 - cost / (listMonthly * (1 - PROFILE_MARGIN_FLOOR / 100)))).setScale(1);
            Decimal safe = Math.min(disc, Math.floor(maxDisc));
            Decimal cm = listMonthly * (1 - safe / 100);
            counterMrr += cm;
            if (safe < disc) { counter.add(name + ' price adjustment ' + disc + ' % → ' + safe + ' %'); gap += cm - monthly; }
            if (margin < PROFILE_MARGIN_FLOOR) breaches.add(name + ' margin ' + margin + ' %');
            // term trade: same price, subsidy spread over the longer term
            Decimal altCost = cost - subsidyMonthly + (altTerm == 0 ? 0 : subsidy / altTerm);
            termNet += monthly - altCost; termMrr += monthly;
            rows.add(name + ': price adjustment ' + disc + ' %, margin ' + margin + ' %' + (disc > BYTP_Deal.APPROVAL_DISCOUNT ? ' (above the ' + BYTP_Deal.APPROVAL_DISCOUNT + ' % seller authority)' : '') + ', highest safe price adjustment ' + maxDisc + ' %');
        }
        Decimal counterMargin = counterMrr == 0 ? 0 : ((counterMrr - costTotal) / counterMrr * 100).setScale(1);
        Decimal termMargin = termMrr == 0 ? 0 : (termNet / termMrr * 100).setScale(1);
        // benchmark: accepted Bouygues deals
        AggregateResult b = [SELECT COUNT(Id) n, AVG(BYTP_Max_Profile_Discount__c) d, AVG(BYTP_Deal_Margin__c) m FROM Quote
            WHERE Status = 'Accepted' AND BYTP_Deal_Margin__c != null AND Id != :quoteId];
        Integer bn = (Integer) b.get('n');
        String bench = bn == 0 ? 'No accepted deal to compare with yet.'
            : 'Benchmark: ' + bn + ' accepted deal(s) averaged ' + ((Decimal) b.get('d')).setScale(1) + ' % highest profile price adjustment and ' + ((Decimal) b.get('m')).setScale(1) + ' % margin.';
        Output out = new Output();
        String reco;
        if (breaches.isEmpty() && deal >= BYTP_Deal.MARGIN_FLOOR) {
            out.recommendation = 'approve';
            reco = 'Recommendation: approve. Every profile stays above the ' + PROFILE_MARGIN_FLOOR + ' % floor and the deal margin (' + deal + ' %) is above ' + BYTP_Deal.MARGIN_FLOOR + ' %.'
                + (termMargin > deal ? ' To protect it further, ask for ' + altTerm + ' months instead of ' + term + ': margin ' + deal + ' % → ' + termMargin + ' % at the same monthly price.' : '');
        } else if (termMargin >= BYTP_Deal.MARGIN_FLOOR && termMargin - deal >= 2) {
            out.recommendation = 'term';
            reco = 'Recommendation: keep the customer price and ask for ' + altTerm + ' months instead of ' + term + ' (phone subsidies spread over a longer term): deal margin ' + deal + ' % → ' + termMargin + ' %.'
                + (counter.isEmpty() ? '' : ' If the customer refuses, counter with: ' + String.join(counter, ', ') + ' (margin ' + counterMargin + ' %, +€' + gap.setScale(2) + '/month).');
        } else {
            out.recommendation = 'counter';
            reco = 'Recommendation: counter with ' + (counter.isEmpty() ? 'the same price adjustments and a longer term' : String.join(counter, ', ')) + ': deal margin ' + deal + ' % → ' + counterMargin + ' %, the customer pays €' + gap.setScale(2) + '/month more than requested.';
        }
        out.result = 'Deal desk review – €' + mrr + '/month, deal margin ' + deal + ' %.\n- ' + String.join(rows, '\n- ')
            + (breaches.isEmpty() ? '' : '\nBelow the ' + PROFILE_MARGIN_FLOOR + ' % profile floor: ' + String.join(breaches, ', ') + '.')
            + '\n' + bench + '\n' + reco;
        return out;
    }
    static Decimal nz(Decimal d) { return d == null ? 0 : d; }
}
