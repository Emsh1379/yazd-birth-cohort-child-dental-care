"""
Objective 1 - Step 2: statistical analysis (first-trimester / enrolment visit only; no longitudinal models).

Design follows the PERSIAN Birth Cohort papers and their analysis code
(github.com/GolnazRezaei80/Maternal-SES-Child-Growth; github.com/GolnazRezaei80/Preterm-Child-Growth):
  * SES = PERSIAN Birth Cohort SES index in quintiles within the Yazd site (SES_Yazd, supplied by the cohort data center),
    entered as categories (i.SES, reference = very low) as in the maternal-SES
    paper; the linear quintile term (c.SES) of the preterm paper is a sensitivity analysis
  * recruitment center entered as a categorical term (i.center)
  * missing-data assessment: proportions, Little's MCAR test, comparison of complete vs incomplete records
  * multiple imputation by chained equations with predictive mean matching (knn 5), 20 imputed data sets, Rubin's rules
  * interaction terms considered significant at p < 0.1; if none is significant, confounders are also screened with the
    change-in-estimate criterion (backward deletion, > 10% change in the exposure coefficient)
  * predicted margins and contrasts (Stata "margins") pooled over imputations
  * multiple-imputation vs complete-case comparison
Outcomes: DMFT, D, M, F (negative binomial, IRR) and gum bleeding (logistic, OR).
"""
import os, json, warnings
import numpy as np, pandas as pd
import statsmodels.api as sm, statsmodels.formula.api as smf
from statsmodels.imputation.mice import MICEData
from scipy import stats
from patsy import dmatrix
warnings.filterwarnings('ignore')
np.random.seed(2026)
M_IMP = int(os.environ.get('NIMP', 20))

df = pd.read_csv('out/analytic_obj1.csv')
df['water_hi'] = df.water.clip(upper=df.water.quantile(0.995))

# ------------------------------------------------------------------ model specifications
COV = 'bmi + gravidity + tobacco + diabetes + C(brush) + C(floss) + dentvisit'   # herbal intake removed (co-author review)   # dental visit in this pregnancy added (reviewer check)
M1 = 'age + C(ses_q5)'   # recruitment center removed (co-author review); kept only as an auxiliary variable in the imputation model                                            # minimal: age, SES (i.SES), center (i.center)
M2 = M1 + ' + ' + COV                                                          # DAG-based full adjustment (main model)
M1c = 'age + ses_q5'; M2c = M1c + ' + ' + COV                      # SES as a linear quintile term (c.SES)
SEST = [f'C(ses_q5)[T.{k}.0]' for k in (2, 3, 4, 5)]
BEV = ' + tea_gl + ssb_gl + milk_gl + doogh_gl + sugar25'
M3 = M2 + BEV                                                                  # + other beverages and sugar

# ------------------------------------------------------------------ multiple imputation (MICE, predictive mean matching)
IMPV = ['age', 'ses_q5', 'center', 'bmi', 'gravidity', 'tobacco', 'diabetes', 'brush', 'floss', 'herbal', 'educ3', 'ses_pca', 'ses_mca', 'ses_q5_all', 'ses_q5_mca', 'dentvisit', 'nausea', 'rural3',
        'tea_gl', 'ssb_gl', 'soda_gl', 'juice_gl', 'milk_gl', 'doogh_gl', 'sugar25']
AUX = ['water', 'DMFT', 'D', 'M', 'F', 'bleed', 'dentures', 'ga_enrol']
work = df[IMPV + AUX].copy()
CACHE = f'out/imputed_{M_IMP}_v4_cohortSES.pkl'
if os.path.exists(CACHE) and not os.environ.get('REIMPUTE'):
    imps = pd.read_pickle(CACHE)         # re-use the stored imputations (same seed, same data)
else:
    mice = MICEData(work, k_pmm=5)
    mice.update_all(10)                  # burn-in
    imps = []
    for m in range(M_IMP):
        mice.update_all(5)               # 5 further cycles between stored data sets
        di = df.copy()
        for v in IMPV:
            di[v] = mice.data[v].values  # impute covariates only; exposure/outcomes keep observed values
        for v in ['ses_q5', 'ses_q5_all', 'ses_q5_mca', 'brush', 'floss', 'educ3', 'center', 'rural3']:
            di[v] = di[v].round()
        di['other_drinks_gl'] = di.tea_gl + di.ssb_gl + di.milk_gl + di.doogh_gl
        di['total_fluid_gl'] = di.water + di.other_drinks_gl
        imps.append(di)
    pd.to_pickle(imps, CACHE)
df['other_drinks_gl'] = df.tea_gl + df.ssb_gl + df.milk_gl + df.doogh_gl

def rubin(es, ses):
    es, ses = np.asarray(es, float), np.asarray(ses, float); m = len(es)
    q = es.mean(); u = (ses ** 2).mean(); b = es.var(ddof=1) if m > 1 else 0.0
    t = u + (1 + 1 / m) * b
    if b > 0:
        r = (1 + 1 / m) * b / u; dfree = (m - 1) * (1 + 1 / r) ** 2
        p = 2 * stats.t.sf(abs(q / np.sqrt(t)), dfree)
    else:
        p = 2 * stats.norm.sf(abs(q / np.sqrt(t)))
    return q, np.sqrt(t), p

