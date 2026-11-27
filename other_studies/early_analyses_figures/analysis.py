import pandas as pd, numpy as np, json, warnings
import statsmodels.formula.api as smf, statsmodels.api as sm
from statsmodels.miscmodels.ordinal_model import OrderedModel
from sklearn.experimental import enable_iterative_imputer  # noqa
from sklearn.impute import IterativeImputer
from scipy import stats
from patsy import dmatrix, build_design_matrices
warnings.filterwarnings('ignore')
np.random.seed(2026)
df = pd.read_csv('analytic.csv')
SD = df.water.std()
RES = {'SD_water': SD}

# ---------- coding for models
df['educ_c'] = df.educ.map({'<diploma': 0, 'diploma': 1, 'university': 2})
df['brush_c'] = df.brush.map({'<1/day': 0, '1/day': 1, '>=2/day': 2})
df['floss_c'] = df.floss.map({'never': 0, '<daily': 1, 'daily': 2})
df['prev_c'] = df.prev_preg.clip(upper=2)
COVN = ['age', 'educ_c', 'ses_index', 'center', 'bmi', 'prev_c', 'tobacco', 'brush_c', 'floss_c', 'diabetes', 'herbal']
ADJ1 = 'age + C(educ_c) + ses_index + C(center)'
ADJ2 = ADJ1 + ' + bmi + C(prev_c) + tobacco + C(brush_c) + C(floss_c) + diabetes + herbal'

# ---------- multiple imputation (chained equations, 20 sets) of covariates
M = 20
aux = ['water', 'DMFT', 'D', 'M', 'F', 'bleed', 'W2_annual', 'W3_annual', 'dentures', 'income', 'gdm_any']
cat_int = {'educ_c': (0, 2), 'prev_c': (0, 2), 'brush_c': (0, 2), 'floss_c': (0, 2), 'tobacco': (0, 1), 'diabetes': (0, 1), 'herbal': (0, 1), 'center': (1, 4), 'dentures': (0, 1), 'income': (1, 4), 'gdm_any': (0, 1)}
imp_cols = COVN + aux
X = df[imp_cols].copy()
imps = []
for m in range(M):
    it = IterativeImputer(sample_posterior=True, max_iter=15, random_state=100 + m, min_value=X.min().values, max_value=X.max().values)
    Xi = pd.DataFrame(it.fit_transform(X), columns=imp_cols, index=df.index)
    for c, (lo, hi) in cat_int.items():
        Xi[c] = Xi[c].round().clip(lo, hi)
    di = df.copy()
    for c in COVN:  # only covariates are imputed; exposure/outcome keep observed values
        di[c] = Xi[c]
    imps.append(di)

def rubin(ests, ses):
    ests, ses = np.array(ests), np.array(ses); m = len(ests)
    qbar = ests.mean(); ubar = (ses ** 2).mean(); b = ests.var(ddof=1)
    t = ubar + (1 + 1 / m) * b
    r = (1 + 1 / m) * b / ubar if ubar > 0 else 0
    dfree = (m - 1) * (1 + 1 / r) ** 2 if r > 0 else 1e6
    p = 2 * stats.t.sf(abs(qbar / np.sqrt(t)), dfree)
    return qbar, np.sqrt(t), p

def fit(kind, formula, data):
    if kind == 'nb':
        return smf.negativebinomial(formula, data).fit(disp=0, maxiter=300)
    if kind == 'ols':
        return smf.ols(formula, data).fit(cov_type='HC3')
    if kind == 'logit':
        return smf.logit(formula, data).fit(disp=0)
    if kind == 'poisson':
        return smf.glm(formula, data, family=sm.families.Poisson()).fit(cov_type='HC1')

def summarize(kind, b, se, p, scale=1.0):
    b, se = b * scale, se * scale
    if kind == 'ols':
        return dict(est=b, lo=b - 1.96 * se, hi=b + 1.96 * se, p=p, measure='β (DMFT units)')
    meas = {'nb': 'IRR', 'logit': 'OR', 'poisson': 'IRR', 'ordinal': 'OR (proportional odds)'}[kind]
    return dict(est=np.exp(b), lo=np.exp(b - 1.96 * se), hi=np.exp(b + 1.96 * se), p=p, measure=meas)

