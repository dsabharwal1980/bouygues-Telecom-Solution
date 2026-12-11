"""Stage 3c: Bouygues volume-tier calculation matrix and procedure (used by the BYTP Volume Discount pricing step)."""
import sys
from sf import Org, NS, log
from clone import Cloner
N = NS


def premap(c, obj, parent, like):
    """Creating a matrix/procedure auto-creates its V1: map source versions to target ones by version number."""
    tv = {(r[parent], str(r[N + 'VersionNumber__c'])): r['Id'] for r in c.t.q(f"SELECT Id, {parent}, {N}VersionNumber__c FROM {obj} WHERE {parent.replace('__c', '__r')}.Name LIKE '{like}'")}
    for r in c.s.q(f"SELECT Id, {parent}, {N}VersionNumber__c FROM {obj} WHERE {parent.replace('__c', '__r')}.Name LIKE '{like}'"):
        tp = c.mapped(r[parent])
        tid = tv.get((tp, str(r[N + 'VersionNumber__c'])))
        if tid and not c.mapped(r['Id']):
            c.note(r['Id'], tid)


def sync_versions(c, obj, parent, like, fields):
    """Copy dates/priority onto the mapped versions, then enable the ones enabled in the source."""
    rows = [r for r in c.s.q(f"SELECT Id, {', '.join(fields)}, {N}IsEnabled__c FROM {obj} WHERE {parent.replace('__c', '__r')}.Name LIKE '{like}' ORDER BY {N}VersionNumber__c")
            if c.mapped(r['Id'])]
    if rows:
        c._update(obj, [dict({f: r[f] for f in fields}, Id=c.mapped(r['Id'])) for r in rows])
    on = [r for r in rows if r[N + 'IsEnabled__c']]
    for r in on:   # the package allows enabling one version per transaction
        c._update(obj, [{'Id': c.mapped(r['Id']), N + 'IsEnabled__c': True}])
    log(f'  enabled {obj} {len(on)} of {len(rows)}')


def run(src, tgt):
    c = Cloner(src, tgt)
    log('volume pricing matrix')
    c.copy(f'{N}CalculationMatrix__c', "Name LIKE 'BYTP%'", key='Name', label='CalculationMatrix')
    premap(c, f'{N}CalculationMatrixVersion__c', f'{N}CalculationMatrixId__c', 'BYTP%')
    c.copy(f'{N}CalculationMatrixVersion__c', f"{N}CalculationMatrixId__r.Name LIKE 'BYTP%'", label='CalculationMatrixVersion')
    c.copy(f'{N}CalculationMatrixRow__c', f"{N}CalculationMatrixVersionId__r.{N}CalculationMatrixId__r.Name LIKE 'BYTP%'", label='CalculationMatrixRow')
    sync_versions(c, f'{N}CalculationMatrixVersion__c', f'{N}CalculationMatrixId__c', 'BYTP%', [f'{N}StartDateTime__c', f'{N}EndDateTime__c', f'{N}Priority__c'])
    log('volume pricing procedure')
    c.copy(f'{N}CalculationProcedure__c', "Name LIKE 'BYTP%'", key='Name', label='CalculationProcedure')
    premap(c, f'{N}CalculationProcedureVersion__c', f'{N}CalculationProcedureId__c', 'BYTP%')
    c.copy(f'{N}CalculationProcedureVersion__c', f"{N}CalculationProcedureId__r.Name LIKE 'BYTP%'", label='CalculationProcedureVersion')
    c.copy(f'{N}CalculationProcedureStep__c', f"{N}CalculationProcedureVersionId__r.{N}CalculationProcedureId__r.Name LIKE 'BYTP%'", label='CalculationProcedureStep')
    sync_versions(c, f'{N}CalculationProcedureVersion__c', f'{N}CalculationProcedureId__c', 'BYTP%', [f'{N}StartDateTime__c', f'{N}EndDateTime__c', f'{N}Priority__c'])
    t = c.t
    log('check: ' + str(t.q(f"SELECT Name, {N}IsEnabled__c, {N}CalculationMatrixId__r.Name FROM {N}CalculationMatrixVersion__c WHERE {N}CalculationMatrixId__r.Name LIKE 'BYTP%'")))


if __name__ == '__main__':
    run(Org(sys.argv[1]), Org(sys.argv[2]))
