from j import *
import time, json as _j
apex(f"""
Asset a = [SELECT Id FROM Asset WHERE AccountId = '{S['altea']}' AND vlocity_cmt__ParentItemId__c = null AND vlocity_cmt__ServiceAccountId__r.Name = 'Inès Roussel' LIMIT 1];
Integer h = Math.abs(String.valueOf(a.Id).hashCode()); String d = String.valueOf(Math.mod(h, 1000000)).leftPad(6, '0');
a.SerialNumber = '07 81 ' + d.substring(0,2) + ' ' + d.substring(2,4) + ' ' + d.substring(4,6); update a; System.debug('OUT_ines=' + a.SerialNumber);
""", 'Act 3 – backfill a new number for Inès Roussel')
subs = _j.dumps([{'firstName':'Théo','lastName':'Charpentier','title':'Technicien entrepôt'}]).replace("'", "\\'")
apex(f"""
BYTP_PA_OrderLines.Input i = new BYTP_PA_OrderLines.Input(); i.contactId = '{S['helene']}'; i.profileName = 'Technicien'; i.subscribers = '{subs}'; i.confirmed = true;
BYTP_PA_OrderLines.Output o = BYTP_PA_OrderLines.run(new List<BYTP_PA_OrderLines.Input>{{ i }})[0];
System.debug('OUT_order=' + o.card.caption);
""", 'Act 4a.2b – order Théo Charpentier on the new seats')
t0 = time.time()
for k in range(30):
    time.sleep(15)
    v, _ = apex(f"""
List<Asset> a = [SELECT SerialNumber, vlocity_cmt__ProvisioningStatus__c FROM Asset WHERE AccountId = '{S['altea']}' AND vlocity_cmt__ParentItemId__c = null AND vlocity_cmt__ServiceAccountId__r.Name = 'Théo Charpentier'];
System.debug('OUT_theo=' + (a.isEmpty() ? 'not yet' : a[0].vlocity_cmt__ProvisioningStatus__c + ' | ' + a[0].SerialNumber));
""", f'   activation check at {int(time.time()-t0)}s')
    if v.get('theo','').startswith('Active'): break
print(f'\n=> Théo Charpentier line activated after about {int(time.time()-t0)} s')
