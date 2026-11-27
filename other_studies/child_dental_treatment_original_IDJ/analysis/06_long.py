"""Longitudinal analysis, ages 2-5: dental visit for a dental problem at 3, 4, 5 y (repeated binary outcome),
tooth-brushing at 2-5 y, sugar at 1, 4, 5 y. GEE (log-Poisson, exchangeable, robust SE) -> risk ratios."""
import pandas as pd, numpy as np, json, warnings
import statsmodels.api as sm, statsmodels.formula.api as smf
warnings.filterwarnings('ignore')
A = pd.read_csv('out/child_analytic.csv', dtype={'PID': str}); A = A[A.twin.fillna(0) == 0].copy()
# child sugar (all children with an FFQ, not only the 5-y dental sample)
def sug(k, items):
    d = pd.read_csv(f'parts/{k}.csv', dtype=str)
    for c in ['FoodItemID', 'UsedQty_InDay', 'UsedQty_InWeek', 'UsedQty_InMonth', 'NerverUsed']: d[c] = pd.to_numeric(d[c], errors='coerce')
    d['pd'] = d.UsedQty_InDay.fillna(d.UsedQty_InWeek / 7).fillna(d.UsedQty_InMonth / 30); d.loc[d.NerverUsed == 1, 'pd'] = 0; d['pd'] = d.pd.clip(upper=10)
    ok = d.groupby('PID').pd.count() >= 10
    s = d[d.FoodItemID.isin(items)].groupby('PID').pd.sum(); s = s[ok.reindex(s.index).fillna(False)]
    s.index = s.index.astype(str); return s
A['sug4'] = A.PID.map(sug('ffq48', [2, 5, 7, 13, 93, 94, 95, 96, 97, 98, 99, 100, 101, 102, 104, 105, 106, 107]))
A['sug5'] = A.PID.map(sug('ffq60', [2, 4, 6, 10, 45, 46, 47, 48, 49]))
code = {'no': 0, 'sometimes': 1, 'yes': 2}
for a in (2, 3, 4, 5): A[f'b{a}'] = (A[f'brush{a}'].map(code) == 2).astype(float).where(A[f'brush{a}'].notna())
A['ses'] = A.ses_q5; A['univ'] = (A.educ3 == 2).astype(float).where(A.educ3.notna()); A['lowed'] = (A.educ3 == 0).astype(float).where(A.educ3.notna())
A['D2'] = A.D / 2; A['F2'] = A.F / 2; A['dmft5'] = A.DMFT / 5; A['grav'] = A.gravidity.clip(1, 4); A['sexc'] = A.sex.map({3: 0, 4: 1})
A['sweets_daily'] = (A.sweets12_d >= 1).astype(float).where(A.sweets12_d.notna())
# ---- descriptive by age
desc = {}
for a in (3, 4, 5):
    v = A[f'visit{a}']; desc[f'visit{a}'] = dict(n=int(v.notna().sum()), pct=round(100 * v.mean(), 1))
for a in (2, 3, 4, 5):
    b = A[f'b{a}']; desc[f'brush{a}'] = dict(n=int(b.notna().sum()), pct=round(100 * b.mean(), 1))
cum = A[['visit3', 'visit4', 'visit5']].cummax(axis=1)
for a, c in zip((3, 4, 5), cum.columns):
    ok = A[['visit3', 'visit4', 'visit5'][: (a - 2)]].notna().all(axis=1)
    desc[f'ever_by_{a}_complete'] = round(100 * cum.loc[ok, c].mean(), 1)
# by SES and education over age
grid = []
for a in (3, 4, 5):
    for g, col in [('SES', 'ses'), ('Education', 'educ3')]:
        t = A.groupby(col)[f'visit{a}'].mean().mul(100).round(1)
        for k, v in t.items(): grid.append(dict(age=a, group=g, level=k, pct=v))
    for g, col in [('SES', 'ses'), ('Education', 'educ3')]:
        t = A.groupby(col)[f'b{a}'].mean().mul(100).round(1)
        for k, v in t.items(): grid.append(dict(age=a, group=g + '_brush', level=k, pct=v))
t = A.groupby('educ3')['b2'].mean().mul(100).round(1)
for k, v in t.items(): grid.append(dict(age=2, group='Education_brush', level=k, pct=v))
t = A.groupby('ses')['b2'].mean().mul(100).round(1)
for k, v in t.items(): grid.append(dict(age=2, group='SES_brush', level=k, pct=v))
pd.DataFrame(grid).to_csv('out/long_by_group.csv', index=False)
# ---- long format
rows = []
for a in (3, 4, 5):
    d = A[['PID', 'age', 'ses', 'univ', 'lowed', 'educ3', 'D2', 'F2', 'dmft5', 'grav', 'sexc', 'sweets_daily', 'sug4', 'sug5', 'bleed', 'brush']].copy()
    d['wave'] = a; d['visit'] = A[f'visit{a}']; d['brush_lag'] = A[f'b{a - 1}']; d['brush_now'] = A[f'b{a}']
    d['sug_t'] = {3: np.nan, 4: A.sug4, 5: A.sug5}[a] if a != 3 else np.nan
    d['sug_lag'] = A.sug4 if a == 5 else np.nan
    rows.append(d)
