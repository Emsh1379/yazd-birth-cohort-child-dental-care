"""Risk factors for the number of dental treatment types by age 5 (0-3: extraction, filling, pulp therapy).

Main model   : Poisson regression, log link, robust (HC0) SE -> mean ratio (MR) of the treatment count.
Sensitivity  : negative binomial (NB2); proportional-odds ordinal logistic (OR); complete cases;
               + centre and rural-life adjustment; inverse-probability-of-follow-up weights.
Decomposition: hurdle split -> (a) ever visited a dentist for a dental problem (modified Poisson, RR, all children)
               and (b) treatment count among children who visited (Poisson MR).
Missing data : MICE with predictive mean matching, 20 imputed sets, Rubin's rules.
Multiplicity : Benjamini-Hochberg FDR across the primary exposure family.

Usage: python 02_analysis.py <project folder>
"""
import sys, os, json, warnings
import numpy as np, pandas as pd
import statsmodels.api as sm, statsmodels.formula.api as smf
from statsmodels.imputation.mice import MICEData
from statsmodels.miscmodels.ordinal_model import OrderedModel
from statsmodels.stats.multitest import multipletests
from scipy import stats
warnings.filterwarnings('ignore')
PROJ = sys.argv[1]; R_ = os.path.join(PROJ, 'results'); os.makedirs(R_, exist_ok=True)
log = open(os.path.join(R_, 'log_analysis.txt'), 'w', encoding='utf-8')
def say(*a):
    s = ' '.join(str(x) for x in a); print(s); log.write(s + '\n'); log.flush()

A = pd.read_csv(os.path.join(PROJ, 'data', 'child_analytic.csv'))
D = A[(A.valid5 == 1) & (A.twin.fillna(0) == 0)].copy().reset_index(drop=True)
say('Analytic sample (singletons, valid 5-year dental answer):', len(D))

# ------------------------------------------------------------------ descriptives
desc = {'n': len(D), 'dist': D.ntx5.value_counts().sort_index().astype(int).to_dict(),
        'mean': D.ntx5.mean(), 'var': D.ntx5.var(), 'any': D.ctx5.mean(), 'visit': D.visit5.mean(),
        'fill': D.tx_fill.mean(), 'ext': D.tx_ext.mean(), 'endo': D.tx_endo.mean(), 'seal': D.tx_seal.mean(),
        'mean_among_visitors': D.loc[D.visit5 == 1, 'ntx5'].mean(), 'n_visitors': int(D.visit5.sum()),
        'mean_among_treated': D.loc[D.ntx5 > 0, 'ntx5'].mean()}
say('Descriptives:', json.dumps(desc, default=float, indent=1))
combos = D[D.ntx5 > 0].apply(lambda r: '+'.join(k for k, c in [('filling', 'tx_fill'), ('pulp', 'tx_endo'), ('extraction', 'tx_ext')] if r[c] == 1), axis=1)
combos.value_counts().rename_axis('combination').reset_index(name='n').to_csv(os.path.join(R_, 'treatment_combinations.csv'), index=False)
say(combos.value_counts().to_string())

def grp_table(var, labels):
    rows = []
    for k, lab in labels.items():
        g = D[D[var] == k]
        if len(g) == 0: continue
        rows.append({'variable': var, 'group': lab, 'n': len(g), 'visit_%': 100 * g.visit5.mean(), 'any_tx_%': 100 * g.ctx5.mean(),
                     'pulp_or_ext_%': 100 * g.pulp5.mean(), 'mean_count': g.ntx5.mean(),
                     **{f'count_{i}_%': 100 * (g.ntx5 == i).mean() for i in range(4)}})
    return rows
G = grp_table('educ3', {0: 'Below diploma', 1: 'Diploma', 2: 'University'}) + \
    grp_table('ses_q5', {1: 'SES Q1 (lowest)', 2: 'SES Q2', 3: 'SES Q3', 4: 'SES Q4', 5: 'SES Q5 (highest)'}) + \
    grp_table('sex', {0: 'Girl', 1: 'Boy'})
pd.DataFrame(G).to_csv(os.path.join(R_, 'count_by_group.csv'), index=False)
say(pd.DataFrame(G).round(1).to_string(index=False))

