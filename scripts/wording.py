import re
RULES = [
 (r'multi-line discount matrix', 'multi-line volume pricing tiers'),
 (r'multi-line discount', 'multi-line volume pricing'),
 (r'promotions and discounts', 'promotions and volume pricing'),
 (r'8 % more discount', '8 % lower prices'),
 (r'8% extra discount', '8% lower prices'),
 (r'after discount', 'after the price adjustment'),
 (r'deal discount', 'profile price adjustment'),
 (r'Approves discounts', 'Approves profile price adjustments'),
 (r'approves discounts', 'approves profile price adjustments'),
 (r'approves the discounts', 'approves the profile price adjustments'),
 (r'Approve discounts', 'Approve profile price adjustments'),
 (r'\bDiscounts\b', 'Price adjustments'), (r'\bdiscounts\b', 'price adjustments'),
 (r'\bDiscount\b', 'Price adjustment'), (r'\bdiscount\b', 'price adjustment'),
 (r'profile price adjustment price adjustment', 'profile price adjustment'),
 (r'profile profile', 'profile'),
 (r'Upgrade package', 'Change package'),
]
def fix(t):
    for a, b in RULES: t = re.sub(a, b, t)
    return t
