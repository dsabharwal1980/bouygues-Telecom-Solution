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
}
