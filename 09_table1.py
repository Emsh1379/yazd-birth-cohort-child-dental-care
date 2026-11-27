"""Table 1 (observed data) by caries treatment at 5 y, and included vs not-included singletons (supplement)."""
import pandas as pd, numpy as np, json
from scipy import stats
A = pd.read_csv('out/child_analytic.csv', dtype={'PID': str}); A = A[A.twin.fillna(0) == 0].copy()
A.loc[A.dmft_implausible == 1, ['DMFT', 'D', 'M', 'F']] = np.nan
A['boy'] = A.sex.map({3: 0.0, 4: 1.0}); A['multip'] = (A.gravidity >= 2).astype(float).where(A.gravidity.notna())
A['brush_m2'] = (A.brush == 2).astype(float).where(A.brush.notna()); A['rural'] = (A.rural3 > 0).astype(float).where(A.rural3.notna())
A['brush5y'] = A.brush5.map({'yes': 1.0, 'no': 0.0})
A['care'] = (A.F / (A.D + A.F)).where((A.D + A.F) > 0) * 100
A['bfm'] = A.bf_dur_m
A['grp'] = np.where(A.has5 == 1, np.where(A.ctx5 == 1, 'treated', 'untreated'), 'not_included')
rows = []
def cont(lab, v, dig=1):
    r = [lab]
    for g in ['untreated', 'treated', 'not_included']:
        x = A.loc[A.grp == g, v].dropna(); r.append(f'{x.mean():.{dig}f} ({x.std():.{dig}f})')
    a, b = A.loc[A.grp == 'untreated', v].dropna(), A.loc[A.grp == 'treated', v].dropna()
    c = A.loc[A.has5 == 1, v].dropna(); n = A.loc[A.grp == 'not_included', v].dropna()
    r += [stats.mannwhitneyu(a, b).pvalue, stats.mannwhitneyu(c, n).pvalue, int(A.loc[A.has5 == 1, v].isna().sum())]; rows.append(r)
def cat(lab, v, levels):
    a5 = A[A.has5 == 1]
    p = stats.chi2_contingency(pd.crosstab(a5.grp, a5[v]))[1]
    p2 = stats.chi2_contingency(pd.crosstab(A.has5, A[v]))[1]
    rows.append([lab, '', '', '', p, p2, int(a5[v].isna().sum())])
    for k, name in levels:
        r = ['   ' + name]
        for g in ['untreated', 'treated', 'not_included']:
            x = A.loc[A.grp == g, v].dropna(); r.append(f'{(x == k).sum()} ({100 * (x == k).mean():.1f})')
        rows.append(r + ['', '', ''])
def binv(lab, v):
    r = [lab]
    for g in ['untreated', 'treated', 'not_included']:
        x = A.loc[A.grp == g, v].dropna(); r.append(f'{int(x.sum())} ({100 * x.mean():.1f})')
    a5 = A[A.has5 == 1]
    r += [stats.chi2_contingency(pd.crosstab(a5.grp, a5[v]))[1], stats.chi2_contingency(pd.crosstab(A.has5, A[v]))[1], int(a5[v].isna().sum())]; rows.append(r)
rows.append(['Mother (first trimester)', '', '', '', '', '', ''])
cont('Age, years', 'age')
cat('Education', 'educ3', [(0, 'Below diploma'), (1, 'Diploma'), (2, 'University')])
cat('Socioeconomic status quintile', 'ses_q5', [(1, 'Q1 (lowest)'), (2, 'Q2'), (3, 'Q3'), (4, 'Q4'), (5, 'Q5 (highest)')])
binv('Employed outside the home', 'employed'); binv('Rural residence', 'rural'); binv('Multiparous (gravidity >=2)', 'multip')
cont('DMFT', 'DMFT'); cont('Decayed teeth (D)', 'D'); cont('Missing teeth (M)', 'M'); cont('Filled teeth (F)', 'F')
cont('Restorative care index, F/(D+F), %', 'care')
binv('Gum bleeding', 'bleed'); binv('Brushing twice a day or more', 'brush_m2'); binv('Dental visit during pregnancy', 'dentvisit')
cont('Plain water, glasses/day', 'water')
rows.append(['Child', '', '', '', '', '', ''])
binv('Boy', 'boy'); binv('Preterm birth (<37 weeks)', 'preterm'); cont('Birth weight, g', 'bw', 0)
cont('Breastfeeding duration, months', 'bfm'); binv('Tooth-brushing at 5 years', 'brush5y')
T = pd.DataFrame(rows, columns=['Characteristic', 'No treatment', 'Treatment', 'Not included', 'p_treat', 'p_incl', 'missing_in_870'])
n = A.grp.value_counts().to_dict(); print(n)
T.to_csv('out/table1.csv', index=False); print(T.to_string())
json.dump(n, open('out/table1_n.json', 'w'))
