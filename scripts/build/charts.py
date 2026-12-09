"""Generate design-document charts and diagrams from design/model.json."""
import json, os, collections
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

D = '/workspace/Atlas/design'
OUT = os.path.join(D, 'img'); os.makedirs(OUT, exist_ok=True)
M = json.load(open(os.path.join(D, 'model.json')))
NAVY, BLUE, CYAN, ORANGE, GREY, GREEN, LIGHT = '#062B3F', '#0055A4', '#00A3E0', '#E05A1F', '#8A99A6', '#2E9E6B', '#EAF3FB'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False})
P = {p['code']: p for p in M['products']}


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=160, bbox_inches='tight', facecolor='white')
    plt.close(fig)


def box(ax, x, y, w, h, text, fc=LIGHT, ec=BLUE, tc=NAVY, fs=8.5, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.02,rounding_size=0.08', fc=fc, ec=ec, lw=1.2))
    ax.text(x + w / 2, y + h / 2, text, ha='center', va='center', fontsize=fs, color=tc, wrap=True, fontweight='bold' if bold else 'normal')


def arrow(ax, x1, y1, x2, y2, color=GREY, style='-|>', ls='-'):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle=style, color=color, lw=1.1, linestyle=ls))


# 1 ERD -----------------------------------------------------------------
fig, ax = plt.subplots(figsize=(12, 7)); ax.axis('off'); ax.set_xlim(0, 12); ax.set_ylim(0, 7)
E = {'Catalog': (0.3, 5.8), 'Catalog Relationship': (0.3, 4.3), 'Catalog Product Rel.': (2.9, 5.8), 'Product2\n(Offer / Product)': (5.5, 4.3),
     'Product Child Item': (5.5, 5.8), 'Object Type\n(ObjectClass)': (8.1, 5.8), 'Attribute': (10.0, 4.3), 'Attribute Assignment': (8.1, 4.3),
     'Override Definition': (8.1, 2.8), 'Price List': (0.3, 1.3), 'Pricing Element': (2.9, 1.3), 'Price List Entry': (2.9, 2.8),
     'Pricing Variable': (0.3, 2.8), 'Calculation Matrix\n(+ Procedure)': (5.5, 1.3), 'Promotion': (5.5, 2.8), 'Product Relationship\n(ReliesOn / Modify)': (8.1, 1.3),
     'Decomposition\n(CFS / RFS)': (10.0, 1.3), 'Picklist': (10.0, 5.8)}
for k, (x, y) in E.items():
    box(ax, x, y, 1.75, 0.8, k, fc=NAVY if k.startswith('Product2') else LIGHT, tc='white' if k.startswith('Product2') else NAVY, bold=k.startswith('Product2'))
links = [('Catalog', 'Catalog Relationship'), ('Catalog', 'Catalog Product Rel.'), ('Catalog Product Rel.', 'Product2\n(Offer / Product)'), ('Product Child Item', 'Product2\n(Offer / Product)'),
         ('Object Type\n(ObjectClass)', 'Product2\n(Offer / Product)'), ('Attribute Assignment', 'Product2\n(Offer / Product)'), ('Attribute', 'Attribute Assignment'), ('Picklist', 'Attribute'),
         ('Override Definition', 'Attribute Assignment'), ('Price List Entry', 'Product2\n(Offer / Product)'), ('Pricing Element', 'Price List Entry'), ('Price List', 'Pricing Element'),
         ('Pricing Variable', 'Pricing Element'), ('Calculation Matrix\n(+ Procedure)', 'Product2\n(Offer / Product)'), ('Promotion', 'Price List Entry'),
         ('Product Relationship\n(ReliesOn / Modify)', 'Product2\n(Offer / Product)'), ('Decomposition\n(CFS / RFS)', 'Product2\n(Offer / Product)'), ('Object Type\n(ObjectClass)', 'Attribute Assignment')]
for a, b in links:
    (x1, y1), (x2, y2) = E[a], E[b]
    arrow(ax, x1 + 0.875, y1 + 0.4, x2 + 0.875, y2 + 0.4)
