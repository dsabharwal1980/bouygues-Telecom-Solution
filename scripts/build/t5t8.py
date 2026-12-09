from lib import *
import requests
qt = __import__('os').environ.get('QT') or REG['TEST:QUOTE']; AR=BASE.replace('/services/data/v60.0','/services/apexrest/vlocity_cmt/v2/cpq')
def line(code): return q1(f"SELECT Id, Quantity, {N}RecurringTotal__c, {N}EffectiveRecurringTotal__c, {N}OneTimeTotal__c, {N}EffectiveOneTimeTotal__c FROM QuoteLineItem WHERE QuoteId='{qt}' AND Product2.ProductCode='{code}' ORDER BY CreatedDate DESC LIMIT 1")
def clear():
    for r in q(f"SELECT Id FROM QuoteLineItem WHERE QuoteId='{qt}' AND {N}ParentItemId__c = null"): requests.delete(f'{AR}/carts/{qt}/items',headers=H,params={'id':r['Id']})
    for r in q(f"SELECT Id FROM {N}QuoteAppliedPromotion__c WHERE {N}QuoteId__c='{qt}'"): delete(N+'QuoteAppliedPromotion__c', r['Id'])
clear()
requests.post(f'{AR}/carts/{qt}/items',headers=H,json={'items':[{'itemId':REG['PBE:BYTP_MOB_PLAN_100GO']}],'price':True,'validate':True})
lid=line('BYTP_MOB_PLAN_100GO')['Id']
rec=requests.get(f'{AR}/carts/{qt}/items',headers=H,params={'id':lid}).json()['records'][0]
rec['Quantity']={'value':3} if isinstance(rec.get('Quantity'),dict) else 3
r=requests.put(f'{AR}/carts/{qt}/items',headers=H,json={'items':{'records':[rec]},'price':True,'validate':True}); print('qty update', str(r.json().get('messages'))[:150])
requests.get(f'{AR}/carts/{qt}/price',headers=H,params={'price':'true'})
print('T5', line('BYTP_MOB_PLAN_100GO'))
clear()
requests.post(f'{AR}/carts/{qt}/items',headers=H,json={'items':[{'itemId':REG['PBE:BYTP_FIX_BOXPRO_FIBRE']}],'price':True,'validate':True})
r=requests.post(f'{AR}/carts/{qt}/promotions',headers=H,json={'items':[{'itemId':REG['PROMO:BYTP_PROMO_BOXPRO_FAS']}],'promotionId':REG['PROMO:BYTP_PROMO_BOXPRO_FAS'],'price':True}); print('apply', r.status_code)
requests.get(f'{AR}/carts/{qt}/price',headers=H,params={'price':'true'})
print('T8b', line('BYTP_FIX_BOXPRO_FIBRE'))
