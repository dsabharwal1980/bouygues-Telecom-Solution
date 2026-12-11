"""Bouygues Telecom Entreprises demo – full installer, source org -> target org.

    python3 install.py <source-alias> <target-alias> <portal-username-suffix> [--from <stage>]

Every stage is idempotent (ids are tracked in reg_<target>.json), so a failed run can be resumed with --from.
Manual steps that remain (UI only, see README.md): publish + activate the agents in Agentforce Builder,
run Product Hierarchy Maintenance + Clear Managed Platform Cache in the CMT admin console, Messaging if licensed.
"""
import sys
from sf import Org, log
import metadata, permsets, catalog, catalog_fix, pricing_matrix, templates, customers, portal_users

STAGES = ['metadata', 'permsets', 'catalog', 'catalog_fix', 'pricing_matrix', 'templates', 'customers', 'site', 'portal_users']


def main():
    src, tgt, suffix = Org(sys.argv[1]), Org(sys.argv[2]), sys.argv[3]
    start = sys.argv[sys.argv.index('--from') + 1] if '--from' in sys.argv else STAGES[0]
    for st in STAGES[STAGES.index(start):]:
        log(f'===== stage {st}')
        if st == 'metadata':
            metadata.deploy(tgt, 1)
            metadata.deploy(tgt, 2)   # chat (needs Messaging; failures are reported, not fatal)
            metadata.deploy(tgt, 3)   # agents (authoring bundles; publish in Agentforce Builder)
        elif st == 'permsets':
            permsets.assign(tgt, None)
        elif st == 'site':
            metadata.deploy(tgt, 4)   # Bouygues Pro portal: profiles, network, experience site
        elif st == 'portal_users':
            portal_users.run(tgt, suffix)
        else:
            globals()[st].run(src, tgt)
    log('done – now do the manual steps listed in README.md, then run the journey (scripts/journey) to verify')


if __name__ == '__main__':
    main()
