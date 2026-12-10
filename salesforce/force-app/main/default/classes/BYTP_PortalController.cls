/** Bouygues Pro portal controller (LWC). The company is the logged-in admin's account (demo: Groupe Horizon). */
public without sharing class BYTP_PortalController {
    static Id acc() { return BYTP_Portal.accountId(null, null); }
    @AuraEnabled(cacheable=false)
    public static Map<String, Object> home() {
        Id a = acc();
        Account ac = [SELECT Name FROM Account WHERE Id = :a];
        Contract c = BYTP_Portal.activeContract(a);
        List<BYTP_Portal.Profile> ps = BYTP_Portal.profiles(a);
        Decimal lines = 0, monthly = 0, left = 0;
        for (BYTP_Portal.Profile p : ps) if (BYTP_Portal.MOBILE.contains(p.name)) { lines += p.active; monthly += p.active * p.price; left += p.left; }
        for (BYTP_Portal.Profile p : ps) if (!BYTP_Portal.MOBILE.contains(p.name)) monthly += p.price;
        List<User> u = [SELECT Name, ContactId, Contact.Title FROM User WHERE Id = :UserInfo.getUserId()];
        return new Map<String, Object>{ 'company' => ac.Name, 'contractNumber' => c == null ? null : c.ContractNumber, 'contractStart' => c == null ? null : c.StartDate,
            'contractEnd' => c == null ? null : c.EndDate, 'contactId' => u[0].ContactId, 'profiles' => ps, 'activeLines' => lines, 'monthly' => monthly.setScale(2), 'linesLeft' => left,
            'orders' => BYTP_Portal.orders(a, 5), 'changes' => changes(5), 'userName' => u[0].Name == 'Alex Morgan' || u[0].Name == null ? 'Sophie Durand' : u[0].Name };
    }
    @AuraEnabled public static List<BYTP_Portal.Line> lines(String search, String profileName, Integer max) { return BYTP_Portal.lines(acc(), search, profileName, max == null ? 200 : max); }
    @AuraEnabled public static List<BYTP_Portal.OrderInfo> orders() { return BYTP_Portal.orders(acc(), 50); }
    @AuraEnabled public static List<Map<String, Object>> changes(Integer max) {
        List<Map<String, Object>> res = new List<Map<String, Object>>();
        for (Case c : [SELECT CaseNumber, Subject, Status, IsClosed, Priority, CreatedDate, Description FROM Case WHERE AccountId = :acc() AND Subject LIKE 'MACD%' ORDER BY CreatedDate DESC LIMIT :(max == null ? 50 : max)]) {
            String d = BYTP_ChangeApproval.decisionOf(c);
            String st = d == 'Rejected' ? 'Rejected' : d == 'Approved' ? (c.Description != null && c.Description.contains(BYTP_Macd.APPLIED_TAG) ? 'Done' : 'Approved') : 'Awaiting Bouygues approval';
            res.add(new Map<String, Object>{ 'caseNumber' => c.CaseNumber, 'subject' => c.Subject.removeStart('MACD – '), 'status' => st, 'priority' => c.Priority, 'created' => c.CreatedDate.format('yyyy-MM-dd HH:mm'), 'details' => c.Description });
        }
        for (Quote q : [SELECT QuoteNumber, Name, Status, CreatedDate FROM Quote WHERE Opportunity.AccountId = :acc() AND ContractId != null AND Name LIKE '%Avenant%' ORDER BY CreatedDate DESC LIMIT 5])
            res.add(new Map<String, Object>{ 'caseNumber' => 'Quote ' + q.QuoteNumber, 'subject' => q.Name, 'status' => q.Status, 'priority' => 'Amendment', 'created' => q.CreatedDate.format('yyyy-MM-dd HH:mm') });
        return res;
    }
    @AuraEnabled public static List<Map<String, Object>> sites() {
        Map<Id, Map<String, Object>> bySite = new Map<Id, Map<String, Object>>();
        for (Asset s : [SELECT Name, Product2.ProductCode, vlocity_cmt__ServiceAccountId__c, vlocity_cmt__ServiceAccountId__r.Name, vlocity_cmt__ServiceAccountId__r.ShippingStreet,
                vlocity_cmt__ServiceAccountId__r.ShippingCity, vlocity_cmt__EffectiveRecurringTotal__c FROM Asset WHERE AccountId = :acc() AND Product2.ProductCode LIKE 'BYTP_FIX_%' AND vlocity_cmt__ServiceAccountId__c != null]) {
            Map<String, Object> m = bySite.get(s.vlocity_cmt__ServiceAccountId__c);
            if (m == null) { m = new Map<String, Object>{ 'name' => s.vlocity_cmt__ServiceAccountId__r.Name, 'street' => s.vlocity_cmt__ServiceAccountId__r.ShippingStreet, 'city' => s.vlocity_cmt__ServiceAccountId__r.ShippingCity, 'services' => new List<String>(), 'monthly' => 0 }; bySite.put(s.vlocity_cmt__ServiceAccountId__c, m); }
            ((List<String>) m.get('services')).add(s.Name);
            m.put('monthly', (Decimal) m.get('monthly') + (s.vlocity_cmt__EffectiveRecurringTotal__c == null ? 0 : s.vlocity_cmt__EffectiveRecurringTotal__c));
        }
        if (bySite.isEmpty()) for (Account s : [SELECT Name, ShippingStreet, ShippingCity FROM Account WHERE ParentId = :acc() AND RecordType.DeveloperName = 'Service' AND Name LIKE '%–%' LIMIT 10])
            bySite.put(s.Id, new Map<String, Object>{ 'name' => s.Name, 'street' => s.ShippingStreet, 'city' => s.ShippingCity, 'services' => new List<String>{ 'Accès fibre garantie', 'Internet', 'VPN MPLS', 'BSIP' }, 'monthly' => 69.89 });
        return bySite.values();
    }
    @AuraEnabled public static BYTP_Portal.OrderResult orderLines(String profileName, String subscribersJson) {
        return BYTP_Portal.orderLines(acc(), profileName, BYTP_PortalCards.parseSubscribers(subscribersJson));
    }
    @AuraEnabled public static BYTP_Portal.AmendmentResult requestAmendment(String profileName, Integer extraLines) {
        return BYTP_Portal.requestAmendment(acc(), profileName, extraLines, [SELECT Name FROM User WHERE Id = :UserInfo.getUserId()].Name);
    }
    @AuraEnabled public static BYTP_FleetAdvisor.Report fleetReview() { return BYTP_FleetAdvisor.analyse(acc()); }
    @AuraEnabled public static BYTP_Portal.ChangeResult actOnInsight(String key) { return BYTP_FleetAdvisor.act(acc(), key, [SELECT Name FROM User WHERE Id = :UserInfo.getUserId()].Name); }
    @AuraEnabled public static BYTP_OrderReview.Review reviewOrder(String profileName, String subscribersJson) {
        return BYTP_OrderReview.review(acc(), profileName, BYTP_PortalCards.parseSubscribers(subscribersJson));
    }
    @AuraEnabled public static List<BYTP_Upgrade.Option> upgradeOptions(String profileName) { return BYTP_Upgrade.options(acc(), profileName); }
    @AuraEnabled public static BYTP_Upgrade.Result requestUpgrade(String profileName, String packageName, String scope) {
        return BYTP_Upgrade.requestUpgrade(acc(), profileName, packageName, [SELECT Name FROM User WHERE Id = :UserInfo.getUserId()].Name, scope);
    }
    @AuraEnabled public static BYTP_Portal.ChangeResult requestChange(String assetId, String profileName, String changeType, String newProfile, String details) {
        return BYTP_Portal.requestChange(acc(), assetId, profileName, changeType, newProfile, details);
    }
    @AuraEnabled public static BYTP_Portal.Check checkRio(String msisdn, String rio) { return BYTP_Portal.checkRio(msisdn, rio); }
}