# dispersion check (unadjusted)
pm = smf.glm('ntx5 ~ 1', D, family=sm.families.Poisson()).fit()
desc['pearson_dispersion_null'] = float(pm.pearson_chi2 / pm.df_resid)
say('Pearson dispersion (intercept-only Poisson):', round(desc['pearson_dispersion_null'], 2))

# ------------------------------------------------------------------ multiple imputation
V = ['ntx5', 'visit5', 'age', 'ses_q5', 'educ3', 'employed', 'gravidity', 'bmi', 'tobacco', 'diabetes', 'dentvisit', 'center', 'rural3',
     'D', 'M', 'F', 'm_bleed', 'm_brush', 'm_floss', 'ga_birth', 'bw', 'sex', 'bf_dur_m', 'excl_bf_m', 'formula12', 'formula_sugar',
     'sweets12_d', 'first_tooth_m', 'pacifier12', 'sleepfeed12', 'brush2', 'brush3', 'brush4', 'brush5', 'f5_year']
X = D[V].astype(float).copy()
X.isna().mean().sort_values(ascending=False).rename('missing_share').to_csv(os.path.join(R_, 'missing.csv'))
M_IMP = 20
IMP_FILE = os.path.join(PROJ, 'data', 'imputed_sets.pkl')
if os.path.exists(IMP_FILE):
    sets = pd.read_pickle(IMP_FILE); say('Loaded', len(sets), 'imputed sets from cache')
else:
    rng_seed = 2026; np.random.seed(rng_seed)
    imp = MICEData(X, k_pmm=5)
    imp.update_all(10)
    sets = []
    for i in range(M_IMP):
        imp.update_all(5)
        sets.append(imp.data.copy())
    pd.to_pickle(sets, IMP_FILE)
    say('Imputed', M_IMP, 'sets')

def derive(d):
    d = d.copy()
    d['ses_c'] = d.ses_q5.round().clip(1, 5).astype(int); d['educ_c'] = d.educ3.round().clip(0, 2).astype(int)
    d['ses_trend'] = d.ses_c
    d['grav_c'] = d.gravidity.round().clip(1, 4).astype(int); d['multip'] = (d.gravidity >= 2).astype(float)
    d['DMFT'] = d.D + d.M + d.F; d['dmft5'] = d.DMFT / 5
    d['D2'], d['M2'], d['F2'] = d.D / 2, d.M / 2, d.F / 2
    d['care25'] = (100 * d.F / (d.D + d.F)).where((d.D + d.F) > 0) / 25
    d['brush_m2'] = (d.m_brush.round() == 2).astype(float); d['floss_any'] = (d.m_floss.round() >= 1).astype(float)
    d['preterm'] = (d.ga_birth < 37).astype(float); d['bw500'] = d.bw / 500
    d['bf24'] = (d.bf_dur_m >= 24).astype(float); d['exclbf6'] = (d.excl_bf_m >= 6).astype(float)
    for c in ['employed', 'tobacco', 'diabetes', 'dentvisit', 'm_bleed', 'sex', 'formula12', 'formula_sugar', 'pacifier12', 'sleepfeed12',
              'brush2', 'brush3', 'brush4', 'brush5', 'center', 'rural3']:
        d[c] = d[c].round()
    d['any_tx'] = (d.ntx5 >= 1).astype(float)
    return d
sets = [derive(d) for d in sets]
cc = derive(X.dropna(subset=['ntx5', 'ses_q5', 'educ3', 'gravidity']))   # complete cases (other missing covariates dropped per model)

S_ = 'age + C(ses_c) + C(educ_c)'
Gf = S_ + ' + C(grav_c)'
ADJ = {'NONE': '', 'AGE': 'age', 'EMP': Gf, 'ORAL': Gf, 'BIRTH': Gf + ' + tobacco + diabetes + bmi',
       'CHILD': Gf + ' + dmft5 + sex + employed', 'HYG': Gf + ' + dmft5 + m_brush + sex'}
