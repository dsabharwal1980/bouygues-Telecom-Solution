from j import *
import time
apex(f"""
for (BYTP_Upgrade.Option op : BYTP_Upgrade.options('{S['altea']}', 'Technicien')) System.debug('OUT_option_' + op.packageName.replaceAll('[^A-Za-z]','_') + '=' + op.productName + ' | ' + op.indicativePrice);
""", 'Act 4b.3a – Change package dialog: packages offered at the contract rate')
v, _ = apex(f"""
BYTP_PA_Upgrade.Input i = new BYTP_PA_Upgrade.Input(); i.contactId = '{S['helene']}'; i.profileName = 'Technicien'; i.packageName = 'Commercial'; i.scope = 'NEW_LINES'; i.requestedBy = 'Hélène Marchand';
BYTP_PA_Upgrade.Output o = BYTP_PA_Upgrade.run(new List<BYTP_PA_Upgrade.Input>{{ i }})[0];
System.debug('OUT_request=' + String.valueOf(o).left(600));
""", 'Act 4b.3b – request "Package Commercial", keep the existing lines')
time.sleep(30)
v, _ = apex(f"""
List<Quote> qs = [SELECT Id, Name, Status, (SELECT Product2.Name, Quantity FROM QuoteLineItems WHERE vlocity_cmt__ParentItemId__c = null) FROM Quote WHERE AccountId = '{S['altea']}' AND Name LIKE '%Technicien → Commercial%'];
System.debug('OUT_quotes=' + qs.size());
for (Quote q : qs) {{ System.debug('OUT_quoteId=' + q.Id); System.debug('OUT_quote=' + q.Name + ' | ' + q.Status); for (QuoteLineItem l : q.QuoteLineItems) System.debug('OUT_line=' + l.Product2.Name + ' x ' + l.Quantity); }}
""", 'Act 4b.3c – the back office built one amendment quote')
if v.get('quoteId'): S['amd2'] = v['quoteId']; save()
apex(f"""
BYTP_ApplyAmendment.Input i = new BYTP_ApplyAmendment.Input(); i.quoteId = '{S['amd2']}';
System.debug('OUT_result=' + BYTP_ApplyAmendment.run(new List<BYTP_ApplyAmendment.Input>{{ i }})[0].result.left(500));
for (vlocity_cmt__ContractLineItem__c l : [SELECT vlocity_cmt__Product2Id__r.Name, vlocity_cmt__Quantity__c, vlocity_cmt__LineStatus__c, vlocity_cmt__EffectiveEndDate__c FROM vlocity_cmt__ContractLineItem__c WHERE vlocity_cmt__ContractId__c = '{S['contract']}' AND vlocity_cmt__Product2Id__r.ProductCode IN ('BYTP_MOB_BNDL_50GO','BYTP_MOB_BNDL_100GO')])
  System.debug('OUT_contractLine=' + l.vlocity_cmt__Product2Id__r.Name + ' | ' + l.vlocity_cmt__Quantity__c + ' | ' + l.vlocity_cmt__LineStatus__c + ' | ends ' + l.vlocity_cmt__EffectiveEndDate__c);
System.debug('OUT_changeRequests=' + [SELECT COUNT() FROM Case WHERE AccountId = '{S['altea']}' AND Subject LIKE '%Change package%']);
""", 'Act 4b.4 – Thomas applies the signed amendment (keep)')
time.sleep(90)
apex(f"""
for (vlocity_cmt__SalesConfigTemplate__c t : [SELECT Name, vlocity_cmt__Status__c, LastModifiedDate FROM vlocity_cmt__SalesConfigTemplate__c WHERE Name LIKE 'Groupe Altea – Profil Technicien%' ORDER BY CreatedDate])
  System.debug('OUT_template_' + t.vlocity_cmt__Status__c + '=' + t.Name + ' ' + t.LastModifiedDate);
""", 'Act 4b.5 – Technicien order template rebuilt, old one Obsolete')
