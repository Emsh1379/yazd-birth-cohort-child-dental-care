"""Outcome-wide analysis, step 2: every maternal factor x every child oral-health outcome.
Outcomes (child, observed values only):
  Dental care   : treatment by 5 y, pulp therapy/extraction by 5 y, dental visit for a dental problem at 3, 4, 5 y (GEE)
  Oral hygiene  : tooth-brushing at 2, 3, 4, 5 y (GEE), flossing at 5 y
  Development   : age at first tooth (months), delayed eruption (first tooth >= 10 months or none by 12 months),
                  number of teeth at 12 months, all 20 primary teeth by 24 months
Binary -> modified Poisson / log-link GEE (risk ratio); count -> Poisson (mean ratio); months -> linear (difference).
Adjustment sets follow the paper's DAG; development outcomes also adjust for child sex. 20 imputed data sets, Rubin's rules.
Benjamini-Hochberg FDR across the whole exposure x outcome grid (maternal factors only).
Positive controls for development (not in the FDR family): child sex, preterm birth, birth weight.
Usage: python o02_models.py <project folder>
"""
import sys, os, json, warnings, time
import numpy as np, pandas as pd
import statsmodels.api as sm, statsmodels.formula.api as smf
from statsmodels.stats.multitest import multipletests
from scipy import stats
warnings.filterwarnings('ignore'); sys.stdout.reconfigure(encoding='utf-8')
PROJ = sys.argv[1]; R_ = os.path.join(PROJ, 'results')
LOG = open(os.path.join(R_, 'log_outcomewide.txt'), 'w', encoding='utf-8')
def say(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); LOG.write(s + '\n'); LOG.flush()
sets = pd.read_pickle(os.path.join(PROJ, 'data', 'ow_imputed.pkl'))
E0 = pd.read_csv(os.path.join(PROJ, 'data', 'eruption_analytic.csv'))[['PID', 'ga_birth', 'bw']]

def derive(d):
    d = d.merge(E0, on='PID', how='left')
    d['ses_c'] = d.ses_q5.clip(1, 5).astype(int); d['educ_c'] = d.educ3.clip(0, 2).astype(int); d['grav_c'] = d.gravidity.clip(1, 4).round().astype(int)
    d['univ'] = (d.educ_c == 2).astype(float); d['age5'] = d.age / 5; d['multip'] = (d.gravidity >= 2).astype(float); d['bmi5'] = d.bmi / 5
    d['DMFT'] = d.D + d.M + d.F; d['dmft5'] = d.DMFT / 5; d['D2'] = d.D / 2; d['F2'] = d.F / 2
    d['care25'] = (4 * d.F / (d.D + d.F)).where((d.D + d.F) > 0)
    d['preterm'] = (d.ga_birth < 37).astype(float).where(d.ga_birth.notna()); d['bw500'] = d.bw / 500
    return d
sets = [derive(d) for d in sets]