EXPOS = [  # label, domain, term, formula part, adjustment set, primary (in FDR family)
 ('SES, per quintile higher', 'Socioeconomic', 'ses_trend', 'ses_trend', 'AGE', True),
 ('SES: highest vs lowest quintile', 'Socioeconomic', 'C(ses_c)[T.5]', 'C(ses_c)', 'AGE', False),
 ('Education: diploma vs below diploma', 'Socioeconomic', 'C(educ_c)[T.1]', 'C(educ_c)', 'AGE', False),
 ('Education: university vs below diploma', 'Socioeconomic', 'C(educ_c)[T.2]', 'C(educ_c)', 'AGE', True),
 ('Employed outside home in pregnancy', 'Socioeconomic', 'employed', 'employed', 'EMP', True),
 ('Maternal DMFT, per 5 teeth', 'Maternal oral health', 'dmft5', 'dmft5', 'ORAL', True),
 ('Maternal decayed teeth, per 2', 'Maternal oral health', 'D2', 'D2', 'ORAL', True),
 ('Maternal missing teeth, per 2', 'Maternal oral health', 'M2', 'M2', 'ORAL', True),
 ('Maternal filled teeth, per 2', 'Maternal oral health', 'F2', 'F2', 'ORAL', True),
 ('Maternal restorative care index F/(D+F), per 25 points', 'Maternal oral health', 'care25', 'care25', 'ORAL', True),
 ('Maternal gum bleeding', 'Maternal oral health', 'm_bleed', 'm_bleed', 'ORAL', True),
 ('Maternal brushing >=2/day', 'Maternal oral health', 'brush_m2', 'brush_m2', 'ORAL', True),
 ('Maternal flossing (any)', 'Maternal oral health', 'floss_any', 'floss_any', 'ORAL', True),
 ('Maternal dental visit in pregnancy', 'Maternal oral health', 'dentvisit', 'dentvisit', 'ORAL', True),
 ('Multiparity (gravidity >=2)', 'Pregnancy and birth', 'multip', 'multip', 'AGE', True),
 ('Tobacco exposure in pregnancy', 'Pregnancy and birth', 'tobacco', 'tobacco', 'ORAL', True),
 ('Maternal diabetes', 'Pregnancy and birth', 'diabetes', 'diabetes', 'ORAL', True),
 ('Preterm birth (<37 weeks)', 'Pregnancy and birth', 'preterm', 'preterm', 'BIRTH', True),
 ('Birth weight, per 500 g', 'Pregnancy and birth', 'bw500', 'bw500', 'BIRTH', True),
 ('Boy vs girl', 'Pregnancy and birth', 'sex', 'sex', 'NONE', True),
 ('Breastfeeding >=24 months', 'Infant feeding', 'bf24', 'bf24', 'CHILD', True),
 ('Exclusive breastfeeding >=6 months', 'Infant feeding', 'exclbf6', 'exclbf6', 'CHILD', True),
 ('Formula feeding at 12 months', 'Infant feeding', 'formula12', 'formula12', 'CHILD', True),
 ('Sugar added to formula at 12 months', 'Infant feeding', 'formula_sugar', 'formula_sugar', 'CHILD', True),
 ('Sweet snacks/drinks at 12 months, per time/day', 'Infant feeding', 'sweets12_d', 'sweets12_d', 'CHILD', True),
 ('Pacifier use at 12 months', 'Infant feeding', 'pacifier12', 'pacifier12', 'CHILD', True),
 ('Falls asleep feeding at 12 months (codes 1-3; exploratory)', 'Infant feeding', 'sleepfeed12', 'sleepfeed12', 'CHILD', False),
 ('Age at first tooth, per month later', 'Child oral hygiene', 'first_tooth_m', 'first_tooth_m', 'CHILD', True),
 ('Tooth-brushing at 2 years', 'Child oral hygiene', 'brush2', 'brush2', 'HYG', True),
 ('Tooth-brushing at 3 years', 'Child oral hygiene', 'brush3', 'brush3', 'HYG', True),
 ('Tooth-brushing at 4 years', 'Child oral hygiene', 'brush4', 'brush4', 'HYG', True),
 ('Tooth-brushing at 5 years (same form; secondary)', 'Child oral hygiene', 'brush5', 'brush5', 'HYG', False),
]

