/** Contract profile added or its product changed: refresh the customer's order templates (BYTP_TemplateSync). */
trigger BYTP_ContractLineTemplateSync on vlocity_cmt__ContractLineItem__c (after insert, after update) {
    Set<Id> ids = new Set<Id>();
    for (vlocity_cmt__ContractLineItem__c l : Trigger.new)
        if (Trigger.isInsert || l.vlocity_cmt__Product2Id__c != Trigger.oldMap.get(l.Id).vlocity_cmt__Product2Id__c) ids.add(l.vlocity_cmt__ContractId__c);
    ids.remove(null);
    BYTP_TemplateSync.requestSync(ids);
}
