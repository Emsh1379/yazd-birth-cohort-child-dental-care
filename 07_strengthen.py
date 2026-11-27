"""Strengthening analyses: (1) prospective sugar model without brushing; (2) negative-control outcomes (general health-care use at 5 y);
(3) decomposition of the education gap into reaching a dentist and treatment once seen; (4) E-values;
(5) probabilistic bias analysis for under-ascertainment of caries by the treatment outcome, differential by SES."""
import pandas as pd, numpy as np, json, warnings
import statsmodels.api as sm, statsmodels.formula.api as smf
from scipy import stats
warnings.filterwarnings('ignore')
rng = np.random.default_rng(2026)
OUT = {}
sets = pd.read_pickle('out/imputed_sets.pkl')
add = pd.read_csv('out/extra_exposures.csv')
A = pd.read_csv('out/child_analytic.csv', dtype={'PID': str})
D = A[(A.has5 == 1) & (A.twin.fillna(0) == 0)].reset_index(drop=True)
def pool(fs, t):
    q = np.array([r.params[t] for r in fs]); u = np.array([r.bse[t] ** 2 for r in fs]); m = len(q)
    qb, W, B = q.mean(), u.mean(), q.var(ddof=1) if m > 1 else 0; T = W + (1 + 1 / m) * B; se = np.sqrt(T)
    return [float(np.exp(qb)), float(np.exp(qb - 1.96 * se)), float(np.exp(qb + 1.96 * se)), float(2 * stats.norm.sf(abs(qb / se)))]
G = 'age + C(ses_c) + C(educ_c) + C(grav_c)'
# (1) prospective sugar (4 y) -> dental-problem visit at 5 y, without brushing
L = pd.read_csv('out/long_visits.csv', dtype={'PID': str}); L5 = L[L.wave == 5].dropna(subset=['sug_lag', 'ses', 'educ3', 'D2', 'F2', 'grav', 'sexc'])
r = smf.glm('visit ~ sug_lag + age + C(grav) + sexc + ses + C(educ3) + D2 + F2', L5, family=sm.families.Poisson()).fit(cov_type='HC0')
OUT['prospective_sugar4_visit5'] = [float(np.exp(r.params.sug_lag)), *np.exp(r.conf_int().loc['sug_lag']).tolist(), float(r.pvalues.sug_lag), int(r.nobs)]
print('sugar 4y -> visit 5y (no brushing):', np.round(OUT['prospective_sugar4_visit5'], 3))
# (2) negative-control outcomes at 5 y: health-care use unrelated to caries
f5 = pd.read_pickle('parts/Newborn_Growth_60Months (6).pkl').sort_values('RowID').drop_duplicates('PID')
nc = pd.DataFrame({'PID': f5.PID.astype(str)})
num = lambda s: pd.to_numeric(s, errors='coerce')
for k, c in [('nc_multivit', 'Qry60_Q11_MultiVitamin'), ('nc_zinc', 'Qry60_Q11_Zinc'), ('nc_antibiotic', 'Qry60_Q11_AntiBiotic'), ('nc_antiallergy', 'Qry60_Q11_AntiAllergy')]:
    nc[k] = num(f5[c]).where(num(f5.Qry60_Q15).isin([1, 2]))
nc['nc_hosp'] = num(f5.Qry60_Q4).map({1: 1.0, 2: 0.0})
NC = D[['PID']].merge(nc, on='PID', how='left')
OUT['negative_control'] = {}
for k in ['nc_multivit', 'nc_zinc', 'nc_antibiotic', 'nc_antiallergy', 'nc_hosp']:
    for lab, f, t in [('SES per quintile', 'ses_trend + age', 'ses_trend'), ('University vs below diploma', 'C(educ_c) + age', 'C(educ_c)[T.2]'),
                      ('Child sugar at 4 y, per time/day', 'sug4 + ' + G + ' + sex', 'sug4')]:
        fs = []
        for d in sets:
            dd = d.copy(); dd['y'] = NC[k].values; dd['sug4'] = add.sug4.values; dd = dd.dropna(subset=['y'] + (['sug4'] if 'sug4' in f else []))
            fs.append(smf.glm(f'y ~ {f}', dd, family=sm.families.Poisson()).fit(cov_type='HC0'))
        OUT['negative_control'][f'{k} | {lab}'] = pool(fs, t) + [int(fs[0].nobs), float(NC[k].mean())]
        print(f'{k:15s} {lab:32s} RR {pool(fs, t)[0]:.2f} ({pool(fs, t)[1]:.2f}-{pool(fs, t)[2]:.2f}) p={pool(fs, t)[3]:.3f}  prev={NC[k].mean():.2f}')
# (3) decomposition of the education gap
dec = {}
for lab, data, outc in [('visit', sets, 'visit5'), ('treat_given_visit', [d[d.visit5 == 1] if 'visit5' in d else None for d in sets], 'ctx5'), ('treat', sets, 'ctx5')]:
    fs = []
    for i, d in enumerate(sets):
        dd = d.copy(); dd['visit5'] = D.visit5.values
        if lab == 'treat_given_visit': dd = dd[dd.visit5 == 1]
        fs.append(smf.glm(f'{outc} ~ C(educ_c) + age', dd, family=sm.families.Poisson()).fit(cov_type='HC0'))
    dec[lab] = pool(fs, 'C(educ_c)[T.2]')
