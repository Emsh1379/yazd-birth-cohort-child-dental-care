"""Each oral-health behaviour and caries/gingival outcomes and dental attendance: mutually adjusted models
(age, education, SES, gravidity, recruitment center), multiple imputation of covariates/behaviours (20 sets)."""
import pandas as pd, numpy as np, json, warnings
import statsmodels.api as sm, statsmodels.formula.api as smf
from statsmodels.imputation.mice import MICEData
from scipy import stats
warnings.filterwarnings('ignore')
d = pd.read_csv('out/jebdp_analytic.csv', dtype={'PID': str})
d['grav'] = d.gravidity.clip(1, 4); d['rural'] = (d.rural3 > 0).astype(float).where(d.rural3.notna())
V = ['D', 'M', 'F', 'DMFT', 'highneed', 'untreated', 'bleed', 'visit_preg', 'age', 'educ3', 'ses_q5', 'grav', 'center', 'brush3', 'floss3', 'sugar_occ', 'snack3', 'tea_gl', 'ssb_gl', 'hookah', 'bmi', 'rural', 'water']
X = d[V].copy()
for c in ['D', 'M', 'F', 'DMFT', 'highneed', 'untreated', 'bleed', 'visit_preg']: X[c + '_obs'] = X[c].notna()
imp = MICEData(X[V].rename(columns=str))
for c in ['D', 'M', 'F', 'DMFT', 'highneed', 'untreated', 'bleed', 'visit_preg']: imp.set_imputer(c, formula='age + educ3 + ses_q5 + grav')
sets = []
np.random.seed(2026)
imp.update_all(10)
for i in range(20):
    imp.update_all(3); s = imp.data.copy()
    for c in ['educ3', 'ses_q5', 'grav', 'brush3', 'floss3', 'snack3', 'hookah', 'center']: s[c] = s[c].round().clip(X[c].min(), X[c].max())
    sets.append(s)
def pool(fs, t):
    q = np.array([r.params[t] for r in fs]); u = np.array([r.bse[t] ** 2 for r in fs]); m = len(q)
    T = u.mean() + (1 + 1 / m) * q.var(ddof=1); se = np.sqrt(T); qb = q.mean()
    return [float(np.exp(qb)), float(np.exp(qb - 1.96 * se)), float(np.exp(qb + 1.96 * se)), float(2 * stats.norm.sf(abs(qb / se)))]
BEH = 'C(brush3, Treatment(2)) + C(floss3) + sugar_occ + C(snack3) + tea_gl + ssb_gl + hookah + water'
COV = 'age + C(educ3) + ses_q5 + C(grav) + C(center)'
terms = ['C(brush3, Treatment(2))[T.0.0]', 'C(brush3, Treatment(2))[T.1.0]', 'C(floss3)[T.1.0]', 'C(floss3)[T.2.0]', 'sugar_occ', 'C(snack3)[T.1.0]', 'C(snack3)[T.2.0]', 'tea_gl', 'ssb_gl', 'hookah', 'water']
OUT = {}
alpha = {}
for y in ['D', 'M', 'F', 'DMFT']:
    cc = d.dropna(subset=[y]); alpha[y] = smf.negativebinomial(f'{y} ~ age', cc).fit(disp=0).params['alpha']
for y, fam in [('D', 'nb'), ('M', 'nb'), ('F', 'nb'), ('DMFT', 'nb'), ('highneed', 'p'), ('untreated', 'p'), ('bleed', 'p'), ('visit_preg', 'p')]:
    fs = []
    for s in sets:
        s2 = s[X[y + '_obs'].values]   # outcome observed only
        if fam == 'p': s2 = s2.assign(**{y: s2[y].round().clip(0, 1)})
        fm = sm.families.NegativeBinomial(alpha=alpha[y]) if fam == 'nb' else sm.families.Poisson()
        fs.append(smf.glm(f'{y} ~ {BEH} + {COV}', s2, family=fm).fit(cov_type='HC0'))
    OUT[y] = {t: pool(fs, t) for t in terms} | {'_n': int(fs[0].nobs)}
    print(y, {t.replace('C(brush3, Treatment(2))', 'brush').replace('[T.', '=').replace(']', ''): np.round(v[:3], 2).tolist() for t, v in OUT[y].items() if t != '_n'})
json.dump(OUT, open('out/behaviour_outcomes.json', 'w'), indent=1)
