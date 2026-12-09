from lib import *
import sys
qt = __import__('os').environ.get('QT') or REG['TEST:QUOTE']
def lines(label=''):
    rs=q(f"SELECT Id, Product2.ProductCode, Product2.Name, Quantity, {N}RecurringCharge__c, {N}RecurringTotal__c, {N}OneTimeCharge__c, {N}OneTimeTotal__c, {N}LineNumber__c, {N}QuoteMemberId__r.Name, {N}ProvisioningStatus__c FROM QuoteLineItem WHERE QuoteId='{qt}' ORDER BY {N}LineNumber__c")
    print('---',label)
    for x in rs:
        print(f"  {x[N+'LineNumber__c']:<14} {x['Product2']['Name'][:40]:<40} qty {x['Quantity']:<4} MRC {x[N+'RecurringCharge__c']} / tot {x[N+'RecurringTotal__c']} | OTC {x[N+'OneTimeCharge__c']} / tot {x[N+'OneTimeTotal__c']} | site {(x.get(N+'QuoteMemberId__r') or {}).get('Name')}")
    return rs
if __name__=='__main__': lines(' '.join(sys.argv[1:]))
