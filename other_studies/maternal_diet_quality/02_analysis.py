"""Diet-quality objective - step 2: statistical analysis, run alongside Objective 1 (plain water).
Same women, outcomes, covariates (Model 2 of Objective 1), SES index, MICE-PMM with 20 imputations and Rubin's rules.
Energy (food-exchange estimate, kcal/1000) added to all adjusted models; plain water added in Model 3 and in the joint analyses.
Each section writes its own csv (out/sec_*.csv) and is skipped when the file exists (set FORCE=1 to recompute)."""
import os, sys, json, warnings, time
import numpy as np, pandas as pd
import statsmodels.api as sm, statsmodels.formula.api as smf
from statsmodels.imputation.mice import MICEData
from statsmodels.miscmodels.ordinal_model import OrderedModel
from scipy import stats
from joblib import Parallel, delayed
warnings.filterwarnings('ignore')
np.random.seed(2026)
M_IMP = int(os.environ.get('NIMP', 20)); FORCE = os.environ.get('FORCE')
NJ = 2

df0 = pd.read_csv('out/analytic_diet.csv')
df = df0[df0.diet_ok == True].copy().reset_index(drop=True)
df['water_hi'] = df.water.clip(upper=df.water.quantile(0.995))

COV = 'bmi + gravidity + tobacco + diabetes + C(brush) + C(floss) + herbal + dentvisit'
M1 = 'age + C(ses_q5) + C(center) + energy1000'
M2 = M1 + ' + ' + COV
M3 = M2 + ' + water'

# ------------------------------------------------------------------ multiple imputation (covariates, water, meal frequency)
IMPV = ['age', 'ses_q5', 'center', 'bmi', 'gravidity', 'tobacco', 'diabetes', 'brush', 'floss', 'herbal', 'educ3', 'ses_mca', 'dentvisit', 'nausea', 'rural3',
        'water', 'meals_cat', 'salt_table', 'fried_4wk']
AUX = ['DMFT', 'D', 'M', 'F', 'bleed', 'dentures', 'ga_enrol', 'energy1000', 'hPDI', 'uPDI', 'DASH', 'aMED', 'EDIP', 'free_sugar_g', 'sugar_occ', 'FV', 'DAIRY', 'tea_gl']
CACHE = f'out/imputed_diet_{M_IMP}.pkl'
if os.path.exists(CACHE):
    imps = pd.read_pickle(CACHE)
else:
    t0 = time.time()
    work = df[IMPV + AUX].copy()
    mice = MICEData(work, k_pmm=5)
    mice.update_all(10)
    imps = []
    for m in range(M_IMP):
        mice.update_all(5)
        di = df.copy()
        for v in IMPV:
            di[v] = mice.data[v].values
        for v in ['ses_q5', 'brush', 'floss', 'educ3', 'center', 'rural3', 'meals_cat', 'salt_table']:
            di[v] = di[v].round()
        imps.append(di)
    pd.to_pickle(imps, CACHE); print('imputation', round(time.time() - t0), 's', flush=True)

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
        try:
            return smf.negativebinomial(f, d).fit(disp=0, maxiter=300)
        except Exception:
            return smf.negativebinomial(f, d).fit(disp=0, maxiter=500, method='nm')
    if kind == 'logit':
        return smf.logit(f, d).fit(disp=0)

def _one(kind, f, d2, terms, oc, sub, need):
    d2 = d2.dropna(subset=[oc, *need])
    r = fit(kind, f, d2)
    ts = terms if terms is not None else [c for c in r.params.index]
    return {t: (r.params.get(t, np.nan), r.bse.get(t, np.nan)) for t in ts}, int(r.nobs), (r.params, r.cov_params())

import re as _re
def _cols(d, f, oc, need=()):
    toks = set(_re.findall(r'[A-Za-z_][A-Za-z0-9_]*', f)) | {oc, *need}
    return d[[c for c in d.columns if c in toks]]

def pooled(kind, f, terms, data=None, sub=None, need=(), keep_cov=False):
    oc = f.split('~')[0].strip()
    sets = imps if data is None else [data]
    res = Parallel(n_jobs=NJ)(delayed(_one)(kind, f, _cols(d if sub is None else d[sub(d)], f, oc, need), terms, oc, None, need) for d in sets)
    out = {}
    for t in terms:
        b, se, p = rubin([r[0][t][0] for r in res], [r[0][t][1] for r in res])
        out[t] = dict(b=b, se=se, est=np.exp(b), lo=np.exp(b - 1.96 * se), hi=np.exp(b + 1.96 * se), p=p, n=res[0][1])
    if keep_cov:
        return out, [r[2] for r in res]
    return out