G = 'age + C(ses_c) + C(educ_c) + C(grav_c)'
EXPOS = [  # key, label, domain, formula term, tested term, adjustment
 ('ses', 'SES, per quintile higher', 'Socioeconomic position', 'ses_q5', 'ses_q5', 'age'),
 ('univ', 'University vs below-diploma education', 'Socioeconomic position', 'C(educ_c)', 'C(educ_c)[T.2]', 'age'),
 ('employed', 'Employed outside the home', 'Socioeconomic position', 'employed', 'employed', G),
 ('age5', 'Maternal age, per 5 years', 'Maternal characteristics', 'age5', 'age5', 'C(ses_c) + C(educ_c)'),
 ('multip', 'Multiparity', 'Maternal characteristics', 'multip', 'multip', 'age'),
 ('bmi5', 'Body mass index, per 5 kg/m²', 'Maternal characteristics', 'bmi5', 'bmi5', G),
 ('diabetes', 'Pre-existing diabetes', 'Maternal characteristics', 'diabetes', 'diabetes', G),
 ('tobacco', 'Tobacco exposure in pregnancy', 'Maternal characteristics', 'tobacco_all', 'tobacco_all', G),
 ('dmft5', 'DMFT, per 5 teeth', 'Maternal oral health', 'dmft5', 'dmft5', G),
 ('D2', 'Decayed teeth, per 2', 'Maternal oral health', 'D2', 'D2', G),
 ('F2', 'Filled teeth, per 2', 'Maternal oral health', 'F2', 'F2', G),
 ('care25', 'Restorative care index, per 25 points', 'Maternal oral health', 'care25', 'care25', G),
 ('bleed', 'Gum bleeding', 'Maternal oral health', 'm_bleed', 'm_bleed', G),
 ('mbrush', 'Brushing twice a day or more', 'Maternal oral health', 'm_brush2', 'm_brush2', G),
 ('mfloss', 'Flossing', 'Maternal oral health', 'm_floss_any', 'm_floss_any', G),
 ('dentvisit', 'Dental visit in pregnancy', 'Maternal oral health', 'dentvisit', 'dentvisit', G),
 ('water', 'Plain water, per glass/day', 'Diet in pregnancy', 'water', 'water', G + ' + bmi'),
 ('ssb', 'Sugar-sweetened beverages, per glass/day', 'Diet in pregnancy', 'ssb_gl', 'ssb_gl', G + ' + bmi'),
 ('tea', 'Tea, per glass/day', 'Diet in pregnancy', 'tea_gl', 'tea_gl', G + ' + bmi'),
 ('sugar', 'Total sugar, per 25 g/day', 'Diet in pregnancy', 'sugar25', 'sugar25', G + ' + bmi'),
 ('vitd1', 'Vitamin D, first trimester', 'Supplements in pregnancy', 'm_vitd', 'm_vitd', G + ' + bmi + dentvisit'),
 ('vitdp', 'Vitamin D, any time in pregnancy', 'Supplements in pregnancy', 'vd_preg_any', 'vd_preg_any', G + ' + bmi + dentvisit'),
 ('iron', 'Iron, first trimester', 'Supplements in pregnancy', 'm_iron', 'm_iron', G + ' + bmi + dentvisit'),
 ('folic', 'Folic acid, first trimester', 'Supplements in pregnancy', 'm_folic', 'm_folic', G + ' + bmi + dentvisit'),
 ('calcium', 'Calcium, first trimester', 'Supplements in pregnancy', 'm_calcium', 'm_calcium', G + ' + bmi + dentvisit'),
]
POSCTRL = [('boy', 'Boy vs girl (child)', 'Positive controls (child)', 'sex', 'sex', ''),
           ('preterm', 'Preterm birth (child)', 'Positive controls (child)', 'preterm', 'preterm', ''),
           ('bw500', 'Birth weight, per 500 g (child)', 'Positive controls (child)', 'bw500', 'bw500', '')]
OUTCOMES = [  # key, label, group, kind, variable(s), extra adjustment
 ('treat', 'Treatment by 5 years', 'Dental care', 'rr', 'y_treat', ''),
 ('pulp', 'Pulp therapy or extraction by 5 years', 'Dental care', 'rr', 'y_pulp', ''),
 ('visit', 'Dental visit for a problem, 3-5 years', 'Dental care', 'gee', ['y_visit3', 'y_visit4', 'y_visit5'], ''),
 ('brush', 'Tooth-brushing, 2-5 years', 'Oral hygiene', 'gee', ['y_brush2', 'y_brush3', 'y_brush4', 'y_brush5'], ''),
 ('floss', 'Flossing at 5 years', 'Oral hygiene', 'rr', 'y_floss5', ''),
 ('first', 'Age at first tooth, months', 'Dental development', 'lin', 'y_first_tooth', ' + sex'),
 ('delayed', 'Delayed eruption (first tooth >= 10 months)', 'Dental development', 'rr', 'y_delayed', ' + sex'),
 ('teeth12', 'Number of teeth at 12 months', 'Dental development', 'mr', 'y_teeth12', ' + sex'),
 ('full24', 'All 20 primary teeth by 24 months', 'Dental development', 'rr', 'y_full24', ' + sex'),
]
def long(d, cols):
    rows = []
    for c in cols:
        x = d.copy(); x['y'] = d[c]; x['wave'] = int(c[-1]); rows.append(x[x.y.notna()])
    L = pd.concat(rows).sort_values(['PID', 'wave']); L['pid'] = pd.factorize(L.PID)[0]; return L
def fit(kind, f, d):
    if kind == 'lin': return smf.ols(f, d).fit(cov_type='HC0')
    if kind == 'gee': return smf.gee(f, 'pid', d, family=sm.families.Poisson(), cov_struct=sm.cov_struct.Exchangeable()).fit()
    return smf.glm(f, d, family=sm.families.Poisson()).fit(cov_type='HC0')