def fit(kind, f, d):
    if kind == 'nb':
        return smf.negativebinomial(f, d).fit(disp=0, maxiter=300)
    if kind == 'logit':
        return smf.logit(f, d).fit(disp=0)
    if kind == 'poisson':
        return smf.glm(f, d, family=sm.families.Poisson()).fit(cov_type='HC1')

def pooled(kind, f, terms, data=None, sub=None, need=('water',)):
    oc = f.split('~')[0].strip(); res = {t: ([], []) for t in terms}; n = None
    sets = imps if data is None else [data]
    for d in sets:
        d2 = d if sub is None else d[sub(d)]
        d2 = d2.dropna(subset=[oc, *need])
        r = fit(kind, f, d2); n = int(r.nobs)
        for t in terms:
            res[t][0].append(r.params[t]); res[t][1].append(r.bse[t])
    out = {}
    for t in terms:
        b, se, p = rubin(*res[t])
        out[t] = dict(b=b, se=se, est=np.exp(b), lo=np.exp(b - 1.96 * se), hi=np.exp(b + 1.96 * se), p=p, n=n)
    return out

def wald_pooled(kind, f, prefix, sub=None):
    """Pooled multivariate Wald test (Rubin's rules for vectors, D1 statistic) for all terms starting with prefix."""
    oc = f.split('~')[0].strip(); B, V = [], []
    for d in imps:
        d2 = d if sub is None else d[sub(d)]
        r = fit(kind, f, d2.dropna(subset=[oc, 'water']))
        t = [c for c in r.params.index if c.startswith(prefix)]
        B.append(r.params[t].values); V.append(r.cov_params().loc[t, t].values)
    B = np.array(B); qb = B.mean(0); U = np.mean(V, 0); k = len(qb); m = len(B)
    Bv = np.atleast_2d(np.cov(B.T, ddof=1)) if m > 1 else np.zeros((k, k))
    rm = (1 + 1 / m) * np.trace(Bv @ np.linalg.inv(U)) / k
    D1 = float(qb @ np.linalg.solve(U, qb)) / (k * (1 + rm))
    t = k * (m - 1)
    if rm <= 0:
        v1 = 1e6
    elif t > 4:
        v1 = 4 + (t - 4) * (1 + (1 - 2 / t) / rm) ** 2
    else:
        v1 = t * (1 + 1 / k) * (1 + 1 / rm) ** 2 / 2
    return float(stats.f.sf(D1, k, v1))

OUT = [('DMFT', 'nb'), ('D', 'nb'), ('M', 'nb'), ('F', 'nb'), ('bleed', 'logit')]
R = []
def add(section, oc, model, term, o, **kw):
    R.append(dict(section=section, outcome=oc, model=model, term=term, est=o['est'], lo=o['lo'], hi=o['hi'], p=o['p'], n=o['n'], b=o['b'], se=o['se'], **kw))

# ------------------------------------------------------------------ A. main models: water per glass/day
MODELS = [('Crude', ''), ('Model 1: age, SES', M1), ('Model 2: fully adjusted', M2), ('Model 3: Model 2 + other beverages and sugar', M3)]
for oc, kind in OUT:
    for lab, adj in MODELS:
        f = f'{oc} ~ water' + (f' + {adj}' if adj else '')
        o = pooled(kind, f, ['water'], data=df if adj == '' else None)['water']
        add('A_main', oc, lab, 'water', o)

# ------------------------------------------------------------------ B. water quartiles + P-trend (Model 2)
Qc = df.water.quantile([.25, .5, .75]).values
qmed = df.groupby('water_q').water.median().values
for d in imps + [df]:
    d['wq_med'] = d.water_q.map(dict(zip(range(1, 5), qmed)))
for oc, kind in OUT:
    for lab, adj in [('Crude', ''), ('Model 2: fully adjusted', M2)]:
        tail = f' + {adj}' if adj else ''
        r = pooled(kind, f'{oc} ~ C(water_q, Treatment(1)){tail}', [f'C(water_q, Treatment(1))[T.{k}.0]' for k in (2, 3, 4)], data=df if adj == '' else None)
        tr = pooled(kind, f'{oc} ~ wq_med{tail}', ['wq_med'], data=df if adj == '' else None)['wq_med']
        for k in (2, 3, 4):
            add('B_quartile', oc, lab, f'Q{k}', r[f'C(water_q, Treatment(1))[T.{k}.0]'], p_trend=tr['p'])

# ------------------------------------------------------------------ C. water and other liquid beverages
for oc, kind in OUT:
    r = pooled(kind, f'{oc} ~ water{BEV} + {M2}', ['water', 'tea_gl', 'ssb_gl', 'milk_gl', 'doogh_gl', 'sugar25'])
    for t, o in r.items():
        add('C_beverages_mutual', oc, 'Model 3 (mutually adjusted)', t, o)
    r = pooled(kind, f'{oc} ~ water + soda_gl + juice_gl + tea_gl + milk_gl + doogh_gl + sugar25 + {M2}', ['soda_gl', 'juice_gl'])
    for t, o in r.items():
        add('C_beverages_mutual', oc, 'Model 3b (soft drinks and juice separately)', t, o)
    for ex, lab in [('water', 'Plain water'), ('other_drinks_gl', 'Other drinks (tea, SSB, milk, doogh)'), ('total_fluid_gl', 'Total fluid (water + other drinks)')]:
        o = pooled(kind, f'{oc} ~ {ex} + {M2}' + (' + sugar25' if ex != 'water' else ''), [ex], need=('water', ex) if ex != 'water' else ('water',))[ex]
        add('C_plain_vs_total', oc, 'Model 2' + (' + total sugar' if ex != 'water' else ''), lab, o)

