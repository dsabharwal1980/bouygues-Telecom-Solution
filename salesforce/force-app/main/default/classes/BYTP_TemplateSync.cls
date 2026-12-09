/**
 * Keeps the customer's ESM Order templates in line with its framework contract – no data-model change on Sales Config Template.
 * For every mobile profile of the contract, with standard ESM actions only:
 *   Create Cart -> Apply the generic profile template (same bundle) or Add the contracted product (bundle changed)
 *   -> Save as Template "<Customer> – Profil <X> (commande)" -> Approved, tagged <Customer> / "Contrat <n°>" / <Profile> / Mobile
 *   -> previous version of that customer template set to Obsolete -> working cart deleted.
 * The relationship template <-> customer/contract is carried by the standard ESM template tags.
 * Runs as the back-office user (platform event BYTP_Portal_Request__e, action "tplsync"), one step per transaction.
 */
public without sharing class BYTP_TemplateSync {
    public static final String CONTRACT_TAG = 'Contrat ';

    // ---------- resolution used by the portal ----------
    /** Order template for a customer profile: 1) the contract line's Order Template, 2) standard ESM Search Template on
     *  Framework Contract + Profile (Approved), 3) the generic profile template. */
    public static Id orderTemplateId(Id acc, String profileName) {
        Contract c = BYTP_Portal.activeContract(acc);
        if (c != null) {
            Id t = customerTemplate(c.Id, profileName);
            if (t != null) return t;
        }
        List<vlocity_cmt__SalesConfigTemplate__c> g = [SELECT Id FROM vlocity_cmt__SalesConfigTemplate__c WHERE Name = :BYTP_Portal.ORDER_TEMPLATE.get(profileName) LIMIT 1];
        return g.isEmpty() ? null : g[0].Id;
    }
    public static Id customerTemplate(Id contractId, String profileName) {
        for (vlocity_cmt__ContractLineItem__c l : [SELECT BYTP_Order_Template__c FROM vlocity_cmt__ContractLineItem__c WHERE vlocity_cmt__ContractId__c = :contractId
                AND vlocity_cmt__ContractGroupId__r.Name = :profileName AND vlocity_cmt__LineStatus__c != 'Inactive' AND BYTP_Order_Template__c != null AND BYTP_Order_Template__r.vlocity_cmt__Status__c = 'Approved' LIMIT 1])
            return l.BYTP_Order_Template__c;
        Id viaSearch = searchTemplate(contractId, profileName);
        if (viaSearch != null) return viaSearch;
        List<vlocity_cmt__SalesConfigTemplate__c> t = [SELECT Id FROM vlocity_cmt__SalesConfigTemplate__c WHERE BYTP_Contract__c = :contractId AND BYTP_Profile__c = :profileName
            AND vlocity_cmt__Status__c = 'Approved' AND vlocity_cmt__TemplateOrderId__c != null ORDER BY CreatedDate DESC LIMIT 1];
        return t.isEmpty() ? null : t[0].Id;
    }
    /** Standard ESM Search Template filtered on the customer fields. */
    public static Id searchTemplate(Id contractId, String profileName) {
        try {
            Map<String, Object> o = BYTP_Ootb.call('SalesConfigTemplateSearchInvocable', new Map<String, Object>{ 'pageSize' => 5,
                'filterJson' => JSON.serialize(new Map<String, Object>{ 'criteria' => new List<Object>{
                    new Map<String, Object>{ 'field' => 'Status__c', 'operator' => '=', 'values' => 'Approved' },
                    new Map<String, Object>{ 'field' => 'BYTP_Contract__c', 'operator' => '=', 'values' => String.valueOf(contractId) },
                    new Map<String, Object>{ 'field' => 'BYTP_Profile__c', 'operator' => '=', 'values' => profileName } } }),
                'sortbyJson' => '[{"field":"CreatedDate","direction":"DESC"}]' });
            Object recs = o == null ? null : o.get('records');
            if (recs == null) return null;
            List<Object> rl = recs instanceof List<Object> ? (List<Object>) recs : new List<Object>{ recs };
            for (Object r : rl) {
                Map<String, Object> m = (Map<String, Object>) (r instanceof String ? JSON.deserializeUntyped((String) r) : r);
                if (m.get('Id') == null) continue;
                Id tid = (Id) String.valueOf(m.get('Id'));
                if ([SELECT COUNT() FROM vlocity_cmt__SalesConfigTemplate__c WHERE Id = :tid AND vlocity_cmt__TemplateOrderId__c != null] > 0) return tid;
            }
        } catch (Exception e) { System.debug(LoggingLevel.WARN, 'Search Template: ' + e.getMessage()); }
        return null;
    }
    /** Generic profile-package order template that builds this bundle (e.g. after a content amendment Technicien gets the Commercial package). */
    public static Id packageTemplate(Id productId) {
        for (vlocity_cmt__SalesConfigTemplate__c t : [SELECT Id FROM vlocity_cmt__SalesConfigTemplate__c WHERE Name IN :BYTP_Portal.ORDER_TEMPLATE.values() AND vlocity_cmt__Status__c = 'Approved'])
            if (rootProduct(t.Id) == productId) return t.Id;
        return null;
    }
    /** Main (root) product of a template's source order. */
    public static Id rootProduct(Id templateId) {
        List<vlocity_cmt__SalesConfigTemplate__c> t = [SELECT vlocity_cmt__TemplateOrderId__c FROM vlocity_cmt__SalesConfigTemplate__c WHERE Id = :templateId];
        if (t.isEmpty() || t[0].vlocity_cmt__TemplateOrderId__c == null) return null;
        List<OrderItem> r = [SELECT Product2Id FROM OrderItem WHERE OrderId = :t[0].vlocity_cmt__TemplateOrderId__c AND vlocity_cmt__ParentItemId__c = null ORDER BY vlocity_cmt__LineNumber__c LIMIT 1];
        return r.isEmpty() ? null : r[0].Product2Id;
    }
    /** Consistency guard: null when the template builds the contracted product, otherwise the reason. */
    public static String mismatch(BYTP_Portal.Profile p, Id templateId) {
        if (templateId == null) return null;   // no template at all: handled by the order flow itself
        Id root = rootProduct(templateId);
        if (root != null && p.productId != null && root != (Id) p.productId)
            return 'The ' + p.name + ' profile of contract ' + p.contractNumber + ' now contains ' + p.productName + ', and its order template is being updated.';
        return null;
    }

    // ---------- triggers ----------
    @TestVisible static Set<Id> requested = new Set<Id>();
    /** One sync per activated contract and transaction (contract lines are often inserted before the contract is activated). */
    public static void requestSync(Set<Id> contractIds) {
        Set<Id> ids = new Set<Id>(contractIds); ids.remove(null); ids.removeAll(requested);
        if (ids.isEmpty()) return;
        List<BYTP_Portal_Request__e> ev = new List<BYTP_Portal_Request__e>();
        for (Contract c : [SELECT Id, AccountId FROM Contract WHERE Id IN :ids AND Status = 'Activated']) {
            requested.add(c.Id);
            ev.add(new BYTP_Portal_Request__e(Action__c = 'tplsync', AccountId__c = c.AccountId, Payload__c = JSON.serialize(new Step(c.Id, 0, 0, null)), RequestedBy__c = 'Template sync'));
        }
        if (!ev.isEmpty()) EventBus.publish(ev);
    }
    @InvocableMethod(label='BYTP Sync Order Templates' description='Refreshes the customer order templates from the framework contract profiles.')
    public static List<String> syncInvocable(List<Id> contractIds) {
        requested.clear(); requestSync(new Set<Id>(contractIds));
        return new List<String>{ 'Order template sync started for ' + contractIds.size() + ' contract(s).' };
    }

    // ---------- the steps ----------
    public class Step { public Id contractId; public Integer idx; public Integer stage; public Id cartId;
        public Step(Id c, Integer i, Integer s, Id cart) { contractId = c; idx = i; stage = s; cartId = cart; } }
    public class Job implements Queueable, Database.AllowsCallouts {
        Step s; public Job(Step s) { this.s = s; }
        public void execute(QueueableContext ctx) { run(s); }
    }
    static List<BYTP_Portal.Profile> mobileProfiles(Contract c) {
        List<BYTP_Portal.Profile> res = new List<BYTP_Portal.Profile>();
        for (BYTP_Portal.Profile p : BYTP_Portal.profiles(c.AccountId)) if (BYTP_Portal.MOBILE.contains(p.name) && p.productId != null && p.contractNumber == c.ContractNumber) res.add(p);
        return res;
    }
    public static void run(Step s) {
        Contract c = [SELECT Id, ContractNumber, AccountId, Account.Name FROM Contract WHERE Id = :s.contractId];
        List<BYTP_Portal.Profile> ps = mobileProfiles(c);
        if (s.idx >= ps.size()) return;
        BYTP_Portal.Profile p = ps[s.idx];
        Step next;
        if (s.stage == 0) {          // working cart for the customer
            Map<String, Object> o = BYTP_Ootb.call('CpqCartCreateCartInvocable', new Map<String, Object>{ 'AccountId' => String.valueOf(c.AccountId),
                'Name' => ('Template source – ' + c.Account.Name + ' – ' + p.name).left(80), 'objectType' => 'Order', 'recordTypeName' => 'EnterpriseOrder', 'priceListName' => 'B2B Pricelist' });
            next = new Step(c.Id, s.idx, 1, (Id) String.valueOf(o.get('Id')));
        } else if (s.stage == 1) {   // same bundle: apply the generic profile template; bundle changed: add the contracted product
            Id generic = packageTemplate((Id) p.productId);
            if (generic != null) {
                BYTP_Ootb.call('SalesConfigTemplateApplyInvocable', new Map<String, Object>{ 'cartId' => String.valueOf(s.cartId), 'templateId' => String.valueOf(generic) });
            } else {
                Id pb = [SELECT Pricebook2Id FROM Order WHERE Id = :s.cartId].Pricebook2Id;
                List<PricebookEntry> e = [SELECT Id FROM PricebookEntry WHERE Pricebook2Id = :pb AND Product2Id = :p.productId AND IsActive = true LIMIT 1];
                if (e.isEmpty()) { cleanup(s.cartId); return; }
                BYTP_Ootb.call('CpqCartAddProductInvocable', new Map<String, Object>{ 'cartId' => String.valueOf(s.cartId), 'itemId' => String.valueOf(e[0].Id), 'quantity' => 1, 'price' => false, 'validate' => false });
            }
            next = new Step(c.Id, s.idx, 2, s.cartId);
        } else {                     // save as the customer template, approve, tag, retire the previous version
            String nm = (c.Account.Name + ' – Profil ' + p.name + ' (commande)').left(80);
            Id previous = customerTemplate(c.Id, p.name);
            Map<String, Object> o = BYTP_Ootb.call('SalesConfigTemplateSaveInvocable', new Map<String, Object>{ 'cartId' => String.valueOf(s.cartId), 'templateName' => nm,
                'category' => 'Mobile', 'description' => 'Order template for ' + c.Account.Name + ', framework contract ' + c.ContractNumber + ', profile ' + p.name + ' (' + p.productName + ').' });
            String tid = o == null ? null : String.valueOf(o.get('templateId'));
            if (String.isNotBlank(tid) && tid != 'null') {
                update new vlocity_cmt__SalesConfigTemplate__c(Id = tid, vlocity_cmt__Status__c = 'Approved', BYTP_Account__c = c.AccountId, BYTP_Contract__c = c.Id, BYTP_Profile__c = p.name);
                List<vlocity_cmt__ContractLineItem__c> lines = [SELECT Id FROM vlocity_cmt__ContractLineItem__c WHERE vlocity_cmt__ContractId__c = :c.Id AND vlocity_cmt__ContractGroupId__r.Name = :p.name AND vlocity_cmt__LineStatus__c != 'Inactive'];
                for (vlocity_cmt__ContractLineItem__c l : lines) l.BYTP_Order_Template__c = tid;
                if (!lines.isEmpty()) update lines;
                tag(tid, new List<String>{ c.Account.Name, CONTRACT_TAG + c.ContractNumber, p.name, 'Mobile' });
                if (previous != null && previous != (Id) tid) update new vlocity_cmt__SalesConfigTemplate__c(Id = previous, vlocity_cmt__Status__c = 'Obsolete');
            }
            Boolean cartIsSource = String.isNotBlank(tid) && tid != 'null'
                && [SELECT COUNT() FROM vlocity_cmt__SalesConfigTemplate__c WHERE Id = :tid AND vlocity_cmt__TemplateOrderId__c = :s.cartId] > 0;
            if (!cartIsSource) cleanup(s.cartId);
            next = new Step(c.Id, s.idx + 1, 0, null);
            if (s.idx + 1 >= ps.size()) return;
        }
        if (!Test.isRunningTest()) EventBus.publish(new BYTP_Portal_Request__e(Action__c = 'tplsync', AccountId__c = c.AccountId, Payload__c = JSON.serialize(next), RequestedBy__c = 'Template sync'));
    }
    static void cleanup(Id cartId) {
        if (cartId == null) return;
        try { delete [SELECT Id FROM Order WHERE Id = :cartId]; } catch (Exception e) { System.debug(LoggingLevel.WARN, 'Template sync cart cleanup: ' + e.getMessage()); }
    }
    public static void tag(Id templateId, List<String> names) {
        Map<String, Id> byName = new Map<String, Id>();
        for (vlocity_cmt__SalesConfigTemplateTag__c t : [SELECT Id, Name FROM vlocity_cmt__SalesConfigTemplateTag__c WHERE Name IN :names ORDER BY CreatedDate]) if (!byName.containsKey(t.Name)) byName.put(t.Name, t.Id);
        List<vlocity_cmt__SalesConfigTemplateTag__c> add = new List<vlocity_cmt__SalesConfigTemplateTag__c>();
        for (String n : names) if (!byName.containsKey(n)) add.add(new vlocity_cmt__SalesConfigTemplateTag__c(Name = n, vlocity_cmt__IsActive__c = true));
        if (!add.isEmpty()) { insert add; for (vlocity_cmt__SalesConfigTemplateTag__c t : add) byName.put(t.Name, t.Id); }
        Set<Id> have = new Set<Id>();
        for (vlocity_cmt__SalesConfigTemplateTagLink__c l : [SELECT vlocity_cmt__SalesConfigTemplateTagId__c FROM vlocity_cmt__SalesConfigTemplateTagLink__c WHERE vlocity_cmt__SalesConfigTemplateId__c = :templateId]) have.add(l.vlocity_cmt__SalesConfigTemplateTagId__c);
        List<vlocity_cmt__SalesConfigTemplateTagLink__c> links = new List<vlocity_cmt__SalesConfigTemplateTagLink__c>();
        for (String n : names) if (!have.contains(byName.get(n))) { links.add(new vlocity_cmt__SalesConfigTemplateTagLink__c(vlocity_cmt__SalesConfigTemplateId__c = templateId, vlocity_cmt__SalesConfigTemplateTagId__c = byName.get(n))); have.add(byName.get(n)); }
        if (!links.isEmpty()) insert links;
    }
}
