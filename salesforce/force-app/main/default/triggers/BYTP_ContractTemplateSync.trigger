/** Framework contract activated: refresh the customer's order templates (BYTP_TemplateSync). */
trigger BYTP_ContractTemplateSync on Contract (after update) {
    Set<Id> ids = new Set<Id>();
    for (Contract c : Trigger.new) if (c.Status == 'Activated' && Trigger.oldMap.get(c.Id).Status != 'Activated') ids.add(c.Id);
    BYTP_TemplateSync.requestSync(ids);
}