def run(kind, outcome, term='water', adj=ADJ2, mi=True, subset=None, extra='', scale=1.0, expo_formula=None):
    ex = expo_formula or term
    f = f'{outcome} ~ {ex}' + (f' + {adj}' if adj else '') + extra
    if mi:
        es, ss, n = [], [], None
        for di in imps:
            dd = di if subset is None else di[subset(di)]
            dd = dd.dropna(subset=[outcome, term.split(':')[0] if ':' not in term else 'water'])
            r = fit(kind, f, dd); es.append(r.params[term]); ss.append(r.bse[term]); n = int(r.nobs)
        b, se, p = rubin(es, ss)
    else:
        dd = df if subset is None else df[subset(df)]
        r = fit(kind, f, dd); b, se, p = r.params[term], r.bse[term], r.pvalues[term]; n = int(r.nobs)
    out = summarize(kind, b, se, p, scale); out['n'] = n
    return out

T = {}  # all results rows
def add(key, **kw): T[key] = kw

# ---------- descriptive: Table 1 by water quartile
cc_dmft = df.water.notna() & df.DMFT.notna()
t1 = df[cc_dmft].copy()
def tab1():
    rows = []
    g = t1.groupby('water_q', observed=True)
    rows.append(['N', *[str(len(x)) for _, x in g], str(len(t1)), ''])
    def cont(v, lab, digits=1):
        vals = [f'{x[v].mean():.{digits}f} ± {x[v].std():.{digits}f}' for _, x in g]
        grp = [x[v].dropna() for _, x in g]
        p = stats.kruskal(*grp).pvalue
        rows.append([lab, *vals, f'{t1[v].mean():.{digits}f} ± {t1[v].std():.{digits}f}', f'{p:.3g}'])
    def med(v, lab):
        vals = [f'{x[v].median():.2f} ({x[v].quantile(.25):.2f}–{x[v].quantile(.75):.2f})' for _, x in g]
        rows.append([lab, *vals, f'{t1[v].median():.2f} ({t1[v].quantile(.25):.2f}–{t1[v].quantile(.75):.2f})', ''])
    def cat(v, lab, levels=None):
        tab = pd.crosstab(t1[v], t1.water_q)
        p = stats.chi2_contingency(tab)[1] if tab.shape[0] > 1 else np.nan
        rows.append([lab, '', '', '', '', '', f'{p:.3g}'])
        for lev in (levels or tab.index):
            if lev not in tab.index: continue
            vals = [f'{tab.loc[lev, q]} ({100 * tab.loc[lev, q] / tab[q].sum():.1f})' for q in tab.columns]
            rows.append([f'   {lev}', *vals, f'{tab.loc[lev].sum()} ({100 * tab.loc[lev].sum() / tab.values.sum():.1f})', ''])
    med('water', 'Water intake, glasses/day, median (IQR)')
    cont('age', 'Maternal age, years')
    cat('educ', 'Education, n (%)', ['<diploma', 'diploma', 'university'])
    cat('ses_q', 'SES asset-index quartile, n (%)', ['Q1 (lowest)', 'Q2', 'Q3', 'Q4 (highest)'])
    cont('bmi', 'Pre-pregnancy BMI, kg/m²')
    cat('prev_preg_cat', 'Previous pregnancies, n (%)', ['0', '1', '>=2'])
    cat('tobacco', 'Any tobacco / second-hand smoke, n (%)', [0.0, 1.0])
    cat('brush', 'Tooth-brushing, n (%)', ['<1/day', '1/day', '>=2/day'])
    cat('floss', 'Dental floss, n (%)', ['never', '<daily', 'daily'])
    cat('diabetes', 'Pre-existing diabetes, n (%)', [1.0])
    cat('herbal', 'Herbal infusion use, n (%)', [1.0])
    cat('center', 'Recruitment centre, n (%)', [1.0, 2.0, 3.0, 4.0])
    cont('DMFT', 'DMFT, mean ± SD')
    cont('D', '   Decayed (D)'); cont('M', '   Missing (M)'); cont('F', '   Filled (F)')
    cat('bleed', 'Gum bleeding when brushing, n (%)', [1.0])
    qs = t1.groupby('water_q', observed=True).water.agg(['min', 'max'])
    hdr = ['Characteristic'] + [f'{q} ({a:.2f}–{b:.2f})' for q, (a, b) in qs.iterrows()] + ['Total', 'P']
    return pd.DataFrame(rows, columns=hdr)
