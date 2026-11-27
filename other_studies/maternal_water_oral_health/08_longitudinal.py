"""Objective 1 - Step 8: longitudinal analysis across the three trimesters.
Plain-water intake (time-varying) and (i) number of filled teeth and (ii) gum bleeding on brushing, both recorded in the
health-status questionnaire of each trimester. Generalised estimating equations (GEE; exchangeable working correlation,
robust sandwich SE), clustered by woman. Baseline covariates (Model 2) from the 20 imputed data sets; dental visit in the
current pregnancy entered as a time-varying covariate; exposure and outcomes not imputed. Rubin's rules."""
import json, warnings
import numpy as np, pandas as pd
import statsmodels.api as sm, statsmodels.formula.api as smf
from scipy import stats
warnings.filterwarnings('ignore')

raw = pd.read_csv('data/raw_obj1.csv')
tri = pd.read_csv('data/trimester_oral_deidentified.csv')
imps = pd.read_pickle('out/imputed_20_v4_cohortSES.pkl')
N = lambda c: pd.to_numeric(raw[c], errors='coerce')
UNIT = {1: 1.0, 2: 7.0, 3: 30.0}
def gpd(q, u):
    q = N(q); u = N(u); div = u.map(UNIT); div = div.where(~(div.isna() & q.notna() & (u == 0)), 1.0)
    g = q / div; return g.where((g >= 0) & (g <= 30))
W = pd.DataFrame({'PID': raw.PID})
for k, pre in [(1, 'W0'), (2, 'W2'), (3, 'W3')]:
    s = gpd(f'{pre}_WaterUsedInSummer', f'{pre}_WaterUsedTimeInSummer'); o = gpd(f'{pre}_WaterUsedInOtherSession', f'{pre}_WaterUsedTimeInOtherSession')
    W[f'water{k}'] = ((3 * s + 9 * o) / 12).where(s.notna() & o.notna())

T = tri.copy()
for c in T.columns[1:]: T[c] = pd.to_numeric(T[c], errors='coerce')
rows = []
for k in (1, 2, 3):
    b = T[f'H{k}_BleedingGumsWhenBrushingInCurrentPregnancy'].where(lambda x: x.between(1, 4))
    a = T[f'H{k}_TotalNumberOfTeethFilledWithAmalgam']; o = T[f'H{k}_TotalNumberOfTeethFilledWithOther']
    f = (a + o.fillna(0)).where(a.notna()).where(lambda x: x.between(0, 32))
    dv = T[f'H{k}_RespectToDentistInCurrentPregnancy'].map({1: 1.0, 2: 0.0, 0: 0.0})
    trt = T[f'H{k}_TypeOfDentalTreatments']
    rows.append(pd.DataFrame({'PID': T.PID, 'tri': k, 'bleed_ord': b, 'bleed': (b >= 2).astype(float).where(b.notna()), 'filled': f, 'dv_t': dv}))
L = pd.concat(rows).merge(W.melt(id_vars='PID', var_name='k', value_name='water').assign(tri=lambda d: d.k.str[-1].astype(int)).drop(columns='k'), on=['PID', 'tri'], how='left')
L = L.sort_values(['PID', 'tri']).reset_index(drop=True)
# baseline oral-health values (enrolment form) for the sensitivity analysis replacing the T1 questionnaire
A0 = pd.read_csv('out/analytic_obj1.csv')[['PID', 'F', 'bleed', 'bleed_ord', 'DMFT']]
# person-mean and within-person deviation of water (hybrid / within-between model)
L['water_pm'] = L.groupby('PID').water.transform('mean'); L['water_dev'] = L.water - L.water_pm
# lagged values
L['water_lag'] = L.groupby('PID').water.shift(1); L['bleed_lag'] = L.groupby('PID').bleed.shift(1); L['filled_lag'] = L.groupby('PID').filled.shift(1)
L['filled_up'] = (L.filled > L.filled_lag).astype(float).where(L.filled.notna() & L.filled_lag.notna())
L['tri2'] = (L.tri == 2).astype(int); L['tri3'] = (L.tri == 3).astype(int)
L.to_csv('out/long_trimesters.csv', index=False)

COVB = ['age', 'ses_q5', 'bmi', 'gravidity', 'tobacco', 'diabetes', 'brush', 'floss', 'dentvisit']   # recruitment center and herbal intake removed
ADJ = 'age + C(ses_q5) + bmi + gravidity + tobacco + diabetes + C(brush) + C(floss) + dv_t2 + C(tri)'
def data_m(m):
    d = L.merge(imps[m][['PID'] + COVB], on='PID', how='left')
    d['dv_t2'] = d.dv_t.fillna(d.dentvisit.where(d.tri == 1))   # T1 dental visit imputed; T2/T3 observed with the outcome form
    return d