# ------------------------------------------------------------------ D. SES and center: distribution, effects, effect modification
DES = []
base = df[df.water.notna() & df.DMFT.notna()]
for var, labs in [('ses_q5', {1: 'Very low', 2: 'Low', 3: 'Intermediate', 4: 'High', 5: 'Very high'}), ('center', {1: 'Center 1', 2: 'Center 2', 3: 'Center 3', 4: 'Center 4'})]:
    for k, lab in labs.items():
        g = base[base[var] == k]; gb = df[df.water.notna() & df.bleed.notna() & (df[var] == k)]
        DES.append(dict(var=var, level=lab, n=len(g), water=f'{g.water.median():.2f} ({g.water.quantile(.25):.2f}–{g.water.quantile(.75):.2f})',
                        DMFT=f'{g.DMFT.mean():.1f} ({g.DMFT.std():.1f})', D=f'{g.D.mean():.1f}', M=f'{g.M.mean():.1f}', F=f'{g.F.mean():.1f}',
                        bleed=f'{int(gb.bleed.sum())} ({100 * gb.bleed.mean():.1f})'))
    DES.append(dict(var=var, level='P value', n='', water=f"{stats.kruskal(*[base[base[var] == k].water for k in labs]).pvalue:.3g}",
                    DMFT=f"{stats.kruskal(*[base[base[var] == k].DMFT for k in labs]).pvalue:.3g}", D='', M='', F='',
                    bleed=f"{stats.chi2_contingency(pd.crosstab(df[df.water.notna()][var], df[df.water.notna()].bleed))[1]:.3g}"))
pd.DataFrame(DES).to_csv('out/ses_center_descriptive.csv', index=False)
for oc, kind in OUT:
    r = pooled(kind, f'{oc} ~ water + {M2c}', ['ses_q5'])
    for t, o in r.items():
        add('D_ses_center_effects', oc, 'Model 2', t, o)
    r = pooled(kind, f'{oc} ~ water + {M2}', SEST)
    for t, o in r.items():
        add('D_ses_categories', oc, 'Model 2 (i.SES)', t.replace('C(ses_q5)', 'C(ses_q5, Treatment(1))'), o)
    add('D_ses_overall', oc, 'Model 2 (i.SES)', 'SES (4 df Wald)', dict(est=np.nan, lo=np.nan, hi=np.nan, n=np.nan, b=np.nan, se=np.nan,
        p=wald_pooled(kind, f'{oc} ~ water + {M2}', 'C(ses_q5)')))
INT = []
for oc, kind in [('DMFT', 'nb'), ('bleed', 'logit')]:
    p_ses = pooled(kind, f'{oc} ~ water*ses_q5 + {M2c}', ['water:ses_q5'])['water:ses_q5']
    p_sesi = wald_pooled(kind, f'{oc} ~ water*C(ses_q5) + {M2}', 'water:C(ses_q5)')
    INT.append(dict(outcome=oc, modifier='SES quintile, linear (water × c.SES, 1 df)', p_int=p_ses['p'], ratio_per_quintile=p_ses['est']))
    INT.append(dict(outcome=oc, modifier='SES quintile, categorical (water × i.SES, 4 df)', p_int=p_sesi, ratio_per_quintile=np.nan))
    for k, lab in {1: 'Very low', 2: 'Low', 3: 'Intermediate', 4: 'High', 5: 'Very high'}.items():
        o = pooled(kind, f'{oc} ~ water + {M2.replace("C(ses_q5) + ", "")}', ['water'], sub=lambda d, k=k: d.ses_q5 == k)['water']
        add('D_stratified', oc, 'SES ' + lab, 'water', o)
pd.DataFrame(INT).to_csv('out/interactions.csv', index=False)

# ------------------------------------------------------------------ E. dose-response (restricted cubic spline, imputation 1 + pooled test)
CUR, NL = [], {}
for oc, kind in [('DMFT', 'nb'), ('bleed', 'logit')]:
    d1 = imps[0].dropna(subset=[oc, 'water']).copy(); d1['w'] = d1.water_hi
    kn = list(np.percentile(d1.w, [10, 50, 90]))
    r = fit(kind, f'{oc} ~ cr(w, knots={kn}, constraints="center") + {M2}', d1)
    rl = fit(kind, f'{oc} ~ w + {M2}', d1)
    NL[oc] = float(stats.chi2.sf(2 * (r.llf - rl.llf), 1))
    xs = np.linspace(np.percentile(d1.w, 1), np.percentile(d1.w, 99), 80); ref = float(np.median(d1.w))
    nm = [c for c in r.params.index if c.startswith('cr(')]
    Xb = dmatrix(f'cr(xs, knots={kn}, constraints="center") - 1', {'xs': np.r_[xs, ref]}, return_type='dataframe').values
    Xb = Xb[:-1] - Xb[-1]; b = r.params[nm].values; V = r.cov_params().loc[nm, nm].values
    eta = Xb @ b; se = np.sqrt(np.einsum('ij,jk,ik->i', Xb, V, Xb))
    for x, e, s_ in zip(xs, eta, se):
        CUR.append(dict(outcome=oc, water=x, est=np.exp(e), lo=np.exp(e - 1.96 * s_), hi=np.exp(e + 1.96 * s_), ref=ref))
