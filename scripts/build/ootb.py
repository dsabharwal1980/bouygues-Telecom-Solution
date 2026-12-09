"""Call standard ESM (vlocity_cmt) invocable actions through the REST actions API."""
from sfh import *
import requests, json
AB = BASE.replace('v60.0', 'v66.0') + '/actions/custom/apex/vlocity_cmt__'
def act(name, **inputs):
    r = requests.post(AB + name, headers=H, json={'inputs': [inputs]})
    j = r.json()
    if isinstance(j, list) and j and 'outputValues' in j[0]:
        return {'ok': j[0].get('isSuccess'), 'out': j[0]['outputValues'], 'errors': j[0].get('errors')}
    return {'ok': False, 'raw': j}
