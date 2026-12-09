/** Agent action: creates the enterprise quote for an opportunity (standard Create Quote) and adds the customer sites (standard Create Quote Members). */
public with sharing class BYTP_StartProfileQuote {
    public class Input {
        @InvocableVariable(label='Opportunity ID' required=true) public String opportunityId;
        @InvocableVariable(label='Quote name') public String quoteName;
    }
    public class Output {
        @InvocableVariable public String quoteId;
        @InvocableVariable public String result;
        @InvocableVariable(label='Quote record') public Quote record;
    }
    @InvocableMethod(label='BYTP Start Profile Quote' description='Creates the enterprise quote from the opportunity and adds the customer sites as locations.')
    public static List<Output> start(List<Input> inputs) {
        List<Output> res = new List<Output>();
        Id pl = [SELECT Id FROM vlocity_cmt__PriceList__c WHERE Name = 'B2B Pricelist' LIMIT 1].Id;
        for (Input i : inputs) {
            Output o = new Output();
            Opportunity opp = [SELECT Id, Name, AccountId FROM Opportunity WHERE Id = :i.opportunityId];
            Map<String, Object> q = BYTP_Ootb.call('B2BCmexCreateQuoteInvocable', new Map<String, Object>{
                'accountId' => opp.AccountId, 'opportunityId' => opp.Id, 'priceList' => pl,
                'quoteName' => String.isBlank(i.quoteName) ? opp.Name + ' – Devis profils' : i.quoteName });
            o.quoteId = (String) q.get('quoteId');
            List<Map<String, Object>> members = new List<Map<String, Object>>();
            // sites = Service accounts (service location) with their Premises; subscribers are Subscriber accounts and join via the profile groups
            for (Account s : [SELECT Id, Name, ShippingStreet, ShippingCity, ShippingPostalCode, ShippingCountry, vlocity_cmt__PremisesId__c FROM Account WHERE ParentId = :opp.AccountId AND RecordType.DeveloperName = 'Service' ORDER BY Name]) {
                Map<String, Object> m = new Map<String, Object>{ 'Name' => s.Name.substringAfter('– ').trim(), 'vlocity_cmt__MemberType__c' => 'Location',
                    'vlocity_cmt__StreetAddress__c' => s.ShippingStreet, 'vlocity_cmt__City__c' => s.ShippingCity, 'vlocity_cmt__PostalCode__c' => s.ShippingPostalCode,
                    'vlocity_cmt__Country__c' => s.ShippingCountry, 'vlocity_cmt__ServiceAccountId__c' => s.Id };
                if (s.vlocity_cmt__PremisesId__c != null) m.put('vlocity_cmt__PremisesId__c', s.vlocity_cmt__PremisesId__c);
                members.add(m);
            }
            if (!members.isEmpty() && o.quoteId != null) {
                BYTP_Ootb.call('B2BCmexCreateQuoteMembersInvocable', new Map<String, Object>{ 'quoteId' => o.quoteId, 'members' => JSON.serialize(members), 'checkDuplicate' => false });
            }
            o.result = 'Quote created with ' + members.size() + ' sites.';
            if (o.quoteId != null) o.record = [SELECT Id, Name, Status, OpportunityId FROM Quote WHERE Id = :o.quoteId];
            res.add(o);
        }
        return res;
    }
}
