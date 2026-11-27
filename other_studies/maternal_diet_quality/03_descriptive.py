"""Diet objective - step 3: descriptive tables (observed data, diet sample)."""
import json, numpy as np, pandas as pd
from items import ITEMS, GROUP_LABEL
df0 = pd.read_csv('out/analytic_diet.csv'); df = df0[df0.diet_ok == True].copy()
df['hq'] = df.hPDI_q4

def mean_sd(s): s = s.dropna(); return f'{s.mean():.1f} ({s.std():.1f})'
def med_iqr(s, d=1): s = s.dropna(); return f'{s.median():.{d}f} ({s.quantile(.25):.{d}f}–{s.quantile(.75):.{d}f})'
def pct(s, v=1): s = s.dropna(); return f'{(s == v).sum()} ({100 * (s == v).mean():.1f})'
from scipy import stats
def p_cont(v): g = [df.loc[df.hq == k, v].dropna() for k in (1, 2, 3, 4)]; return stats.kruskal(*g).pvalue
def p_cat(v): t = pd.crosstab(df[v], df.hq); return stats.chi2_contingency(t)[1]
def fp(p): return '<0.001' if p < 0.001 else f'{p:.3f}'

rows = []
def add(lab, fn, var, ptype, **kw):
    v = var
    r = [lab, fn(df[v], **kw)] + [fn(df.loc[df.hq == k, v], **kw) for k in (1, 2, 3, 4)]
    r.append(fp(p_cont(v) if ptype == 'c' else p_cat(v))); rows.append(r)
def sec(t): rows.append([t, '', '', '', '', '', ''])
sec('Sociodemographic')
add('Age, years, mean (SD)', mean_sd, 'age', 'c')
for k, l in [(1, 'very low'), (5, 'very high')]:
    add(f'SES quintile: {l}, n (%)', pct, 'ses_q5', 'k', v=k)
add('University education, n (%)', pct, 'educ3', 'k', v=2)
add('Gravidity, median (IQR)', med_iqr, 'gravidity', 'c', d=0)
add('BMI, kg/m², mean (SD)', mean_sd, 'bmi', 'c')
add('Tobacco exposure (any), n (%)', pct, 'tobacco', 'k')
add('Diabetes, n (%)', pct, 'diabetes', 'k')
sec('Oral hygiene and dental care')
add('Brushing ≥ twice/day, n (%)', pct, 'brush', 'k', v=2)
add('Daily flossing, n (%)', pct, 'floss', 'k', v=2)
add('Dental visit in this pregnancy, n (%)', pct, 'dentvisit', 'k')
sec('Diet and fluids')
add('Energy, kcal/day, mean (SD)', mean_sd, 'energy', 'c')
add('Plain water, glasses/day, median (IQR)', med_iqr, 'water', 'c')
add('Free sugar, g/day, median (IQR)', med_iqr, 'free_sugar_g', 'c')
add('Sugar intake occasions/day, median (IQR)', med_iqr, 'sugar_occ', 'c')
add('Fruit and vegetables, servings/day, median (IQR)', med_iqr, 'FV', 'c')
add('Dairy, servings/day, median (IQR)', med_iqr, 'DAIRY', 'c')
add('Tea, glasses/day, median (IQR)', med_iqr, 'TEA', 'c')
add('≥ 4 meals/day, n (%)', lambda s, **k: f"{(s >= 2).sum()} ({100 * (s.dropna() >= 2).mean():.1f})", 'meals_cat', 'k')
sec('Outcomes')
add('DMFT, mean (SD)', mean_sd, 'DMFT', 'c')
add('Decayed (D), mean (SD)', mean_sd, 'D', 'c')
add('Missing (M), mean (SD)', mean_sd, 'M', 'c')
add('Filled (F), mean (SD)', mean_sd, 'F', 'c')
add('Gum bleeding on brushing, n (%)', pct, 'bleed', 'k')
ns = [len(df)] + [int((df.hq == k).sum()) for k in (1, 2, 3, 4)]
rng = [f"{int(df.loc[df.hq == k, 'hPDI'].min())}–{int(df.loc[df.hq == k, 'hPDI'].max())}" for k in (1, 2, 3, 4)]
t1 = dict(header=['Characteristic', f'All (n = {ns[0]:,})'] + [f'Q{k} hPDI {rng[k - 1]} (n = {ns[k]})' for k in (1, 2, 3, 4)] + ['P'], rows=rows)

