"""Andersen behavioral model of health services use applied to children's dental care by age 5.
Sequential (block) modified Poisson models, 20 imputed data sets (verify/v03_models.py imputation), Rubin's rules:
  Model 1  predisposing (maternal age, multiparity, child sex) + enabling (maternal education, SES quintile, employment, rural residence)
  Model 2  + need proxies (maternal untreated decayed teeth, sweet foods/drinks at 12 months)
  Model 3  + health behaviours (child tooth-brushing at 3 years, maternal brushing twice a day, maternal dental visit in pregnancy)
Outcomes: dental visit for a dental problem by 5 years (all 870), treatment once seen (273 who visited), treatment by 5 years (870).
Andersen's equity criterion: access is inequitable when enabling (social) factors, not need, explain use.
Usage: python p01_andersen.py <project folder>"""
import sys, os, json, warnings
import numpy as np, pandas as pd
import statsmodels.api as sm, statsmodels.formula.api as smf
from scipy import stats
warnings.filterwarnings('ignore'); sys.stdout.reconfigure(encoding='utf-8')
PROJ = sys.argv[1]
A = pd.read_csv(os.path.join(PROJ, 'data', 'verify_analytic.csv'))
D = A[(A.valid5 == 1) & (A.twin.fillna(0) == 0)].reset_index(drop=True)
sets = pd.read_pickle(os.path.join(PROJ, 'data', 'verify_imputed_sets.pkl'))
def derive(d):
    d = d.copy()
    d['educ_c'] = d.educ3.clip(0, 2).round().astype(int); d['ses'] = d.ses_q5.clip(1, 5).round()
    d['age5'] = d.age / 5; d['multip'] = (d.gravidity >= 2).astype(float)
    d['D2'] = d.D / 2; d['sweets'] = d.sweets12_d
    d['brush3'] = (d.brush3n == 2).astype(float); d['mbrush2'] = (d.brush.round() == 2).astype(float)
    d['rural'] = (d.rural3.round() >= 1).astype(float)
    d['visit5'] = D.visit5.values; d['treat'] = d.ctx5
    return d
sets = [derive(d) for d in sets]
PRE = 'age5 + multip + sex'; ENA = 'C(educ_c) + ses + employed + rural'
NEED = 'D2 + sweets'; BEH = 'brush3 + mbrush2 + dentvisit'
MODELS = {'Model 1: predisposing + enabling': f'{PRE} + {ENA}', 'Model 2: + need': f'{PRE} + {ENA} + {NEED}',
          'Model 3: + health behaviours': f'{PRE} + {ENA} + {NEED} + {BEH}'}
TERMS = {'C(educ_c)[T.2]': 'University vs below-diploma education', 'C(educ_c)[T.1]': 'Diploma vs below-diploma education',
         'ses': 'SES, per quintile higher', 'employed': 'Employed outside the home', 'rural': 'Rural residence',
         'age5': 'Maternal age, per 5 years', 'multip': 'Multiparity', 'sex': 'Boy vs girl',
         'D2': 'Maternal untreated decayed teeth, per 2', 'sweets': 'Sweet foods/drinks at 12 months, per time/day',
         'brush3': 'Child tooth-brushing at 3 years', 'mbrush2': 'Maternal brushing twice a day or more', 'dentvisit': 'Maternal dental visit in pregnancy'}
def pool(fits, t):
    q = np.array([f.params[t] for f in fits]); u = np.array([f.bse[t] ** 2 for f in fits]); m = len(q)
    qb, W, B = q.mean(), u.mean(), q.var(ddof=1); T = W + (1 + 1 / m) * B; se = np.sqrt(T)
    r = (1 + 1 / m) * B / W; dfm = (m - 1) * (1 + 1 / r) ** 2 if r > 0 else 1e6; tq = stats.t.ppf(.975, dfm)
    return [float(np.exp(qb)), float(np.exp(qb - tq * se)), float(np.exp(qb + tq * se)), float(2 * stats.t.sf(abs(qb / se), dfm))]
rows = []
for oc, sub, olab in [('visit5', None, 'Dental visit by 5 years'), ('treat', 'visit', 'Treatment once seen'), ('treat', None, 'Treatment by 5 years')]:
    for mlab, rhs in MODELS.items():
        fits = []
        for d in sets:
            dd = d if sub is None else d[d.visit5 == 1]
            fits.append(smf.glm(f'{oc} ~ {rhs}', dd, family=sm.families.Poisson()).fit(cov_type='HC0'))
        for t, tl in TERMS.items():
            if t in fits[0].params.index:
                rows.append(dict(outcome=olab, model=mlab, term=t, label=tl, n=int(fits[0].nobs), est=pool(fits, t)))
R = pd.DataFrame(rows)
R[['rr', 'lo', 'hi', 'p']] = pd.DataFrame(R.est.tolist()); R = R.drop(columns='est')
R.to_csv(os.path.join(PROJ, 'results', 'andersen_models.csv'), index=False)
pd.set_option('display.width', 220)
for o in R.outcome.unique():
    t = R[R.outcome == o].assign(e=lambda x: x.apply(lambda r: f'{r.rr:.2f} ({r.lo:.2f}-{r.hi:.2f})', axis=1))
    print(f'\n=== {o} (n={t.n.iloc[0]})'); print(t.pivot_table(index='label', columns='model', values='e', aggfunc='first', sort=False).to_string())
