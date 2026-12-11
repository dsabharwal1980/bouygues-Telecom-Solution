from j import *
import time, json as _j
v, _ = apex("""
Contact c = [SELECT Id, Name, AccountId FROM Contact WHERE Name = 'Hélène Marchand' LIMIT 1];
System.debug('OUT_contact=' + c.Id); System.debug('OUT_acc=' + c.AccountId);
""", 'Act 3.0 – Hélène Marchand (portal contact)')
S['helene'] = v['contact']; S['altea'] = v['acc']; save()
apex(f"""
BYTP_PA_Profiles.Input i = new BYTP_PA_Profiles.Input(); i.contactId = '{S['helene']}';
BYTP_PA_Profiles.Output o = BYTP_PA_Profiles.run(new List<BYTP_PA_Profiles.Input>{{ i }})[0];
System.debug('OUT_profiles=' + String.valueOf(o).left(700));
""", 'Act 3.1 – profiles, prices and seats in the portal')
subs = _j.dumps([{'firstName':'Paul','lastName':'Garnier','title':'Technicien logistique','msisdn':'06 39 98 10 00','rio':'02E000070LK0'},
                 {'firstName':'Inès','lastName':'Roussel','title':'Technicienne de maintenance'}]).replace("'", "\\'")
v, _ = apex(f"""
BYTP_PA_OrderLines.Input i = new BYTP_PA_OrderLines.Input(); i.contactId = '{S['helene']}'; i.profileName = 'Technicien';
i.subscribers = '{subs}'; i.confirmed = true;
BYTP_PA_OrderLines.Output o = BYTP_PA_OrderLines.run(new List<BYTP_PA_OrderLines.Input>{{ i }})[0];
System.debug('OUT_order=' + String.valueOf(o).left(800));
""", 'Act 3.2 – order 2 Technicien lines (Paul Garnier with RIO, Inès Roussel new number)')
print('\n   waiting for the lines to activate...')
t0 = time.time()
for k in range(20):
    time.sleep(15)
    v, _ = apex(f"""
List<Order> subs = [SELECT Status FROM Order WHERE AccountId = '{S['altea']}' AND RecordType.DeveloperName = 'SubOrder'];
Integer act = 0; for (Order s : subs) if (s.Status == 'Activated') act++;
List<Asset> a = [SELECT Name, SerialNumber, vlocity_cmt__ProvisioningStatus__c, vlocity_cmt__ServiceAccountId__r.Name FROM Asset WHERE AccountId = '{S['altea']}' AND vlocity_cmt__ParentItemId__c = null AND Product2.ProductCode LIKE 'BYTP_MOB%'];
System.debug('OUT_status=' + act + '/' + subs.size() + ' sub-orders activated, ' + a.size() + ' line asset(s)');
for (Asset x : a) System.debug('OUT_line_' + x.vlocity_cmt__ServiceAccountId__r.Name.replaceAll('[^A-Za-z]','_') + '=' + x.Name + ' | ' + x.SerialNumber + ' | ' + x.vlocity_cmt__ProvisioningStatus__c);
""", f'Act 3.3 – fulfilment check at {int(time.time()-t0)}s')
    if v.get('status','').startswith('2/2') and ' 2 line' in v.get('status',''): break
print(f'\n   lines active after about {int(time.time()-t0)} s')
