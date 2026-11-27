"""Added exposures: child sugary food/drink frequency at 4 and 5 years (FFQ), maternal vitamin D across the whole pregnancy."""
import pandas as pd, numpy as np, json, warnings
import statsmodels.api as sm, statsmodels.formula.api as smf
from scipy import stats
warnings.filterwarnings('ignore')
def perday(k):
    d = pd.read_csv(f'parts/{k}.csv', dtype=str)
    for c in ['FoodItemID', 'UsedQty_InDay', 'UsedQty_InWeek', 'UsedQty_InMonth', 'NerverUsed']: d[c] = pd.to_numeric(d[c], errors='coerce')
    d['pd'] = d.UsedQty_InDay.fillna(d.UsedQty_InWeek / 7).fillna(d.UsedQty_InMonth / 30)
    d.loc[d.NerverUsed == 1, 'pd'] = 0
    d['pd'] = d.pd.clip(upper=10)
    return d
SUG = {'ffq48': [2, 5, 7, 13, 93, 94, 95, 96, 97, 98, 99, 100, 101, 102, 104, 105, 106, 107],   # flavoured milk, juice, soda, ice cream, compote, honey, jam, sugar, sweets, chocolate, jelly, syrups, halva, spread
       'ffq60': [2, 4, 6, 10, 45, 46, 47, 48, 49]}                                             # flavoured milk, juice, soda, ice cream, honey, jam, sugar/candy, biscuit/cake, chocolate
DRINK = {'ffq48': [2, 5, 7], 'ffq60': [2, 4, 6]}
out = []
for k, age in [('ffq48', 4), ('ffq60', 5)]:
    d = perday(k)
    ok = d.groupby('PID').pd.count() >= 0.8 * d.FoodItemID.nunique() * 0 + 10   # child answered at least 10 items
    s = d[d.FoodItemID.isin(SUG[k])].groupby('PID').pd.sum().rename(f'sug{age}')
    dr = d[d.FoodItemID.isin(DRINK[k])].groupby('PID').pd.sum().rename(f'sugdrink{age}')
    out += [s[ok.reindex(s.index).fillna(False)], dr[ok.reindex(dr.index).fillna(False)]]
F = pd.concat(out, axis=1).reset_index().rename(columns={'index': 'PID'}); F['PID'] = F.PID.astype(str)
# maternal vitamin D months 1-9
vd = []
for k, ms in [('Mother1st_Nutrition_Supplements', [1, 2, 3]), ('Mother2st_Nutrition_Supplements', [4, 5, 6]), ('Mother3st_Nutrition_Supplements', [7, 8, 9])]:
    s = pd.read_pickle(f'parts/{k}.pkl').replace({'nan': np.nan})
    cols = [f'DVitUsedTimeInMonth{m}OfPregnancy' for m in ms]
    v = s[cols].apply(pd.to_numeric, errors='coerce')
    vd.append(pd.DataFrame({'PID': s.PID.astype(str), f'vd{ms[0]}': (v > 0).sum(axis=1).where(v.notna().any(axis=1))}))
V = vd[0].merge(vd[1], on='PID', how='outer').merge(vd[2], on='PID', how='outer')
V['vd_months'] = V[['vd1', 'vd4', 'vd7']].sum(axis=1, min_count=2)        # months of use, needs >=2 of 3 trimester forms
V['vd_preg_any'] = (V.vd_months > 0).astype(float).where(V.vd_months.notna())
V['vd_preg_3m'] = (V.vd_months >= 3).astype(float).where(V.vd_months.notna())
# align with the imputed sets
A = pd.read_csv('out/child_analytic.csv', dtype={'PID': str})
D = A[(A.has5 == 1) & (A.twin.fillna(0) == 0)].reset_index(drop=True)
add = D[['PID']].merge(F, on='PID', how='left').merge(V[['PID', 'vd_months', 'vd_preg_any', 'vd_preg_3m']], on='PID', how='left')
print('child FFQ 4y n', add.sug4.notna().sum(), '5y n', add.sug5.notna().sum(), '| vit D pregnancy n', add.vd_preg_any.notna().sum(), 'any use', add.vd_preg_any.mean().round(3))
print(add[['sug4', 'sug5', 'sugdrink4', 'sugdrink5', 'vd_months']].describe().round(2).T)
sets = pd.read_pickle('out/imputed_sets.pkl')
def pool(fs, term):
    q = np.array([r.params[term] for r in fs]); u = np.array([r.bse[term] ** 2 for r in fs]); m = len(q)
    qb, W, B = q.mean(), u.mean(), q.var(ddof=1); T = W + (1 + 1 / m) * B; r = (1 + 1 / m) * B / W
    dfm = (m - 1) * (1 + 1 / r) ** 2 if r > 0 else 1e6; se = np.sqrt(T); t = stats.t.ppf(.975, dfm)
    return np.exp(qb), np.exp(qb - t * se), np.exp(qb + t * se), 2 * stats.t.sf(abs(qb / se), dfm)
