from lib import *
# Option 5G carries the 5G network characteristic
assign('BYTP_OPT_5G', 'BYTP_ATTR_NETWORK', value='5G', allowed=['5G'], readonly=True, seq=10)
# bundle: 24/36 months only (1 Year selected -> constrained, set to 2 Years)
for k, label in [('5GO', '5 Go'), ('50GO', '50 Go'), ('100GO', '100 Go'), ('ILLIMITE', 'Illimité'), ('MONDE', 'Monde Idéal')]:
    b = f'BYTP_MOB_BNDL_{k}'
    name = f'Forfait {label} + Smartphone - engagement 24/36 mois'
    act = {'VEPC_ATTR_CONTRACT_TERM': {'actionsList': [{'action': 'CONSTRAIN', 'value': '1 Year', 'actionType': 'exclude'},
                                                       {'action': 'ASSIGN', 'value': '2 Years'}], 'index': 0}}
    r = prel(name, b, 'Modify Attributes', context='Bundle', action=act)
    config_rule(name, f'Avec smartphone, la durée d\'engagement est 24 ou 36 mois (Forfait {label})', r, [(CT_FIELD, '1 Year')])
# 2nd SIM relies on Illimité plan
prel('Option 2e SIM + 15 Go relies on Forfait Pro 5G Illimité', 'BYTP_OPT_2NDSIM15GO', 'ReliesOn', related='BYTP_MOB_PLAN_ILLIMITE',
     esm={'ESM_MRO_IsMandatory__c': 'Yes', 'ESM_MRO_Direction__c': 'Parent→Child', 'ESM_MRO_EnforcementStage__c': 'Final Summary', 'ESM_MRO_AllowCrossRecipient__c': False})
prel('Option 5G relies on Forfait Pro 5G 5 Go/50 Go', 'BYTP_OPT_5G', 'ReliesOn', related='BYTP_MOB_PLAN_50GO',
     esm={'ESM_MRO_IsMandatory__c': 'No', 'ESM_MRO_Direction__c': 'Parent→Child', 'ESM_MRO_EnforcementStage__c': 'Final Summary', 'ESM_MRO_AllowCrossRecipient__c': False}) if False else None
print('B9 done')
