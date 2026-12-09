/** Agent action: creates the framework contract from an accepted quote (contract groups per profile, contract lines) and can activate it. */
public with sharing class BYTP_CreateFrameContract {
    public class Input {
        @InvocableVariable(label='Quote ID' required=true) public String quoteId;
        @InvocableVariable(label='Activate' description='True to mark the contract as signed and activated') public Boolean activateContract;
    }
    public class Output {
        @InvocableVariable public String contractId;
        @InvocableVariable public String result;
    }
    @InvocableMethod(label='BYTP Create Frame Contract' description='Creates the framework contract with one contract group per profile from the quote.')
    public static List<Output> create(List<Input> inputs) {
        List<Output> res = new List<Output>();
        for (Input i : inputs) {
            Output o = new Output();
            Id cid = BYTP_Deal.createContract(i.quoteId);
            o.contractId = cid;
            if (i.activateContract == true) {
                // follow the standard contract lifecycle (Contract State Model)
                for (String st : new List<String>{ 'Awaiting Approval', 'Negotiating', 'Awaiting Signature', 'Signed', 'Activated' }) {
                    update new Contract(Id = cid, Status = st);
                }
                update new Quote(Id = i.quoteId, Status = 'Accepted');
            }
            Contract c = [SELECT ContractNumber, Status FROM Contract WHERE Id = :cid];
            o.result = 'Contract ' + c.ContractNumber + ' created (' + c.Status + ') with ' + [SELECT COUNT() FROM vlocity_cmt__ContractGroup__c WHERE vlocity_cmt__ContractId__c = :cid]
                + ' profile groups and ' + [SELECT COUNT() FROM vlocity_cmt__ContractLineItem__c WHERE vlocity_cmt__ContractId__c = :cid] + ' contract lines.';
            res.add(o);
        }
        return res;
    }
}
