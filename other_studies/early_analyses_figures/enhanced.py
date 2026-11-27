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
FF = pd.read_csv('ffq.csv')
FF['total_sugar_g'] = (FF.soda_gl*25 + FF.juice_gl*22 + FF.flavmilk_gl.fillna(0)*12 + FF.sugarcube_n*4 + FF.sugar_tsp*4 + FF.nabat_n*4 + FF.jam_honey1*8 + FF.jam_honey2*8 + FF.molasses_tbsp*11 + FF.pastry_n*10 + FF.choc_n*9)
for c in ['tea_gl','ssb_gl','soda_gl','juice_gl','added_sugar_g','total_sugar_g','milk_gl','doogh_gl']:
    FF[c] = FF[c].clip(upper=FF[c].quantile(0.995))
FF['nonwater_gl'] = FF.tea_gl + FF.soda_gl + FF.juice_gl + FF.milk_gl + FF.doogh_gl + FF.flavmilk_gl.fillna(0)
df = df.merge(FF[['PID','tea_gl','ssb_gl','soda_gl','juice_gl','added_sugar_g','total_sugar_g','nonwater_gl','milk_gl','doogh_gl']], on='PID', how='left')
FQ = pd.read_csv('ffq_freq.csv'); df = df.merge(FQ, on='PID', how='left')
df['sugar25'] = df.total_sugar_g/25; df['added25'] = df.added_sugar_g/25
SD = df.water.std()
RES = {'SD_water': SD}

# ---------- coding for models
df['educ_c'] = df.educ.map({'<diploma': 0, 'diploma': 1, 'university': 2})
df['brush_c'] = df.brush.map({'<1/day': 0, '1/day': 1, '>=2/day': 2})
df['floss_c'] = df.floss.map({'never': 0, '<daily': 1, 'daily': 2})
df['prev_c'] = df.prev_preg.clip(upper=2)
COVN = ['age', 'educ_c', 'ses_index', 'center', 'bmi', 'prev_c', 'tobacco', 'brush_c', 'floss_c', 'diabetes', 'herbal', 'tea_gl', 'ssb_gl', 'soda_gl', 'juice_gl', 'sugar25', 'added25', 'nonwater_gl', 'milk_gl', 'doogh_gl', 'f_milk', 'f_doogh', 'f_tea', 'f_juice', 'f_soda', 'f_flavmilk']
ADJ1 = 'age + C(educ_c) + ses_index + C(center)'
ADJ2 = ADJ1 + ' + bmi + C(prev_c) + tobacco + C(brush_c) + C(floss_c) + diabetes + herbal'

# ---------- multiple imputation (chained equations, 20 sets) of covariates
import os
M = int(os.environ.get('NIMP', 20))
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


# ============ Extended analysis (Li et al. 2024 NHANES; Hadilou et al. 2022 AZAR) ============
ML_PER_GLASS = 250.0; G500 = 500 / ML_PER_GLASS
for di in imps + [df]:
    di['ssbf'] = di.f_soda + di.f_flavmilk.fillna(0)          # AZAR SSB group: soda/malt drinks + flavoured milk
    di['totwater'] = di.water + di.tea_gl + di.ssb_gl + di.milk_gl + di.doogh_gl  # plain + beverage water (glasses)
    di['age30'] = (di.age >= 30).astype(int)
    di['bmi3'] = pd.cut(di.bmi, [0, 25, 30, 99], labels=False, right=False)
    di['ses_q5'] = pd.qcut(di.ses_index.rank(method='first'), 5, labels=False)
Q = df.water.quantile([.25, .5, .75]).values
qlab = [f'Q1 (≤{Q[0]:.2f})', f'Q2 ({Q[0]:.2f}–{Q[1]:.2f}]', f'Q3 ({Q[1]:.2f}–{Q[2]:.2f}]', f'Q4 (>{Q[2]:.2f})']
qmed = df.groupby(np.digitize(df.water, Q, right=True)).water.median().values
for di in imps + [df]:
    di['wq4'] = np.digitize(di.water, Q, right=True); di['wq_med'] = qmed[di.wq4]
MOD = {'Model I (crude)': '', 'Model II (age, education, SES, centre)': ADJ1, 'Model III (full Model 2 covariates)': ADJ2,
       'Model IV (Model III + tea, SSB, total sugar)': ADJ2 + ' + tea_gl + ssb_gl + sugar25'}