pd.DataFrame(CUR).to_csv('out/spline_curves.csv', index=False)

# ------------------------------------------------------------------ F. sensitivity analyses (Model 2)
cc_vars = ['age', 'ses_q5', 'bmi', 'gravidity', 'tobacco', 'diabetes', 'brush', 'floss', 'dentvisit']
SENS = [('Main analysis (MI, Model 2)', dict()),
        ('Complete-case analysis', dict(data=df, sub=lambda d: d[cc_vars].notna().all(axis=1))),
        ('SES as a linear quintile term (c.SES)', dict(adj=M2c)),
        ('SES quintiles across all cohort sites (SES_ALL)', dict(adj=M2.replace('C(ses_q5)', 'C(ses_q5_all)'))),
        ('SES by the study-derived MCA index (quintiles)', dict(adj=M2.replace('C(ses_q5)', 'C(ses_q5_mca)'))),
        ('SES as the continuous study MCA score', dict(adj=M2.replace('C(ses_q5)', 'ses_mca'))),
        ('SES by asset PCA index instead of MCA', dict(adj=M2.replace('C(ses_q5)', 'ses_pca'))),
        ('+ education added separately', dict(adj=M2 + ' + C(educ3)')),
        ('Enrolled before 14 weeks of gestation', dict(sub=lambda d: d.ga_enrol < 14)),
        ('Excluding inconsistent tooth counts', dict(sub=lambda d: d.inconsistent_count != 1)),
        ('Excluding pre-existing diabetes', dict(sub=lambda d: d.diabetes != 1, adj=M2.replace(' + diabetes', ''))),
        ('Excluding denture wearers', dict(sub=lambda d: d.dentures != 1)),
        ('Excluding water > 12 glasses/day', dict(sub=lambda d: d.water <= 12)),
        ('Without dental visit (previous Model 2)', dict(adj=M2.replace(' + dentvisit', ''))),
        ('+ severe nausea/vomiting in pregnancy', dict(adj=M2 + ' + nausea')),
        ('+ rural residence', dict(adj=M2 + ' + C(rural3)')),
        ('+ nausea/vomiting and rural residence', dict(adj=M2 + ' + nausea + C(rural3)'))]
for lab, kw in SENS:
    adj = kw.get('adj', M2)
    for oc, kind in [('DMFT', 'nb'), ('bleed', 'logit')]:
        o = pooled(kind, f'{oc} ~ water + {adj}', ['water'], data=kw.get('data'), sub=kw.get('sub'))['water']
        add('F_sensitivity', oc, lab, 'water', o)
o = pooled('poisson', f'DMFT ~ water + {M2}', ['water'])['water']; add('F_sensitivity', 'DMFT', 'Poisson with robust SE', 'water', o)
df['bleed_freq'] = (df.bleed_ord >= 3).astype(float).where(df.bleed_ord.notna())
for d in imps: d['bleed_freq'] = df.bleed_freq.values; d['bleed_T1q'] = df.bleed_T1q.values
o = pooled('logit', f'bleed_freq ~ water + {M2}', ['water'])['water']; add('F_sensitivity', 'bleed', 'Bleeding often/almost always (vs less)', 'water', o)
o = pooled('logit', f'bleed_T1q ~ water + {M2}', ['water'])['water']; add('F_sensitivity', 'bleed', 'Bleeding item of the first-trimester questionnaire', 'water', o)


# ------------------------------------------------------------------ G. missing-data assessment (maternal-SES paper: proportions, Little's MCAR test, t / chi-square tests)
def em_mvn(Y, iters=500, tol=1e-8):
    """Maximum-likelihood mean and covariance of a multivariate normal with missing values (EM algorithm)."""
    n, p = Y.shape; mu = np.nanmean(Y, 0); S = np.diag(np.nanvar(Y, 0))
    obs = ~np.isnan(Y)
    for _ in range(iters):
        T1 = np.zeros(p); T2 = np.zeros((p, p))
        for pat in np.unique(obs, axis=0):
            rows = (obs == pat).all(1); o, m_ = pat, ~pat; Yo = Y[rows][:, o]
            Yh = np.zeros((rows.sum(), p)); Yh[:, o] = Yo; C = np.zeros((p, p))
            if m_.any():
                B = S[np.ix_(m_, o)] @ np.linalg.inv(S[np.ix_(o, o)])
                Yh[:, m_] = mu[m_] + (Yo - mu[o]) @ B.T
                C[np.ix_(m_, m_)] = S[np.ix_(m_, m_)] - B @ S[np.ix_(o, m_)]
            T1 += Yh.sum(0); T2 += Yh.T @ Yh + rows.sum() * C
        mu_new = T1 / n; S_new = T2 / n - np.outer(mu_new, mu_new)
        done = np.abs(mu_new - mu).max() < tol and np.abs(S_new - S).max() < tol
        mu, S = mu_new, S_new
        if done: break
    return mu, S
