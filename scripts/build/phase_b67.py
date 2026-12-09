from lib import *
# B6 promotion Illimité -6 €/month for life (valid until 31/12/26)
promotion('BYTP_PROMO_ILLIMITE_6', 'Remise Illimité -6 € HT/mois',
          'Forfait Pro 5G Illimité avec smartphone : remise commerciale de -6 € HT/mois sur toute la durée de vie du forfait. Offre valable jusqu\'au 31/12/26.',
          end='2026-12-31T23:59:59.000+0000')
it = promo_item('BYTP_PROMO_ILLIMITE_6', 'BYTP_MOB_BNDL_ILLIMITE')
price('BYTP_MOB_PLAN_ILLIMITE', 6.0, 'REC_MNTH_STD_PRC_ADJ_ABS', offer='BYTP_MOB_BNDL_ILLIMITE', promo=REG['PROMO:BYTP_PROMO_ILLIMITE_6'],
      promo_item=it, adjust=True, display='-6 € HT/mois')
print('B6 done')
# B7 catalog placement
K = ['5GO', '50GO', '100GO', 'ILLIMITE', 'MONDE']
for i, k in enumerate(K):
    cpr('Plans', f'BYTP_MOB_PLAN_{k}', 100 + i * 10)
    cpr('Plan with Device', f'BYTP_MOB_BNDL_{k}', 100 + i * 10)
for i, k in enumerate(['5GO', '120GO', '200GO']):
    cpr('Plans', f'BYTP_MOB_SE_{k}', 200 + i * 10, end='2026-12-20T23:59:59.000+0000')
cpr('Plan with Device', promo_code='BYTP_PROMO_ILLIMITE_6', seq=200, name='Remise Illimité -6 € HT/mois')
for i, c in enumerate(['BYTP_HS_IPHONE18PRO', 'BYTP_HS_IPHONE17PRO', 'BYTP_HS_IPHONE17', 'BYTP_HS_GS26EE', 'BYTP_HS_GS25ULTRA', 'BYTP_HS_PIXEL10A']):
    cpr('Handsets', c, 100 + i * 10)
for i, c in enumerate(['BYTP_OPT_5G', 'BYTP_OPT_ANTISPAM', 'BYTP_OPT_2NDSIM15GO']):
    cpr('Add On', c, 100 + i * 10)
print('B7 done')