table1 = tab1(); table1.to_csv('table1.csv', index=False)

# overdispersion check
r_p = fit('poisson', f'DMFT ~ water + {ADJ2}', df)
r_nb = fit('nb', f'DMFT ~ water + {ADJ2}', df)
RES['dispersion_poisson'] = float(r_p.pearson_chi2 / r_p.df_resid)
RES['nb_alpha'] = float(r_nb.params['alpha'])
RES['vuong_like_aic'] = {'poisson': float(r_p.aic), 'nb': float(r_nb.aic)}

# ---------- main models: DMFT and bleeding, crude / adj1 / adj2, CC and MI
for oc, kinds in [('DMFT', ['nb', 'ols']), ('bleed', ['logit'])]:
    for k in kinds:
        for lab, adj in [('crude', ''), ('adj1', ADJ1), ('adj2', ADJ2)]:
            add(f'{oc}|{k}|{lab}|CC|glass', outcome=oc, model=k, adj=lab, data='complete-case', unit='per 1 glass/day', **run(k, oc, adj=adj, mi=False))
            add(f'{oc}|{k}|{lab}|MI|glass', outcome=oc, model=k, adj=lab, data='MI (20)', unit='per 1 glass/day', **run(k, oc, adj=adj, mi=True))
        add(f'{oc}|{k}|adj2|MI|SD', outcome=oc, model=k, adj='adj2', data='MI (20)', unit=f'per 1 SD ({SD:.2f} glasses/day)', **run(k, oc, adj=ADJ2, mi=True, scale=SD))

# ordinal bleeding (4 levels) – MI
es, ss = [], []
for di in imps:
    dd = di.dropna(subset=['bleed_ord0', 'water'])
    Xo = pd.get_dummies(dd[['water', 'age', 'ses_index', 'bmi', 'tobacco', 'diabetes', 'herbal']].join(
        pd.get_dummies(dd[['educ_c', 'center', 'prev_c', 'brush_c', 'floss_c']].astype(int).astype(str), drop_first=True)), dtype=float)
    r = OrderedModel(dd.bleed_ord0.astype(int), Xo, distr='logit').fit(method='bfgs', disp=0, maxiter=500)
    es.append(r.params['water']); ss.append(r.bse['water'])
b, se, p = rubin(es, ss)
add('bleed_ord|ordinal|adj2|MI|glass', outcome='bleeding severity (4-level)', model='ordinal', adj='adj2', data='MI (20)', unit='per 1 glass/day', n=len(dd), **summarize('ordinal', b, se, p))

# ---------- quartiles (MI, adj2) + p-trend
qcut_edges = df.water.quantile([0, .25, .5, .75, 1]).values
for di in imps:
    di['wq'] = pd.cut(di.water, np.unique(qcut_edges), include_lowest=True, labels=False)
    med = di.groupby('wq').water.median(); di['wq_med'] = di.wq.map(med)
df['wq'] = imps[0]['wq']; df['wq_med'] = imps[0]['wq_med']
QUART = {}
for oc, k in [('DMFT', 'nb'), ('bleed', 'logit'), ('DMFT', 'ols')]:
    rows = []
    for q in [1, 2, 3]:
        es, ss = [], []
        for di in imps:
            r = fit(k, f'{oc} ~ C(wq, Treatment(0)) + {ADJ2}', di.dropna(subset=[oc, 'water']))
            nm = f'C(wq, Treatment(0))[T.{q}.0]' if f'C(wq, Treatment(0))[T.{q}.0]' in r.params else f'C(wq, Treatment(0))[T.{q}]'
            es.append(r.params[nm]); ss.append(r.bse[nm])
        rows.append(summarize(k, *rubin(es, ss)))
    tr = run(k, oc, term='wq_med', adj=ADJ2)
    QUART[f'{oc}|{k}'] = {'Q2': rows[0], 'Q3': rows[1], 'Q4': rows[2], 'p_trend': tr['p'],
                          'ranges': [f'{a:.2f}–{b:.2f}' for a, b in zip(qcut_edges[:-1], qcut_edges[1:])]}

