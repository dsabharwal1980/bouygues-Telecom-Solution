from lib import *
import requests
qt = __import__('os').environ.get('QT') or REG['TEST:QUOTE']; AR=BASE.replace('/services/data/v60.0','/services/apexrest/vlocity_cmt/v2/cpq')
def line(code): return q1(f"SELECT Id, Quantity, {N}RecurringCharge__c, {N}RecurringTotal__c, {N}EffectiveRecurringTotal__c, {N}OneTimeTotal__c, {N}PricingLogData__c FROM QuoteLineItem WHERE QuoteId='{qt}' AND Product2.ProductCode='{code}' ORDER BY CreatedDate DESC LIMIT 1")
def clear():
    for r in q(f"SELECT Id FROM QuoteLineItem WHERE QuoteId='{qt}' AND {N}ParentItemId__c = null"): requests.delete(f'{AR}/carts/{qt}/items',headers=H,params={'id':r['Id']})
def add_qty(pbe_, code, n):
    requests.post(f'{AR}/carts/{qt}/items',headers=H,json={'items':[{'itemId':pbe_}],'price':True,'validate':True})
    lid=line(code)['Id']; rec=requests.get(f'{AR}/carts/{qt}/items',headers=H,params={'id':lid}).json()['records'][0]
    rec['Quantity']={'value':n} if isinstance(rec.get('Quantity'),dict) else n
    requests.put(f'{AR}/carts/{qt}/items',headers=H,json={'items':{'records':[rec]},'price':True,'validate':True})
    requests.get(f'{AR}/carts/{qt}/price',headers=H,params={'price':'true'})
    l=line(code); return l
if __name__=='__main__':
    clear()
    for n,exp in [(1,25.0),(3,71.25),(25,562.5)]:
        l=add_qty(REG['PBE:BYTP_MOB_PLAN_100GO'],'BYTP_MOB_PLAN_100GO',n)
        print(f"100 Go x{n}: charge {l[N+'RecurringCharge__c']} total {l[N+'RecurringTotal__c']} effective {l[N+'EffectiveRecurringTotal__c']} SIM OTC {l[N+'OneTimeTotal__c']} | expected {exp}")
        clear()
    pro=q1("SELECT Id FROM PricebookEntry WHERE Product2.ProductCode='VPL_OFFERING_POSTPAID_PLAN_L' AND Pricebook2Id='01sWs000003n5fFIAQ'")['Id']
    l=add_qty(pro,'VPL_OFFERING_POSTPAID_PLAN_L',3); print('CONTROL existing PRO plan x3: charge', l[N+'RecurringCharge__c'], 'total', l[N+'RecurringTotal__c'], '(was 30 / 159 before)')
    clear()