def little_mcar(D):
    """Little (1988): d2 = sum_j n_j (ybar_j - mu_j)' S_j^-1 (ybar_j - mu_j); df = sum_j p_j - p."""
    Y = D.values.astype(float); mu, S = em_mvn(Y); obs = ~np.isnan(Y); d2 = 0.0; dfree = 0
    pats = np.unique(obs, axis=0)
    for pat in pats:
        rows = (obs == pat).all(1); o = pat
        if not o.any(): continue
        diff = Y[rows][:, o].mean(0) - mu[o]
        d2 += rows.sum() * diff @ np.linalg.solve(S[np.ix_(o, o)], diff); dfree += o.sum()
    dfree -= Y.shape[1]
    return dict(chi2=float(d2), df=int(dfree), p=float(stats.chi2.sf(d2, dfree)), n_patterns=int(len(pats)), n=int(len(Y)))
ana = df[df.water.notna() & df.DMFT.notna()].copy()
MV = ['water', 'DMFT', 'bleed', 'age', 'center', 'ses_q5', 'bmi', 'gravidity', 'tobacco', 'diabetes', 'brush', 'floss', 'dentvisit']   # center kept here: it predicts missingness (diagnostics and imputation only)
MISS = {'little_all': little_mcar(ana[MV])}
for v in ['ses_q5', 'bmi', 'tobacco', 'dentvisit']:         # Stata: mcartest v = auxiliary variables
    MISS[f'little_{v}'] = little_mcar(ana[[v, 'water', 'DMFT', 'age', 'center']])
cmp = []
inc = ana[['age', 'ses_q5', 'bmi', 'gravidity', 'tobacco', 'diabetes', 'brush', 'floss', 'dentvisit']].isna().any(axis=1)
for v, lab, kind in [('water', 'Water intake, glasses/day', 'c'), ('DMFT', 'DMFT', 'c'), ('D', 'Decayed teeth', 'c'), ('F', 'Filled teeth', 'c'), ('bleed', 'Gum bleeding, %', 'b'),
                     ('age', 'Age, years', 'c'), ('gravidity', 'Gravidity', 'c'), ('center', 'Center 1, %', 'center'), ('ses_q5', 'SES quintile (1–5)', 'c')]:
    a, b = ana.loc[~inc, v].dropna(), ana.loc[inc, v].dropna()
    if kind == 'c':
        p = stats.ttest_ind(a, b, equal_var=False).pvalue; ca, cb = f'{a.mean():.2f} ({a.std():.2f})', f'{b.mean():.2f} ({b.std():.2f})'
    elif kind == 'b':
        p = stats.chi2_contingency(pd.crosstab(ana[v], inc))[1]; ca, cb = f'{100 * a.mean():.1f}', f'{100 * b.mean():.1f}'
    else:
        p = stats.chi2_contingency(pd.crosstab(ana[v], inc))[1]; ca, cb = f'{100 * (a == 1).mean():.1f}', f'{100 * (b == 1).mean():.1f}'
    cmp.append(dict(variable=lab, complete=ca, incomplete=cb, p=p))
MISS['n_complete'] = int((~inc).sum()); MISS['n_incomplete'] = int(inc.sum())
pd.DataFrame(cmp).to_csv('out/missing_compare.csv', index=False)
mp = ana[['ses_q5', 'bmi', 'gravidity', 'tobacco', 'brush', 'floss', 'dentvisit', 'nausea', 'rural3', 'purifier', 'leisure_pa', 'tea_gl', 'ssb_gl', 'milk_gl', 'doogh_gl', 'sugar25']].isna()
pd.DataFrame({'n_missing': mp.sum(), 'pct_missing': 100 * mp.mean()}).to_csv('out/missing_by_variable.csv')
json.dump(MISS, open('out/missing_tests.json', 'w'), indent=1)

# ------------------------------------------------------------------ H. change-in-estimate confounder screening (backward deletion, > 10%)
# Applied only because no water interaction reached p < 0.1 (maternal-SES paper).
CAND = ['age', 'C(ses_q5)', 'bmi', 'gravidity', 'tobacco', 'diabetes', 'C(brush)', 'C(floss)', 'dentvisit']
def beta_mi(kind, f):
    return float(np.mean([fit(kind, f, d.dropna(subset=[f.split('~')[0].strip(), 'water'])).params['water'] for d in imps]))