OUT = [('DMFT', 'nb'), ('D', 'nb'), ('M', 'nb'), ('F', 'nb'), ('bleed', 'logit')]
def pooled(kind, formula, terms, sub=None, data=None):
    res = {t: ([], []) for t in terms}; n = None
    for di in (imps if data is None else [data]):
        dd = di if sub is None else di[sub(di)]
        r = fit(kind, formula, dd.dropna(subset=[formula.split('~')[0].strip(), 'water']))
        for t in terms: res[t][0].append(r.params[t]); res[t][1].append(r.bse[t])
        n = int(r.nobs)
    out = {}
    for t in terms:
        if len(res[t][0]) > 1: b, se, p = rubin(*res[t])
        else: b, se = res[t][0][0], res[t][1][0]; p = 2 * stats.norm.sf(abs(b / se))
        o = summarize(kind, b, se, p); o['n'] = n; o['b'] = b; o['se'] = se; out[t] = o
    return out
SKIP = os.environ.get('SKIP','')
# ---- A. quartiles x 4 models + continuous per 500 ml
A = []
for oc, kind in OUT:
    for mlab, adj in MOD.items():
        tail = (' + ' + adj) if adj else ''
        dat = df if adj == '' else None
        rq = pooled(kind, f'{oc} ~ C(wq4, Treatment(0)){tail}', [f'C(wq4, Treatment(0))[T.{k}]' for k in (1, 2, 3)], data=dat)
        rt = pooled(kind, f'{oc} ~ wq_med{tail}', ['wq_med'], data=dat)['wq_med']
        rc = pooled(kind, f'{oc} ~ water{tail}', ['water'], data=dat)['water']
        c5 = summarize(kind, rc['b'] * G500, rc['se'] * G500, rc['p'])
        row = dict(outcome=oc, model=mlab, n=rc['n'], p_trend=rt['p'], per500=c5['est'], per500_lo=c5['lo'], per500_hi=c5['hi'], per500_p=c5['p'])
        for k in (1, 2, 3):
            o = rq[f'C(wq4, Treatment(0))[T.{k}]']; row.update({f'Q{k+1}': o['est'], f'Q{k+1}_lo': o['lo'], f'Q{k+1}_hi': o['hi'], f'Q{k+1}_p': o['p']})
        A.append(row)
A = pd.DataFrame(A); A.to_csv('enh_quartile_models.csv', index=False); print(A.round(3).to_string())

# ---- B. baseline characteristics by outcome (standardized differences)
def smd_cont(a, b): return (a.mean() - b.mean()) / np.sqrt((a.var() + b.var()) / 2)
def smd_bin(p1, p2): return (p1 - p2) / np.sqrt((p1 * (1 - p1) + p2 * (1 - p2)) / 2)
Bs = []
base = df[df.water.notna()].copy()
base['dmft_hi'] = (base.DMFT > base.DMFT.median()).astype(float); base.loc[base.DMFT.isna(), 'dmft_hi'] = np.nan
for grp, lab0, lab1 in [('bleed', 'No gum bleeding', 'Gum bleeding'), ('dmft_hi', f'DMFT ≤ median ({base.DMFT.median():.0f})', f'DMFT > median')]:
    g0, g1 = base[base[grp] == 0], base[base[grp] == 1]
    Bs.append(dict(group=grp, var='N', v0=len(g0), v1=len(g1), smd='', p=''))
    for v, lab in [('age', 'Age, years'), ('bmi', 'Pre-pregnancy BMI'), ('ses_index', 'SES index'), ('water', 'Water, glasses/day'), ('tea_gl', 'Tea, glasses/day'), ('ssb_gl', 'SSB, glasses/day'), ('total_sugar_g', 'Total sugar, g/day'), ('DMFT', 'DMFT')]:
        a, b = g1[v].dropna(), g0[v].dropna()
        Bs.append(dict(group=grp, var=lab, v0=f'{b.mean():.2f} ± {b.std():.2f}', v1=f'{a.mean():.2f} ± {a.std():.2f}', smd=f'{smd_cont(a, b):.2f}', p=stats.ttest_ind(a, b).pvalue))
    for v, lab, lev in [('educ', 'University education', 'university'), ('tobacco', 'Tobacco / second-hand smoke', 1), ('diabetes', 'Pre-existing diabetes', 1), ('brush', 'Brushing ≥2/day', '>=2/day'), ('floss', 'Flossing daily', 'daily'), ('prev_c', 'Previous pregnancies ≥1', 'ge1')]:
        x0 = g0[v].dropna(); x1 = g1[v].dropna()
        f0 = (x0 >= 1).mean() if lev == 'ge1' else (x0 == lev).mean(); f1 = (x1 >= 1).mean() if lev == 'ge1' else (x1 == lev).mean()
        tab = [[f1 * len(x1), (1 - f1) * len(x1)], [f0 * len(x0), (1 - f0) * len(x0)]]
        Bs.append(dict(group=grp, var=lab + ', %', v0=f'{100*f0:.1f}', v1=f'{100*f1:.1f}', smd=f'{smd_bin(f1, f0):.2f}', p=stats.chi2_contingency(np.round(tab))[1]))
    for k in range(4):
        f0 = (g0.wq4 == k).mean(); f1 = (g1.wq4 == k).mean()
        Bs.append(dict(group=grp, var=f'Water {qlab[k]}, %', v0=f'{100*f0:.1f}', v1=f'{100*f1:.1f}', smd=f'{smd_bin(f1, f0):.2f}', p=''))
