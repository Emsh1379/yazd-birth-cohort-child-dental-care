"""Extra estimates for manuscript Tables 2-3: education/SES categories, maternal care pattern for treatment and for
pulp therapy/extraction; decomposition for SES as well as education using the 5-year visit question."""
import pandas as pd, numpy as np, json, warnings
import statsmodels.api as sm, statsmodels.formula.api as smf
from scipy import stats
warnings.filterwarnings('ignore')
sets = pd.read_pickle('out/imputed_sets.pkl')
A = pd.read_csv('out/child_analytic.csv', dtype={'PID': str}); D = A[(A.has5 == 1) & (A.twin.fillna(0) == 0)].reset_index(drop=True)
def prep(d):
    d = d.copy(); df_ = d.D + d.F
    d['care4'] = np.where(df_ > 0, 4 * d.F / df_.where(df_ > 0), np.nan)
    d['care_grp'] = np.select([df_ == 0, d.D == 0, d.F == 0], ['none', 'all_treated', 'all_untreated'], 'mixed')
    d['visit5'] = D.visit5.values; return d
sets = [prep(d) for d in sets]
def pool(fs, t):
    q = np.array([r.params[t] for r in fs]); u = np.array([r.bse[t] ** 2 for r in fs]); m = len(q)
    qb, W, B = q.mean(), u.mean(), q.var(ddof=1); T = W + (1 + 1 / m) * B; r = (1 + 1 / m) * B / W
    dfm = (m - 1) * (1 + 1 / r) ** 2 if r > 0 else 1e6; se = np.sqrt(T); tt = stats.t.ppf(.975, dfm)
    return [float(np.exp(qb)), float(np.exp(qb - tt * se)), float(np.exp(qb + tt * se)), float(2 * stats.t.sf(abs(qb / se), dfm))]
def est(f, terms, sub=None):
    fs = []
    for d in sets:
        dd = d if sub is None else d[sub(d)]
        dd = dd.dropna(subset=[c for c in ['care4'] if c in f])
        fs.append(smf.glm(f, dd, family=sm.families.Poisson()).fit(cov_type='HC0'))
    return {t: pool(fs, t) + [int(fs[0].nobs)] for t in terms}
G = 'age + C(ses_c) + C(educ_c) + C(grav_c)'
O = {}
for y in ['ctx5', 'pulp5']:
    O[y] = {}
    O[y]['educ'] = est(f'{y} ~ C(educ_c) + age', ['C(educ_c)[T.1]', 'C(educ_c)[T.2]'])
    O[y]['ses'] = est(f'{y} ~ C(ses_c) + age', [f'C(ses_c)[T.{k}]' for k in (2, 3, 4, 5)])
    O[y]['ses_trend'] = est(f'{y} ~ ses_trend + age', ['ses_trend'])
    O[y]['care_grp'] = est(f"{y} ~ C(care_grp, Treatment('all_untreated')) + {G}", [f"C(care_grp, Treatment('all_untreated'))[T.{k}]" for k in ('none', 'mixed', 'all_treated')])
    O[y]['care4'] = est(f'{y} ~ care4 + {G}', ['care4'])
    O[y]['DF'] = est(f'{y} ~ D2 + F2 + M2 + {G}', ['D2', 'F2', 'M2'])
# decomposition with the 5-year visit question
O['decomp'] = {}
for lab, f, t in [('univ', 'C(educ_c) + age', 'C(educ_c)[T.2]'), ('diploma', 'C(educ_c) + age', 'C(educ_c)[T.1]'), ('ses', 'ses_trend + age', 'ses_trend'),
                  ('care4', 'care4 + ' + G, 'care4'), ('D2', 'D2 + F2 + M2 + ' + G, 'D2')]:
    O['decomp'][lab] = {'visit': est(f'visit5 ~ {f}', [t])[t], 'treat_given_visit': est(f'ctx5 ~ {f}', [t], sub=lambda d: d.visit5 == 1)[t],
                        'treat': est(f'ctx5 ~ {f}', [t])[t]}
json.dump(O, open('out/tables23.json', 'w'), indent=1)
for k, v in O.items():
    for kk, vv in v.items():
        print(k, kk, {t: [round(x, 2) for x in r[:3]] + [round(r[3], 4), r[-1]] if isinstance(r, list) else {a: [round(x, 2) for x in b[:3]] for a, b in r.items()} for t, r in vv.items()})
