"""Is the sugar association specific? Negative-control exposures (non-sugary food groups at 4 y), adjustment for total
reported food frequency (reporting style), and a corrected bias analysis computed within SES x sugar cells."""
import pandas as pd, numpy as np, json, warnings
import statsmodels.api as sm, statsmodels.formula.api as smf
from scipy import stats
warnings.filterwarnings('ignore')
rng = np.random.default_rng(2026)
d = pd.read_csv('parts/ffq48.csv', dtype=str)
for c in ['FoodItemID', 'UsedQty_InDay', 'UsedQty_InWeek', 'UsedQty_InMonth', 'NerverUsed']: d[c] = pd.to_numeric(d[c], errors='coerce')
d['pd'] = d.UsedQty_InDay.fillna(d.UsedQty_InWeek / 7).fillna(d.UsedQty_InMonth / 30); d.loc[d.NerverUsed == 1, 'pd'] = 0; d['pd'] = d.pd.clip(upper=10)
ok = d.groupby('PID').pd.count() >= 10
GROUPS = {'sugar': [2, 5, 7, 13, 93, 94, 95, 96, 97, 98, 99, 100, 101, 102, 104, 105, 106, 107],
          'fruit': list(range(14, 31)),                 # citrus ... dates (fresh fruit)
          'vegetables': list(range(31, 50)),            # tomato ... peas
          'staples': [50, 51, 52, 53, 54],              # bread, rice, potato, pasta
          'dairy': [1, 3, 10, 11, 12],                  # milk, soy milk, cheese, yoghurt, kashk
          'protein': list(range(56, 72)),               # legumes, eggs, meat, fish
          'water': [8]}
F = pd.DataFrame({g: d[d.FoodItemID.isin(it)].groupby('PID').pd.sum() for g, it in GROUPS.items()})
F['total_nonsugar'] = d[~d.FoodItemID.isin(GROUPS['sugar'] + [8, 9, 110, 111])].groupby('PID').pd.sum()
F = F[ok.reindex(F.index).fillna(False)]; F.index = F.index.astype(str)
A = pd.read_csv('out/child_analytic.csv', dtype={'PID': str}); D = A[(A.has5 == 1) & (A.twin.fillna(0) == 0)].reset_index(drop=True)
X = D[['PID']].merge(F, left_on='PID', right_index=True, how='left')
print('children with 4-y FFQ:', X.sugar.notna().sum()); print(X.drop(columns='PID').describe().round(2).T[['mean', '50%']])
print('correlation of sugar with other groups:', X.drop(columns='PID').corr()['sugar'].round(2).to_dict())
sets = pd.read_pickle('out/imputed_sets.pkl')
def pool(fs, t):
    q = np.array([r.params[t] for r in fs]); u = np.array([r.bse[t] ** 2 for r in fs]); m = len(q)
    T = u.mean() + (1 + 1 / m) * q.var(ddof=1); se = np.sqrt(T); qb = q.mean()
    return [float(np.exp(qb)), float(np.exp(qb - 1.96 * se)), float(np.exp(qb + 1.96 * se)), float(2 * stats.norm.sf(abs(qb / se)))]
G = 'age + C(ses_c) + C(educ_c) + C(grav_c) + dmft5 + sex + brush'
OUT = {}
def run(name, terms, extra=''):
    fs = []
    for s in sets:
        dd = s.copy()
        for c in X.columns[1:]: dd[c] = X[c].values
        dd['sd_' + terms] = dd[terms] / dd[terms].std()
        dd = dd.dropna(subset=[terms] + ([e.strip() for e in extra.split('+') if e.strip()] if extra else []))
        fs.append(smf.glm(f'ctx5 ~ sd_{terms} + {G}' + (f' + {extra}' if extra else ''), dd, family=sm.families.Poisson()).fit(cov_type='HC0'))
    OUT[name] = pool(fs, 'sd_' + terms) + [int(fs[0].nobs)]
    r = OUT[name]; print(f'{name:55s} RR per SD {r[0]:.2f} ({r[1]:.2f}-{r[2]:.2f}) p={r[3]:.3f}')
print('\n-- negative-control exposures (per SD of times/day), caries treatment by 5')
for g in ['sugar', 'fruit', 'vegetables', 'staples', 'dairy', 'protein', 'water', 'total_nonsugar']: run(g, g)
print('\n-- sugar adjusted for total non-sugar food frequency (reporting style)')
run('sugar | adj total_nonsugar', 'sugar', 'total_nonsugar')
run('sugar | adj fruit + vegetables', 'sugar', 'fruit + vegetables')
# corrected bias analysis: misclassification computed within SES x sugar-quartile cells (non-differential w.r.t. sugar,
# differential by SES); and tipping point: how much would ascertainment have to rise with sugar to explain the association?
s0 = sets[0].copy(); s0['sugar'] = X.sugar.values; s0 = s0.dropna(subset=['sugar']).copy()
s0['sq'] = pd.qcut(s0.sugar, 4, labels=False)
res_sug, res_ses, res_prev = [], [], []
for it in range(2000):
    base = rng.uniform(0.20, 0.35); step = rng.uniform(0.02, 0.07); sp = rng.uniform(0.97, 1.00)
    true = np.zeros(len(s0))
    for (q, k), idx in s0.groupby(['ses_c', 'sq']).groups.items():
        m = s0.index.isin(idx); o = s0.ctx5.values[m]; se = min(base + step * (q - 1), 0.95)
        p_obs = o.mean(); p_true = float(np.clip((p_obs - (1 - sp)) / (se - (1 - sp)), p_obs, 0.99))
        ppv = min(se * p_true / max(p_obs, 1e-9), 1.0) if p_obs > 0 else 0
        miss = min(max(p_true * (1 - se) / max(1 - p_obs, 1e-9), 0), 1)
        true[m] = np.where(o == 1, rng.random(m.sum()) < ppv, rng.random(m.sum()) < miss)
    s0['yt'] = true
    r1 = smf.glm('yt ~ sugar + ' + G, s0, family=sm.families.Poisson()).fit(cov_type='HC0')
    r2 = smf.glm('yt ~ ses_trend + age', s0, family=sm.families.Poisson()).fit(cov_type='HC0')
    res_sug.append(np.exp(rng.normal(r1.params.sugar, r1.bse.sugar))); res_ses.append(np.exp(rng.normal(r2.params.ses_trend, r2.bse.ses_trend)))
    res_prev.append(s0.yt.mean())
q = lambda x: [float(np.median(x)), float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5))]
OUT['qba_cells'] = {'true_prev': q(res_prev), 'sugar_RR_per_time': q(res_sug), 'ses_trend_RR': q(res_ses)}
print('\nQBA (cells):', {k: np.round(v, 2) for k, v in OUT['qba_cells'].items()})
# tipping point: ascertainment rising by x% (relative) per sugary occasion/day would multiply the observed RR by (1+x)
obs = json.load(open('out/extra_results.json'))['Child sugary foods/drinks at 4 y, per time/day']
OUT['tipping_point'] = {'observed_RR': obs[0], 'lower_CI': obs[1],
    'note': 'Under Sp=1 the observed RR = true RR x (ascertainment ratio per unit). To explain the whole association, ascertainment of caries '
            f'would have to rise by {100 * (obs[0] - 1):.0f}% per daily sugary occasion within SES/education strata; to move the lower CI to 1, by {100 * (obs[1] - 1):.0f}%.'}
print(OUT['tipping_point']['note'])
json.dump(OUT, open('out/specificity.json', 'w'), indent=1)
