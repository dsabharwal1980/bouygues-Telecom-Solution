from lib import *
import hashlib, csv
DT='2026-01-01T00:00:00.000+0000'
NAMES={'5GO':'Forfait Pro 5G 5 Go','50GO':'Forfait Pro 5G 50 Go','100GO':'Forfait Pro 5G 100 Go','ILLIMITE':'Forfait Pro 5G Illimité','MONDE':'Forfait Pro 5G Monde Idéal'}
TIERS=[('1-2',0),('3-20',5),('21-50',10),('51-100',15),('101-9999',20)]
# live commitment prices from the matrix version the engine uses (v4)
base={}
for r in q(f"SELECT {N}InputData__c, {N}OutputData__c FROM {N}CalculationMatrixRow__c WHERE {N}CalculationMatrixVersionId__r.Name='AttributePricingMatrix v4' AND Name!='Header'"):
    i=json.loads(r[N+'InputData__c'])
    if str(i.get('Source Product Code','')).startswith('BYTP_MOB_PLAN_') and i.get('Characteristic Name')=='Contract Term':
        base[(i['Source Product Code'],i['Characteristic Value'])]=float(json.loads(r[N+'OutputData__c'])['MRC'])
print('base prices', len(base))
# 1 matrix
m=get_or_create(N+'CalculationMatrix__c',"Name='BYTPVolumePricingMatrix'",{'Name':'BYTPVolumePricingMatrix',N+'GlobalKey__c':'BYTPVolumePricingMatrix',N+'Description__c':'Bouygues Telecom Pro – prix mensuel par forfait, durée et nombre de lignes (remise multi-lignes dès 3 lignes)'},'VOL2:MATRIX')
mv=get_or_create(N+'CalculationMatrixVersion__c',f"{N}CalculationMatrixId__c='{m}'",{'Name':'BYTPVolumePricingMatrix V1',N+'CalculationMatrixId__c':m,N+'VersionNumber__c':1,N+'Priority__c':1,N+'StartDateTime__c':DT,N+'GlobalKey__c':gk()},'VOL2:MATRIXVER')
if not q(f"SELECT Id FROM {N}CalculationMatrixRow__c WHERE {N}CalculationMatrixVersionId__c='{mv}' AND Name='Header'"):
    for h in q(f"SELECT {N}InputData__c FROM {N}CalculationMatrixRow__c WHERE {N}CalculationMatrixVersionId__r.Name='RangeAttributePricingMatrix v1' AND Name='Header'"):
        create(N+'CalculationMatrixRow__c',{'Name':'Header',N+'CalculationMatrixVersionId__c':mv,N+'InputData__c':h[N+'InputData__c'],N+'GlobalKey__c':gk()},'VOL2:HDR')
n=0
for k,name in NAMES.items():
    code=f'BYTP_MOB_PLAN_{k}'
    for term in ['1 Year','2 Years','3 Years']:
        for rng,pct in TIERS:
            inp={'Characteristic Name':'Contract Term','Characteristic Value':term,'Quantity':rng,'Source Product Code':code,'Source Product Name':name}
            s=json.dumps(inp,ensure_ascii=False,separators=(',',':'))
            key=f'VOL2ROW:{s}'
            if key in REG: continue
            mrc=round(base[(code,term)]*(1-pct/100),2)
            REG[key]=create(N+'CalculationMatrixRow__c',{'Name':hashlib.md5(s.encode()).hexdigest(),N+'CalculationMatrixVersionId__c':mv,N+'InputData__c':s,
                N+'OutputData__c':json.dumps({'MRC':f'{mrc:g}','NRC':'0'}),N+'StartDateTime__c':DT,N+'GlobalKey__c':gk()},key); n+=1; save()
print('rows created', n)
update(N+'CalculationMatrixVersion__c', mv, {N+'IsEnabled__c':True, N+'StartDateTime__c':DT})
# 2 procedure (clone of RangeAttributePricingProcedure, MRC only)
p=get_or_create(N+'CalculationProcedure__c',"Name='BYTPVolumePricingProcedure'",{'Name':'BYTPVolumePricingProcedure',N+'GlobalKey__c':'BYTPVolumePricingProcedure',N+'Description__c':'Bouygues Telecom Pro – prix multi-lignes'},'VOL2:PROC')
pv_=get_or_create(N+'CalculationProcedureVersion__c',f"{N}CalculationProcedureId__c='{p}'",{'Name':'BYTPVolumePricingProcedure V1',N+'CalculationProcedureId__c':p,N+'VersionNumber__c':1,N+'Priority__c':1,N+'StartDateTime__c':DT,N+'Constants__c':'[]',N+'GlobalKey__c':'BYTPVolumePricingProcedure V1'},'VOL2:PROCVER')
srcv=q1(f"SELECT Id FROM {N}CalculationProcedureVersion__c WHERE Name='RangeAttributePricingProcedure V1'")['Id']
cf=[f['name'] for f in describe(N+'CalculationProcedureStep__c')['fields'] if f['createable'] and f['name']!=N+'CalculationProcedureId__c']
if not q(f"SELECT Id FROM {N}CalculationProcedureStep__c WHERE {N}CalculationProcedureVersionId__c='{pv_}'"):
    for s in q(f"SELECT {', '.join(cf)} FROM {N}CalculationProcedureStep__c WHERE {N}CalculationProcedureVersionId__c='{srcv}' ORDER BY {N}Sequence__c"):
        if 'OT_STD_PRC' in (s.get(N+'OutputJSON__c') or ''): continue
        r={k2:v for k2,v in s.items() if v is not None}
        r[N+'CalculationProcedureVersionId__c']=pv_; r[N+'GlobalKey__c']=gk()
        for f in [N+'OutputMappingJSON__c',N+'CalculationFormulaLong__c',N+'CalculationFormulaTags__c']:
            if r.get(f): r[f]=r[f].replace('RangeAttributePricingMatrix','BYTPVolumePricingMatrix')
        if r.get(N+'CalculationMatrixId__c'): r[N+'CalculationMatrixId__c']=m
        create(N+'CalculationProcedureStep__c',r,'VOL2:STEP')
update(N+'CalculationProcedureVersion__c', pv_, {N+'IsEnabled__c':True, N+'StartDateTime__c':DT})
# 3 repoint pricing plan step
update(N+'PricingPlanStep__c', REG['VOL:PLANSTEP'], {N+'Parameters__c': json.dumps({'ProcedureName':'BYTPVolumePricingProcedure','MatrixName':'BYTPVolumePricingMatrix','RangeFields':'Quantity'}),
       N+'Description__c':'Bouygues Telecom Pro – prix multi-lignes (BYTP uniquement)'})
# 4 remove the adjustment-based attempt
old=[('VOL:STEP',N+'CalculationProcedureStep__c'),('VOL:PROCVER',N+'CalculationProcedureVersion__c'),('VOL:PROC',N+'CalculationProcedure__c'),('VOL:HDR',N+'CalculationMatrixRow__c'),('VOL:MATRIXVER',N+'CalculationMatrixVersion__c'),('VOL:MATRIX',N+'CalculationMatrix__c')]
rows=list(csv.DictReader(open('created_ids.csv')))
for k in [k for k in REG if k.startswith('VOLROW:')]:
    delete(N+'CalculationMatrixRow__c', REG[k]); del REG[k]
for key,obj in old:
    for r in rows:
        if r['key']==key and r['ts']!='deleted':
            try: delete(obj, r['id'])
            except Exception as e: print('del err', key, str(e)[:120])
    open('created_ids.csv','a').write(f"deleted,{obj},,{key}\n")
save(); print('done', m, mv, p, pv_)