def pool(q, u, ratio):
    q, u = np.array(q), np.array(u); m = len(q); qb, W, B = q.mean(), u.mean(), q.var(ddof=1)
    T = W + (1 + 1 / m) * B; se = np.sqrt(T); r = (1 + 1 / m) * B / W if W > 0 else 0
    dfm = (m - 1) * (1 + 1 / r) ** 2 if r > 0 else 1e6; t = stats.t.ppf(.975, dfm)
    est, lo, hi = qb, qb - t * se, qb + t * se
    if ratio: est, lo, hi = np.exp(est), np.exp(lo), np.exp(hi)
    return est, lo, hi, 2 * stats.t.sf(abs(qb / se), dfm), qb / se
rows = []; t0 = time.time()
for ok, olab, grp, kind, var, extra in OUTCOMES:
    for ek, elab, dom, part, term, adj in EXPOS + POSCTRL:
        if ek in ('boy', 'preterm', 'bw500') and grp != 'Dental development' and ok not in ('treat', 'visit', 'brush'): continue
        adj_ = adj
        if ek in ('boy', 'preterm', 'bw500'): adj_ = 'age + C(ses_c) + C(educ_c)' + (' + sex' if ek != 'boy' else '')
        rhs = part + (' + ' + adj_ if adj_ else '') + (extra if ek != 'boy' else '')
        q, u, n = [], [], []
        for d in sets:
            if kind == 'gee':
                L = long(d, var).dropna(subset=[c for c in ['care25', 'preterm', 'bw500'] if c in rhs])
                r = fit('gee', f'y ~ C(wave) + {rhs}', L); n.append(L.pid.nunique())
            else:
                dd = d[d[var].notna()].dropna(subset=[c for c in ['care25', 'preterm', 'bw500'] if c in rhs])
                r = fit(kind, f'{var} ~ {rhs}', dd); n.append(len(dd))
            q.append(r.params[term]); u.append(r.bse[term] ** 2)
        est, lo, hi, p, z = pool(q, u, kind != 'lin')
        rows.append(dict(outcome=ok, outcome_label=olab, group=grp, measure={'rr': 'RR', 'gee': 'RR', 'mr': 'MR', 'lin': 'Difference (months)'}[kind],
                         exposure=ek, exposure_label=elab, domain=dom, est=est, lo=lo, hi=hi, p=p, z=z, n=int(np.mean(n)),
                         family='positive control' if ek in ('boy', 'preterm', 'bw500') else 'maternal'))
    say(f'{olab}: done ({time.time() - t0:.0f} s)')
R = pd.DataFrame(rows)
fam = R.family == 'maternal'
R['q_grid'] = np.nan; R.loc[fam, 'q_grid'] = multipletests(R.loc[fam, 'p'], method='fdr_bh')[1]
R['q_outcome'] = np.nan
for o in R.outcome.unique():
    m = fam & (R.outcome == o); R.loc[m, 'q_outcome'] = multipletests(R.loc[m, 'p'], method='fdr_bh')[1]
R.to_csv(os.path.join(R_, 'outcomewide_results.csv'), index=False)
pd.set_option('display.width', 250); pd.set_option('display.max_rows', 400)
show = R.assign(e=R.apply(lambda r: f'{r.est:.2f} ({r.lo:.2f}-{r.hi:.2f})', axis=1))
say(show[(show.q_grid < 0.10) | (show.family != 'maternal') & (show.p < 0.05)][['outcome', 'exposure', 'e', 'p', 'q_grid', 'q_outcome', 'n']].to_string(index=False))
say('\nnominal p<0.05 by outcome group x domain:')
say(R[fam & (R.p < 0.05)].groupby(['group', 'domain']).size().unstack(fill_value=0).to_string())
# descriptive per outcome (first imputed set; outcomes are observed values)
d0 = sets[0]; desc = {}
for ok, olab, grp, kind, var, extra in OUTCOMES:
    if kind == 'gee': desc[ok] = {c: [int(d0[c].notna().sum()), float(d0[c].mean())] for c in var}
    else: desc[ok] = [int(d0[var].notna().sum()), float(d0[var].mean()), float(d0[var].std())]
json.dump(desc, open(os.path.join(R_, 'outcomewide_desc.json'), 'w'), indent=1)
say('done')
