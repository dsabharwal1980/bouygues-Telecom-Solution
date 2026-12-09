from lib import *
import sys
def term_override(k):
    b, p = f'BYTP_MOB_BNDL_{k}', f'BYTP_MOB_PLAN_{k}'
    key='OVR:'+b
    if key in REG: return REG[key]
    pid(b); pid(p)
    base_aa = REG[f"AA:{pid(p)}:VEPC_ATTR_CONTRACT_TERM"]
    src = q1(f"SELECT FIELDS(ALL) FROM {N}AttributeAssignment__c WHERE Id='{base_aa}' LIMIT 1")
    a = attr('VEPC_ATTR_CONTRACT_TERM')
    vals=[v for v in a['vals'] if v['Name'] in ('2 Years','3 Years')]
    vv=[{'displayText':v['Name'],'id':v[N+'GlobalKey__c'],'isDefault':v['Name']=='2 Years','isEditable':False,'sequence':int(v[N+'Sequence__c']),'value':v['Name']} for v in vals]
    createable={f['name'] for f in describe(N+'AttributeAssignment__c')['fields'] if f['createable']}
    rec={k2:v for k2,v in src.items() if k2 in createable and v is not None}
    rec.update({N+'IsOverride__c':True, N+'ValidValuesData__c':json.dumps(vv), N+'Value__c':'2 Years',
                N+'DefaultPicklistValueId__c':[v['Id'] for v in vals if v['Name']=='2 Years'][0], N+'GlobalKey__c':gk(), 'Name':'Contract Term'})
    ovaa=create(N+'AttributeAssignment__c', rec, key+':AA')
    od={'Name':'OverrideDefinition', N+'OverrideType__c':'Attribute', N+'ProductId__c':pid(b),
        N+'ProductHierarchyPath__c':f'{pid(b)}<{pid(p)}', N+'ProductHierarchyGlobalKeyPath__c':f"{REG['GK:'+b]}<{REG['GK:'+p]}",
        N+'ProductHierarchyGroupKeyPath__c':f"{REG['GGK:'+b]}<{REG['GGK:'+p]}",
        N+'OverriddenAttributeAssignmentId__c':base_aa, N+'OverridingAttributeAssignmentId__c':ovaa}
    REG[key]=create(N+'OverrideDefinition__c', od, key); save()
    return REG[key]
if __name__=='__main__':
    for k in sys.argv[1:]: print(k, term_override(k))
