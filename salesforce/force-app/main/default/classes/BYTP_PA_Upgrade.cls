/** Assistant Bouygues Pro actions: upgrade menu of a profile and content-change amendment request. */
public with sharing class BYTP_PA_Upgrade {
    public class Input {
        @InvocableVariable(label='Contact ID' description='Messaging end user contact; empty for the demo company') public String contactId;
        @InvocableVariable(label='Account ID') public String accountId;
        @InvocableVariable(label='Profile name' description='Contract profile to change: Directeur, Commercial, Technicien or Bureau' required=true) public String profileName;
        @InvocableVariable(label='Package name' description='Chosen package (Directeur, Commercial, Technicien, Bureau) or its product name. Leave empty to list the upgrade options.') public String packageName;
        @InvocableVariable(label='Requested by') public String requestedBy;
        @InvocableVariable(label='Existing lines' description='What happens to the lines already in use: NEW_LINES = they keep their current package and only the free seats get the new one; ALL_LINES = they move to the new package plan from the approval date and keep their phone. Leave empty until the customer has chosen.') public String scope;
    }
    public class Output {
        @InvocableVariable(label='Result') public String result;
        @InvocableVariable(label='Card') public BYTP_AgentCards.Card card;
        @InvocableVariable(label='Quote ID') public String quoteId;
    }
    @InvocableMethod(label='BYTP Portal Profile Upgrade' description='Without a package: lists the packages a contract profile can move to, with indicative prices. With a package: requests the content-change amendment of the framework contract for all seats of the profile.')
    public static List<Output> run(List<Input> inputs) {
        List<Output> res = new List<Output>();
        for (Input i : inputs) {
            Output o = new Output();
            Id acc = BYTP_Portal.accountId(i.accountId, i.contactId);
            if (String.isBlank(i.packageName)) {
                List<BYTP_Upgrade.Option> opts = BYTP_Upgrade.options(acc, i.profileName);
                List<String> t = new List<String>();
                for (BYTP_Upgrade.Option x : opts) t.add('Package ' + x.packageName + ' (' + x.productName + ', about €' + x.indicativePrice + '/line/month)');
                BYTP_Portal.Profile pr = BYTP_Portal.profile(acc, i.profileName);
                String seats = pr == null ? '' : ' The profile has ' + pr.contracted.intValue() + ' seats: ' + (pr.active + pr.open).intValue() + ' in use and ' + pr.left.intValue() + ' free.';
                o.result = opts.isEmpty() ? 'No other package is available for the ' + i.profileName + ' profile.' : 'The ' + i.profileName + ' profile can move to: ' + String.join(t, '; ') + '.' + seats
                    + ' The existing lines can either keep their current package (only the free seats get the new one) or move to the new package plan from the approval date, keeping their phone.';
                o.card = BYTP_AgentCards.of(BYTP_PortalCards.card('upgrades', 'Upgrade options – ' + i.profileName, 'Indicative prices at your contract rate; confirmed by your account manager.', opts));
            } else {
                BYTP_Upgrade.Result r = BYTP_Upgrade.requestUpgrade(acc, i.profileName, i.packageName, i.requestedBy, i.scope);
                o.result = r.message; o.quoteId = r.quoteId;
                Boolean ask = !r.ok && r.message != null && r.message.contains('Choose:');
                o.card = BYTP_AgentCards.of(BYTP_PortalCards.card(ask ? 'amend' : 'amendSent', r.ok ? 'Package change requested' : (ask ? 'What about the existing lines?' : 'Change not created'), r.message, r));
            }
            res.add(o);
        }
        return res;
    }
}
