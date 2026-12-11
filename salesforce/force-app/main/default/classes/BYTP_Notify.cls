/** Bell notifications (custom notification BYTP_Record_Created) when a quote, amendment quote, contract or case is created.
 *  Recipients: the back office (Alex Morgan) and the record owner. Never blocks the business transaction. */
public without sharing class BYTP_Notify {
    @TestVisible static Integer sent = 0;
    static Id typeId() {
        List<CustomNotificationType> t = [SELECT Id FROM CustomNotificationType WHERE DeveloperName = 'BYTP_Record_Created' LIMIT 1];
        return t.isEmpty() ? null : t[0].Id;
    }
    static Set<String> recipients(Id ownerId) {
        Set<String> r = new Set<String>();
        for (User u : [SELECT Id FROM User WHERE Name = 'Alex Morgan' AND IsActive = true LIMIT 1]) r.add(u.Id);
        if (ownerId != null && String.valueOf(ownerId).startsWith('005')) r.add(ownerId);
        return r;
    }
    static void send(Id target, Id ownerId, String title, String body) {
        try {
            Id t = typeId(); if (t == null) return;
            Messaging.CustomNotification n = new Messaging.CustomNotification();
            n.setNotificationTypeId(t); n.setTargetId(target); n.setTitle(title.left(250)); n.setBody(body.left(750));
            if (!Test.isRunningTest()) n.send(recipients(ownerId));
            sent++;
        } catch (Exception e) { System.debug(LoggingLevel.WARN, 'BYTP_Notify: ' + e.getMessage()); }
    }

    public static void quotes(List<Quote> qs) {
        Set<Id> opp = new Set<Id>(); Set<Id> acc = new Set<Id>();
        for (Quote q : qs) { if (q.OpportunityId != null) opp.add(q.OpportunityId); if (q.AccountId != null) acc.add(q.AccountId); }
        Map<Id, Opportunity> opps = new Map<Id, Opportunity>([SELECT Id, ContractId, Name, Account.Name FROM Opportunity WHERE Id IN :opp]);
        Map<Id, Account> accs = new Map<Id, Account>([SELECT Id, Name FROM Account WHERE Id IN :acc]);
        Integer n = 0;
        for (Quote q : qs) {
            String name = q.Name == null ? '' : q.Name;
            if (name.startsWith('Test Working Cart') || n++ >= 10) continue;
            Opportunity o = opps.get(q.OpportunityId);
            String kind = name.contains('Avenant') || (o != null && o.ContractId != null) || (o != null && o.Name.contains('Avenant')) ? 'Amendment quote'
                : name.startsWith('Changement') ? 'Change order quote' : 'Quote';
            String customer = accs.containsKey(q.AccountId) ? accs.get(q.AccountId).Name : (o != null && o.Account != null ? o.Account.Name : '');
            send(q.Id, q.OwnerId, kind + ' created' + (String.isBlank(customer) ? '' : ' – ' + customer), name + (String.isBlank(q.Status) ? '' : ' · Status ' + q.Status));
        }
    }
    public static void contracts(List<Contract> cs) {
        Set<Id> acc = new Set<Id>(); for (Contract c : cs) acc.add(c.AccountId);
        Map<Id, Account> accs = new Map<Id, Account>([SELECT Id, Name FROM Account WHERE Id IN :acc]);
        Integer n = 0;
        for (Contract c : cs) { if (n++ >= 10) break;
            String customer = accs.containsKey(c.AccountId) ? accs.get(c.AccountId).Name : '';
            send(c.Id, c.OwnerId, 'Framework contract created' + (String.isBlank(customer) ? '' : ' – ' + customer),
                'Contract ' + (c.Name == null ? '' : c.Name + ' ') + '· Status ' + c.Status + (c.StartDate == null ? '' : ' · Start ' + c.StartDate.format()) + (c.ContractTerm == null ? '' : ' · ' + c.ContractTerm + ' months'));
        }
    }
    public static void cases(List<Case> cs) {
        Set<Id> acc = new Set<Id>(); for (Case c : cs) if (c.AccountId != null) acc.add(c.AccountId);
        Map<Id, Account> accs = new Map<Id, Account>([SELECT Id, Name FROM Account WHERE Id IN :acc]);
        Integer n = 0;
        for (Case c : cs) { if (n++ >= 10) break;
            String customer = accs.containsKey(c.AccountId) ? accs.get(c.AccountId).Name : '';
            Boolean macd = c.Subject != null && c.Subject.startsWith('MACD – ');
            send(c.Id, c.OwnerId, (macd ? 'Change request to approve' : 'Case created') + (String.isBlank(customer) ? '' : ' – ' + customer),
                (c.Subject == null ? 'New case' : c.Subject) + (String.isBlank(c.Origin) ? '' : ' · ' + c.Origin));
        }
    }
}
