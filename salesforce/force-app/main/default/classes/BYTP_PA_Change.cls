/** Assistant Bouygues Pro action: BYTP Portal Request Change. */
public with sharing class BYTP_PA_Change {
    public class Input {
        @InvocableVariable(label='Contact ID' description='Messaging end user contact; empty for the demo company') public String contactId;
        @InvocableVariable(label='Account ID') public String accountId;
        @InvocableVariable(label='Subscriber' description='Subscriber name, mobile number or asset ID; empty for a whole profile') public String subscriber;
        @InvocableVariable(label='Profile name' description='For a change on all lines of a profile') public String profileName;
        @InvocableVariable(label='Change type' description='Suspend, Reactivate, Disconnect, Change profile, Replace device' required=true) public String changeType;
        @InvocableVariable(label='New profile') public String newProfile;
        @InvocableVariable(label='Details') public String details;
    }
    public class Output {
        @InvocableVariable(label='Result') public String result;
        @InvocableVariable(label='Card') public BYTP_AgentCards.Card card;

    }
    @InvocableMethod(label='BYTP Portal Request Change' description='Creates a change request (suspend, reactivate, disconnect, change profile, replace device) for one subscriber or a whole profile.')
    public static List<Output> run(List<Input> inputs) {
        List<Output> res = new List<Output>();
        for (Input i : inputs) {
            Output o = new Output();
            Id acc = BYTP_Portal.accountId(i.accountId, i.contactId);
            BYTP_Portal.ChangeResult r = wholeProfileGuard(acc, i);
            if (r == null) r = BYTP_Portal.requestChange(acc, i.subscriber, i.profileName, i.changeType, i.newProfile, i.details);
            o.result = r.message;
            o.card = BYTP_AgentCards.of(BYTP_PortalCards.card('change', r.ok ? 'Change request ' + r.caseNumber : 'No change created', r.message, r));
            res.add(o);
        }
        return res;
    }
    /** A profile change for a whole profile is almost always a fleet advisor recommendation (e.g. move the heavy Technicien users to Commercial):
     *  act on that recommendation so only the users concerned move. Without a matching recommendation, never move a large profile in one request. */
    @TestVisible static Integer maxWholeProfile = 10;
    @TestVisible static BYTP_Portal.ChangeResult wholeProfileGuard(Id acc, Input i) {
        if (String.isNotBlank(i.subscriber) || String.isBlank(i.profileName) || i.changeType == null || !i.changeType.equalsIgnoreCase('Change profile')) return null;
        List<BYTP_FleetAdvisor.Insight> insights = new List<BYTP_FleetAdvisor.Insight>();
        try { insights = BYTP_FleetAdvisor.analyse(acc).insights; } catch (Exception e) { System.debug(LoggingLevel.WARN, 'Fleet review unavailable: ' + e.getMessage()); }
        for (BYTP_FleetAdvisor.Insight it : insights) {
            if ((it.kind == 'move' || it.kind == 'roaming') && it.profile != null && it.profile.equalsIgnoreCase(i.profileName.trim())
                && (String.isBlank(i.newProfile) || (it.targetProfile != null && it.targetProfile.equalsIgnoreCase(i.newProfile.trim())))) {
                BYTP_Portal.ChangeResult r = BYTP_FleetAdvisor.act(acc, it.key, null);
                if (r.ok) r.message = 'As recommended, only the ' + it.lines + ' ' + it.profile + ' users concerned move to ' + it.targetProfile + ' (not the whole profile). ' + r.message;
                return r;
            }
        }
        Integer n = BYTP_Portal.lines(acc, null, i.profileName, null).size();
        if (n <= maxWholeProfile) return null;
        BYTP_Portal.ChangeResult r = new BYTP_Portal.ChangeResult();
        r.message = 'This would move all ' + n + ' ' + i.profileName + ' lines to ' + (String.isBlank(i.newProfile) ? 'another profile' : i.newProfile)
            + '. Nothing was created. To change the package of the whole profile, ask for a package change (contract amendment); to move some users, name them or ask for a fleet review.';
        return r;
    }
}
