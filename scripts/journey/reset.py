from j import *
cut = S['hz_cutoff']

apex(f"""
Id hz = '{S['horizon']}';
Datetime cut = (Datetime) JSON.deserialize('"{cut}"', Datetime.class);
List<Case> cs = [SELECT Id, CaseNumber FROM Case WHERE AccountId = :hz AND CreatedDate > :cut];
List<String> nums = new List<String>(); for (Case c : cs) nums.add(c.CaseNumber);
List<Order> os = [SELECT Id, Status FROM Order WHERE AccountId = :hz AND CreatedDate > :cut];
for (Order o : os) o.Status = 'Draft'; if (!os.isEmpty()) {{ update os; delete os; }}
List<Quote> qs = [SELECT Id FROM Quote WHERE AccountId = :hz AND CreatedDate > :cut];
List<Opportunity> ops = [SELECT Id FROM Opportunity WHERE AccountId = :hz AND CreatedDate > :cut];
delete cs; delete qs; delete ops;
// the approved suspension of Sarah Vincent: put her line back as it was
Set<String> refs = new Set<String>(); for (Asset r : [SELECT vlocity_cmt__AssetReferenceId__c FROM Asset WHERE AccountId = :hz AND SerialNumber = '0660100000']) if (r.vlocity_cmt__AssetReferenceId__c != null) refs.add(r.vlocity_cmt__AssetReferenceId__c);
List<Asset> sarah = [SELECT Id FROM Asset WHERE AccountId = :hz AND (SerialNumber = '0660100000' OR vlocity_cmt__RootItemId__c IN :refs)];
for (Asset a : sarah) {{ a.vlocity_cmt__ProvisioningStatus__c = 'Active'; a.Status = 'Installed'; }} update sarah;
System.debug('OUT_horizon=removed cases ' + String.join(nums, ', ') + ' | orders ' + os.size() + ' | quotes ' + qs.size() + ' | opportunities ' + ops.size() + ' | Sarah Vincent line(s) reset ' + sarah.size());
""", 'reset Groupe Horizon (records created during this run)')
apex(f"""
Id hz = '{S['horizon']}'; Id al = '{S['altea']}';
System.debug('OUT_alteaNow=opps ' + [SELECT COUNT() FROM Opportunity WHERE AccountId = :al] + ', quotes ' + [SELECT COUNT() FROM Quote WHERE AccountId = :al] + ', contracts ' + [SELECT COUNT() FROM Contract WHERE AccountId = :al] + ', orders ' + [SELECT COUNT() FROM Order WHERE AccountId = :al] + ', assets ' + [SELECT COUNT() FROM Asset WHERE AccountId = :al] + ', templates ' + [SELECT COUNT() FROM vlocity_cmt__SalesConfigTemplate__c WHERE Name LIKE 'Groupe Altea%' AND vlocity_cmt__Status__c != 'Obsolete']);
List<Case> open = [SELECT CaseNumber, Subject FROM Case WHERE AccountId = :hz AND IsClosed = false];
List<String> o = new List<String>(); for (Case c : open) o.add(c.CaseNumber + ' ' + c.Subject);
System.debug('OUT_horizonOpenCases=' + String.join(o, ' ; '));
Asset s = [SELECT vlocity_cmt__ProvisioningStatus__c FROM Asset WHERE AccountId = :hz AND vlocity_cmt__ParentItemId__c = null AND SerialNumber = '0660100000' LIMIT 1];
System.debug('OUT_sarah=' + s.vlocity_cmt__ProvisioningStatus__c);
BYTP_FleetAdvisor.Report r = BYTP_FleetAdvisor.analyse(hz);
System.debug('OUT_advisor=' + r.lines + ' lines, ' + r.insights.size() + ' recommendations, ' + r.inProgress.size() + ' in progress');
""", 'check the reset')
