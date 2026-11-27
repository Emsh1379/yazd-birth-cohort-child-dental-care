"""
Objective 1 - Step 3: descriptive tables.
Table 1: characteristics of women at the first-trimester (enrolment) visit, overall (with missing data, PERSIAN style) and by water quartile.
Table 2: oral-health outcome table (DMFT and components, gum bleeding) by water quartile.
"""
import pandas as pd, numpy as np, json
from scipy import stats
import statsmodels.formula.api as smf

df = pd.read_csv('out/analytic_obj1.csv')
A = df[df.water.notna() & df.DMFT.notna()].copy()                     # DMFT analytic sample
Qc = df.water.quantile([.25, .5, .75]).values
qlab = [f'Q1 (≤{Qc[0]:.2f})', f'Q2 ({Qc[0]:.2f}–{Qc[1]:.2f}]', f'Q3 ({Qc[1]:.2f}–{Qc[2]:.2f}]', f'Q4 (>{Qc[2]:.2f})']
G = [A[A.water_q == k] for k in (1, 2, 3, 4)]
N = len(A)

def pfmt(p):
    return '<0.001' if p < 0.001 else f'{p:.3f}'
def miss(v):
    m = A[v].isna().sum(); return f'{m} ({100 * m / N:.1f})'

rows = [['N', f'{N}', '', *[f'{len(g)}' for g in G], '']]
def cont(v, lab, d=1, med=False):
    x = A[v].dropna(); gs = [g[v].dropna() for g in G]
    if med:
        f = lambda s: f'{s.median():.{d}f} ({s.quantile(.25):.{d}f}–{s.quantile(.75):.{d}f})'
    else:
        f = lambda s: f'{s.mean():.{d}f} ({s.std():.{d}f})'
    rows.append([lab, f(x), miss(v), *[f(s) for s in gs], pfmt(stats.kruskal(*gs).pvalue)])
def cat(v, lab, levels):
    tab = pd.crosstab(A[v], A.water_q); p = stats.chi2_contingency(tab)[1]
    rows.append([lab, '', miss(v), '', '', '', '', pfmt(p)])
    for code, name in levels:
        tot = (A[v] == code).sum(); den = A[v].notna().sum()
        cells = []
        for g in G:
            dn = g[v].notna().sum(); k = (g[v] == code).sum(); cells.append(f'{k} ({100 * k / dn:.1f})')
        rows.append(['   ' + name, f'{tot} ({100 * tot / den:.1f})', '', *cells, ''])

cont('water', 'Water intake, glasses/day, median (IQR)', 2, med=True)
cont('age', 'Age, years, mean (SD)')
cont('ga_enrol', 'Gestational age at enrolment, weeks, mean (SD)')
cat('ses_q5', 'Socioeconomic status (cohort SES index, quintile), n (%)', [(1, 'Very low'), (2, 'Low'), (3, 'Intermediate'), (4, 'High'), (5, 'Very high')])
cat('center', 'Recruitment center, n (%)', [(1, 'Center 1'), (2, 'Center 2'), (3, 'Center 3'), (4, 'Center 4')])
cat('educ3', 'Education, n (%)', [(0, '< Diploma'), (1, 'Diploma'), (2, 'University')])
cont('bmi', 'Pre-pregnancy BMI, kg/m², mean (SD)')
cont('gravidity', 'Gravidity (incl. current), mean (SD)')
cat('tobacco', 'Tobacco or second-hand smoke exposure, n (%)', [(1, 'Yes')])
cat('diabetes', 'Pre-existing diabetes, n (%)', [(1, 'Yes')])
cat('brush', 'Tooth-brushing, n (%)', [(0, '< once/day'), (1, 'Once/day'), (2, '≥ twice/day')])
cat('floss', 'Dental floss, n (%)', [(0, 'Never'), (1, 'Less than daily'), (2, 'Daily')])
cat('herbal', 'Herbal intake, n (%)', [(1, 'Yes')])
cat('dentvisit', 'Dental visit in the current pregnancy, n (%)', [(1, 'Yes')])
cat('nausea', 'Severe nausea/vomiting in the current pregnancy, n (%)', [(1, 'Yes')])
cat('rural3', 'Living in an area with a rural character, n (%)', [(0, 'No'), (1, 'Sometimes'), (2, 'Yes')])
cat('wsource', 'Main drinking-water source, n (%)', [(0, 'Piped (tap) water'), (1, 'Bottled mineral water'), (2, 'Well, spring, tanker or other')])
cat('purifier3', 'Home water purifier, n (%)', [(0, 'None'), (1, 'Refrigerator filter only'), (2, 'Purification device')])
cat('leisure_pa', 'Leisure-time physical activity in the last 7 days, n (%)', [(1, 'Yes')])
cont('tea_gl', 'Tea, glasses/day, median (IQR)', 2, med=True)
cont('ssb_gl', 'Sugar-sweetened beverages, glasses/day, median (IQR)', 2, med=True)
cont('milk_gl', 'Milk, glasses/day, median (IQR)', 2, med=True)
cont('doogh_gl', 'Doogh, glasses/day, median (IQR)', 2, med=True)
cont('total_sugar_g', 'Total sugar, g/day, median (IQR)', 0, med=True)
cont('total_fluid_gl', 'Total fluid (water + other drinks), glasses/day, median (IQR)', 2, med=True)
cont('total_fluid_L', 'Total fluid, L/day (1 glass = 240 ml), median (IQR)', 2, med=True)
cat('meets_efsa', 'Total fluid ≥ 1.84 L/day (EFSA adequate intake), n (%)', [(1, 'Yes')])
T1 = pd.DataFrame(rows, columns=['Characteristic', 'Total', 'Missing, n (%)', *qlab, 'P'])

