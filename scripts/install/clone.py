"""Org-to-org record copier for the Bouygues installer.

Copies records from the source org (where the demo was built) to a target org:
- only fields that are createable in the target are written
- lookups are remapped through the id registry; baseline records (record types, object types,
  price lists, catalogs, users...) are matched by natural key
- 15/18-character ids embedded in text (e.g. product attribute JSON) are remapped in a final pass
- idempotent: a source record already copied (registry) or matched by natural key is not created again
"""
import json, re, requests
from sf import Org, NS, log

ID_RE = re.compile(r'\b([a-zA-Z0-9]{15})([a-zA-Z0-9]{3})?\b')

# natural keys used to match baseline records that exist in both orgs
NATURAL = {
    'RecordType': ['SobjectType', 'DeveloperName'],
    f'{NS}ObjectClass__c': ['Name'],
    f'{NS}PriceList__c': ['Name'],
    f'{NS}Catalog__c': [f'{NS}CatalogCode__c'],
    'Pricebook2': ['Name'],
    'Product2': ['ProductCode'],
    f'{NS}AttributeCategory__c': [f'{NS}Code__c'],
    f'{NS}Attribute__c': [f'{NS}Code__c'],
    f'{NS}Picklist__c': [f'{NS}Code__c'],
    f'{NS}PricingVariable__c': [f'{NS}Code__c'],
    f'{NS}TimePlan__c': ['Name'],
    f'{NS}TimePolicy__c': ['Name'],
    f'{NS}PricingElement__c': [f'{NS}Code__c'],
    'BusinessHours': ['Name'],
    'Group': ['DeveloperName'],
}


