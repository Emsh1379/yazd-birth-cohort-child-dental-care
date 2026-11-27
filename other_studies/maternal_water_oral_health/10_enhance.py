"""Objective 1 - Step 10: reviewer-oriented additional analyses.
(1) Substitution models: replacing one glass/day of sugar-sweetened beverages (SSB), tea, milk or doogh with plain water, total fluid
    held constant (leave-one-out beverage models).
(2) Adjustment for sugar-intake frequency, diet quality (healthful plant-based diet index, hPDI) and total energy (Model 4).
(3) Included vs excluded women (selection).
(4) Glass-volume sensitivity (200, 240, 300 mL) for per-litre estimates and fluid adequacy.
All models: Model 2 covariates, 20 imputed data sets, Rubin's rules."""
import json, warnings
import numpy as np, pandas as pd
import statsmodels.formula.api as smf
from scipy import stats
warnings.filterwarnings('ignore')
df = pd.read_csv('out/analytic_obj1.csv'); imps = pd.read_pickle('out/imputed_20_v4_cohortSES.pkl')
diet = pd.read_csv('/home/claude/objdiet/out/analytic_diet.csv')[['PID', 'sugar_occ', 'hPDI', 'uPDI', 'energy', 'free_sugar_g', 'diet_ok']]
M2 = 'age + C(ses_q5) + bmi + gravidity + tobacco + diabetes + C(brush) + C(floss) + dentvisit'   # recruitment center and herbal intake removed (co-author review)
OCS = [('DMFT', 'nb'), ('D', 'nb'), ('M', 'nb'), ('F', 'nb'), ('bleed', 'logit')]
def fitm(kind, f, d): return smf.negativebinomial(f, d).fit(disp=0, maxiter=300) if kind == 'nb' else smf.logit(f, d).fit(disp=0)
def rubin(es, ses):
    es, ses = np.asarray(es), np.asarray(ses); m = len(es); q = es.mean(); U = (ses ** 2).mean(); B = es.var(ddof=1); T = U + (1 + 1 / m) * B
    r = (1 + 1 / m) * B / U if U > 0 else 0; dfree = (m - 1) * (1 + 1 / r) ** 2 if r > 0 else 1e6
    return q, np.sqrt(T), 2 * stats.t.sf(abs(q / np.sqrt(T)), dfree)
def pooled(oc, kind, f, term, sets=None, sub=None):
    es, ses, n = [], [], None
    for d in (sets or imps):
        d2 = d if sub is None else d[sub(d)]
        d2 = d2.dropna(subset=[oc, 'water'] + [c for c in ['sugar_occ', 'hPDI', 'energy'] if c in f])
        r = fitm(kind, f'{oc} ~ {f}', d2); es.append(r.params[term]); ses.append(r.bse[term]); n = int(r.nobs)
    q, s, p = rubin(es, ses)
    return dict(est=float(np.exp(q)), lo=float(np.exp(q - 1.96 * s)), hi=float(np.exp(q + 1.96 * s)), p=float(p), n=n)
R = []
# ---------------------------------------------------------------- (1) substitution
BEV = ['tea_gl', 'ssb_gl', 'milk_gl', 'doogh_gl']
for d in imps:
    d['tot_fl'] = d.water + d[BEV].sum(axis=1)
LAB = {'ssb_gl': 'sugar-sweetened beverages', 'tea_gl': 'tea', 'milk_gl': 'milk', 'doogh_gl': 'doogh'}
for rep in ['ssb_gl', 'tea_gl', 'milk_gl', 'doogh_gl']:
    others = ' + '.join(b for b in BEV if b != rep)
    for oc, kind in OCS:
        o = pooled(oc, kind, f'water + {others} + tot_fl + sugar25 + {M2}', 'water')
        R.append(dict(section='substitution', outcome=oc, model=f'Replace 1 glass/day of {LAB[rep]} with plain water', **o))
# ---------------------------------------------------------------- (2) diet quality, sugar frequency, energy
dsets = [d.merge(diet, on='PID', how='left') for d in imps]
okd = lambda d: d.diet_ok == 1
for oc, kind in OCS:
    base = f'water + tea_gl + ssb_gl + milk_gl + doogh_gl + sugar25 + {M2}'
    R.append(dict(section='diet', outcome=oc, model='Model 3 (women with valid FFQ)', **pooled(oc, kind, base, 'water', dsets, okd)))
    R.append(dict(section='diet', outcome=oc, model='Model 3 + sugar-intake frequency', **pooled(oc, kind, base + ' + sugar_occ', 'water', dsets, okd)))
    R.append(dict(section='diet', outcome=oc, model='Model 4: Model 3 + sugar frequency, hPDI and total energy', **pooled(oc, kind, base + ' + sugar_occ + hPDI + I(energy/1000)', 'water', dsets, okd)))
    R.append(dict(section='diet', outcome=oc, model='Model 4 with uPDI instead of hPDI', **pooled(oc, kind, base + ' + sugar_occ + uPDI + I(energy/1000)', 'water', dsets, okd)))
