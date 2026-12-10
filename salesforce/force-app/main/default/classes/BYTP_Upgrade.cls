/**
 * Content-change amendment of a framework contract profile (e.g. Technicien gets the Commercial package: 100 Go + Samsung).
 *  options()        upgrade menu = the other approved profile packages (catalog templates), list and indicative price
 *  requestUpgrade() amendment quote linked to the framework contract, chosen package placed on the profile group for all its seats
 *  apply()          after signature, depending on the scope chosen by the customer:
 *                   NEW_LINES  existing lines keep their package: the profile's contract line keeps the seats in use, a new line with the
 *                              new package takes the free seats (same group, same end date).
 *                   ALL_LINES  the profile's contract line is end-dated on the switch date (history) and a new line with the new package
 *                              takes all seats; one change request moves the existing lines to the new plan (they keep their phone).
 *                   The new contract line fires the order template sync: new lines get the new package.
 */
public without sharing class BYTP_Upgrade {
    public static final String CONTENT_TAG = '[CONTENT CHANGE]';
    public static final String NEW_LINES = 'NEW_LINES', ALL_LINES = 'ALL_LINES';
    public static String scopeOf(String description) { return description != null && description.contains('[SCOPE:' + NEW_LINES + ']') ? NEW_LINES : ALL_LINES; }

    public class Option {
        @AuraEnabled public String packageName;   // Directeur, Commercial, ... (profile package)
        @AuraEnabled public String templateName;  // Profil Commercial
        @AuraEnabled public String productId;
        @AuraEnabled public String productName;
        @AuraEnabled public String benefits;
        @AuraEnabled public Decimal listPrice;
        @AuraEnabled public Decimal indicativePrice;
    }
    public class Result {
        @AuraEnabled public Boolean ok = false; @AuraEnabled public String message; @AuraEnabled public String quoteId; @AuraEnabled public String quoteNumber;
    }

    /** Upgrade menu for a profile: every other approved mobile package, priced at the profile's current discount (indicative). */
    public static List<Option> options(Id acc, String profileName) { return options(BYTP_Portal.profile(acc, profileName)); }
    public static List<Option> options(BYTP_Portal.Profile p) {
        List<Option> res = new List<Option>();
        if (p == null || !BYTP_Portal.MOBILE.contains(p.name)) return res;
        Map<String, Decimal> listPrice = new Map<String, Decimal>();
        Map<Id, String> pkgByOrder = new Map<Id, String>();
        Map<String, String> pkgByTemplateName = new Map<String, String>();
        for (String pkg : BYTP_Portal.ORDER_TEMPLATE.keySet()) pkgByTemplateName.put(BYTP_Portal.ORDER_TEMPLATE.get(pkg), pkg);
        for (vlocity_cmt__SalesConfigTemplate__c t : [SELECT Name, vlocity_cmt__TemplateOrderId__c, vlocity_cmt__TemplateQuoteId__c, vlocity_cmt__TemplateQuoteId__r.vlocity_cmt__EffectiveRecurringTotal__c
                FROM vlocity_cmt__SalesConfigTemplate__c WHERE vlocity_cmt__Status__c = 'Approved' AND (Name LIKE 'Profil %') ORDER BY CreatedDate]) {
            if (pkgByTemplateName.containsKey(t.Name) && t.vlocity_cmt__TemplateOrderId__c != null) pkgByOrder.put(t.vlocity_cmt__TemplateOrderId__c, pkgByTemplateName.get(t.Name));
            else if (t.vlocity_cmt__TemplateQuoteId__c != null) listPrice.put(t.Name.removeStart('Profil ').trim(), nz(t.vlocity_cmt__TemplateQuoteId__r.vlocity_cmt__EffectiveRecurringTotal__c));
        }
        Map<String, OrderItem> rootByPkg = new Map<String, OrderItem>();
        for (OrderItem i : [SELECT OrderId, Product2Id, Product2.Name FROM OrderItem WHERE OrderId IN :pkgByOrder.keySet() AND vlocity_cmt__ParentItemId__c = null ORDER BY vlocity_cmt__LineNumber__c])
            if (!rootByPkg.containsKey(pkgByOrder.get(i.OrderId))) rootByPkg.put(pkgByOrder.get(i.OrderId), i);
        for (String pkg : new List<String>{ 'Directeur', 'Commercial', 'Technicien', 'Bureau' }) {
            OrderItem root = rootByPkg.get(pkg);
            if (root == null || !listPrice.containsKey(pkg) || root.Product2Id == (Id) p.productId) continue;   // current content is not an upgrade
            Option o = new Option();
            o.packageName = pkg; o.templateName = 'Profil ' + pkg; o.productId = root.Product2Id; o.productName = root.Product2.Name;
            o.benefits = BYTP_Portal.BENEFITS.get(pkg);
            o.listPrice = listPrice.get(pkg);
            o.indicativePrice = (o.listPrice * (1 - nz(p.discount) / 100)).setScale(2);
            res.add(o);
        }
        return res;
    }

    /** Customer request: amendment quote for the whole profile with the chosen package, linked to the framework contract. */
    public static Result requestUpgrade(Id acc, String profileName, String packageName, String requestedBy) { return requestUpgrade(acc, profileName, packageName, requestedBy, null); }
    /** scope: NEW_LINES (existing lines keep their package, the free seats get the new one) or ALL_LINES (everyone moves; existing lines keep their phone).
     *  Without a scope and with lines in use, nothing is created: the customer must choose. */
    public static Result requestUpgrade(Id acc, String profileName, String packageName, String requestedBy, String scope) {
        Result r = new Result();
        BYTP_Portal.Profile p = BYTP_Portal.profile(acc, profileName);
        Contract c = BYTP_Portal.activeContract(acc);
        Option chosen;
        for (Option o : options(p)) if (o.packageName.equalsIgnoreCase(String.valueOf(packageName).trim()) || o.productName.equalsIgnoreCase(String.valueOf(packageName).trim())) chosen = o;
        if (p == null || c == null) { r.message = 'No profile named "' + profileName + '" in your contract.'; return r; }
        if (chosen == null) { r.message = 'This package is not an upgrade option for the ' + p.name + ' profile. Ask for the upgrade options to see what is available.'; return r; }
        Integer used = (p.active + p.open).intValue(), free = p.left.intValue(), seats = p.contracted.intValue();
        String sc = String.isBlank(scope) ? null : (scope.toUpperCase().contains('NEW') ? NEW_LINES : ALL_LINES);
        if (used == 0) sc = ALL_LINES;   // no line in use: both choices are the same
        if (sc == null) {
            r.message = 'The ' + p.name + ' profile has ' + used + ' line(s) in use and ' + free + ' free seat(s). Choose: keep the ' + used + ' existing line(s) on '
                + p.productName + ' and put only the ' + free + ' free seat(s) on ' + chosen.productName + ', or move all ' + seats + ' seats to ' + chosen.productName
                + ' (existing lines change plan from the switch date and keep their phone).';
            return r;
        }
        if (sc == NEW_LINES && free <= 0) { r.message = 'The ' + p.name + ' profile has no free seat: choose to move all lines to the new package, or add seats first.'; return r; }
        Integer slots = sc == NEW_LINES ? free : seats;
        // the same request sent twice (double click, chat and portal): keep the first one
        String same = '%(' + p.name + ' → ' + chosen.packageName + ')%';
        List<Quote> open = [SELECT Id, QuoteNumber FROM Quote WHERE ContractId = :c.Id AND Status = 'Draft' AND CreatedDate >= :Datetime.now().addMinutes(-10) AND Name LIKE :same ORDER BY CreatedDate DESC LIMIT 1];
        if (!open.isEmpty()) {
            r.ok = true; r.quoteId = open[0].Id; r.quoteNumber = open[0].QuoteNumber;
            r.message = 'This package change was already requested a moment ago (amendment quote ' + open[0].QuoteNumber + '); no second request was created.';
            return r;
        }
        // portal users cannot run the ESM quote services: Bouygues builds the amendment quote (back-office handoff, like seat amendments)
        if (BYTP_Portal.backOffice()) {
            EventBus.publish(new BYTP_Portal_Request__e(Action__c = 'upgrade', AccountId__c = acc, ProfileName__c = p.name, RequestedBy__c = requestedBy,
                Payload__c = JSON.serialize(new Map<String, String>{ 'package' => chosen.packageName, 'scope' => sc })));
            r.ok = true;
            r.message = 'Package change requested: ' + p.name + ' → package ' + chosen.packageName + ' (' + chosen.productName + ') ' + (sc == NEW_LINES
                ? 'for the ' + free + ' free seat(s); the ' + used + ' existing line(s) keep ' + p.productName
                : 'for all ' + seats + ' seats; the ' + used + ' existing line(s) move to the new plan from the approval date and keep their phone')
                + ', indicative €' + chosen.indicativePrice + '/line/month. Bouygues prepares the amendment quote now – it appears under Changes within a minute – and your account manager sends it for signature.';
            return r;
        }
        Account a = [SELECT Name FROM Account WHERE Id = :acc];
        String what = p.name + ': ' + p.productName + ' → ' + chosen.productName;
        String scopeText = sc == NEW_LINES
            ? 'for the ' + free + ' free seat(s); the ' + used + ' existing line(s) keep ' + p.productName
            : 'for all ' + seats + ' seats; the ' + used + ' existing line(s) move to the new plan from the switch date and keep their phone';
        String note = CONTENT_TAG + ' [SCOPE:' + sc + '] Amendment request from the Bouygues Pro portal' + (String.isBlank(requestedBy) ? '' : ' by ' + requestedBy) + '. Profile ' + what
            + ' ' + scopeText + ', contract ' + c.ContractNumber + '. Indicative price €' + chosen.indicativePrice + '/line/month (list €' + chosen.listPrice + ', your contract rate ' + p.discount + ' % below list).';
        Opportunity o = new Opportunity(Name = (a.Name + ' – Avenant ' + p.name + ' → package ' + chosen.packageName).left(120), AccountId = acc, StageName = 'Proposal/Price Quote',
            CloseDate = Date.today().addDays(14), ContractId = c.Id, Description = note.left(32000));
        insert o;
        BYTP_StartProfileQuote.Input si = new BYTP_StartProfileQuote.Input(); si.opportunityId = o.Id;
        si.quoteName = (a.Name + ' – Avenant contrat ' + c.ContractNumber + ' (' + p.name + ' → ' + chosen.packageName + ')').left(80);
        Id q = (Id) BYTP_StartProfileQuote.start(new List<BYTP_StartProfileQuote.Input>{ si })[0].quoteId;
        update new Quote(Id = q, Name = si.quoteName, ContractId = c.Id, vlocity_cmt__FrameContractId__c = c.Id, Description = note.left(32000));
        BYTP_PlaceProfileTemplate.Input pi = new BYTP_PlaceProfileTemplate.Input(); pi.quoteId = q; pi.templateName = chosen.templateName; pi.profileName = p.name; pi.slots = slots;
        BYTP_PlaceProfileTemplate.place(new List<BYTP_PlaceProfileTemplate.Input>{ pi });
        if (nz(p.discount) > 0) BYTP_Deal.setDiscount(q, p.name, p.discount);
        if (!Test.isRunningTest()) System.enqueueJob(new BYTP_Portal.Reprice(q));
        r.ok = true; r.quoteId = q; r.quoteNumber = [SELECT QuoteNumber FROM Quote WHERE Id = :q].QuoteNumber;
        r.message = 'Amendment quote ' + r.quoteNumber + ' created: ' + what + ' ' + scopeText + ', indicative €' + chosen.indicativePrice
            + '/line/month. Your Bouygues account manager confirms the price and sends it for signature; once signed, new ' + p.name + ' lines get the new package'
            + (sc == ALL_LINES && used > 0 ? ' and a change request moves the existing lines.' : '.');
        return r;
    }
    public static Boolean isContentChange(Id quoteId) {
        Quote q = [SELECT Description FROM Quote WHERE Id = :quoteId];
        return q.Description != null && q.Description.contains(CONTENT_TAG);
    }

    /** After signature: end-date the profile's contract line and add the new one (same group, same seats, new bundle and price). */
    public static String apply(Id quoteId) {
        Quote q = [SELECT ContractId, Contract.ContractNumber, Contract.AccountId, Description FROM Quote WHERE Id = :quoteId];
        String sc = scopeOf(q.Description);
        if (q.ContractId == null) return 'This quote is not an amendment of a contract.';
        Map<Id, QuoteLineItem> roots = new Map<Id, QuoteLineItem>([SELECT Id, Product2Id, Product2.Name, PricebookEntryId, Quantity, vlocity_cmt__RecurringTotal__c,
            vlocity_cmt__OneTimeTotal__c, vlocity_cmt__AttributeSelectedValues__c FROM QuoteLineItem WHERE QuoteId = :quoteId AND vlocity_cmt__ParentItemId__c = null]);
        Datetime now = System.now();
        List<String> done = new List<String>();
        List<String> moves = new List<String>();
        for (BYTP_Deal.Profile p : BYTP_Deal.profiles(quoteId)) {
            if (!BYTP_Portal.MOBILE.contains(p.name) || p.rootIds.isEmpty()) continue;
            QuoteLineItem r = roots.get(p.rootIds[0]);
            List<vlocity_cmt__ContractLineItem__c> cur = [SELECT Id, Name, vlocity_cmt__ContractGroupId__c, vlocity_cmt__Quantity__c, vlocity_cmt__RecurringCharge__c, vlocity_cmt__EffectiveEndDate__c, vlocity_cmt__Product2Id__c
                FROM vlocity_cmt__ContractLineItem__c WHERE vlocity_cmt__ContractId__c = :q.ContractId AND vlocity_cmt__ContractGroupId__r.Name = :p.name AND vlocity_cmt__LineStatus__c != 'Inactive' ORDER BY CreatedDate DESC LIMIT 1];
            if (r == null || cur.isEmpty()) continue;
            vlocity_cmt__ContractLineItem__c old = cur[0];
            Decimal total = nz(old.vlocity_cmt__Quantity__c);
            Decimal qty = r.Quantity == null || r.Quantity == 0 ? 1 : r.Quantity;
            Decimal perLine = (nz(r.vlocity_cmt__RecurringTotal__c) / qty).setScale(2);
            Datetime originalEnd = old.vlocity_cmt__EffectiveEndDate__c;
            BYTP_Portal.Profile prof = BYTP_Portal.profile(q.Contract.AccountId, p.name);
            Integer used = prof == null ? 0 : (prof.active + prof.open).intValue();
            Decimal seats = total;
            if (sc == NEW_LINES && used > 0 && used < total) {
                // existing lines keep their package: the old contract line keeps the seats in use, the new one takes the free seats
                seats = total - used;
                old.vlocity_cmt__Quantity__c = used;
                old.vlocity_cmt__RecurringTotal__c = (nz(old.vlocity_cmt__RecurringCharge__c) * used).setScale(2);
            } else {
                old.vlocity_cmt__LineStatus__c = 'Inactive'; old.vlocity_cmt__Status__c = 'Inactive'; old.vlocity_cmt__EffectiveEndDate__c = now;
            }
            update old;
            insert new vlocity_cmt__ContractLineItem__c(vlocity_cmt__ContractId__c = q.ContractId, vlocity_cmt__ContractGroupId__c = old.vlocity_cmt__ContractGroupId__c,
                vlocity_cmt__Product2Id__c = r.Product2Id, vlocity_cmt__PricebookEntryId__c = String.valueOf(r.PricebookEntryId), Name = (p.name + ' – ' + r.Product2.Name).left(80),
                vlocity_cmt__Quantity__c = seats, vlocity_cmt__RecurringCharge__c = perLine, vlocity_cmt__RecurringTotal__c = (perLine * seats).setScale(2),
                vlocity_cmt__RecurringManualDiscount__c = p.discount, vlocity_cmt__OneTimeCharge__c = (nz(r.vlocity_cmt__OneTimeTotal__c) / qty).setScale(2),
                vlocity_cmt__EffectiveStartDate__c = now, vlocity_cmt__EffectiveEndDate__c = originalEnd,
                vlocity_cmt__LineStatus__c = 'Active', vlocity_cmt__Status__c = 'Active', vlocity_cmt__OriginalLineItemId__c = old.Id,
                vlocity_cmt__QuoteLineItem__c = r.Id, vlocity_cmt__AttributeSelectedValues__c = r.vlocity_cmt__AttributeSelectedValues__c);
            if (sc == NEW_LINES && used > 0 && used < total)
                done.add(p.name + ': ' + used + ' existing line(s) stay on ' + old.Name.substringAfter('– ') + ', ' + seats.intValue() + ' free seat(s) on ' + r.Product2.Name + ' (€' + perLine + '/line)');
            else {
                done.add(p.name + ': ' + old.Name.substringAfter('– ') + ' → ' + r.Product2.Name + ' (€' + perLine + '/line, ' + seats.intValue() + ' seats, from ' + now.date().format() + ')');
                if (used > 0) moves.add(p.name);
            }
        }
        update new Quote(Id = quoteId, Status = 'Accepted');
        // everyone moves: one change request moves the existing lines to the new plan (back office approval, they keep their phone)
        List<String> requests = new List<String>();
        for (String pn : moves) {
            BYTP_Portal.ChangeResult cr = BYTP_Portal.requestChange(q.Contract.AccountId, null, pn, 'Change package', null,
                'Move to the new ' + pn + ' package plan from the approval date, keeping the current phone (amendment quote ' + quoteId + ')');
            if (cr.ok) requests.add(cr.caseNumber + ' (' + cr.linesAffected + ' ' + pn + ' line(s))');
        }
        return done.isEmpty() ? 'No profile content to change on this quote.'
            : 'Contract ' + q.Contract.ContractNumber + ' amended: ' + String.join(done, '; ') + '. Previous contract lines are kept for history; the customer order template is being refreshed.'
              + (requests.isEmpty() ? '' : ' Change request ' + String.join(requests, ', ') + ' moves the existing lines to the new plan once Bouygues approves it.');
    }
    static Decimal nz(Decimal d) { return d == null ? 0 : d; }
}
