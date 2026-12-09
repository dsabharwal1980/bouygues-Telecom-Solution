from lib import *
import requests
from tests import add, clear, line, reprice, _walk, AR, qt
def term_info(root):
    lid=line(root)['Id']; rec=requests.get(f'{AR}/carts/{qt}/items',headers=H,params={'id':lid}).json()['records'][0]
    found={}
    def walk(r):
        pc=r.get('ProductCode'); pc=pc.get('value') if isinstance(pc,dict) else (pc or '')
        if pc.startswith('BYTP_MOB_PLAN') and r.get('attributeCategories'):
            for c in r['attributeCategories']['records']:
                for p in c['productAttributes']['records']:
                    if p['code']=='VEPC_ATTR_CONTRACT_TERM': found['sel']=p.get('userValues'); found['vals']=[v.get('value') for v in p.get('values',[]) if not v.get('disabled')]; found['all']=[(v.get('value'),v.get('disabled')) for v in p.get('values',[])]
        for k in ('lineItems','childProducts','productGroups'):
            for ch in (r.get(k) or {}).get('records',[]): walk(ch)
    walk(rec); return found
if __name__=='__main__':
    clear(); add('BYTP_MOB_BNDL_ILLIMITE'); reprice()
    print('initial', term_info('BYTP_MOB_BNDL_ILLIMITE'))
    import tests
    r=tests.set_attr('BYTP_MOB_PLAN_ILLIMITE','VEPC_ATTR_CONTRACT_TERM','1 Year',root='BYTP_MOB_BNDL_ILLIMITE'); print('set 1 Year ->', str(r.get('messages'))[:200])
    reprice(); print('after', term_info('BYTP_MOB_BNDL_ILLIMITE'), 'price', line('BYTP_MOB_BNDL_ILLIMITE')[N+'RecurringTotal__c'])
    clear()