# sugar frequency itself in Model 4 (per occasion/day)
for oc, kind in OCS:
    o = pooled(oc, kind, f'water + tea_gl + ssb_gl + milk_gl + doogh_gl + sugar25 + sugar_occ + hPDI + I(energy/1000) + {M2}', 'sugar_occ', dsets, okd)
    R.append(dict(section='diet_terms', outcome=oc, model='Sugar-intake occasions/day (Model 4)', **o))
# ---------------------------------------------------------------- (4) glass volume
main = {}
for oc, kind in OCS:
    main[oc] = pooled(oc, kind, f'water + {M2}', 'water')
GL = []
for v in (200, 240, 300):
    row = dict(volume=v)
    for oc in ['DMFT', 'bleed']:
        b = np.log(main[oc]['est']); lo = np.log(main[oc]['lo']); hi = np.log(main[oc]['hi']); k = 1000 / v
        row[oc] = f"{np.exp(b * k):.3f} ({np.exp(lo * k):.3f}–{np.exp(hi * k):.3f})"
    # adequacy: total fluid >= 1.84 L
    thr = 1840 / v
    es = {oc: ([], []) for oc in ['DMFT', 'bleed']}; pct = []
    for d in imps:
        d = d.copy(); d['meets_v'] = (d.total_fluid_gl >= thr).astype(int); pct.append(100 * d.loc[d.DMFT.notna() & d.water.notna(), 'meets_v'].mean())
        for oc, kind in [('DMFT', 'nb'), ('bleed', 'logit')]:
            r = fitm(kind, f'{oc} ~ meets_v + {M2}', d.dropna(subset=[oc, 'water', 'total_fluid_gl'])); es[oc][0].append(r.params['meets_v']); es[oc][1].append(r.bse['meets_v'])
    row['pct_meet'] = f'{np.mean(pct):.1f}'
    for oc in ['DMFT', 'bleed']:
        q, s, p = rubin(*es[oc]); row[f'{oc}_meet'] = f'{np.exp(q):.3f} ({np.exp(q - 1.96 * s):.3f}–{np.exp(q + 1.96 * s):.3f})'
    row['L_per_day_median'] = f"{df.water.median() * v / 1000:.2f}"
    GL.append(row)
# ---------------------------------------------------------------- (3) included vs excluded
inc = df.water.notna() & (df.DMFT.notna() & ~(df.DMFT > 32) | df.bleed.notna())
inc_d = df.water.notna() & df.DMFT.notna()
df['included'] = inc_d.astype(int)
rows = [['Women, n', f'{int(inc_d.sum()):,}', f'{int((~inc_d).sum()):,}', '']]
def cmp(v, lab, kind):
    a, b = df.loc[inc_d, v].dropna(), df.loc[~inc_d, v].dropna()
    if kind == 'cont':
        p = stats.mannwhitneyu(a, b).pvalue; return [lab, f'{a.mean():.2f} ({a.std():.2f})', f'{b.mean():.2f} ({b.std():.2f})', '<0.001' if p < 0.001 else f'{p:.3f}']
    if kind == 'bin':
        p = stats.chi2_contingency(pd.crosstab(df.loc[df[v].notna(), v], df.loc[df[v].notna(), 'included']))[1]
        return [lab, f'{100 * a.mean():.1f}', f'{100 * b.mean():.1f}', '<0.001' if p < 0.001 else f'{p:.3f}']
for v, lab, k in [('age', 'Age, years', 'cont'), ('ses_q5', 'SES quintile (1–5)', 'cont'), ('ga_enrol', 'Gestational age at enrolment, weeks', 'cont'),
                  ('bmi', 'Pre-pregnancy BMI, kg/m²', 'cont'), ('gravidity', 'Gravidity', 'cont'), ('diabetes', 'Pre-existing diabetes, %', 'bin'),
                  ('tobacco', 'Tobacco exposure, %', 'bin'), ('water', 'Plain water, glasses/day', 'cont'), ('bleed', 'Gum bleeding, %', 'bin')]:
    rows.append(cmp(v, lab, k))
df['univ'] = (df.educ3 == df.educ3.max()).astype(float).where(df.educ3.notna())
rows.append(cmp('univ', 'University education, %', 'bin'))
ct = pd.crosstab(df.center, df.included); p = stats.chi2_contingency(ct)[1]
for c in ct.index:
    rows.append([f'Center {int(c)}, %', f'{100 * ct.loc[c, 1] / ct[1].sum():.1f}', f'{100 * ct.loc[c, 0] / ct[0].sum():.1f}', ('<0.001' if p < 0.001 else f'{p:.3f}') if c == ct.index[0] else ''])
reasons = dict(no_water=int(df.water.isna().sum()), no_dmft=int((df.water.notna() & df.DMFT.isna()).sum()))
Rdf = pd.DataFrame(R); Rdf.to_csv('out/enhance_results.csv', index=False)
json.dump(dict(glass=GL, tExcl=dict(header=['Characteristic', 'Included (DMFT analysis)', 'Excluded', 'P'], rows=rows), reasons=reasons,
               main={k: v for k, v in main.items()}), open('out/enhance.json', 'w'), indent=1, ensure_ascii=False)
pd.set_option('display.width', 250)
print(Rdf[['section', 'outcome', 'model', 'est', 'lo', 'hi', 'p', 'n']].round(4).to_string())
print(pd.DataFrame(GL).to_string()); [print(r) for r in rows]; print(reasons)
