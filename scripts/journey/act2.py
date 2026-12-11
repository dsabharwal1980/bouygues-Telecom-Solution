from j import *
import time
Q = S['quote']
v, e = apex(f"""
BYTP_CreateFrameContract.Input i = new BYTP_CreateFrameContract.Input(); i.quoteId = '{Q}'; i.activateContract = true;
BYTP_CreateFrameContract.Output o = BYTP_CreateFrameContract.create(new List<BYTP_CreateFrameContract.Input>{{ i }})[0];
System.debug('OUT_contractId=' + o.contractId); System.debug('OUT_result=' + o.result.left(600));
Contract c = [SELECT ContractNumber, Status, StartDate, EndDate FROM Contract WHERE Id = :o.contractId];
System.debug('OUT_contract=' + c.ContractNumber + ' | ' + c.Status + ' | ' + c.StartDate + ' -> ' + c.EndDate);
for (vlocity_cmt__ContractLineItem__c l : [SELECT vlocity_cmt__Product2Id__r.Name, vlocity_cmt__Quantity__c, vlocity_cmt__RecurringCharge__c FROM vlocity_cmt__ContractLineItem__c WHERE vlocity_cmt__ContractId__c = :o.contractId AND vlocity_cmt__Product2Id__r.ProductCode LIKE 'BYTP_MOB_BNDL%' ])
  System.debug('OUT_line_' + l.vlocity_cmt__Product2Id__r.Name.replaceAll('[^A-Za-z0-9]','_') + '=' + l.vlocity_cmt__Quantity__c + ' x ' + l.vlocity_cmt__RecurringCharge__c);
""", 'Act 2.1 – framework contract created and activated')
if v.get('contractId'): S['contract'] = v['contractId']; save()
print('\n   waiting for the customer order templates (built in the background)...')
for k in range(12):
    time.sleep(20)
    v2, _ = apex("""
List<vlocity_cmt__SalesConfigTemplate__c> t = [SELECT Name, vlocity_cmt__Status__c FROM vlocity_cmt__SalesConfigTemplate__c WHERE Name LIKE 'Groupe Altea%' AND vlocity_cmt__Status__c != 'Obsolete'];
System.debug('OUT_templates=' + t.size()); for (vlocity_cmt__SalesConfigTemplate__c x : t) System.debug('OUT_t_' + x.Name.replaceAll('[^A-Za-z0-9]','_') + '=' + x.vlocity_cmt__Status__c);
""", f'Act 2.3 – customer order templates (check {k+1})')
    if v2.get('templates') and int(v2['templates']) >= 4: break