pd.DataFrame(Bs).to_csv('enh_baseline_by_outcome.csv', index=False)

# ---- C. smooth curve + two-piecewise (threshold) regression, overall and by age group
def piecewise(kind, oc, sub=None, grid=None):
    d1 = imps[0] if sub is None else imps[0][sub(imps[0])]
    d1 = d1.dropna(subset=[oc, 'water'])
    grid = grid if grid is not None else np.round(np.arange(1.5, 7.01, 0.25), 2)
    lin = fit(kind, f'{oc} ~ water + {ADJ2}', d1); best = None
    for K in grid:
        d1['_w1'] = np.minimum(d1.water, K); d1['_w2'] = np.maximum(d1.water - K, 0)
        r = fit(kind, f'{oc} ~ _w1 + _w2 + {ADJ2}', d1)
        if best is None or r.llf > best[1]: best = (K, r.llf)
    K = best[0]
    for di in imps: di['_w1'] = np.minimum(di.water, K); di['_w2'] = np.maximum(di.water - K, 0)
    pw = pooled(kind, f'{oc} ~ _w1 + _w2 + {ADJ2}', ['_w1', '_w2'], sub=sub)
    lrt = 2 * (best[1] - lin.llf); p_lrt = stats.chi2.sf(lrt, 1)
    return dict(outcome=oc, subgroup='all' if sub is None else 'sub', K=K, below=pw['_w1']['est'], below_lo=pw['_w1']['lo'], below_hi=pw['_w1']['hi'], below_p=pw['_w1']['p'],
                above=pw['_w2']['est'], above_lo=pw['_w2']['lo'], above_hi=pw['_w2']['hi'], above_p=pw['_w2']['p'], p_lrt=p_lrt, n=pw['_w1']['n'])
PW = []
for oc, kind in [('DMFT', 'nb'), ('F', 'nb'), ('M', 'nb'), ('bleed', 'logit')]:
    r = piecewise(kind, oc); r['subgroup'] = 'All women'; PW.append(r)
    for g, lab in [(0, 'Age <30 y'), (1, 'Age ≥30 y')]:
        r = piecewise(kind, oc, sub=lambda x, g=g: x.age30 == g); r['subgroup'] = lab; PW.append(r)
