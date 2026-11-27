"""Reconstructed item list of the maternal baseline food-frequency questionnaire (FFQ) of the Yazd PERSIAN Birth Cohort.

The export stores only FoodItemID 1-90 and a unit code. Item identities were reconstructed from the interviewers'
free-text comments, the household unit used for each item and the item order (see report, Table S1).
conf: 'high' = named in comments and unit consistent; 'moderate' = inferred from unit, order and comments;
      'low' = identity uncertain -> excluded from all food groups and indices (kept only in the energy estimate).

serv  : food-group servings per recorded unit (Iranian food-guide / USDA serving equivalents)
        grains 1 serving = 30 g bread or 1/2 cup cooked rice/pasta; vegetables 1 cup raw leafy or 1/2 cup other;
        fruit 1 medium fruit, 1/2 cup cut fruit or 1/4 cup dried; dairy 1 cup milk/yogurt or 45 g cheese;
        meat, fish, egg 1 oz-equivalent (30 g cooked meat = 1 matchbox-sized piece, 1 egg);
        legumes 1/2 cup cooked; nuts 1 oz (30 g); fats 1 tsp oil (5 g); sugars 1 tsp (4 g) sugar.
kcal  : energy per recorded unit (food-exchange values)
sugar : free sugar (g) per recorded unit (same conversions as Objective 1)
"""
# id: (English name, household unit, conf, food group, servings/unit, kcal/unit, free sugar g/unit, EDIP group)
ITEMS = {
 1: ('Lavash bread (thin flat bread)', 'palm-sized piece', 'moderate', 'RG', 0.25, 20, 0, 'refgrain'),
 2: ('Taftoon bread', 'palm-sized piece', 'moderate', 'RG', 1.0, 80, 0, 'refgrain'),
 3: ('Barbari bread', 'palm-sized piece', 'moderate', 'RG', 1.0, 80, 0, 'refgrain'),
 4: ('Sangak bread (whole-meal)', 'palm-sized piece', 'moderate', 'WG', 1.0, 80, 0, None),
 5: ('Other breads (baguette, barley bread)', 'piece', 'high', 'RG', 2.0, 160, 0, 'refgrain'),
 6: ('Rice (cooked)', 'serving spoon', 'high', 'RG', 1.0, 80, 0, 'refgrain'),
 7: ('Pasta / other cooked grain dish', 'serving spoon', 'moderate', 'RG', 1.0, 80, 0, 'refgrain'),
 8: ('Crackers / cereal snack (eaten as snack)', 'palm-sized piece', 'moderate', 'RG', 0.5, 40, 0, 'snack'),
 9: ('Local / homemade bread', 'palm-sized piece', 'moderate', 'RG', 1.0, 80, 0, 'refgrain'),
 10: ('Lentils', 'tablespoon', 'high', 'LEG', 0.125, 14, 0, None),
 11: ('Beans', 'tablespoon', 'high', 'LEG', 0.125, 14, 0, None),
 12: ('Split peas / other legumes', 'tablespoon', 'moderate', 'LEG', 0.125, 14, 0, None),
 13: ('Chickpeas / falafel', 'tablespoon', 'high', 'LEG', 0.125, 18, 0, None),
 14: ('Soy (soy chunks, roasted soy)', 'tablespoon', 'high', 'LEG', 0.125, 14, 0, None),
 15: ('Red meat (beef, lamb)', 'matchbox-sized piece', 'high', 'RMEAT', 1.0, 75, 0, 'redmeat'),
 16: ('Poultry', 'matchbox-sized piece', 'high', 'POUL', 1.0, 55, 0, None),
 17: ('Egg', 'number', 'high', 'EGG', 1.0, 75, 0, None),
 18: ('Fish', 'piece', 'moderate', 'FISH', 3.0, 165, 0, 'otherfish'),
 19: ('Canned tuna', 'tablespoon', 'moderate', 'FISH', 0.5, 20, 0, None),
 20: ('Hamburger', 'number', 'high', 'PMEAT', 2.0, 250, 0, 'procmeat'),
 21: ('Sausage / cold cuts', 'number', 'high', 'PMEAT', 1.5, 150, 0, 'procmeat'),
 22: ('Liver and other organ meat', 'matchbox-sized piece', 'high', 'ORGAN', 1.0, 50, 0, 'organmeat'),
 23: ('Tongue', 'number', 'high', 'ORGAN', 5.0, 600, 0, 'organmeat'),
 24: ('Brain', 'tablespoon', 'moderate', 'ORGAN', 0.5, 20, 0, 'organmeat'),
 25: ('Head-and-feet stew, tripe', 'plate', 'high', 'ORGAN', 3.0, 400, 0, 'organmeat'),
 26: ('Milk', 'glass', 'high', 'DAIRY', 1.0, 130, 0, None),
 27: ('Cheese', 'matchbox-sized piece', 'high', 'DAIRY', 0.67, 80, 0, None),
 28: ('Yogurt', 'glass/bowl', 'high', 'DAIRY', 1.0, 150, 0, None),
 29: ('Doogh / kefir (yogurt drink)', 'glass', 'high', 'DAIRY', 0.5, 60, 0, None),
 30: ('Kashk (whey) / curd', 'tablespoon', 'moderate', 'DAIRY', 0.25, 20, 0, None),
 31: ('Lettuce / leafy salad vegetables', 'glass or plate', 'high', 'VEG', 1.0, 10, 0, 'leafy'),
 32: ('Tomato', 'medium, number', 'high', 'VEG', 1.0, 25, 0, 'tomato'),
 33: ('Cucumber', 'medium, number', 'high', 'VEG', 1.0, 20, 0, 'otherveg'),
 34: ('Fresh herbs (sabzi khordan)', 'glass or plate', 'high', 'VEG', 1.0, 10, 0, 'leafy'),
 35: ('Cooked herbs / vegetables in dishes', 'tablespoon', 'moderate', 'VEG', 0.125, 4, 0, 'otherveg'),
 36: ('Squash / pumpkin', 'medium, number', 'high', 'VEG', 1.0, 25, 0, 'otherveg'),
 37: ('Eggplant', 'medium, number', 'moderate', 'VEG', 2.0, 50, 0, 'otherveg'),
 38: ('Celery / other raw vegetables', 'glass or plate', 'moderate', 'VEG', 1.0, 15, 0, 'otherveg'),
 39: ('Mushroom', 'tablespoon', 'high', 'VEG', 0.125, 3, 0, 'otherveg'),
 40: ('Carrot', 'medium, number', 'high', 'VEG', 0.75, 25, 0, 'darkyellow'),
 41: ('Garlic', 'clove', 'high', 'VEG', 0.03, 4, 0, None),
 42: ('Onion', 'medium, number', 'high', 'VEG', 1.0, 44, 0, 'otherveg'),
 43: ('Potato', 'medium, number', 'high', 'POT', 1.0, 130, 0, None),
 44: ('Cabbage', 'glass', 'high', 'VEG', 1.0, 20, 0, None),
 45: ('Other vegetables (green beans, peppers)', 'glass', 'low', None, 0, 25, 0, None),
 46: ('Apple', 'medium, number', 'high', 'FRU', 1.0, 60, 0, None),
 47: ('Pear', 'medium, number', 'moderate', 'FRU', 1.0, 60, 0, None),
 48: ('Citrus (orange, tangerine, lemon)', 'medium, number', 'high', 'FRU', 1.0, 60, 0, None),
 49: ('Grapes', 'bunch', 'high', 'FRU', 1.5, 90, 0, None),
 50: ('Watermelon', 'slice', 'moderate', 'FRU', 2.0, 90, 0, None),
 51: ('Melon', 'slice', 'moderate', 'FRU', 1.5, 60, 0, None),
 52: ('Cantaloupe / other melon', 'slice', 'moderate', 'FRU', 1.0, 50, 0, None),
 53: ('Peach / nectarine', 'medium, number', 'moderate', 'FRU', 1.0, 60, 0, None),
 54: ('Apricot', 'medium, number', 'moderate', 'FRU', 0.33, 17, 0, None),
 55: ('Cherries / sour cherries', 'plate', 'high', 'FRU', 1.5, 90, 0, None),
 56: ('Banana / other year-round fruit', 'medium, number', 'moderate', 'FRU', 1.0, 90, 0, None),
 57: ('Green plum / plum', 'number', 'high', 'FRU', 0.25, 15, 0, None),
 58: ('Kiwi / other fruit', 'medium, number', 'low', None, 0, 60, 0, None),
 59: ('Pomegranate', 'medium, number', 'high', 'FRU', 2.0, 120, 0, None),
 60: ('Persimmon / frozen fruit', 'medium, number', 'moderate', 'FRU', 1.0, 70, 0, None),
 61: ('Mulberries / berries', 'plate', 'high', 'FRU', 1.5, 60, 0, None),
 62: ('Dates', 'number', 'high', 'FRU', 0.2, 20, 0, None),
 63: ('Fruit juice', 'glass', 'high', 'JUI', 1.0, 110, 22, 'juice'),
 64: ('Dried fruit (figs, raisins)', 'tablespoon', 'high', 'FRU', 0.25, 30, 0, None),
 65: ('Nuts (pistachios, almonds, hazelnuts)', 'number', 'moderate', 'NUT', 1 / 30, 5, 0, None),
 66: ('Walnuts', 'number (kernel)', 'high', 'NUT', 0.17, 26, 0, None),
 67: ('Seeds (roasted melon and sunflower seeds)', 'tablespoon', 'high', 'NUT', 0.27, 50, 0, None),
 68: ('Olives', 'number', 'high', 'VOIL', 0.1, 5, 0, None),
 69: ('Hydrogenated / semi-solid vegetable fat', 'tablespoon', 'high', 'HFAT', 3.0, 120, 0, None),
 70: ('Liquid vegetable oil (incl. olive oil)', 'tablespoon', 'high', 'VOIL', 3.0, 120, 0, None),
 71: ('Butter / animal fat', 'dessert spoon', 'high', 'AFAT', 1.4, 50, 0, None),
 72: ('Cream / clotted cream', 'dessert spoon', 'high', 'AFAT', 0.7, 30, 0, None),
 73: ('Ardeh (sesame paste) / halva-ardeh', 'tablespoon', 'moderate', 'NUT', 0.5, 90, 0, None),
 74: ('Unidentified item 74', 'number', 'low', None, 0, 100, 0, None),
 75: ('Sugar cubes', 'cube', 'high', 'SWT', 1.0, 16, 4, None),
 76: ('Granulated sugar', 'teaspoon', 'high', 'SWT', 1.0, 16, 4, None),
 77: ('Jam', 'dessert spoon', 'high', 'SWT', 2.0, 25, 8, None),
 78: ('Honey', 'dessert spoon', 'high', 'SWT', 2.0, 30, 8, None),
 79: ('Grape molasses (shireh)', 'tablespoon', 'high', 'SWT', 2.75, 55, 11, None),
 80: ('Rock candy (nabat)', 'lump', 'high', 'SWT', 1.0, 16, 4, None),
 81: ('Unidentified item 81', 'bowl', 'low', None, 0, 100, 0, None),
 82: ('Unidentified item 82', 'number', 'low', None, 0, 100, 0, None),
 83: ('Tea', 'glass', 'high', 'TEA', 1.0, 0, 0, 'tea'),
 84: ('Soft drinks (cola, non-alcoholic malt beverage)', 'glass', 'high', 'SSB', 1.0, 100, 25, 'hieb'),
 85: ('Pastries, cakes and biscuits', 'number', 'high', 'SWT', 2.5, 100, 10, None),
 86: ('Chocolate / cocoa products', 'number', 'high', 'SWT', 2.25, 100, 9, None),
 87: ('Potato chips and puffed snacks', 'packet', 'high', 'POT', 1.0, 160, 0, 'snack'),
 88: ('Salt', 'teaspoon', 'high', 'SALT', 1.0, 0, 0, None),
 89: ('Flavoured milk', 'glass', 'high', 'SSB', 1.0, 180, 12, None),
 90: ('Unidentified item 90', 'glass', 'low', None, 0, 50, 0, None),
}
# empirical ratio (mean units/day among users recording a palm-sized piece vs a whole loaf): whole loaf -> palms
LOAF = {1: 4.6, 2: 6.6, 3: 7.4, 4: 9.3, 9: 6.0}
# second unit for leafy vegetables / herbs: plate (unit 11) vs glass (unit 10) -> treated as 1 serving each (same median use)