def formula(y, part, key, extra=''):
    adj = [a.strip() for a in (ADJ[key] + extra).split('+') if a.strip()]
    adj = [a for a in adj if a != part and not (part.startswith('C(ses_c)') and a.startswith('C(ses_c)'))
           and not (part.startswith('C(educ_c)') and a.startswith('C(educ_c)')) and not (part == 'multip' and a.startswith('C(grav_c)'))
           and not (part in ('dmft5', 'D2', 'M2', 'F2', 'care25') and a == 'dmft5')]
    return f'{y} ~ {part}' + (' + ' + ' + '.join(adj) if adj else '')

def fit_one(d, f, kind, w=None):
    if kind == 'poisson':
        return smf.glm(f, d, family=sm.families.Poisson(), var_weights=w).fit(cov_type='HC0')
    if kind == 'nb':
        return smf.negativebinomial(f, d).fit(disp=0, maxiter=200)
    if kind == 'ordinal':
        return OrderedModel.from_formula(f, d, distr='logit').fit(method='bfgs', disp=0, maxiter=500)

def pool(fits, term):
    q = np.array([r.params[term] for r in fits]); u = np.array([r.bse[term] ** 2 for r in fits])
    m = len(q); qb = q.mean(); W = u.mean()
    if m == 1:
        se = np.sqrt(W); z = stats.norm.ppf(.975)
        return np.exp(qb), np.exp(qb - z * se), np.exp(qb + z * se), 2 * stats.norm.sf(abs(qb / se))
    B = q.var(ddof=1); T = W + (1 + 1 / m) * B
    r = (1 + 1 / m) * B / W if W > 0 else 0; df = (m - 1) * (1 + 1 / r) ** 2 if r > 0 else 1e6
    se = np.sqrt(T); tq = stats.t.ppf(.975, df)
    return np.exp(qb), np.exp(qb - tq * se), np.exp(qb + tq * se), 2 * stats.t.sf(abs(qb / se), df)

def run(y, kind='poisson', data=None, subset=None, extra='', weights=None, label=''):
    data = sets if data is None else data
    rows = []
    for lab, dom, term, part, key, prim in EXPOS:
        f = formula(y, part, key, extra)
        fits = []
        for d in data:
            dd = d if subset is None else d[subset(d)]
            if part == 'care25': dd = dd[dd.care25.notna()]
            need = [c for c in set(sum([[t for t in dd.columns if t in f]], []))]
            dd = dd.dropna(subset=need)
            w = None if weights is None else weights.reindex(dd.index).values
            try:
                fits.append(fit_one(dd, f, kind, w))
            except Exception as e:
                say('  fit failed', lab, kind, type(e).__name__, e); break
        if not fits or term not in fits[0].params.index:
            if fits: say('  term not found', term, list(fits[0].params.index)[:8])
            continue
        est, lo, hi, p = pool(fits, term)
        rows.append(dict(domain=dom, exposure=lab, term=term, adjust=key, primary=prim, est=est, lo=lo, hi=hi, p=p,
                         n=int(np.mean([f_.nobs for f_ in fits]))))
    Rr = pd.DataFrame(rows)
    pr = Rr.primary.astype(bool)
    Rr['q'] = np.nan; Rr.loc[pr, 'q'] = multipletests(Rr.loc[pr, 'p'], method='fdr_bh')[1]
    Rr['model'] = label or f'{y}/{kind}'
    return Rr

def show(Rr, title):
    say('\n=== ' + title)
    say(Rr.assign(e=Rr.apply(lambda r: f'{r.est:.2f} ({r.lo:.2f}-{r.hi:.2f})', axis=1))[['exposure', 'e', 'p', 'q', 'n']]
        .to_string(index=False, float_format=lambda v: f'{v:.3f}'))

out = {}
out['main'] = run('ntx5', 'poisson', label='Main: Poisson mean ratio, treatment count (MI)'); show(out['main'], out['main'].model[0])
out['crude'] = run('ntx5', 'poisson', label='Crude Poisson mean ratio (MI)', extra='') if False else None
# crude: no adjustment
_ADJ = ADJ.copy(); ADJ = {k: '' for k in ADJ}
out['crude'] = run('ntx5', 'poisson', label='Crude: Poisson mean ratio (MI)'); ADJ = _ADJ; show(out['crude'], 'Crude')
out['visit'] = run('visit5', 'poisson', label='Hurdle part 1: visited a dentist, RR (MI)'); show(out['visit'], out['visit'].model[0])
out['among_visitors'] = run('ntx5', 'poisson', subset=lambda d: d.visit5 == 1,
                            label='Hurdle part 2: treatment count among visitors, MR (MI)'); show(out['among_visitors'], out['among_visitors'].model[0])