# ---------- restricted cubic spline (natural spline, 4 df) – on first imputation + CC check
def spline_curve(oc, kind, data):
    dd = data.dropna(subset=[oc, 'water'] + COVN).copy()
    lo, hi = dd.water.quantile([.01, .99])
    dm = dmatrix('cr(water, df=4, constraints="center") - 1', dd, return_type='dataframe')
    dm.columns = [f's{i}' for i in range(dm.shape[1])]
    dd = dd.join(dm)
    f = f'{oc} ~ ' + ' + '.join(dm.columns) + f' + {ADJ2}'
    r = fit(kind, f, dd)
    rlin = fit(kind, f'{oc} ~ water + {ADJ2}', dd)
    lr = 2 * (r.llf - rlin.llf) if kind != 'ols' else None
    if kind == 'ols':
        p_nl = float(r.compare_f_test(smf.ols(f'{oc} ~ water + {ADJ2}', dd).fit())[1]) if False else float(stats.f.sf(((rlin.ssr - r.ssr) / (dm.shape[1]-1)) / (r.ssr / r.df_resid), dm.shape[1]-1, r.df_resid))
    else:
        p_nl = float(stats.chi2.sf(lr, dm.shape[1]-1))
    grid = np.linspace(lo, hi, 120)
    ref = float(dd.water.median())
    di_ = dm.design_info if hasattr(dm, 'design_info') else dmatrix('cr(water, df=4, constraints="center") - 1', dd).design_info
    G = np.asarray(build_design_matrices([di_], {'water': grid})[0])
    R0 = np.asarray(build_design_matrices([di_], {'water': [ref]})[0])
    names = [f's{i}' for i in range(G.shape[1])]
    beta = r.params[names].values; V = r.cov_params().loc[names, names].values
    C = G - R0
    est = C @ beta; se = np.sqrt(np.einsum('ij,jk,ik->i', C, V, C))
    tr = (lambda x: x) if kind == 'ols' else np.exp
    p_overall = float(stats.chi2.sf(beta @ np.linalg.solve(V, beta), len(beta))) if kind != 'ols' else None
    return dict(grid=grid.tolist(), est=tr(est).tolist(), lo=tr(est - 1.96 * se).tolist(), hi=tr(est + 1.96 * se).tolist(),
                ref=ref, p_nonlinear=p_nl, p_overall=p_overall, n=int(r.nobs), water=dd.water.tolist())
SPL = {'DMFT_nb': spline_curve('DMFT', 'nb', imps[0]), 'bleed_logit': spline_curve('bleed', 'logit', imps[0]),
       'DMFT_ols': spline_curve('DMFT', 'ols', imps[0])}
# nonlinearity p pooled across imputations (median of p over 20 sets – reported as range)
pnl = {k: [] for k in ['DMFT_nb', 'bleed_logit']}
for di in imps[:20]:
    pnl['DMFT_nb'].append(spline_curve('DMFT', 'nb', di)['p_nonlinear']); pnl['bleed_logit'].append(spline_curve('bleed', 'logit', di)['p_nonlinear'])
RES['p_nonlinear_range'] = {k: [float(np.min(v)), float(np.median(v)), float(np.max(v))] for k, v in pnl.items()}

# ---------- DMF components
for comp in ['D', 'M', 'F']:
    add(f'{comp}|nb|adj2|MI|glass', outcome=comp, model='nb', adj='adj2', data='MI (20)', unit='per 1 glass/day', **run('nb', comp))

# ---------- longitudinal gum bleeding (GEE) with time-varying water
long = []
for t, w in [(0, 'W0_annual'), (1, 'W0_annual'), (2, 'W2_annual'), (3, 'W3_annual')]:
    x = df[['PID', f'bleed{t}', w, 'age', 'educ_c', 'ses_index', 'center', 'bmi', 'prev_c', 'brush_c', 'floss_c', 'diabetes', 'herbal', 'tobacco']].copy()
    x.columns = ['PID', 'bleed', 'water_tv'] + list(x.columns[3:]); x['time'] = t; long.append(x)
