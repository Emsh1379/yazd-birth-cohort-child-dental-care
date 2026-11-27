import pandas as pd, numpy as np, warnings, json
import statsmodels.api as sm, statsmodels.formula.api as smf
warnings.filterwarnings('ignore')
A = pd.read_csv('out/child_analytic.csv')
A = A[(A.twin.fillna(0) == 0)]
born = A[A.ga_birth.notna() | A.bw.notna() | A.sex.notna()].copy()   # live-born, followed into the child phase
print('mothers 3110 | child record', len(born), '| 5-y dental data', int(born.has5.sum()))
for c in ['ses_q5', 'educ3', 'center']:
    print(pd.crosstab(born[c], born.has5, normalize='index').round(3)[1].to_dict())
print(born.groupby('has5')[['age', 'DMFT', 'D', 'F', 'water', 'ssb_gl']].mean().round(2))
# IPW for having 5-year data
b = born.copy()
for c in ['ses_q5', 'educ3', 'age', 'DMFT', 'D', 'F', 'gravidity', 'water']: b[c] = b[c].fillna(b[c].median())
m = smf.logit('has5 ~ C(ses_q5) + C(educ3) + age + DMFT + D + F + C(center) + gravidity + water', b).fit(disp=0)
b['ps'] = m.predict(b); pm = b.has5.mean()
b['w'] = np.where(b.has5 == 1, pm / b.ps, 0)
print('IPW range', b.loc[b.has5 == 1, 'w'].describe()[['min', 'max', 'mean']].round(2).to_dict())
# weighted models on the first imputed set merged by order of the 5y sample
sets = pd.read_pickle('out/imputed_sets.pkl')
D5 = A[A.has5 == 1].reset_index(drop=True)
w = D5.merge(b[['PID', 'w']], on='PID', how='left').w.fillna(1).values
from scipy import stats
def pooled(f, term, weights=None, data=sets):
    q, u = [], []
    for d in data:
        r = smf.glm(f, d, family=sm.families.Poisson(), freq_weights=weights).fit(cov_type='HC0'); q.append(r.params[term]); u.append(r.bse[term] ** 2)
    q, u = np.array(q), np.array(u); qb, T = q.mean(), u.mean() + (1 + 1 / len(q)) * q.var(ddof=1); se = np.sqrt(T)
    return np.exp([qb, qb - 1.96 * se, qb + 1.96 * se]).round(2).tolist()
out = {}
for lab, f, t in [('SES trend', 'ctx5 ~ ses_trend + age', 'ses_trend'), ('University', 'ctx5 ~ C(educ_c) + age', 'C(educ_c)[T.2]'),
                  ('Maternal decayed per 2', 'ctx5 ~ D2 + age + C(ses_c) + C(educ_c) + C(grav_c)', 'D2'),
                  ('Visit: university', 'visit_any ~ C(educ_c) + age', 'C(educ_c)[T.2]')]:
    out[lab] = {'MI': pooled(f, t), 'MI+IPW': pooled(f, t, w)}
# complete case (no imputation)
X = A[A.has5 == 1].copy()
X['ses_trend'] = X.ses_q5; X['educ_c'] = X.educ3; X['D2'] = X.D / 2; X['grav_c'] = X.gravidity.clip(1, 4)
for lab, f, t in [('SES trend', 'ctx5 ~ ses_trend + age', 'ses_trend'), ('University', 'ctx5 ~ C(educ_c) + age', 'C(educ_c)[T.2.0]'),
                  ('Maternal decayed per 2', 'ctx5 ~ D2 + age + C(ses_trend) + C(educ_c) + C(grav_c)', 'D2')]:
    r = smf.glm(f, X.dropna(subset=['ses_trend', 'educ_c', 'D2', 'grav_c']), family=sm.families.Poisson()).fit(cov_type='HC0')
    out[lab]['complete case'] = np.exp([r.params[t], r.conf_int().loc[t, 0], r.conf_int().loc[t, 1]]).round(2).tolist()
print(json.dumps(out, indent=1)); json.dump(out, open('out/sensitivity.json', 'w'), indent=1)
