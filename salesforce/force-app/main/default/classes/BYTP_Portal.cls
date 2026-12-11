/**
 * Bouygues Pro customer portal service (used by the portal LWCs and the Assistant Bouygues Pro agent).
 * Ordering follows the ESM Enterprise Order flow with the standard ESM services:
 * create Enterprise Order -> apply the profile Order template -> upload subscribers -> profile group with members
 * -> Create Final Orders (Master Order + one sub-order per subscriber) -> submit sub-orders.
 */
public without sharing class BYTP_Portal {
    public static final String DEMO_ACCOUNT = 'Groupe Horizon';
    public static final Set<String> MOBILE = new Set<String>{ 'Directeur', 'Commercial', 'Technicien', 'Bureau' };
    public static final Map<String, String> ORDER_TEMPLATE = new Map<String, String>{
        'Directeur' => 'Profil Directeur (commande)', 'Commercial' => 'Profil Commercial (commande)',
        'Technicien' => 'Profil Technicien (commande)', 'Bureau' => 'Profil Bureau (commande)' };
    public static final Map<String, String> BENEFITS = new Map<String, String>{
        'Directeur' => 'Forfait Pro 5G Monde: unlimited calls, SMS and data in France and Europe, international calls, priority network access, anti-spam option, iPhone 17 Pro 256 GB',
        'Commercial' => 'Forfait Pro 5G 100 Go: unlimited calls and SMS in France and Europe, 100 GB of 5G data, priority network access, Samsung Galaxy S26',
        'Technicien' => 'Forfait Pro 50 Go: unlimited calls and SMS in France and Europe, 50 GB of 4G data, priority network access, rugged Google Pixel 10a',
        'Bureau' => 'Forfait Pro 5 Go (SIM only): unlimited calls and SMS in France and Europe, 5 GB of data, keep your own phone',
        'Site Pro' => 'Site Pro: guaranteed fibre access (FTTE), Internet, VPN MPLS and business voice (BSIP) per site' };

    /** Benefits of each profile package (root product code), so a profile shows what it contains after a content amendment. */
    public static final Map<String, String> PACKAGE_BENEFITS = new Map<String, String>{
        'BYTP_MOB_BNDL_MONDE' => BENEFITS.get('Directeur'), 'BYTP_MOB_BNDL_100GO' => BENEFITS.get('Commercial'),
        'BYTP_MOB_BNDL_50GO' => BENEFITS.get('Technicien'), 'BYTP_MOB_PLAN_5GO' => BENEFITS.get('Bureau') };

    // ---------- context ----------
    public static Id accountId(String accountId, String contactId) {
        // agents may pass empty or free-text values: only real Account / Contact IDs are used
        if (String.isNotBlank(accountId) && Pattern.matches('001[a-zA-Z0-9]{12}([a-zA-Z0-9]{3})?', accountId.trim())) return Id.valueOf(accountId.trim());
        if (String.isNotBlank(contactId) && !Pattern.matches('003[a-zA-Z0-9]{12}([a-zA-Z0-9]{3})?', contactId.trim())) contactId = null;
        if (String.isNotBlank(contactId)) {
            List<Contact> c = [SELECT AccountId FROM Contact WHERE Id = :contactId LIMIT 1];
            if (!c.isEmpty() && c[0].AccountId != null) return c[0].AccountId;
        }
        List<User> u = [SELECT Contact.AccountId FROM User WHERE Id = :UserInfo.getUserId() AND ContactId != null LIMIT 1];
        if (!u.isEmpty() && u[0].Contact.AccountId != null) return u[0].Contact.AccountId;
        // the portal chat assistant must never answer with another company's data
        if (isChatAgentUser()) throw new NoCustomerException('I could not identify your company in this chat. Please reload the portal page and open the chat again.');
        return [SELECT Id FROM Account WHERE Name = :DEMO_ACCOUNT LIMIT 1].Id;
    }
    public class NoCustomerException extends Exception {}
    @TestVisible static Boolean forceChatAgent = false;
    public static Boolean isChatAgentUser() { return forceChatAgent || UserInfo.getUserName().startsWithIgnoreCase('bouygues.assistant.agent@'); }
    public static Contract activeContract(Id acc) {
        List<Contract> c = [SELECT Id, ContractNumber, StartDate, EndDate, Status FROM Contract WHERE AccountId = :acc AND Status IN :(Test.isRunningTest() ? new Set<String>{ 'Draft', 'Activated' } : new Set<String>{ 'Activated' }) ORDER BY ActivatedDate DESC NULLS LAST, CreatedDate DESC LIMIT 1];
        return c.isEmpty() ? null : c[0];
    }

    // ---------- profiles and lines left ----------
    public class Profile {
        @AuraEnabled public String name; @AuraEnabled public String benefits; @AuraEnabled public Decimal contracted = 0; @AuraEnabled public Decimal active = 0; @AuraEnabled public Decimal open = 0; @AuraEnabled public Decimal left = 0;
        @AuraEnabled public Decimal price = 0; @AuraEnabled public Decimal discount = 0; @AuraEnabled public String productId; @AuraEnabled public String productCode; @AuraEnabled public String productName; @AuraEnabled public String contractNumber;
        public Set<Id> products = new Set<Id>();   // every bundle this profile has had (current + end-dated contract lines)
        @AuraEnabled public String otherPackages;   // seats kept on a previous package (package change for new lines only)
        public Map<Id, Decimal> seatsByProduct = new Map<Id, Decimal>();
        public Id planProductId;                     // plan of the current package (SIM-only line when a customer keeps their phone)
    }
    public static List<Profile> profiles(Id acc) {
        List<Profile> res = new List<Profile>();
        Contract c = activeContract(acc);
        if (c == null) return res;
        Map<String, Profile> byName = new Map<String, Profile>();
        for (vlocity_cmt__ContractLineItem__c l : [SELECT vlocity_cmt__ContractGroupId__r.Name, vlocity_cmt__Product2Id__c, vlocity_cmt__Product2Id__r.ProductCode, vlocity_cmt__Product2Id__r.Name,
                vlocity_cmt__Quantity__c, vlocity_cmt__RecurringCharge__c, vlocity_cmt__RecurringManualDiscount__c, vlocity_cmt__LineStatus__c
                FROM vlocity_cmt__ContractLineItem__c WHERE vlocity_cmt__ContractId__c = :c.Id ORDER BY CreatedDate]) {
            String g = l.vlocity_cmt__ContractGroupId__r.Name;
            Profile p = byName.get(g);
            if (p == null) { p = new Profile(); p.name = g; p.benefits = BENEFITS.get(g); p.contractNumber = c.ContractNumber; byName.put(g, p); res.add(p); }
            if (l.vlocity_cmt__Product2Id__c != null) p.products.add(l.vlocity_cmt__Product2Id__c);
            if (l.vlocity_cmt__LineStatus__c == 'Inactive') continue;   // end-dated by a content amendment: kept for history and seat counting
            if (MOBILE.contains(g)) {
                if (PACKAGE_BENEFITS.containsKey(l.vlocity_cmt__Product2Id__r.ProductCode)) p.benefits = PACKAGE_BENEFITS.get(l.vlocity_cmt__Product2Id__r.ProductCode);
                if (p.productId != null && p.productId != l.vlocity_cmt__Product2Id__c)   // a second active package in the profile: seats kept on the previous one
                    p.otherPackages = (p.otherPackages == null ? '' : p.otherPackages + '; ') + nz(p.seatsByProduct.get((Id) p.productId)).intValue() + ' seat(s) stay on ' + p.productName;
                p.seatsByProduct.put(l.vlocity_cmt__Product2Id__c, nz(p.seatsByProduct.get(l.vlocity_cmt__Product2Id__c)) + nz(l.vlocity_cmt__Quantity__c));
                p.contracted += nz(l.vlocity_cmt__Quantity__c); p.price = nz(l.vlocity_cmt__RecurringCharge__c); p.discount = nz(l.vlocity_cmt__RecurringManualDiscount__c);
                p.productId = l.vlocity_cmt__Product2Id__c; p.productCode = l.vlocity_cmt__Product2Id__r.ProductCode; p.productName = l.vlocity_cmt__Product2Id__r.Name;
            } else {
                if (l.vlocity_cmt__Product2Id__r.ProductCode == 'BYTP_FIX_ACCESS') p.contracted += 1;
                p.price += nz(l.vlocity_cmt__RecurringCharge__c);
            }
        }
        // plan of each package: a line moved to a new package keeping its phone is a SIM-only plan line, counted in the same profile
        Set<Id> bundles = new Set<Id>();
        for (Profile p : res) if (p.productId != null) bundles.addAll(p.products);
        Map<Id, Id> planOf = new Map<Id, Id>();
        for (vlocity_cmt__ProductChildItem__c ci : [SELECT vlocity_cmt__ParentProductId__c, vlocity_cmt__ChildProductId__c FROM vlocity_cmt__ProductChildItem__c
                WHERE vlocity_cmt__ParentProductId__c IN :bundles AND vlocity_cmt__ChildProductId__r.ProductCode LIKE 'BYTP_MOB_PLAN_%']) planOf.put(ci.vlocity_cmt__ParentProductId__c, ci.vlocity_cmt__ChildProductId__c);
        for (Profile p : res) if (p.productId != null) {
            for (Id b : new List<Id>(p.products)) if (planOf.containsKey(b)) p.products.add(planOf.get(b));
            p.planProductId = planOf.containsKey((Id) p.productId) ? planOf.get((Id) p.productId) : (Id) p.productId;
        }
        Set<Id> prods = new Set<Id>();
        for (Profile p : res) if (p.productId != null) prods.addAll(p.products);
        Map<Id, Decimal> activeBy = new Map<Id, Decimal>(), openBy = new Map<Id, Decimal>();
        for (AggregateResult a : [SELECT Product2Id p, COUNT(Id) n FROM Asset WHERE AccountId = :acc AND Product2Id IN :prods AND vlocity_cmt__ParentItemId__c = null AND Status != 'Obsolete'
                AND (vlocity_cmt__ProvisioningStatus__c = null OR vlocity_cmt__ProvisioningStatus__c NOT IN ('Deleted', 'Disconnected')) GROUP BY Product2Id])
            activeBy.put((Id) a.get('p'), (Decimal) a.get('n'));
        for (AggregateResult a : [SELECT Product2Id p, SUM(Quantity) n FROM OrderItem WHERE Order.AccountId = :acc AND Product2Id IN :prods AND vlocity_cmt__ParentItemId__c = null
                AND Order.RecordType.DeveloperName = 'SubOrder' AND Order.Status = 'Draft' AND Order.vlocity_cmt__ParentOrderId__r.vlocity_cmt__EnterpriseOrderId__c != null AND Order.vlocity_cmt__OrderStatus__c NOT IN ('Cancelled', 'Discarded') GROUP BY Product2Id])
            openBy.put((Id) a.get('p'), (Decimal) a.get('n'));
        for (Profile p : res) {
            if (p.productId == null) { p.active = p.contracted; continue; }
            p.active = 0; p.open = 0;
            for (Id pid : p.products) { p.active += nz(activeBy.get(pid)); p.open += nz(openBy.get(pid)); }
            p.left = Math.max(0, p.contracted - p.active - p.open);
        }
        return res;
    }
    public static Profile profile(Id acc, String name) {
        for (Profile p : profiles(acc)) if (p.name.equalsIgnoreCase(name.trim())) return p;
        return null;
    }

    // ---------- order new lines ----------
    public class Subscriber { public String firstName; public String lastName; public String title; public String email; public String msisdn; public String rio; }
    public class OrderResult { @AuraEnabled public Boolean ok = false; @AuraEnabled public Boolean needAmendment = false; @AuraEnabled public String message; @AuraEnabled public String enterpriseOrderId; @AuraEnabled public String orderNumber; @AuraEnabled public Decimal left; @AuraEnabled public Decimal price; }

    /** Company e-mail domain derived from the account name, e.g. Groupe Altea -> groupe-altea.fr (demo). */
    public static String emailDomain(Id acc) {
        String n = [SELECT Name FROM Account WHERE Id = :acc].Name.toLowerCase();
        Map<String, String> m = new Map<String, String>{ 'é' => 'e', 'è' => 'e', 'ê' => 'e', 'ë' => 'e', 'à' => 'a', 'â' => 'a', 'ç' => 'c', 'î' => 'i', 'ï' => 'i', 'ô' => 'o', 'ù' => 'u', 'û' => 'u' };
        for (String k : m.keySet()) n = n.replace(k, m.get(k));
        return n.replaceAll('[^a-z0-9]+', '-').replaceAll('^-|-$', '') + '.fr';
    }
    public static OrderResult orderLines(Id acc, String profileName, List<Subscriber> subs) { return orderLines(acc, profileName, subs, true); }
    /** Same profile and same subscribers requested again within 2 minutes: the first request is kept, the repeat is ignored. */
    @TestVisible static Boolean isRepeat(Id acc, String profileName, List<Subscriber> subs) {
        List<String> names = new List<String>();
        for (Subscriber x : subs) names.add((String.valueOf(x.firstName) + ' ' + String.valueOf(x.lastName)).toLowerCase().trim());
        names.sort();
        String key = (String.valueOf(profileName).toLowerCase() + ':' + String.join(names, ',')).left(200);
        Account a = [SELECT BYTP_Last_Portal_Order__c FROM Account WHERE Id = :acc];
        String last = a.BYTP_Last_Portal_Order__c;
        if (last != null && last.contains('|') && last.substringBeforeLast('|') == key) {
            Long at = Long.valueOf(last.substringAfterLast('|'));
            if (System.currentTimeMillis() - at < 120000) return true;
        }
        update new Account(Id = acc, BYTP_Last_Portal_Order__c = key + '|' + System.currentTimeMillis());
        return false;
    }
    public static OrderResult orderLines(Id acc, String profileName, List<Subscriber> subs, Boolean guardRepeat) { return orderLines(acc, profileName, subs, guardRepeat, false); }
    /** planOnly: SIM-only line on the plan of the profile's current package (the subscriber keeps their phone); no seat check (the line replaces an existing one). */
    public static OrderResult orderLines(Id acc, String profileName, List<Subscriber> subs, Boolean guardRepeat, Boolean planOnly) {
        if (subs != null && acc != null) { String dom = emailDomain(acc); for (Subscriber x : subs) if (x.email != null && x.email.endsWith('@groupe-horizon.fr')) x.email = x.email.replace('@groupe-horizon.fr', '@' + dom); }
        OrderResult r = new OrderResult();
        Profile p = profile(acc, profileName);
        if (p == null || !MOBILE.contains(p.name)) { r.message = 'No mobile profile named "' + profileName + '" in your contract.'; return r; }
        r.left = p.left; r.price = p.price;
        if (subs == null || subs.isEmpty()) { r.message = 'Give at least one subscriber.'; return r; }
        if (guardRepeat == true && isRepeat(acc, p.name, subs)) {
            r.ok = true;
            r.message = 'This order for ' + subs.size() + ' ' + p.name + ' line(s) was already received a moment ago; it was not placed a second time. It appears under Orders within a minute.';
            return r;
        }
        if (planOnly != true && subs.size() > p.left) {
            r.needAmendment = true;
            r.message = 'Profile ' + p.name + ' has ' + p.left.intValue() + ' line(s) left out of ' + p.contracted.intValue() + ' in contract ' + p.contractNumber
                + '. ' + subs.size() + ' requested: an amendment for ' + (subs.size() - p.left.intValue()) + ' extra line(s) is needed.';
            return r;
        }
        // the order template must build what the contract sells for this profile (customer template from the contract, else generic)
        String bad = planOnly == true ? null : BYTP_TemplateSync.mismatch(p, BYTP_TemplateSync.orderTemplateId(acc, p.name));
        if (bad != null) {
            insert new Case(AccountId = acc, Subject = ('Order template out of date – ' + p.name + ' – contract ' + p.contractNumber).left(255), Origin = 'Web',
                Description = bad + ' Requested: ' + subs.size() + ' line(s). Run the order template sync for this contract, then reorder.');
            r.message = bad + ' Bouygues has been notified; please try again shortly.';
            return r;
        }
        // ESM runs as the requesting user (ESM self-service permission sets); if ESM refuses, hand off to Bouygues via platform event.
        String name = (p.name + ' – ' + subs.size() + ' ligne(s) – ' + Date.today().format()).left(80);
        Id eo = null;
        if (esmLicensed() || !forceUnlicensed) {
            try {
                Map<String, Object> o = BYTP_Ootb.call('CpqCartCreateCartInvocable', new Map<String, Object>{ 'AccountId' => String.valueOf(acc), 'Name' => name,
                    'objectType' => 'Order', 'recordTypeName' => 'EnterpriseOrder', 'priceListName' => 'B2B Pricelist' });
                String oid = o == null ? null : String.valueOf(o.get('Id'));
                if (String.isNotBlank(oid) && oid != 'null') eo = (Id) oid;
            } catch (Exception e) { System.debug(LoggingLevel.WARN, 'Direct ESM order failed: ' + e.getMessage()); }
        }
        if (eo == null && planOnly == true) { r.message = 'The plan change order could not be created; Bouygues will apply it manually.'; return r; }
        if (eo == null) {
            EventBus.publish(new BYTP_Portal_Request__e(Action__c = 'order', AccountId__c = acc, ProfileName__c = p.name, Payload__c = JSON.serialize(subs), RequestedBy__c = UserInfo.getName()));
            r.ok = true;
            r.message = 'Order request received for ' + subs.size() + ' ' + p.name + ' line(s) at the contract price of €' + p.price.setScale(2) + '/month each. '
                + 'Bouygues creates the enterprise order now (one final order per subscriber); it appears under Orders within a minute.';
            return r;
        }
        Id plan = planOnly == true ? p.planProductId : null;
        if (!Test.isRunningTest()) System.enqueueJob(new Fulfilment(eo, 0, p.name, subs, plan));
        else { buildStep(eo, 0, p.name, subs, plan); buildStep(eo, 1, p.name, subs, plan); buildStep(eo, 2, p.name, subs, plan); }
        r.ok = true; r.enterpriseOrderId = eo; r.orderNumber = [SELECT OrderNumber FROM Order WHERE Id = :eo].OrderNumber;
        r.message = 'Enterprise order ' + r.orderNumber + ' created for ' + subs.size() + ' ' + p.name + ' line(s) at the contract price of €' + p.price.setScale(2) + '/month each. '
            + 'Final orders (one per subscriber) are being created and submitted.';
        return r;
    }
    /** Puts the profile offer on the profile group at the contract price (one line configured for the group, one per member at final order). */
    @TestVisible static void placeOffer(Id eo, Id gid, Profile p) { placeOffer(eo, gid, p, 1); }
    @TestVisible static void placeOffer(Id eo, Id gid, Profile p, Integer members) {
        List<OrderItem> items = [SELECT Id, vlocity_cmt__ParentItemId__c, Product2Id, vlocity_cmt__RecurringCharge__c, UnitPrice FROM OrderItem WHERE OrderId = :eo];
        Decimal listAmt = 0;
        for (OrderItem i : items) if (i.vlocity_cmt__ParentItemId__c == null && i.Product2Id == p.productId) listAmt = nz(i.vlocity_cmt__RecurringCharge__c);
        Decimal disc = listAmt > 0 ? ((1 - p.price / listAmt) * 100).setScale(2) : p.discount;
        for (OrderItem i : items) {
            i.vlocity_cmt__OrderGroupId__c = gid;
            if (i.vlocity_cmt__ParentItemId__c == null) i.Quantity = Math.max(1, members);   // aggregate group line: ESM splits it per member at Create Final Orders
        }
        update items;
    }
    /** Async steps (full ESM pricing needs a callout, and a callout must come before any DML in a transaction):
     *  1) price the enterprise order, then set the deal discount that gives the contract price; 2) reprice, Create Final Orders; 3) submit. */
    public class Fulfilment implements Queueable, Database.AllowsCallouts {
        Id eo; Integer stage; String profileName; List<Subscriber> subs; Id plan;
        public Fulfilment(Id eo) { this(eo, 3, null, null, null); }
        public Fulfilment(Id eo, Integer stage) { this(eo, stage, null, null, null); }
        public Fulfilment(Id eo, Integer stage, String profileName, List<Subscriber> subs) { this(eo, stage, profileName, subs, null); }
        public Fulfilment(Id eo, Integer stage, String profileName, List<Subscriber> subs, Id plan) { this.eo = eo; this.stage = stage; this.profileName = profileName; this.subs = subs; this.plan = plan; }
        public void execute(QueueableContext ctx) {
            if (stage < 3) {
                if (stage == 0) { buildStep(eo, 0, profileName, subs, plan); buildStep(eo, 1, profileName, subs, plan); } else buildStep(eo, 2, profileName, subs, plan);
                if (!Test.isRunningTest()) System.enqueueJob(new Fulfilment(eo, stage == 0 ? 2 : 3, profileName, subs, plan));
            } else if (stage == 3) {
                BYTP_CartPricing.reprice(new List<BYTP_CartPricing.Input>{ input(eo) });
                applyContractPrice(eo);
                if (!Test.isRunningTest()) System.enqueueJob(new Fulfilment(eo, 4));
            } else fulfil(eo, true);
        }
    }
    /** Enterprise order build steps (one transaction each: the ESM services are query-heavy).
     *  0 apply the profile Order template, 1 upload subscribers and create the profile group, 2 put the offer on the group and assign the members. */
    public static void buildStep(Id eo, Integer stage, String profileName, List<Subscriber> subs) { buildStep(eo, stage, profileName, subs, null); }
    public static void buildStep(Id eo, Integer stage, String profileName, List<Subscriber> subs, Id plan) {
        Id acc = [SELECT AccountId FROM Order WHERE Id = :eo].AccountId;
        if (stage == 0 && plan != null) {   // SIM-only plan line: the subscriber keeps their phone
            Id pb = [SELECT Pricebook2Id FROM Order WHERE Id = :eo].Pricebook2Id;
            List<PricebookEntry> e = [SELECT Id FROM PricebookEntry WHERE Pricebook2Id = :pb AND Product2Id = :plan AND IsActive = true LIMIT 1];
            if (!e.isEmpty()) BYTP_Ootb.call('CpqCartAddProductInvocable', new Map<String, Object>{ 'cartId' => String.valueOf(eo), 'itemId' => String.valueOf(e[0].Id), 'quantity' => 1, 'price' => false, 'validate' => false });
        } else if (stage == 0) {
            BYTP_Ootb.call('SalesConfigTemplateApplyInvocable', new Map<String, Object>{ 'cartId' => String.valueOf(eo),
                'templateId' => String.valueOf(BYTP_TemplateSync.orderTemplateId(acc, profileName)) });
        } else if (stage == 1) {
            List<Map<String, Object>> members = new List<Map<String, Object>>();
            for (Subscriber s : subs) members.add(new Map<String, Object>{ 'Name' => (s.firstName + ' ' + s.lastName).trim(), 'vlocity_cmt__FirstName__c' => s.firstName,
                'vlocity_cmt__LastName__c' => s.lastName, 'vlocity_cmt__Title__c' => s.title, 'vlocity_cmt__Email__c' => s.email, 'vlocity_cmt__MSISDN__c' => s.msisdn, 'vlocity_cmt__MemberType__c' => 'Subscriber' });
            ip('ESM_UploadMembers', new Map<String, Object>{ 'objectType' => 'Order', 'entityId' => eo, 'members' => members });
            ip('ESM_CreateOrderGroupAssignMembers', new Map<String, Object>{ 'GroupName' => profileName, 'SalesEntityId' => eo, 'ExpectedMemberCount' => subs.size(), 'MemberType' => 'Subscriber' });
        } else {
            Id gid = [SELECT Id FROM vlocity_cmt__OrderGroup__c WHERE vlocity_cmt__OrderId__c = :eo AND Name = :profileName ORDER BY CreatedDate DESC LIMIT 1].Id;
            placeOffer(eo, gid, profile(acc, profileName), subs == null ? 1 : subs.size());
            List<Map<String, Object>> ms = new List<Map<String, Object>>();
            for (vlocity_cmt__OrderMember__c m : [SELECT Id FROM vlocity_cmt__OrderMember__c WHERE vlocity_cmt__OrderId__c = :eo]) ms.add(new Map<String, Object>{ 'Id' => m.Id });
            ip('ESM_CreateOrderGroupAssignMembers', new Map<String, Object>{ 'GroupId' => gid, 'GroupName' => profileName, 'SalesEntityId' => eo, 'ExpectedMemberCount' => subs.size(), 'MemberType' => 'Subscriber', 'Members' => ms });
        }
    }
    /** Sets the manual discount on the profile offer so that its monthly price equals the contracted price. */
    public static void applyContractPrice(Id eo) {
        Order o = [SELECT AccountId FROM Order WHERE Id = :eo];
        Map<Id, Decimal> priceByProduct = new Map<Id, Decimal>();
        Map<Id, Decimal> planRate = new Map<Id, Decimal>();   // SIM-only plan lines: the profile's contract rate (same % below list)
        for (Profile p : profiles(o.AccountId)) if (p.productId != null) {
            priceByProduct.put(p.productId, p.price);
            if (p.planProductId != null && p.planProductId != (Id) p.productId) planRate.put(p.planProductId, nz(p.discount));
        }
        List<OrderItem> items = [SELECT Id, Product2Id, vlocity_cmt__AssetReferenceId__c, vlocity_cmt__RootItemId__c, vlocity_cmt__ParentItemId__c, vlocity_cmt__RecurringCharge__c FROM OrderItem WHERE OrderId = :eo];
        Map<String, Decimal> targetByRoot = new Map<String, Decimal>();
        for (OrderItem i : items) if (i.vlocity_cmt__ParentItemId__c == null && priceByProduct.containsKey(i.Product2Id)) targetByRoot.put(i.vlocity_cmt__AssetReferenceId__c, priceByProduct.get(i.Product2Id));
        // the contracted price covers the whole line (plan + options): discount the main charge so that the total matches
        Map<String, OrderItem> mainByRoot = new Map<String, OrderItem>();
        Map<String, Decimal> othersByRoot = new Map<String, Decimal>();
        for (OrderItem i : items) {
            String root = i.vlocity_cmt__ParentItemId__c == null ? i.vlocity_cmt__AssetReferenceId__c : i.vlocity_cmt__RootItemId__c;
            Decimal listAmt = nz(i.vlocity_cmt__RecurringCharge__c);
            if (!targetByRoot.containsKey(root) || listAmt <= 0) continue;
            OrderItem m = mainByRoot.get(root);
            if (m == null || listAmt > nz(m.vlocity_cmt__RecurringCharge__c)) {
                if (m != null) othersByRoot.put(root, nz(othersByRoot.get(root)) + nz(m.vlocity_cmt__RecurringCharge__c));
                mainByRoot.put(root, i);
            } else othersByRoot.put(root, nz(othersByRoot.get(root)) + listAmt);
        }
        List<OrderItem> upd = new List<OrderItem>();
        for (String root : mainByRoot.keySet()) {
            OrderItem m = mainByRoot.get(root);
            Decimal listAmt = nz(m.vlocity_cmt__RecurringCharge__c), target = targetByRoot.get(root) - nz(othersByRoot.get(root));
            upd.add(new OrderItem(Id = m.Id, vlocity_cmt__RecurringManualDiscount__c = target < listAmt ? ((1 - target / listAmt) * 100).setScale(4) : 0));
        }
        for (OrderItem i : items) if (i.vlocity_cmt__ParentItemId__c == null && planRate.containsKey(i.Product2Id) && planRate.get(i.Product2Id) > 0)
            upd.add(new OrderItem(Id = i.Id, vlocity_cmt__RecurringManualDiscount__c = planRate.get(i.Product2Id)));
        update upd;
    }
    public static Id fulfil(Id eo, Boolean reprice) {
        if (reprice) BYTP_CartPricing.reprice(new List<BYTP_CartPricing.Input>{ input(eo) });
        Order o = [SELECT AccountId FROM Order WHERE Id = :eo];
        Map<String, Object> r = ip('ESM_CreateSalesOrder', new Map<String, Object>{ 'Source' => new Map<String, Object>{ 'Id' => eo, 'ObjectType' => 'Order', 'AccountId' => o.AccountId } });
        Id master = (Id) String.valueOf(r.get('MasterOrderId'));
        Integer expected = [SELECT COUNT() FROM vlocity_cmt__OrderMember__c WHERE vlocity_cmt__OrderId__c = :eo];
        if (!Test.isRunningTest() && master != null) System.enqueueJob(new SubmitJob(master));   // submit as soon as ESM has created the sub-orders (the job re-checks within seconds)
        return master;
    }
    /** ESM creates the sub-orders asynchronously (platform events): wait for all of them, then submit. */
    /** Sub-orders are created by ESM a few seconds after the master order: the first retries are immediate,
     *  then they are spaced one minute apart (about 15 minutes in total) instead of being used up in a burst. */
    public static final String WAITING = 'Order Management (waiting for sub-orders)';
    public static final Integer QUICK_TRIES = 4, WAIT_TRIES = 20;
    public class Submitter implements Schedulable {
        Id master; Integer expected; Integer tries;
        public Submitter(Id master, Integer expected, Integer tries) { this.master = master; this.expected = expected; this.tries = tries; }
        public void execute(SchedulableContext ctx) {
            Integer n = [SELECT COUNT() FROM Order WHERE vlocity_cmt__ParentOrderId__c = :master];
            if (n == 0 && tries < 12) { scheduleSubmit(master, expected, tries + 1); return; }
            Order mo = [SELECT AccountId FROM Order WHERE Id = :master];
            // hand off through the back-office event: a new transaction starts the queueable chain (OM decomposition does not run from a scheduled context)
            EventBus.publish(new BYTP_Portal_Request__e(Action__c = 'submit', AccountId__c = mo.AccountId, Payload__c = master, Quantity__c = tries, RequestedBy__c = 'Order Management'));
        }
    }
    public class SubmitJob implements Queueable, Database.AllowsCallouts {
        Id master; Integer tries = 0;
        public SubmitJob(Id master) { this.master = master; }
        public SubmitJob(Id master, Integer tries) { this.master = master; this.tries = tries; }
        public void execute(QueueableContext ctx) {
            Order mo = [SELECT AccountId, vlocity_cmt__EnterpriseOrderId__c FROM Order WHERE Id = :master];
            // Order Management (decomposition, orchestration) is a back-office process: a portal user hands the submission to Bouygues
            if (UserInfo.getUserType() != 'Standard' && !Test.isRunningTest()) {
                EventBus.publish(new BYTP_Portal_Request__e(Action__c = 'submit', AccountId__c = mo.AccountId, Payload__c = master, RequestedBy__c = UserInfo.getName()));
                return;
            }
            Integer n = [SELECT COUNT() FROM Order WHERE vlocity_cmt__ParentOrderId__c = :master];
            Integer expected = [SELECT COUNT() FROM vlocity_cmt__OrderMember__c WHERE vlocity_cmt__OrderId__c = :mo.vlocity_cmt__EnterpriseOrderId__c];
            // Order Management decomposes one sub-order per transaction: submit one, then come back for the next
            List<Order> drafts = [SELECT Id, (SELECT Id FROM OrderItems LIMIT 1) FROM Order WHERE vlocity_cmt__ParentOrderId__c = :master AND Status = 'Draft' ORDER BY OrderNumber LIMIT 2];
            // ESM creates the sub-order first and adds its lines a few seconds later: only submit a sub-order that has its lines
            Boolean notReady = !drafts.isEmpty() && drafts[0].OrderItems.isEmpty();
            if (!drafts.isEmpty() && !notReady) {
                try { submit(drafts[0].Id); }
                catch (Exception e) { System.debug(LoggingLevel.ERROR, 'Sub-order submit failed, retrying: ' + e.getMessage()); notReady = true; }
            }
            if (notReady && tries < WAIT_TRIES + 12)   // lines not there yet (or a transient failure): try again shortly
                EventBus.publish(new BYTP_Portal_Request__e(Action__c = 'submit', AccountId__c = mo.AccountId, Payload__c = master, Quantity__c = tries + 1, RequestedBy__c = WAITING));
            else if (drafts.size() > 1 && tries < 400)   // next sub-order in a new transaction (back-office handoff event)
                EventBus.publish(new BYTP_Portal_Request__e(Action__c = 'submit', AccountId__c = mo.AccountId, Payload__c = master, Quantity__c = tries + 1, RequestedBy__c = 'Order Management'));
            else if (n < expected && ctx != null && tries < WAIT_TRIES)   // sub-orders still being created by ESM: check again (spaced, see process())
                EventBus.publish(new BYTP_Portal_Request__e(Action__c = 'submit', AccountId__c = mo.AccountId, Payload__c = master, Quantity__c = tries + 1, RequestedBy__c = WAITING));
            else if (n < expected && ctx != null && tries < WAIT_TRIES + 12) scheduleSubmit(master, expected, tries + 1);   // still not there: slower fallback
        }
    }
    /** Runs about a minute later, outside the queueable chain (trial orgs allow 5 chained jobs). */
    public static void scheduleSubmit(Id master, Integer expected, Integer tries) {
        Datetime t = Datetime.now().addSeconds(70);
        System.schedule('BYTP submit ' + master + ' ' + tries + ' ' + t.getTime(), t.format('s m H d M \'?\' yyyy'), new Submitter(master, expected, tries));
    }
    public static Integer submitSubOrders(Id master) {
        Integer n = 0;
        for (Order s : [SELECT Id FROM Order WHERE vlocity_cmt__ParentOrderId__c = :master AND Status = 'Draft']) { submit(s.Id); n++; }
        return n;
    }
    /** Submits a sub-order to Industries Order Management (decomposition + orchestration plan); OM activates it and creates the assets.
     *  The demo fulfilment is only a safety net if OM leaves the sub-order in Draft. */
    /** Billing account of the business account (ESM hierarchy: Business → Billing / Service (site) / Subscriber). */
    public static Id billingAccount(Id acc) {
        List<Account> b = [SELECT Id FROM Account WHERE ParentId = :acc AND RecordType.DeveloperName = 'Billing' ORDER BY CreatedDate LIMIT 1];
        return b.isEmpty() ? null : b[0].Id;
    }
    public static void submit(Id subOrder) {
        // every line is billed to the customer's billing account, so the assets inherit it
        Id bacc = [SELECT AccountId FROM Order WHERE Id = :subOrder].AccountId;
        Id bill = billingAccount(bacc);
        if (bill != null) {   // ESM defaults the billing account to the business account: point it to the billing account
            List<OrderItem> its = [SELECT Id FROM OrderItem WHERE OrderId = :subOrder AND (vlocity_cmt__BillingAccountId__c = null OR vlocity_cmt__BillingAccountId__c = :bacc)];
            for (OrderItem i : its) i.vlocity_cmt__BillingAccountId__c = bill;
            if (!its.isEmpty()) update its;
        }
        // change orders (MACD): keep each line on the service account of the asset it changes
        List<OrderItem> chg = [SELECT Id, vlocity_cmt__AssetId__c, vlocity_cmt__ServiceAccountId__c FROM OrderItem WHERE OrderId = :subOrder AND vlocity_cmt__AssetId__c != null];
        if (!chg.isEmpty()) {
            Set<Id> aids = new Set<Id>();
            for (OrderItem i : chg) aids.add(i.vlocity_cmt__AssetId__c);
            Map<Id, Asset> am = new Map<Id, Asset>([SELECT Id, vlocity_cmt__ServiceAccountId__c FROM Asset WHERE Id IN :aids]);
            List<OrderItem> upd = new List<OrderItem>();
            for (OrderItem i : chg) {
                Asset a = am.get(i.vlocity_cmt__AssetId__c);
                if (a != null && a.vlocity_cmt__ServiceAccountId__c != null && a.vlocity_cmt__ServiceAccountId__c != i.vlocity_cmt__ServiceAccountId__c) { i.vlocity_cmt__ServiceAccountId__c = a.vlocity_cmt__ServiceAccountId__c; upd.add(i); }
            }
            if (!upd.isEmpty()) update upd;
        }
        try { if (!Test.isRunningTest()) vlocity_cmt.SimpleDecompositionController.decomposeAndCreatePlan(subOrder); } catch (Exception e) { System.debug(LoggingLevel.ERROR, 'OM submit failed: ' + e.getMessage()); }
        Order s = [SELECT Status FROM Order WHERE Id = :subOrder];
        if (s.Status != 'Activated' && [SELECT COUNT() FROM Asset WHERE vlocity_cmt__OrderProductId__r.OrderId = :subOrder] == 0) demoFulfil(subOrder);
        // keep the subscriber's mobile number on the line (root asset)
        List<Asset> roots = [SELECT Id, vlocity_cmt__OrderProductId__r.vlocity_cmt__OrderMemberId__r.vlocity_cmt__MSISDN__c FROM Asset
            WHERE vlocity_cmt__OrderProductId__r.OrderId = :subOrder AND vlocity_cmt__ParentItemId__c = null AND SerialNumber = null];
        for (Asset a : roots) {
            String kept = a.vlocity_cmt__OrderProductId__r == null || a.vlocity_cmt__OrderProductId__r.vlocity_cmt__OrderMemberId__r == null ? null : a.vlocity_cmt__OrderProductId__r.vlocity_cmt__OrderMemberId__r.vlocity_cmt__MSISDN__c;
            a.SerialNumber = String.isNotBlank(kept) ? kept : newNumber(a.Id);   // no number to port: Bouygues assigns a new one
        }
        if (!roots.isEmpty()) update roots;
    }
    /** New Bouygues mobile number for a line ordered without portability (07 range, stable for the line). */
    public static String newNumber(Id lineId) {
        Integer h = Math.abs(String.valueOf(lineId).hashCode());
        String d = String.valueOf(Math.mod(h, 1000000)).leftPad(6, '0');
        return '07 81 ' + d.substring(0, 2) + ' ' + d.substring(2, 4) + ' ' + d.substring(4, 6);
    }
    public static void demoFulfil(Id subOrder) {
        Order s = [SELECT Id, AccountId, ContractId, vlocity_cmt__ParentOrderId__r.vlocity_cmt__EnterpriseOrderId__c FROM Order WHERE Id = :subOrder];
        List<OrderItem> items = [SELECT Id, Product2Id, Product2.Name, Quantity, UnitPrice, vlocity_cmt__AssetReferenceId__c, vlocity_cmt__ParentItemId__c, vlocity_cmt__RootItemId__c,
            vlocity_cmt__ServiceAccountId__c, vlocity_cmt__BillingAccountId__c, vlocity_cmt__RecurringCharge__c, vlocity_cmt__RecurringTotal__c, vlocity_cmt__EffectiveRecurringTotal__c,
            vlocity_cmt__OrderMemberId__r.vlocity_cmt__MSISDN__c, vlocity_cmt__OneTimeTotal__c, vlocity_cmt__RecurringManualDiscount__c, vlocity_cmt__LineNumber__c, vlocity_cmt__AttributeSelectedValues__c
            FROM OrderItem WHERE OrderId = :subOrder ORDER BY vlocity_cmt__LineNumber__c];
        Contract c = activeContract(s.AccountId);
        List<Asset> assets = new List<Asset>();
        for (OrderItem i : items) assets.add(new Asset(Name = i.Product2.Name, AccountId = s.AccountId, Product2Id = i.Product2Id, Quantity = i.Quantity, Price = i.UnitPrice,
            Status = 'Installed', SerialNumber = i.vlocity_cmt__ParentItemId__c == null && i.vlocity_cmt__OrderMemberId__r != null ? i.vlocity_cmt__OrderMemberId__r.vlocity_cmt__MSISDN__c : null, PurchaseDate = Date.today(), InstallDate = Date.today(), vlocity_cmt__OrderId__c = subOrder, vlocity_cmt__OrderProductId__c = i.Id,
            vlocity_cmt__AssetReferenceId__c = i.vlocity_cmt__AssetReferenceId__c, vlocity_cmt__ParentItemId__c = i.vlocity_cmt__ParentItemId__c, vlocity_cmt__RootItemId__c = i.vlocity_cmt__RootItemId__c,
            vlocity_cmt__ServiceAccountId__c = i.vlocity_cmt__ServiceAccountId__c, vlocity_cmt__BillingAccountId__c = i.vlocity_cmt__BillingAccountId__c,
            vlocity_cmt__RecurringCharge__c = i.vlocity_cmt__RecurringCharge__c, vlocity_cmt__RecurringTotal__c = i.vlocity_cmt__RecurringTotal__c,
            vlocity_cmt__EffectiveRecurringTotal__c = i.vlocity_cmt__EffectiveRecurringTotal__c, vlocity_cmt__RecurringManualDiscount__c = i.vlocity_cmt__RecurringManualDiscount__c,
            vlocity_cmt__LineNumber__c = i.vlocity_cmt__LineNumber__c, vlocity_cmt__AttributeSelectedValues__c = i.vlocity_cmt__AttributeSelectedValues__c,
            vlocity_cmt__ProvisioningStatus__c = 'Active', vlocity_cmt__ContractId__c = c == null ? null : c.Id, vlocity_cmt__Action__c = 'Add'));
        insert assets;
        update new Order(Id = subOrder, Status = 'Activated', vlocity_cmt__OrderStatus__c = 'Activated', vlocity_cmt__FulfilmentStatus__c = 'Activated');
    }
    static BYTP_CartPricing.Input input(Id cart) { BYTP_CartPricing.Input i = new BYTP_CartPricing.Input(); i.cartId = cart; return i; }

    // ---------- amendment when a profile is full ----------
    public class AmendmentResult { @AuraEnabled public Boolean ok = false; @AuraEnabled public String message; @AuraEnabled public String quoteId; @AuraEnabled public String quoteNumber; }
    public static AmendmentResult requestAmendment(Id acc, String profileName, Integer extraLines, String requestedBy) {
        AmendmentResult r = new AmendmentResult();
        Profile p = profile(acc, profileName);
        Contract c = activeContract(acc);
        if (p == null || c == null || !MOBILE.contains(p.name)) { r.message = 'No mobile profile named "' + profileName + '" in your contract.'; return r; }
        if (backOffice()) {
            EventBus.publish(new BYTP_Portal_Request__e(Action__c = 'amend', AccountId__c = acc, ProfileName__c = p.name, Quantity__c = extraLines, RequestedBy__c = requestedBy));
            r.ok = true;
            r.message = 'Amendment requested for ' + extraLines + ' extra ' + p.name + ' line(s) only, at your contracted price of €' + p.price.setScale(2)
                + '/month, co-terminated with contract ' + c.ContractNumber + '. Your Bouygues account manager prepares the amendment quote for signature; once signed, the '
                + p.name + ' profile goes from ' + p.contracted.intValue() + ' to ' + (p.contracted.intValue() + extraLines) + ' lines.';
            return r;
        }
        Account a = [SELECT Name FROM Account WHERE Id = :acc];
        Opportunity o = new Opportunity(Name = (a.Name + ' – Avenant +' + extraLines + ' ' + p.name).left(120), AccountId = acc, StageName = 'Proposal/Price Quote', CloseDate = Date.today().addDays(14),
            ContractId = c.Id, Description = 'Amendment request from the Bouygues Pro portal' + (String.isBlank(requestedBy) ? '' : ' by ' + requestedBy) + ': ' + extraLines + ' extra ' + p.name
                + ' line(s) at the contracted price (€' + p.price.setScale(2) + '/month, ' + p.discount + ' % below list), co-terminated with contract ' + c.ContractNumber + ' (ends ' + c.EndDate.format() + ').');
        insert o;
        BYTP_StartProfileQuote.Input si = new BYTP_StartProfileQuote.Input(); si.opportunityId = o.Id; si.quoteName = (a.Name + ' – Avenant contrat ' + c.ContractNumber + ' (+' + extraLines + ' ' + p.name + ')').left(80);
        Id q = (Id) BYTP_StartProfileQuote.start(new List<BYTP_StartProfileQuote.Input>{ si })[0].quoteId;
        update new Quote(Id = q, ContractId = c.Id, vlocity_cmt__FrameContractId__c = c.Id, Description = o.Description);
        BYTP_PlaceProfileTemplate.Input pi = new BYTP_PlaceProfileTemplate.Input(); pi.quoteId = q; pi.templateName = 'Profil ' + p.name; pi.profileName = p.name; pi.slots = extraLines;
        BYTP_PlaceProfileTemplate.place(new List<BYTP_PlaceProfileTemplate.Input>{ pi });
        if (p.discount > 0) BYTP_Deal.setDiscount(q, p.name, p.discount);
        if (!Test.isRunningTest()) System.enqueueJob(new Reprice(q, p.price));
        r.ok = true; r.quoteId = q; r.quoteNumber = [SELECT QuoteNumber FROM Quote WHERE Id = :q].QuoteNumber;
        r.message = 'Amendment quote ' + r.quoteNumber + ' created for ' + extraLines + ' extra ' + p.name + ' line(s) only, at your contracted price of €' + p.price.setScale(2)
            + '/month, co-terminated with contract ' + c.ContractNumber + '. Your Bouygues account manager will send it for signature; once signed, the ' + p.name
            + ' profile goes from ' + p.contracted.intValue() + ' to ' + (p.contracted.intValue() + extraLines) + ' lines.';
        return r;
    }
    public class UpgradeJob implements Queueable, Database.AllowsCallouts {
        Id acc; String profileName; String pkg; String scope; String requestedBy;
        public UpgradeJob(Id acc, String profileName, String pkg, String scope, String requestedBy) { this.acc = acc; this.profileName = profileName; this.pkg = pkg; this.scope = scope; this.requestedBy = requestedBy; }
        public void execute(QueueableContext ctx) { BYTP_Upgrade.requestUpgrade(acc, profileName, pkg, requestedBy, scope); }
    }
    public class AmendJob implements Queueable, Database.AllowsCallouts {
        Id acc; String profileName; Integer extra; String requestedBy;
        public AmendJob(Id acc, String profileName, Integer extra, String requestedBy) { this.acc = acc; this.profileName = profileName; this.extra = extra; this.requestedBy = requestedBy; }
        public void execute(QueueableContext ctx) { requestAmendment(acc, profileName, extra, requestedBy); }
    }
    /** Prices the amendment quote, then sets the discount that gives the contracted unit price (the amendment keeps the contract price whatever the volume tier), then reprices. */
    public class Reprice implements Queueable, Database.AllowsCallouts {
        Id cart; Decimal target;
        public Reprice(Id cart) { this(cart, null); }
        public Reprice(Id cart, Decimal target) { this.cart = cart; this.target = target; }
        public void execute(QueueableContext ctx) {
            BYTP_CartPricing.reprice(new List<BYTP_CartPricing.Input>{ input(cart) });
            if (target != null && applyQuoteContractPrice(cart, target) && !Test.isRunningTest()) System.enqueueJob(new Reprice(cart, null));
        }
    }
    public static Boolean applyQuoteContractPrice(Id quoteId, Decimal target) {
        List<QuoteLineItem> plans = [SELECT Id, vlocity_cmt__RecurringCharge__c FROM QuoteLineItem WHERE QuoteId = :quoteId AND vlocity_cmt__RecurringCharge__c > 0 AND Product2.ProductCode LIKE 'BYTP_MOB_PLAN%'];
        for (QuoteLineItem l : plans) l.vlocity_cmt__RecurringManualDiscount__c = target < l.vlocity_cmt__RecurringCharge__c ? ((1 - target / l.vlocity_cmt__RecurringCharge__c) * 100).setScale(4) : 0;
        update plans;
        return !plans.isEmpty();
    }
    /** After signature: adds the amendment quantity to the framework contract line of the profile. */
    public static String applyAmendment(Id quoteId) {
        Quote q = [SELECT ContractId, Contract.ContractNumber FROM Quote WHERE Id = :quoteId];
        if (q.ContractId == null) return 'This quote is not an amendment of a contract.';
        if (BYTP_Upgrade.isContentChange(quoteId)) return BYTP_Upgrade.apply(quoteId);   // content change: end-date the line, add the new one
        List<String> done = new List<String>();
        for (BYTP_Deal.Profile p : BYTP_Deal.profiles(quoteId)) {
            if (!MOBILE.contains(p.name)) continue;
            for (vlocity_cmt__ContractLineItem__c l : [SELECT Id, vlocity_cmt__Quantity__c, vlocity_cmt__RecurringCharge__c FROM vlocity_cmt__ContractLineItem__c
                    WHERE vlocity_cmt__ContractId__c = :q.ContractId AND vlocity_cmt__ContractGroupId__r.Name = :p.name AND vlocity_cmt__LineStatus__c != 'Inactive' LIMIT 1]) {
                Decimal before = nz(l.vlocity_cmt__Quantity__c);
                l.vlocity_cmt__Quantity__c = before + p.lines;
                l.vlocity_cmt__RecurringTotal__c = (l.vlocity_cmt__Quantity__c * nz(l.vlocity_cmt__RecurringCharge__c)).setScale(2);
                update l;
                done.add(p.name + ' ' + before.intValue() + ' → ' + l.vlocity_cmt__Quantity__c.intValue());
            }
        }
        update new Quote(Id = quoteId, Status = 'Accepted');
        return 'Contract ' + q.Contract.ContractNumber + ' updated: ' + String.join(done, ', ') + '.';
    }

    // ---------- lines, changes, checks ----------
    public class Line { @AuraEnabled public String assetId; @AuraEnabled public String subscriber; @AuraEnabled public String profile; @AuraEnabled public String offer; @AuraEnabled public String phone; @AuraEnabled public String msisdn; @AuraEnabled public String status; @AuraEnabled public Decimal monthly; @AuraEnabled public String since; @AuraEnabled public String serviceAccountId; }
    public static List<Line> lines(Id acc, String search, String profileName, Integer max) {
        Map<Id, String> profileByProduct = new Map<Id, String>();
        for (Profile p : profiles(acc)) if (p.productId != null) for (Id pid : p.products) profileByProduct.put(pid, p.name);
        String k = String.isBlank(search) ? null : '%' + search.trim() + '%';
        List<Asset> roots = [SELECT Id, Name, Product2Id, Status, vlocity_cmt__EffectiveRecurringTotal__c, InstallDate, vlocity_cmt__ServiceAccountId__c, vlocity_cmt__ServiceAccountId__r.Name,
            vlocity_cmt__AssetReferenceId__c, SerialNumber, vlocity_cmt__ProvisioningStatus__c, vlocity_cmt__OrderProductId__r.vlocity_cmt__OrderMemberId__r.vlocity_cmt__MSISDN__c
            FROM Asset WHERE AccountId = :acc AND vlocity_cmt__ParentItemId__c = null AND Product2Id IN :profileByProduct.keySet()
            AND (vlocity_cmt__ServiceAccountId__r.Name LIKE :(k == null ? '%' : k) OR Name LIKE :(k == null ? '%' : k)) ORDER BY InstallDate DESC NULLS LAST, CreatedDate DESC LIMIT 2000];
        Set<Id> svc = new Set<Id>();
        for (Asset a : roots) if (a.vlocity_cmt__ServiceAccountId__c != null) svc.add(a.vlocity_cmt__ServiceAccountId__c);
        Map<String, String> phoneByRoot = new Map<String, String>();
        for (Asset c : [SELECT Name, vlocity_cmt__ServiceAccountId__c FROM Asset WHERE AccountId = :acc AND vlocity_cmt__ServiceAccountId__c IN :svc AND Product2.ProductCode LIKE 'BYTP_HS_%'])
            phoneByRoot.put(c.vlocity_cmt__ServiceAccountId__c, c.Name);
        List<Line> res = new List<Line>();
        for (Asset a : roots) {
            String prof = profileByProduct.get(a.Product2Id);
            if (String.isNotBlank(profileName) && prof != profileName) continue;
            Line l = new Line(); l.assetId = a.Id; l.subscriber = a.vlocity_cmt__ServiceAccountId__r == null ? '' : a.vlocity_cmt__ServiceAccountId__r.Name; l.profile = prof; l.offer = a.Name;
            l.phone = phoneByRoot.get(a.vlocity_cmt__ServiceAccountId__c); l.msisdn = a.vlocity_cmt__OrderProductId__r == null || a.vlocity_cmt__OrderProductId__r.vlocity_cmt__OrderMemberId__r == null || a.vlocity_cmt__OrderProductId__r.vlocity_cmt__OrderMemberId__r.vlocity_cmt__MSISDN__c == null ? a.SerialNumber : a.vlocity_cmt__OrderProductId__r.vlocity_cmt__OrderMemberId__r.vlocity_cmt__MSISDN__c;
            String prov = a.vlocity_cmt__ProvisioningStatus__c;
            l.status = (a.Status == 'Obsolete' || prov == 'Deleted' || prov == 'Disconnected') ? 'Disconnected' : ((a.Status == 'Registered' || prov == 'Suspended') ? 'Suspended' : 'Active'); l.monthly = nz(a.vlocity_cmt__EffectiveRecurringTotal__c);
            l.since = a.InstallDate == null ? null : String.valueOf(a.InstallDate); l.serviceAccountId = a.vlocity_cmt__ServiceAccountId__c;
            res.add(l);
            if (max != null && res.size() >= max) break;
        }
        return res;
    }
    public class OrderInfo { @AuraEnabled public String id; @AuraEnabled public String orderNumber; @AuraEnabled public String name; @AuraEnabled public String status; @AuraEnabled public String created; @AuraEnabled public Integer subOrders = 0; @AuraEnabled public Integer activated = 0; @AuraEnabled public String profile; @AuraEnabled public Integer lines = 0; }
    public static List<OrderInfo> orders(Id acc, Integer max) {
        List<OrderInfo> res = new List<OrderInfo>();
        Map<Id, OrderInfo> byEo = new Map<Id, OrderInfo>();
        for (Order e : [SELECT Id, OrderNumber, Name, Status, CreatedDate, (SELECT Name FROM vlocity_cmt__OrderGroups__r LIMIT 1), (SELECT Id FROM vlocity_cmt__OrderMembers__r)
                FROM Order WHERE AccountId = :acc AND RecordType.DeveloperName = 'EnterpriseOrder' ORDER BY CreatedDate DESC LIMIT :(max == null ? 50 : max)]) {
            OrderInfo i = new OrderInfo(); i.id = e.Id; i.orderNumber = e.OrderNumber; i.name = e.Name; i.created = e.CreatedDate.format('yyyy-MM-dd HH:mm');
            i.profile = e.vlocity_cmt__OrderGroups__r.isEmpty() ? null : e.vlocity_cmt__OrderGroups__r[0].Name; i.lines = e.vlocity_cmt__OrderMembers__r.size();
            res.add(i); byEo.put(e.Id, i);
        }
        for (Order s : [SELECT Status, vlocity_cmt__ParentOrderId__r.vlocity_cmt__EnterpriseOrderId__c FROM Order WHERE vlocity_cmt__ParentOrderId__r.vlocity_cmt__EnterpriseOrderId__c IN :byEo.keySet()]) {
            OrderInfo i = byEo.get((Id) s.vlocity_cmt__ParentOrderId__r.vlocity_cmt__EnterpriseOrderId__c);
            i.subOrders++; if (s.Status == 'Activated') i.activated++;
        }
        for (OrderInfo i : res) { if (i.subOrders > i.lines) i.lines = i.subOrders; }
        for (OrderInfo i : res) i.status = i.subOrders == 0 ? 'Creating final orders' : (i.activated == i.subOrders ? 'Completed' : 'In progress (' + i.activated + '/' + i.subOrders + ' lines active)');
        return res;
    }
    public class ChangeResult { @AuraEnabled public Boolean ok = false; @AuraEnabled public String message; @AuraEnabled public String caseNumber; @AuraEnabled public Integer linesAffected = 0; }
    /** MACD request on one line or a whole profile (suspend, reactivate, disconnect, change profile, replace device); approval and execution by Bouygues back office. */
    /** Mobile number reduced to its national digits: "06 60 10 00 00", "06.60.10.00.00" and "+33 6 60 10 00 00" all give "0660100000". */
    @TestVisible static String digitsOf(String v) {
        String d = v == null ? '' : v.replaceAll('[^0-9]', '');
        if (d.startsWith('33') && d.length() == 11) d = '0' + d.substring(2);
        return d;
    }
    static List<String> assetIdsOf(List<Line> ls) { List<String> r = new List<String>(); for (Line l : ls) r.add(l.assetId); return r; }
    public static ChangeResult requestChange(Id acc, String subscriberOrAssetId, String profileName, String changeType, String newProfile, String details) {
        ChangeResult r = new ChangeResult();
        List<Line> target = new List<Line>();
        if (String.isNotBlank(subscriberOrAssetId)) {
            String num = digitsOf(subscriberOrAssetId);
            for (Line l : lines(acc, null, null, null)) if (l.assetId == subscriberOrAssetId || (l.subscriber != null && l.subscriber.equalsIgnoreCase(subscriberOrAssetId.trim()))
                || (num.length() >= 9 && l.msisdn != null && digitsOf(l.msisdn) == num)) target.add(l);
        } else if (String.isNotBlank(profileName)) target = lines(acc, null, profileName, null);
        if (target.isEmpty()) { r.message = 'No line found for ' + (String.isNotBlank(subscriberOrAssetId) ? subscriberOrAssetId : 'profile ' + profileName) + '.'; return r; }
        if (String.isNotBlank(subscriberOrAssetId) && target.size() > 1) {
            List<String> nums = new List<String>();
            for (Line l : target) if (nums.size() < 5) nums.add(l.msisdn + ' (' + l.profile + ')');
            r.message = target.size() + ' lines belong to ' + subscriberOrAssetId + ': ' + String.join(nums, ', ') + '. Which mobile number should I change?';
            return r;
        }
        List<String> lineDesc = new List<String>();
        for (Line l : target) lineDesc.add('- ' + l.subscriber + ' (' + l.profile + ', ' + l.offer + (l.msisdn == null ? '' : ', ' + l.msisdn) + ')');
        Case c = new Case(AccountId = acc, Subject = ('MACD – ' + changeType + ' – ' + (target.size() == 1 ? target[0].subscriber : target.size() + ' lines ' + (profileName == null ? '' : profileName))).left(255),
            Type = 'Question', Origin = 'Web', Status = 'New', Priority = target.size() > 10 ? 'High' : 'Medium',
            Description = ('Change requested from the Bouygues Pro portal: ' + changeType + (String.isBlank(newProfile) ? '' : ' to profile ' + newProfile) + (String.isBlank(details) ? '' : '. ' + details)
                + '\nLines (' + target.size() + '):\n' + String.join(lineDesc, '\n')
                + '\n' + BYTP_Macd.ASSET_TAG + String.join(assetIdsOf(target), ',')).left(32000));
        insert c;
        r.ok = true; r.linesAffected = target.size(); r.caseNumber = [SELECT CaseNumber FROM Case WHERE Id = :c.Id].CaseNumber;
        r.message = 'Change request ' + r.caseNumber + ' created: ' + changeType + ' for ' + target.size() + ' line(s). Bouygues will confirm and apply it (an ESM change order on the assets).';
        return r;
    }
    public class Check { @AuraEnabled public Boolean ok; @AuraEnabled public String message; }
    public static Check checkSubscriber(Id acc, String search) {
        Check c = new Check();
        List<Line> ls = lines(acc, search, null, 5);
        c.ok = !ls.isEmpty();
        if (ls.isEmpty()) { c.message = 'No active line for "' + search + '" in your fleet. It can be ordered as a new line.'; return c; }
        List<String> s = new List<String>();
        for (Line l : ls) s.add(l.subscriber + ': ' + l.profile + ' (' + l.offer + (l.phone == null ? '' : ', ' + l.phone) + '), ' + l.status + (l.since == null ? '' : ' since ' + l.since));
        c.message = String.join(s, '; ');
        return c;
    }
    /** RIO (relevé d'identité opérateur) check for number portability: format OO + P/E + 6 chars + 3-char key, number must be a French mobile. */
    public static Check checkRio(String msisdn, String rio) {
        Check c = new Check();
        String n = msisdn == null ? '' : msisdn.replaceAll('[^0-9]', '');
        if (n.startsWith('33')) n = '0' + n.substring(2);
        String r = rio == null ? '' : rio.trim().toUpperCase();
        Map<String, String> ops = new Map<String, String>{ '01' => 'Orange', '02' => 'SFR', '03' => 'Bouygues Telecom', '04' => 'Free Mobile' };
        if (!Pattern.matches('0[67][0-9]{8}', n)) { c.ok = false; c.message = 'Number ' + msisdn + ' is not a French mobile number (06 or 07).'; return c; }
        if (!Pattern.matches('[0-9]{2}[PE][A-Z0-9]{6}[A-Z0-9]{3}', r)) { c.ok = false; c.message = 'RIO ' + rio + ' is not valid: it has 12 characters (operator code, P or E, 6 characters, 3-character key). The user gets it by calling 3179.'; return c; }
        String op = ops.containsKey(r.substring(0, 2)) ? ops.get(r.substring(0, 2)) : 'another operator';
        if (r.startsWith('03')) { c.ok = false; c.message = 'This number is already with Bouygues Telecom: no portability needed, transfer the line instead.'; return c; }
        c.ok = true; c.message = 'RIO valid: ' + n + ' can be ported from ' + op + ' (' + (r.substring(2, 3) == 'E' ? 'business' : 'consumer') + ' line). Porting takes 3 working days after activation.';
        return c;
    }

    // ---------- requests from unlicensed users (portal admin, service agent) ----------
    /** ESM services need a Communications Cloud package license: portal users and the agent user hand the work to the licensed integration user. */
    /** True when the ESM quote and template services must run in the back office: portal users (and unlicensed users) cannot apply templates on a quote. */
    public static Boolean backOffice() { return Test.isRunningTest() ? forceUnlicensed : (!UserInfo.isCurrentUserLicensed('vlocity_cmt') || UserInfo.getUserType() != 'Standard'); }
    public static Boolean esmLicensed() { return Test.isRunningTest() ? !forceUnlicensed : UserInfo.isCurrentUserLicensed('vlocity_cmt'); }
    @TestVisible static Boolean forceUnlicensed = false;
    public static void processEvents(List<BYTP_Portal_Request__e> events) {
        for (BYTP_Portal_Request__e e : events) {
            try { process(e.Action__c, e.AccountId__c, e.ProfileName__c, e.Payload__c, e.Quantity__c == null ? null : e.Quantity__c.intValue(), e.RequestedBy__c); }
            catch (Exception ex) { System.debug(LoggingLevel.ERROR, 'BYTP portal request failed: ' + ex.getMessage() + ' ' + ex.getStackTraceString()); }
        }
    }
    public static void process(String action, String accountId, String profileName, String payload, Integer quantity, String requestedBy) {
        Id acc = Id.valueOf(accountId);
        if (action == 'order') orderLines(acc, profileName, (List<Subscriber>) JSON.deserialize(payload, List<Subscriber>.class), false);
        else if (action == 'tplsync') { BYTP_TemplateSync.Step st = (BYTP_TemplateSync.Step) JSON.deserialize(payload, BYTP_TemplateSync.Step.class); if (Test.isRunningTest()) BYTP_TemplateSync.run(st); else System.enqueueJob(new BYTP_TemplateSync.Job(st)); }
        else if (action == 'submit') {
            Integer t = quantity == null ? 0 : quantity;
            if (Test.isRunningTest()) return;
            if (requestedBy == WAITING && t >= QUICK_TRIES) System.enqueueJob(new SubmitJob(Id.valueOf(payload), t), 1);   // one minute later
            else System.enqueueJob(new SubmitJob(Id.valueOf(payload), t));
        }
        else if (action == 'upgrade') {
            Map<String, Object> m = (Map<String, Object>) JSON.deserializeUntyped(payload);
            if (Test.isRunningTest()) BYTP_Upgrade.requestUpgrade(acc, profileName, (String) m.get('package'), requestedBy, (String) m.get('scope'));
            else System.enqueueJob(new UpgradeJob(acc, profileName, (String) m.get('package'), (String) m.get('scope'), requestedBy));
        }
                else if (action == 'amend') { if (Test.isRunningTest()) requestAmendment(acc, profileName, quantity, requestedBy); else System.enqueueJob(new AmendJob(acc, profileName, quantity, requestedBy)); }
    }

    // ---------- helpers ----------
    public static Map<String, Object> ip(String name, Map<String, Object> input) {
        if (Test.isRunningTest()) return mocks.containsKey(name) ? mocks.get(name) : new Map<String, Object>();
        Object r = vlocity_cmt.IntegrationProcedureService.runIntegrationService(name, input, new Map<String, Object>());
        return r instanceof Map<String, Object> ? (Map<String, Object>) r : new Map<String, Object>{ 'result' => r };
    }
    @TestVisible static Map<String, Map<String, Object>> mocks = new Map<String, Map<String, Object>>();
    static Decimal nz(Decimal d) { return d == null ? 0 : d; }
    public static String toJson(Object o) { return JSON.serialize(o, true); }
}
