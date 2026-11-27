import pandas as pd, numpy as np, json, warnings, time
import statsmodels.formula.api as smf, statsmodels.api as sm
from sklearn.experimental import enable_iterative_imputer  # noqa
from sklearn.impute import IterativeImputer
from scipy import stats
from lifelines import WeibullAFTFitter
warnings.filterwarnings('ignore')
t0 = time.time()
E = pd.read_csv('child_analytic.csv')
E['educ_c'] = E.m_educ.map({'<diploma': 0, 'diploma': 1, 'university': 2})
E['prev_c'] = E.prev_preg.clip(upper=2)
E['bf12plus'] = (E.bf_dur_cat == '>=12 months').astype(float).where(E.bf_dur_cat.notna())
E['cf_cat_c'] = E.cf_start_cat.map({'<=4 months': 0, 'end of 5th month': 1, '>=end of 6th month': 2})
SES_SD = E.ses_index.std()
# scaled versions used in models (units in the report)
SC = {'m_age': 5, 'ses_index': SES_SD, 'm_bmi': 5, 'm_DMFT': 5, 'gwg': 5, 'ga_wk': 1, 'bw': 500, 'blen': 2, 'hc': 1, 'wgain06': 500, 'cf_start_m24': 1}
MAT = ['m_age', 'educ_c', 'ses_index', 'm_bmi', 'prev_c', 'any_diabetes', 'ghtn', 'm_hypothyroid', 'm_anemia', 'm_tobacco', 'm_DMFT', 'gwg', 'vitD_any', 'calcium_any', 'iron_any', 'multivit_any']
PERI = ['sex_male', 'ga_wk', 'bw', 'blen', 'hc', 'cesarean']
POST = ['any_formula6', 'bf12plus', 'cf_start_m24', 'wgain06', 'inf_vit06', 'inf_iron012', 'hosp06']
SUPP = ['vitD_any', 'calcium_any', 'iron_any', 'folic_any', 'multivit_any']
LABEL = {'m_age': 'Maternal age (per 5 y)', 'educ_c[T.1.0]': 'Education: diploma vs <diploma', 'educ_c[T.2.0]': 'Education: university vs <diploma',
         'ses_index': 'SES asset index (per SD)', 'm_bmi': 'Pre-pregnancy BMI (per 5 kg/m²)', 'prev_c[T.1.0]': 'Previous pregnancies: 1 vs 0', 'prev_c[T.2.0]': 'Previous pregnancies: ≥2 vs 0',
         'any_diabetes': 'Diabetes (pre-existing or gestational)', 'ghtn': 'Gestational hypertension', 'm_hypothyroid': 'Maternal hypothyroidism', 'm_anemia': 'Maternal anaemia history',
         'm_tobacco': 'Tobacco / second-hand smoke in pregnancy', 'm_DMFT': 'Maternal DMFT (per 5 teeth)', 'gwg': 'Gestational weight gain (per 5 kg)',
         'vitD_any': 'Vitamin D supplement in pregnancy', 'calcium_any': 'Calcium supplement in pregnancy', 'iron_any': 'Iron supplement in pregnancy', 'folic_any': 'Folic acid supplement in pregnancy', 'multivit_any': 'Prenatal multivitamin in pregnancy',
         'sex_male': 'Male sex', 'ga_wk': 'Gestational age at birth (per week)', 'bw': 'Birth weight (per 500 g)', 'blen': 'Birth length (per 2 cm)', 'hc': 'Head circumference at birth (per cm)', 'cesarean': 'Caesarean delivery',
         'any_formula6': 'Any formula feeding in first 6 months', 'bf12plus': 'Breastfed ≥12 months', 'cf_start_m24': 'Age at complementary-food start (per month)',
         'wgain06': 'Weight gain 0–6 months (per 500 g)', 'inf_vit06': 'Infant vitamin A+D drops (0–6 m)', 'inf_iron012': 'Infant iron supplement (0–12 m)', 'hosp06': 'Hospitalisation in first 6 months'}
