"""Diet-quality objective - step 1: food groups, energy, sugar and diet-quality indices from the baseline FFQ,
merged with the Objective 1 analytic file (same women, outcomes, covariates, SES index and plain-water intake)."""
import numpy as np, pandas as pd, json
from items import ITEMS, LOAF, EDIP_W, GROUP_LABEL

W = pd.read_csv('data/ffq_wide_deidentified.csv.gz').set_index('PID')
T = pd.read_csv('data/ffq_times_wide_deidentified.csv.gz').set_index('PID')
IDS = list(ITEMS)
units = W[[f'i{i}' for i in IDS]].copy(); units.columns = IDS
times = T[[f't{i}' for i in IDS]].copy(); times.columns = IDS
n_ffq = len(units)
n_missing_items = units.isna().sum(1)

# 1. whole-loaf recording for breads -> palm-sized pieces (empirical loaf ratio)
for i, r in LOAF.items():
    units[i] = np.where(W[f'u{i}'] == 2, units[i] * r, units[i])
# 2. truncate implausible item values at the 99.5th percentile of each item (users and non-users)
cap = units.quantile(0.995)
units = units.clip(upper=cap, axis=1); times = times.clip(upper=times.quantile(0.995), axis=1)
# 3. missing single items -> 0 only if the woman answered >= 85% of items (standard FFQ rule); otherwise FFQ invalid
valid_ffq = n_missing_items <= 0.15 * len(IDS)
units = units.fillna(0); times = times.fillna(0)

meta = pd.DataFrame.from_dict(ITEMS, orient='index', columns=['name', 'unit', 'conf', 'group', 'serv', 'kcal', 'sugar', 'edip'])
serv = units * meta['serv']
G = pd.DataFrame(index=units.index)
for g in GROUP_LABEL:
    ids = meta.index[meta.group == g]
    G[g] = serv[ids].sum(1)
G['MEAT'] = G[['RMEAT', 'POUL', 'ORGAN', 'PMEAT']].sum(1)
G['RPMEAT'] = G[['RMEAT', 'PMEAT', 'ORGAN']].sum(1)
G['FV'] = G.FRU + G.VEG
G['NUTLEG'] = G.NUT + G.LEG
G['energy'] = (units * meta['kcal']).sum(1)
G['free_sugar_g'] = (units * meta['sugar']).sum(1)
SUGAR_IDS = [75, 76, 77, 78, 79, 80, 84, 85, 86, 89, 63]
G['sugar_occ'] = times[SUGAR_IDS].sum(1)                                     # sugar-containing intake occasions/day
G['sugar_occ_sticky'] = G.sugar_occ + times[[62, 64]].sum(1)                  # + dates and dried fruit
G['sweets_occ'] = times[[85, 86, 87]].sum(1)
G['dairy_milk'] = serv[26]; G['dairy_yog'] = serv[[28, 29]].sum(1); G['dairy_cheese'] = serv[27]
G['dairy_ca_mg'] = units[26] * 300 + units[28] * 300 + units[29] * 150 + units[27] * 200 + units[30] * 50

# 4. EDIP (Tabung 2016 weights; beer, wine, pizza, low-energy beverages and coffee not in this FFQ)
ed = pd.Series(0.0, index=units.index)
for k, w in EDIP_W.items():
    ids = meta.index[meta.edip == k]
    if len(ids):
        ed += serv[ids].sum(1) * w
G['EDIP_raw'] = ed / 1000

# 5. plant-based diet indices (Satija 2016), 18 groups scored by quintiles
HP = ['WG', 'FRU', 'VEG', 'NUT', 'LEG', 'VOIL', 'TEA']
LP = ['JUI', 'RG', 'POT', 'SSB', 'SWT', 'HFAT']
AN = ['AFAT', 'DAIRY', 'EGG', 'FISH', 'MEAT']
def q5(s):
    r = s.rank(method='average', pct=True)
    return np.ceil(r * 5).clip(1, 5)
Q = pd.DataFrame({g: q5(G[g]) for g in HP + LP + AN})
G['PDI'] = Q[HP + LP].sum(1) + (6 - Q[AN]).sum(1)
G['hPDI'] = Q[HP].sum(1) + (6 - Q[LP]).sum(1) + (6 - Q[AN]).sum(1)
G['uPDI'] = (6 - Q[HP]).sum(1) + Q[LP].sum(1) + (6 - Q[AN]).sum(1)