PW = pd.DataFrame(PW); PW.to_csv('enh_piecewise.csv', index=False); print(PW.round(3).to_string())
# spline curves by age group (for figure): predicted relative to water = median, using imputation 1
from patsy import dmatrix
CUR = []
for oc, kind in [('DMFT', 'nb'), ('bleed', 'logit')]:
    for g, lab in [(None, 'All women'), (0, 'Age <30 y'), (1, 'Age ≥30 y')]:
        d1 = imps[0] if g is None else imps[0][imps[0].age30 == g]; d1 = d1.dropna(subset=[oc, 'water']).copy()
        knots = np.percentile(d1.water, [10, 50, 90])
        r = fit(kind, f'{oc} ~ cr(water, knots={list(knots)}, constraints="center") + {ADJ2}', d1)
        xs = np.linspace(np.percentile(d1.water, 1), np.percentile(d1.water, 99), 60)
        names = [c for c in r.params.index if c.startswith('cr(')]
        Xb = dmatrix(f'cr(xs, knots={list(knots)}, constraints="center") - 1', {'xs': np.r_[xs, np.median(d1.water)]}, return_type='dataframe').values
        Xb = Xb[:-1] - Xb[-1]; b = r.params[names].values; V = r.cov_params().loc[names, names].values
        eta = Xb @ b; se = np.sqrt(np.einsum('ij,jk,ik->i', Xb, V, Xb))
        for x, e, s in zip(xs, eta, se): CUR.append(dict(outcome=oc, group=lab, water=x, est=np.exp(e), lo=np.exp(e - 1.96 * s), hi=np.exp(e + 1.96 * s)))
pd.DataFrame(CUR).to_csv('enh_curves.csv', index=False)

# ---- D. subgroups: Q4 vs Q1 and per glass, with interaction p
SUBS = [('age30', 'Age', {0: '<30 y', 1: '≥30 y'}), ('bmi3', 'Pre-pregnancy BMI', {0: '<25', 1: '25–29.9', 2: '≥30'}),
        ('educ_c', 'Education', {0: '<diploma', 1: 'diploma', 2: 'university'}), ('_sesmed', 'SES index', {0: 'below median', 1: 'above median'}),
        ('_par', 'Previous pregnancies', {0: 'none', 1: '≥1'}), ('tobacco', 'Tobacco / SHS', {0: 'no', 1: 'yes'}),
        ('diabetes', 'Pre-existing diabetes', {0: 'no', 1: 'yes'}), ('_br2', 'Brushing', {0: '<2/day', 1: '≥2/day'}), ('_ssbhi', 'SSB intake', {0: '≤ median', 1: '> median'})]
ssbmed = df.ssb_gl.median(); sesmed = df.ses_index.median()
for di in imps:
    di['_sesmed'] = (di.ses_index > sesmed).astype(int); di['_par'] = (di.prev_c >= 1).astype(int); di['_br2'] = (di.brush_c == 2).astype(int); di['_ssbhi'] = (di.ssb_gl > ssbmed).astype(int)
SG = []
drop = {'age30': '', 'bmi3': '', 'educ_c': 'C(educ_c)', '_sesmed': '', '_par': 'C(prev_c)', 'tobacco': 'tobacco', 'diabetes': 'diabetes', '_br2': 'C(brush_c)', '_ssbhi': ''}
for oc, kind in [('DMFT', 'nb'), ('bleed', 'logit')]:
    for var, vlab, levs in SUBS:
        adj = ADJ2.replace(' + ' + drop[var], '') if drop[var] else ADJ2
        # interaction p (water continuous x subgroup)
        es, ss = [], []
        for di in imps:
            dd = di.dropna(subset=[oc, 'water']).copy(); dd['_m'] = dd[var]
            r = fit(kind, f'{oc} ~ water*C(_m) + {adj}', dd)
            it = [c for c in r.params.index if c.startswith('water:C(_m)')]
            # Wald test pooled approx: use first interaction term if binary, else joint via min p
            es.append(r.params[it].values); ss.append(r.cov_params().loc[it, it].values)
        qb = np.mean(es, axis=0); U = np.mean(ss, axis=0); Bv = np.cov(np.array(es).T, ddof=1) if len(qb) > 1 else np.var(np.array(es), ddof=1)
        T_ = U + (1 + 1 / len(imps)) * np.atleast_2d(Bv)
        W = float(qb @ np.linalg.solve(T_, qb)); p_int = stats.chi2.sf(W, len(qb))
        for lv, llab in levs.items():
            sub = lambda x, var=var, lv=lv: x[var] == lv
            a2 = adj
            try:
                rq = pooled(kind, f'{oc} ~ C(wq4, Treatment(0)) + {a2}', ['C(wq4, Treatment(0))[T.3]'], sub=sub)['C(wq4, Treatment(0))[T.3]']
                rc = pooled(kind, f'{oc} ~ water + {a2}', ['water'], sub=sub)['water']
            except Exception as e:
                print('fail', oc, var, lv, e); continue
            SG.append(dict(outcome=oc, variable=vlab, level=llab, n=rc['n'], q4=rq['est'], q4_lo=rq['lo'], q4_hi=rq['hi'], per=rc['est'], per_lo=rc['lo'], per_hi=rc['hi'], per_p=rc['p'], p_int=p_int))
