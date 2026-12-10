/** Assistant Bouygues Pro action: how many lines can be ordered on a profile, and how many need a contract amendment. */
public with sharing class BYTP_PA_Capacity {
    public class Input {
        @InvocableVariable(label='Contact ID' description='Messaging end user contact; empty for the demo company') public String contactId;
        @InvocableVariable(label='Account ID') public String accountId;
        @InvocableVariable(label='Profile name' description='Directeur, Commercial, Technicien or Bureau' required=true) public String profileName;
        @InvocableVariable(label='Lines requested' description='Number of new lines the customer wants' required=true) public Integer requested;
    }
    public class Output {
        @InvocableVariable(label='Result') public String result;
        @InvocableVariable(label='Card') public BYTP_AgentCards.Card card;
        @InvocableVariable(label='Lines left') public Integer left;
        @InvocableVariable(label='Extra lines needing an amendment') public Integer extraLines;
        @InvocableVariable(label='Lines requested') public Integer requested;
    }
    public class Data {
        @AuraEnabled public Decimal price; @AuraEnabled public Decimal left; @AuraEnabled public Integer requested; @AuraEnabled public Integer extra; @AuraEnabled public String contractNumber;
    }
    @InvocableMethod(label='BYTP Portal Line Capacity' description='For a profile and a number of new lines: lines left in the contract, contracted price, and how many extra lines need a contract amendment.')
    public static List<Output> run(List<Input> inputs) {
        List<Output> res = new List<Output>();
        for (Input i : inputs) res.add(check(BYTP_Portal.accountId(i.accountId, i.contactId), i.profileName, i.requested));
        return res;
    }
    public static Output check(Id acc, String profileName, Integer requested) {
        Output o = new Output();
        BYTP_Portal.Profile p = BYTP_Portal.profile(acc, profileName);
        if (p == null || !BYTP_Portal.MOBILE.contains(p.name)) { o.result = 'No mobile profile named "' + profileName + '" in your contract.'; return o; }
        Integer n = requested == null || requested < 1 ? 1 : requested;
        Integer left = p.left == null ? 0 : p.left.intValue();
        Data d = new Data(); d.price = p.price.setScale(2); d.left = left; d.requested = n; d.contractNumber = p.contractNumber;
        o.left = left; o.requested = n;
        String price = '€' + p.price.setScale(2) + '/line/month';
        if (n <= left) {
            o.extraLines = 0; d.extra = 0;
            o.result = 'Yes: ' + n + ' ' + p.name + ' line(s) can be ordered now at your contract price of ' + price + ' (' + left + ' left in contract ' + p.contractNumber + '). Send the subscribers\' first and last names to place the order.';
            o.card = BYTP_AgentCards.of(BYTP_PortalCards.card('order', n + ' ' + p.name + ' lines available', o.result, d));
        } else {
            Integer extra = n - left; o.extraLines = extra; d.extra = extra;
            o.result = 'You have ' + left + ' ' + p.name + ' line(s) left in contract ' + p.contractNumber + ' at ' + price + '. For ' + n + ' lines, ' + extra
                + ' extra line(s) need a contract amendment at the same price, co-terminated with your contract. '
                + (left > 0 ? 'The ' + left + ' available line(s) can be ordered right away with the subscribers\' names. ' : '')
                + 'Shall I request the amendment for ' + extra + ' line(s)?';
            o.card = BYTP_AgentCards.of(BYTP_PortalCards.card('amend', p.name + ': amendment needed for ' + extra + ' line(s)', o.result, d));
        }
        return o;
    }
}
