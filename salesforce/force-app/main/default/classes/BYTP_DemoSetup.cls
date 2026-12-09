/**
 * Demo customers for the Bouygues journey: creates a customer (business, billing, sites with premises, admin and deputy,
 * employee directory), enables the portal login of its admin, and resets a customer after a run (removes the deal,
 * contract, orders, lines, change requests and customer templates; optionally frees the portal login for another customer).
 */
public without sharing class BYTP_DemoSetup {
    public class Site { public String city; public String street; public String postalCode; }
    public class Person { public String firstName; public String lastName; public String title; }
    public class Spec {
        public String name; public String industry; public Integer employees; public String phone; public String notes;
        public List<Site> sites = new List<Site>(); public Person admin; public Person deputy; public List<Person> directory = new List<Person>();
    }
    static Map<String, Id> rt() {
        Map<String, Id> m = new Map<String, Id>();
        for (RecordType r : [SELECT Id, DeveloperName FROM RecordType WHERE SobjectType = 'Account' AND DeveloperName IN ('Business', 'Billing', 'Service')]) m.put(r.DeveloperName, r.Id);
        return m;
    }
    public static String slug(String name) {
        String n = name.toLowerCase();
        Map<String, String> m = new Map<String, String>{ 'é' => 'e', 'è' => 'e', 'ê' => 'e', 'ë' => 'e', 'à' => 'a', 'â' => 'a', 'ç' => 'c', 'î' => 'i', 'ï' => 'i', 'ô' => 'o', 'ù' => 'u', 'û' => 'u', 'œ' => 'oe' };
        for (String k : m.keySet()) n = n.replace(k, m.get(k));
        return n.replaceAll('[^a-z0-9]+', '-').replaceAll('^-|-$', '');
    }

    /** Creates the customer; returns the business account Id (existing one if the name is already used). */
    public static Id createCustomer(Spec s) {
        List<Account> ex = [SELECT Id FROM Account WHERE Name = :s.name AND ParentId = null LIMIT 1];
        if (!ex.isEmpty()) return ex[0].Id;
        Map<String, Id> r = rt();
        Database.DMLOptions dml = new Database.DMLOptions(); dml.DuplicateRuleHeader.AllowSave = true;
        Site hq = s.sites.isEmpty() ? null : s.sites[0];
        Account biz = new Account(Name = s.name, RecordTypeId = r.get('Business'), Phone = s.phone, Industry = s.industry, NumberOfEmployees = s.employees,
            Description = s.notes, BillingStreet = hq == null ? null : hq.street, BillingCity = hq == null ? null : hq.city, BillingPostalCode = hq == null ? null : hq.postalCode,
            BillingCountry = 'France', vlocity_cmt__Status__c = 'Active');
        Database.insert(biz, dml);
        Database.insert(new Account(Name = s.name + ' – Facturation', ParentId = biz.Id, RecordTypeId = r.get('Billing'), BillingStreet = biz.BillingStreet,
            BillingCity = biz.BillingCity, BillingPostalCode = biz.BillingPostalCode, BillingCountry = 'France'), dml);
        for (Site x : s.sites) {
            vlocity_cmt__Premises__c pr = new vlocity_cmt__Premises__c(Name = x.city + ' – ' + x.street, vlocity_cmt__StreetAddress__c = x.street, vlocity_cmt__City__c = x.city,
                vlocity_cmt__PostalCode__c = x.postalCode, vlocity_cmt__Country__c = 'France');
            insert pr;
            Database.insert(new Account(Name = s.name + ' – ' + x.city, ParentId = biz.Id, RecordTypeId = r.get('Service'), ShippingStreet = x.street, ShippingCity = x.city,
                ShippingPostalCode = x.postalCode, ShippingCountry = 'France', vlocity_cmt__PremisesId__c = pr.Id), dml);
        }
        String dom = slug(s.name) + '.bytpdemo.com';
        List<Contact> cs = new List<Contact>();
        for (Person p : new List<Person>{ s.admin, s.deputy }) if (p != null)
            cs.add(new Contact(AccountId = biz.Id, FirstName = p.firstName, LastName = p.lastName, Title = p.title, Email = (slug(p.firstName) + '.' + slug(p.lastName) + '@' + dom)));
        for (Person p : s.directory)
            cs.add(new Contact(AccountId = biz.Id, FirstName = p.firstName, LastName = p.lastName, Title = p.title, Email = (slug(p.firstName) + '.' + slug(p.lastName) + '@' + dom),
                Description = s.name + ' employee directory (demo)'));
        Database.insert(cs, dml);
        biz.IsPartner = true; update biz;
        return biz.Id;
    }

    /** Portal login for a customer contact, with the same licences and permission sets as an existing portal admin. */
    public static Id enablePortalUser(Id contactId, Id templateUserId) {
        List<User> ex = [SELECT Id, IsActive FROM User WHERE ContactId = :contactId LIMIT 1];
        if (!ex.isEmpty()) { if (!ex[0].IsActive) update new User(Id = ex[0].Id, IsActive = true); copyAccess(templateUserId, ex[0].Id); return ex[0].Id; }
        Contact c = [SELECT FirstName, LastName, Email, Account.Name FROM Contact WHERE Id = :contactId];
        User m = [SELECT ProfileId, TimeZoneSidKey, LocaleSidKey, EmailEncodingKey, LanguageLocaleKey FROM User WHERE Id = :templateUserId];
        String alias = (slug(c.FirstName).left(1) + slug(c.LastName).replace('-', '')).left(8);
        User u = new User(ContactId = contactId, ProfileId = m.ProfileId, FirstName = c.FirstName, LastName = c.LastName, Alias = alias, Email = c.Email, Username = c.Email,
            CommunityNickname = (slug(c.FirstName) + '.' + slug(c.LastName) + '.' + slug(c.Account.Name)).left(40), TimeZoneSidKey = m.TimeZoneSidKey, LocaleSidKey = m.LocaleSidKey,
            EmailEncodingKey = m.EmailEncodingKey, LanguageLocaleKey = m.LanguageLocaleKey);
        Database.DMLOptions o = new Database.DMLOptions(); o.EmailHeader.triggerUserEmail = false; u.setOptions(o);
        insert u;
        copyAccess(templateUserId, u.Id);
        return u.Id;
    }
    @TestVisible static void copyAccess(Id fromUser, Id toUser) {
        Set<Id> haveL = new Set<Id>(), haveP = new Set<Id>();
        for (PermissionSetLicenseAssign a : [SELECT PermissionSetLicenseId FROM PermissionSetLicenseAssign WHERE AssigneeId = :toUser]) haveL.add(a.PermissionSetLicenseId);
        for (PermissionSetAssignment a : [SELECT PermissionSetId FROM PermissionSetAssignment WHERE AssigneeId = :toUser]) haveP.add(a.PermissionSetId);
        List<PermissionSetLicenseAssign> la = new List<PermissionSetLicenseAssign>();
        for (PermissionSetLicenseAssign a : [SELECT PermissionSetLicenseId FROM PermissionSetLicenseAssign WHERE AssigneeId = :fromUser])
            if (!haveL.contains(a.PermissionSetLicenseId)) la.add(new PermissionSetLicenseAssign(AssigneeId = toUser, PermissionSetLicenseId = a.PermissionSetLicenseId));
        if (!la.isEmpty()) insert la;
        List<PermissionSetAssignment> pa = new List<PermissionSetAssignment>();
        for (PermissionSetAssignment a : [SELECT PermissionSetId FROM PermissionSetAssignment WHERE AssigneeId = :fromUser AND PermissionSet.IsOwnedByProfile = false])
            if (!haveP.contains(a.PermissionSetId)) pa.add(new PermissionSetAssignment(AssigneeId = toUser, PermissionSetId = a.PermissionSetId));
        if (!pa.isEmpty()) insert pa;
    }

    /** After a demo run: removes the customer's deal, contract, orders, lines, change requests and customer templates.
     *  Sites, billing account and contacts stay. releasePortal = true deactivates its portal users and frees their licences. */
    public static String resetCustomer(Id acc, Boolean releasePortal) {
        Account a = [SELECT Name FROM Account WHERE Id = :acc];
        Set<Id> keep = new Set<Id>{ acc };
        for (Account x : [SELECT Id FROM Account WHERE ParentId = :acc AND (Name LIKE :(a.Name + ' – %'))]) keep.add(x.Id);
        Set<Id> subs = new Set<Id>();
        for (Account x : [SELECT Id FROM Account WHERE ParentId = :acc AND Id NOT IN :keep]) subs.add(x.Id);
        Set<Id> accs = new Set<Id>(keep); accs.addAll(subs);
        Integer n = 0;
        List<vlocity_cmt__SalesConfigTemplate__c> tpl = [SELECT Id FROM vlocity_cmt__SalesConfigTemplate__c WHERE BYTP_Account__c = :acc];
        if (!tpl.isEmpty()) {
            delete [SELECT Id FROM vlocity_cmt__SalesConfigTemplateTagLink__c WHERE vlocity_cmt__SalesConfigTemplateId__c IN :tpl];
            for (vlocity_cmt__SalesConfigTemplate__c t : tpl) t.vlocity_cmt__Status__c = 'Obsolete';
            update tpl; n += tpl.size();
        }
        List<Case> cs = [SELECT Id FROM Case WHERE AccountId IN :accs]; n += cs.size(); delete cs;
        List<Asset> ch = [SELECT Id FROM Asset WHERE AccountId IN :accs AND vlocity_cmt__ParentItemId__c != null]; n += ch.size(); delete ch;
        List<Asset> roots = [SELECT Id FROM Asset WHERE AccountId IN :accs]; n += roots.size(); delete roots;
        List<Order> os = [SELECT Id, Status FROM Order WHERE AccountId IN :accs];
        for (Order o : os) if (o.Status != 'Draft') o.Status = 'Draft';
        Database.update(os, false); n += os.size(); Database.delete(os, false);
        List<Contract> ks = [SELECT Id FROM Contract WHERE AccountId = :acc];
        if (!ks.isEmpty()) {
            List<vlocity_cmt__ContractLineItem__c> cl = [SELECT Id FROM vlocity_cmt__ContractLineItem__c WHERE vlocity_cmt__ContractId__c IN :ks];
            Database.delete(cl, false); Database.delete([SELECT Id FROM vlocity_cmt__ContractGroup__c WHERE vlocity_cmt__ContractId__c IN :ks], false);
            for (Contract k : ks) k.Status = 'Draft';
            Database.update(ks, false); n += ks.size(); Database.delete(ks, false);
        }
        List<Quote> qs = [SELECT Id FROM Quote WHERE Opportunity.AccountId = :acc]; n += qs.size(); Database.delete(qs, false);
        List<Opportunity> ops = [SELECT Id FROM Opportunity WHERE AccountId = :acc]; n += ops.size(); Database.delete(ops, false);
        Database.delete([SELECT Id FROM Account WHERE Id IN :subs], false);
        String msg = a.Name + ' reset: ' + n + ' record(s) removed, ' + subs.size() + ' subscriber account(s) removed.';
        if (releasePortal) { System.enqueueJob(new Release(acc)); msg += ' Its portal users are being deactivated and their licences freed.'; }
        return msg;
    }
    public class Release implements Queueable { Id acc; public Release(Id a) { acc = a; } public void execute(QueueableContext c) { releasePortalUsers(acc); } }
    public static String releasePortalUsers(Id acc) {
        List<User> us = [SELECT Id FROM User WHERE Contact.AccountId = :acc AND IsActive = true];
        if (us.isEmpty()) return 'No active portal user.';
        delete [SELECT Id FROM PermissionSetAssignment WHERE AssigneeId IN :us AND PermissionSet.IsOwnedByProfile = false AND PermissionSetGroupId = null];
        delete [SELECT Id FROM PermissionSetLicenseAssign WHERE AssigneeId IN :us];
        for (User u : us) u.IsActive = false;
        update us;
        return us.size() + ' portal user(s) deactivated and their licences freed.';
    }
}