# 6. DASH score (Fung 2008), 8 components scored by quintiles (dairy fat content not recorded -> total dairy; sodium -> salt item)
D = pd.DataFrame({'fruit': q5(G.FRU + G.JUI), 'veg': q5(G.VEG), 'nutleg': q5(G.NUTLEG), 'wg': q5(G.WG), 'dairy': q5(G.DAIRY),
                  'sodium': 6 - q5(G.SALT), 'rpmeat': 6 - q5(G.RMEAT + G.PMEAT), 'ssb': 6 - q5(G.SSB)})
G['DASH'] = D.sum(1)

# 7. alternate Mediterranean diet score (Fung 2005) without alcohol (aMED-8); fat ratio = plant oils / (animal + hydrogenated fat)
def above(s): return (s > s.median()).astype(int)
def below(s): return (s < s.median()).astype(int)
fat_ratio = (G.VOIL + 0.01) / (G.AFAT + G.HFAT + 0.01)
A = pd.DataFrame({'veg': above(G.VEG), 'leg': above(G.LEG), 'fruit': above(G.FRU + G.JUI), 'nut': above(G.NUT), 'wg': above(G.WG),
                  'fish': above(G.FISH), 'fat': above(fat_ratio), 'rpmeat': below(G.RMEAT + G.PMEAT)})
G['aMED'] = A.sum(1)

# 8. data-driven dietary patterns: principal components of 20 energy-adjusted food groups, varimax rotation
PCG = ['WG', 'RG', 'POT', 'LEG', 'NUT', 'VEG', 'FRU', 'JUI', 'VOIL', 'HFAT', 'AFAT', 'TEA', 'SSB', 'SWT', 'DAIRY', 'EGG', 'FISH', 'RMEAT', 'PMEAT', 'POUL']
G['valid_ffq'] = valid_ffq
G['n_missing_items'] = n_missing_items
G = G.reset_index()

# ------------------------------------------------------------------ merge with Objective 1 analytic file
base = pd.read_csv('../obj1v2/out/analytic_obj1.csv')
fh = pd.read_csv('data/foodhabits_deidentified.csv')
fh = fh.apply(pd.to_numeric, errors='coerce'); fh['PID'] = fh.PID.astype('int64')
fh['meals_cat'] = fh.UsedNumberOfDailyMeals.map({5: 0, 1: 1, 2: 2, 3: 3, 4: 3})          # <3, 3, 4, >=5 meals/day
fh['salt_table'] = fh.AddSaltToYourFoods.map({2: 0, 3: 1, 1: 2})                           # never, sometimes, yes
fh['fried_4wk'] = fh.HowOftenEatFiredFood.map({1: 0, 2: 0, 3: 0, 4: 0, 5: 1, 6: 1})        # >= 4 times/week
fh['salty_food'] = fh.FoodTermsOfSalt.map({1: 0, 2: 1, 3: 2})
df = base.merge(G, on='PID', how='left').merge(fh[['PID', 'meals_cat', 'salt_table', 'fried_4wk', 'salty_food']], on='PID', how='left')

# energy plausibility: exclude log-energy beyond mean +/- 3 SD (FFQ women with valid FFQ)
le = np.log(df.energy.where(df.valid_ffq == True))
mu, sd = le.mean(), le.std()
df['energy_ok'] = (le > mu - 3 * sd) & (le < mu + 3 * sd)
df['has_ffq'] = df.valid_ffq == True
df['diet_ok'] = df.has_ffq & df.energy_ok
df['log_energy'] = np.log(df.energy)
df['energy1000'] = df.energy / 1000

# PCA patterns on energy-adjusted (residual method) food groups, women with plausible FFQ
from numpy.linalg import eigh
sub = df[df.diet_ok].copy()
X = pd.DataFrame(index=sub.index)
for g in PCG:
    y = np.log1p(sub[g]); b = np.polyfit(sub.log_energy, y, 1)
    X[g] = y - np.polyval(b, sub.log_energy)