# ------------------------------------------------------------------ Table 2: outcomes
B = df[df.water.notna() & df.bleed.notna()].copy()
GB = [B[B.water_q == k] for k in (1, 2, 3, 4)]
r2 = [['Women with DMFT data, n', f'{N}', *[f'{len(g)}' for g in G], '', '']]
def trend_cont(v, data):
    d = data.dropna(subset=[v]); return smf.ols(f'{v} ~ water_q', d).fit().pvalues['water_q']
def trend_bin(y, data):
    d = data.dropna(subset=[y]); return smf.logit(f'{y} ~ water_q', d).fit(disp=0).pvalues['water_q']
def ocont(v, lab, data=A, groups=G, med=False, d=1):
    f = (lambda s: f'{s.median():.0f} ({s.quantile(.25):.0f}–{s.quantile(.75):.0f})') if med else (lambda s: f'{s.mean():.{d}f} ({s.std():.{d}f})')
    gs = [g[v].dropna() for g in groups]
    r2.append([lab, f(data[v].dropna()), *[f(s) for s in gs], pfmt(stats.kruskal(*gs).pvalue), pfmt(trend_cont(v, data))])
def obin(mask_fn, lab, data=A, groups=G, name='_b'):
    data = data.copy(); data[name] = mask_fn(data).astype(float)
    gs = [mask_fn(g) for g in groups]
    tab = pd.crosstab(data[name], data.water_q)
    r2.append([lab, f'{int(data[name].sum())} ({100 * data[name].mean():.1f})', *[f'{int(s.sum())} ({100 * s.mean():.1f})' for s in gs],
               pfmt(stats.chi2_contingency(tab)[1]), pfmt(trend_bin(name, data))])
def header(lab):
    r2.append([lab, '', '', '', '', '', '', ''])
header('DMFT index')
ocont('DMFT', '   DMFT, mean (SD)')
ocont('DMFT', '   DMFT, median (IQR)', med=True)
for lo, hi, lab in [(0, 4, '0–4'), (5, 9, '5–9'), (10, 14, '10–14'), (15, 99, '≥15')]:
    obin(lambda d, lo=lo, hi=hi: d.DMFT.between(lo, hi), f'   DMFT {lab}, n (%)')
header('DMFT components')
ocont('D', '   Decayed teeth (D), mean (SD)'); obin(lambda d: d.D >= 1, '      ≥1 decayed tooth, n (%)')
ocont('M', '   Missing teeth (M), mean (SD)'); obin(lambda d: d.M >= 1, '      ≥1 missing tooth, n (%)')
ocont('F', '   Filled teeth (F), mean (SD)'); obin(lambda d: d.F >= 1, '      ≥1 filled tooth, n (%)')
A['care_index'] = 100 * A.F / A.DMFT.where(A.DMFT > 0)
for g in G: g['care_index'] = 100 * g.F / g.DMFT.where(g.DMFT > 0)
ocont('care_index', '   Care index F/DMFT × 100, mean (SD)', d=1)
header('Gum bleeding when brushing')
r2.append(['   Women with bleeding data, n', f'{len(B)}', *[f'{len(g)}' for g in GB], '', ''])
obin(lambda d: d.bleed == 1, '   Any bleeding (sometimes or more), n (%)', data=B, groups=GB)
for code, lab in [(1, 'No / rarely'), (2, 'Sometimes'), (3, 'Often'), (4, 'Almost always')]:
    obin(lambda d, code=code: d.bleed_ord == code, f'      {lab}, n (%)', data=B, groups=GB)
T2 = pd.DataFrame(r2, columns=['Outcome', 'Total', *qlab, 'P', 'P-trend'])

T1.to_csv('out/table1.csv', index=False); T2.to_csv('out/table2_outcomes.csv', index=False)
json.dump({'qlab': qlab}, open('out/qlab.json', 'w'))
print(T1.to_string()); print(T2.to_string())
