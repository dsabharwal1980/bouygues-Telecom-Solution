/** Rich card returned by the Assistant Bouygues Pro actions (rendered by the bytpCardRenderer LWC in Enhanced Chat and in the portal). */
public with sharing class BYTP_PortalCards {
    public class Card {
        @AuraEnabled @InvocableVariable(label='Kind') public String kind;
        @AuraEnabled @InvocableVariable(label='Title') public String title;
        @AuraEnabled @InvocableVariable(label='Subtitle') public String subtitle;
        @AuraEnabled @InvocableVariable(label='Data JSON') public String dataJson;
    }
    public static Card card(String kind, String title, String subtitle, Object data) {
        Card c = new Card(); c.kind = kind; c.title = title; c.subtitle = subtitle; c.dataJson = JSON.serialize(data, true); return c;
    }
    public static List<BYTP_Portal.Subscriber> parseSubscribers(String s) {
        List<BYTP_Portal.Subscriber> res = new List<BYTP_Portal.Subscriber>();
        if (String.isBlank(s)) return res;
        String t = s.trim();
        if (t.startsWith('[')) {
            for (Object o : (List<Object>) JSON.deserializeUntyped(t)) {
                Map<String, Object> m = (Map<String, Object>) o;
                BYTP_Portal.Subscriber x = new BYTP_Portal.Subscriber();
                x.firstName = str(m, 'firstName'); x.lastName = str(m, 'lastName'); x.title = str(m, 'title'); x.email = str(m, 'email'); x.msisdn = str(m, 'msisdn'); x.rio = str(m, 'rio');
                if (String.isBlank(x.lastName) && String.isNotBlank(str(m, 'name'))) { List<String> p = split(str(m, 'name')); x.firstName = p[0]; x.lastName = p[1]; }
                res.add(x);
            }
            return res;
        }
        for (String part : t.split('[;\\n]|,(?![^(]*\\))')) {
            String n = part.replaceAll('\\(.*?\\)', '').trim();
            if (String.isBlank(n)) continue;
            List<String> p = split(n);
            BYTP_Portal.Subscriber x = new BYTP_Portal.Subscriber(); x.firstName = p[0]; x.lastName = p[1];
            x.email = (p[0] + '.' + p[1]).toLowerCase().replaceAll('[^a-z.]', '') + '@groupe-horizon.fr';
            res.add(x);
        }
        return res;
    }
    static List<String> split(String n) {
        n = n.trim(); Integer i = n.indexOf(' ');
        return i < 0 ? new List<String>{ n, n } : new List<String>{ n.substring(0, i), n.substring(i + 1).trim() };
    }
    static String str(Map<String, Object> m, String k) { return m.get(k) == null ? null : String.valueOf(m.get(k)); }
}
