from lib import *
import hashlib
# reset Contract Term label so the matrix 'Characteristic Name' matches
for k, v in list(REG.items()):
    if k.startswith('AA:') and k.endswith(':VEPC_ATTR_CONTRACT_TERM'):
        update(N + 'AttributeAssignment__c', v, {'Name': 'Contract Term', N + 'AttributeDisplayNameOverride__c': 'Contract Term'})
vers = {r['Name']: r['Id'] for r in q(f"SELECT Id, Name FROM {N}CalculationMatrixVersion__c WHERE Name IN ('AttributePricingMatrix v9','AttributePricingMatrix v4','B2BQuantityBasedDiscounts v2')")}
PLANS = {'5GO': ('Forfait Pro 5G 5 Go', 12, 14, 13), '50GO': ('Forfait Pro 5G 50 Go', 22, 30, 27), '100GO': ('Forfait Pro 5G 100 Go', 25, 37, 33),
         'ILLIMITE': ('Forfait Pro 5G Illimité', 42, 54, 50), 'MONDE': ('Forfait Pro 5G Monde Idéal', 69, 81, 77)}
SE = {'5GO': ('Forfait Pro sans engagement 5 Go', 5.99), '120GO': ('Forfait Pro sans engagement 120 Go', 9.99), '200GO': ('Forfait Pro sans engagement 200 Go', 9.99)}

def row(ver, inp, out):
    s = json.dumps(inp, ensure_ascii=False, separators=(',', ':'))
    key = f'CMR:{ver}:{s}'
    if key in REG: return
    REG[key] = create(N + 'CalculationMatrixRow__c', {'Name': hashlib.md5(s.encode()).hexdigest(), N + 'CalculationMatrixVersionId__c': vers[ver],
        N + 'InputData__c': s, N + 'OutputData__c': json.dumps(out, separators=(',', ':')), N + 'StartDateTime__c': NOW, N + 'GlobalKey__c': gk()}, key)
    save()

for ver in ['AttributePricingMatrix v9', 'AttributePricingMatrix v4']:
    for k, (name, p1, p2, p3) in PLANS.items():
        for term, p in [('1 Year', p1), ('2 Years', p2), ('3 Years', p3)]:
            row(ver, {'Characteristic Name': 'Contract Term', 'Characteristic Value': term, 'Source Product Code': f'BYTP_MOB_PLAN_{k}', 'Source Product Name': name}, {'MRC': f'{p:g}', 'NRC': '0'})
    for k, (name, p) in SE.items():
        row(ver, {'Characteristic Name': 'Contract Term', 'Characteristic Value': 'Month-to-Month', 'Source Product Code': f'BYTP_MOB_SE_{k}', 'Source Product Name': name}, {'MRC': f'{p:g}', 'NRC': '0'})
for k, (name, *_ ) in PLANS.items():
    for rng, pct in [('3-20', 5), ('21-50', 10), ('51-100', 15), ('101-9999', 20)]:
        row('B2BQuantityBasedDiscounts v2', {'Quantity': rng, 'Source Product Code': f'BYTP_MOB_PLAN_{k}', 'Source Product Name': name}, {'MRC Discount (%)': pct})
print('B5 done')