for g_, n_ in [('vitD', 'Vitamin D'), ('calcium', 'Calcium'), ('iron', 'Iron'), ('folic', 'Folic acid'), ('multivit', 'Prenatal multivitamin')]:
    LABEL[f'{g_}_months3'] = f'{n_}: per 3 months of use'; LABEL[f'{g_}_T23'] = f'{n_}: use in 2nd–3rd trimester'; LABEL[f'{g_}_regular'] = f'{n_}: regular use (≥4/week)'
BLOCK = {**{v: 'Maternal' for v in MAT}, **{v: 'Perinatal' for v in PERI}, **{v: 'Postnatal' for v in POST}, 'folic_any': 'Maternal'}
for v, s in SC.items(): E[v] = E[v] / s

# ---------------------------------------------------------------- multiple imputation
import os; M = int(os.environ.get('NIMP', 20))
num = MAT + ['folic_any'] + PERI + POST + ['center', 'first_tooth', 'teeth12', 'teeth24', 'teeth36', 'teething', 'vitD_months', 'calcium_months', 'iron_months', 'folic_months', 'multivit_months', 'vitD_T23', 'calcium_T23', 'iron_T23', 'folic_T23', 'multivit_T23', 'vitD_regular', 'calcium_regular', 'm_water']
binary = ['any_diabetes', 'ghtn', 'm_hypothyroid', 'm_anemia', 'm_tobacco', 'sex_male', 'cesarean', 'any_formula6', 'bf12plus', 'inf_vit06', 'inf_iron012', 'hosp06'] + SUPP + [f'{s}_T23' for s in ['vitD', 'calcium', 'iron', 'folic', 'multivit']] + ['vitD_regular', 'calcium_regular']
ordc = {'educ_c': (0, 2), 'prev_c': (0, 2), 'center': (1, 4)}
X = E[num].astype(float)
imputed_cols = [c for c in num if c not in ('first_tooth', 'teeth12', 'teeth24', 'teeth36', 'teething')]
imps = []
for m in range(M):
    it = IterativeImputer(sample_posterior=True, max_iter=10, random_state=500 + m, min_value=X.min().values, max_value=X.max().values)
    Xi = pd.DataFrame(it.fit_transform(X), columns=num, index=E.index)
    for b in binary: Xi[b] = Xi[b].round().clip(0, 1)
    for c_, (lo, hi) in ordc.items(): Xi[c_] = Xi[c_].round().clip(lo, hi)
    for c_ in ['vitD_months', 'calcium_months', 'iron_months', 'folic_months', 'multivit_months']: Xi[c_] = Xi[c_].round().clip(0, 9)
    di = E.copy()
    for c_ in imputed_cols: di[c_] = Xi[c_]
    imps.append(di)
print('imputed', round(time.time() - t0))

def rubin(e, s):
    e, s = np.array(e), np.array(s); m = len(e); q = e.mean(); u = (s ** 2).mean(); b = e.var(ddof=1)
    t = u + (1 + 1 / m) * b; r = (1 + 1 / m) * b / u if u > 0 else 0; df = (m - 1) * (1 + 1 / r) ** 2 if r > 0 else 1e6
    return q, np.sqrt(t), 2 * stats.t.sf(abs(q / np.sqrt(t)), df)

def rhs(vars_):
    out = []
    for v in vars_:
        out.append(f'C({v})' if v in ('educ_c', 'prev_c') else v)
    return ' + '.join(out + ['C(center)'])
def terms_of(v):
    return {'educ_c': ['C(educ_c)[T.1.0]', 'C(educ_c)[T.2.0]'], 'prev_c': ['C(prev_c)[T.1.0]', 'C(prev_c)[T.2.0]']}.get(v, [v])