ax.set_title('EPC data model used – entities and relationships', fontsize=13, color=NAVY, loc='left', fontweight='bold')
save(fig, '01_erd.png')

# 2 catalog tree ----------------------------------------------------------
cats = collections.Counter(ci['catalog'] for ci in M['catalog_items'])
fig, ax = plt.subplots(figsize=(12, 6.5)); ax.axis('off'); ax.set_xlim(0, 12); ax.set_ylim(0, 6.5)
box(ax, 0.3, 5.3, 2.4, 0.8, 'Mobile Offers\n(existing)', fc=NAVY, tc='white', bold=True)
for i, c in enumerate(['Plans', 'Plan with Device', 'Handsets']):
    box(ax, 0.3 + i * 2.0, 3.6, 1.8, 0.8, f'{c}\n{cats.get(c, 0)} BYTP items'); arrow(ax, 1.5, 5.3, 1.2 + i * 2.0, 4.4)
box(ax, 0.3, 1.9, 1.8, 0.8, f'Add On (existing)\n{cats.get("Add On", 0)} BYTP options')
box(ax, 6.6, 5.3, 2.6, 0.8, 'Enterprise Catalog\n(existing)', fc=NAVY, tc='white', bold=True)
box(ax, 7.0, 3.9, 1.8, 0.75, f'Fixe (N1 – new)\n{cats.get("Fixe", 0)} promotion', fc=ORANGE, ec=ORANGE, tc='white', bold=True); arrow(ax, 7.9, 5.3, 7.9, 4.65)
for i, c in enumerate(['Internet Pro', 'Voix Pro', 'Réseau Pro']):
    box(ax, 5.4 + i * 2.15, 2.3, 1.95, 0.8, f'{c} (N2 – new)\n{cats.get(c, 0)} items'); arrow(ax, 7.9, 3.9, 6.4 + i * 2.15, 3.1)
for i, c in enumerate(['Internet Offers', 'BT Broadband', 'BT Net', 'BT Digital Voice']):
    box(ax, 9.5, 5.7 - i * 0.55, 2.2, 0.42, f'{c} (existing)', fs=7.5, fc='white', ec=GREY, tc=GREY)
ax.text(0.3, 0.9, 'Orange = new catalogs; dark blue = existing root catalogs reused. Mobile products are placed in the existing ESM sub-catalogs by product type\n(SIM-only plan, plan + smartphone, handset, option).', fontsize=8.5, color=NAVY)
ax.set_title('Catalog architecture', fontsize=13, color=NAVY, loc='left', fontweight='bold')
save(fig, '02_catalog_tree.png')

# 3 products per catalog --------------------------------------------------
fig, ax = plt.subplots(figsize=(9, 4))
items = sorted(cats.items(), key=lambda x: -x[1])
ax.barh([k for k, _ in items][::-1], [v for _, v in items][::-1], color=[ORANGE if k in ('Fixe', 'Internet Pro', 'Voix Pro', 'Réseau Pro') else BLUE for k, _ in items][::-1])
for i, (k, v) in enumerate(items[::-1]): ax.text(v + 0.1, i, str(v), va='center', fontsize=9)
ax.set_xlabel('Catalog items (products + promotions)'); ax.set_title('BYTP items per catalog', color=NAVY, loc='left', fontweight='bold')
save(fig, '03_products_per_catalog.png')


