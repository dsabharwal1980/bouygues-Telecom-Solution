/** Assistant Bouygues Pro action: BYTP Portal Lines. */
public with sharing class BYTP_PA_Lines {
    public class Input {
        @InvocableVariable(label='Contact ID' description='Messaging end user contact; empty for the demo company') public String contactId;
        @InvocableVariable(label='Account ID') public String accountId;
        @InvocableVariable(label='Search' description='Name or number filter') public String search;
        @InvocableVariable(label='Profile name') public String profileName;
    }
    public class Output {
        @InvocableVariable(label='Result') public String result;
        @InvocableVariable(label='Card') public BYTP_AgentCards.Card card;

    }
    @InvocableMethod(label='BYTP Portal Lines' description='Lists the active lines of the company, filtered by profile or name.')
    public static List<Output> run(List<Input> inputs) {
        List<Output> res = new List<Output>();
        for (Input i : inputs) {
            Output o = new Output();
            Id acc = BYTP_Portal.accountId(i.accountId, i.contactId);
            List<BYTP_Portal.Line> ls = BYTP_Portal.lines(acc, i.search, i.profileName, 20);
            List<String> s = new List<String>();
            for (BYTP_Portal.Line l : ls) s.add(l.subscriber + ' (' + l.profile + ', ' + l.status + ')');
            o.result = ls.size() + ' line(s): ' + String.join(s, ', ');
            o.card = BYTP_AgentCards.of(BYTP_PortalCards.card('lines', 'Lines' + (String.isBlank(i.profileName) ? '' : ' – ' + i.profileName), ls.size() + ' shown', ls));
            res.add(o);
        }
        return res;
    }
}
