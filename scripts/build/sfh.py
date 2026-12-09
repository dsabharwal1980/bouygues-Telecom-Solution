"""Small Salesforce REST helper with create logging (for rollback)."""
import json, csv, os, uuid, time, requests

_D = json.load(open(os.path.join(os.path.dirname(__file__), 'org.json')))['result']
BASE = _D['instanceUrl'].rstrip('/') + '/services/data/v60.0'
H = {'Authorization': 'Bearer ' + _D['accessToken'], 'Content-Type': 'application/json'}
LOG = os.path.join(os.path.dirname(__file__), 'created_ids.csv')
NS = 'vlocity_cmt__'


def gk():
    return str(uuid.uuid4())


def q(soql, tooling=False):
    url = BASE + ('/tooling' if tooling else '') + '/query'
    out = []
    r = requests.get(url, headers=H, params={'q': soql}).json()
    if isinstance(r, list):
        raise Exception(r)
    out += r['records']
    while not r.get('done', True):
        r = requests.get(_D['instanceUrl'].rstrip('/') + r['nextRecordsUrl'], headers=H).json()
        out += r['records']
    for o in out:
        o.pop('attributes', None)
    return out


def q1(soql):
    r = q(soql)
    return r[0] if r else None


def log(obj, rid, key):
    new = not os.path.exists(LOG)
    with open(LOG, 'a', newline='') as f:
        w = csv.writer(f)
        if new:
            w.writerow(['ts', 'sobject', 'id', 'key'])
        w.writerow([time.strftime('%H:%M:%S'), obj, rid, key])


def create(obj, rec, key=''):
    r = requests.post(f'{BASE}/sobjects/{obj}', headers=H, data=json.dumps(rec))
    if r.status_code >= 300:
        raise Exception(f'CREATE {obj} {key}: {r.status_code} {r.text}')
    rid = r.json()['id']
    log(obj, rid, key)
    return rid


def update(obj, rid, rec):
    r = requests.patch(f'{BASE}/sobjects/{obj}/{rid}', headers=H, data=json.dumps(rec))
    if r.status_code >= 300:
        raise Exception(f'UPDATE {obj} {rid}: {r.status_code} {r.text}')


def delete(obj, rid):
    r = requests.delete(f'{BASE}/sobjects/{obj}/{rid}', headers=H)
    if r.status_code >= 300 and r.status_code != 404:
        raise Exception(f'DELETE {obj} {rid}: {r.status_code} {r.text}')


def create_many(obj, recs, keys=None):
    """sObject collections, 200 per call, allOrNone."""
    ids = []
    for i in range(0, len(recs), 200):
        chunk = recs[i:i + 200]
        body = {'allOrNone': True, 'records': [dict(r, attributes={'type': obj}) for r in chunk]}
        r = requests.post(f'{BASE}/composite/sobjects', headers=H, data=json.dumps(body))
        res = r.json()
        if r.status_code >= 300 or not all(x.get('success') for x in res):
            errs = [x.get('errors') for x in res if not x.get('success')] if isinstance(res, list) else res
            raise Exception(f'CREATE_MANY {obj}: {errs[:3]}')
        for j, x in enumerate(res):
            k = keys[i + j] if keys else ''
            log(obj, x['id'], k)
            ids.append(x['id'])
    return ids


def get_or_create(obj, where, rec, key=''):
    ex = q1(f"SELECT Id FROM {obj} WHERE {where} LIMIT 1")
    if ex:
        return ex['Id']
    return create(obj, rec, key or where)


def describe(obj):
    return requests.get(f'{BASE}/sobjects/{obj}/describe', headers=H).json()


def apex(code):
    r = requests.get(BASE + '/tooling/executeAnonymous', headers=H, params={'anonymousBody': code}).json()
    return r


def strip(rec, extra=()):
    """Remove system/readonly fields from a record dict for cloning."""
    drop = {'Id', 'OwnerId', 'IsDeleted', 'CreatedDate', 'CreatedById', 'LastModifiedDate', 'LastModifiedById',
            'SystemModstamp', 'LastViewedDate', 'LastReferencedDate', 'LastActivityDate'} | set(extra)
    return {k: v for k, v in rec.items() if k not in drop}
