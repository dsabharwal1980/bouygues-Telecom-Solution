"""Org-agnostic Salesforce REST helper for the Bouygues installer.

Works against any connected org: the alias is passed in (or BYTP_ORG), the access token
is read from the Salesforce CLI, and every created record is written to a per-org
registry so the installer can be re-run without creating duplicates.
"""
import json, os, subprocess, sys, time
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
NS = 'vlocity_cmt__'
API = 'v62.0'


class Org:
    def __init__(self, alias=None):
        self.alias = alias or os.environ.get('BYTP_ORG')
        if not self.alias:
            raise SystemExit('No org alias: pass one or set BYTP_ORG')
        d = json.loads(subprocess.run(['sf', 'org', 'display', '--target-org', self.alias, '--json'],
                                      capture_output=True, text=True).stdout)['result']
        self.instance = d['instanceUrl'].rstrip('/')
        self.base = f'{self.instance}/services/data/{API}'
        # the installer copies known demo records: duplicate rules must not block them
        self.h = {'Authorization': 'Bearer ' + d['accessToken'], 'Content-Type': 'application/json',
                  'Sforce-Duplicate-Rule-Header': 'allowSave=true'}
        self.regf = os.path.join(HERE, f'reg_{self.alias}.json')
        self.reg = json.load(open(self.regf)) if os.path.exists(self.regf) else {}

    # ---------- registry ----------
    def save(self):
        json.dump(self.reg, open(self.regf, 'w'), indent=1, sort_keys=True)

    def put(self, key, value):
        self.reg[key] = value
        self.save()
        return value

    def get(self, key, default=None):
        return self.reg.get(key, default)

    # ---------- query ----------
    def q(self, soql, tooling=False):
        url = self.base + ('/tooling' if tooling else '') + '/query'
        out, r = [], requests.get(url, headers=self.h, params={'q': soql}).json()
        if isinstance(r, list):
            raise Exception(f'QUERY {soql[:120]}: {r}')
        out += r['records']
        while not r.get('done', True):
            r = requests.get(self.instance + r['nextRecordsUrl'], headers=self.h).json()
            out += r['records']
        for o in out:
            o.pop('attributes', None)
        return out

    def q1(self, soql):
        r = self.q(soql)
        return r[0] if r else None

    def count(self, obj, where='Id != null'):
        return self.q(f'SELECT COUNT(Id) n FROM {obj} WHERE {where}')[0]['n']

    # ---------- write ----------
    def create(self, obj, rec):
        r = requests.post(f'{self.base}/sobjects/{obj}', headers=self.h, data=json.dumps(rec))
        if r.status_code >= 300:
            raise Exception(f'CREATE {obj}: {r.status_code} {r.text[:400]}')
        return r.json()['id']

    def update(self, obj, rid, rec):
        r = requests.patch(f'{self.base}/sobjects/{obj}/{rid}', headers=self.h, data=json.dumps(rec))
        if r.status_code >= 300:
            raise Exception(f'UPDATE {obj} {rid}: {r.status_code} {r.text[:400]}')

    def delete(self, obj, rid):
        requests.delete(f'{self.base}/sobjects/{obj}/{rid}', headers=self.h)

    def upsert(self, obj, rec, key_field, key_value, regkey=None):
        """Create the record unless one with key_field = key_value already exists. Idempotent."""
        regkey = regkey or f'{obj}:{key_value}'
        if regkey in self.reg:
            return self.reg[regkey]
        esc = str(key_value).replace("'", "\\'")
        found = self.q1(f"SELECT Id FROM {obj} WHERE {key_field} = '{esc}' LIMIT 1")
        rid = found['Id'] if found else self.create(obj, rec)
        return self.put(regkey, rid)

    # ---------- composite (batches of 200) ----------
    def create_many(self, obj, recs, chunk=200):
        ids = []
        for i in range(0, len(recs), chunk):
            body = {'allOrNone': False,
                    'records': [dict(r, attributes={'type': obj}) for r in recs[i:i + chunk]]}
            r = requests.post(f'{self.base}/composite/sobjects', headers=self.h, data=json.dumps(body))
            res = r.json()
            if isinstance(res, dict) and res.get('message'):
                raise Exception(f'CREATE_MANY {obj}: {res}')
            for k, item in enumerate(res):
                if not item.get('success'):
                    raise Exception(f'CREATE_MANY {obj} row {i+k}: {item.get("errors")}')
                ids.append(item['id'])
        return ids

    def apex(self, code):
        """Run anonymous Apex; returns the debug log lines."""
        p = subprocess.run(['sf', 'apex', 'run', '--target-org', self.alias],
                           input=code, capture_output=True, text=True)
        return p.stdout + p.stderr


def log(msg):
    print(f'[{time.strftime("%H:%M:%S")}] {msg}', flush=True)