SG = pd.DataFrame(SG); SG.to_csv('enh_subgroups.csv', index=False); print(SG.round(3).to_string())

# ---- E. AZAR-style beverage frequency categories -> DMFT
def fcat(x): return np.select([x <= 0, x < 1 / 7, x < 1], [0, 1, 2], 3).astype(float)
BEV = [('f_milk', 'Milk'), ('f_doogh', 'Doogh'), ('f_tea', 'Tea'), ('f_juice', 'Natural fruit juice'), ('ssbf', 'Sugar-sweetened beverages (soft/malt drinks, flavoured milk)')]
CATL = {0: 'Never', 1: 'Occasionally (<1/week)', 2: 'Weekly (≥1/week, <daily)', 3: 'Daily'}
for di in imps + [df]:
    for v, _ in BEV: di[v + '_c'] = np.where(di[v].isna(), np.nan, fcat(di[v].fillna(0)))
E, Edesc = [], []
dd0 = df[df.DMFT.notna() & df.water.notna()]
for v, lab in BEV:
    g = dd0.groupby(v + '_c').DMFT
    groups = [x.values for _, x in g if len(x) > 1]
    p_anova = stats.f_oneway(*groups).pvalue if len(groups) > 1 else np.nan
    for k in range(4):
        x = dd0[dd0[v + '_c'] == k].DMFT
        Edesc.append(dict(beverage=lab, category=CATL[k], n=len(x), pct=100 * len(x) / dd0[v + '_c'].notna().sum(), dmft=f'{x.mean():.2f} ± {x.std():.2f}' if len(x) > 1 else '–', p_anova=p_anova))
    for mlab, adj in [('Model 1 (crude)', ''), ('Model 2 (age, SES quintile, brushing)', 'age + C(ses_q5) + C(brush_c)'), ('Model 3 (full + water)', ADJ2 + ' + water')]:
        levels = [k for k in range(3) if (dd0[v + '_c'] == k).sum() >= 15]
        terms = [f'C({v}_c, Treatment(3))[T.{float(k)}]' for k in levels]
        tail = (' + ' + adj) if adj else ''
        for oc in ['DMFT', 'D', 'F']:
            try:
                r = pooled('nb', f'{oc} ~ C({v}_c, Treatment(3)){tail}', terms, data=(df if adj == '' else None))
            except Exception as e:
                print('fail', v, oc, e); continue
            for k, t in zip(levels, terms):
                o = r[t]; E.append(dict(beverage=lab, outcome=oc, model=mlab, category=CATL[k], irr=o['est'], lo=o['lo'], hi=o['hi'], p=o['p'], n=o['n']))
pd.DataFrame(E).to_csv('enh_bev_freq_models.csv', index=False); pd.DataFrame(Edesc).to_csv('enh_bev_freq_desc.csv', index=False)
print(pd.DataFrame(Edesc).to_string()); print(pd.DataFrame(E).query("outcome=='DMFT'").round(3).to_string())

# ---- F. plain water vs total water
F_ = []
for oc, kind in OUT:
    for ex, lab in [('water', 'Plain water'), ('totwater', 'Total water (plain + tea, SSB, milk, doogh)'), ('nonwater_gl', 'Beverages other than water')]:
        o = pooled(kind, f'{oc} ~ {ex} + {ADJ2}', [ex])[ex]; o5 = summarize(kind, o['b'] * G500, o['se'] * G500, o['p'])
        F_.append(dict(outcome=oc, exposure=lab, est=o5['est'], lo=o5['lo'], hi=o5['hi'], p=o5['p'], n=o['n']))
F_ = pd.DataFrame(F_); F_.to_csv('enh_plain_vs_total.csv', index=False); print(F_.round(3).to_string())
json.dump({'Q': list(Q), 'qlab': qlab, 'ml_per_glass': ML_PER_GLASS}, open('enh_meta.json', 'w'), ensure_ascii=False)