def wald_from(fits, names):
    B = np.array([f[0][names].values for f in fits]); V = [f[1].loc[names, names].values for f in fits]
    qb = B.mean(0); U = np.mean(V, 0); k = len(qb); m = len(B)
    Bv = np.atleast_2d(np.cov(B.T, ddof=1)) if m > 1 else np.zeros((k, k))
    rm = (1 + 1 / m) * np.trace(Bv @ np.linalg.inv(U)) / k
    D1 = float(qb @ np.linalg.solve(U, qb)) / (k * (1 + rm)); t = k * (m - 1)
    v1 = 1e6 if rm <= 0 else (4 + (t - 4) * (1 + (1 - 2 / t) / rm) ** 2 if t > 4 else t * (1 + 1 / k) * (1 + 1 / rm) ** 2 / 2)
    return float(stats.f.sf(D1, k, v1))

OUT = [('DMFT', 'nb'), ('D', 'nb'), ('M', 'nb'), ('F', 'nb'), ('bleed', 'logit')]
KIND = dict(OUT)
IDX = ['hPDI', 'uPDI', 'PDI', 'DASH', 'aMED', 'EDIP', 'PC1', 'PC2', 'PC3']
FOOD = ['free_sugar_g', 'sugar_occ', 'SWT', 'SSB', 'FV', 'FRU', 'VEG', 'DAIRY', 'WG', 'RG', 'NUT', 'LEG', 'RPMEAT', 'FISH', 'TEA']
MAIN = ['hPDI', 'uPDI', 'DASH', 'aMED', 'EDIP', 'sugar_occ', 'free_sugar_g', 'FV', 'DAIRY']
ALL = IDX + FOOD

def section(name, fn):
    path = f'out/sec_{name}.csv'
    if os.path.exists(path) and not FORCE:
        print('skip', name, flush=True); return pd.read_csv(path)
    t0 = time.time(); rows = fn(); r = pd.DataFrame(rows); r.to_csv(path, index=False)
    print(name, len(r), 'rows', round(time.time() - t0), 's', flush=True); return r

def row(sec, oc, model, expo, term, o, **kw):
    return dict(section=sec, outcome=oc, model=model, exposure=expo, term=term, est=o['est'], lo=o['lo'], hi=o['hi'], p=o['p'], n=o['n'], b=o['b'], se=o['se'], **kw)

# ------------------------------------------------------------------ A. per-SD associations
def secA():
    R = []
    for e in ALL:
        t = e + '_z'
        for oc, kind in OUT:
            models = [('Model 2', M2)]
            if e in MAIN and oc in ('DMFT', 'bleed'):
                models = [('Crude', ''), ('Model 1', M1), ('Model 2', M2), ('Model 3 (+ plain water)', M3)]
            for lab, adj in models:
                f = f'{oc} ~ {t}' + (f' + {adj}' if adj else '')
                R.append(row('A', oc, lab, e, t, pooled(kind, f, [t])[t]))
    return R
res_A = section('A_perSD', secA)

# ------------------------------------------------------------------ B. quartiles and P-trend (Model 2)
def secB():
    R = []
    for e in ALL:
        med = df.groupby(e + '_q4')[e].median();
        for d in imps: d[e + '_qmed'] = d[e + '_q4'].map(med)
        ocs = OUT if e in MAIN else [('DMFT', 'nb'), ('bleed', 'logit')]
        for oc, kind in ocs:
            terms = [f'C({e}_q4)[T.{k}.0]' for k in (2, 3, 4)]
            o = pooled(kind, f'{oc} ~ C({e}_q4) + {M2}', terms)
            ptr = pooled(kind, f'{oc} ~ {e}_qmed + {M2}', [e + '_qmed'])[e + '_qmed']['p']
            for k, tm in zip((2, 3, 4), terms):
                R.append(row('B', oc, 'Model 2', e, f'Q{k}', o[tm], p_trend=ptr))
    return R
for e in ALL:
    med = df.groupby(e + '_q4')[e].median()
    for d in imps: d[e + '_qmed'] = d[e + '_q4'].map(med)
res_B = section('B_quartiles', secB)

