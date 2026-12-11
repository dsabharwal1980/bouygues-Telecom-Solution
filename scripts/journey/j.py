"""End-to-end journey runner: drives each demo act through the agents' own actions on esm264."""
import json, os, re, subprocess, sys, time
ORG = os.environ.get('JORG', 'salesforce-1zm7lm')
STATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'state.json' if ORG == 'salesforce-1zm7lm' else 'state_' + ORG + '.json')
S = json.load(open(STATE)) if os.path.exists(STATE) else {}
def save(): json.dump(S, open(STATE, 'w'), indent=1)

def apex(code, label):
    t0 = time.time()
    p = subprocess.run(['sf', 'apex', 'run', '--target-org', ORG], input=code, capture_output=True, text=True)
    out = p.stdout + p.stderr
    vals = {}
    for m in re.finditer(r'\|DEBUG\|OUT_([A-Za-z0-9_]+)=(.*)', out):
        vals[m.group(1)] = m.group(2).replace('&#124;', '|').replace('&quot;', '"').replace('&#39;', "'").replace('&amp;', '&').replace('&lt;','<').replace('&gt;','>')
    err = None
    if 'Error' in out and not vals:
        m = re.search(r'(System\.[A-Za-z]+Exception[^\n]*|Error[^\n]*\n[^\n]*)', out)
        err = m.group(1) if m else out[-600:]
    dt = time.time() - t0
    status = 'FAIL' if err else 'ok'
    print(f'\n[{status}] {label}  ({dt:.0f}s)')
    for k, v in vals.items():
        print(f'   {k}: {v[:600]}')
    if err:
        print('   ERROR:', err[:900])
    return vals, err