# Table 2: diet-quality scores and food groups
rows2 = []
def drow(lab, v, d=1, unit=''):
    s = df[v]; rows2.append([lab, unit, f'{s.mean():.{d}f} ({s.std():.{d}f})', med_iqr(s, d), f'{(s > 0).mean() * 100:.0f}'])
rows2.append(['Diet-quality and pattern scores', '', '', '', ''])
for v, lab, rngtxt in [('hPDI', 'Healthful plant-based diet index', '18–90'), ('uPDI', 'Unhealthful plant-based diet index', '18–90'), ('PDI', 'Overall plant-based diet index', '18–90'),
                       ('DASH', 'DASH score', '8–40'), ('aMED', 'Mediterranean diet score (aMED-8)', '0–8'), ('EDIP', 'Empirical dietary inflammatory pattern (EDIP)', 'continuous')]:
    drow(f'{lab} (range {rngtxt})', v, 2 if v == 'EDIP' else 1, 'score')
rows2.append(['Sugar', '', '', '', ''])
drow('Free sugar', 'free_sugar_g', 1, 'g/day'); drow('Sugar-containing intake occasions', 'sugar_occ', 2, 'times/day')
drow('Sugar, sweets and desserts', 'SWT', 1, 'tsp sugar-eq/day'); drow('Sugar-sweetened beverages', 'SSB', 2, 'glasses/day')
rows2.append(['Food groups', '', '', '', ''])
for g in ['FRU', 'JUI', 'VEG', 'FV', 'DAIRY', 'WG', 'RG', 'POT', 'LEG', 'NUT', 'RMEAT', 'PMEAT', 'POUL', 'FISH', 'EGG', 'VOIL', 'HFAT', 'AFAT', 'TEA', 'SALT']:
    lab = GROUP_LABEL.get(g, 'Fruit and vegetables (whole fruit + vegetables)')
    unit = {'VOIL': 'tsp-eq/day', 'HFAT': 'tsp-eq/day', 'AFAT': 'tsp-eq/day', 'TEA': 'glasses/day', 'SALT': 'tsp/day'}.get(g, 'servings/day')
    drow(lab, g, 2, unit)
drow('Dairy calcium (estimated)', 'dairy_ca_mg', 0, 'mg/day')
t2 = dict(header=['Measure', 'Unit', 'Mean (SD)', 'Median (IQR)', '% > 0'], rows=rows2)

# Table S1: item list
meta = pd.read_csv('out/ffq_items.csv', index_col=0)
W = df  # item intakes are not in the analytic file; describe item users from the FFQ file
Wr = pd.read_csv('data/ffq_wide_deidentified.csv.gz').set_index('PID')
Wr = Wr.loc[Wr.index.intersection(df.PID)]
rowsS = []
for i, r in meta.iterrows():
    u = Wr[f'i{i}']
    rowsS.append([str(i), r['name'], r['unit'], r['conf'], GROUP_LABEL.get(r['group'], 'excluded') if isinstance(r['group'], str) else 'excluded',
                  f"{r['serv']:.3g}" if r['serv'] else '–', f"{(u > 0).mean() * 100:.0f}", f"{u[u > 0].median():.2g}" if (u > 0).any() else '–'])
tS1 = dict(header=['ID', 'Food item (reconstructed)', 'Household unit', 'Identification', 'Food group', 'Servings per unit', '% users', 'Median units/day (users)'], rows=rowsS)

load = pd.read_csv('out/pca_loadings.csv', index_col=0)
tS2 = dict(header=['Food group', 'Pattern 1: refined-bread', 'Pattern 2: fast-food / hydrogenated fat', 'Pattern 3: sugar–tea'],
           rows=[[GROUP_LABEL.get(g, g)] + [f'{x:.2f}' for x in load.loc[g]] for g in load.index])
json.dump(dict(t1=t1, t2=t2, tS1=tS1, tS2=tS2), open('out/desc_tables.json', 'w'), ensure_ascii=False, indent=0)
print(pd.DataFrame(rows, columns=t1['header']).to_string())
print(pd.DataFrame(rows2, columns=t2['header']).to_string())
print(meta.conf.value_counts())