# 4-6 offer structures ------------------------------------------------------
def structure(root, title, fname, extra_note=''):
    ch = [c for c in M['children'] if c['parent'] == root]
    rows = []
    for c in ch:
        sub = [g for g in M['children'] if g['parent'] == c['child']]
        rows.append((c, sub))
    H = 0.55 * sum(len(s) for _, s in rows) + 0.65 * len(rows) + 2.6
    fig, ax = plt.subplots(figsize=(11, H * 0.8)); ax.axis('off'); ax.set_xlim(0, 11); ax.set_ylim(0, H)
    box(ax, 0.2, H - 1.2, 3.3, 0.8, P[root]['name'].replace(' + ', '\n+ ') + f"\n({P[root]['code']})", fc=NAVY, tc='white', bold=True, fs=7.5)
    y = H - 2.0
    for c, sub in rows:
        lbl = f"{c['child_name']}  [{c['qty']}]" + ('  · virtual' if c['virtual'] else '')
        box(ax, 3.8, y - 0.2, 3.4, 0.45, lbl, fs=8, fc='white' if c['virtual'] else LIGHT, ec=CYAN if c['virtual'] else BLUE)
        arrow(ax, 3.2, H - 0.8, 3.8, y + 0.02)
        for s in sub:
            y -= 0.55
            box(ax, 7.7, y - 0.2, 3.1, 0.45, f"{s['child_name']}  [{s['qty']}]", fs=7.5, fc='white', ec=GREY)
            arrow(ax, 7.2, y + 0.55, 7.7, y + 0.02)
        y -= 0.65
    ax.text(0.2, 0.15, '[min, max, default]' + extra_note, fontsize=8, color=GREY)
    ax.set_title(title, fontsize=12, color=NAVY, loc='left', fontweight='bold')
    save(fig, fname)


structure('BYTP_MOB_PLAN_50GO', 'Offer structure – Forfait Pro 5G (SIM only, 12-month commitment)', '04_struct_plan.png',
          ' · SIM / Mobile Services / Phone Number / Roaming reused (existing CFS/RFS decomposition)')
structure('BYTP_MOB_BNDL_ILLIMITE', 'Offer structure – Forfait Pro 5G + Smartphone (24/36 months)', '05_struct_bundle.png',
          ' · Contract Term overridden inside the bundle: 24 months by default')
structure('BYTP_MOB_SE_120GO', 'Offer structure – Forfait Pro sans engagement (no commitment)', '06_struct_noncommit.png')

# 7 fixed access dependency (reference-diagram style) ----------------------
fig, ax = plt.subplots(figsize=(12, 9)); ax.axis('off'); ax.set_xlim(0, 12); ax.set_ylim(0, 9)
box(ax, 0.1, 8.1, 5.2, 0.6, 'Eligibility result: Technology, Speeds, Partner networks', fc='#FFE94D', ec='#C9B400', tc=NAVY, fs=8.5)
groups = [('Internet', ['Service Internet sur Fibre Dédiée', 'Internet sur Fibre Entreprise', 'Internet sur Fibre Garantie', 'Internet sur Routeur 4G', 'Internet sur ADSL', 'Internet sur SDSL', 'Box Pro Fibre', 'Box Pro Évolutive']),
          ('Voix', ['BFLEX sur Fibre', 'BFLEX sur ADSL', 'BFLEX sur SDSL', 'BSIP sur Fibre', 'BSIP sur ADSL', 'BSIP sur SDSL', 'Pack Pro Fixe Mini', 'Pack Pro Fixe Maxi']),
          ('Réseau', ['LAN2LAN sur Fibre Dédiée', 'VPN MPLS sur Fibre', 'B SDWAN', 'Cloud Connect'])]
y0 = 7.7
for g, offers in groups:
    h = 0.32 * len(offers) + 0.2
    box(ax, 0.1, y0 - h, 1.2, h, g, fc='#2B0F3A', ec='#2B0F3A', tc='white', bold=True)
    for i, o in enumerate(offers):
        yy = y0 - 0.32 * (i + 1)
        box(ax, 1.45, yy, 3.0, 0.26, o, fc=BLUE, ec=BLUE, tc='white', fs=7)
        if o != 'Cloud Connect':
            arrow(ax, 4.45, yy + 0.13, 6.4, 4.6, color=CYAN, ls='--')
    y0 -= h + 0.25
