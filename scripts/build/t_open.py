"""Tests for the open points: BYTP-001 (once per site), BYTP-002 (bundle 24/36 m), BYTP-003 (max 9 no-commitment), 2027 Illimité version."""
from lib import *
import requests, tests
from t_site import add as add_site, apex_result, unlink, PARIS, LYON
from t_vol import add_qty
qt = __import__('os').environ.get('QT') or REG['TEST:QUOTE']
RES = []
def chk(n, ok, d): RES.append((n, 'PASS' if ok else 'FAIL', str(d))); print('PASS' if ok else 'FAIL', '|', n, '|', d)
def codes(): return [(m.get('code'), m.get('message')) for m in apex_result('validate')]
tests.clear()
# BYTP-001
add_site('BYTP_FIX_VPN_MPLS', PARIS); add_site('BYTP_FIX_ACCESS', PARIS); unlink(); apex_result('autoLink')
c = codes(); chk('OP2a One VPN MPLS on Paris -> no duplicate error', not any(x[0] == 'BYTP-001' for x in c), c)
add_site('BYTP_FIX_VPN_MPLS', PARIS)
c = codes(); chk('OP2b Second VPN MPLS on Paris -> BYTP-001 blocks', any(x[0] == 'BYTP-001' for x in c), c)
tests.clear()
add_site('BYTP_FIX_VPN_MPLS', PARIS); add_site('BYTP_FIX_ACCESS', PARIS); add_site('BYTP_FIX_VPN_MPLS', LYON); add_site('BYTP_FIX_ACCESS', LYON); unlink(); apex_result('autoLink')
c = codes(); chk('OP2c One VPN MPLS on Paris + one on Lyon -> allowed', not any(x[0] in ('BYTP-001', 'MRO-003', 'MRO-001') for x in c), c)
tests.clear()
# BYTP-002
tests.add('BYTP_MOB_BNDL_ILLIMITE'); tests.reprice()
c = codes(); chk('OP5a Bundle on 24 months -> allowed', not any(x[0] == 'BYTP-002' for x in c), c)
tests.set_attr('BYTP_MOB_PLAN_ILLIMITE', 'VEPC_ATTR_CONTRACT_TERM', '1 Year', root='BYTP_MOB_BNDL_ILLIMITE')
c = codes(); chk('OP5b Bundle switched to 12 months -> BYTP-002 blocks', any(x[0] == 'BYTP-002' for x in c), c)
tests.clear()
# BYTP-003
add_qty(REG['PBE:BYTP_MOB_SE_5GO'], 'BYTP_MOB_SE_5GO', 9)
c = codes(); chk('OP6a 9 no-commitment lines -> allowed', not any(x[0] == 'BYTP-003' for x in c), c)
tests.clear(); add_qty(REG['PBE:BYTP_MOB_SE_5GO'], 'BYTP_MOB_SE_5GO', 10)
c = codes(); chk('OP6b 10 no-commitment lines -> BYTP-003 blocks', any(x[0] == 'BYTP-003' for x in c), c)
tests.clear()
# 2027 version
v = q(f"SELECT Name, {N}IsEnabled__c, {N}Priority__c, {N}StartDateTime__c, {N}CurrentStatus__c FROM {N}CalculationMatrixVersion__c WHERE {N}CalculationMatrixId__r.Name='BYTPVolumePricingMatrix' ORDER BY {N}Priority__c")
chk('OP3 Illimité 54/50 version scheduled for 01/01/2027', len(v) == 2 and v[1][N + 'IsEnabled__c'] and v[1][N + 'StartDateTime__c'].startswith('2027-01-01'), [(x['Name'], x[N + 'CurrentStatus__c'], x[N + 'StartDateTime__c'][:10]) for x in v])
json.dump(RES, open('test_results_open.json', 'w'), ensure_ascii=False, indent=1)
print(sum(r[1] == 'PASS' for r in RES), '/', len(RES))