# ------------------------------------------------------------------ C. meal frequency (ref = 3 meals/day)
def secC():
    R = []
    for oc, kind in OUT:
        for lab, adj in [('Model 2', M2), ('Model 3 (+ plain water)', M3)]:
            terms = [f'C(meals_cat, Treatment(1))[T.{k}.0]' for k in (0, 2, 3)]
            o, fits = pooled(kind, f'{oc} ~ C(meals_cat, Treatment(1)) + {adj}', terms, keep_cov=True)
            pw = wald_from(fits, terms)
            for k, tm in zip(('<3 meals', '4 meals', '>=5 meals'), terms):
                R.append(row('C', oc, lab, 'meals', k, o[tm], p_overall=pw))
    for oc, kind in [('DMFT', 'nb'), ('bleed', 'logit')]:      # other eating habits
        for v in ['fried_4wk', 'salt_table']:
            o = pooled(kind, f'{oc} ~ {v} + {M2}', [v])[v]
            R.append(row('C', oc, 'Model 2', v, v, o))
    return R
res_C = section('C_meals', secC)

# ------------------------------------------------------------------ D. plain water alongside diet quality
def secD():
    R = []
    for oc, kind in [('DMFT', 'nb'), ('bleed', 'logit')]:
        base = pooled(kind, f'{oc} ~ water + {M2}', ['water'])['water']
        R.append(row('D1', oc, 'Model 2', 'water', 'water (per glass/day)', base, adj_for='none (Objective 1 Model 2 + energy)'))
        for e in MAIN + ['__all']:
            extra = ' + '.join(x + '_z' for x in ['hPDI', 'sugar_occ', 'FV', 'DAIRY']) if e == '__all' else e + '_z'
            o = pooled(kind, f'{oc} ~ water + {extra} + {M2}', ['water'])['water']
            R.append(row('D1', oc, 'Model 2', 'water', 'water (per glass/day)', o,
                         adj_for='hPDI + sugar occasions + fruit/vegetables + dairy' if e == '__all' else e,
                         pct_change=100 * (o['b'] - base['b']) / base['b']))
        # joint classification: plain water (>= median) x diet exposure (favourable half); interaction on the multiplicative scale
        wmed = df.water.median()
        for e, fav in [('hPDI', 'high'), ('DASH', 'high'), ('aMED', 'high'), ('EDIP', 'low'), ('sugar_occ', 'low'), ('FV', 'high'), ('DAIRY', 'high')]:
            emed = df[e].median()
            for d in imps:
                good = (d[e] > emed) if fav == 'high' else (d[e] <= emed)
                d['joint'] = (d.water >= wmed).astype(int) * 2 + good.astype(int)   # 0 low water & unfavourable diet (ref)
                d['wz'] = (d.water - df.water.mean()) / df.water.std()
            terms = [f'C(joint)[T.{k}]' for k in (1, 2, 3)]
            o = pooled(kind, f'{oc} ~ C(joint) + {M2}', terms)
            pint = pooled(kind, f'{oc} ~ wz * {e}_z + {M2}', [f'wz:{e}_z'])[f'wz:{e}_z']
            labs = {1: f'Low water, favourable {e}', 2: f'High water, unfavourable {e}', 3: f'High water, favourable {e}'}
            for k, tm in zip((1, 2, 3), terms):
                R.append(row('D2', oc, 'Model 2', e, labs[k], o[tm], p_int=pint['p'], ratio_int=pint['est'], water_median=wmed, fav=fav))
    return R
res_D = section('D_water', secD)

# ------------------------------------------------------------------ E. mutually adjusted diet model (sugar, fruit/veg, dairy, grains, tea, SSB, water)
def secE():
    R = []
    TE = ['sugar_occ_z', 'FV_z', 'DAIRY_z', 'WG_z', 'SSB_z', 'TEA_z', 'water']
    for oc, kind in OUT:
        o = pooled(kind, f'{oc} ~ ' + ' + '.join(TE) + f' + {M2}', TE)
        for t in TE:
            R.append(row('E', oc, 'Model 2, mutually adjusted', t.replace('_z', ''), t, o[t]))
    # sugar amount vs frequency, mutually adjusted
    for oc, kind in [('DMFT', 'nb'), ('D', 'nb'), ('bleed', 'logit')]:
        TE2 = ['free_sugar_g_z', 'sugar_occ_z']
        o = pooled(kind, f'{oc} ~ ' + ' + '.join(TE2) + f' + {M2}', TE2)
        for t in TE2:
            R.append(row('E2', oc, 'Model 2, amount + frequency', t.replace('_z', ''), t, o[t]))
    return R
res_E = section('E_mutual', secE)

