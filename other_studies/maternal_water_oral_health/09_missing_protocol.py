"""Objective 1 - Step 9: missing-data protocol outputs for Additional file 1.
(1) missing-data patterns; (2) imputation diagnostics: observed vs imputed distributions, between-imputation variability,
fraction of missing information (FMI) and relative efficiency of the main estimates; (3) extreme-scenario (not-missing-at-random)
analyses for the two covariates with most missing data; (4) attrition in the longitudinal analysis."""
import json, warnings
import numpy as np, pandas as pd
import statsmodels.formula.api as smf
from scipy import stats
warnings.filterwarnings('ignore')
df = pd.read_csv('out/analytic_obj1.csv'); imps = pd.read_pickle('out/imputed_20_v4_cohortSES.pkl')
M2 = 'age + C(ses_q5) + bmi + gravidity + tobacco + diabetes + C(brush) + C(floss) + dentvisit'   # recruitment center and herbal intake removed (co-author review)
MV = [('ses_q5', 'SES'), ('bmi', 'BMI'), ('gravidity', 'Gravidity'), ('tobacco', 'Tobacco'), ('brush', 'Brushing'), ('floss', 'Floss'),
      ('dentvisit', 'Dental visit')]
ana = df[df.water.notna() & df.DMFT.notna()].copy()
out = {}
# ---------------------------------------------------------------- (1) patterns
pat = ana[[v for v, _ in MV]].isna()
key = pat.apply(lambda r: ', '.join(l for (v, l), x in zip(MV, r) if x) or 'None (complete)', axis=1)
vc = key.value_counts(); n = len(ana)
rows = [[k, f'{c:,}', f'{100 * c / n:.1f}'] for k, c in vc.head(6).items()]
other = vc.iloc[6:].sum(); rows.append([f'Other patterns ({len(vc) - 6})', f'{other:,}', f'{100 * other / n:.1f}'])
out['tPat'] = dict(header=['Covariates missing', 'Women, n', '%'], rows=rows)
out['n_patterns'] = int(len(vc))
# missingness by center
bc = ana.groupby('center').apply(lambda d: pd.Series({'tob': d.tobacco.isna().mean() * 100, 'dv': d.dentvisit.isna().mean() * 100, 'n': len(d)}))
out['by_center'] = bc.round(1).reset_index().to_dict('records')
# ---------------------------------------------------------------- (2) diagnostics: observed vs imputed
rows = []
for v, lab, kind in [('bmi', 'Pre-pregnancy BMI, mean (SD)', 'cont'), ('tobacco', 'Tobacco exposure, %', 'bin'), ('dentvisit', 'Dental visit in pregnancy, %', 'bin'),
                     ('ses_q5', 'SES quintile, mean', 'mean'), ('sugar25', 'Total sugar, 25 g/day, mean (SD)', 'cont')]:
    miss = df[v].isna(); obs = df.loc[~miss, v]
    imp = pd.concat([d.loc[miss.values, v] for d in imps])
    per = [d.loc[miss.values, v].mean() for d in imps]
    f = (lambda s: f'{s.mean():.2f} ({s.std():.2f})') if kind == 'cont' else ((lambda s: f'{100 * s.mean():.1f}') if kind == 'bin' else (lambda s: f'{s.mean():.2f}'))
    sc = 100 if kind == 'bin' else 1
    rows.append([lab, f'{int(miss.sum()):,}', f(obs), f(imp), f'{sc * min(per):.2f}–{sc * max(per):.2f}'])
