from lib import *
import requests, sys
qt = __import__('os').environ.get('QT') or REG['TEST:QUOTE']; AR=BASE.replace('/services/data/v60.0','/services/apexrest/vlocity_cmt/v2/cpq')
def set_attr(line_id, code, value):
    j=requests.get(f'{AR}/carts/{qt}/items',headers=H,params={'id':line_id}).json()
    rec=j['records'][0]
    for c in rec['attributeCategories']['records']:
        for p in c['productAttributes']['records']:
            if p['code']==code: p['userValues']=value
    r=requests.put(f'{AR}/carts/{qt}/items',headers=H,json={'items':{'records':[rec]},'price':True,'validate':True})
    return r
if __name__=='__main__':
    code, attr, val = sys.argv[1], sys.argv[2], sys.argv[3]
    lid=q1(f"SELECT Id FROM QuoteLineItem WHERE QuoteId='{qt}' AND Product2.ProductCode='{code}' ORDER BY CreatedDate DESC LIMIT 1")['Id']
    r=set_attr(lid, attr, val); print(r.status_code, str(r.json().get('messages'))[:300])