# ------------------------------------------------------------------ F. effect modification by brushing frequency and SES (p < 0.1)
def secF():
    R = []
    for e in ['sugar_occ', 'free_sugar_g', 'hPDI', 'DASH', 'EDIP', 'FV']:
        for oc, kind in [('DMFT', 'nb'), ('bleed', 'logit')]:
            for mod, sub_def in [('brush', {'< twice/day': lambda d: d.brush < 2, '>= twice/day': lambda d: d.brush == 2}),
                                 ('ses', {'SES Q1-Q3': lambda d: d.ses_q5 <= 3, 'SES Q4-Q5': lambda d: d.ses_q5 >= 4})]:
                for d in imps:
                    d['modv'] = (d.brush == 2).astype(int) if mod == 'brush' else (d.ses_q5 >= 4).astype(int)
                pint = pooled(kind, f'{oc} ~ {e}_z + {e}_z:modv + {M2}', [f'{e}_z:modv'])[f'{e}_z:modv']['p']
                for lab, sb in sub_def.items():
                    o = pooled(kind, f'{oc} ~ {e}_z + {M2}', [e + '_z'], sub=sb)[e + '_z']
                    R.append(row('F', oc, 'Model 2', e, lab, o, modifier=mod, p_int=pint))
    return R
res_F = section('F_modification', secF)

# ------------------------------------------------------------------ G. sensitivity analyses (per SD, Model 2)
def secG():
    R = []
    cc = ['age', 'ses_q5', 'center', 'bmi', 'gravidity', 'tobacco', 'diabetes', 'brush', 'floss', 'herbal', 'dentvisit']
    dfall = df0[df0.has_ffq == True].copy()
    SENS = [('Complete-case analysis', dict(data=df, sub=lambda d: d[cc].notna().all(axis=1))),
            ('Without energy adjustment', dict(adj=M2.replace(' + energy1000', ''))),
            ('Excluding denture wearers', dict(sub=lambda d: d.dentures != 1)),
            ('Excluding pre-existing diabetes', dict(sub=lambda d: d.diabetes != 1, adj=M2.replace(' + diabetes', ''))),
            ('Without oral-hygiene covariates (brushing, flossing)', dict(adj=M2.replace(' + C(brush) + C(floss)', ''))),
            ('+ education and rural residence', dict(adj=M2 + ' + C(educ3) + C(rural3)')),
            ('+ nausea/vomiting in pregnancy', dict(adj=M2 + ' + nausea')),
            ('Enrolled before 14 weeks of gestation', dict(sub=lambda d: d.ga_enrol < 14)),
            ('Excluding inconsistent tooth counts', dict(sub=lambda d: d.inconsistent_count != 1))]
    for e in ['hPDI', 'uPDI', 'DASH', 'aMED', 'EDIP', 'sugar_occ', 'FV', 'DAIRY']:
        for oc, kind in [('DMFT', 'nb'), ('bleed', 'logit')]:
            for lab, kw in SENS:
                adj = kw.get('adj', M2)
                o = pooled(kind, f'{oc} ~ {e}_z + {adj}', [e + '_z'], data=kw.get('data'), sub=kw.get('sub'))[e + '_z']
                R.append(row('G', oc, lab, e, e + '_z', o))
            # bleeding often/almost always
            if oc == 'bleed':
                for d in imps: d['bleed_freq'] = (d.bleed_ord >= 3).astype(float).where(d.bleed_ord.notna())
                o = pooled('logit', f'bleed_freq ~ {e}_z + {M2}', [e + '_z'])[e + '_z']
                R.append(row('G', 'bleed', 'Bleeding often/almost always (vs less)', e, e + '_z', o))
    return R
res_G = section('G_sensitivity', secG)

# ------------------------------------------------------------------ H. ordinal model for the 4-level bleeding item (per SD, Model 2)
def _ord(d, e):
    d2 = d.dropna(subset=['bleed_ord']).copy()
    X = pd.get_dummies(d2[['age', 'energy1000', 'bmi', 'gravidity', 'tobacco', 'diabetes', 'herbal', 'dentvisit', e + '_z']].assign(
        **{f'ses{k}': (d2.ses_q5 == k).astype(float) for k in (2, 3, 4, 5)},
        **{f'cen{k}': (d2.center == k).astype(float) for k in (2, 3, 4)},
        **{f'br{k}': (d2.brush == k).astype(float) for k in (1, 2)},
        **{f'fl{k}': (d2.floss == k).astype(float) for k in (1, 2)}), dtype=float)
    r = OrderedModel(d2.bleed_ord.astype(int), X, distr='logit').fit(method='bfgs', disp=0, maxiter=500)
    return r.params[e + '_z'], r.bse[e + '_z'], int(r.nobs)
