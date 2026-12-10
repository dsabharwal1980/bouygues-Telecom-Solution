/**
 * In-portal Assistant Bouygues Pro: understands the admin's request (profiles, ordering, RIO, subscriber checks, lines,
 * orders, changes, amendments), runs the same actions as the service agent and returns a reply with a rich card.
 */
public without sharing class BYTP_AssistantController {
    public class Reply {
        @AuraEnabled public String text;
        @AuraEnabled public BYTP_PortalCards.Card card;
        @AuraEnabled public String stateJson;
        @AuraEnabled public List<String> suggestions = new List<String>();
    }
    static final List<String> PROFILES = new List<String>{ 'Directeur', 'Commercial', 'Technicien', 'Bureau' };
    static final Map<String, String> PROFILE_ALIASES = new Map<String, String>{ 'director' => 'Directeur', 'directeur' => 'Directeur', 'executive' => 'Directeur',
        'sales' => 'Commercial', 'commercial' => 'Commercial', 'technician' => 'Technicien', 'technicien' => 'Technicien', 'tech' => 'Technicien',
        'office' => 'Bureau', 'bureau' => 'Bureau' };

    @AuraEnabled
    public static Reply ask(String message, String stateJson) {
        Map<String, Object> state = String.isBlank(stateJson) ? new Map<String, Object>() : (Map<String, Object>) JSON.deserializeUntyped(stateJson);
        Reply r = new Reply();
        try { handle(message == null ? '' : message.trim(), state, r); }
        catch (Exception e) { r.text = 'Sorry, something went wrong: ' + e.getMessage(); }
        r.stateJson = JSON.serialize(state);
        return r;
    }

    static void handle(String msg, Map<String, Object> state, Reply r) {
        String m = msg.toLowerCase();
        Id acc = BYTP_Portal.accountId(null, null);
        String profile = findProfile(m);

        // 1. confirm a pending amendment
        if (state.containsKey('pendingAmendProfile') && Pattern.matches('(?i).*\\b(yes|oui|ok|okay|sure|go ahead|please|request it|confirm|do it)\\b.*', msg)) {
            String p = (String) state.get('pendingAmendProfile');
            Integer extra = Integer.valueOf(String.valueOf(state.get('pendingAmendExtra')));
            Integer asked = firstNumber(m);
            if (asked != null && asked > 0 && asked < 1000) extra = asked;
            BYTP_Portal.AmendmentResult a = BYTP_Portal.requestAmendment(acc, p, extra, UserInfo.getName());
            state.remove('pendingAmendProfile'); state.remove('pendingAmendExtra');
            r.text = a.ok ? 'Done. I have asked Bouygues for an amendment of ' + extra + ' extra ' + p + ' lines at your contracted price.' : a.message;
            r.card = BYTP_PortalCards.card('amendSent', a.ok ? 'Amendment requested' : 'Amendment not created', a.message, a);
            r.suggestions = new List<String>{ 'Show my orders', 'Show my profiles' };
            return;
        }
        // 0. order waiting for confirmation after the order review
        if (state.containsKey('pendingOrderProfile')) {
            String pp = (String) state.get('pendingOrderProfile');
            List<String> pn = ((String) state.get('pendingOrderNames')).split(';');
            Boolean anyway = Pattern.matches('(?is).*\\b(anyway|as it is|yes|confirm|go ahead|place it|ok)\\b.*', m);
            String other = profile != null && profile != pp && Pattern.matches('(?is).*\\b(use|switch|change|move|instead)\\b.*', m) ? profile : null;
            state.remove('pendingOrderProfile'); state.remove('pendingOrderNames');
            if (anyway || other != null) {
                placeOrder(acc, other == null ? pp : other, pn, state, r, true);
                return;
            }
        }
        // 0b. fleet advisor: review, then act on one recommendation
        Matcher pick = Pattern.compile('(?i)\\b(?:do|apply|request|go with|take|act on|yes to|start)\\s+(?:recommendation\\s*|number\\s*|#\\s*)?([1-5])\\b').matcher(msg);
        if (state.containsKey('insightKeys') && pick.find()) {
            List<String> keys = ((String) state.get('insightKeys')).split(',');
            Integer n = Integer.valueOf(pick.group(1));
            if (n <= keys.size()) {
                BYTP_Portal.ChangeResult c = BYTP_FleetAdvisor.act(acc, keys[n - 1], UserInfo.getName());
                r.text = c.ok ? 'Done. I have sent recommendation ' + n + ' to Bouygues.' : c.message;
                r.card = BYTP_PortalCards.card('change', c.ok ? 'Recommendation requested' : 'Not requested', c.message, c);
                r.suggestions = new List<String>{ 'Show my changes', 'Review my fleet' };
                return;
            }
        }
        if (Pattern.matches('(?is).*\\b(review|optimi[sz]e|right.?siz\\w*|save money|saving|savings|recommend\\w*|overage|out.of.bundle|bill shock|roaming charges|still right|insights?|advisor|unused)\\b.*', m)) {
            BYTP_FleetAdvisor.Report rep = BYTP_FleetAdvisor.analyse(acc);
            List<String> keys = new List<String>();
            for (BYTP_FleetAdvisor.Insight i : rep.insights) keys.add(i.key);
            state.put('insightKeys', String.join(keys, ','));
            r.text = rep.insights.isEmpty() ? 'Your profiles fit your usage well: I found nothing to change.'
                : 'I analysed the last 3 months of usage of your ' + rep.lines + ' lines. ' + (rep.insights.isEmpty() ? '' : 'The most useful change: ' + rep.insights[0].title.toLowerCase() + ' (' + rep.insights[0].recommendation + ')') + ' Which recommendation should I request?';
            r.card = BYTP_PortalCards.card('insights', 'Fleet review – ' + rep.company, rep.summary, rep);
            for (Integer i = 0; i < Math.min(3, keys.size()); i++) r.suggestions.add('Do recommendation ' + (i + 1));
            return;
        }
        // 1b. content change of a profile (upgrade menu, then the package choice)
        Boolean upgradeAsk = Pattern.matches('(?is).*\\b(upgrade|upgrades|better package|change (the |our |their )?package|switch (the )?package|package options|upgrade options)\\b.*', m);
        if (!upgradeAsk && state.containsKey('pendingUpgradeProfile') && profile == null && !m.contains('100 go')) state.remove('pendingUpgradeProfile');
        if (upgradeAsk || state.containsKey('pendingUpgradeProfile')) {
            String source = profile, target = null;
            Integer toAt = m.indexOf(' to ');
            String pending = (String) state.get('pendingUpgradeProfile');
            if (toAt > 0) { source = findProfile(m.substring(0, toAt)); target = findProfile(m.substring(toAt + 4)); }
            else if (pending != null && (!upgradeAsk || profile == null)) { source = pending; target = profile; }
            if (source == null) source = pending;
            if (source != null && target == null && m.contains('100 go')) target = 'Commercial';
            if (source == null) { r.text = 'Which profile should get a different package: Directeur, Commercial, Technicien or Bureau?'; r.suggestions = new List<String>(PROFILES); return; }
            if (target == null || target == source) {
                List<BYTP_Upgrade.Option> opts = BYTP_Upgrade.options(acc, source);
                state.put('pendingUpgradeProfile', source);
                r.text = opts.isEmpty() ? 'No other package is available for ' + source + '.' : 'Here are the packages your ' + source + ' profile can move to. The change applies to all ' + source + ' seats through a short contract amendment. Which one would you like?';
                r.card = BYTP_PortalCards.card('upgrades', 'Upgrade options – ' + source, 'Indicative prices at your contract rate; confirmed by your account manager.', opts);
                for (BYTP_Upgrade.Option o : opts) r.suggestions.add('Package ' + o.packageName);
                return;
            }
            state.remove('pendingUpgradeProfile');
            String low = msg.toLowerCase();
            String scope = low.contains('new lines') || low.contains('free seat') || low.contains('keep') ? BYTP_Upgrade.NEW_LINES
                : (low.contains('all lines') || low.contains('everyone') || low.contains('move them') || low.contains('existing lines too') ? BYTP_Upgrade.ALL_LINES : (String) state.get('pendingUpgradeScope'));
            BYTP_Upgrade.Result u = BYTP_Upgrade.requestUpgrade(acc, source, target, UserInfo.getName(), scope);
            if (!u.ok && u.message != null && u.message.startsWith('The ' + source + ' profile has')) {   // the customer must choose what happens to the existing lines
                state.put('pendingUpgradeProfile', source);
                r.text = u.message;
                r.suggestions = new List<String>{ 'Package ' + target + ' for new lines only, keep existing', 'Package ' + target + ' for all lines' };
                return;
            }
            r.text = u.ok ? 'Done. I have asked Bouygues to move your ' + source + ' profile to the ' + target + ' package.' : u.message;
            r.card = BYTP_PortalCards.card('amendSent', u.ok ? 'Package change requested' : 'Change not created', u.message, u);
            r.suggestions = new List<String>{ 'Show my profiles', 'Show my orders' };
            return;
        }
        // 2. RIO / portability check
        Matcher rio = Pattern.compile('(?i)\\b([0-9]{2}[PE][A-Z0-9]{9})\\b').matcher(msg);
        Matcher num = Pattern.compile('(\\+33\\s?|0)[67](?:[\\s.]?[0-9]{2}){4}').matcher(msg);
        if (rio.find() || m.contains('rio') || m.contains('port')) {
            if (num.find() && rio.find(0)) {
                BYTP_Portal.Check c = BYTP_Portal.checkRio(num.group(), rio.group(1));
                r.text = c.ok ? 'Good news: the number can be ported to Bouygues Telecom.' : 'The portability check did not pass.';
                r.card = BYTP_PortalCards.card('check', c.ok ? 'RIO valid' : 'RIO check failed', c.message, c);
                r.suggestions = new List<String>{ 'Order 1 Commercial line for ' + 'Claire Martin', 'Show my profiles' };
            } else r.text = 'Give me the mobile number to port and its RIO code (12 characters, the user gets it by calling 3179), for example: check RIO 02P123456ABC for 0612345678.';
            return;
        }
        // 3. ordering new lines
        if (Pattern.matches('(?is).*\\b(order|add|new lines?|onboard|subscribe|commande|extra|additional|more|need \\d+)\\b.*', m) && !m.contains('my orders') && !m.contains('order status')) {
            List<String> names = extractNames(msg);
            if (profile == null) { r.text = 'Which profile should the new lines use: Directeur, Commercial, Technicien or Bureau?'; r.suggestions = new List<String>(PROFILES); return; }
            if (names.isEmpty()) {
                Integer n = firstNumber(m);
                BYTP_Portal.Profile p = BYTP_Portal.profile(acc, profile);
                if (n != null && p != null && n > p.left) {
                    state.put('pendingAmendProfile', p.name); state.put('pendingAmendExtra', n - p.left.intValue());
                    BYTP_Portal.OrderResult o = new BYTP_Portal.OrderResult(); o.needAmendment = true; o.left = p.left; o.price = p.price;
                    o.message = 'Profile ' + p.name + ' has ' + p.left.intValue() + ' line(s) left out of ' + p.contracted.intValue() + '. ' + n + ' requested: an amendment for ' + (n - p.left.intValue()) + ' extra line(s) is needed.';
                    r.text = o.message + ' Shall I ask Bouygues for an amendment at your contracted price (€' + p.price.setScale(2) + '/line/month), co-terminated with your contract?';
                    r.card = BYTP_PortalCards.card('amend', 'Profile ' + p.name + ' is full', o.message, o);
                    r.suggestions = new List<String>{ 'Yes, request the amendment', 'Show my profiles' };
                    return;
                }
                r.text = 'Who are the new ' + profile + ' subscribers? Give me their first and last names, for example: order ' + profile + ' lines for Emma Petit and Hugo Martin.';
                return;
            }
            placeOrder(acc, profile, names, state, r, false);
            return;
        }
        // 4. changes (MACD)
        Matcher chg = Pattern.compile('(?i)\\b(suspend|reactivate|disconnect|terminate|cancel the line|replace (the )?(device|phone)|change (the )?profile|move .* to)\\b').matcher(msg);
        if (chg.find()) {
            String t = m.contains('suspend') ? 'Suspend' : m.contains('reactivate') ? 'Reactivate' : (m.contains('disconnect') || m.contains('terminate') || m.contains('cancel')) ? 'Disconnect'
                : (m.contains('replace')) ? 'Replace device' : 'Change profile';
            String who = extractPerson(msg);
            String newProfile = null;
            if (t == 'Change profile') { for (String p : PROFILES) if (m.indexOf(p.toLowerCase()) > m.indexOf(' to ') && m.contains(' to ') && m.contains(p.toLowerCase())) newProfile = p; }
            String forProfile = who == null ? profile : null;
            if (who == null && forProfile == null) { r.text = 'For which subscriber (name or mobile number) or which profile should I request the ' + t.toLowerCase() + '?'; return; }
            BYTP_Portal.ChangeResult c = BYTP_Portal.requestChange(acc, who, forProfile, t, newProfile, msg);
            r.text = c.ok ? 'I have created the change request; Bouygues will confirm and apply it.' : c.message;
            r.card = BYTP_PortalCards.card('change', c.ok ? 'Change request ' + c.caseNumber : 'No change created', c.message, c);
            return;
        }
        // 5. orders
        if (Pattern.matches('(?is).*\\b(my orders|orders|order status|track|tracking|delivery)\\b.*', m)) {
            List<BYTP_Portal.OrderInfo> os = BYTP_Portal.orders(acc, 6);
            r.text = os.isEmpty() ? 'You have no orders yet.' : 'Here are your latest orders.';
            r.card = BYTP_PortalCards.card('orders', 'Your orders', os.size() + ' recent', os);
            return;
        }
        // 6. subscriber check
        String person = extractPerson(msg);
        if (person != null && Pattern.matches('(?is).*\\b(has|have|line for|check|who|does|is)\\b.*', m)) {
            BYTP_Portal.Check c = BYTP_Portal.checkSubscriber(acc, person);
            r.text = c.ok ? person + ' already has a line.' : c.message;
            r.card = BYTP_PortalCards.card('lines', 'Lines for ' + person, c.message, BYTP_Portal.lines(acc, person, null, 5));
            if (!c.ok) r.suggestions = new List<String>{ 'Order 1 Commercial line for ' + person };
            return;
        }
        // 7. lines
        if (m.contains('line')) {
            List<BYTP_Portal.Line> ls = BYTP_Portal.lines(acc, null, profile, 8);
            r.text = 'Here are ' + (profile == null ? 'your latest lines' : 'the latest ' + profile + ' lines') + '. The Lines tab has search and filters for the full fleet.';
            r.card = BYTP_PortalCards.card('lines', 'Lines' + (profile == null ? '' : ' – ' + profile), ls.size() + ' shown', ls);
            return;
        }
        // 8. profiles, prices, benefits, availability
        if (profile != null || Pattern.matches('(?is).*\\b(profile|profiles|price|prices|benefit|benefits|left|available|contract|plan|plans|offer|offers|how many)\\b.*', m)) {
            List<BYTP_Portal.Profile> ps = BYTP_Portal.profiles(acc);
            List<String> full = new List<String>(), open = new List<String>();
            for (BYTP_Portal.Profile p : ps) if (BYTP_Portal.MOBILE.contains(p.name)) { if (p.left == 0) full.add(p.name); else open.add(p.name + ' (' + p.left.intValue() + ')'); }
            r.text = 'Lines still available: ' + String.join(open, ', ') + '.' + (full.isEmpty() ? '' : ' ' + String.join(full, ', ') + ' is full: extra lines need a short amendment at the same contracted price.');
            r.card = BYTP_PortalCards.card('profiles', 'Your profiles', ps.isEmpty() ? '' : 'Framework contract ' + ps[0].contractNumber, ps);
            r.suggestions = new List<String>{ 'Order 2 Commercial lines for Emma Petit and Hugo Martin', 'I need 20 more Technicien lines' };
            return;
        }
        // greeting / help
        r.text = 'Bonjour ' + firstName() + '! I can show your profiles and prices, order new lines, check a subscriber or a RIO code, follow your orders and request changes. What do you need?';
        r.suggestions = new List<String>{ 'What are our profiles and prices?', 'Order 2 Commercial lines for Emma Petit and Hugo Martin', 'Does Karim Benali have a line?', 'Show my orders' };
    }

    static void placeOrder(Id acc, String profile, List<String> names, Map<String, Object> state, Reply r, Boolean confirmed) {
        List<BYTP_Portal.Subscriber> subs = new List<BYTP_Portal.Subscriber>();
        for (String n : names) {
            BYTP_Portal.Subscriber s = new BYTP_Portal.Subscriber();
            n = n.trim();
            Integer i = n.indexOf(' ');
            s.firstName = i < 0 ? n : n.substring(0, i); s.lastName = i < 0 ? n : n.substring(i + 1);
            s.email = (s.firstName + '.' + s.lastName).toLowerCase().replaceAll('[^a-z.]', '') + '@groupe-horizon.fr';
            subs.add(s);
        }
        if (!confirmed) {
            BYTP_OrderReview.Review rv = BYTP_OrderReview.review(acc, profile, subs);
            if (!rv.ok) {
                state.put('pendingOrderProfile', profile); state.put('pendingOrderNames', String.join(names, ';'));
                r.text = rv.message + ' Shall I place it as it is, or change it?';
                r.card = BYTP_PortalCards.card('review', 'Please check this order', rv.message, rv);
                String sug;
                for (BYTP_OrderReview.Warning w : rv.warnings) if (w.suggestedProfile != null) sug = w.suggestedProfile;
                if (sug != null) r.suggestions.add('Use the ' + sug + ' profile instead');
                r.suggestions.add('Place it anyway');
                return;
            }
        }
        BYTP_Portal.OrderResult o = BYTP_Portal.orderLines(acc, profile, subs);
        if (o.needAmendment) {
            state.put('pendingAmendProfile', profile); state.put('pendingAmendExtra', subs.size() - (o.left == null ? 0 : o.left.intValue()));
            r.text = o.message + ' Shall I ask Bouygues for an amendment at your contracted price, co-terminated with your contract?';
            r.card = BYTP_PortalCards.card('amend', 'Profile ' + profile + ' is full', o.message, o);
            r.suggestions = new List<String>{ 'Yes, request the amendment', 'Show my profiles' };
        } else {
            r.text = o.ok ? 'Your order is placed: ' + subs.size() + ' ' + profile + ' line(s) for ' + String.join(names, ', ') + '.' : o.message;
            r.card = BYTP_PortalCards.card('order', o.ok ? 'Order placed' : 'Order not placed', o.message, o);
            r.suggestions = new List<String>{ 'Show my orders', 'Show my profiles' };
        }
    }

    // ---------- parsing helpers ----------
    @TestVisible static String findProfile(String m) {
        for (String k : PROFILE_ALIASES.keySet()) if (Pattern.compile('\\b' + k + '(s)?\\b').matcher(m).find()) return PROFILE_ALIASES.get(k);
        return null;
    }
    @TestVisible static Integer firstNumber(String m) {
        Matcher x = Pattern.compile('\\b([0-9]{1,4})\\b').matcher(m);
        return x.find() ? Integer.valueOf(x.group(1)) : null;
    }
    /** Names after "for" / ":" separated by commas, "and", "et" or semicolons. */
    @TestVisible static List<String> extractNames(String msg) {
        List<String> res = new List<String>();
        Matcher x = Pattern.compile('(?i)\\b(?:for|pour|:)\\s+(.+)$').matcher(msg);
        if (!x.find()) return res;
        String tail = x.group(1).replaceAll('(?i)\\b(please|thanks|thank you|merci)\\b.*$', '').replaceAll('[.!?]+$', '');
        for (String part : tail.split('(?i)\\s*(,|;|\\band\\b|\\bet\\b)\\s*')) {
            String n = part.trim().replaceAll('\\(.*?\\)', '').trim();
            if (Pattern.matches('[A-ZÀ-Ý][\\p{L}\'-]+(\\s+[A-ZÀ-Ý][\\p{L}\'-]+)+', n)) res.add(n);
        }
        return res;
    }
    /** A capitalised "First Last" name or a French mobile number in the message. */
    @TestVisible static String extractPerson(String msg) {
        Matcher num = Pattern.compile('(\\+33\\s?|0)[67](?:[\\s.]?[0-9]{2}){4}').matcher(msg);
        if (num.find()) return num.group().replaceAll('[^0-9]', '');
        Matcher x = Pattern.compile('\\b([A-ZÀ-Ý][\\p{L}\'-]+\\s+[A-ZÀ-Ý][\\p{L}\'-]+)\\b').matcher(msg);
        while (x.find()) {
            String n = x.group(1);
            Boolean skip = false;
            for (String w : new List<String>{ 'Bouygues', 'Groupe', 'Horizon', 'Does', 'Please', 'Show', 'Order', 'Suspend', 'Check', 'Change', 'Replace', 'Disconnect', 'Reactivate', 'Can', 'Is', 'Who' })
                if (n.startsWith(w + ' ') || n.endsWith(' ' + w)) skip = true;
            for (String p : PROFILES) if (n.contains(p)) skip = true;
            if (!skip) return n;
        }
        return null;
    }
    static String firstName() { String n = UserInfo.getFirstName(); return String.isBlank(n) || n == 'Alex' ? 'Sophie' : n; }
}