def rubin(es, ses):
    es, ses = np.asarray(es, float), np.asarray(ses, float); m = len(es)
    q = es.mean(); u = (ses ** 2).mean(); b = es.var(ddof=1) if m > 1 else 0.0; t = u + (1 + 1 / m) * b
    if b > 0:
        r = (1 + 1 / m) * b / u; dfree = (m - 1) * (1 + 1 / r) ** 2; p = 2 * stats.t.sf(abs(q / np.sqrt(t)), dfree)
    else: p = 2 * stats.norm.sf(abs(q / np.sqrt(t)))
    return q, np.sqrt(t), p
FAM = {'bleed': sm.families.Binomial(), 'filled': sm.families.Poisson(), 'filled_up': sm.families.Binomial()}
def gee(oc, f, terms, sub=None, M=20, need=('water',)):
    res = {t: ([], []) for t in terms}; n = nw = None
    for m in range(M):
        d = data_m(m)
        if sub is not None: d = d[sub(d)]
        d = d.dropna(subset=[oc, *need, 'dv_t2']).sort_values(['PID', 'tri'])
        r = smf.gee(f'{oc} ~ {f}', 'PID', d, family=FAM[oc], cov_struct=sm.cov_struct.Exchangeable()).fit(maxiter=100)
        n, nw = len(d), d.PID.nunique()
        for t in terms: res[t][0].append(r.params[t]); res[t][1].append(r.bse[t])
    out = {}
    for t in terms:
        b, se, p = rubin(*res[t]); out[t] = dict(est=np.exp(b), lo=np.exp(b - 1.96 * se), hi=np.exp(b + 1.96 * se), p=p, n_obs=n, n_women=nw)
    return out

R = []
def add(sec, oc, model, term, o): R.append(dict(section=sec, outcome=oc, model=model, term=term, **o))
for oc in ['bleed', 'filled']:
    add('main', oc, 'Crude (trimester only)', 'water', gee(oc, 'water + C(tri)', ['water'])['water'])
    add('main', oc, 'Adjusted (Model 2 covariates, time-varying dental visit)', 'water', gee(oc, f'water + {ADJ}', ['water'])['water'])
    o = gee(oc, f'water_dev + water_pm + {ADJ}', ['water_dev', 'water_pm'], need=('water', 'water_pm'))
    add('within_between', oc, 'Within-woman change (per glass/day)', 'water_dev', o['water_dev'])
    add('within_between', oc, 'Between-woman mean (per glass/day)', 'water_pm', o['water_pm'])
    o = gee(oc, f'water:C(tri) + {ADJ}', [f'water:C(tri)[{k}]' for k in (1, 2, 3)])
    for k in (1, 2, 3): add('by_trimester', oc, f'Trimester {k}', f'water:C(tri)[{k}]', o[f'water:C(tri)[{k}]'])
    lag = 'bleed_lag' if oc == 'bleed' else 'filled_lag'
    add('lagged', oc, 'Water in previous trimester, adjusted for previous outcome', 'water_lag',
        gee(oc, f'water_lag + {lag} + {ADJ}', ['water_lag'], sub=lambda d: d.tri > 1, need=('water_lag', lag))['water_lag'])
    add('sensitivity', oc, 'Women with water and outcome in all three trimesters', 'water',
        gee(oc, f'water + {ADJ}', ['water'], sub=lambda d, oc=oc: d.groupby('PID')[oc].transform(lambda s: s.notna().sum()) == 3)['water'])
    add('sensitivity', oc, 'Excluding water > 12 glasses/day', 'water', gee(oc, f'water + {ADJ}', ['water'], sub=lambda d: d.water <= 12)['water'])
    add('sensitivity', oc, 'Without time-varying dental visit', 'water', gee(oc, f'water + {ADJ.replace(" + dv_t2", "")}', ['water'])['water'])