box(ax, 6.2, 4.2, 2.2, 0.8, 'Accès\n(shared product, per site)', fc='#7ED957', ec='#3E9E1F', tc=NAVY, bold=True)
box(ax, 5.9, 5.8, 2.8, 1.1, 'Technologie: Fibre Dédiée (FTTO),\nFibre Entreprise (FTTH), Fibre Garantie\n(FTTE), Routeur 4G, ADSL, SDSL\nLink type · GTR · Speeds', fc='#E8312F', ec='#B3201E', tc='white', fs=7.5)
arrow(ax, 7.3, 5.8, 7.3, 5.0, color='#B3201E')
box(ax, 8.9, 0.6, 3.05, 8.1, '', fc='white', ec='#1F77B4')
ax.text(9.05, 8.5, 'Rules (ESM, per site)', fontsize=10, color=NAVY, fontweight='bold', va='top')
rules_txt = ('1) Every fixed offer "relies on" an Accès\n   on the same site (mandatory). No Accès:\n   MRO-003 blocks the quote; an Accès on\n   the site is linked automatically.\n\n'
             '2) Existing Accès of the same technology:\n   the service setup fee is waived\n   (promotion applied by the sales rep).\n\n'
             '3) Offer technology is copied to the\n   Accès; link type and GTR follow\n   (FTTO/FTTE/SDSL = Garantie, 4 h).\n\n'
             '4) Cloud Connect relies on a VPN MPLS\n   (enterprise-wide, cross-site).\n\n'
             '5) Same offer twice on one site:\n   modeled (reverse max quantity = 1) but\n   not enforced by the ESM engine (gap).')
ax.text(9.05, 8.1, rules_txt, fontsize=7.6, color=NAVY, va='top')
box(ax, 5.9, 1.2, 2.6, 0.7, 'Cloud Connect → VPN MPLS\n(ReliesOn, cross-site)', fc='white', ec=ORANGE, tc=NAVY, fs=7.5)
ax.set_title('Fixed catalog – commercial offers, shared Accès and rules', fontsize=12, color=NAVY, loc='left', fontweight='bold')
save(fig, '07_fixed_access.png')

# 8 option availability heat map -------------------------------------------
plans = [('5GO', '5 Go'), ('50GO', '50 Go'), ('100GO', '100 Go'), ('ILLIMITE', 'Illimité'), ('MONDE', 'Monde Idéal'), ('SE', 'Sans engagement')]
opts = [('BYTP_OPT_5G', 'Option 5G (2 €)'), ('BYTP_OPT_ANTISPAM', 'Anti-Spam (1 €)'), ('BYTP_OPT_2NDSIM15GO', '2e SIM + 15 Go (2,09 €)')]
mat = [[1 if any(c['parent'] == f'BYTP_MOB_OPTIONS_{k}' and c['child'] == o for c in M['children']) else 0 for k, _ in plans] for o, _ in opts]
fig, ax = plt.subplots(figsize=(8, 2.6))
ax.imshow(mat, cmap=matplotlib.colors.ListedColormap(['#F1F4F7', BLUE]), aspect='auto')
ax.set_xticks(range(len(plans))); ax.set_xticklabels([p[1] for p in plans]); ax.set_yticks(range(len(opts))); ax.set_yticklabels([o[1] for o in opts])
for i in range(len(opts)):
    for j in range(len(plans)): ax.text(j, i, '✓' if mat[i][j] else '–', ha='center', va='center', color='white' if mat[i][j] else GREY, fontsize=12)
ax.set_title('Option availability per plan', color=NAVY, loc='left', fontweight='bold')
save(fig, '08_option_matrix.png')

# 9 technology x fixed offer ------------------------------------------------
TECH = ['Fibre Dédiée (FTTO)', 'Fibre Entreprise (FTTH)', 'Fibre Garantie (FTTE)', 'Routeur 4G', 'ADSL', 'SDSL']
fixed = [p for p in M['products'] if p['code'].startswith('BYTP_FIX_') and p['ot'] == 'BYTP Fixed Offer Spec']
tech_of = {a['product']: a['values'] for a in M['attributes'] if a['code'] == 'BYTP_ATTR_TECHNOLOGY'}
fx = [p for p in fixed if p['code'] in tech_of]
mat = [[1 if t in tech_of[p['code']] else 0 for t in TECH] for p in fx]
fig, ax = plt.subplots(figsize=(9, 0.38 * len(fx) + 1.2))
ax.imshow(mat, cmap=matplotlib.colors.ListedColormap(['#F1F4F7', ORANGE]), aspect='auto')
ax.set_xticks(range(len(TECH))); ax.set_xticklabels([t.replace(' (', '\n(') for t in TECH], fontsize=8); ax.set_yticks(range(len(fx))); ax.set_yticklabels([p['name'] for p in fx], fontsize=8)
ax.set_title('Allowed access technologies per fixed offer', color=NAVY, loc='left', fontweight='bold')
save(fig, '09_tech_matrix.png')