L = pd.concat(rows).dropna(subset=['visit']).sort_values(['PID', 'wave']).reset_index(drop=True)
L['w4'] = (L.wave == 4).astype(int); L['w5'] = (L.wave == 5).astype(int); L['tc'] = L.wave - 3
L['pid'] = pd.factorize(L.PID)[0]
L.to_csv('out/long_visits.csv', index=False)
def gee(f, d, name, terms):
    d = d.dropna(subset=[v for v in ['visit', 'ses', 'educ3', 'D2', 'F2', 'grav', 'sexc', 'age'] if v in f] + [t for t in terms if t in d.columns])
    m = smf.gee(f, 'pid', d, family=sm.families.Poisson(), cov_struct=sm.cov_struct.Exchangeable()).fit()
    ci = m.conf_int()
    out = {t: [float(np.exp(m.params[t])), float(np.exp(ci.loc[t, 0])), float(np.exp(ci.loc[t, 1])), float(m.pvalues[t])] for t in terms}
    out['_n'] = [int(d.pid.nunique()), int(len(d))]
    print(f'\n== {name}  children={d.pid.nunique()} observations={len(d)}')
    for t in terms: r = out[t]; print(f'   {t:28s} RR {r[0]:.2f} ({r[1]:.2f}-{r[2]:.2f}) p={r[3]:.4f}')
    return out
R = {}
base = 'visit ~ C(wave) + age + C(grav) + sexc'
R['M1 SES'] = gee(base + ' + ses', L, 'M1: SES (per quintile)', ['ses', 'C(wave)[T.4]', 'C(wave)[T.5]'])
R['M1 educ'] = gee(base + ' + C(educ3)', L, 'M1: education', ['C(educ3)[T.1.0]', 'C(educ3)[T.2.0]'])
R['M2 maternal'] = gee(base + ' + ses + C(educ3) + D2 + F2', L, 'M2: maternal decayed and filled teeth (adj SES, education)', ['D2', 'F2', 'ses', 'C(educ3)[T.2.0]'])
R['M3 brushing'] = gee(base + ' + ses + C(educ3) + D2 + F2 + brush_lag', L, 'M3: + child brushing at previous wave', ['brush_lag', 'ses', 'C(educ3)[T.2.0]', 'D2'])
R['M4 sweets12'] = gee(base + ' + ses + C(educ3) + D2 + F2 + sweets_daily', L, 'M4: + daily sweets at 12 months', ['sweets_daily'])
L45 = L[L.wave >= 4]
R['M5 sugar'] = gee('visit ~ C(wave) + age + C(grav) + sexc + ses + C(educ3) + D2 + F2 + brush_lag + sug_t', L45, 'M5: sugary foods/drinks, same wave (4 and 5 y)', ['sug_t', 'brush_lag', 'ses', 'C(educ3)[T.2.0]'])
L5 = L[L.wave == 5]
R['M6 sugar lag'] = gee('visit ~ age + C(grav) + sexc + ses + C(educ3) + D2 + F2 + brush_lag + sug_lag', L5.assign(pid=range(len(L5))), 'M6: sugar at 4 y -> visit at 5 y (prospective)', ['sug_lag', 'brush_lag'])
# does the social gradient widen with age?
R['M7 SESxage'] = gee(base + ' + ses*tc', L, 'M7: SES x age (gradient change per year)', ['ses', 'ses:tc'])
R['M7 educxage'] = gee(base + ' + univ*tc', L, 'M7: university x age', ['univ', 'univ:tc'])
# brushing trajectories (2-5 y) by education
B = []
for a in (2, 3, 4, 5):
    d = A[['PID', 'age', 'ses', 'educ3', 'univ', 'grav', 'sexc', 'D2', 'F2', 'brush']].copy(); d['wave'] = a; d['b'] = A[f'b{a}']; B.append(d)
B = pd.concat(B).dropna(subset=['b', 'educ3', 'ses']).sort_values(['PID', 'wave']); B['pid'] = pd.factorize(B.PID)[0]; B['tc'] = B.wave - 2
m = smf.gee('b ~ C(wave) + C(educ3) + ses + age + C(grav) + sexc + brush', 'pid', B.dropna(subset=['brush']), family=sm.families.Poisson(), cov_struct=sm.cov_struct.Exchangeable()).fit()
ci = m.conf_int(); R['Brushing'] = {t: [float(np.exp(m.params[t])), float(np.exp(ci.loc[t, 0])), float(np.exp(ci.loc[t, 1])), float(m.pvalues[t])] for t in ['C(educ3)[T.2.0]', 'ses', 'brush', 'C(wave)[T.5]']}
R['Brushing']['_n'] = [int(B.pid.nunique()), int(len(B))]
print('\n== Child brushing (yes) 2-5 y: children', B.pid.nunique(), 'obs', len(B))
for t, r in R['Brushing'].items():
    if t != '_n': print(f'   {t:28s} RR {r[0]:.2f} ({r[1]:.2f}-{r[2]:.2f}) p={r[3]:.4f}')
# sensitivity: children with all three waves
full = L.groupby('pid').wave.transform('count') == 3
R['S complete 3 waves'] = gee(base + ' + ses + C(educ3) + D2 + F2', L[full], 'Sensitivity: children with all 3 waves', ['ses', 'C(educ3)[T.2.0]', 'D2'])
json.dump({'desc': desc, 'models': R}, open('out/long_results.json', 'w'), indent=1)
print('\n', json.dumps(desc, indent=0))
