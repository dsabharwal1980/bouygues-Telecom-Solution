"""Assign the Bouygues permission sets to a user (default: the running admin)."""
import sys
from sf import Org, log

ADMIN_SETS = ['BYTP_Demo_Access', 'BYTP_Portal_ESM_Access', 'BYTP_Account_Record_Types', 'BYTP_ESM_Record_Types']


def assign(o: Org, username=None, names=None):
    names = names or ADMIN_SETS
    u = o.q1(f"SELECT Id, Username FROM User WHERE Username = '{username}'") if username else \
        o.q1("SELECT Id, Username FROM User WHERE Profile.Name = 'System Administrator' "
             "AND IsActive = true ORDER BY CreatedDate LIMIT 1")
    done = []
    for n in names:
        ps = o.q1(f"SELECT Id FROM PermissionSet WHERE Name = '{n}' LIMIT 1")
        if not ps:
            log(f'  permission set {n} not found'); continue
        have = o.q1(f"SELECT Id FROM PermissionSetAssignment WHERE AssigneeId = '{u['Id']}' "
                    f"AND PermissionSetId = '{ps['Id']}' LIMIT 1")
        if have:
            done.append(f'{n} (already)'); continue
        o.create('PermissionSetAssignment', {'AssigneeId': u['Id'], 'PermissionSetId': ps['Id']})
        done.append(n)
    log(f"permission sets for {u['Username']}: " + ', '.join(done))
    return done


if __name__ == '__main__':
    o = Org(sys.argv[1] if len(sys.argv) > 1 else None)
    assign(o, sys.argv[2] if len(sys.argv) > 2 else None)