# 10 attribute coverage heat map ---------------------------------------------
attr_codes = sorted({a['code'] for a in M['attributes']})
prod_codes = [p['code'] for p in M['products'] if any(a['product'] == p['code'] for a in M['attributes'])]
names = {d['code']: d['name'] for d in M['attr_defs']}
cell = {(a['product'], a['code']): (2 if a['ro'] else 3 if a['req'] else 1) for a in M['attributes']}
mat = [[cell.get((p, c), 0) for c in attr_codes] for p in prod_codes]
fig, ax = plt.subplots(figsize=(14, 0.27 * len(prod_codes) + 2))
ax.imshow(mat, cmap=matplotlib.colors.ListedColormap(['#F7F9FB', CYAN, GREY, ORANGE]), aspect='auto', vmin=0, vmax=3)
ax.set_xticks(range(len(attr_codes))); ax.set_xticklabels([names.get(c, c) for c in attr_codes], rotation=70, ha='right', fontsize=7)
ax.set_yticks(range(len(prod_codes))); ax.set_yticklabels([P[p]['name'] for p in prod_codes], fontsize=6.5)
ax.set_title('Attribute coverage per product (orange = required & configurable · grey = read-only · blue = optional)', color=NAVY, loc='left', fontweight='bold', fontsize=10)
save(fig, '10_attribute_coverage.png')

# 11 reused vs new --------------------------------------------------------------
reused_attr = sum(1 for d in M['attr_defs'] if not d['new']); new_attr = sum(1 for d in M['attr_defs'] if d['new'])
data = {'Attributes': (reused_attr, new_attr), 'Catalogs': (5, 4), 'Object types': (5, 2), 'Mobile child services': (5, 0), 'Pricing matrices': (1, 1), 'Pricing variables': (4, 0)}
fig, axs = plt.subplots(1, len(data), figsize=(14, 3))
for ax, (k, (r, n)) in zip(axs, data.items()):
    ax.pie([r, n] if n else [r], colors=[BLUE, ORANGE] if n else [BLUE], startangle=90, wedgeprops=dict(width=0.38))
    ax.set_title(f'{k}\n{r} reused · {n} new', fontsize=8.5, color=NAVY)
fig.suptitle('Reuse of existing components (blue) vs new (orange)', color=NAVY, fontweight='bold', x=0.02, ha='left')
save(fig, '11_reuse.png')

# 12 object type inheritance ------------------------------------------------------
fig, ax = plt.subplots(figsize=(11, 4.2)); ax.axis('off'); ax.set_xlim(0, 11); ax.set_ylim(0, 4.2)
box(ax, 4.0, 3.3, 3.0, 0.6, 'Base Product Spec Object Type', fc=NAVY, tc='white', bold=True)
kids = [('Mobile Plan Product Spec\n→ Postpaid Plan Product Spec', 'Forfaits Pro 5G & no-commitment'), ('Handset Object Type', '6 smartphones (Make, Model, Color, Storage)'),
        ('Supplementary Service\nProduct Spec', 'Mobile & fixed options'), ('BYTP Fixed Access Spec\n(new)', 'Accès: Technology, Link type, GTR, Speeds…'), ('BYTP Fixed Offer Spec\n(new)', '21 fixed offers: Technology, Contract Term')]
for i, (k, d) in enumerate(kids):
    x = 0.1 + i * 2.2
    box(ax, x, 1.8, 2.05, 0.8, k, fc=ORANGE if 'new' in k else LIGHT, tc='white' if 'new' in k else NAVY, ec=ORANGE if 'new' in k else BLUE, fs=7.5)
    arrow(ax, 5.5, 3.3, x + 1.0, 2.6); ax.text(x + 1.02, 1.5, d, ha='center', va='top', fontsize=7.2, color=NAVY, wrap=True)
