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
df['sugar25'] = df.total_sugar_g/25; df['added25'] = df.added_sugar_g/25
SD = df.water.std()
RES = {'SD_water': SD}

# ---------- coding for models
df['educ_c'] = df.educ.map({'<diploma': 0, 'diploma': 1, 'university': 2})
df['brush_c'] = df.brush.map({'<1/day': 0, '1/day': 1, '>=2/day': 2})
df['floss_c'] = df.floss.map({'never': 0, '<daily': 1, 'daily': 2})
df['prev_c'] = df.prev_preg.clip(upper=2)
COVN = ['age', 'educ_c', 'ses_index', 'center', 'bmi', 'prev_c', 'tobacco', 'brush_c', 'floss_c', 'diabetes', 'herbal', 'tea_gl', 'ssb_gl', 'soda_gl', 'juice_gl', 'sugar25', 'added25', 'nonwater_gl']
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

T = {}  # all results rows

# ======================= FFQ beverage / sugar analysis =======================
R = []
def runall(kind, oc, terms, adj, label, subset=None):
    f = f'{oc} ~ ' + ' + '.join(terms) + (f' + {adj}' if adj else '')
    out = {}
    for t in terms:
        es, ss = [], []
        for di in imps:
            dd = di if subset is None else di[subset(di)]
            dd = dd.dropna(subset=[oc, 'water'])
            r = fit(kind, f, dd); es.append(r.params[t]); ss.append(r.bse[t]); n = int(r.nobs)
        b, se, p = rubin(es, ss)
        o = summarize(kind, b, se, p); o.update(term=t, outcome=oc, model=label, n=n, logb=b, logse=se)
        R.append(o); out[t] = o
    return out

MODELS = [
 ('M2: main model (no diet)', ['water'], ADJ2),
 ('M2 + tea', ['water', 'tea_gl'], ADJ2),
 ('M2 + sugar-sweetened beverages', ['water', 'ssb_gl'], ADJ2),
 ('M2 + added sugar (cubes, sugar, nabat)', ['water', 'added25'], ADJ2),
 ('M2 + total sugar', ['water', 'sugar25'], ADJ2),
 ('M3: M2 + tea + SSB + total sugar', ['water', 'tea_gl', 'ssb_gl', 'sugar25'], ADJ2),
]
for oc, kind in [('DMFT', 'nb'), ('D', 'nb'), ('M', 'nb'), ('F', 'nb'), ('bleed', 'logit')]:
    for lab, terms, adj in MODELS:
        runall(kind, oc, terms, adj, lab)
    # soft drinks and juice separately (in the full model)
    runall(kind, oc, ['water', 'tea_gl', 'soda_gl', 'juice_gl', 'sugar25'], ADJ2, 'M3b: soft drinks and juice separately')
    # complete FFQ data only (no imputation of diet)
    runall(kind, oc, ['water', 'tea_gl', 'ssb_gl', 'sugar25'], ADJ2, 'M3 restricted to women with FFQ data', subset=lambda x: df.loc[x.index, 'tea_gl'].notna() & df.loc[x.index, 'ssb_gl'].notna() & df.loc[x.index, 'total_sugar_g'].notna())
    runall(kind, oc, ['water'], ADJ2, 'M2 restricted to women with FFQ data', subset=lambda x: df.loc[x.index, 'tea_gl'].notna() & df.loc[x.index, 'ssb_gl'].notna() & df.loc[x.index, 'total_sugar_g'].notna())
    # total fluids: water + non-water drinks
    runall(kind, oc, ['water', 'nonwater_gl', 'sugar25'], ADJ2, 'Fluids: water and other drinks together')

# interaction water x SSB (above/below median)
med = df.ssb_gl.median()
INT = []
for oc, kind in [('DMFT', 'nb'), ('bleed', 'logit')]:
    es, ss = [], []
    for di in imps:
        di['_hi'] = (di.ssb_gl > med).astype(int)
        dd = di.dropna(subset=[oc, 'water'])
        r = fit(kind, f'{oc} ~ water + water:_hi + _hi + tea_gl + sugar25 + {ADJ2}', dd)
        es.append(r.params['water:_hi']); ss.append(r.bse['water:_hi'])
    INT.append(dict(outcome=oc, p_int=rubin(es, ss)[2]))
    for g in [0, 1]:
        runall(kind, oc, ['water', 'tea_gl', 'sugar25'], ADJ2, f'SSB {"above" if g else "at/below"} median', subset=lambda x, g=g: (x.ssb_gl > med).astype(int) == g)

# quartiles of SSB and total sugar -> DMFT
QR = []
for v in ['ssb_gl', 'total_sugar_g', 'tea_gl']:
    qs = df[v].quantile([.25, .5, .75]).values
    for oc, kind in [('DMFT', 'nb'), ('D', 'nb'), ('F', 'nb')]:
        rows = {k: ([], []) for k in [1, 2, 3]}
        for di in imps:
            di['_q'] = np.digitize(di[v], qs, right=True) if v not in ['tea_gl'] else np.digitize(di[v], qs, right=True)
            dd = di.dropna(subset=[oc, 'water'])
            r = fit(kind, f'{oc} ~ C(_q, Treatment(0)) + water + {ADJ2}', dd)
            for k in [1, 2, 3]:
                nm = f'C(_q, Treatment(0))[T.{k}]'
                if nm in r.params: rows[k][0].append(r.params[nm]); rows[k][1].append(r.bse[nm])
        for k in [1, 2, 3]:
            if rows[k][0]:
                o = summarize(kind, *rubin(*rows[k])); o.update(var=v, outcome=oc, q=f'Q{k+1} vs Q1'); QR.append(o)

# correlations
cor = df[['water', 'tea_gl', 'ssb_gl', 'soda_gl', 'juice_gl', 'added_sugar_g', 'total_sugar_g', 'nonwater_gl', 'DMFT', 'D', 'M', 'F']].corr(method='spearman')
desc = df.loc[df.DMFT.notna() & df.water.notna(), ['tea_gl', 'ssb_gl', 'soda_gl', 'juice_gl', 'added_sugar_g', 'total_sugar_g', 'nonwater_gl']].describe(percentiles=[.25, .5, .75]).T
desc['n_missing'] = (df.DMFT.notna() & df.water.notna()).sum() - desc['count']
# water quartile means of diet
df['wq'] = pd.qcut(df.water, 4, labels=False, duplicates='drop')
byq = df[df.DMFT.notna()].groupby('wq')[['tea_gl', 'ssb_gl', 'added_sugar_g', 'total_sugar_g']].median()

pd.DataFrame(R).to_csv('ffq_results.csv', index=False)
pd.DataFrame(QR).to_csv('ffq_quartiles.csv', index=False)
pd.DataFrame(INT).to_csv('ffq_interaction.csv', index=False)
cor.to_csv('ffq_cor.csv'); desc.to_csv('ffq_desc.csv'); byq.to_csv('ffq_by_waterq.csv')
print(pd.DataFrame(R)[['outcome', 'model', 'term', 'est', 'lo', 'hi', 'p', 'n']].round(4).to_string())
print(pd.DataFrame(INT)); print(pd.DataFrame(QR).round(3).to_string()); print(cor.round(2).to_string()); print(desc.round(2).to_string()); print(byq.round(2))
