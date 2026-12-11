from j import *
import time
v,_ = apex(f"""
BYTP_FleetAdvisor.Report r = BYTP_FleetAdvisor.analyse('{S['horizon']}');
Integer k = 0; for (BYTP_FleetAdvisor.Insight i : r.insights) {{ k++; System.debug('OUT_rec' + k + '=' + i.key + ' | ' + i.title + ' | ' + i.monthlyImpact); }}
""", 'Act 5.1b – the five recommendations')
key = next((val.split(' | ')[0] for kk,val in v.items() if 'Technicien' in val and ('move' in val.lower() or 'heavy' in val.lower())), None)
print('   heavy-Technicien insight key:', key)
v,_ = apex(f"""
BYTP_Portal.ChangeResult r = BYTP_FleetAdvisor.act('{S['horizon']}', '{key}', 'Sophie Durand');
System.debug('OUT_result=' + r.ok + ' | ' + r.message + ' | case ' + r.caseNumber + ' | lines ' + r.linesAffected);
""", 'Act 5.3 – "Do the recommendation to move the heavy Technicien users to Commercial"')
apex(f"""
BYTP_FleetAdvisor.Report r = BYTP_FleetAdvisor.analyse('{S['horizon']}');
System.debug('OUT_inProgress=' + r.inProgress.size() + ' request(s) | recommendations now ' + r.insights.size());
""", 'Act 5.3b – the Advisor shows it "In progress" and stops recommending it')
v,_ = apex(f"""
Contact m = [SELECT Id FROM Contact WHERE Name = 'Marc Dubois' LIMIT 1];
BYTP_PA_Change.Input i = new BYTP_PA_Change.Input(); i.contactId = m.Id; i.subscriber = '06 60 10 00 00'; i.changeType = 'Suspend'; i.details = 'Sarah Vincent is on leave';
BYTP_PA_Change.Output o = BYTP_PA_Change.run(new List<BYTP_PA_Change.Input>{{ i }})[0];
System.debug('OUT_chat=' + String.valueOf(o).left(400));
Case c = [SELECT Id, CaseNumber, Subject, Status FROM Case WHERE AccountId = '{S['horizon']}' AND Subject LIKE 'MACD – Suspend – Sarah Vincent%' ORDER BY CreatedDate DESC LIMIT 1];
System.debug('OUT_caseId=' + c.Id); System.debug('OUT_case=' + c.CaseNumber + ' | ' + c.Subject + ' | ' + c.Status);
""", 'Act 6.1 – Marc: "Suspend the line 06 60 10 00 00, Sarah Vincent is on leave"')
S['sarah_case'] = v.get('caseId'); save()
apex(f"""
Case c = new Case(Id = '{S['sarah_case']}', Status = 'Closed');
insert new CaseComment(ParentId = c.Id, CommentBody = 'Approved – line suspended during leave', IsPublished = true);
update c; System.debug('OUT_approved=yes');
""", 'Act 6.3 – back office: comment and Approve change')
t0 = time.time()
for k in range(16):
    time.sleep(15)
    v,_ = apex(f"""
Asset a = [SELECT vlocity_cmt__ProvisioningStatus__c, Status FROM Asset WHERE AccountId = '{S['horizon']}' AND vlocity_cmt__ParentItemId__c = null AND SerialNumber = '0660100000' LIMIT 1];
Case c = [SELECT Description FROM Case WHERE Id = '{S['sarah_case']}'];
System.debug('OUT_line=' + a.vlocity_cmt__ProvisioningStatus__c + ' / ' + a.Status + ' | change order: ' + (c.Description != null && c.Description.contains('Change order:') ? c.Description.substringAfter('Change order: ').left(60) : 'not yet'));
""", f'   change order check at {int(time.time()-t0)}s')
    if v.get('line','').startswith('Suspended'): break
print(f'\n=> Sarah Vincent line after about {int(time.time()-t0)} s: {v.get("line")}')