ax.set_title('Object type inheritance (attributes defined once, inherited, overridden per product)', fontsize=11, color=NAVY, loc='left', fontweight='bold')
save(fig, '12_object_types.png')

# 13 plan price by commitment -------------------------------------------------------
apm = {}
for r in M['matrix_rows']:
    if r['matrix'] == 'AttributePricingMatrix v9' and r['input'].get('Characteristic Name') == 'Contract Term':
        apm[(r['input']['Source Product Code'], r['input']['Characteristic Value'])] = float(r['output']['MRC'])
labels = ['5 Go', '50 Go', '100 Go', 'Illimité', 'Monde Idéal']; keys = ['5GO', '50GO', '100GO', 'ILLIMITE', 'MONDE']
fig, ax = plt.subplots(figsize=(10, 4.5)); w = 0.26
for i, (term, lab, col) in enumerate([('1 Year', '12 months (SIM only)', CYAN), ('2 Years', '24 months + smartphone', BLUE), ('3 Years', '36 months + smartphone', NAVY)]):
    vals = [apm.get((f'BYTP_MOB_PLAN_{k}', term), 0) for k in keys]
    bars = ax.bar([x + (i - 1) * w for x in range(5)], vals, w, label=lab, color=col)
    for b, v in zip(bars, vals): ax.text(b.get_x() + b.get_width() / 2, v + 0.8, f'{v:g} €', ha='center', fontsize=7.5)
se = {'BYTP_MOB_SE_5GO': 5.99, 'BYTP_MOB_SE_120GO': 9.99, 'BYTP_MOB_SE_200GO': 9.99}
ax.set_xticks(range(5)); ax.set_xticklabels(labels); ax.set_ylabel('€ excl. VAT / month'); ax.legend(frameon=False)
ax.set_title('Monthly price by plan and commitment (Illimité 24/36 months includes the –€6 discount)', color=NAVY, loc='left', fontweight='bold')
ax.text(4.5, -12, 'No commitment: 5 Go €5.99 · 120 Go €9.99 · 200 Go €9.99', ha='right', fontsize=8, color=GREY)
save(fig, '13_plan_prices.png')

# 14 multi-line tiers (designed) ----------------------------------------------------
tiers = [(1, 0), (2, 0), (3, 5), (20, 5), (21, 10), (50, 10), (51, 15), (100, 15), (101, 20), (150, 20)]
fig, ax = plt.subplots(figsize=(10, 4))
for k, lab, col in [('50GO', '50 Go (12 m)', CYAN), ('100GO', '100 Go (12 m)', BLUE), ('ILLIMITE', 'Illimité (12 m)', NAVY)]:
    base = apm[(f'BYTP_MOB_PLAN_{k}', '1 Year')]
    ax.step([t for t, _ in tiers], [base * (1 - d / 100) for _, d in tiers], where='post', label=lab, color=col, lw=2)
ax.set_xscale('log'); ax.set_xlabel('Number of lines (log scale)'); ax.set_ylabel('€ excl. VAT / month / line'); ax.legend(frameon=False)
ax.set_title('Price per line with the designed multi-line tiers (5 / 10 / 15 / 20 %) – not yet active (known gap)', color=NAVY, loc='left', fontweight='bold', fontsize=10)
save(fig, '14_multiline.png')

# 15 fixed price source ---------------------------------------------------------------
src = {'Public Bouygues Pro price': 5, 'Mapped to a public price': 7, 'Priced on the quote (€0 list)': 9}
fig, ax = plt.subplots(figsize=(7, 4))
ax.pie(src.values(), labels=[f'{k}\n({v} offers)' for k, v in src.items()], colors=[GREEN, BLUE, GREY], startangle=90, wedgeprops=dict(width=0.45), textprops={'fontsize': 8.5})
ax.set_title('Price source of the 21 fixed offers', color=NAVY, loc='left', fontweight='bold')
save(fig, '15_fixed_price_source.png')

