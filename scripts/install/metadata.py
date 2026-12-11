"""Stage 2 of the installer: deploy the Bouygues metadata into the target org.

The repo metadata comes from esm264 and carries a few org-specific references. This stage
copies the project to a staging folder, patches those references for the target org, drops
components that belong to the host org rather than the Bouygues solution, and deploys in waves.

Wave 1  objects, Apex, LWC, pages, config (everything that does not need Messaging)
Wave 2  chat and Omni-Channel components (only once Messaging is enabled in the org)
Wave 3  agents (Agent Script bundles and planner bundles)
"""
import os, re, shutil, subprocess, sys
from sf import Org, log

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
SRC = os.path.join(REPO, 'salesforce')
STAGE_ROOT = os.path.join(HERE, '.stage')

# Classes that belong to the host ESM org, not to the Bouygues solution.
# ESM_MRO_* is the Mandatory Relies-On extension; it depends on org fields, labels and
# settings that are not part of this repo. BYTP_CatalogRules works without it.
HOST_ONLY = ('ESM_MRO_', 'EsmMultiEditHook')

# Components that need Messaging for Web / Omni-Channel (deployed in wave 2).
CHAT_CLASSES = ('BYTP_ChatIdentity',)
CHAT_DIRS = ('messagingChannels', 'EmbeddedServiceConfig', 'queueRoutingConfigs', 'queues')
CHAT_FLOWS = ('BYTP_Web_Chat_Inbound_Routing', 'BYTP_Assistant_Escalation')

AGENT_DIRS = ('aiAuthoringBundles', 'genAiPlannerBundles')
SITE_DIRS = ('digitalExperiences', 'networks', 'profiles')

WAVE1_DIRS = ['objects', 'classes', 'triggers', 'lwc', 'flexipages', 'permissionsets',
              'applications', 'tabs', 'flows', 'approvalProcesses', 'workflows',
              'notificationtypes', 'sharingRules', 'lightningTypes', 'pages',
              'remoteSiteSettings', 'staticresources', 'PlatformEventSubscriberConfigs']


def admin_username(o: Org):
    return o.q1("SELECT Username FROM User WHERE Profile.Name = 'System Administrator' "
                "AND IsActive = true ORDER BY CreatedDate LIMIT 1")['Username']


_FIELDS = None


def org_fields(o: Org, sobject):
    """Custom field api names on an object, including packaged fields hidden by field-level security.

    FieldDefinition only lists fields the running user can see, so a hidden packaged field would look
    missing; the Tooling API CustomField list does not have that blind spot.
    """
    global _FIELDS
    if _FIELDS is None:
        _FIELDS = {}
        objs = {r['Id'][:15]: (f"{r['NamespacePrefix']}__" if r.get('NamespacePrefix') else '') + r['DeveloperName'] + '__c'
                for r in o.q('SELECT Id, DeveloperName, NamespacePrefix FROM CustomObject', tooling=True)}
        for r in o.q('SELECT DeveloperName, NamespacePrefix, TableEnumOrId FROM CustomField', tooling=True):
            t = r['TableEnumOrId']
            obj = objs.get(t[:15], t)
            api = (f"{r['NamespacePrefix']}__" if r.get('NamespacePrefix') else '') + r['DeveloperName'] + '__c'
            _FIELDS.setdefault(obj, set()).add(api)
    return _FIELDS.get(sobject, set())


def shipped_fields(dst):
    """Fields this deployment itself creates - they are not 'missing'."""
    out = set()
    objdir = os.path.join(dst, 'objects')
    for sobj in os.listdir(objdir):
        fdir = os.path.join(objdir, sobj, 'fields')
        if os.path.isdir(fdir):
            for fn in os.listdir(fdir):
                out.add(f"{sobj}.{fn.split('.field-meta.xml')[0]}")
    return out


def shipped_classes(dst):
    cdir = os.path.join(dst, 'classes')
    return {fn[:-4] for fn in os.listdir(cdir) if fn.endswith('.cls')}


