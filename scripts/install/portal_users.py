"""Stage 6b: portal logins for the demo customer admins (partner portal users)."""
import re, sys
from sf import Org, log

# contact name -> account (same people as in the source org)
USERS = ['Sophie Durand', 'Marc Dubois', 'Hélène Marchand', 'Julien Lefèvre', 'Claire Fontaine', 'Isabelle Ferrand',
         'Margaux Delmas', 'Élodie Rousseau', 'Nathalie Vidal', 'Olivier Leroux']
PERMSETS = ['ContractMgmtIndCmeRuntimePC', 'ESM_SelfService_Community_User', 'ESM_SelfService_External_User', 'CMEAgentforceCustom',
            'Template_Golden_User', 'OmnistudioExperienceCloudUser', 'BYTP_Portal_ESM_Access', 'BYTP_Chat_Card_Guest']
PSLS = ['vlocity_cmt_ContractMgmtIndCmeUserPCPsl', 'vlocity_cmt_CMEAgentforceCustomPsl', 'OmniStudioRuntimeCC']


def out(o, code):
    r = o.apex(code)
    vals = re.findall(r'\|DEBUG\|(OUT_[^\n]*)', r)
    if not vals and 'Error' in r:
        log('  ! ' + r[r.find('Error'):][:600])
    for v in vals:
        log('  ' + v.replace('&#124;', '|'))


def run(o: Org, suffix):
    log('role for the account owner (partner users need one)')
    out(o, """
User me = [SELECT Id, UserRoleId FROM User WHERE Id = :UserInfo.getUserId()];
if (me.UserRoleId == null) {
    List<UserRole> r = [SELECT Id FROM UserRole WHERE DeveloperName = 'BYTP_Demo_Owner' LIMIT 1];
    UserRole role = r.isEmpty() ? new UserRole(Name = 'Demo Owner', DeveloperName = 'BYTP_Demo_Owner') : r[0];
    if (r.isEmpty()) insert role;
    me.UserRoleId = role.Id; update me;
}
System.debug('OUT_role=' + [SELECT UserRole.Name FROM User WHERE Id = :UserInfo.getUserId()].UserRole.Name);
""")
    names = "','".join(USERS)
    log('partner-enable the customer accounts')
    out(o, f"""
List<Account> accs = [SELECT Id, Name, IsPartner FROM Account WHERE Id IN (SELECT AccountId FROM Contact WHERE Name IN ('{names}')) AND IsPartner = false];
for (Account a : accs) a.IsPartner = true;
update accs; System.debug('OUT_partnerEnabled=' + accs.size());
""")
    log('portal users')
    ps = "','".join(PERMSETS); psl = "','".join(PSLS)
    out(o, f"""
Profile p = [SELECT Id FROM Profile WHERE Name = 'Bouygues Pro Portal Partner' LIMIT 1];
User me = [SELECT TimeZoneSidKey, LocaleSidKey, EmailEncodingKey FROM User WHERE Id = :UserInfo.getUserId()];
List<User> mk = new List<User>();
for (Contact c : [SELECT Id, FirstName, LastName, Email, Account.Name FROM Contact WHERE Name IN ('{names}')]) {{
    if (![SELECT Id FROM User WHERE ContactId = :c.Id].isEmpty()) continue;
    String alias = (c.FirstName.left(1) + c.LastName).replaceAll('[^A-Za-z]', '').left(8);
    User u = new User(ContactId = c.Id, ProfileId = p.Id, FirstName = c.FirstName, LastName = c.LastName, Alias = alias, Email = c.Email,
        Username = c.Email + '.{suffix}', CommunityNickname = (c.FirstName + '.' + c.LastName + '.{suffix}').left(40),
        TimeZoneSidKey = 'Europe/Paris', LocaleSidKey = 'fr_FR', EmailEncodingKey = 'UTF-8', LanguageLocaleKey = 'en_US');
    Database.DMLOptions dmo = new Database.DMLOptions(); dmo.EmailHeader.triggerUserEmail = false; u.setOptions(dmo);
    mk.add(u);
}}
insert mk; System.debug('OUT_usersCreated=' + mk.size());
""")
    log('licences and permission sets')
    out(o, f"""
List<User> us = [SELECT Id FROM User WHERE Contact.Name IN ('{names}') AND IsActive = true];
Set<Id> uid = new Map<Id, User>(us).keySet();
Set<String> haveL = new Set<String>(), haveP = new Set<String>();
for (PermissionSetLicenseAssign a : [SELECT AssigneeId, PermissionSetLicenseId FROM PermissionSetLicenseAssign WHERE AssigneeId IN :uid]) haveL.add(a.AssigneeId + '' + a.PermissionSetLicenseId);
for (PermissionSetAssignment a : [SELECT AssigneeId, PermissionSetId FROM PermissionSetAssignment WHERE AssigneeId IN :uid]) haveP.add(a.AssigneeId + '' + a.PermissionSetId);
List<PermissionSetLicenseAssign> la = new List<PermissionSetLicenseAssign>();
for (PermissionSetLicense l : [SELECT Id FROM PermissionSetLicense WHERE DeveloperName IN ('{psl}')])
    for (Id u : uid) if (!haveL.contains(u + '' + l.Id)) la.add(new PermissionSetLicenseAssign(AssigneeId = u, PermissionSetLicenseId = l.Id));
Database.SaveResult[] lr = Database.insert(la, false);
Integer lok = 0; for (Database.SaveResult r : lr) if (r.isSuccess()) lok++;
List<PermissionSetAssignment> pa = new List<PermissionSetAssignment>();
for (PermissionSet s : [SELECT Id FROM PermissionSet WHERE Name IN ('{ps}')])
    for (Id u : uid) if (!haveP.contains(u + '' + s.Id)) pa.add(new PermissionSetAssignment(AssigneeId = u, PermissionSetId = s.Id));
Database.SaveResult[] pr = Database.insert(pa, false);
Integer pok = 0; String firstErr = ''; for (Database.SaveResult r : pr) {{ if (r.isSuccess()) pok++; else if (firstErr == '') firstErr = r.getErrors()[0].getMessage(); }}
System.debug('OUT_access=' + us.size() + ' users, licences ' + lok + '/' + la.size() + ', permission sets ' + pok + '/' + pa.size() + (firstErr == '' ? '' : ' (e.g. ' + firstErr + ')'));
for (User u : [SELECT Username, Contact.Account.Name FROM User WHERE Id IN :uid ORDER BY Contact.Account.Name]) System.debug('OUT_user=' + u.Username + ' | ' + u.Contact.Account.Name);
""")


if __name__ == '__main__':
    run(Org(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else 'sfcom7')