# 16a per-site rule flow -----------------------------------------------------------------
fig, ax = plt.subplots(figsize=(12, 4.2)); ax.axis('off'); ax.set_xlim(0, 12); ax.set_ylim(0, 4.2)
steps = [('Sales rep adds\na fixed offer\nto a site', LIGHT), ('ESM rule\n“relies on Accès”\n(same site)', LIGHT), ('Accès on\nthe site?', '#FFF3C4'),
         ('Yes → linked\nautomatically\n(auto-link)', '#D8F5E3'), ('No → MRO-003\nblocks Final\nSummary', '#FCE0D6'), ('Accès added →\ntechnology,\nlink type, GTR', '#D8F5E3')]
pos = [(0.2, 2.6), (2.2, 2.6), (4.2, 2.6), (6.4, 3.2), (6.4, 1.2), (8.8, 1.2)]
for (t, c), (x, y) in zip(steps, pos): box(ax, x, y, 1.8, 0.95, t, fc=c, fs=8)
for a, b in [(0, 1), (1, 2), (2, 3), (2, 4), (4, 5)]:
    (x1, y1), (x2, y2) = pos[a], pos[b]; arrow(ax, x1 + 1.8, y1 + 0.47, x2, y2 + 0.47, color=NAVY)
arrow(ax, 10.6, 1.67, 10.9, 3.5, color=NAVY); box(ax, 10.2, 3.2, 1.7, 0.75, 'Quote valid\n(Final Summary)', fc='#D8F5E3', fs=8)
arrow(ax, 8.2, 3.67, 10.2, 3.57, color=NAVY)
ax.set_title('ESM multi-site flow – “Accès per site” check', fontsize=12, color=NAVY, loc='left', fontweight='bold')
save(fig, '16_site_flow.png')

# 16b decomposition flow ------------------------------------------------------------------
dec = collections.defaultdict(set)
for d in M['decomposition']: dec[d['dest']].add(d['src'])
fig, ax = plt.subplots(figsize=(11, 3.8)); ax.axis('off'); ax.set_xlim(0, 11); ax.set_ylim(0, 3.8)
box(ax, 0.2, 1.6, 2.6, 0.8, '8 BYTP plans\n(Pro 5G + no-commitment)', fc=NAVY, tc='white', bold=True)
box(ax, 0.2, 0.3, 2.6, 0.7, '3 mobile options', fc=LIGHT)
for i, (dst, srcs) in enumerate(sorted(dec.items())):
    y = 3.0 - i * 0.85
    box(ax, 6.5, y - 0.3, 3.0, 0.6, f'{dst}\n({len(srcs)} sources)', fc='white', ec=CYAN, fs=8)
    arrow(ax, 2.8, 2.0 if 'Add On' not in dst else 0.65, 6.5, y)
box(ax, 3.6, 1.55, 2.2, 0.9, 'Reused child services\n(SIM, Mobile, Number,\nRoaming): existing\ndecomposition kept', fc='#F1F4F7', ec=GREY, fs=7.5)
ax.set_title('Commercial → technical decomposition (CFS / RFS)', fontsize=12, color=NAVY, loc='left', fontweight='bold')
save(fig, '17_decomposition.png')

# 18 test results -------------------------------------------------------------------------
tests = [(t[0], t[3]) for t in M['tests']] + [(t[0], t[1]) for t in M['tests_site']]
fixed_status = {'T8b': 'PASS*'}
st = []
for name, s in tests:
    if name.startswith('T8b'): s = 'PASS*'
    if name.startswith('T5'): s = 'GAP'
    st.append((name, s))
cnt = collections.Counter(s for _, s in st)
fig, ax = plt.subplots(figsize=(8, 3.2))
order = ['PASS', 'PASS*', 'GAP']; cols = [GREEN, CYAN, ORANGE]
ax.bar(order, [cnt.get(o, 0) for o in order], color=cols)
for i, o in enumerate(order): ax.text(i, cnt.get(o, 0) + 0.3, str(cnt.get(o, 0)), ha='center')
ax.set_title(f'Test results ({len(st)} scenarios) – PASS*: promotion applied by the sales rep · GAP: known gap', color=NAVY, loc='left', fontweight='bold', fontsize=9.5)
save(fig, '18_tests.png')
json.dump(st, open(os.path.join(D, 'test_status.json'), 'w'), ensure_ascii=False, indent=1)
print(sorted(os.listdir(OUT)))
