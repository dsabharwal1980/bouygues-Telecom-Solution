/** Agent action: reads the opportunity needs (discovery notes), the customer sites and the existing quotes. */
public with sharing class BYTP_GetDealContext {
    public class Input {
        @InvocableVariable(label='Opportunity or quote ID' required=true) public String recordId;
    }
    public class Output {
        @InvocableVariable public String opportunityId;
        @InvocableVariable public String accountName;
        @InvocableVariable public String needs;
        @InvocableVariable public String sites;
        @InvocableVariable public String quotes;
    }
    @InvocableMethod(label='BYTP Get Deal Context' description='Returns the discovery notes, sites and quotes of an opportunity (or of the quote\'s opportunity).')
    public static List<Output> get(List<Input> inputs) {
        List<Output> res = new List<Output>();
        for (Input i : inputs) {
            Id rid = i.recordId;
            Id oppId = rid.getSObjectType() == Quote.SObjectType ? [SELECT OpportunityId FROM Quote WHERE Id = :rid].OpportunityId : rid;
            Opportunity o = [SELECT Id, Name, Description, AccountId, Account.Name FROM Opportunity WHERE Id = :oppId];
            Output out = new Output();
            out.opportunityId = o.Id; out.accountName = o.Account.Name; out.needs = o.Description;
            List<String> s = new List<String>();
            for (Account a : [SELECT Name, ShippingStreet, ShippingCity FROM Account WHERE ParentId = :o.AccountId AND RecordType.DeveloperName = 'Service' ORDER BY Name]) s.add(a.Name + ' (' + a.ShippingStreet + ', ' + a.ShippingCity + ')');
            out.sites = String.join(s, '; ');
            List<String> qs = new List<String>();
            for (Quote q : [SELECT Id, Name, Status, vlocity_cmt__EffectiveRecurringTotal__c FROM Quote WHERE OpportunityId = :o.Id AND RecordType.DeveloperName = 'EnterpriseQuote' ORDER BY CreatedDate DESC LIMIT 5])
                qs.add(q.Name + ' [' + q.Id + '] ' + q.Status + ', €' + q.vlocity_cmt__EffectiveRecurringTotal__c + '/month');
            out.quotes = qs.isEmpty() ? 'No quote yet.' : String.join(qs, '; ');
            res.add(out);
        }
        return res;
    }
}
