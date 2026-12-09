/**
 * Order review before new lines are ordered on a profile: catches what a careful account manager would notice.
 *  - job title (given, or from the company directory) that does not fit the chosen profile
 *  - subscriber who already has an active line, or is listed twice
 *  - number to port without a valid RIO code
 * Returns warnings with a suggestion; the order is only placed once the admin confirms or fixes them.
 */
public without sharing class BYTP_OrderReview {
    public class Warning {
        @AuraEnabled public String subscriber;
        @AuraEnabled public String kind;        // profile | duplicate | existing | rio
        @AuraEnabled public String message;
        @AuraEnabled public String suggestedProfile;
    }
    public class Review {
        @AuraEnabled public Boolean ok = true;
        @AuraEnabled public String profile;
        @AuraEnabled public List<Warning> warnings = new List<Warning>();
        @AuraEnabled public String message;
    }
    // job title keywords -> profile (French and English)
    static final List<List<String>> RULES = new List<List<String>>{
        new List<String>{ 'Directeur', 'directeur|directrice|director| ceo | cfo | coo | cto |président|president|dg |pdg|general manager|vp |vice president|head of|chief' },
        new List<String>{ 'Commercial', 'commercial|commerciale|sales|vente|account manager|business developer|ingénieur d\'affaires|ingénieure d\'affaires|key account|chargé d\'affaires|chargée d\'affaires|conseiller|conseillère|boutique|événementiel' },
        new List<String>{ 'Technicien', 'technicien|technicienne|technician|engineer|ingénieur|field|terrain|maintenance|installateur|réseau|network|support|chauffeur|livreur|mécanicien|chef de chantier|conducteur|biomédical|infirmi|consultant|logistique' },
        new List<String>{ 'Bureau', 'assistant|assistante|comptable|accountant|office|accueil|receptionist|réception|gouvernante|rh|hr |gestionnaire|administrati|secrétaire|analyste|exploitant' } };

    public static String profileForTitle(String title) {
        if (String.isBlank(title)) return null;
        String t = ' ' + title.toLowerCase() + ' ';
        for (List<String> r : RULES) if (Pattern.compile('(' + r[1] + ')').matcher(t).find()) return r[0];
        return null;
    }

    public static Review review(Id acc, String profileName, List<BYTP_Portal.Subscriber> subs) {
        Review rv = new Review(); rv.profile = profileName;
        if (subs == null || subs.isEmpty()) return rv;
        Map<String, Contact> directory = new Map<String, Contact>();
        for (Contact c : [SELECT FirstName, LastName, Title FROM Contact WHERE AccountId = :acc AND Title != null LIMIT 2000])
            directory.put(key(c.FirstName, c.LastName), c);
        Set<String> seen = new Set<String>();
        Map<String, BYTP_Portal.Line> active = new Map<String, BYTP_Portal.Line>();
        List<String> names = new List<String>();
        for (BYTP_Portal.Subscriber s : subs) names.add((s.firstName + ' ' + s.lastName).trim());
        Map<Id, String> saName = new Map<Id, String>();
        for (Account sa : [SELECT Id, Name FROM Account WHERE ParentId = :acc AND Name IN :names]) saName.put(sa.Id, sa.Name);
        for (Asset a : [SELECT Name, vlocity_cmt__ServiceAccountId__c FROM Asset WHERE vlocity_cmt__ServiceAccountId__c IN :saName.keySet() AND vlocity_cmt__ParentItemId__c = null
                AND Product2.ProductCode LIKE 'BYTP_MOB_%' AND Status != 'Obsolete']) {
            BYTP_Portal.Line l = new BYTP_Portal.Line(); l.subscriber = saName.get(a.vlocity_cmt__ServiceAccountId__c); l.offer = a.Name; active.put(l.subscriber.toLowerCase(), l);
        }
        for (BYTP_Portal.Subscriber s : subs) {
            String who = (s.firstName + ' ' + s.lastName).trim();
            String k = key(s.firstName, s.lastName);
            if (seen.contains(k)) { rv.warnings.add(w(who, 'duplicate', who + ' is listed twice in this order.', null)); continue; }
            seen.add(k);
            if (active.containsKey(who.toLowerCase()))
                rv.warnings.add(w(who, 'existing', who + ' already has an active line (' + active.get(who.toLowerCase()).offer + '). Order a second line only if it is intended.', null));
            String title = s.title;
            String source = 'the job title you entered';
            if (String.isBlank(title) && directory.containsKey(k)) { title = directory.get(k).Title; source = 'your company directory'; }
            String fit = profileForTitle(title);
            if (fit != null && fit != profileName)
                rv.warnings.add(w(who, 'profile', who + ' is "' + title + '" according to ' + source + ', which usually fits the ' + fit + ' profile rather than ' + profileName + '.', fit));
            if (String.isNotBlank(s.msisdn)) {
                if (String.isBlank(s.rio)) rv.warnings.add(w(who, 'rio', who + ': the number ' + s.msisdn + ' will be ported but no RIO code was given (the user gets it by calling 3179).', null));
                else { BYTP_Portal.Check c = BYTP_Portal.checkRio(s.msisdn, s.rio); if (!c.ok) rv.warnings.add(w(who, 'rio', who + ': ' + c.message, null)); }
            }
        }
        rv.ok = rv.warnings.isEmpty();
        rv.message = rv.ok ? 'Order checked: no issue found.'
            : 'Before I place this order, please check ' + rv.warnings.size() + ' point(s): ' + joined(rv.warnings);
        return rv;
    }
    static String joined(List<Warning> ws) { List<String> t = new List<String>(); for (Warning x : ws) t.add(x.message); return String.join(t, ' '); }
    static Warning w(String who, String kind, String msg, String sugg) { Warning x = new Warning(); x.subscriber = who; x.kind = kind; x.message = msg; x.suggestedProfile = sugg; return x; }
    static String key(String f, String l) { return ((f == null ? '' : f.trim()) + ' ' + (l == null ? '' : l.trim())).toLowerCase(); }
}