CIE, CIE_FINAL = [], {}
for oc, kind in [('DMFT', 'nb'), ('bleed', 'logit')]:
    keep = CAND.copy(); full = beta_mi(kind, f'{oc} ~ water + ' + ' + '.join(keep)); step = 0
    while keep:
        ch = {v: beta_mi(kind, f'{oc} ~ water' + ''.join(' + ' + w for w in keep if w != v)) for v in keep}
        pc = {v: 100 * abs(b - full) / abs(full) for v, b in ch.items()}
        v = min(pc, key=pc.get); step += 1
        if pc[v] >= 10:
            CIE.append(dict(outcome=oc, step=step, variable=v.replace('C(', '').replace(')', ''), change_pct=pc[v], action='kept (stop)')); break
        CIE.append(dict(outcome=oc, step=step, variable=v.replace('C(', '').replace(')', ''), change_pct=pc[v], action='removed')); keep.remove(v)
    CIE_FINAL[oc] = keep
    adj = ' + '.join(keep)
    o = pooled(kind, f'{oc} ~ water' + (f' + {adj}' if adj else ''), ['water'])['water']
    add('A_cie', oc, 'Change-in-estimate model: ' + (', '.join(k.replace('C(', '').replace(')', '') for k in keep) or 'crude'), 'water', o)
pd.DataFrame(CIE).to_csv('out/cie_steps.csv', index=False)

# ------------------------------------------------------------------ I. predicted margins and contrasts (average predictions, delta method, Rubin's rules)
def margins(kind, f, scenarios, ref, need=('water',)):
    oc = f.split('~')[0].strip(); est = {k: ([], []) for k in scenarios}; con = {k: ([], []) for k in scenarios if k != ref}
    for d in imps:
        r = fit(kind, f, d.dropna(subset=[oc, *need])); names = [c for c in r.model.exog_names if c != 'alpha']; X0 = r.model.exog
        b = r.params[names].values; V = r.cov_params().loc[names, names].values; G = {}
        for k, setter in scenarios.items():
            X = X0.copy(); setter(X, names); eta = X @ b
            if kind == 'nb':
                mu = np.exp(eta); g = (mu[:, None] * X).mean(0)
            else:
                mu = 1 / (1 + np.exp(-eta)); g = ((mu * (1 - mu))[:, None] * X).mean(0)
            G[k] = (mu.mean(), g)
            est[k][0].append(mu.mean()); est[k][1].append(np.sqrt(g @ V @ g))
        for k in con:
            dg = G[k][1] - G[ref][1]; con[k][0].append(G[k][0] - G[ref][0]); con[k][1].append(np.sqrt(dg @ V @ dg))
    outp = []
    for k in scenarios:
        q, se, _ = rubin(*est[k]); row = dict(scenario=k, pred=q, pred_lo=q - 1.96 * se, pred_hi=q + 1.96 * se)
        if k != ref:
            c_, cse, cp = rubin(*con[k]); row.update(contrast=c_, c_lo=c_ - 1.96 * cse, c_hi=c_ + 1.96 * cse, c_p=cp)
        outp.append(row)
    return outp
def set_water(v):
    def f(X, names): X[:, names.index('water')] = v
    return f
def set_ses(k):
    def f(X, names):
        for j in (2, 3, 4, 5): X[:, names.index(f'C(ses_q5)[T.{j}.0]')] = 1.0 if j == k else 0.0
    return f
MAR = []
for oc, kind in OUT:
    scale = 1 if oc != 'bleed' else 100
    for r in margins(kind, f'{oc} ~ water + {M2}', {f'{v} glasses/day': set_water(v) for v in (1, 2, 3, 4, 6, 8)}, '1 glasses/day'):
        MAR.append(dict(outcome=oc, by='water', **{k: (v * scale if isinstance(v, float) and k != 'c_p' else v) for k, v in r.items()}))
    for r in margins(kind, f'{oc} ~ water + {M2}', {lab: set_ses(k) for k, lab in {1: 'Very low', 2: 'Low', 3: 'Intermediate', 4: 'High', 5: 'Very high'}.items()}, 'Very low'):
        MAR.append(dict(outcome=oc, by='ses', **{k: (v * scale if isinstance(v, float) and k != 'c_p' else v) for k, v in r.items()}))
pd.DataFrame(MAR).to_csv('out/margins.csv', index=False)

# ------------------------------------------------------------------ J. upgrades requested after review
from statsmodels.miscmodels.ordinal_model import OrderedModel
from statsmodels.discrete.truncated_model import TruncatedLFNegativeBinomialP
from patsy import dmatrices
UP = []
def upadd(section, oc, model, term, est, lo, hi, p, n, **kw):
    UP.append(dict(section=section, outcome=oc, model=model, term=term, est=est, lo=lo, hi=hi, p=p, n=n, **kw))
def pool_list(bs, ses):
    b, se, p = rubin(bs, ses); return np.exp(b), np.exp(b - 1.96 * se), np.exp(b + 1.96 * se), p, b, se

# J1. ordinal logistic model for the 4-level bleeding item + binary logits at each cut-point (proportional-odds check)
bs, ses = [], []; th = []
for d in imps:
    d2 = d.dropna(subset=['bleed_ord', 'water']).copy(); d2['bleed_ord'] = d2.bleed_ord.astype(int)
    y, X = dmatrices(f'bleed_ord ~ water + {M2}', d2, return_type='dataframe'); X = X.drop(columns='Intercept')
    r = OrderedModel(y.iloc[:, 0], X, distr='logit').fit(method='bfgs', disp=0, maxiter=2000)
    bs.append(r.params['water']); ses.append(r.bse['water']); nn = len(d2)
