import json,requests,sys,re
o=json.load(open('org.json'))['result'];B=o['instanceUrl']+'/services/data/v66.0';H={'Authorization':'Bearer '+o['accessToken']}
Q=lambda s: requests.get(B+'/query',headers=H,params={'q':s}).json()
for key in sys.argv[1:]:
    t,s=key.split('_',1)
    p=Q(f"SELECT Id FROM OmniProcess WHERE IsActive=true AND Type='{t}' AND SubType='{s}'")['records'][0]['Id']
    print('#####',key)
    refs=set()
    for e in Q(f"SELECT Name, Type, SequenceNumber, PropertySetConfig FROM OmniProcessElement WHERE OmniProcessId='{p}' ORDER BY SequenceNumber")['records']:
        c=e['PropertySetConfig'] or ''
        refs|=set(re.findall(r'%([A-Za-z_]+)[:%|]',c))
        pp=json.loads(c or '{}')
        keep={k:pp[k] for k in ['executionConditionalFormula','remoteClass','remoteMethod','additionalInput','bundle','elementValueMap','integrationProcedureKey'] if pp.get(k) not in (None,'',{},[])}
        print(' ',e['SequenceNumber'],e['Name'],e['Type'],json.dumps(keep,ensure_ascii=False)[:420])
    print('  refs:',sorted(refs))
