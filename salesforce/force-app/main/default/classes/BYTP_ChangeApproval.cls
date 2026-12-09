/**
 * Bouygues back office: review and approve or reject a customer change request (MACD case) from the Enterprise Sales app.
 * Approve = the case is closed with the decision; the case trigger then runs the standard ESM change order (BYTP_Macd).
 * Reject  = the case is closed with the reason; no change order is created. The portal shows the decision.
 */
public with sharing class BYTP_ChangeApproval {
    public static final String REJECTED_TAG = 'not created – rejected by ';
    public class LineRow { @AuraEnabled public String subscriber; @AuraEnabled public String profile; @AuraEnabled public String offer; @AuraEnabled public String status; }
    public class Check { @AuraEnabled public Boolean ok; @AuraEnabled public String text; }
    public class Review {
        @AuraEnabled public Boolean isChange = false;
        @AuraEnabled public String caseNumber; @AuraEnabled public String account; @AuraEnabled public String changeType; @AuraEnabled public String newProfile;
        @AuraEnabled public String requestedFrom; @AuraEnabled public String why; @AuraEnabled public String decision;   // Pending | Approved | Rejected
        @AuraEnabled public String outcome; @AuraEnabled public Boolean canDecide = false;
        @AuraEnabled public List<LineRow> lines = new List<LineRow>();
        @AuraEnabled public List<Check> checks = new List<Check>();
    }
    public static String decisionOf(Case c) {
        String d = c.Description == null ? '' : c.Description;
        if (d.contains(REJECTED_TAG)) return 'Rejected';
        if (c.IsClosed) return 'Approved';
        return 'Pending';
    }

    @AuraEnabled
    public static Review review(Id caseId) {
        Case c = [SELECT Id, CaseNumber, Subject, Description, Status, IsClosed, AccountId, Account.Name, CreatedDate FROM Case WHERE Id = :caseId];
        Review r = new Review();
        r.caseNumber = c.CaseNumber; r.account = c.Account == null ? null : c.Account.Name;
        r.isChange = c.Subject != null && c.Subject.startsWith('MACD – ');
        if (!r.isChange) return r;
        r.changeType = BYTP_Macd.changeType(c); r.newProfile = BYTP_Macd.newProfile(c);
        String d = c.Description == null ? '' : c.Description;
        r.requestedFrom = d.substringBefore('\n').left(300);
        r.why = d.contains('Why: ') ? d.substringAfter('Why: ').substringBefore('\n') : null;
        r.decision = decisionOf(c);
        if (d.contains(BYTP_Macd.APPLIED_TAG)) r.outcome = BYTP_Macd.APPLIED_TAG + d.substringAfter(BYTP_Macd.APPLIED_TAG).substringBefore('\n');
        List<Id> ids = BYTP_Macd.assetIds(c);
        Map<Id, String> profileByProduct = new Map<Id, String>();
        Map<String, BYTP_Portal.Profile> profiles = new Map<String, BYTP_Portal.Profile>();
        if (c.AccountId != null) for (BYTP_Portal.Profile p : BYTP_Portal.profiles(c.AccountId)) { profiles.put(p.name, p); for (Id x : p.products) profileByProduct.put(x, p.name); }
        Integer foreign = 0;
        for (Asset a : [SELECT Name, AccountId, Product2Id, Status, vlocity_cmt__ProvisioningStatus__c, vlocity_cmt__ServiceAccountId__r.Name FROM Asset WHERE Id IN :ids]) {
            LineRow l = new LineRow(); l.subscriber = a.vlocity_cmt__ServiceAccountId__r == null ? a.Name : a.vlocity_cmt__ServiceAccountId__r.Name;
            l.profile = profileByProduct.get(a.Product2Id); l.offer = a.Name;
            l.status = a.vlocity_cmt__ProvisioningStatus__c == null ? a.Status : a.vlocity_cmt__ProvisioningStatus__c;
            if (a.AccountId != c.AccountId) foreign++;
            if (r.lines.size() < 200) r.lines.add(l);
        }
        Contract k = c.AccountId == null ? null : BYTP_Portal.activeContract(c.AccountId);
        r.checks.add(chk(k != null, k != null ? 'Active framework contract ' + k.ContractNumber : 'No active framework contract for this customer'));
        r.checks.add(chk(!ids.isEmpty() && foreign == 0, ids.isEmpty() ? 'No line attached to the request' : foreign == 0 ? ids.size() + ' line(s), all belonging to ' + r.account : foreign + ' line(s) do not belong to this customer'));
        if (r.changeType == 'Change profile') {
            BYTP_Portal.Profile t = r.newProfile == null ? null : profiles.get(r.newProfile);
            Integer need = ids.size(), left = t == null || t.left == null ? 0 : t.left.intValue();
            r.checks.add(chk(t != null && left >= need, t == null ? 'Target profile "' + r.newProfile + '" is not in the contract'
                : 'Target profile ' + t.name + ': ' + left + ' seat(s) left for ' + need + ' line(s)' + (left >= need ? '' : ' – approve only after a seat amendment')));
        }
        if (r.changeType == 'Reactivate' || r.changeType == 'Suspend' || r.changeType == 'Disconnect') {
            Integer already = 0;
            for (LineRow l : r.lines) if ((r.changeType == 'Suspend' && l.status == 'Suspended') || (r.changeType == 'Disconnect' && (l.status == 'Deleted' || l.status == 'Disconnected'))
                || (r.changeType == 'Reactivate' && l.status != 'Suspended')) already++;
            r.checks.add(chk(already == 0, already == 0 ? 'All lines are in the right state for ' + r.changeType.toLowerCase() : already + ' line(s) are already in the target state or cannot be ' + r.changeType.toLowerCase() + 'd'));
        }
        r.checks.add(chk(BYTP_Macd.ACTION_BY_TYPE.containsKey(r.changeType), 'Standard ESM change order: ' + (BYTP_Macd.ACTION_BY_TYPE.containsKey(r.changeType) ? BYTP_Macd.ACTION_BY_TYPE.get(r.changeType) + ' from the assets' : 'not supported')));
        r.canDecide = !c.IsClosed && BYTP_Macd.executable(c);
        return r;
    }
    static Check chk(Boolean ok, String t) { Check x = new Check(); x.ok = ok; x.text = t; return x; }

    @AuraEnabled
    public static Review approve(Id caseId, String comment) {
        Case c = [SELECT Id, Subject, Description, IsClosed FROM Case WHERE Id = :caseId];
        if (c.IsClosed || !BYTP_Macd.executable(c)) throw new AuraHandledException('This request has already been decided or cannot be executed.');
        insert new CaseComment(ParentId = caseId, IsPublished = true, CommentBody = ('Approved by ' + UserInfo.getName() + (String.isBlank(comment) ? '' : ': ' + comment)).left(4000));
        update new Case(Id = caseId, Status = 'Closed');   // the case trigger creates the ESM change order
        return review(caseId);
    }
    @AuraEnabled
    public static Review reject(Id caseId, String reason) {
        Case c = [SELECT Id, Description, IsClosed FROM Case WHERE Id = :caseId];
        if (c.IsClosed) throw new AuraHandledException('This request has already been decided.');
        if (String.isBlank(reason)) throw new AuraHandledException('Give the customer a reason for the rejection.');
        String who = UserInfo.getName();
        insert new CaseComment(ParentId = caseId, IsPublished = true, CommentBody = ('Rejected by ' + who + ': ' + reason).left(4000));
        update new Case(Id = caseId, Status = 'Closed', Description = ((c.Description == null ? '' : c.Description) + '\n' + BYTP_Macd.APPLIED_TAG + REJECTED_TAG + who + ': ' + reason).left(32000));
        return review(caseId);
    }
}