GROUP_LABEL = {
 'WG': 'Whole grains (sangak bread)', 'RG': 'Refined grains', 'POT': 'Potatoes and chips', 'LEG': 'Legumes',
 'NUT': 'Nuts and seeds', 'VEG': 'Vegetables (excluding potatoes)', 'FRU': 'Whole fruit (incl. dried fruit, dates)',
 'JUI': 'Fruit juice', 'VOIL': 'Vegetable oils and olives', 'HFAT': 'Hydrogenated vegetable fat', 'AFAT': 'Animal fat (butter, cream)',
 'TEA': 'Tea', 'SSB': 'Sugar-sweetened beverages', 'SWT': 'Sugar, sweets and desserts', 'DAIRY': 'Dairy', 'EGG': 'Eggs',
 'FISH': 'Fish', 'RMEAT': 'Red meat', 'PMEAT': 'Processed meat', 'ORGAN': 'Organ meat', 'POUL': 'Poultry', 'SALT': 'Salt',
}
GROUP_UNIT = {'VOIL': 'tsp-eq', 'HFAT': 'tsp-eq', 'AFAT': 'tsp-eq', 'SWT': 'tsp sugar-eq', 'SALT': 'tsp', 'TEA': 'glass', 'SSB': 'glass'}

# EDIP weights, Tabung et al. J Nutr 2016;146:1560-70 (regression coefficients x 10^-4, per serving/day)
EDIP_W = {'procmeat': 165.03, 'redmeat': 140.19, 'organmeat': 144.61, 'otherfish': 252.45, 'otherveg': 136.14,
          'refgrain': 81.21, 'hieb': 156.85, 'lowenergybev': 94.77, 'tomato': 167.92, 'beer': -136.99, 'wine': -249.70,
          'tea': -42.25, 'coffee': -83.18, 'darkyellow': -165.37, 'leafy': -190.29, 'snack': -45.08, 'juice': -58.95, 'pizza': -1175.21}