e, lo, hi, p, b, se = pool_list(bs, ses); upadd('J_ordinal', 'bleed_ord', 'Ordinal logistic (proportional odds), Model 2', 'water', e, lo, hi, p, nn)
for cut, lab in [(2, '≥ sometimes vs never/rarely'), (3, '≥ often vs less'), (4, 'almost always vs less')]:
    for d in imps + [df]:
        d[f'bl_ge{cut}'] = (df.bleed_ord >= cut).astype(float).where(df.bleed_ord.notna()).values
    o = pooled('logit', f'bl_ge{cut} ~ water + {M2}', ['water'])['water']
    upadd('J_ordinal', 'bleed_ord', f'Binary logistic: {lab}', 'water', o['est'], o['lo'], o['hi'], o['p'], o['n'])

# J2. two-part (hurdle) models for D, M and F: logistic for any affected tooth, zero-truncated negative binomial for the count
for oc in ['D', 'M', 'F']:
    a1, a2, c1, c2 = [], [], [], []
    for d in imps:
        d2 = d.dropna(subset=[oc, 'water']).copy(); d2['any_'] = (d2[oc] > 0).astype(float)
        r1 = fit('logit', f'any_ ~ water + {M2}', d2); a1.append(r1.params['water']); a2.append(r1.bse['water'])
        pos = d2[d2[oc] > 0]
        y, X = dmatrices(f'{oc} ~ water + {M2}', pos, return_type='dataframe')
        r2 = TruncatedLFNegativeBinomialP(y.iloc[:, 0], X, truncation=0).fit(disp=0, maxiter=500, method='bfgs')
        c1.append(r2.params['water']); c2.append(r2.bse['water']); npos = len(pos); nall = len(d2)
    e, lo, hi, p, _, _ = pool_list(a1, a2); upadd('J_hurdle', oc, 'Part 1: any affected tooth (OR)', 'water', e, lo, hi, p, nall, n_pos=npos)
    e, lo, hi, p, _, _ = pool_list(c1, c2); upadd('J_hurdle', oc, 'Part 2: number among women with ≥ 1 (IRR, zero-truncated NB)', 'water', e, lo, hi, p, npos)

# J3. multiple testing: Benjamini-Hochberg false discovery rate across the secondary outcomes (D, M, F, bleeding), Model 2
Rtmp = pd.DataFrame(R); sec = Rtmp[(Rtmp.section == 'A_main') & (Rtmp.model == 'Model 2: fully adjusted') & Rtmp.outcome.isin(['D', 'M', 'F', 'bleed'])]
pv = sec.p.values; order = np.argsort(pv); q = np.empty_like(pv); m_ = len(pv); prev = 1.0
for rank, i in list(enumerate(order, 1))[::-1]:
    prev = min(prev, pv[i] * m_ / rank); q[i] = prev
FDR = dict(zip(sec.outcome, q)); FDR['DMFT'] = np.nan

# J4. effect modification by home water purifier and water source (women with the item recorded; other covariates imputed)
def strat_int(kind, oc, mod, levels):
    """water effect within each level of a categorical modifier + pooled Wald test of the interaction."""
    res = {k: ([], []) for k in levels}; B, V = [], []
    for d in imps:
        d2 = d.copy(); d2[mod] = df[mod].values if mod in df else d[mod].values; d2 = d2.dropna(subset=[oc, 'water', mod])
        r = fit(kind, f'{oc} ~ water*C({mod}) + {M2}', d2); cov = r.cov_params()
        it = [c for c in r.params.index if c.startswith(f'water:C({mod})')]
        B.append(r.params[it].values); V.append(cov.loc[it, it].values)
        for k in levels:
            t = 'water' if k == levels[0] else f'water:C({mod})[T.{k}.0]'
            b = r.params['water'] + (r.params[t] if t != 'water' else 0)
            v = cov.loc['water', 'water'] + ((cov.loc[t, t] + 2 * cov.loc['water', t]) if t != 'water' else 0)
            res[k][0].append(b); res[k][1].append(np.sqrt(v))
        nn = len(d2)
    Bm = np.array(B); qb = Bm.mean(0); U = np.mean(V, 0); kk = len(qb); m = len(Bm)
    Bv = np.atleast_2d(np.cov(Bm.T, ddof=1)); rm = (1 + 1 / m) * np.trace(Bv @ np.linalg.inv(U)) / kk
    D1 = float(qb @ np.linalg.solve(U, qb)) / (kk * (1 + rm)); tt = kk * (m - 1)
    v1 = 4 + (tt - 4) * (1 + (1 - 2 / tt) / rm) ** 2 if tt > 4 else tt * (1 + 1 / kk) * (1 + 1 / rm) ** 2 / 2
    pint = float(stats.f.sf(D1, kk, v1))
    for k in levels:
        e, lo, hi, p, _, _ = pool_list(*res[k])
        n_k = int(((df[mod] == k) & df[oc].notna() & df.water.notna()).sum())
        upadd('J_modifier', oc, f'{mod}={k}', 'water', e, lo, hi, p, n_k, p_int=pint, n_total=nn)