def fit_model(kind, dd, outcome, vars_):
    f = f'{outcome} ~ ' + rhs(vars_)
    if kind == 'ols': return smf.ols(f, dd).fit(cov_type='HC3')
    if kind == 'nb': return smf.negativebinomial(f, dd).fit(disp=0, maxiter=300)
    if kind == 'logit': return smf.logit(f, dd).fit(disp=0, maxiter=200)
    if kind == 'mixed': return smf.mixedlm(f + ' + C(age)', dd, groups=dd['cid']).fit(reml=True)
    if kind == 'cox':
        from patsy import dmatrix
        Xd = dmatrix(rhs(vars_), dd, return_type='dataframe').drop(columns=['Intercept'])
        Xd = Xd.loc[:, Xd.std() > 0]
        f_ = sm.PHReg(dd.t_event.values, Xd, status=dd.event.values, ties='efron').fit()
        class Rr: pass
        r = Rr(); r.params = pd.Series(f_.params, index=Xd.columns); r.bse = pd.Series(f_.bse, index=Xd.columns); r.nobs = len(dd); return r
    if kind == 'aft':
        from patsy import dmatrix
        Xd = dmatrix(rhs(vars_), dd, return_type='dataframe').drop(columns=['Intercept'])
        Xd = Xd.loc[:, Xd.std() > 0]
        orig = list(Xd.columns)
        Xd.columns = [c_.replace('[', '_').replace(']', '').replace('(', '_').replace(')', '').replace('.', '_') for c_ in Xd.columns]
        Xd['lower'] = np.maximum(dd.t_lower.values, 0.25); Xd['upper'] = dd.t_upper.values
        a = WeibullAFTFitter(penalizer=0.0).fit_interval_censoring(Xd, lower_bound_col='lower', upper_bound_col='upper')
        s = a.summary.loc['lambda_']
        ren = {c_.replace('[', '_').replace(']', '').replace('(', '_').replace(')', '').replace('.', '_'): c_ for c_ in orig}
        class Rr: pass
        r = Rr(); r.params = pd.Series({ren.get(k, k): v for k, v in s['coef'].items()}); r.bse = pd.Series({ren.get(k, k): v for k, v in s['se(coef)'].items()}); r.nobs = len(dd)
        return r

def pooled(kind, outcome, vars_, targets, sample, data_fn=None):
    res = {t: ([], []) for t in targets}; n = None
    for di in imps:
        dd = sample(di if data_fn is None else data_fn(di))
        r = fit_model(kind, dd, outcome, vars_); n = int(getattr(r, 'nobs', len(dd)))
        for t in targets:
            nm = t if t in r.params.index else t.replace('C(', '').replace(')[', '[')
            if nm not in r.params.index:
                alt = [k for k in r.params.index if k.replace('C(', '').replace(')', '') == t.replace('C(', '').replace(')', '')]
                nm = alt[0] if alt else None
            if nm is None: continue
            res[t][0].append(r.params[nm]); res[t][1].append(r.bse[nm])
    out = {}
    for t, (e, s) in res.items():
        if len(e) < 2: continue
        b, se, p = rubin(e, s)
        tr = (lambda x: x) if kind in ('ols', 'mixed') else np.exp
        out[t] = dict(est=float(tr(b)), lo=float(tr(b - 1.96 * se)), hi=float(tr(b + 1.96 * se)), p=float(p), n=n)
    return out

MEAS = {'ols': 'β (months)', 'aft': 'Time ratio', 'cox': 'Hazard ratio (earlier eruption)', 'nb': 'IRR', 'logit': 'OR', 'mixed': 'β (teeth)'}
S_first = lambda d: d[d.first_tooth.notna()]
S_surv = lambda d: d[d.teething.notna() & d.t_upper.notna()]
S_cox = lambda d: d[(d.event == 0) | ((d.event == 1) & d.first_tooth.notna())]
S_t12 = lambda d: d[d.teeth12.notna()]
S_t24 = lambda d: d[d.teeth24.notna()].assign(full24=lambda x: (x.teeth24 == 20).astype(float))
RESULTS = []
def record(obj, analysis, kind, out, adjset):
    for t, r in out.items():
        base = t.replace('C(educ_c)', 'educ_c').replace('C(prev_c)', 'prev_c')
        RESULTS.append(dict(objective=obj, analysis=analysis, model=kind, measure=MEAS[kind], term=t, label=LABEL.get(base, base),
                            block=BLOCK.get(base.split('[')[0], ''), adjustment=adjset, **r))

