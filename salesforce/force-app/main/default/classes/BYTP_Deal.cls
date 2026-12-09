/**
 * Bouygues demo – deal logic shared by the agent actions: profiles on an enterprise quote, profile discount,
 * profitability KPIs and the framework contract. A "profile" is a quote group (Directeur, Commercial, ...) or,
 * for fixed offers, the "Site Pro" lines on the sites.
 * Cost assumptions are illustrative until Bouygues shares its own profitability rules.
 */
public with sharing class BYTP_Deal {

    public static final Decimal APPROVAL_DISCOUNT = 7;   // % – a profile discount above this needs approval
    public static final Decimal MARGIN_FLOOR = 30;       // % – a deal margin below this needs approval

    /** Network cost per line per month (illustrative). */
    public static final Map<String, Decimal> NETWORK_COST = new Map<String, Decimal>{
        'BYTP_MOB_PLAN_5GO' => 2.5, 'BYTP_MOB_PLAN_50GO' => 6, 'BYTP_MOB_PLAN_100GO' => 8, 'BYTP_MOB_PLAN_ILLIMITE' => 12,
        'BYTP_MOB_PLAN_MONDE' => 18, 'BYTP_MOB_SE_5GO' => 2, 'BYTP_MOB_SE_120GO' => 4, 'BYTP_MOB_SE_200GO' => 5 };
    /** Purchase cost of a smartphone (illustrative). */
    public static final Map<String, Decimal> DEVICE_COST = new Map<String, Decimal>{
        'BYTP_HS_IPHONE18PRO' => 1050, 'BYTP_HS_IPHONE17PRO' => 950, 'BYTP_HS_IPHONE17' => 720,
        'BYTP_HS_GS26EE' => 600, 'BYTP_HS_GS25ULTRA' => 980, 'BYTP_HS_PIXEL10A' => 300 };
    public static final Decimal FIXED_COST_RATIO = 0.45;  // fixed offers: cost = 45 % of revenue (illustrative)

    public class Profile {
        public String name;
        public Id groupId;
        public List<Id> rootIds = new List<Id>();
        public List<Id> planIds = new List<Id>();
        public Decimal lines = 0;
        public Set<Id> siteIds = new Set<Id>();   // Site Pro: one site per quote member
        public Decimal monthly = 0;
        public Decimal oneTime = 0;
        public Integer termMonths = 0;
        public String planCode;
        public String phoneCode;
        public Decimal discount = 0;
        // KPIs
        public Decimal monthlyCost = 0;
        public Decimal subsidy = 0;
        public Decimal margin = 0;
        public Decimal arpu = 0;
        public Decimal contractValue = 0;
        public Decimal paybackMonths = 0;
    }

    static Integer months(String term) {
        if (term == null) return 0;
        if (term.startsWith('1 ')) return 12;
        if (term.startsWith('2 ')) return 24;
        if (term.startsWith('3 ')) return 36;
        return 1;
    }

    static String termOf(String json) {
        if (String.isBlank(json)) return null;
        try {
            Object v = ((Map<String, Object>) System.JSON.deserializeUntyped(json)).get('VEPC_ATTR_CONTRACT_TERM');
            return v == null ? null : String.valueOf(v);
        } catch (Exception e) { return null; }
    }

    /** Reads the profiles of a quote (groups + Site Pro lines). */
    public static List<Profile> profiles(Id quoteId) {
        Map<Id, vlocity_cmt__QuoteGroup__c> groups = new Map<Id, vlocity_cmt__QuoteGroup__c>(
            [SELECT Id, Name FROM vlocity_cmt__QuoteGroup__c WHERE vlocity_cmt__QuoteId__c = :quoteId]);
        List<QuoteLineItem> all = [SELECT Id, Quantity, Product2.ProductCode, vlocity_cmt__QuoteGroupId__c, vlocity_cmt__ParentItemId__c,
                vlocity_cmt__RootItemId__c, vlocity_cmt__AssetReferenceId__c, vlocity_cmt__RecurringTotal__c, vlocity_cmt__OneTimeTotal__c,
                vlocity_cmt__EffectiveRecurringTotal__c, vlocity_cmt__EffectiveOneTimeTotal__c,
                vlocity_cmt__RecurringManualDiscount__c, vlocity_cmt__AttributeSelectedValues__c, vlocity_cmt__QuoteMemberId__c
            FROM QuoteLineItem WHERE QuoteId = :quoteId AND Product2.ProductCode LIKE 'BYTP_%'];
        Map<String, List<QuoteLineItem>> byRoot = new Map<String, List<QuoteLineItem>>();
        for (QuoteLineItem l : all) {
            String r = l.vlocity_cmt__RootItemId__c;
            if (!byRoot.containsKey(r)) byRoot.put(r, new List<QuoteLineItem>());
            byRoot.get(r).add(l);
        }
        Map<String, Profile> out = new Map<String, Profile>();
        for (QuoteLineItem root : all) {
            if (root.vlocity_cmt__ParentItemId__c != null) continue;
            String key;
            if (root.vlocity_cmt__QuoteGroupId__c != null && groups.containsKey(root.vlocity_cmt__QuoteGroupId__c)) key = groups.get(root.vlocity_cmt__QuoteGroupId__c).Name;
            else if (root.Product2.ProductCode.startsWith('BYTP_FIX_')) key = 'Site Pro';
            else key = 'Other';
            Profile p = out.get(key);
            if (p == null) { p = new Profile(); p.name = key; p.groupId = root.vlocity_cmt__QuoteGroupId__c; out.put(key, p); }
            p.rootIds.add(root.Id);
            if (!key.equals('Site Pro')) p.lines += root.Quantity == null ? 1 : root.Quantity;
            else if (root.vlocity_cmt__QuoteMemberId__c != null) p.siteIds.add(root.vlocity_cmt__QuoteMemberId__c);
            p.monthly += nz(root.vlocity_cmt__RecurringTotal__c);
            p.oneTime += nz(root.vlocity_cmt__OneTimeTotal__c);
            for (QuoteLineItem c : byRoot.containsKey(root.vlocity_cmt__RootItemId__c) ? byRoot.get(root.vlocity_cmt__RootItemId__c) : new List<QuoteLineItem>()) {
                String code = c.Product2.ProductCode;
                if (code.startsWith('BYTP_MOB_PLAN_') || code.startsWith('BYTP_MOB_SE_')) {
                    p.planIds.add(c.Id); p.planCode = code; p.discount = nz(c.vlocity_cmt__RecurringManualDiscount__c);
                    p.termMonths = Math.max(p.termMonths, months(termOf(c.vlocity_cmt__AttributeSelectedValues__c)));
                }
                if (code.startsWith('BYTP_HS_')) p.phoneCode = code;
                if (code.startsWith('BYTP_FIX_') && p.termMonths == 0) p.termMonths = 36;
            }
        }
        return out.values();
    }

    static Decimal nz(Decimal d) { return d == null ? 0 : d; }
    static Date minDate(Date a, Date b) { return b == null || a < b ? a : b; }

    /** Profitability per profile and for the deal. */
    public static Map<String, Object> kpis(Id quoteId) {
        List<Profile> ps = profiles(quoteId);
        Decimal mrr = 0, cost = 0, subsidyMonthly = 0, tcv = 0, maxDisc = 0;
        List<Object> rows = new List<Object>();
        for (Profile p : ps) {
            Integer term = p.termMonths == 0 ? 12 : p.termMonths;
            if (p.name == 'Site Pro') p.monthlyCost = p.monthly * FIXED_COST_RATIO;
            else p.monthlyCost = (NETWORK_COST.containsKey(p.planCode) ? NETWORK_COST.get(p.planCode) : 5) * p.lines;
            Decimal devicePaid = p.lines == 0 ? 0 : p.oneTime / p.lines;
            p.subsidy = p.phoneCode == null ? 0 : Math.max(0, DEVICE_COST.get(p.phoneCode) - (devicePaid - 10)) * p.lines;
            Decimal monthlyNet = p.monthly - p.monthlyCost - p.subsidy / term;
            p.margin = p.monthly == 0 ? 0 : (monthlyNet / p.monthly * 100).setScale(1);
            p.arpu = p.lines == 0 ? p.monthly : (p.monthly / p.lines).setScale(2);
            p.contractValue = (p.monthly * term + p.oneTime).setScale(0);
            p.paybackMonths = p.subsidy == 0 || (p.monthly - p.monthlyCost) <= 0 ? 0 : (p.subsidy / (p.monthly - p.monthlyCost)).setScale(1);
            mrr += p.monthly; cost += p.monthlyCost; subsidyMonthly += p.subsidy / term; tcv += p.contractValue; maxDisc = Math.max(maxDisc, p.discount);
            rows.add(new Map<String, Object>{ 'profile' => p.name, 'lines' => p.lines, 'sites' => p.siteIds.size(), 'monthly' => p.monthly.setScale(2), 'oneTime' => p.oneTime.setScale(2),
                'termMonths' => term, 'discount' => p.discount, 'arpu' => p.arpu, 'margin' => p.margin, 'contractValue' => p.contractValue,
                'subsidy' => p.subsidy.setScale(0), 'paybackMonths' => p.paybackMonths, 'plan' => p.planCode, 'phone' => p.phoneCode });
        }
        Decimal margin = mrr == 0 ? 0 : ((mrr - cost - subsidyMonthly) / mrr * 100).setScale(1);
        Boolean approval = maxDisc > APPROVAL_DISCOUNT || margin < MARGIN_FLOOR;
        List<String> reasons = new List<String>();
        for (Profile p : ps) if (p.discount > APPROVAL_DISCOUNT) reasons.add('the ' + p.name + ' price adjustment of ' + p.discount.setScale(1) + ' % is above the ' + APPROVAL_DISCOUNT + ' % seller authority');
        if (margin < MARGIN_FLOOR) reasons.add('deal margin ' + margin + ' % is below the ' + MARGIN_FLOOR + ' % floor');
        return new Map<String, Object>{ 'profiles' => rows, 'monthly' => mrr.setScale(2), 'contractValue' => tcv, 'margin' => margin,
            'maxDiscount' => maxDisc, 'approvalRequired' => approval, 'approvalReasons' => reasons,
            'rules' => 'Rule: deal desk approval when any profile price adjustment is above ' + APPROVAL_DISCOUNT + ' % or the overall deal margin is below ' + MARGIN_FLOOR + ' %.' };
    }

    /** Sets the deal discount (%) on the plan lines of a profile. Pricing must run afterwards (BYTP_CartPricing). */
    public static Integer setDiscount(Id quoteId, String profileName, Decimal pct) {
        List<QuoteLineItem> upd = new List<QuoteLineItem>();
        for (Profile p : profiles(quoteId)) {
            if (p.name.equalsIgnoreCase(profileName)) for (Id i : p.planIds) upd.add(new QuoteLineItem(Id = i, vlocity_cmt__RecurringManualDiscount__c = pct));
        }
        update upd;
        return upd.size();
    }

    /** Creates the framework contract: one contract group per profile, one contract line per profile line. */
    public static Id createContract(Id quoteId) {
        Quote q = [SELECT Id, Name, AccountId, OpportunityId, vlocity_cmt__PriceListId__c FROM Quote WHERE Id = :quoteId];
        List<Profile> ps = profiles(quoteId);
        Integer term = 0;
        for (Profile p : ps) term = Math.max(term, p.termMonths);
        if (term == 0) term = 36;
        Contract c = new Contract(AccountId = q.AccountId, Status = 'Draft', StartDate = Date.today(), ContractTerm = term,
            vlocity_cmt__QuoteId__c = q.Id, vlocity_cmt__OpportunityId__c = q.OpportunityId, vlocity_cmt__PriceListId__c = q.vlocity_cmt__PriceListId__c,
            vlocity_cmt__IsFrameContract__c = true, Description = 'Framework contract from ' + q.Name);
        insert c;
        Date contractEnd = [SELECT EndDate FROM Contract WHERE Id = :c.Id].EndDate;
        Map<Id, QuoteLineItem> roots = new Map<Id, QuoteLineItem>([SELECT Id, Product2Id, Product2.Name, PricebookEntryId, Quantity, vlocity_cmt__RecurringTotal__c,
                vlocity_cmt__OneTimeTotal__c, vlocity_cmt__AttributeSelectedValues__c FROM QuoteLineItem WHERE QuoteId = :quoteId AND vlocity_cmt__ParentItemId__c = null]);
        List<vlocity_cmt__ContractGroup__c> cgs = new List<vlocity_cmt__ContractGroup__c>();
        Map<String, vlocity_cmt__ContractGroup__c> cgByName = new Map<String, vlocity_cmt__ContractGroup__c>();
        for (Profile p : ps) {
            vlocity_cmt__ContractGroup__c g = new vlocity_cmt__ContractGroup__c(Name = p.name, vlocity_cmt__ContractId__c = c.Id, vlocity_cmt__QuoteGroupId__c = p.groupId);
            cgs.add(g); cgByName.put(p.name, g);
        }
        insert cgs;
        List<vlocity_cmt__ContractLineItem__c> clis = new List<vlocity_cmt__ContractLineItem__c>();
        for (Profile p : ps) {
            Integer pterm = p.termMonths == 0 ? term : p.termMonths;
            for (Id rid : p.rootIds) {
                QuoteLineItem r = roots.get(rid);
                if (r == null) continue;
                Decimal qty = r.Quantity == null ? 1 : r.Quantity;
                clis.add(new vlocity_cmt__ContractLineItem__c(vlocity_cmt__ContractId__c = c.Id, vlocity_cmt__ContractGroupId__c = cgByName.get(p.name).Id,
                    vlocity_cmt__Product2Id__c = r.Product2Id, vlocity_cmt__PricebookEntryId__c = String.valueOf(r.PricebookEntryId), Name = (p.name + ' – ' + r.Product2.Name).left(80), vlocity_cmt__Quantity__c = qty,
                    vlocity_cmt__RecurringCharge__c = (nz(r.vlocity_cmt__RecurringTotal__c) / qty).setScale(2),
                    vlocity_cmt__RecurringTotal__c = nz(r.vlocity_cmt__RecurringTotal__c), vlocity_cmt__RecurringManualDiscount__c = p.discount,
                    vlocity_cmt__OneTimeCharge__c = (nz(r.vlocity_cmt__OneTimeTotal__c) / qty).setScale(2), vlocity_cmt__OneTimeTotal__c = nz(r.vlocity_cmt__OneTimeTotal__c),
                    vlocity_cmt__EffectiveStartDate__c = Datetime.newInstance(c.StartDate, Time.newInstance(0, 0, 0, 0)),
                    vlocity_cmt__EffectiveEndDate__c = Datetime.newInstance(minDate(c.StartDate.addMonths(pterm).addDays(-1), contractEnd), Time.newInstance(0, 0, 0, 0)),
                    vlocity_cmt__QuoteLineItem__c = r.Id, vlocity_cmt__AttributeSelectedValues__c = r.vlocity_cmt__AttributeSelectedValues__c));
            }
        }
        insert clis;
        return c.Id;
    }
}