df['nontap'] = (df.wsource > 0).astype(float).where(df.wsource.notna())
for oc, kind in [('DMFT', 'nb'), ('D', 'nb'), ('F', 'nb'), ('bleed', 'logit')]:
    strat_int(kind, oc, 'purifier', [0, 1])
    strat_int(kind, oc, 'purifier3', [0, 1, 2])
    for d in imps + [df]:
        d['nontap'] = (df.wsource > 0).astype(float).where(df.wsource.notna()).values
    strat_int(kind, oc, 'nontap', [0, 1])

# J5. negative-control exposure: leisure-time physical activity (a marker of health-conscious behaviour, no plausible effect on teeth)
for oc, kind in OUT:
    for lab, f_ in [('Leisure-time activity, adjusted for Model 2', f'{oc} ~ leisure_pa + {M2}'),
                    ('Leisure-time activity, adjusted for Model 2 + water', f'{oc} ~ leisure_pa + water + {M2}')]:
        bb, ss = [], []
        for d in imps:
            d2 = d.copy(); d2['leisure_pa'] = df.leisure_pa.values; d2 = d2.dropna(subset=[oc, 'leisure_pa', 'water'])
            r = fit(kind, f_, d2); bb.append(r.params['leisure_pa']); ss.append(r.bse['leisure_pa']); nn = len(d2)
        e, lo, hi, p, _, _ = pool_list(bb, ss); upadd('J_negctrl', oc, lab, 'leisure_pa', e, lo, hi, p, nn)
    bb, ss = [], []
    for d in imps:
        d2 = d.copy(); d2['leisure_pa'] = df.leisure_pa.values; d2 = d2.dropna(subset=[oc, 'leisure_pa', 'water'])
        r = fit(kind, f'{oc} ~ water + {M2}', d2); bb.append(r.params['water']); ss.append(r.bse['water'])
    e, lo, hi, p, _, _ = pool_list(bb, ss); upadd('J_negctrl', oc, 'Water per glass/day, same women (Model 2)', 'water', e, lo, hi, p, nn)
bb, ss = [], []
for d in imps:
    d2 = d.copy(); d2['leisure_pa'] = df.leisure_pa.values; d2 = d2.dropna(subset=['leisure_pa', 'water', 'DMFT'])
    r = fit('logit', f'leisure_pa ~ water + {M2}', d2); bb.append(r.params['water']); ss.append(r.bse['water'])
e, lo, hi, p, _, _ = pool_list(bb, ss); upadd('J_negctrl', 'leisure_pa', 'Water and leisure activity (OR per glass/day, Model 2)', 'water', e, lo, hi, p, len(d2))

# J6. water expressed in millilitres and adequacy of total fluid intake (EFSA 2010)
main2 = pd.DataFrame(R); main2 = main2[(main2.section == 'A_main') & (main2.model == 'Model 2: fully adjusted')].set_index('outcome')
for oc in ['DMFT', 'D', 'M', 'F', 'bleed']:
    b, se = main2.loc[oc, 'b'], main2.loc[oc, 'se']
    for lab, k in [('per glass (240 ml)', 1.0), ('per 250 ml', 250 / 240), ('per 1 litre', 1000 / 240)]:
        upadd('J_volume', oc, lab, 'water', np.exp(b * k), np.exp((b - 1.96 * se) * k), np.exp((b + 1.96 * se) * k), main2.loc[oc, 'p'], main2.loc[oc, 'n'])
for oc, kind in OUT:
    o = pooled(kind, f'{oc} ~ meets_efsa + {M2} + sugar25', ['meets_efsa'], need=('water', 'meets_efsa'))['meets_efsa']
    upadd('J_volume', oc, 'Total fluid ≥ 1.84 L/day (EFSA) vs less', 'meets_efsa', o['est'], o['lo'], o['hi'], o['p'], o['n'])
UPdf = pd.DataFrame(UP); UPdf.to_csv('out/results_upgrades.csv', index=False)
json.dump({k: (None if pd.isna(v) else float(v)) for k, v in FDR.items()}, open('out/fdr.json', 'w'), indent=1)
print(UPdf.round(4).to_string())

# ------------------------------------------------------------------ E-values (VanderWeele & Ding)
def evalue(rr):
    rr = 1 / rr if rr < 1 else rr
    return rr + np.sqrt(rr * (rr - 1))
Rdf = pd.DataFrame(R)
main = Rdf[(Rdf.section == 'A_main') & (Rdf.model == 'Model 2: fully adjusted')].set_index('outcome')
bleed_prev = df.bleed.mean()
EV = {}
for oc in ['DMFT', 'bleed']:
    est, hi = main.loc[oc, 'est'], main.loc[oc, 'hi']
    if oc == 'bleed':   # common outcome: convert OR to approximate RR (square-root transformation)
        est, hi = np.sqrt(est), np.sqrt(hi)
    EV[oc] = dict(point=evalue(est), ci=evalue(hi) if hi < 1 else 1.0)
Rdf.to_csv('out/results_all.csv', index=False)
json.dump({'EV': EV, 'NL': NL, 'Qcut': list(map(float, Qc)), 'qmed': list(map(float, qmed)), 'M': M_IMP, 'bleed_prev': float(bleed_prev)}, open('out/results_meta.json', 'w'), indent=1)
print(Rdf[['section', 'outcome', 'model', 'term', 'est', 'lo', 'hi', 'p', 'n']].round(4).to_string())
print(pd.DataFrame(INT)); print(EV, NL)
