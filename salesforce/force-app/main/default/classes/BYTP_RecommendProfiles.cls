/**
 * Deal Agent action: turns the needs the agent understood from a customer email, tender or meeting notes into a priced
 * profile proposal, with the reasoning for each choice, the gaps to clarify and the discount the budget implies.
 * The agent extracts the head counts and constraints from the free text; this action applies the Bouygues catalog rules.
 */
public with sharing class BYTP_RecommendProfiles {
    public class Input {
        @InvocableVariable(label='Executives' description='Board members, directors, managers who need premium service') public Integer executives;
        @InvocableVariable(label='Sales staff' description='Sales people, account managers') public Integer salesStaff;
        @InvocableVariable(label='Field staff' description='Field technicians, engineers, maintenance, drivers') public Integer fieldStaff;
        @InvocableVariable(label='Office staff' description='Office, back office, accounting, HR, assistants') public Integer officeStaff;
        @InvocableVariable(label='Travel outside Europe' description='How many of these people travel regularly outside Europe (0 if not mentioned)') public Integer travelOutsideEurope;
        @InvocableVariable(label='Heavy data users' description='Field or office staff who need a lot of data (video, hotspot, large files) (0 if not mentioned)') public Integer heavyDataUsers;
        @InvocableVariable(label='Sites' description='Customer office sites needing fixed connectivity, comma separated cities') public String sites;
        @InvocableVariable(label='Monthly budget' description='Customer monthly budget in euros excluding VAT, if given') public Decimal monthlyBudget;
        @InvocableVariable(label='Commitment months' description='Contract duration in months, if given') public Integer termMonths;
        @InvocableVariable(label='Notes' description='The customer text, used to spot needs that are not covered') public String notes;
    }
    public class Output {
        @InvocableVariable(label='Recommendation') public String result;
        @InvocableVariable(label='Plan JSON' description='Profiles with line counts and sites, to build the quote') public String planJson;
        @InvocableVariable(label='Discount needed') public Decimal discountNeeded;
        @InvocableVariable(label='Approval likely') public Boolean approvalLikely;
    }
    @InvocableMethod(label='BYTP Recommend Profiles' description='Recommends the profile mix, line counts and Site Pro per site from the customer needs, explains each choice, prices it at list, computes the price adjustment the budget implies (percent below list) and lists what to clarify.')
    public static List<Output> run(List<Input> inputs) {
        List<Output> res = new List<Output>();
        for (Input i : inputs) res.add(recommend(i));
        return res;
    }
    public static Output recommend(Input i) {
        Integer exec = nz(i.executives), sales = nz(i.salesStaff), field = nz(i.fieldStaff), office = nz(i.officeStaff);
        Integer world = Math.min(nz(i.travelOutsideEurope), sales + field + office), heavy = nz(i.heavyDataUsers);
        Map<String, Decimal> price = listPrices();
        List<String> why = new List<String>(), ask = new List<String>();
        // travellers outside Europe -> Directeur (worldwide); taken from sales first, then field, then office
        Integer fromSales = Math.min(world, sales), fromField = Math.min(world - fromSales, field), fromOffice = world - fromSales - fromField;
        sales -= fromSales; field -= fromField; office -= fromOffice;
        // heavy data users among field/office staff -> Commercial (100 Go)
        Integer hField = Math.min(heavy, field), hOffice = Math.min(heavy - hField, office);
        field -= hField; office -= hOffice;
        Map<String, Integer> lines = new Map<String, Integer>{ 'Directeur' => exec + world, 'Commercial' => sales + hField + hOffice, 'Technicien' => field, 'Bureau' => office };
        if (exec > 0) why.add('Directeur ' + (exec + world) + ': ' + exec + ' executives' + (world > 0 ? ' + ' + world + ' people travelling outside Europe' : '') + ' – Forfait Pro 5G Monde covers calls and data worldwide with a premium iPhone.');
        else if (world > 0) why.add('Directeur ' + world + ': people travelling outside Europe – only Forfait Pro 5G Monde covers roaming worldwide.');
        if (lines.get('Commercial') > 0) why.add('Commercial ' + lines.get('Commercial') + ': ' + sales + ' sales staff' + (hField + hOffice > 0 ? ' + ' + (hField + hOffice) + ' heavy data users' : '') + ' – 100 Go with roaming in Europe included and a Samsung Galaxy.');
        if (field > 0) why.add('Technicien ' + field + ': field staff – 50 Go and a Google Pixel at a lower price; move users to Commercial later if they exceed 50 Go.');
        if (office > 0) why.add('Bureau ' + office + ': office staff – 5 Go SIM-only plan, they mostly work on Wi-Fi.');
        List<String> sites = new List<String>();
        if (String.isNotBlank(i.sites)) for (String s : i.sites.split('[,;/]| and | et ')) if (String.isNotBlank(s)) sites.add(s.trim());
        if (!sites.isEmpty()) why.add('Site Pro × ' + sites.size() + ' (' + String.join(sites, ', ') + '): guaranteed fibre access, Internet, VPN MPLS between sites and BSIP telephony; each fixed offer relies on the site Accès.');
        // gaps
        String n = i.notes == null ? '' : i.notes.toLowerCase();
        if (world == 0 && Pattern.compile('(outside europe|hors europe|international|worldwide|monde|usa|united states|asia|asie|afrique|africa|middle east|china|chine)').matcher(n).find())
            ask.add('The notes mention travel beyond Europe: how many people travel outside Europe? They need the Directeur profile (Monde) to avoid roaming bills.');
        if (heavy == 0 && Pattern.compile('(hotspot|partage de connexion|video|vidéo|tethering|large files|gros fichiers|4k|streaming|drone)').matcher(n).find())
            ask.add('Some users seem to need a lot of data: how many? Heavy users fit Commercial (100 Go) better than Technicien (50 Go).');
        if (sites.isEmpty() && Pattern.compile('(site|office|bureau|agence|agency|warehouse|entrepôt|usine|plant)').matcher(n).find()) ask.add('Which office sites need fixed connectivity (fibre, VPN, telephony)?');
        if (i.monthlyBudget == null) ask.add('What monthly budget does the customer have in mind?');
        if (i.termMonths == null) ask.add('What commitment does the customer accept? 36 months is the standard.');
        if (exec + sales + field + office + world == 0) ask.add('How many users in each role (executives, sales, field, office)?');
        // price
        Decimal listTotal = 0;
        List<Object> plan = new List<Object>();
        for (String p : new List<String>{ 'Directeur', 'Commercial', 'Technicien', 'Bureau' }) if (lines.get(p) > 0) {
            listTotal += lines.get(p) * nzd(price.get(p));
            plan.add(new Map<String, Object>{ 'templateName' => 'Profil ' + p, 'profileName' => p, 'slots' => lines.get(p) });
        }
        for (String s : sites) { listTotal += nzd(price.get('Site Pro')); plan.add(new Map<String, Object>{ 'templateName' => 'Profil Site Pro', 'siteName' => s }); }
        listTotal = listTotal.setScale(2);
        Output o = new Output();
        o.planJson = JSON.serialize(plan);
        String priceText = 'List price about €' + listTotal + '/month' + (i.termMonths == null ? '' : ' over ' + i.termMonths + ' months') + ' (volume tiers apply when the quote is priced).';
        if (i.monthlyBudget != null && listTotal > 0) {
            o.discountNeeded = Math.max(0, (100 * (1 - i.monthlyBudget / listTotal))).setScale(1);
            o.approvalLikely = o.discountNeeded > BYTP_Deal.APPROVAL_DISCOUNT;
            priceText += ' The budget of €' + i.monthlyBudget.setScale(0) + '/month means about ' + o.discountNeeded + ' % below list price'
                + (o.discountNeeded == 0 ? ': no price adjustment needed, €' + (i.monthlyBudget - listTotal).setScale(0) + '/month of headroom (room for premium phones or options).' : o.approvalLikely
                    ? ', above the ' + BYTP_Deal.APPROVAL_DISCOUNT + ' % seller authority: expect deal desk approval. Put the profile price adjustment where the margin is highest (Bureau, Directeur) rather than on every profile.'
                    : ', within seller authority.');
        }
        o.result = 'Recommended profiles:\n- ' + String.join(why, '\n- ') + '\n' + priceText + (ask.isEmpty() ? '' : '\nTo clarify with the customer:\n- ' + String.join(ask, '\n- '));
        return o;
    }
    /** Indicative list prices: the approved quote templates (Profil X) at one line. */
    public static Map<String, Decimal> listPrices() {
        Map<String, Decimal> m = new Map<String, Decimal>();
        for (vlocity_cmt__SalesConfigTemplate__c t : [SELECT Name, vlocity_cmt__TemplateQuoteId__r.vlocity_cmt__EffectiveRecurringTotal__c FROM vlocity_cmt__SalesConfigTemplate__c
                WHERE Name LIKE 'Profil %' AND vlocity_cmt__Status__c = 'Approved' AND vlocity_cmt__TemplateQuoteId__c != null])
            m.put(t.Name.removeStart('Profil ').trim(), nzd(t.vlocity_cmt__TemplateQuoteId__r.vlocity_cmt__EffectiveRecurringTotal__c));
        return m;
    }
    static Integer nz(Integer v) { return v == null || v < 0 ? 0 : v; }
    static Decimal nzd(Decimal v) { return v == null ? 0 : v; }
}