out['any'] = run('any_tx', 'poisson', label='Any treatment (binary), RR (MI)'); show(out['any'], out['any'].model[0])
out['nb'] = run('ntx5', 'nb', data=sets[:5], label='Sensitivity: negative binomial, MR (5 MI sets)'); show(out['nb'], out['nb'].model[0])
out['ordinal'] = run('ntx5', 'ordinal', data=sets[:5], label='Sensitivity: ordinal logistic, OR (5 MI sets)'); show(out['ordinal'], out['ordinal'].model[0])
out['complete'] = run('ntx5', 'poisson', data=[cc], label='Sensitivity: complete cases, MR'); show(out['complete'], out['complete'].model[0])
out['centre'] = run('ntx5', 'poisson', extra=' + C(center) + rural3', label='Sensitivity: + centre and rural life, MR (MI)'); show(out['centre'], out['centre'].model[0])

# inverse probability of having a valid 5-year answer, among singleton live births
B = A[(A.born == 1) & (A.twin.fillna(0) == 0)].copy()
for c in ['age', 'educ3', 'ses_q5', 'gravidity', 'D', 'F', 'center', 'employed', 'm_brush', 'sex', 'bw']:
    B[c] = B[c].fillna(B[c].median())
pm_ = smf.glm('valid5 ~ age + C(educ3) + C(ses_q5) + gravidity + D + F + C(center) + employed + m_brush + sex + bw', B,
              family=sm.families.Binomial()).fit()
B['p'] = pm_.predict(B)
w = (B.valid5.mean() / B.p)[B.valid5 == 1]
wmap = pd.Series(w.values, index=B.loc[B.valid5 == 1, 'PID'].values)
W = pd.Series(D.PID.map(wmap).fillna(1.0).values, index=D.index)
say('\nIPW: births', len(B), 'followed', int(B.valid5.sum()), 'weight range', round(W.min(), 2), '-', round(W.max(), 2))
out['ipw'] = run('ntx5', 'poisson', weights=W, label='Sensitivity: inverse-probability-of-follow-up weighted, MR (MI)'); show(out['ipw'], out['ipw'].model[0])

ALL = pd.concat([v for v in out.values() if v is not None], ignore_index=True)
ALL.to_csv(os.path.join(R_, 'all_models.csv'), index=False)

# ------------------------------------------------------------------ adjusted mean counts by education and SES (g-computation)
def gcomp(var, levels, f):
    res = {lv: [] for lv in levels}
    for d in sets:
        m = smf.glm(f, d, family=sm.families.Poisson()).fit()
        for lv in levels:
            dd = d.copy(); dd[var] = lv; res[lv].append(m.predict(dd).mean())
    return {lv: float(np.mean(v)) for lv, v in res.items()}
adj_means = {'education': gcomp('educ_c', [0, 1, 2], 'ntx5 ~ C(educ_c) + age'),
             'ses': gcomp('ses_c', [1, 2, 3, 4, 5], 'ntx5 ~ C(ses_c) + age')}
say('\nAdjusted mean treatment count:', json.dumps(adj_means, indent=1))

# ------------------------------------------------------------------ E-values for exposures passing FDR in the main model
def evalue(rr):
    rr = 1 / rr if rr < 1 else rr
    return rr + np.sqrt(rr * (rr - 1))
mainR = out['main']
ev = []
for _, r in mainR[(mainR.q < 0.10)].iterrows():
    lim = r.lo if r.est > 1 else r.hi
    ev.append({'exposure': r.exposure, 'MR': r.est, 'E_value': evalue(r.est), 'E_value_CI': 1.0 if (r.lo <= 1 <= r.hi) else evalue(lim)})
pd.DataFrame(ev).to_csv(os.path.join(R_, 'evalues.csv'), index=False)
say('\nE-values:', pd.DataFrame(ev).round(2).to_string(index=False))

desc['adjusted_means'] = adj_means
json.dump(desc, open(os.path.join(R_, 'descriptives.json'), 'w'), indent=1, default=float)
say('done')