def add_shipped_fls(dst, permset='BYTP_Demo_Access'):
    """Make sure the demo permission set grants the custom fields this package creates.

    In the source org these were visible through the admin profile, so the permission sets
    never listed them; in a fresh org they would be invisible without this.
    """
    objdir = os.path.join(dst, 'objects')
    entries = []
    for sobj in sorted(os.listdir(objdir)):
        if sobj.endswith('__e'):            # platform events have no field-level security
            continue
        fdir = os.path.join(objdir, sobj, 'fields')
        if not os.path.isdir(fdir):
            continue
        for fn in sorted(os.listdir(fdir)):
            api = fn.split('.field-meta.xml')[0]
            body = open(os.path.join(fdir, fn), encoding='utf-8').read()
            derived = ('<formula>' in body or '<summaryOperation>' in body
                       or '<type>AutoNumber</type>' in body)
            required = '<required>true</required>' in body
            editable = 'false' if (derived or required) else 'true'
            entries.append((f'{sobj}.{api}', editable))
    p = os.path.join(dst, 'permissionsets', f'{permset}.permissionset-meta.xml')
    t = open(p, encoding='utf-8').read()
    blocks, added = '', 0
    for api, editable in entries:
        if f'<field>{api}</field>' in t:
            continue
        blocks += (f'    <fieldPermissions><editable>{editable}</editable>'
                   f'<field>{api}</field><readable>true</readable></fieldPermissions>\n')
        added += 1
    if blocks:
        # fieldPermissions must stay in one group for the metadata schema
        anchor = t.rfind('</fieldPermissions>')
        if anchor >= 0:
            cut = anchor + len('</fieldPermissions>') + 1
            t = t[:cut] + blocks + t[cut:]
        else:
            for tag in ('<hasActivationRequired>', '<label>', '<license>', '</PermissionSet>'):
                i = t.find(tag)
                if i >= 0:
                    t = t[:i] + blocks + t[i:]
                    break
    open(p, 'w', encoding='utf-8').write(t)
    if added:
        log(f'  permset {permset}: granted {added} field(s) shipped by this package')


def clean_profiles(o: Org, dst):
    """Portal profiles: keep only references the target org can satisfy (fields, classes, pages, layouts, tabs)."""
    pdir = os.path.join(dst, 'profiles')
    if not os.path.isdir(pdir):
        return
    classes = {r['Name'] for r in o.q('SELECT Name FROM ApexClass')}
    pages = {r['Name'] for r in o.q('SELECT Name FROM ApexPage')}
    for fn in os.listdir(pdir):
        p = os.path.join(pdir, fn)
        t = open(p, encoding='utf-8').read()
        n0 = len(t)
        for m in sorted(set(re.findall(r'<field>([A-Za-z0-9_]+\.[A-Za-z0-9_]+__c)</field>', t))):
            sobj, fld = m.split('.')
            if fld not in org_fields(o, sobj):
                t = re.sub(r'<fieldPermissions>(?:(?!</fieldPermissions>).)*?<field>' + re.escape(m) + r'</field>.*?</fieldPermissions>\s*', '', t, flags=re.S)
        for m in sorted(set(re.findall(r'<apexClass>([A-Za-z0-9_]+)</apexClass>', t))):
            if m not in classes:
                t = re.sub(r'<classAccesses>(?:(?!</classAccesses>).)*?<apexClass>' + re.escape(m) + r'</apexClass>.*?</classAccesses>\s*', '', t, flags=re.S)
        for m in sorted(set(re.findall(r'<apexPage>([A-Za-z0-9_]+)</apexPage>', t))):
            if m not in pages:
                t = re.sub(r'<pageAccesses>(?:(?!</pageAccesses>).)*?<apexPage>' + re.escape(m) + r'</apexPage>.*?</pageAccesses>\s*', '', t, flags=re.S)
        # layouts, tabs, record types and apps differ between orgs: the defaults of the target are used
        for tag in ('layoutAssignments', 'tabVisibilities', 'recordTypeVisibilities', 'applicationVisibilities', 'customMetadataTypeAccesses', 'customSettingAccesses', 'flowAccesses'):
            t = re.sub(r'\s*<' + tag + r'>(?:(?!</' + tag + r'>).)*?</' + tag + r'>', '', t, flags=re.S)
        open(p, 'w', encoding='utf-8').write(t)
        log(f'  profile {fn}: {n0 - len(t)} characters of org-specific references removed')


