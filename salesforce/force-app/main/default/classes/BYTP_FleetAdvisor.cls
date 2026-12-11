/**
 * Fleet right-sizing advisor. Reads the usage snapshot of every mobile line (3 months, from billing) against the framework
 * contract profiles and returns ranked, priced recommendations:
 *   move    heavy users of a profile who pay out-of-bundle charges -> the next profile up, or a package change for the whole profile
 *   roaming users roaming outside Europe on a Europe-only profile -> Directeur (Monde)
 *   release lines with no traffic for 60+ days -> suspend
 *   downsize light users of a profile -> a smaller profile (customer saving, Bouygues retention view)
 * Seats left in the target profile are checked; a shortfall is covered by a seat amendment.
 * Used by the Bouygues Pro portal, the Assistant Bouygues Pro and the Bouygues Deal Agent (account review).
 */
public without sharing class BYTP_FleetAdvisor {
    public static final Map<String, Decimal> ALLOWANCE = new Map<String, Decimal>{ 'BYTP_MOB_BNDL_MONDE' => 200, 'BYTP_MOB_BNDL_100GO' => 100, 'BYTP_MOB_BNDL_50GO' => 50, 'BYTP_MOB_PLAN_5GO' => 5 };
    static final Map<String, String> UP = new Map<String, String>{ 'Bureau' => 'Technicien', 'Technicien' => 'Commercial', 'Commercial' => 'Directeur' };
    static final Map<String, String> DOWN = new Map<String, String>{ 'Commercial' => 'Technicien', 'Technicien' => 'Bureau' };   // Directeur users keep worldwide cover

    public class Insight {
        @AuraEnabled public String key;
        @AuraEnabled public String kind;            // move | upgrade | roaming | release | downsize
        @AuraEnabled public String profile;
        @AuraEnabled public String targetProfile;
        @AuraEnabled public String title;
        @AuraEnabled public String finding;
        @AuraEnabled public String recommendation;
        @AuraEnabled public String sellerView;
        @AuraEnabled public Integer lines = 0;
        @AuraEnabled public Integer seatShortfall = 0;
        @AuraEnabled public Decimal monthlyImpact = 0;   // customer bill change per month (negative = saving)
        @AuraEnabled public Decimal revenueImpact = 0;   // Bouygues monthly revenue change
        @AuraEnabled public Decimal removedCharges = 0;  // out-of-bundle charges that disappear
        @AuraEnabled public String actionLabel;
        @AuraEnabled public List<String> sample = new List<String>();
        public List<Id> assetIds = new List<Id>();
    }
    public class Report {
        @AuraEnabled public String company;
        @AuraEnabled public Integer lines = 0;
        @AuraEnabled public Decimal outOfBundle = 0;
        @AuraEnabled public Decimal potentialSaving = 0;
        @AuraEnabled public List<Insight> insights = new List<Insight>();
        @AuraEnabled public String summary;
        @AuraEnabled public List<Pending> inProgress = new List<Pending>();
    }
    /** A change request already raised (by the advisor or the customer) and not completed: its lines are not recommended again. */
    public class Pending {
        @AuraEnabled public String caseNumber; @AuraEnabled public String title; @AuraEnabled public Integer lines = 0; @AuraEnabled public String status;
    }
    /** Lines covered by change requests that are awaiting approval or approved but not yet completed (last 30 days). */
    @TestVisible static Set<Id> pendingAssets(Id acc, Report rep) {
        Set<Id> res = new Set<Id>();
        Map<Case, List<Id>> idsByCase = new Map<Case, List<Id>>();
        Set<Id> all = new Set<Id>();
        for (Case c : [SELECT Id, CaseNumber, Subject, Description, IsClosed FROM Case WHERE AccountId = :acc AND Subject LIKE 'MACD – %' AND CreatedDate = LAST_N_DAYS:30 ORDER BY CreatedDate DESC]) {
            if (c.Description != null && c.Description.contains('rejected by')) continue;
            List<Id> ids = BYTP_Macd.assetIds(c);
            if (ids.isEmpty()) continue;
            idsByCase.put(c, ids); all.addAll(ids);
        }
        Set<Id> stillActive = new Set<Id>();
        for (Asset a : [SELECT Id FROM Asset WHERE Id IN :all AND (vlocity_cmt__ProvisioningStatus__c = null OR vlocity_cmt__ProvisioningStatus__c NOT IN ('Disconnected', 'Deleted'))]) stillActive.add(a.Id);
        for (Case c : idsByCase.keySet()) {
            String type = BYTP_Macd.changeType(c);
            Boolean ends = type == 'Change profile' || type == 'Change package' || type == 'Disconnect';
            List<Id> open = new List<Id>();
            for (Id x : idsByCase.get(c)) if (!c.IsClosed || (ends && stillActive.contains(x))) open.add(x);
            if (open.isEmpty()) continue;
            res.addAll(open);
            Pending pd = new Pending(); pd.caseNumber = c.CaseNumber; pd.title = c.Subject.removeStart('MACD – '); pd.lines = open.size();
            pd.status = c.IsClosed ? 'Approved – being applied' : 'Awaiting Bouygues approval';
            rep.inProgress.add(pd);
        }
        return res;
    }
    class U { Id id; String who; Decimal gb; Decimal over; Decimal eur; Decimal world; Date last; }

    public static Report analyse(Id acc) {
        Report rep = new Report();
        rep.company = [SELECT Name FROM Account WHERE Id = :acc].Name;
        Map<String, BYTP_Portal.Profile> byName = new Map<String, BYTP_Portal.Profile>();
        Map<Id, String> profileByProduct = new Map<Id, String>();
        for (BYTP_Portal.Profile p : BYTP_Portal.profiles(acc)) if (BYTP_Portal.MOBILE.contains(p.name)) { byName.put(p.name, p); for (Id x : p.products) profileByProduct.put(x, p.name); }
        Map<String, List<U>> users = new Map<String, List<U>>();
        for (String n : byName.keySet()) users.put(n, new List<U>());
        Set<Id> pending = pendingAssets(acc, rep);
        for (Asset a : [SELECT Id, Product2Id, vlocity_cmt__ServiceAccountId__r.Name, BYTP_Avg_Data_GB__c, BYTP_Months_Over_Allowance__c, BYTP_Overage_EUR__c,
                BYTP_Roaming_Days_World__c, BYTP_Last_Usage_Date__c, vlocity_cmt__ProvisioningStatus__c FROM Asset WHERE AccountId = :acc AND vlocity_cmt__ParentItemId__c = null
                AND Product2Id IN :profileByProduct.keySet() AND Status NOT IN ('Obsolete', 'Registered') AND BYTP_Avg_Data_GB__c != null ORDER BY BYTP_Overage_EUR__c DESC NULLS LAST, Id LIMIT 5000]) {
            if (a.vlocity_cmt__ProvisioningStatus__c == 'Suspended' || a.vlocity_cmt__ProvisioningStatus__c == 'Disconnected' || a.vlocity_cmt__ProvisioningStatus__c == 'Deleted') continue;
            if (pending.contains(a.Id)) continue;   // already covered by a change request in progress
            U u = new U(); u.id = a.Id; u.who = a.vlocity_cmt__ServiceAccountId__r == null ? 'Line' : a.vlocity_cmt__ServiceAccountId__r.Name;
            u.gb = nz(a.BYTP_Avg_Data_GB__c); u.over = nz(a.BYTP_Months_Over_Allowance__c); u.eur = nz(a.BYTP_Overage_EUR__c); u.world = nz(a.BYTP_Roaming_Days_World__c); u.last = a.BYTP_Last_Usage_Date__c;
            users.get(profileByProduct.get(a.Product2Id)).add(u);
            rep.lines++; rep.outOfBundle += u.eur;
        }
        if (rep.lines == 0) {   // no contract or no active lines yet (e.g. a new customer before its first order)
            rep.summary = 'No active lines to analyse yet for ' + rep.company + '. The advisor starts once lines are active and their usage is available.';
            return rep;
        }
        Map<String, Integer> free = new Map<String, Integer>();
        for (BYTP_Portal.Profile p : byName.values()) free.put(p.name, p.left == null ? 0 : p.left.intValue());
        Map<String, List<U>> heavyBy = new Map<String, List<U>>(), worldBy = new Map<String, List<U>>(), idleBy = new Map<String, List<U>>(), lightBy = new Map<String, List<U>>();
        for (String n : byName.keySet()) {
            heavyBy.put(n, new List<U>()); worldBy.put(n, new List<U>()); idleBy.put(n, new List<U>()); lightBy.put(n, new List<U>());
            for (U u : users.get(n)) {
                if (u.last == null || u.last < Date.today().addDays(-60)) idleBy.get(n).add(u);
                else if (n != 'Directeur' && u.world > 0 && u.eur > 0) worldBy.get(n).add(u);
                else if (u.over >= 2) heavyBy.get(n).add(u);
                else if (DOWN.containsKey(n) && u.over == 0 && u.world == 0 && byName.containsKey(DOWN.get(n)) && u.gb < 0.25 * ALLOWANCE.get(byName.get(DOWN.get(n)).productCode)) lightBy.get(n).add(u);
            }
        }
        List<String> order = new List<String>();
        for (String n : new List<String>{ 'Commercial', 'Technicien', 'Bureau', 'Directeur' }) if (byName.containsKey(n)) order.add(n);   // only the customer's profiles
        // seats of the target profiles go first to users with roaming bills, then to users over their data allowance
        for (String n : order) if (!worldBy.get(n).isEmpty() && byName.containsKey('Directeur')) rep.insights.add(roaming(byName.get(n), byName.get('Directeur'), worldBy.get(n), free));
        for (String n : order) if (!heavyBy.get(n).isEmpty() && UP.containsKey(n) && byName.containsKey(UP.get(n)))
            rep.insights.add(moveOrUpgrade(byName.get(n), byName.get(UP.get(n)), heavyBy.get(n), users.get(n).size(), ALLOWANCE.containsKey(byName.get(n).productCode) ? ALLOWANCE.get(byName.get(n).productCode) : 0, free));
        for (String n : order) if (!idleBy.get(n).isEmpty()) rep.insights.add(release(byName.get(n), idleBy.get(n)));
        for (String n : order) if (lightBy.get(n).size() >= 5) rep.insights.add(downsize(byName.get(n), byName.get(DOWN.get(n)), lightBy.get(n)));
        List<Insight> ranked = new List<Insight>();
        while (!rep.insights.isEmpty()) {
            Integer best = 0;
            for (Integer i = 1; i < rep.insights.size(); i++) if (score(rep.insights[i]) > score(rep.insights[best])) best = i;
            ranked.add(rep.insights.remove(best));
        }
        rep.insights = ranked;
        Decimal renewal = 0;
        for (Insight i : ranked) {
            i.key = i.kind + '-' + i.profile;
            if (i.kind == 'downsize') renewal -= i.monthlyImpact;
            else if (i.monthlyImpact < 0) rep.potentialSaving -= i.monthlyImpact;
        }
        rep.outOfBundle = rep.outOfBundle.setScale(2); rep.potentialSaving = rep.potentialSaving.setScale(2);
        rep.summary = rep.lines + ' active lines analysed over the last 3 months: €' + fmt(rep.outOfBundle) + '/month of out-of-bundle charges. '
            + ranked.size() + ' recommendation(s): about €' + fmt(rep.potentialSaving) + '/month saved now' + (renewal > 0 ? ' and €' + fmt(renewal.setScale(2)) + '/month more by rebalancing the contract at renewal' : '') + '.';
        if (!rep.inProgress.isEmpty()) {
            Integer pl = 0; for (Pending pd : rep.inProgress) pl += pd.lines;
            rep.summary += ' ' + rep.inProgress.size() + ' change request(s) in progress cover ' + pl + ' line(s); they are not counted again.';
        }
        return rep;
    }
    static Decimal score(Insight i) { return i.kind == 'downsize' ? -i.monthlyImpact / 10 : i.removedCharges - i.monthlyImpact; }

    static Insight moveOrUpgrade(BYTP_Portal.Profile p, BYTP_Portal.Profile t, List<U> heavy, Integer total, Decimal planGb, Map<String, Integer> seats) {
        Insight i = base('move', p, heavy);
        Decimal overage = sum(heavy), avg = avgGb(heavy), delta = t.price - p.price;
        i.removedCharges = overage;
        Decimal moveNet = (heavy.size() * delta - overage).setScale(2);
        Decimal pct = total == 0 ? 0 : (100.0 * heavy.size() / total).setScale(0);
        // alternative: change the package of the whole profile (content amendment)
        Decimal pkgNet;
        String pkgName;
        for (BYTP_Upgrade.Option o : BYTP_Upgrade.options(p)) if (o.packageName == t.name) { pkgName = o.packageName; pkgNet = (total * (o.indicativePrice - p.price) - overage).setScale(2); }
        i.finding = heavy.size() + ' of ' + total + ' ' + p.name + ' users (' + pct + ' %) used more than the ' + planGb.intValue() + ' Go allowance in at least 2 of the last 3 months (average ' + avg + ' Go) and pay €' + fmt(overage) + '/month out of bundle.';
        Boolean wholeProfile = pkgNet != null && pkgNet < moveNet;
        if (wholeProfile) {
            i.kind = 'upgrade'; i.targetProfile = t.name;
            i.monthlyImpact = pkgNet;
            i.recommendation = 'Move the whole ' + p.name + ' profile to the ' + pkgName + ' package: ' + signed(pkgNet) + '/month for all ' + total + ' users, cheaper than moving users one by one (' + signed(moveNet) + ').';
            i.actionLabel = 'Request the package change';
        } else {
            i.targetProfile = t.name; i.monthlyImpact = moveNet;
            Integer free = seats.get(t.name);
            i.seatShortfall = Math.max(0, heavy.size() - free);
            seats.put(t.name, Math.max(0, free - heavy.size()));
            i.recommendation = 'Move these ' + heavy.size() + ' users to the ' + t.name + ' profile (€' + fmt(t.price) + ' instead of €' + fmt(p.price) + '): ' + signed(moveNet) + '/month and no more bill shock.'
                + (pkgNet == null ? '' : ' Changing the package of all ' + total + ' ' + p.name + ' users would cost ' + signed(pkgNet) + '/month, so moving only the heavy users is better.')
                + (i.seatShortfall == 0 ? ' ' + t.name + ' has ' + free + ' seats left' + (free == t.left ? '' : ' after the other moves') + ', enough for all of them.' : ' ' + t.name + ' has only ' + free + ' seats left' + (free == t.left ? '' : ' after the other moves') + ': move ' + free + ' now and add ' + i.seatShortfall + ' seats with a short amendment at the contract price.');
            i.actionLabel = 'Request the profile change';
        }
        i.title = (wholeProfile ? 'Upgrade the ' + p.name + ' package' : 'Move ' + heavy.size() + ' heavy ' + p.name + ' users to ' + t.name);
        i.revenueImpact = i.monthlyImpact;
        i.sellerView = (i.monthlyImpact < 0 ? 'Bouygues revenue ' + signed(i.revenueImpact) + '/month, but it removes recurring bill complaints and protects the renewal' : 'Upsell of ' + signed(i.revenueImpact) + '/month')
            + (i.seatShortfall > 0 ? ' plus a seat amendment of ' + i.seatShortfall + ' ' + t.name + ' lines.' : '.');
        return i;
    }
    static Insight roaming(BYTP_Portal.Profile p, BYTP_Portal.Profile d, List<U> w, Map<String, Integer> seats) {
        Insight i = base('roaming', p, w);
        Decimal overage = sum(w), days = 0;
        for (U u : w) days += u.world;
        Decimal net = (w.size() * (d.price - p.price) - overage).setScale(2);
        i.targetProfile = 'Directeur'; i.monthlyImpact = net; i.revenueImpact = net;
        Integer free = seats.get('Directeur');
        i.seatShortfall = Math.max(0, w.size() - free);
        seats.put('Directeur', Math.max(0, free - w.size()));
        i.removedCharges = overage;
        i.title = w.size() + ' ' + p.name + ' users roam outside Europe';
        i.finding = w.size() + ' ' + p.name + ' users roamed ' + days.intValue() + ' days outside Europe in 3 months and pay €' + fmt(overage) + '/month in roaming charges; ' + p.name + ' only covers France and Europe.';
        i.recommendation = 'Move them to the Directeur profile (Forfait Pro 5G Monde, calls and data worldwide): ' + signed(net) + '/month' + (Math.abs(net) < 0.15 * overage ? ', roughly cost-neutral' : '')
            + ', with no unpredictable roaming bills.' + (i.seatShortfall == 0 ? '' : ' Directeur has ' + free + ' seats left: ' + i.seatShortfall + ' more seats need a short amendment.');
        i.sellerView = 'Revenue ' + signed(net) + '/month; turns volatile roaming charges into a predictable premium plan.';
        i.actionLabel = 'Request the profile change';
        return i;
    }
    static Insight release(BYTP_Portal.Profile p, List<U> idle) {
        Insight i = base('release', p, idle);
        Decimal save = (idle.size() * p.price).setScale(2);
        i.monthlyImpact = -save; i.revenueImpact = -save;
        i.title = idle.size() + ' unused ' + p.name + ' line(s)';
        i.finding = idle.size() + ' ' + p.name + ' line(s) had no calls, SMS or data for more than 60 days.';
        i.recommendation = 'Suspend them (or reassign them to new joiners) to save €' + fmt(save) + '/month; the seats stay in your contract.';
        i.sellerView = 'Revenue at risk €' + fmt(save) + '/month: propose reassigning these seats to new joiners instead of terminating.';
        i.actionLabel = 'Request suspension';
        return i;
    }
    static Insight downsize(BYTP_Portal.Profile p, BYTP_Portal.Profile t, List<U> light) {
        Insight i = base('downsize', p, light);
        Decimal save = (light.size() * (p.price - t.price)).setScale(2);
        i.targetProfile = t.name; i.monthlyImpact = -save; i.revenueImpact = -save;
        i.title = 'Rebalance ' + light.size() + ' ' + p.name + ' seats at renewal';
        i.finding = light.size() + ' ' + p.name + ' users used less than ' + (0.25 * ALLOWANCE.get(t.productCode)).intValue() + ' Go a month for 3 months (average ' + avgGb(light) + ' Go).';
        i.recommendation = 'At the next contract amendment or renewal, move ' + light.size() + ' seats from ' + p.name + ' (€' + fmt(p.price) + ') to ' + t.name + ' (€' + fmt(t.price) + ') to save €' + fmt(save)
            + '/month. Keep on ' + p.name + ' the users who need its smartphone or 100 Go.';
        i.sellerView = 'Retention view: €' + fmt(save) + '/month at risk if a competitor right-sizes this fleet first. Offer the rebalance proactively in the renewal to protect the contract.';
        i.actionLabel = 'Ask my account manager';
        return i;
    }
    static Insight base(String kind, BYTP_Portal.Profile p, List<U> us) {
        Insight i = new Insight(); i.kind = kind; i.profile = p.name; i.lines = us.size();
        for (U u : us) { i.assetIds.add(u.id); if (i.sample.size() < 5) i.sample.add(u.who + ' (' + u.gb + ' Go' + (u.eur > 0 ? ', €' + fmt(u.eur) + ' extra' : '') + ')'); }
        return i;
    }

    /** Acts on a recommendation: one change request for the lines concerned (back office applies it as ESM change orders),
     *  the package change (content amendment) or the seat amendment for a shortfall. */
    public static BYTP_Portal.ChangeResult act(Id acc, String key, String requestedBy) {
        BYTP_Portal.ChangeResult r = new BYTP_Portal.ChangeResult();
        Insight it;
        for (Insight i : analyse(acc).insights) if (i.key == key || (key != null && i.title.equalsIgnoreCase(key))) it = i;
        if (it == null) { r.message = 'This recommendation is no longer current. Ask for a fresh fleet review.'; return r; }
        if (it.kind == 'upgrade') {
            BYTP_Upgrade.Result u = BYTP_Upgrade.requestUpgrade(acc, it.profile, it.targetProfile, requestedBy);
            r.ok = u.ok; r.message = u.message; r.caseNumber = u.quoteNumber == null ? null : 'Quote ' + u.quoteNumber; r.linesAffected = it.lines;
            return r;
        }
        if (it.kind == 'downsize') {
            Case cr = new Case(AccountId = acc, Type = 'Question', Origin = 'Web', Status = 'New', Priority = 'Medium',
                Subject = ('Contract review – ' + it.title).left(255),
                Description = ('Request from the Bouygues Pro fleet advisor' + (String.isBlank(requestedBy) ? '' : ' by ' + requestedBy) + '.\nWhy: ' + it.finding + '\nRecommendation: ' + it.recommendation).left(32000));
            insert cr;
            r.ok = true; r.linesAffected = it.lines; r.caseNumber = [SELECT CaseNumber FROM Case WHERE Id = :cr.Id].CaseNumber;
            r.message = 'Request ' + r.caseNumber + ' sent to your Bouygues account manager to rebalance ' + it.lines + ' ' + it.profile + ' seats to ' + it.targetProfile + ' at the next amendment or renewal.';
            return r;
        }
        String change = it.kind == 'release' ? 'Suspend' : 'Change profile';
        List<String> d = new List<String>();
        Map<Id, Asset> as2 = new Map<Id, Asset>([SELECT Id, vlocity_cmt__ServiceAccountId__r.Name, Name, BYTP_Avg_Data_GB__c, BYTP_Overage_EUR__c FROM Asset WHERE Id IN :it.assetIds]);
        for (Id x : it.assetIds) { Asset a = as2.get(x); d.add('- ' + (a.vlocity_cmt__ServiceAccountId__r == null ? a.Name : a.vlocity_cmt__ServiceAccountId__r.Name) + ' (' + it.profile + ', ' + a.Name + ', ' + nz(a.BYTP_Avg_Data_GB__c) + ' Go/month)'); }
        Case c = new Case(AccountId = acc, Type = 'Question', Origin = 'Web', Status = 'New', Priority = it.lines > 10 ? 'High' : 'Medium',
            Subject = ('MACD – ' + change + ' – ' + it.lines + ' lines ' + it.profile + (it.targetProfile == null ? '' : ' → ' + it.targetProfile) + ' (fleet advisor)').left(255),
            Description = ('Change requested from the Bouygues Pro fleet advisor' + (String.isBlank(requestedBy) ? '' : ' by ' + requestedBy) + ': ' + change
                + (it.targetProfile == null ? '' : ' to profile ' + it.targetProfile) + '.\nWhy: ' + it.finding + '\nRecommendation: ' + it.recommendation
                + '\nLines (' + it.lines + '):\n' + String.join(d, '\n') + '\n' + BYTP_Macd.ASSET_TAG + String.join(it.assetIds, ',')).left(32000));
        insert c;
        r.ok = true; r.linesAffected = it.lines; r.caseNumber = [SELECT CaseNumber FROM Case WHERE Id = :c.Id].CaseNumber;
        r.message = 'Change request ' + r.caseNumber + ' created: ' + change.toLowerCase() + ' for ' + it.lines + ' ' + it.profile + ' line(s)' + (it.targetProfile == null ? '' : ' to ' + it.targetProfile) + '.';
        if (it.seatShortfall > 0 && it.targetProfile != null) {
            BYTP_Portal.AmendmentResult a = BYTP_Portal.requestAmendment(acc, it.targetProfile, it.seatShortfall, requestedBy);
            r.message += a.ok ? ' Amendment quote ' + a.quoteNumber + ' adds the ' + it.seatShortfall + ' missing ' + it.targetProfile + ' seats.' : ' ' + a.message;
        }
        r.message += ' Bouygues confirms and applies it.';
        return r;
    }

    // ---------- helpers ----------
    static Decimal sum(List<U> us) { Decimal s = 0; for (U u : us) s += u.eur; return s.setScale(2); }
    static Decimal avgGb(List<U> us) { Decimal s = 0; for (U u : us) s += u.gb; return us.isEmpty() ? 0 : (s / us.size()).setScale(1); }
    static Decimal nz(Decimal d) { return d == null ? 0 : d; }
    public static String fmt(Decimal d) { return d == null ? '0' : String.valueOf(d.setScale(2)); }
    static String signed(Decimal d) { return (d < 0 ? '−€' + fmt(-d) : '+€' + fmt(d)); }
    public static String text(Report r, Boolean seller) {
        List<String> t = new List<String>{ r.summary };
        for (Pending pd : r.inProgress) t.add('In progress (do not recommend again): change request ' + pd.caseNumber + ' – ' + pd.title + ' – ' + pd.lines + ' line(s), ' + pd.status + '.');
        Integer n = 1;
        for (Insight i : r.insights) t.add((n++) + '. [key ' + i.key + '] ' + i.title + ': ' + i.finding + ' ' + (seller ? 'Bouygues view: ' + i.sellerView + ' Customer view: ' : '') + i.recommendation);
        return String.join(t, '\n');
    }
}