class Cloner:
    def __init__(self, src: Org, tgt: Org):
        self.s, self.t = src, tgt
        self.map = tgt.reg.setdefault('_idmap', {})   # 15-char source id -> target id
        self._desc = {}
        self._prefix = {}
        self.admin = tgt.q1("SELECT Id FROM User WHERE Profile.Name = 'System Administrator' AND IsActive = true "
                            "ORDER BY CreatedDate LIMIT 1")['Id']
        self.created = []                              # (obj, tgt id) created in this run

    # ---------- describe ----------
    def desc(self, org, obj):
        k = (org.alias, obj)
        if k not in self._desc:
            r = requests.get(f'{org.base}/sobjects/{obj}/describe', headers=org.h).json()
            self._desc[k] = r
            if org is self.s and r.get('keyPrefix'):
                self._prefix[r['keyPrefix']] = obj
        return self._desc[k]

    def obj_of(self, sid):
        """Source sobject for an id prefix (learned lazily)."""
        p = sid[:3]
        if p in self._prefix:
            return self._prefix[p]
        r = requests.get(f'{self.s.base}/ui-api/object-info', headers=self.s.h)
        return None

    # ---------- id mapping ----------
    def mapped(self, sid):
        return self.map.get(sid[:15]) if isinstance(sid, str) and len(sid) in (15, 18) else None

    def note(self, sid, tid):
        self.map[sid[:15]] = tid

    def resolve(self, sid, ref_objs):
        """Target id for a source id: registry, else natural key in one of the referenced objects."""
        m = self.mapped(sid)
        if m:
            return m
        for obj in ref_objs:
            if obj == 'User':
                if sid.startswith('005'):
                    self.note(sid, self.admin)
                    return self.admin
                continue
            if obj not in NATURAL:
                continue
            if self.desc(self.s, obj).get('keyPrefix') != sid[:3]:
                continue
            keys = NATURAL[obj]
            src = self.s.q1(f"SELECT {', '.join(keys)} FROM {obj} WHERE Id = '{sid}'")
            if not src:
                continue
            where = ' AND '.join(f"{k} = '{str(src[k]).replace(chr(39), chr(92)+chr(39))}'" for k in keys if src.get(k) is not None)
            tgt = self.t.q1(f'SELECT Id FROM {obj} WHERE {where} LIMIT 1') if where else None
            if tgt:
                self.note(sid, tgt['Id'])
                return tgt['Id']
        return None

    # ---------- copy ----------
    def fields(self, obj):
        sd = {f['name']: f for f in self.desc(self.s, obj)['fields']}
        td = {f['name']: f for f in self.desc(self.t, obj)['fields']}
        out = {}
        for n, f in td.items():
            if n not in sd or not f.get('createable'):
                continue
            if n in ('OwnerId',):
                continue
            out[n] = f
        return out

    def copy(self, obj, where, key=None, self_refs=(), skip=(), fixed=None, transform=None, label=None, order='Id'):
        """Copy obj rows matching where. key = natural key field to reuse an existing target record."""
        label = label or obj
        flds = self.fields(obj)
        names = [n for n in flds if n not in skip]
        rows = self.s.q(f"SELECT Id, {', '.join(names)} FROM {obj} WHERE {where} ORDER BY {order}")
        existing = {}
        if key:
            for r in self.t.q(f'SELECT Id, {key} FROM {obj} WHERE {key} != null'):
                existing[str(r[key])] = r['Id']
        made = reused = skipped = 0
        pending, later, problems = [], [], {}
        for r in rows:
            sid = r['Id']
            if self.mapped(sid):
                reused += 1
                continue
            if key and r.get(key) is not None and str(r[key]) in existing:
                self.note(sid, existing[str(r[key])]); reused += 1
                continue
            body, defer, ok = {}, {}, True
            for n in names:
                v = r.get(n)
                if v is None:
                    continue
                f = flds[n]
                if f['type'] == 'reference':
                    if n in self_refs:
                        defer[n] = v
                        continue
                    tv = self.resolve(v, f.get('referenceTo') or [])
                    if tv is None:
                        if not f.get('nillable'):
                            ok = False; problems[n] = problems.get(n, 0) + 1
                            break
                        problems[n] = problems.get(n, 0) + 1
                        continue
                    body[n] = tv
                elif isinstance(v, str) and len(v) in (15, 18) and ID_RE.fullmatch(v) and self.mapped(v):
                    body[n] = self.mapped(v) if len(v) == 18 else self.mapped(v)[:15]   # id held in a text field
                else:
                    body[n] = v
            if not ok:
                skipped += 1
                continue
            if fixed:
                body.update(fixed)
            if transform:
                body = transform(body, r)
                if body is None:
                    skipped += 1; continue
            pending.append((sid, body, defer))
        if pending:
            ids = self._insert(obj, [b for _, b, _ in pending])
            for (sid, _, defer), tid in zip(pending, ids):
                if tid:
                    self.note(sid, tid); made += 1
                    self.created.append((obj, tid))
                    if defer:
                        later.append((tid, defer))
                else:
                    skipped += 1
        # self references once every row exists
        upd = []
        for tid, defer in later:
            body = {}
            for n, v in defer.items():
                tv = self.mapped(v)
                if tv:
                    body[n] = tv
            if body:
                upd.append(dict(body, Id=tid))
        if upd:
            self._update(obj, upd)
        self.t.save()
        extra = ('  unresolved: ' + ', '.join(f'{k}×{v}' for k, v in problems.items())) if problems else ''
        log(f'  {label:40} new {made:5}  existing {reused:5}  skipped {skipped:4}{extra}')
        return made

    def _insert(self, obj, recs):
        ids = []
        for i in range(0, len(recs), 200):
            body = {'allOrNone': False, 'records': [dict(r, attributes={'type': obj}) for r in recs[i:i + 200]]}
            res = requests.post(f'{self.t.base}/composite/sobjects', headers=self.t.h, data=json.dumps(body)).json()
            if isinstance(res, dict):
                raise Exception(f'insert {obj}: {res}')
            for k, item in enumerate(res):
                if item.get('success'):
                    ids.append(item['id'])
                else:
                    ids.append(None)
                    if len([1 for x in ids if x is None]) <= 3:
                        log(f'    ! {obj} row {i+k}: {item.get("errors")}')
        return ids

    def _update(self, obj, recs):
        for i in range(0, len(recs), 200):
            body = {'allOrNone': False, 'records': [dict(r, attributes={'type': obj}) for r in recs[i:i + 200]]}
            res = requests.patch(f'{self.t.base}/composite/sobjects', headers=self.t.h, data=json.dumps(body)).json()
            bad = [x for x in res if not x.get('success')] if isinstance(res, list) else [res]
            if bad:
                log(f'    ! update {obj}: {len(bad)} failed, e.g. {bad[0]}')

    def remap_text(self, obj, fields, where):
        """Replace source ids embedded in text fields with their target ids."""
        rows = self.t.q(f"SELECT Id, {', '.join(fields)} FROM {obj} WHERE {where}")
        upd = []
        for r in rows:
            body = {}
            for f in fields:
                v = r.get(f)
                if not isinstance(v, str):
                    continue
                def sub(m):
                    t = self.map.get(m.group(1))
                    if not t:
                        return m.group(0)
                    return t if m.group(2) else t[:15]
                nv = ID_RE.sub(sub, v)
                if nv != v:
                    body[f] = nv
            if body:
                upd.append(dict(body, Id=r['Id']))
        if upd:
            self._update(obj, upd)
        log(f'  ids remapped in text: {obj:34} {len(upd)} record(s)')