L = pd.concat(long).dropna(subset=['bleed', 'water_tv']).sort_values(['PID', 'time'])
GEE = {}
for lab, adj in [('crude', ''), ('adj2', ADJ2)]:
    f = 'bleed ~ water_tv + C(time)' + (f' + {adj}' if adj else '')
    LL = L.dropna(subset=COVN if adj else ['bleed'])
    g = smf.gee(f, 'PID', LL, family=sm.families.Binomial(), cov_struct=sm.cov_struct.Exchangeable()).fit()
    b, se = g.params['water_tv'], g.bse['water_tv']
    GEE[lab] = dict(OR=float(np.exp(b)), lo=float(np.exp(b - 1.96 * se)), hi=float(np.exp(b + 1.96 * se)), p=float(g.pvalues['water_tv']),
                    n_obs=int(g.nobs), n_women=int(LL.PID.nunique()))
    add(f'bleed_long|gee|{lab}|CC|glass', outcome='gum bleeding T0–T3 (repeated)', model='GEE logit', adj=lab, data='complete-case',
        unit='per 1 glass/day (time-varying)', est=GEE[lab]['OR'], lo=GEE[lab]['lo'], hi=GEE[lab]['hi'], p=GEE[lab]['p'], n=GEE[lab]['n_obs'], measure='OR')
LT = L[L.time >= 1].dropna(subset=COVN)
g2 = smf.gee('bleed ~ water_tv + C(time) + ' + ADJ2, 'PID', LT, family=sm.families.Binomial(), cov_struct=sm.cov_struct.Exchangeable()).fit()
b_, s_ = g2.params['water_tv'], g2.bse['water_tv']
GEE['adj2_T1T3'] = dict(OR=float(np.exp(b_)), lo=float(np.exp(b_ - 1.96 * s_)), hi=float(np.exp(b_ + 1.96 * s_)), p=float(g2.pvalues['water_tv']), n_obs=int(g2.nobs), n_women=int(LT.PID.nunique()))
prev_time = L.groupby('time').bleed.agg(['mean', 'count']).reset_index()
L['wt'] = pd.qcut(L.water_tv, 3, labels=['Low', 'Middle', 'High'])
prev_time_w = L.groupby(['time', 'wt'], observed=True).bleed.agg(['mean', 'count']).reset_index()

# ---------- sensitivity analyses (DMFT NB & bleeding logit, adj2, MI unless stated)
SENS = []
def sens(label, **kw):
    for oc, k in [('DMFT', 'nb'), ('bleed', 'logit')]:
        r = run(k, oc, **kw); r.update(analysis=label, outcome=oc); SENS.append(r)
sens('Main analysis (MI, fully adjusted)')
sens('Complete-case analysis', mi=False)
sens('Excluding denture wearers', subset=lambda x: x.dentures != 1)
sens('Excluding water >12 glasses/day', subset=lambda x: x.water <= 12)
sens('Excluding inconsistent tooth counts', subset=lambda x: ~(((x.teeth_total + x.M) > 32) | ((x.D + x.F) > x.teeth_total)))
sens('Excluding pre-existing diabetes', subset=lambda x: x.diabetes != 1, adj=ADJ2.replace(' + diabetes',''))
sens('+ dental visit in pregnancy, rural residence, GDM', extra=' + dentist_visit_preg + C(rural) + gdm_any', subset=lambda x: x.rural.notna())
for lab, var in [('Exposure: summer intake only', 'W0_summer'), ('Exposure: other-season intake only', 'W0_other')]:
    for oc, k in [('DMFT', 'nb'), ('bleed', 'logit')]:
        r = run(k, oc, term=var); r.update(analysis=lab, outcome=oc); SENS.append(r)
for di in imps + [df]:
    di['water_log'] = np.log1p(di.water)
for oc, k in [('DMFT', 'nb'), ('bleed', 'logit')]:
    r = run(k, oc, term='water_log'); r.update(analysis='Exposure: log(1+glasses/day), per 1 log-unit', outcome=oc); SENS.append(r)
r = run('poisson', 'DMFT'); r.update(analysis='Poisson with robust SE (DMFT)', outcome='DMFT'); SENS.append(r)
SENS = pd.DataFrame(SENS)

