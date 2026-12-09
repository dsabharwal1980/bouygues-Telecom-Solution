/** Bouygues closes (approves) a portal MACD change request -> standard ESM change order on the assets. */
trigger BYTP_CaseMacdTrigger on Case (after update) {
    List<Case> approved = new List<Case>();
    for (Case c : Trigger.new) if (c.IsClosed && !Trigger.oldMap.get(c.Id).IsClosed && c.Subject != null && c.Subject.startsWith('MACD – ')) approved.add(c);
    if (!approved.isEmpty()) BYTP_Macd.onApproved(approved);
}