out['tDiag'] = dict(header=['Variable', 'Imputed values, n', 'Observed', 'Imputed (20 sets)', 'Range of means across sets'], rows=rows)
# ---------------------------------------------------------------- FMI, relative efficiency, Monte Carlo error
def fitm(kind, f, d): return smf.negativebinomial(f, d).fit(disp=0, maxiter=300) if kind == 'nb' else smf.logit(f, d).fit(disp=0)
rows = []
for oc, kind, lab in [('DMFT', 'nb', 'DMFT (IRR)'), ('D', 'nb', 'Decayed (IRR)'), ('M', 'nb', 'Missing (IRR)'), ('F', 'nb', 'Filled (IRR)'), ('bleed', 'logit', 'Gum bleeding (OR)')]:
    es, ses = [], []
    for d in imps:
        r = fitm(kind, f'{oc} ~ water + {M2}', d.dropna(subset=[oc, 'water'])); es.append(r.params['water']); ses.append(r.bse['water'])
    es, ses = np.array(es), np.array(ses); m = len(es); U = (ses ** 2).mean(); B = es.var(ddof=1); T = U + (1 + 1 / m) * B
    rr = (1 + 1 / m) * B / U; nu = (m - 1) * (1 + 1 / rr) ** 2; fmi = (rr + 2 / (nu + 3)) / (rr + 1); re = 1 / (1 + fmi / m)
    mce = np.sqrt(B / m)
    rows.append([lab, f'{np.exp(es.mean()):.3f}', f'{np.exp(es.min()):.3f}–{np.exp(es.max()):.3f}', f'{100 * (1 + 1 / m) * B / T:.1f}', f'{fmi:.3f}', f'{re:.3f}', f'{mce:.4f}'])
out['tFMI'] = dict(header=['Outcome', 'Pooled estimate', 'Range across 20 sets', 'Between-imputation share of variance, %', 'FMI', 'Relative efficiency', 'Monte Carlo SE (log scale)'], rows=rows)
# ---------------------------------------------------------------- (3) extreme scenarios for tobacco and dental visit (not missing at random)
def one(d, oc, kind):
    r = fitm(kind, f'{oc} ~ water + {M2}', d.dropna(subset=[oc, 'water'])); b, s = r.params['water'], r.bse['water']
    return f'{np.exp(b):.3f} ({np.exp(b - 1.96 * s):.3f}–{np.exp(b + 1.96 * s):.3f})'
rows = []
for lab, t_fill, dv_fill in [('Missing tobacco = unexposed; missing dental visit = no', 0, 0), ('Missing tobacco = exposed; missing dental visit = no', 1, 0),
                             ('Missing tobacco = unexposed; missing dental visit = yes', 0, 1), ('Missing tobacco = exposed; missing dental visit = yes', 1, 1)]:
    res = []
    for oc, kind in [('DMFT', 'nb'), ('bleed', 'logit')]:
        es, ses = [], []
        for d0 in imps:
            d = d0.copy(); d.loc[df.tobacco.isna().values, 'tobacco'] = t_fill; d.loc[df.dentvisit.isna().values, 'dentvisit'] = dv_fill
            r = fitm(kind, f'{oc} ~ water + {M2}', d.dropna(subset=[oc, 'water'])); es.append(r.params['water']); ses.append(r.bse['water'])
        es, ses = np.array(es), np.array(ses); m = len(es); T = (ses ** 2).mean() + (1 + 1 / m) * es.var(ddof=1); q = es.mean()
        res.append(f'{np.exp(q):.3f} ({np.exp(q - 1.96 * np.sqrt(T)):.3f}–{np.exp(q + 1.96 * np.sqrt(T)):.3f})')
    rows.append([lab, *res])
# missing-indicator approach and exclusion of the recruitment center with most missing data
worst = int(bc.dv.idxmax())
for lab, fn in [('Missing-indicator method for tobacco and dental visit', 'ind'), (f'Excluding the center with most missing data (center {worst})', 'ex')]:
    res = []
    for oc, kind in [('DMFT', 'nb'), ('bleed', 'logit')]:
        es, ses = [], []
        for d0 in imps:
            d = d0.copy()
            if fn == 'ind':
                d['tob_m'] = df.tobacco.isna().astype(int).values; d['dv_m'] = df.dentvisit.isna().astype(int).values
                d['tobacco'] = df.tobacco.fillna(0).values; d['dentvisit'] = df.dentvisit.fillna(0).values; f = f'{oc} ~ water + {M2} + tob_m + dv_m'
            else:
                d = d[d.center != worst]; f = f'{oc} ~ water + {M2}'
            r = fitm(kind, f, d.dropna(subset=[oc, 'water'])); es.append(r.params['water']); ses.append(r.bse['water'])
        es, ses = np.array(es), np.array(ses); m = len(es); T = (ses ** 2).mean() + (1 + 1 / m) * es.var(ddof=1); q = es.mean()
        res.append(f'{np.exp(q):.3f} ({np.exp(q - 1.96 * np.sqrt(T)):.3f}–{np.exp(q + 1.96 * np.sqrt(T)):.3f})')
    rows.append([lab, *res])