# ================================================================ OBJECTIVE 2: supplements -> age at first tooth
CONF2 = ['m_age', 'educ_c', 'ses_index', 'm_bmi', 'prev_c', 'any_diabetes', 'm_hypothyroid', 'm_tobacco', 'sex_male']
for kind, samp in [('ols', S_first), ('aft', S_surv), ('cox', S_cox)]:
    out = pooled(kind, 'first_tooth' if kind == 'ols' else 'first_tooth', SUPP + CONF2, SUPP, samp)
    record(2, 'Main: supplements mutually adjusted + confounders', kind, out, 'confounders')
    out = pooled(kind, 'first_tooth', SUPP, SUPP, samp)
    record(2, 'Supplements mutually adjusted, no confounders', kind, out, 'supplements only')
    out = pooled(kind, 'first_tooth', SUPP + CONF2 + ['ga_wk', 'bw'], SUPP, samp)
    record(2, '+ gestational age and birth weight (direct effect)', kind, out, 'confounders + GA + BW')
    print('obj2', kind, round(time.time() - t0))
# crude (each supplement alone)
for s in SUPP:
    out = pooled('ols', 'first_tooth', [s], [s], S_first); record(2, 'Crude (single supplement)', 'ols', out, 'crude')
    out = pooled('aft', 'first_tooth', [s], [s], S_surv); record(2, 'Crude (single supplement)', 'aft', out, 'crude')
# duration (months of use, per 3 months) and timing (2nd–3rd trimester), regular use (≥4 times/week)
for s in SUPP:
    for di in imps: di[f'{s[:-4]}_months3'] = di[f'{s[:-4]}_months'] / 3
    others = [x for x in SUPP if x != s]
    out = pooled('ols', 'first_tooth', [f'{s[:-4]}_months3'] + others + CONF2, [f'{s[:-4]}_months3'], S_first); record(2, 'Duration: per 3 months of use', 'ols', out, 'confounders + other supplements')
    out = pooled('aft', 'first_tooth', [f'{s[:-4]}_months3'] + others + CONF2, [f'{s[:-4]}_months3'], S_surv); record(2, 'Duration: per 3 months of use', 'aft', out, 'confounders + other supplements')
    out = pooled('ols', 'first_tooth', [f'{s[:-4]}_T23'] + others + CONF2, [f'{s[:-4]}_T23'], S_first); record(2, 'Timing: use in 2nd–3rd trimester', 'ols', out, 'confounders + other supplements')
for s in ['vitD', 'calcium']:
    others = [x for x in SUPP if x != f'{s}_any']
    out = pooled('ols', 'first_tooth', [f'{s}_regular'] + others + CONF2, [f'{s}_regular'], S_first); record(2, 'Regular use (≥4 times/week)', 'ols', out, 'confounders + other supplements')
# complete-case sensitivity (observed data only)
cc = E.dropna(subset=SUPP + CONF2 + ['first_tooth'])
r = smf.ols('first_tooth ~ ' + rhs(SUPP + CONF2), cc).fit(cov_type='HC3')
for s in SUPP:
    RESULTS.append(dict(objective=2, analysis='Complete-case', model='ols', measure=MEAS['ols'], term=s, label=LABEL[s], block='Maternal', adjustment='confounders',
                        est=r.params[s], lo=r.conf_int().loc[s, 0], hi=r.conf_int().loc[s, 1], p=r.pvalues[s], n=int(r.nobs)))
# supplement-by-sex interaction (vitamin D, calcium)
for s in ['vitD_any', 'calcium_any']:
    es, ss = [], []
    for di in imps:
        rr = smf.ols(f'first_tooth ~ {s}:sex_male + ' + rhs(SUPP + CONF2), S_first(di)).fit(cov_type='HC3'); es.append(rr.params[f'{s}:sex_male']); ss.append(rr.bse[f'{s}:sex_male'])
    b, se, p = rubin(es, ss)
    RESULTS.append(dict(objective=2, analysis='Interaction with child sex', model='ols', measure='β interaction', term=f'{s}:sex_male', label=LABEL[s] + ' × male sex', block='', adjustment='confounders', est=b, lo=b - 1.96 * se, hi=b + 1.96 * se, p=p, n=None))