# ---------- effect modification (MI)
EM = []
for lab, var, groups in [('Tooth-brushing', 'brush_c', {'<2/day': lambda x: x.brush_c < 2, '>=2/day': lambda x: x.brush_c == 2}),
                         ('Education', 'educ_c', {'<university': lambda x: x.educ_c < 2, 'university': lambda x: x.educ_c == 2}),
                         ('Tobacco/SHS', 'tobacco', {'no': lambda x: x.tobacco == 0, 'yes': lambda x: x.tobacco == 1}),
                         ('SES index', 'ses_index', {'below median': lambda x: x.ses_index < df.ses_index.median(), 'above median': lambda x: x.ses_index >= df.ses_index.median()}),
                         ('Previous pregnancies', 'prev_c', {'none': lambda x: x.prev_c == 0, '>=1': lambda x: x.prev_c >= 1})]:
    for oc, k in [('DMFT', 'nb'), ('bleed', 'logit')]:
        # interaction p
        es, ss = [], []
        for di in imps:
            di['_mod'] = list(groups.values())[1](di).astype(float)
            rr = fit(k, f'{oc} ~ water + water:_mod + {ADJ2}' + (' + _mod' if var=='ses_index' else ''), di.dropna(subset=[oc, 'water']))
            es.append(rr.params['water:_mod']); ss.append(rr.bse['water:_mod'])
        p_int = rubin(es, ss)[2]
        for g, fn in groups.items():
            aa = ADJ2.replace(' + tobacco','') if var=='tobacco' else ADJ2
            r = run(k, oc, subset=fn, adj=aa); r.update(modifier=lab, group=g, outcome=oc, p_int=p_int); EM.append(r)
EM = pd.DataFrame(EM)

# ---------- multiplicity (BH) and E-values
prim = ['DMFT|nb|adj2|MI|glass', 'DMFT|ols|adj2|MI|glass', 'bleed|logit|adj2|MI|glass', 'bleed_ord|ordinal|adj2|MI|glass',
        'D|nb|adj2|MI|glass', 'M|nb|adj2|MI|glass', 'F|nb|adj2|MI|glass', 'bleed_long|gee|adj2|CC|glass']
ps = np.array([T[k]['p'] for k in prim]); order = np.argsort(ps); q = np.empty_like(ps)
cum = 1.0
for rank, i in reversed(list(enumerate(order, 1))):
    cum = min(cum, ps[i] * len(ps) / rank); q[i] = cum
for k, qq in zip(prim, q): T[k]['q_BH'] = float(qq)
def evalue(rr):
    rr = 1 / rr if rr < 1 else rr
    return rr + np.sqrt(rr * (rr - 1))
EV = {}
for k in ['DMFT|nb|adj2|MI|SD', 'bleed|logit|adj2|MI|SD']:
    e = T[k]; common = k.startswith('bleed')
    tf = (lambda o: np.sqrt(o)) if common else (lambda o: o)  # OR->RR for common outcome
    est, lo, hi = tf(e['est']), tf(e['lo']), tf(e['hi'])
    ci_near = 1.0 if lo <= 1 <= hi else (lo if est > 1 else hi)
    EV[k] = dict(E_point=float(evalue(est)), E_CI=float(evalue(ci_near)) if ci_near != 1 else 1.0)

# ---------- save
pd.DataFrame(T).T.to_csv('results_main.csv')
SENS.to_csv('results_sensitivity.csv', index=False); EM.to_csv('results_effectmod.csv', index=False)
prev_time.to_csv('prev_time.csv', index=False); prev_time_w.to_csv('prev_time_w.csv', index=False)
json.dump(dict(RES=RES, QUART=QUART, SPL=SPL, GEE=GEE, EV=EV), open('results.json', 'w'), default=float)
print(pd.DataFrame(T).T[['est', 'lo', 'hi', 'p', 'n']].round(4).to_string())
print(json.dumps(QUART, indent=0, default=float)[:3000]); print(RES); print(EV)
print(SENS.round(3).to_string()); print(EM.round(3).to_string())
print({k: (v['p_nonlinear'], v['p_overall'], v['n']) for k, v in SPL.items()})
