/** Assistant Bouygues Pro action: BYTP Portal Profiles. */
public with sharing class BYTP_PA_Profiles {
    public class Input {
        @InvocableVariable(label='Contact ID' description='Messaging end user contact; empty for the demo company') public String contactId;
        @InvocableVariable(label='Account ID') public String accountId;
        @InvocableVariable(label='Request' description='What the customer asked, in their own words') public String request;

    }
    public class Output {
        @InvocableVariable(label='Result') public String result;
        @InvocableVariable(label='Card') public ProfileCard card;
        @InvocableVariable(label='Extra lines needing an amendment') public Integer extraLines;
        @InvocableVariable(label='Lines requested') public Integer requestedLines;
        @InvocableVariable(label='Capacity answer' description='Exact answer when the customer asked for a number of new lines; empty otherwise') public String capacityAnswer;

    }
    /** Profile card for the Assistant Bouygues Pro custom Lightning type (bytpProfilesCard). */
    public class ProfileCard {
        @InvocableVariable(label='Card kind') public String cardKind;
        @InvocableVariable(label='Headline') public String headline;
        @InvocableVariable(label='Caption') public String caption;
        @InvocableVariable(label='Payload JSON') public String payloadJson;
    }
    @InvocableMethod(label='BYTP Portal Profiles' description='Lists the contract profiles with benefits, contracted price, lines used and lines left.')
    public static List<Output> run(List<Input> inputs) {
        List<Output> res = new List<Output>();
        for (Input i : inputs) {
            Output o = new Output();
            Id acc = BYTP_Portal.accountId(i.accountId, i.contactId);
            o.extraLines = 0; o.capacityAnswer = ''; o.requestedLines = 0;
            // "We need 40 more Technicien lines": answer with the lines left and the amendment needed, not the whole list
            Object[] ask = requestedLines(i.request);
            if (ask != null) {
                BYTP_PA_Capacity.Output cap = BYTP_PA_Capacity.check(acc, (String) ask[1], (Integer) ask[0]);
                o.result = cap.result; o.capacityAnswer = cap.result; o.requestedLines = cap.requested == null ? 0 : cap.requested; o.extraLines = cap.extraLines == null ? 0 : cap.extraLines;
                if (cap.card != null) { ProfileCard pc = new ProfileCard(); pc.cardKind = cap.card.cardKind; pc.headline = cap.card.headline; pc.caption = cap.card.caption; pc.payloadJson = cap.card.payloadJson; o.card = pc; }
                res.add(o); continue;
            }
            List<BYTP_Portal.Profile> ps = BYTP_Portal.profiles(acc);
            List<String> s = new List<String>();
            for (BYTP_Portal.Profile p : ps) s.add(p.name + ': ' + p.active.intValue() + ' active, ' + p.open.intValue() + ' on order, ' + p.left.intValue() + ' left of ' + p.contracted.intValue() + ' at €' + p.price.setScale(2) + '/month (' + p.benefits + ')');
            o.result = ps.isEmpty() ? 'No active contract.' : 'Contract ' + ps[0].contractNumber + '. ' + String.join(s, ' | ');
            ProfileCard c = new ProfileCard(); c.cardKind = 'profiles'; c.headline = 'Your profiles';
            c.caption = ps.isEmpty() ? '' : 'Framework contract ' + ps[0].contractNumber; c.payloadJson = JSON.serialize(ps, true);
            o.card = c;
            res.add(o);
        }
        return res;
    }
    /** [number, profile] when the customer asks for a number of lines on a profile, else null. */
    public static Object[] requestedLines(String req) {
        if (String.isBlank(req)) return null;
        String t = req.toLowerCase();
        Matcher m = Pattern.compile('(\\d+)\\s*(?:more|extra|new|additional|other)?\\s*(?:lines?|lignes?)?\\s*(?:for|on|in|de|en|pour)?\\s*(?:the)?\\s*(directeur|commercial|technicien|bureau)').matcher(t);
        if (!m.find()) {
            m = Pattern.compile('(directeur|commercial|technicien|bureau)\\s*(?:profile)?\\s*:?\\s*(\\d+)\\s*(?:more|extra|new|additional)?\\s*(?:lines?|lignes?)').matcher(t);
            if (!m.find()) return null;
            return new Object[]{ Integer.valueOf(m.group(2)), m.group(1).capitalize() };
        }
        return new Object[]{ Integer.valueOf(m.group(1)), m.group(2).capitalize() };
    }
}
