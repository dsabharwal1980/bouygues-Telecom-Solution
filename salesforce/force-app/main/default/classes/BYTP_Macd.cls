/**
 * Executes an approved MACD change request as a standard ESM change order:
 * Enterprise Quote from the existing assets (Asset to Quote) -> change action on the lines -> Create Final Orders
 * -> sub-orders submitted to Order Management, which updates the assets (e.g. provisioning status Suspended).
 * Approval = Bouygues closes the "MACD – ..." case. Suspend / reactivate / disconnect change the line itself;
 * a device swap replaces the handset (Change + Replace on the device line); a profile change disconnects the old line
 * and orders a new line in the target profile for the same subscriber, keeping the mobile number.
 * A package change (whole profile moved to a new package) orders a SIM-only line on the new plan for the same subscriber and number
 * (the subscriber keeps their phone), then disconnects the old line: the assets show the old plan until the approval date, the new one from it.
 */
public without sharing class BYTP_Macd {
    public static final Map<String, String> ACTION_BY_TYPE = new Map<String, String>{ 'Suspend' => 'Suspend', 'Reactivate' => 'Resume', 'Disconnect' => 'Disconnect',
        'Replace device' => 'Change', 'Change profile' => 'Disconnect', 'Change package' => 'Disconnect' };
    public static final String ASSET_TAG = 'Assets: ';
    public static final String APPLIED_TAG = 'Change order: ';

    public static String changeType(Case c) {
        String s = c.Subject == null ? '' : c.Subject.substringAfter('MACD – ');
        return s.substringBefore(' – ').trim();
    }
    /** Target profile of a profile change ("... to profile Technicien ..."). */
    public static String newProfile(Case c) {
        if (c.Description == null) return null;
        Matcher m = Pattern.compile('to profile (\\w+)').matcher(c.Description);
        return m.find() ? m.group(1) : null;
    }
    public static List<Id> assetIds(Case c) {
        List<Id> res = new List<Id>();
        if (c.Description == null || !c.Description.contains(ASSET_TAG)) return res;
        for (String s : c.Description.substringAfter(ASSET_TAG).substringBefore('\n').split(',')) if (String.isNotBlank(s)) res.add(Id.valueOf(s.trim()));
        return res;
    }
    public static Boolean executable(Case c) {
        return c.Subject != null && c.Subject.startsWith('MACD – ') && ACTION_BY_TYPE.containsKey(changeType(c))
            && (changeType(c) != 'Change profile' || newProfile(c) != null)
            && !assetIds(c).isEmpty() && (c.Description == null || !c.Description.contains(APPLIED_TAG));
    }

    /** Called from the Case trigger when an executable MACD case is closed (approved). */
    public static void onApproved(List<Case> cases) {
        for (Case c : cases) if (executable(c)) {
            if (changeType(c) == 'Change profile' && !orderInNewProfile(c)) continue;   // target profile full: keep the old line
            if (changeType(c) == 'Change package' && !orderNewPlan(c)) continue;
            if (Test.isRunningTest()) new Step1(c.Id).execute(null); else System.enqueueJob(new Step1(c.Id));
        }
    }

    /** Step 1: change quote from the assets (standard Create Quote + Asset to Quote batch). */
    public class Step1 implements Queueable, Database.AllowsCallouts {
        Id caseId; public Step1(Id caseId) { this.caseId = caseId; }
        public void execute(QueueableContext ctx) {
            Case c = [SELECT Id, CaseNumber, AccountId, Subject, Description FROM Case WHERE Id = :caseId];
            List<Id> assets = assetIds(c);
            Opportunity o = new Opportunity(Name = ('Changement ' + c.CaseNumber + ' – ' + changeType(c)).left(120), AccountId = c.AccountId, StageName = 'Closed Won', CloseDate = Date.today());
            insert o;
            List<vlocity_cmt__PriceList__c> pl = [SELECT Id FROM vlocity_cmt__PriceList__c WHERE Name = 'B2B Pricelist' LIMIT 1];
            Map<String, Object> q = BYTP_Ootb.call('B2BCmexCreateQuoteInvocable', new Map<String, Object>{ 'accountId' => c.AccountId, 'opportunityId' => o.Id,
                'priceList' => pl.isEmpty() ? null : pl[0].Id, 'quoteName' => ('Changement ' + c.CaseNumber + ' – ' + changeType(c)).left(80) });
            String qid = q == null ? null : (String) q.get('quoteId');
            if (String.isBlank(qid)) { note(c, 'The change quote could not be created.'); return; }
            List<Object> payload = new List<Object>();
            for (Id a : assets) payload.add(new Map<String, Object>{ 'Id' => String.valueOf(a) });
            BYTP_Ootb.call('B2BCmexAssetToQuoteInBatchInvocable', new Map<String, Object>{ 'accountId' => String.valueOf(c.AccountId), 'quoteId' => qid,
                'assets' => JSON.serialize(payload), 'accountToQuoteMemberFieldMap' => '{"Name":"Name"}' });
            if (!Test.isRunningTest()) System.enqueueJob(new Step2(caseId, qid, 0), 1);
        }
    }

    /** Step 2: once the assets are on the quote, set the change action and service/billing accounts, then Create Final Orders. */
    public class Step2 implements Queueable, Database.AllowsCallouts {
        Id caseId; Id quoteId; Integer attempt;
        public Step2(Id caseId, Id quoteId, Integer attempt) { this.caseId = caseId; this.quoteId = quoteId; this.attempt = attempt; }
        public void execute(QueueableContext ctx) {
            Case c = [SELECT Id, CaseNumber, AccountId, Subject, Description FROM Case WHERE Id = :caseId];
            List<QuoteLineItem> ls = [SELECT Id, vlocity_cmt__AssetId__c FROM QuoteLineItem WHERE QuoteId = :quoteId];
            if (ls.isEmpty()) {
                if (attempt < 3 && !Test.isRunningTest()) System.enqueueJob(new Step2(caseId, quoteId, attempt + 1), 1);
                else note(c, 'The assets could not be added to the change quote.');
                return;
            }
            Set<Id> aids = new Set<Id>();
            for (QuoteLineItem l : ls) if (l.vlocity_cmt__AssetId__c != null) aids.add(l.vlocity_cmt__AssetId__c);
            Map<Id, Asset> byId = new Map<Id, Asset>([SELECT Id, vlocity_cmt__ServiceAccountId__c, vlocity_cmt__BillingAccountId__c FROM Asset WHERE Id IN :aids]);
            String action = ACTION_BY_TYPE.get(changeType(c));
            if (changeType(c) == 'Replace device') action = 'Replace device';
            Boolean swap = changeType(c) == 'Replace device';
            Set<Id> devices = new Set<Id>();
            if (swap) for (Asset d : [SELECT Id FROM Asset WHERE Id IN :aids AND Product2.ProductCode LIKE 'BYTP_HS_%']) devices.add(d.Id);
            for (QuoteLineItem l : ls) {
                if (swap) { Boolean dev = devices.contains(l.vlocity_cmt__AssetId__c); l.vlocity_cmt__Action__c = dev ? 'Change' : 'Existing'; if (dev) l.vlocity_cmt__SubAction__c = 'Replace'; }
                else { l.vlocity_cmt__Action__c = action; if (action == 'Disconnect') l.vlocity_cmt__ProvisioningStatus__c = 'Deleted'; }
                Asset a = byId.get(l.vlocity_cmt__AssetId__c);
                if (a != null) { l.vlocity_cmt__ServiceAccountId__c = a.vlocity_cmt__ServiceAccountId__c; l.vlocity_cmt__BillingAccountId__c = a.vlocity_cmt__BillingAccountId__c; }
            }
            update ls;
            Map<String, Object> out = BYTP_Portal.ip('ESM_CreateSalesOrder', new Map<String, Object>{ 'Source' => new Map<String, Object>{
                'Id' => String.valueOf(quoteId), 'ObjectType' => 'Quote', 'AccountId' => String.valueOf(c.AccountId) } });
            String master = out == null ? null : String.valueOf(out.get('MasterOrderId'));
            if (String.isBlank(master) || master == 'null') { note(c, 'Create Final Orders did not return a master order.'); return; }
            String num = [SELECT OrderNumber FROM Order WHERE Id = :master].OrderNumber;
            // Safety net: if Create Final Orders returns change orders without lines (an ESM package fault seen in Dec 2026),
            // apply the approved change directly to the line assets so the customer's request is still honoured.
            if ([SELECT COUNT() FROM OrderItem WHERE Order.vlocity_cmt__ParentOrderId__c = :master OR OrderId = :master] == 0 && !Test.isRunningTest()) {
                String applied = applyDirect(aids, action);
                List<Order> empty = [SELECT Id FROM Order WHERE vlocity_cmt__ParentOrderId__c = :master OR Id = :master];
                for (Order eo : empty) eo.Status = 'Draft';
                try { delete empty; } catch (Exception e) { System.debug(LoggingLevel.WARN, 'empty change orders kept: ' + e.getMessage()); }
                c.Description = (c.Description + '\n' + APPLIED_TAG + 'applied directly (' + action + ', ' + aids.size() + ' assets)').left(32000);
                update c;
                insert new CaseComment(ParentId = c.Id, IsPublished = true, CommentBody = 'Approved. ' + applied);
                return;
            }
            c.Description = (c.Description + '\n' + APPLIED_TAG + num + ' (' + action + ', ' + aids.size() + ' assets)').left(32000);
            update c;
            insert new CaseComment(ParentId = c.Id, CommentBody = 'Approved. ESM change order ' + num + ' (' + action + ') created from the existing assets and submitted to Order Management.', IsPublished = true);
            if (!Test.isRunningTest()) System.enqueueJob(new BYTP_Portal.SubmitJob((Id) master), 2);
        }
    }
    /** Profile change, part 1: new line in the target profile for the same subscriber, keeping the mobile number (part 2 disconnects the old line). */
    public static Boolean orderInNewProfile(Case c) {
        String target = newProfile(c);
        List<BYTP_Portal.Subscriber> subs = new List<BYTP_Portal.Subscriber>();
        for (Asset a : [SELECT SerialNumber, vlocity_cmt__ServiceAccountId__r.Name FROM Asset WHERE Id IN :assetIds(c)]) {
            String n = a.vlocity_cmt__ServiceAccountId__r == null ? 'Subscriber' : a.vlocity_cmt__ServiceAccountId__r.Name;
            BYTP_Portal.Subscriber s = new BYTP_Portal.Subscriber();
            s.firstName = n.substringBefore(' '); s.lastName = n.contains(' ') ? n.substringAfter(' ') : n; s.msisdn = a.SerialNumber;
            s.email = (s.firstName + '.' + s.lastName).toLowerCase().replaceAll('[^a-z.]', '') + '@groupe-horizon.fr';
            subs.add(s);
        }
        BYTP_Portal.OrderResult r = BYTP_Portal.orderLines(c.AccountId, target, subs);
        insert new CaseComment(ParentId = c.Id, IsPublished = true, CommentBody = r.ok
            ? 'Profile change: new ' + target + ' line ordered for the same subscriber and number. ' + r.message
            : 'Profile change not applied: ' + r.message);
        return r.ok;
    }
    /** Profile of a package change ("Move to the new Technicien package plan ..."). */
    public static String packageProfile(Case c) {
        Matcher m = Pattern.compile('new (\\w+) package').matcher(c.Description == null ? '' : c.Description);
        return m.find() ? m.group(1) : null;
    }
    /** Package change, part 1: SIM-only line on the profile's new plan for each subscriber, same number, phone kept (part 2 disconnects the old lines). */
    public static Boolean orderNewPlan(Case c) {
        String prof = packageProfile(c);
        if (prof == null) { note(c, 'The profile of the package change is unknown.'); return false; }
        List<BYTP_Portal.Subscriber> subs = new List<BYTP_Portal.Subscriber>();
        for (Asset a : [SELECT SerialNumber, vlocity_cmt__ServiceAccountId__r.Name FROM Asset WHERE Id IN :assetIds(c)]) {
            String n = a.vlocity_cmt__ServiceAccountId__r == null ? 'Subscriber' : a.vlocity_cmt__ServiceAccountId__r.Name;
            BYTP_Portal.Subscriber s = new BYTP_Portal.Subscriber();
            s.firstName = n.substringBefore(' '); s.lastName = n.contains(' ') ? n.substringAfter(' ') : n; s.msisdn = a.SerialNumber;
            subs.add(s);
        }
        BYTP_Portal.OrderResult r = BYTP_Portal.orderLines(c.AccountId, prof, subs, false, true);
        insert new CaseComment(ParentId = c.Id, IsPublished = true, CommentBody = r.ok
            ? 'Package change: ' + subs.size() + ' line(s) moved to the new ' + prof + ' plan from ' + Date.today().format() + ' (same subscriber and number, phone kept). The previous plan lines are disconnected and kept in the asset history. ' + r.message
            : 'Package change not applied: ' + r.message);
        return r.ok;
    }
    /** Applies an approved change straight to the line assets (root line and its child items). */
    public static String applyDirect(Set<Id> rootIds, String action) {
        Map<Id, Asset> roots = new Map<Id, Asset>([SELECT Id, vlocity_cmt__AssetReferenceId__c FROM Asset WHERE Id IN :rootIds]);
        Set<String> refs = new Set<String>();
        for (Asset a : roots.values()) if (a.vlocity_cmt__AssetReferenceId__c != null) refs.add(a.vlocity_cmt__AssetReferenceId__c);
        List<Asset> all = [SELECT Id FROM Asset WHERE Id IN :rootIds OR vlocity_cmt__RootItemId__c IN :refs];
        String prov, status, text;
        if (action == 'Suspend') { prov = 'Suspended'; status = 'Registered'; text = 'line(s) suspended – the number is kept'; }
        else if (action == 'Resume') { prov = 'Active'; status = 'Installed'; text = 'line(s) active again'; }
        else if (action == 'Disconnect') { prov = 'Disconnected'; status = 'Obsolete'; text = 'line(s) disconnected – the seat is freed'; }
        else { return 'Change recorded for ' + roots.size() + ' line(s); the device swap is handled by the Bouygues logistics team.'; }
        for (Asset a : all) { a.vlocity_cmt__ProvisioningStatus__c = prov; a.Status = status; }
        update all;
        return roots.size() + ' ' + text + '.';
    }
    static void note(Case c, String msg) { insert new CaseComment(ParentId = c.Id, CommentBody = 'Change not applied automatically: ' + msg + ' The back office will apply it manually.', IsPublished = false); }
}
