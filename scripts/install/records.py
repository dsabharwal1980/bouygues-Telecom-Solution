"""Generic record importer: replays the data/ exports into a target org, remapping ids.

The exports were taken from esm264 with every field, including the org's own ids. For each
object we declare which fields to keep, which are foreign keys (remapped through the registry
or the baseline anchors), and which natural key makes the load idempotent.
"""
import json, os, re, sys
from sf import Org, NS, log

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.abspath(os.path.join(HERE, '..', '..', 'data'))

SYSTEM = {'Id', 'OwnerId', 'IsDeleted', 'CreatedDate', 'CreatedById', 'LastModifiedDate',
          'LastModifiedById', 'SystemModstamp', 'LastViewedDate', 'LastReferencedDate',
          'LastActivityDate', 'attributes'}
# packaged roll-ups and compiled fields that must not be written
READONLY_RE = re.compile(r'(Compiled|JSONAttribute|AttributeMetadata|AttributeDefaultValues|'
                         r'ProductHierarchy|HierarchyPath|RollUp|__r$)')


def clean(rec, extra_drop=()):
    out = {}
    for k, v in rec.items():
        if k in SYSTEM or k in extra_drop or v is None:
            continue
        if isinstance(v, dict):          # relationship payloads
            continue
        if READONLY_RE.search(k):
            continue
        out[k] = v
    return out


class Loader:
    def __init__(self, o: Org):
        self.o = o
        self.map = o.reg.setdefault('_idmap', {})   # old id -> new id

    def remap(self, old):
        """Translate an esm264 id to this org's id, if we know it."""
        if not isinstance(old, str) or len(old) not in (15, 18):
            return old
        return self.map.get(old[:15])

    def note(self, old, new):
        self.map[old[:15]] = new
        self.o.save()

    def load(self, obj, rows, key_field, fks=(), drop=(), transform=None, label=None):
        """Insert rows that are not already there. fks are remapped; unknown fks drop the row."""
        label = label or obj
        existing = {}
        if key_field:
            for r in self.o.q(f'SELECT Id, {key_field} FROM {obj}'):
                if r.get(key_field):
                    existing[str(r[key_field])] = r['Id']
        made = skipped = reused = 0
        pending = []
        for row in rows:
            old_id = row.get('Id')
            body = clean(row, drop)
            key = str(row.get(key_field)) if key_field else None
            if key and key in existing:
                if old_id:
                    self.note(old_id, existing[key])
                reused += 1
                continue
            bad = False
            for f in fks:
                if f in body:
                    new = self.remap(body[f])
                    if new is None:
                        bad = True
                        break
                    body[f] = new
            if bad:
                skipped += 1
                continue
            if transform:
                body = transform(body, row)
                if body is None:
                    skipped += 1
                    continue
            pending.append((old_id, body))
        if pending:
            ids = self.o.create_many(obj, [b for _, b in pending])
            for (old_id, _), new_id in zip(pending, ids):
                if old_id:
                    self.note(old_id, new_id)
            made = len(ids)
        log(f'  {label:42} new {made:5}  existing {reused:5}  skipped {skipped:4}')
        return made


def read(path):
    return json.load(open(os.path.join(DATA, path)))
