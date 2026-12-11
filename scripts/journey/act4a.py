from j import *
apex(f"""
Asset a = [SELECT Id FROM Asset WHERE AccountId = '{S['altea']}' AND vlocity_cmt__ParentItemId__c = null AND vlocity_cmt__ServiceAccountId__r.Name = 'Inès Roussel' LIMIT 1];
a.SerialNumber = BYTP_Portal.newNumber(a.Id); update a; System.debug('OUT_ines=' + a.SerialNumber);
""", 'Act 3 – backfill a new number for Inès Roussel')
apex(f"""
BYTP_PA_Profiles.Input p = new BYTP_PA_Profiles.Input(); p.contactId = '{S['helene']}'; p.request = 'We need 40 more Technicien lines.';
BYTP_PA_Profiles.Output po = BYTP_PA_Profiles.run(new List<BYTP_PA_Profiles.Input>{{ p }})[0];
System.debug('OUT_capacityAnswer=' + po.capacityAnswer);
BYTP_PA_Capacity.Input i = new BYTP_PA_Capacity.Input(); i.contactId = '{S['helene']}'; i.profileName = 'Technicien'; i.requested = 40;
BYTP_PA_Capacity.Output o = BYTP_PA_Capacity.run(new List<BYTP_PA_Capacity.Input>{{ i }})[0];
System.debug('OUT_capacity=' + String.valueOf(o).left(500));
""", 'Act 4a.1 – "We need 40 more Technicien lines" (capacity answer)')
v, _ = apex(f"""
BYTP_PA_Amendment.Input i = new BYTP_PA_Amendment.Input(); i.contactId = '{S['helene']}'; i.profileName = 'Technicien'; i.extraLines = 12; i.requestedBy = 'Hélène Marchand';
BYTP_PA_Amendment.Output o = BYTP_PA_Amendment.run(new List<BYTP_PA_Amendment.Input>{{ i }})[0];
System.debug('OUT_amendment=' + String.valueOf(o).left(500));
Quote q = [SELECT Id, Name, Status FROM Quote WHERE AccountId = '{S['altea']}' AND Name LIKE '%Avenant%' ORDER BY CreatedDate DESC LIMIT 1];
System.debug('OUT_quoteId=' + q.Id); System.debug('OUT_quote=' + q.Name + ' | ' + q.Status);
""", 'Act 4a.1b – "Yes, request it": amendment for the 12 extra lines')
if v.get('quoteId'): S['amd1'] = v['quoteId']; save()
apex(f"""
BYTP_ApplyAmendment.Input i = new BYTP_ApplyAmendment.Input(); i.quoteId = '{S['amd1']}';
System.debug('OUT_result=' + BYTP_ApplyAmendment.run(new List<BYTP_ApplyAmendment.Input>{{ i }})[0].result);
for (BYTP_Portal.Profile p : BYTP_Portal.profiles('{S['altea']}')) if (p.name == 'Technicien') System.debug('OUT_technicienSeats=' + p.contracted + ' contracted, ' + p.left + ' left');
""", 'Act 4a.2 – Thomas applies the signed amendment')