print('obj2 done', round(time.time() - t0))

# ================================================================ OBJECTIVES 3 & 4: hierarchical models
L1 = MAT; L2 = MAT + PERI; L3 = MAT + PERI + POST
def hier(obj, kind, outcome, samp, data_fn=None, label='Hierarchical'):
    for block, vars_, targets in [('Maternal', L1 + ['sex_male'], MAT), ('Perinatal', L2, PERI), ('Postnatal', L3, POST)]:
        tg = sum([terms_of(v) for v in targets], [])
        out = pooled(kind, outcome, vars_, tg, samp, data_fn)
        record(obj, f'{label} ({block} block)', kind, out, {'Maternal': 'maternal factors + sex + centre', 'Perinatal': '+ perinatal', 'Postnatal': '+ perinatal + postnatal'}[block])
        print(obj, kind, block, round(time.time() - t0))
# Objective 4: age at first tooth
hier(4, 'ols', 'first_tooth', S_first)
hier(4, 'aft', 'first_tooth', S_surv)
hier(4, 'cox', 'first_tooth', S_cox)
# Objective 3: number of teeth
hier(3, 'nb', 'teeth12', S_t12)
hier(3, 'logit', 'full24', S_t24)
def to_long(di):
    parts = []
    for a in (12, 24, 36):
        x = di[di[f'teeth{a}'].notna()].copy(); x['teeth'] = x[f'teeth{a}']; x['age'] = a; parts.append(x)
    L = pd.concat(parts); L['cid'] = L.PID.astype(str) + '_' + L.RowID.astype(str); return L
hier(3, 'mixed', 'teeth', lambda d: d, to_long, label='Hierarchical, repeated 12/24/36 m')

# ================================================================ descriptives
D = {}
D['n_eligible'] = int(len(E)); D['first_tooth'] = E.first_tooth.describe().to_dict()
D['erupted_by12_pct'] = float(E.teething.mean() * 100); D['teething_n'] = int(E.teething.notna().sum())
D['teeth'] = {a: E[f'teeth{a}'].describe().to_dict() for a in (12, 24, 36)}
D['full24_pct'] = float((E.teeth24 == 20).mean() / E.teeth24.notna().mean() * 100)
D['full36_pct'] = float((E.teeth36 == 20).sum() / E.teeth36.notna().sum() * 100)
D['supp_month'] = {g: [float((E[f'{g}_m{i}'] == 1).sum() / E[f'{g}_m{i}'].notna().sum() * 100) for i in range(10)] for g in ['vitD', 'calcium', 'iron', 'folic', 'multivit']}
D['supp_any'] = {g: float(E[f'{g}_any'].mean() * 100) for g in ['vitD', 'calcium', 'iron', 'folic', 'multivit']}
D['ses_sd'] = float(SES_SD)
res = pd.DataFrame(RESULTS)
# BH within objective for primary models
prim = ((res.objective == 2) & (res.analysis.str.startswith('Main')) & (res.model == 'aft')) | \
       ((res.objective == 4) & (res.model == 'aft') & res.analysis.str.startswith('Hierarchical')) | \
       ((res.objective == 3) & (res.model == 'nb'))
res['q_BH'] = np.nan
for o in (2, 3, 4):
    idx = res.index[prim & (res.objective == o)]
    p = res.loc[idx, 'p'].values; order = np.argsort(p); q = np.empty_like(p); cum = 1
    for rank, i in reversed(list(enumerate(order, 1))): cum = min(cum, p[i] * len(p) / rank); q[i] = cum
    res.loc[idx, 'q_BH'] = q
res.to_csv('results24.csv', index=False)
json.dump(D, open('desc24.json', 'w'), default=float)
print(res[res.objective == 2].round(3).to_string()); print('TOTAL', round(time.time() - t0))