def stage(o: Org, wave):
    """Build a patched copy of the metadata for this org and wave. Returns the staging path."""
    path = os.path.join(STAGE_ROOT, f'{o.alias}_w{wave}')
    shutil.rmtree(path, ignore_errors=True)
    os.makedirs(path)
    shutil.copy(os.path.join(SRC, 'sfdx-project.json'), path)
    dst = os.path.join(path, 'force-app', 'main', 'default')
    shutil.copytree(os.path.join(SRC, 'force-app', 'main', 'default'), dst)

    admin = admin_username(o)
    log(f'staging wave {wave}: admin user {admin}')

    # 1. org-specific user references
    for root, _, files in os.walk(dst):
        for fn in files:
            if not fn.endswith('.xml'):
                continue
            p = os.path.join(root, fn)
            try:
                t = open(p, encoding='utf-8').read()
            except Exception:
                continue
            if 'esm264trialorg@salesforce.com' in t:
                open(p, 'w', encoding='utf-8').write(t.replace('esm264trialorg@salesforce.com', admin))

    # 2. drop host-only classes
    for fn in list(os.listdir(os.path.join(dst, 'classes'))):
        if fn.startswith(HOST_ONLY):
            os.remove(os.path.join(dst, 'classes', fn))

    # 3. permission sets: drop references this org cannot satisfy (keep what we ship)
    ours_f, ours_c = shipped_fields(dst), shipped_classes(dst)
    ps = os.path.join(dst, 'permissionsets')
    for fn in os.listdir(ps):
        p = os.path.join(ps, fn)
        t = open(p, encoding='utf-8').read()
        dropped = 0
        for m in sorted(set(re.findall(r'<field>([A-Za-z0-9_]+\.[A-Za-z0-9_]+__c)</field>', t))):
            if m in ours_f:
                continue
            sobj, fld = m.split('.')
            if fld not in org_fields(o, sobj):
                t = re.sub(r'<fieldPermissions>(?:(?!</fieldPermissions>).)*?<field>'
                           + re.escape(m) + r'</field>.*?</fieldPermissions>\s*', '', t, flags=re.S)
                dropped += 1
        for m in sorted(set(re.findall(r'<apexClass>([A-Za-z0-9_]+)</apexClass>', t))):
            if m not in ours_c:
                t = re.sub(r'<classAccesses>(?:(?!</classAccesses>).)*?<apexClass>'
                           + re.escape(m) + r'</apexClass>.*?</classAccesses>\s*', '', t, flags=re.S)
                dropped += 1
        open(p, 'w', encoding='utf-8').write(t)
        if dropped:
            log(f'  permset {fn}: dropped {dropped} reference(s) this org does not have')

    # 3b. grant every field this package ships (the source org relied on profile FLS)
    add_shipped_fls(dst)

    # 4. the app's record-page overrides belong to the host org's pages
    app = os.path.join(dst, 'applications')
    for fn in os.listdir(app):
        p = os.path.join(app, fn)
        t = open(p, encoding='utf-8').read()
        t2 = re.sub(r'\s*<actionOverrides>(?:(?!</actionOverrides>).)*?</actionOverrides>', '', t, flags=re.S)
        t2 = re.sub(r'\s*<profileActionOverrides>(?:(?!</profileActionOverrides>).)*?</profileActionOverrides>', '', t2, flags=re.S)
        if t2 != t:
            open(p, 'w', encoding='utf-8').write(t2)
            log(f'  app {fn}: removed record-page overrides')

    # 5. wave split
    def drop_dir(d):
        shutil.rmtree(os.path.join(dst, d), ignore_errors=True)

    if wave != 4:
        for d in SITE_DIRS:
            drop_dir(d)                   # the site is created in its own stage (wave 4)
    if wave == 1:
        for d in CHAT_DIRS + AGENT_DIRS:
            drop_dir(d)
        for c in CHAT_CLASSES:
            for fn in list(os.listdir(os.path.join(dst, 'classes'))):
                if fn.startswith(c):
                    os.remove(os.path.join(dst, 'classes', fn))
        for f in CHAT_FLOWS:
            for ext in ('.flow-meta.xml',):
                p = os.path.join(dst, 'flows', f + ext)
                if os.path.exists(p):
                    os.remove(p)
    elif wave == 2:
        keep = set(CHAT_DIRS) | {'classes', 'flows'}
        for d in list(os.listdir(dst)):
            if d not in keep:
                drop_dir(d)
        for fn in list(os.listdir(os.path.join(dst, 'classes'))):
            if not fn.startswith(CHAT_CLASSES):
                os.remove(os.path.join(dst, 'classes', fn))
        for fn in list(os.listdir(os.path.join(dst, 'flows'))):
            if not fn.startswith(CHAT_FLOWS):
                os.remove(os.path.join(dst, 'flows', fn))
    elif wave == 3:
        for d in list(os.listdir(dst)):
            if d not in AGENT_DIRS:
                drop_dir(d)
    elif wave == 4:
        for d in list(os.listdir(dst)):
            if d not in SITE_DIRS:
                drop_dir(d)
        clean_profiles(o, dst)
    return path


def deploy(o: Org, wave, dry=False, tests=None):
    path = stage(o, wave)
    cmd = ['sf', 'project', 'deploy', 'start', '--target-org', o.alias,
           '--api-version', '66.0', '--wait', '60', '--json']
    if dry:
        cmd.append('--dry-run')
    cmd += ['--test-level', 'RunSpecifiedTests'] if tests else ['--test-level', 'NoTestRun']
    for t in (tests or []):
        cmd += ['--tests', t]
    log(f'deploy wave {wave}{" (dry run)" if dry else ""} from {path}')
    p = subprocess.run(cmd, cwd=path, capture_output=True, text=True)
    return p.stdout


if __name__ == '__main__':
    o = Org(sys.argv[1] if len(sys.argv) > 1 else None)
    wave = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    dry = '--dry-run' in sys.argv
    out = deploy(o, wave, dry=dry)
    import json as _j
    try:
        d = _j.loads(out)
        res = d.get('result', {})
        fails = res.get('details', {}).get('componentFailures', [])
        if isinstance(fails, dict):
            fails = [fails]
        print('status:', res.get('status'), '| failures:', len(fails))
        seen = set()
        for f in fails:
            k = (f['fullName'], f.get('problem', '')[:160])
            if k not in seen:
                seen.add(k)
                print(f"  {f['componentType']:24} {f['fullName']:34} {f.get('problem','')[:160]}")
    except Exception:
        print(out[:3000])