def secH():
    R = []
    for e in MAIN:
        cols = ['bleed_ord', 'age', 'energy1000', 'bmi', 'gravidity', 'tobacco', 'diabetes', 'herbal', 'dentvisit', e + '_z', 'ses_q5', 'center', 'brush', 'floss']
        res = Parallel(n_jobs=NJ)(delayed(_ord)(d[cols], e) for d in imps)
        b, se, p = rubin([r[0] for r in res], [r[1] for r in res])
        R.append(row('H', 'bleed_ord', 'Model 2, ordinal logit', e, e + '_z', dict(b=b, se=se, est=np.exp(b), lo=np.exp(b - 1.96 * se), hi=np.exp(b + 1.96 * se), p=p, n=res[0][2])))
    return R
res_H = section('H_ordinal', secH)

# ------------------------------------------------------------------ I. dose-response (Harrell restricted cubic spline, 3 knots at the 10th, 50th, 90th percentiles)
def rcs1(x, t):
    t1, t2, t3 = t; p = lambda u: np.clip(u, 0, None) ** 3
    return (p(x - t1) - p(x - t2) * (t3 - t1) / (t3 - t2) + p(x - t3) * (t2 - t1) / (t3 - t2)) / (t3 - t1) ** 2
def secI():
    R, CUR = [], []
    for e in ['hPDI', 'uPDI', 'DASH', 'aMED', 'EDIP', 'sugar_occ', 'free_sugar_g', 'FV', 'DAIRY']:
        x = df[e]; kn = [float(v) for v in np.percentile(x, [10, 50, 90])]; lo, hi = np.percentile(x, [2, 98]); ref = float(np.median(x))
        for d in imps:
            d['xx'] = d[e]; d['xs1'] = rcs1(d[e].values, kn)
        for oc, kind in [('DMFT', 'nb'), ('bleed', 'logit')]:
            f = f'{oc} ~ xx + xs1 + {M2}'
            res = Parallel(n_jobs=NJ)(delayed(_one)(kind, f, _cols(d, f, oc), ['xx', 'xs1'], oc, None, ()) for d in imps)
            fits = [r[2] for r in res]; nm = ['xx', 'xs1']
            p_all = wald_from(fits, nm)
            b, se, p_nl = rubin([r[0]['xs1'][0] for r in res], [r[0]['xs1'][1] for r in res])
            B = np.array([f2[0][nm].values for f2 in fits]); V = [f2[1].loc[nm, nm].values for f2 in fits]
            qb = B.mean(0); U = np.mean(V, 0); T = U + (1 + 1 / len(B)) * np.cov(B.T, ddof=1)
            xs = np.linspace(lo, hi, 80)
            Xb = np.c_[xs - ref, rcs1(xs, kn) - rcs1(np.array([ref]), kn)]
            eta = Xb @ qb; sd_ = np.sqrt(np.einsum('ij,jk,ik->i', Xb, T, Xb))
            for xv, et, s_ in zip(xs, eta, sd_):
                CUR.append(dict(exposure=e, outcome=oc, x=xv, est=np.exp(et), lo=np.exp(et - 1.96 * s_), hi=np.exp(et + 1.96 * s_), ref=ref))
            R.append(dict(exposure=e, outcome=oc, p_overall=p_all, p_nonlinear=p_nl, knots=str([round(k, 2) for k in kn])))
    pd.DataFrame(CUR).to_csv('out/diet_spline_curves.csv', index=False)
    return R
res_I = section('I_splines', secI)

# ------------------------------------------------------------------ J. Benjamini-Hochberg FDR across all per-SD Model 2 results
def bh(p):
    p = np.asarray(p); n = len(p); o = np.argsort(p); q = np.empty(n); prev = 1
    for i in range(n - 1, -1, -1):
        prev = min(prev, p[o[i]] * n / (i + 1)); q[o[i]] = prev
    return q
a2 = res_A[res_A.model == 'Model 2'].copy(); a2['q_fdr'] = bh(a2.p.values)
a2.to_csv('out/sec_J_fdr.csv', index=False)

# E-values (outcome common for bleeding -> square-root transformation of OR; IRR treated as RR)
def evalue(rr):
    rr = 1 / rr if rr < 1 else rr
    return rr + np.sqrt(rr * (rr - 1))
ev = []
for _, r in a2[a2.outcome.isin(['DMFT', 'bleed']) & (a2.p < 0.05)].iterrows():
    est, lim = (np.sqrt(r.est), np.sqrt(r.hi if r.est < 1 else r.lo)) if r.outcome == 'bleed' else (r.est, r.hi if r.est < 1 else r.lo)
    ev.append(dict(outcome=r.outcome, exposure=r.exposure, est=r.est, E_point=evalue(est), E_ci=1.0 if (lim - 1) * (est - 1) <= 0 else evalue(lim)))
pd.DataFrame(ev).to_csv('out/sec_K_evalues.csv', index=False)
print('done')