Z = (X - X.mean()) / X.std()
C = np.corrcoef(Z.T.values); ev, evec = eigh(C); o = ev.argsort()[::-1]; ev, evec = ev[o], evec[:, o]
kept = 3
L = evec[:, :kept] * np.sqrt(ev[:kept])
def varimax(Phi, gamma=1.0, q=100, tol=1e-8):
    p, k = Phi.shape; R = np.eye(k); d = 0
    for _ in range(q):
        d_old = d; Lam = Phi @ R
        u, s, vh = np.linalg.svd(Phi.T @ (Lam ** 3 - (gamma / p) * Lam @ np.diag(np.diag(Lam.T @ Lam))))
        R = u @ vh; d = s.sum()
        if d_old != 0 and d / d_old < 1 + tol: break
    return Phi @ R
Lr = varimax(L)
for j in range(kept):                                       # orient each pattern so the largest loading is positive
    if Lr[np.abs(Lr[:, j]).argmax(), j] < 0: Lr[:, j] *= -1
load = pd.DataFrame(Lr, index=PCG, columns=[f'PC{j + 1}' for j in range(kept)])
scores = Z.values @ np.linalg.pinv(Lr).T                   # regression-type scores (approx.)
scores = (scores - scores.mean(0)) / scores.std(0)
for j in range(kept):
    df.loc[sub.index, f'PC{j + 1}'] = scores[:, j]
load.to_csv('out/pca_loadings.csv')
json.dump({'eigen': ev[:8].round(3).tolist(), 'var_expl': (ev[:kept] / ev.sum()).round(4).tolist()}, open('out/pca_info.json', 'w'))

# standardised scores (per SD) computed in the diet sample
df['EDIP'] = df.EDIP_raw
for v in ['hPDI', 'uPDI', 'PDI', 'DASH', 'aMED', 'EDIP', 'free_sugar_g', 'sugar_occ', 'FV', 'DAIRY', 'dairy_ca_mg', 'WG', 'RG', 'SSB', 'SWT', 'NUT', 'LEG',
          'RPMEAT', 'FISH', 'TEA', 'FRU', 'VEG', 'sugar_occ_sticky', 'PC1', 'PC2', 'PC3']:
    s = df.loc[df.diet_ok, v]
    df[v + '_z'] = (df[v] - s.mean()) / s.std()
    df[v + '_q4'] = np.nan
    df.loc[df.diet_ok, v + '_q4'] = pd.qcut(s.rank(method='first'), 4, labels=[1, 2, 3, 4]).astype(float)
df.to_csv('out/analytic_diet.csv', index=False)
meta.to_csv('out/ffq_items.csv')
flow = {'Women enrolled (Objective 1 file)': len(base), 'FFQ records': n_ffq, 'FFQ valid (>=85% items answered)': int(df.has_ffq.sum()),
        'Plausible energy (log energy within mean +/- 3 SD)': int(df.diet_ok.sum()),
        'Diet sample with valid DMFT': int((df.diet_ok & df.DMFT.notna()).sum()),
        'Diet sample with valid gum bleeding': int((df.diet_ok & df.bleed.notna()).sum()),
        'energy_mean': float(df.loc[df.diet_ok, 'energy'].mean()), 'energy_sd': float(df.loc[df.diet_ok, 'energy'].std()),
        'energy_cut': [float(np.exp(mu - 3 * sd)), float(np.exp(mu + 3 * sd))]}
json.dump(flow, open('out/flow_diet.json', 'w'), indent=1)
print(json.dumps(flow, indent=1))
print(load.round(2))
print(df.loc[df.diet_ok, ['energy', 'hPDI', 'uPDI', 'PDI', 'DASH', 'aMED', 'EDIP', 'free_sugar_g', 'sugar_occ', 'FV', 'DAIRY', 'WG', 'SSB', 'SWT', 'SALT', 'TEA']].describe().T.round(2))
print(df.loc[df.diet_ok, ['hPDI', 'uPDI', 'PDI', 'DASH', 'aMED', 'EDIP', 'free_sugar_g', 'sugar_occ', 'FV', 'DAIRY', 'water', 'ses_mca']].corr(method='spearman').round(2))
