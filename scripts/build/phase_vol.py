from lib import *
import hashlib
DT='2026-01-01T00:00:00.000+0000'
NAMES={'5GO':'Forfait Pro 5G 5 Go','50GO':'Forfait Pro 5G 50 Go','100GO':'Forfait Pro 5G 100 Go','ILLIMITE':'Forfait Pro 5G Illimité','MONDE':'Forfait Pro 5G Monde Idéal'}
TIERS=[('3-20',5),('21-50',10),('51-100',15),('101-9999',20)]
# 1. matrix
m=get_or_create(N+'CalculationMatrix__c',"Name='BYTPQuantityBasedDiscounts'",{'Name':'BYTPQuantityBasedDiscounts',N+'GlobalKey__c':'BYTPQuantityBasedDiscounts',N+'Description__c':'Remise multi-lignes Bouygues Telecom Pro (à partir de 3 lignes)'},'VOL:MATRIX')
mv=get_or_create(N+'CalculationMatrixVersion__c',f"{N}CalculationMatrixId__c='{m}'",{'Name':'BYTPQuantityBasedDiscounts V1',N+'CalculationMatrixId__c':m,N+'VersionNumber__c':1,N+'Priority__c':1,N+'IsEnabled__c':True,N+'StartDateTime__c':DT,N+'GlobalKey__c':gk()},'VOL:MATRIXVER')
src_hdr=q(f"SELECT {N}InputData__c FROM {N}CalculationMatrixRow__c WHERE {N}CalculationMatrixVersionId__r.Name='B2BQuantityBasedDiscounts v2' AND Name='Header'")
if not q(f"SELECT Id FROM {N}CalculationMatrixRow__c WHERE {N}CalculationMatrixVersionId__c='{mv}' AND Name='Header'"):
    for h in src_hdr:
        create(N+'CalculationMatrixRow__c',{'Name':'Header',N+'CalculationMatrixVersionId__c':mv,N+'InputData__c':h[N+'InputData__c'],N+'GlobalKey__c':gk()},'VOL:HDR')
for k,name in NAMES.items():
    for rng,pct in TIERS:
        inp={'Quantity':rng,'Source Product Code':f'BYTP_MOB_PLAN_{k}','Source Product Name':name}
        s=json.dumps(inp,ensure_ascii=False,separators=(',',':'))
        key=f'VOLROW:{s}'
        if key in REG: continue
        REG[key]=create(N+'CalculationMatrixRow__c',{'Name':hashlib.md5(s.encode()).hexdigest(),N+'CalculationMatrixVersionId__c':mv,N+'InputData__c':s,
            N+'OutputData__c':json.dumps({'MRC Discount (%)':-pct}),N+'StartDateTime__c':DT,N+'GlobalKey__c':gk()},key); save()
# remove our rows from the shared B2B matrix
for k in [k for k in REG if k.startswith('CMR:B2BQuantityBasedDiscounts v2:')]:
    delete(N+'CalculationMatrixRow__c',REG[k]); open('created_ids.csv','a').write(f"deleted,{N}CalculationMatrixRow__c,{REG[k]},{k}\n"); del REG[k]
save()
# 2. procedure (clone of B2BQuantityBasedDiscountsProcedure v4, MRC only)
p=get_or_create(N+'CalculationProcedure__c',"Name='BYTPQuantityBasedDiscountsProcedure'",{'Name':'BYTPQuantityBasedDiscountsProcedure',N+'GlobalKey__c':'BYTPQuantityBasedDiscountsProcedure',N+'Description__c':'Remise multi-lignes Bouygues Telecom Pro'},'VOL:PROC')
pv_=get_or_create(N+'CalculationProcedureVersion__c',f"{N}CalculationProcedureId__c='{p}'",{'Name':'BYTPQuantityBasedDiscountsProcedure V1',N+'CalculationProcedureId__c':p,N+'VersionNumber__c':1,N+'Priority__c':1,N+'IsEnabled__c':True,N+'StartDateTime__c':DT,N+'Constants__c':'[]',N+'GlobalKey__c':'BYTPQuantityBasedDiscountsProcedure V1'},'VOL:PROCVER')
srcv=q1(f"SELECT Id FROM {N}CalculationProcedureVersion__c WHERE Name='B2BQuantityBasedDiscountsProcedure v4'")['Id']
cf=[f['name'] for f in describe(N+'CalculationProcedureStep__c')['fields'] if f['createable']]
steps=q(f"SELECT {', '.join(cf)} FROM {N}CalculationProcedureStep__c WHERE {N}CalculationProcedureVersionId__c='{srcv}' ORDER BY {N}Sequence__c")
if not q(f"SELECT Id FROM {N}CalculationProcedureStep__c WHERE {N}CalculationProcedureVersionId__c='{pv_}'"):
    for s in steps:
        if 'OT_STD_PRC_ADJ_PCT' in (s.get(N+'OutputJSON__c') or ''): continue
        r={k:v for k,v in s.items() if v is not None}
        r[N+'CalculationProcedureVersionId__c']=pv_; r[N+'GlobalKey__c']=gk()
        for f in [N+'OutputMappingJSON__c',N+'CalculationFormulaLong__c',N+'CalculationFormulaTags__c']:
            if r.get(f): r[f]=r[f].replace('B2BQuantityBasedDiscounts__','BYTPQuantityBasedDiscounts__').replace('( B2BQuantityBasedDiscounts )','( BYTPQuantityBasedDiscounts )')
        if r.get(N+'CalculationMatrixId__c'): r[N+'CalculationMatrixId__c']=m
        create(N+'CalculationProcedureStep__c',r,'VOL:STEP')
# 3. pricing plan step
plan=q1(f"SELECT Id FROM {N}PricingPlan__c WHERE {N}Code__c='DEFAULT_PRICING_PLAN'")['Id']
REG['VOL:PLANSTEP']=get_or_create(N+'PricingPlanStep__c',f"Name='BYTP Volume Discount' AND {N}PricingPlanId__c='{plan}'",{'Name':'BYTP Volume Discount',N+'PricingPlanId__c':plan,N+'Sequence__c':2,N+'IsActive__c':True,
    N+'ImplementationName__c':'CustomPricingPlanStepImpl',N+'MethodName__c':'GetMatrixPrice',N+'GlobalKey__c':gk(),
    N+'Description__c':'Remise multi-lignes Bouygues Telecom Pro (BYTP uniquement)',
    N+'Parameters__c':json.dumps({'ProcedureName':'BYTPQuantityBasedDiscountsProcedure','MatrixName':'BYTPQuantityBasedDiscounts'})},'VOL:PLANSTEP')
save(); print('volume discount objects ready', m, mv, p, pv_, REG['VOL:PLANSTEP'])