dec['share_at_visit_step_%'] = 100 * np.log(dec['visit'][0]) / np.log(dec['treat'][0])
OUT['decomposition_university'] = dec; print('decomposition:', {k: (np.round(v, 2) if isinstance(v, list) else round(v, 1)) for k, v in dec.items()})
# (4) E-values (VanderWeele & Ding): RR>1 -> RR + sqrt(RR*(RR-1)); RR<1 -> use 1/RR
def ev(rr, lo, hi):
    f = lambda x: x + np.sqrt(x * (x - 1)) if x >= 1 else (1 / x) + np.sqrt((1 / x) * (1 / x - 1))
    lim = lo if rr >= 1 else hi
    return round(f(rr), 2), (round(f(lim), 2) if (lim > 1 if rr >= 1 else lim < 1) else 1.0)
E = json.load(open('out/extra_results.json')); Q = json.load(open('out/sugar_quartiles.json'))
R = pd.read_csv('out/rr_ctx5_adjusted.csv').set_index('exposure'); AC = json.load(open('out/access_results.json'))
items = {'Child sugar at 4 y, per time/day': E['Child sugary foods/drinks at 4 y, per time/day'][:3],
         'Child sugar at 4 y, Q4 vs Q1': Q['rr']['C(q)[T.Q4]'],
         'University vs below diploma': R.loc['Education: university vs below diploma', ['RR', 'lo', 'hi']].tolist(),
         'Mother all caries treated vs all untreated': AC['care group (ref all untreated)']["C(care_grp, Treatment('all_untreated'))[T.all_treated]"][:3],
         'Maternal decayed teeth, per 2': R.loc['Maternal decayed teeth, per 2', ['RR', 'lo', 'hi']].tolist()}
OUT['evalues'] = {k: ev(*v) for k, v in items.items()}; print('E-values:', OUT['evalues'])
# (5) probabilistic bias analysis: the outcome records treated caries only. Assume true caries prevalence at 5 y of 55-80%
# and that the probability that a child with caries is treated (ascertainment) rises with SES (Q1 lowest).
# Specificity: treatment without caries (trauma extraction, preventive pulp therapy) 0.97-1.00.
d0 = sets[0].copy(); d0['sug4'] = add.sug4.values
sub = d0.dropna(subset=['sug4']).copy()
res_sugar, res_ses, res_prev = [], [], []
for it in range(2000):
    base = rng.uniform(0.20, 0.35)                       # ascertainment in SES Q1
    step = rng.uniform(0.02, 0.07)                       # increase per SES quintile
    sp = rng.uniform(0.97, 1.00)
    se = np.clip(base + step * (sub.ses_c - 1), 0.05, 0.95)
    obs = sub.ctx5.values
    # within SES quintile, back-calculate true prevalence and draw true caries status
    true = np.zeros(len(sub))
    for q in range(1, 6):
        m = (sub.ses_c == q).values
        if m.sum() == 0: continue
        p_obs = obs[m].mean(); s = se[m].mean()
        p_true = np.clip((p_obs - (1 - sp)) / (s - (1 - sp)), p_obs, 0.98)
        ppv = s * p_true / max(p_obs, 1e-6); npv_miss = (p_true * (1 - s)) / max(1 - p_obs, 1e-6)   # P(caries | not treated)
        ppv = min(ppv, 1); npv_miss = min(max(npv_miss, 0), 1)
        o = obs[m]; true[m] = np.where(o == 1, rng.random(m.sum()) < ppv, rng.random(m.sum()) < npv_miss)
    sub['y_true'] = true.astype(float)
    if sub.y_true.mean() < 0.4 or sub.y_true.mean() > 0.95: continue
    try:
        r1 = smf.glm('y_true ~ sug4 + ' + G + ' + dmft5 + sex + brush', sub, family=sm.families.Poisson()).fit(cov_type='HC0')
        r2 = smf.glm('y_true ~ ses_trend + age', sub, family=sm.families.Poisson()).fit(cov_type='HC0')
    except Exception: continue
    b1 = rng.normal(r1.params.sug4, r1.bse.sug4); b2 = rng.normal(r2.params.ses_trend, r2.bse.ses_trend)
    res_sugar.append(np.exp(b1)); res_ses.append(np.exp(b2)); res_prev.append(sub.y_true.mean())
q = lambda x: [float(np.median(x)), float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5))]
OUT['qba'] = {'iterations': len(res_sugar), 'true_prev': q(res_prev), 'sugar4_RR': q(res_sugar), 'ses_trend_RR': q(res_ses),
              'assumptions': 'ascertainment in SES Q1 U(0.20,0.35), +U(0.02,0.07) per quintile; specificity U(0.97,1.00)'}
print('QBA:', {k: (np.round(v, 2) if isinstance(v, list) else v) for k, v in OUT['qba'].items()})
json.dump(OUT, open('out/strengthen.json', 'w'), indent=1)