G = 'age + C(ses_c) + C(educ_c) + C(grav_c)'
res = {}
for lab, var, f, outc in [
    ('Child sugary foods/drinks at 4 y, per time/day', 'sug4', G + ' + dmft5 + sex + brush', 'ctx5'),
    ('Child sugary foods/drinks at 5 y, per time/day', 'sug5', G + ' + dmft5 + sex + brush', 'ctx5'),
    ('Child sugary drinks at 4 y, per time/day', 'sugdrink4', G + ' + dmft5 + sex + brush', 'ctx5'),
    ('Child sugary drinks at 5 y, per time/day', 'sugdrink5', G + ' + dmft5 + sex + brush', 'ctx5'),
    ('Maternal vitamin D any time in pregnancy', 'vd_preg_any', G + ' + bmi + dentvisit', 'ctx5'),
    ('Maternal vitamin D >=3 months of pregnancy', 'vd_preg_3m', G + ' + bmi + dentvisit', 'ctx5'),
    ('Child sugary foods/drinks at 4 y -> dental visit', 'sug4', G + ' + dmft5 + sex + brush', 'visit_any'),
    ('Child sugary foods/drinks at 4 y -> pulp/extraction', 'sug4', G + ' + dmft5 + sex + brush', 'pulp5')]:
    fs = []
    for d in sets:
        dd = d.copy(); dd[var] = add[var].values; dd = dd.dropna(subset=[var, outc])
        fs.append(smf.glm(f'{outc} ~ {var} + {f}', dd, family=sm.families.Poisson()).fit(cov_type='HC0'))
    rr, lo, hi, p = pool(fs, var); res[lab] = [rr, lo, hi, p, int(fs[0].nobs)]
    print(f'{lab:55s} n={int(fs[0].nobs):4d}  RR {rr:.2f} ({lo:.2f}-{hi:.2f}) p={p:.3f}')
# does the sugar association change by SES? (interaction, 4 y)
fs = []
for d in sets:
    dd = d.copy(); dd['sug4'] = add.sug4.values; dd = dd.dropna(subset=['sug4'])
    dd['hiSES'] = (dd.ses_c >= 4).astype(float)
    fs.append(smf.glm('ctx5 ~ sug4 * hiSES + age + C(educ_c) + C(grav_c) + dmft5 + sex', dd, family=sm.families.Poisson()).fit(cov_type='HC0'))
print('sugar x high SES interaction', [round(x, 3) for x in pool(fs, 'sug4:hiSES')])
for lab, cond in [('sugar 4y, SES Q1-3', 0), ('sugar 4y, SES Q4-5', 1)]:
    fs = []
    for d in sets:
        dd = d.copy(); dd['sug4'] = add.sug4.values; dd = dd.dropna(subset=['sug4']); dd = dd[(dd.ses_c >= 4).astype(int) == cond]
        fs.append(smf.glm('ctx5 ~ sug4 + age + C(educ_c) + C(grav_c) + dmft5 + sex', dd, family=sm.families.Poisson()).fit(cov_type='HC0'))
    rr, lo, hi, p = pool(fs, 'sug4'); res[lab] = [rr, lo, hi, p, int(fs[0].nobs)]; print(f'{lab:55s} n={int(fs[0].nobs)} RR {rr:.2f} ({lo:.2f}-{hi:.2f}) p={p:.3f}')
json.dump(res, open('out/extra_results.json', 'w'), indent=1)
add.to_csv('out/extra_exposures.csv', index=False)
