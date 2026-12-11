from j import *
import time
apex("""
List<Order> e = [SELECT Id FROM Order WHERE OrderNumber IN ('00003042','00003043','00003044','00003045','00003046')];
delete e; System.debug('OUT_removed=' + e.size() + ' empty change orders');
""", 'cleanup – empty change orders from before the fix')
v,_ = apex(f"""
Contact m = [SELECT Id FROM Contact WHERE Name = 'Marc Dubois' LIMIT 1];
BYTP_PA_Change.Input i = new BYTP_PA_Change.Input(); i.contactId = m.Id; i.subscriber = '06 60 10 00 00'; i.changeType = 'Suspend'; i.details = 'Sarah Vincent is on leave';
BYTP_PA_Change.Output o = BYTP_PA_Change.run(new List<BYTP_PA_Change.Input>{{ i }})[0];
System.debug('OUT_chat=' + o.card.caption);
Case c = [SELECT Id, CaseNumber FROM Case WHERE AccountId = '{S['horizon']}' AND Subject LIKE 'MACD – Suspend – Sarah Vincent%' ORDER BY CreatedDate DESC LIMIT 1];
insert new CaseComment(ParentId = c.Id, CommentBody = 'Approved – line suspended during leave', IsPublished = true);
update new Case(Id = c.Id, Status = 'Closed'); System.debug('OUT_caseId=' + c.Id); System.debug('OUT_approved=' + c.CaseNumber);
""", 'Act 6.1–6.3 – Marc requests "Suspend the line 06 60 10 00 00", back office approves')
cid = v.get('caseId')
t0 = time.time()
for k in range(20):
    time.sleep(15)
    v,_ = apex(f"""
Asset a = [SELECT vlocity_cmt__ProvisioningStatus__c FROM Asset WHERE AccountId = '{S['horizon']}' AND vlocity_cmt__ParentItemId__c = null AND SerialNumber = '0660100000' LIMIT 1];
List<CaseComment> cc = [SELECT CommentBody FROM CaseComment WHERE ParentId = '{cid}' ORDER BY CreatedDate DESC LIMIT 1];
System.debug('OUT_line=' + a.vlocity_cmt__ProvisioningStatus__c + ' | last case comment: ' + (cc.isEmpty() ? '' : cc[0].CommentBody.left(160)));
""", f'   check at {int(time.time()-t0)}s')
    if v.get('line','').startswith('Suspended'): break
print(f"\n=> after about {int(time.time()-t0)} s: {v.get('line')}")
