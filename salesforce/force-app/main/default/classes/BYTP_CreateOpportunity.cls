/** Agent action: creates the opportunity for a business customer from the seller's request or meeting notes (discovery notes). */
public with sharing class BYTP_CreateOpportunity {
    public class Input {
        @InvocableVariable(label='Account ID or name' description='Business account ID (001...) or customer name' required=true) public String account;
        @InvocableVariable(label='Opportunity name') public String opportunityName;
        @InvocableVariable(label='Discovery notes' description='Customer needs, as given by the seller') public String needs;
        @InvocableVariable(label='Close date (YYYY-MM-DD)') public String closeDate;
        @InvocableVariable(label='Amount (EUR)') public Decimal amount;
    }
    public class Output {
        @InvocableVariable public String opportunityId;
        @InvocableVariable public String result;
        @InvocableVariable(label='Opportunity record') public Opportunity record;
    }
    @InvocableMethod(label='BYTP Create Opportunity' description='Creates the opportunity on the business account with the discovery notes, stage Qualification.')
    public static List<Output> create(List<Input> inputs) {
        List<Output> res = new List<Output>();
        for (Input i : inputs) {
            Output o = new Output();
            Account acc = findAccount(i.account);
            if (acc == null) { o.result = 'No business account found for "' + i.account + '".'; res.add(o); continue; }
            Date close = Date.today().addDays(60);
            if (String.isNotBlank(i.closeDate)) { try { close = Date.valueOf(i.closeDate.trim()); } catch (Exception e) {} }
            Opportunity opp = new Opportunity(AccountId = acc.Id, StageName = 'Qualification', CloseDate = close, Amount = i.amount,
                Name = (String.isBlank(i.opportunityName) ? acc.Name + ' – Flotte mobile ' + close.year() : i.opportunityName).left(120),
                Description = String.isBlank(i.needs) ? null : i.needs.left(32000));
            insert opp;
            List<String> sites = new List<String>();
            for (Account s : [SELECT Name FROM Account WHERE ParentId = :acc.Id AND RecordType.DeveloperName = 'Service' ORDER BY Name]) sites.add(s.Name.substringAfter('– ').trim());
            o.opportunityId = opp.Id;
            o.record = [SELECT Id, Name, StageName, CloseDate, Amount, AccountId FROM Opportunity WHERE Id = :opp.Id];
            o.result = 'Opportunity "' + opp.Name + '" created on ' + acc.Name + ' (stage Qualification, close date ' + String.valueOf(close)
                + (i.amount == null ? '' : ', amount €' + i.amount.format()) + '). Customer sites: ' + (sites.isEmpty() ? 'none' : String.join(sites, ', ')) + '.';
            res.add(o);
        }
        return res;
    }
    static Account findAccount(String v) {
        if (String.isBlank(v)) return null;
        v = v.trim();
        if (Pattern.matches('001[a-zA-Z0-9]{12}([a-zA-Z0-9]{3})?', v)) {
            List<Account> a = [SELECT Id, Name FROM Account WHERE Id = :v];
            return a.isEmpty() ? null : a[0];
        }
        List<Account> a = [SELECT Id, Name FROM Account WHERE Name = :v AND ParentId = null ORDER BY CreatedDate LIMIT 1];
        if (!a.isEmpty()) return a[0];
        String pat = '%' + v + '%';
        a = [SELECT Id, Name FROM Account WHERE Name LIKE :pat AND ParentId = null ORDER BY CreatedDate LIMIT 1];
        return a.isEmpty() ? null : a[0];
    }
}
