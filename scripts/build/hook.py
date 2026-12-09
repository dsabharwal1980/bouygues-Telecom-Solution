from lib import *
import re
r=q("SELECT Name, Body FROM ApexClass WHERE Name IN ('ESM_MRO_CpqAppHandlerHook','EsmEligibility','CatalogSearch')", tooling=True)
for x in r:
    b=x['Body']; print('=====',x['Name'],len(b))
    seen=0
    for m in re.finditer(r'(?i)(getCartsProducts|postCartsItems|PricebookEntry|not found|filter|exclud|ProductCode)',b):
        s=b[max(0,m.start()-100):m.end()+120].replace('\n',' ')
        print('  ..',s[:230]); seen+=1
        if seen>12: break
