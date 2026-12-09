/**
 * Agent action: applies a profile template (standard Apply Quote or Order Template) and places the new lines either on a
 * profile group with N slots (standard Create Group) or on a site. Run "BYTP Reprice Cart" afterwards.
 */
public with sharing class BYTP_PlaceProfileTemplate {
    public class Input {
        @InvocableVariable(label='Quote ID' required=true) public String quoteId;
        @InvocableVariable(label='Template name' description='For example Profil Technicien or Profil Site Pro' required=true) public String templateName;
        @InvocableVariable(label='Profile group name' description='Directeur, Commercial, Technicien or Bureau (mobile profiles)') public String profileName;
        @InvocableVariable(label='Number of lines (slots)' description='Expected number of subscribers for the profile') public Integer slots;
        @InvocableVariable(label='Site name' description='Paris La Défense, Lyon or Marseille (fixed Site Pro offers)') public String siteName;
    }
    public class Output {
        @InvocableVariable public String result;
        @InvocableVariable public String groupId;
    }
    @InvocableMethod(label='BYTP Place Profile Template' description='Applies a profile template to a profile group with slots or to a site.')
    public static List<Output> place(List<Input> inputs) {
        List<Output> res = new List<Output>();
        for (Input i : inputs) res.add(placeOne(i));
        return res;
    }

    static Output placeOne(Input i) {
        Output o = new Output();
        List<vlocity_cmt__SalesConfigTemplate__c> t = [SELECT Id, Name FROM vlocity_cmt__SalesConfigTemplate__c WHERE Name = :i.templateName AND vlocity_cmt__Status__c = 'Approved' LIMIT 1];
        if (t.isEmpty()) { o.result = 'No approved template named "' + i.templateName + '".'; return o; }
        if (String.isBlank(i.profileName) && String.isNotBlank(i.siteName) && findSite(i.quoteId, i.siteName) == null) {
            o.result = 'No site matching "' + i.siteName + '" on the quote. Sites: ' + siteNames(i.quoteId); return o;
        }
        Set<Id> before = new Map<Id, QuoteLineItem>([SELECT Id FROM QuoteLineItem WHERE QuoteId = :i.quoteId]).keySet();
        BYTP_Ootb.call('SalesConfigTemplateApplyInvocable', new Map<String, Object>{ 'templateId' => t[0].Id, 'cartId' => i.quoteId, 'pricing' => false, 'validation' => false });
        List<QuoteLineItem> fresh = [SELECT Id, vlocity_cmt__ParentItemId__c, vlocity_cmt__RootItemId__c FROM QuoteLineItem WHERE QuoteId = :i.quoteId AND Id NOT IN :before];
        return placeLines(i, fresh, o);
    }

    /** Finds a site (quote member) by name, city, street or the site's service account name. */
    public static vlocity_cmt__QuoteMember__c findSite(Id quoteId, String siteName) {
        String k = '%' + siteName + '%';
        List<vlocity_cmt__QuoteMember__c> m = [SELECT Id, Name, vlocity_cmt__City__c, vlocity_cmt__ServiceAccountId__r.Name FROM vlocity_cmt__QuoteMember__c
            WHERE vlocity_cmt__QuoteId__c = :quoteId AND (Name LIKE :k OR vlocity_cmt__City__c LIKE :k OR vlocity_cmt__StreetAddress__c LIKE :k OR vlocity_cmt__ServiceAccountId__r.Name LIKE :k) LIMIT 1];
        return m.isEmpty() ? null : m[0];
    }
    public static String siteLabel(vlocity_cmt__QuoteMember__c m) {
        return m.vlocity_cmt__ServiceAccountId__r != null ? m.vlocity_cmt__ServiceAccountId__r.Name.substringAfter('– ').trim() : m.Name;
    }
    static String siteNames(Id quoteId) {
        List<String> n = new List<String>();
        for (vlocity_cmt__QuoteMember__c m : [SELECT Name, vlocity_cmt__ServiceAccountId__r.Name FROM vlocity_cmt__QuoteMember__c WHERE vlocity_cmt__QuoteId__c = :quoteId]) n.add(siteLabel(m));
        return String.join(n, ', ');
    }

    @TestVisible static Output placeLines(Input i, List<QuoteLineItem> fresh, Output o) {
        if (fresh.isEmpty()) { o.result = 'The template added no lines.'; return o; }
        List<QuoteLineItem> upd = new List<QuoteLineItem>();
        if (String.isNotBlank(i.profileName)) {
            Integer n = i.slots == null || i.slots < 1 ? 1 : i.slots;
            List<vlocity_cmt__QuoteGroup__c> g = [SELECT Id FROM vlocity_cmt__QuoteGroup__c WHERE vlocity_cmt__QuoteId__c = :i.quoteId AND Name = :i.profileName LIMIT 1];
            Id gid;
            if (g.isEmpty()) {
                Map<String, Object> out = BYTP_Ootb.call('B2BCmexCreateGroupInvocable', new Map<String, Object>{ 'quoteId' => i.quoteId, 'groupName' => i.profileName,
                    'memberType' => 'SubscriberAccount', 'expectedMembersCount' => n, 'checkAsyncJobStatus' => false });
                SObject qg = (SObject) out.get('quoteGroup');
                gid = qg == null ? null : qg.Id;
                if (gid == null) gid = [SELECT Id FROM vlocity_cmt__QuoteGroup__c WHERE vlocity_cmt__QuoteId__c = :i.quoteId AND Name = :i.profileName LIMIT 1].Id;
            } else {
                gid = g[0].Id;
                update new vlocity_cmt__QuoteGroup__c(Id = gid, vlocity_cmt__ExpectedMemberCount__c = n);
            }
            o.groupId = gid;
            for (QuoteLineItem l : fresh) if (l.vlocity_cmt__ParentItemId__c == null) upd.add(new QuoteLineItem(Id = l.Id, vlocity_cmt__QuoteGroupId__c = gid, Quantity = n));
            update upd;
            o.result = i.templateName + ' placed on profile group ' + i.profileName + ' with ' + n + ' lines.';
        } else if (String.isNotBlank(i.siteName)) {
            vlocity_cmt__QuoteMember__c m = findSite(i.quoteId, i.siteName);
            if (m == null) { o.result = 'No site named "' + i.siteName + '" on the quote.'; return o; }
            for (QuoteLineItem l : fresh) upd.add(new QuoteLineItem(Id = l.Id, vlocity_cmt__QuoteMemberId__c = m.Id));
            update upd;
            o.result = i.templateName + ' placed on site ' + siteLabel(m) + ' (' + upd.size() + ' lines).';
        } else {
            o.result = i.templateName + ' added to the quote.';
        }
        return o;
    }
}
