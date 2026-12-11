from j import *
import time
def wait_line(target, label):
    t0 = time.time()
    for k in range(24):
        time.sleep(15)
        v,_ = apex(f"""
Asset a = [SELECT vlocity_cmt__ProvisioningStatus__c FROM Asset WHERE AccountId = '{S['horizon']}' AND vlocity_cmt__ParentItemId__c = null AND SerialNumber = '0660100000' LIMIT 1];
System.debug('OUT_line=' + a.vlocity_cmt__ProvisioningStatus__c);
""", f'   check at {int(time.time()-t0)}s')
        if v.get('line') == target: break
    print(f'\n=> {label}: {v.get("line")} after about {int(time.time()-t0)} s')
apex("""
Id m = [SELECT Id FROM Order WHERE OrderNumber = '00003042'].Id;
System.debug('OUT_enqueued=' + System.enqueueJob(new BYTP_Portal.SubmitJob(m, 0)));
""", 'Act 6 – restart the stuck change order 00003042')
wait_line('Suspended', 'Sarah Vincent (suspend)')
v,_ = apex(f"""
Contact m = [SELECT Id FROM Contact WHERE Name = 'Marc Dubois' LIMIT 1];
BYTP_PA_Change.Input i = new BYTP_PA_Change.Input(); i.contactId = m.Id; i.subscriber = '06 60 10 00 00'; i.changeType = 'Reactivate'; i.details = 'Back from leave';
BYTP_PA_Change.Output o = BYTP_PA_Change.run(new List<BYTP_PA_Change.Input>{{ i }})[0];
System.debug('OUT_chat=' + o.card.caption);
Case c = [SELECT Id, CaseNumber FROM Case WHERE AccountId = '{S['horizon']}' AND Subject LIKE 'MACD – Reactivate – Sarah Vincent%' ORDER BY CreatedDate DESC LIMIT 1];
insert new CaseComment(ParentId = c.Id, CommentBody = 'Approved – back from leave', IsPublished = true);
update new Case(Id = c.Id, Status = 'Closed'); System.debug('OUT_approved=' + c.CaseNumber);
""", 'Act 6 (clean run) – "Reactivate the line 06 60 10 00 00" + back-office approval')
wait_line('Active', 'Sarah Vincent (reactivate, clean run with the fix)')