out['tMNAR'] = dict(header=['Scenario', 'DMFT, IRR (95% CI)', 'Gum bleeding, OR (95% CI)'], rows=rows)
out['worst_center'] = worst
# ---------------------------------------------------------------- (4) attrition in the longitudinal analysis
L = pd.read_csv('out/long_trimesters.csv')
nb = L.dropna(subset=['bleed', 'water']).groupby('PID').size()
b1 = L[(L.tri == 1)].dropna(subset=['bleed', 'water'])[['PID']]
b1['waves'] = b1.PID.map(nb); b1['all3'] = (b1.waves == 3).astype(int)
b1 = b1.merge(df[['PID', 'water', 'age', 'ses_q5', 'center', 'DMFT', 'F', 'bleed', 'ga_enrol', 'dentvisit']], on='PID', how='left')
rows = []
def cmp(v, lab, kind):
    a, b = b1[b1.all3 == 1][v].dropna(), b1[b1.all3 == 0][v].dropna()
    if kind == 'cont':
        p = stats.mannwhitneyu(a, b).pvalue; return [lab, f'{a.mean():.2f} ({a.std():.2f})', f'{b.mean():.2f} ({b.std():.2f})', '<0.001' if p < 0.001 else f'{p:.3f}']
    p = stats.chi2_contingency(pd.crosstab(b1[v], b1.all3))[1]; return [lab, f'{100 * a.mean():.1f}', f'{100 * b.mean():.1f}', '<0.001' if p < 0.001 else f'{p:.3f}']
rows.append(['Women, n', f'{int(b1.all3.sum()):,}', f'{int((b1.all3 == 0).sum()):,}', ''])
for v, lab, k in [('water', 'Plain water, glasses/day', 'cont'), ('age', 'Age, years', 'cont'), ('ses_q5', 'SES quintile (1–5)', 'cont'), ('ga_enrol', 'Gestational age at enrolment, weeks', 'cont'),
                  ('DMFT', 'DMFT', 'cont'), ('F', 'Filled teeth', 'cont'), ('bleed', 'Gum bleeding at enrolment, %', 'bin'), ('dentvisit', 'Dental visit in pregnancy, %', 'bin')]:
    rows.append(cmp(v, lab, k))
p = stats.chi2_contingency(pd.crosstab(b1.center, b1.all3))[1]
rows.append(['Recruitment center (distribution differs)', '', '', '<0.001' if p < 0.001 else f'{p:.3f}'])
# does first-trimester water predict completing follow-up, adjusted?
r = smf.logit('all3 ~ water + age + C(ses_q5)', b1.dropna(subset=['ses_q5'])).fit(disp=0)
out['attr_or'] = f'{np.exp(r.params["water"]):.3f} ({np.exp(r.conf_int().loc["water", 0]):.3f}–{np.exp(r.conf_int().loc["water", 1]):.3f}); P = {r.pvalues["water"]:.3f}'
out['tAttr'] = dict(header=['First-trimester characteristic', 'All three trimesters', 'One or two trimesters', 'P'], rows=rows)
json.dump(out, open('out/missing_protocol.json', 'w'), indent=1, ensure_ascii=False)
for k in ['tPat', 'tDiag', 'tFMI', 'tMNAR', 'tAttr']:
    print(k); [print('  ', r) for r in out[k]['rows']]
print(out['by_center'], out['attr_or'], out['n_patterns'])