# complete-case analysis with observed covariates
obs = pd.read_csv('out/analytic_obj1.csv')[['PID'] + COVB]
for oc in ['bleed', 'filled']:
    d = L.merge(obs, on='PID', how='left'); d['dv_t2'] = d.dv_t.fillna(d.dentvisit.where(d.tri == 1))
    d = d.dropna(subset=[oc, 'water', 'dv_t2'] + COVB).sort_values(['PID', 'tri'])
    r = smf.gee(f'{oc} ~ water + {ADJ}', 'PID', d, family=FAM[oc], cov_struct=sm.cov_struct.Exchangeable()).fit()
    b, se = r.params['water'], r.bse['water']
    add('sensitivity', oc, 'Complete-case analysis (observed covariates)', 'water', dict(est=np.exp(b), lo=np.exp(b - 1.96 * se), hi=np.exp(b + 1.96 * se), p=r.pvalues['water'], n_obs=len(d), n_women=d.PID.nunique()))
# new filling during pregnancy (treatment reported in trimester 2 or 3) and water in that trimester
add('new_filling', 'filled_up', 'Increase in filled teeth since previous trimester (T2, T3)', 'water',
    gee('filled_up', f'water + filled_lag + {ADJ}', ['water'], sub=lambda d: d.tri > 1, need=('water', 'filled_lag'))['water'])
pd.DataFrame(R).to_csv('out/longitudinal_results_partial.csv', index=False)
# ordinal GEE for the 4-level bleeding item (imputation 1 and pooled)
es, ses = [], []
for m in range(20):
    d = data_m(m).dropna(subset=['bleed_ord', 'water', 'dv_t2']).sort_values(['PID', 'tri'])
    X = pd.get_dummies(d[['water', 'age', 'bmi', 'gravidity', 'tobacco', 'diabetes', 'dv_t2']].assign(
        **{f's{k}': (d.ses_q5 == k) * 1.0 for k in (2, 3, 4, 5)},
        **{f'b{k}': (d.brush == k) * 1.0 for k in (1, 2)}, **{f'f{k}': (d.floss == k) * 1.0 for k in (1, 2)}, t2=d.tri2, t3=d.tri3), dtype=float)
    r = sm.OrdinalGEE(d.bleed_ord.astype(int).values, X.values, groups=d.PID.values, cov_struct=sm.cov_struct.GlobalOddsRatio('ordinal')).fit(maxiter=100)
    i = list(X.columns).index('water') + (d.bleed_ord.nunique() - 1)
    es.append(np.asarray(r.params)[i]); ses.append(np.asarray(r.bse)[i])
b, se, p = rubin(es, ses)
add('ordinal', 'bleed_ord', 'Ordinal GEE, 4-level bleeding', 'water', dict(est=np.exp(b), lo=np.exp(b - 1.96 * se), hi=np.exp(b + 1.96 * se), p=p, n_obs=len(d), n_women=d.PID.nunique()))

R = pd.DataFrame([r for r in R if r is not None]); R.to_csv('out/longitudinal_results.csv', index=False)
# descriptives by trimester
D = []
for k in (1, 2, 3):
    s = L[L.tri == k]
    D.append(dict(tri=k, n_water=int(s.water.notna().sum()), water_med=s.water.median(), water_q1=s.water.quantile(.25), water_q3=s.water.quantile(.75),
                  n_bleed=int(s.bleed.notna().sum()), bleed_pct=100 * s.bleed.mean(), n_filled=int(s.filled.notna().sum()), filled_mean=s.filled.mean(), filled_sd=s.filled.std(),
                  dv_pct=100 * s.dv_t.mean(), n_dv=int(s.dv_t.notna().sum())))
D = pd.DataFrame(D); D.to_csv('out/longitudinal_descriptives.csv', index=False)
cnt = {oc: L.dropna(subset=[oc, 'water']).groupby('PID').size().value_counts().sort_index().to_dict() for oc in ['bleed', 'filled']}
# within-woman stability
wide = L.pivot(index='PID', columns='tri', values='water')
info = dict(counts=cnt, n_women_bleed=int(L.dropna(subset=['bleed', 'water']).PID.nunique()), n_obs_bleed=int(len(L.dropna(subset=['bleed', 'water']))),
            n_women_filled=int(L.dropna(subset=['filled', 'water']).PID.nunique()), n_obs_filled=int(len(L.dropna(subset=['filled', 'water']))),
            water_r12=float(wide[[1, 2]].corr(method='spearman').iloc[0, 1]), water_r23=float(wide[[2, 3]].corr(method='spearman').iloc[0, 1]),
            water_icc_proxy=float(L.groupby('PID').water.transform('mean').var() / L.water.var()))
json.dump(info, open('out/longitudinal_info.json', 'w'), indent=1)
print(D.round(2).to_string()); print(info)
print(R[['section', 'outcome', 'model', 'est', 'lo', 'hi', 'p', 'n_obs', 'n_women']].round(4).to_string())
