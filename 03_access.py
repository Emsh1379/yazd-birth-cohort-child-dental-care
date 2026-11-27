"""Care-use interpretation: maternal restorative care index (F/(D+F)) and treated/untreated decay as predictors of child
dental treatment by 5; mutually adjusted model; dental visits; attrition (IPW); complete-case sensitivity."""
import pandas as pd, numpy as np, warnings, json
import statsmodels.api as sm, statsmodels.formula.api as smf
from scipy import stats
warnings.filterwarnings('ignore')
sets = pd.read_pickle('out/imputed_sets.pkl')
def prep(d):
    d = d.copy()
    df_ = d.D + d.F
    d['care_idx'] = np.where(df_ > 0, d.F / df_.where(df_ > 0), np.nan)
    d['care4'] = d.care_idx * 4            # per 25 percentage points
    d['care_grp'] = np.select([df_ == 0, d.D == 0, d.F == 0], ['none', 'all_treated', 'all_untreated'], 'mixed')
    d['F_any'] = (d.F >= 1).astype(float)
    return d
sets = [prep(d) for d in sets]
def pool(fs, term):
    q = np.array([r.params[term] for r in fs]); u = np.array([r.bse[term] ** 2 for r in fs]); m = len(q)
    qb, W, B = q.mean(), u.mean(), q.var(ddof=1); T = W + (1 + 1 / m) * B
    r = (1 + 1 / m) * B / W; dfm = (m - 1) * (1 + 1 / r) ** 2 if r > 0 else 1e6; se = np.sqrt(T); t = stats.t.ppf(.975, dfm)
    return np.exp(qb), np.exp(qb - t * se), np.exp(qb + t * se), 2 * stats.t.sf(abs(qb / se), dfm)
def fitall(f, data=None, w=None, fam=sm.families.Poisson()):
    out = []
    for i, d in enumerate(data or sets):
        dd = d.dropna(subset=[c for c in d.columns if c in f])
        out.append(smf.glm(f, dd, family=fam, freq_weights=None if w is None else w[i].loc[dd.index]).fit(cov_type='HC0'))
    return out
G = 'age + C(ses_c) + C(educ_c) + C(grav_c)'
res = {}
def rep(name, f, terms, **k):
    fs = fitall(f, **k); res[name] = {t: pool(fs, t) for t in terms}
    for t in terms:
        rr, lo, hi, p = res[name][t]; print(f'{name:55s} {t:35s} {rr:.2f} ({lo:.2f}-{hi:.2f}) p={p:.4f}')
print('--- maternal restorative care (mothers with any caries experience, D+F>0)')
rep('care index per 25 pts (adj)', f'ctx5 ~ care4 + {G}', ['care4'])
rep('care index per 25 pts (crude)', 'ctx5 ~ care4', ['care4'])
rep('care group (ref all untreated)', f"ctx5 ~ C(care_grp, Treatment('all_untreated')) + {G}",
    ["C(care_grp, Treatment('all_untreated'))[T.mixed]", "C(care_grp, Treatment('all_untreated'))[T.all_treated]", "C(care_grp, Treatment('all_untreated'))[T.none]"])
rep('D and F mutually adjusted', f'ctx5 ~ D2 + F2 + M2 + {G}', ['D2', 'F2', 'M2'])
print('--- mutually adjusted model')
MUT = 'ctx5 ~ ses_trend + C(educ_c) + age + C(grav_c) + care4 + brush_m2 + bw500 + preterm + sweets_daily + brush3_yes + m_iron + sex'
rep('mutual (care4 among D+F>0)', MUT, ['ses_trend', 'C(educ_c)[T.2]', 'care4', 'brush_m2', 'bw500', 'preterm', 'sweets_daily', 'brush3_yes', 'm_iron', 'C(grav_c)[T.2]'])
MUT2 = 'ctx5 ~ ses_trend + C(educ_c) + age + C(grav_c) + D2 + F2 + brush_m2 + bw500 + preterm + sweets_daily + brush3_yes + m_iron + sex'
rep('mutual (D, F; all mothers)', MUT2, ['ses_trend', 'C(educ_c)[T.2]', 'D2', 'F2', 'brush_m2', 'bw500', 'sweets_daily', 'brush3_yes', 'C(grav_c)[T.2]'])
print('--- dental visit for a dental problem at 3, 4 or 5 years (visit_any)')
rep('visit: SES trend', 'visit_any ~ ses_trend + age', ['ses_trend'])
rep('visit: university', 'visit_any ~ C(educ_c) + age', ['C(educ_c)[T.2]'])
rep('visit: care index', f'visit_any ~ care4 + {G}', ['care4'])
rep('visit: D, F', f'visit_any ~ D2 + F2 + M2 + {G}', ['D2', 'F2'])
print('--- among children with a dental visit for a problem at 5 y: treatment received (need met)')
sub = [d[d.visit_any == 1] for d in sets]
print('n visited', len(sub[0]), 'treated', sub[0].ctx5.mean())
rep('treated | visited: SES trend', 'ctx5 ~ ses_trend + age', ['ses_trend'], data=sub)
rep('treated | visited: university', 'ctx5 ~ C(educ_c) + age', ['C(educ_c)[T.2]'], data=sub)
json.dump({k: {t: list(map(float, v)) for t, v in d.items()} for k, d in res.items()}, open('out/access_results.json', 'w'), indent=1)
