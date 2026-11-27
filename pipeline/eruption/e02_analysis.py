"""Can tooth eruption and tooth counts strengthen the child dental-treatment paper?
 A. Data quality and description (eruption timing, counts by age, impossible counts).
 B. Validation of the outcome: does tooth loss after a complete primary dentition (fewer teeth at 4 y than at 2-3 y)
    agree with the mother's separate report of extraction at 5 y?
 C. Reporting bias: are impossible counts (> 20 primary teeth) a marker of reporting accuracy, do they differ by
    education, and does the education gap in treatment hold among accurate reporters?
 D. Time at risk: does earlier or faster eruption (longer exposure of teeth) predict treatment, visits or
    treatment once seen? Under a disease-driven outcome it should; under an access-driven outcome it need not.
Modified Poisson regression (robust SE), available cases; adjustment as in the paper.
Usage: python e02_analysis.py <project folder>
"""
import sys, os, json, warnings
import numpy as np, pandas as pd
import statsmodels.api as sm, statsmodels.formula.api as smf
from scipy import stats
warnings.filterwarnings('ignore'); sys.stdout.reconfigure(encoding='utf-8')
PROJ = sys.argv[1]; R_ = os.path.join(PROJ, 'results'); os.makedirs(R_, exist_ok=True)
LOG = open(os.path.join(R_, 'log_eruption.txt'), 'w', encoding='utf-8')
def say(*a):
    s = ' '.join(str(x) for x in a); print(s); LOG.write(s + '\n'); LOG.flush()
A = pd.read_csv(os.path.join(PROJ, 'data', 'eruption_analytic.csv'))
S = A[A.twin.fillna(0) == 0].copy()
S['educ_c'] = S.educ3; S['ses'] = S.ses_q5; S['grav_c'] = S.gravidity.clip(1, 4)
S['preterm'] = (S.ga_birth < 37).astype(float).where(S.ga_birth.notna())
OUT = {}
def rr(f, d, term, label, store=True):
    d = d.dropna(subset=[c for c in d.columns if c in f.replace('C(', ' ').replace(')', ' ').replace('*', ' ').split()])
    try:
        m = smf.glm(f, d, family=sm.families.Poisson()).fit(cov_type='HC0')
    except Exception as e:
        say(f'   {label}: failed {e}'); return None
    ci = m.conf_int().loc[term]
    r = [float(np.exp(m.params[term])), float(np.exp(ci[0])), float(np.exp(ci[1])), float(m.pvalues[term]), int(m.nobs), int(d[f.split('~')[0].strip()].sum())]
    say(f'   {label:62s} RR {r[0]:.2f} ({r[1]:.2f}-{r[2]:.2f}) p={r[3]:.3f}  n={r[4]} events={r[5]}')
    if store: OUT[label] = r
    return r
ADJ = 'age + C(ses) + C(educ_c) + C(grav_c) + sex'

# ===================================================================== A. description and quality
say('A. DESCRIPTION'); desc = {}
for w in (12, 24, 36, 48):
    v = S[f'teeth{w}']; desc[w] = dict(n=int(v.notna().sum()), median=float(v.median()), full20=float((v == 20).mean() * 100) if w >= 24 else None,
                                       over20=int((v > 20).sum()), under20=int((v < 20).sum()))
    say(f'   {w} m: n={desc[w]["n"]}, median {v.median():.0f}, IQR {v.quantile(.25):.0f}-{v.quantile(.75):.0f}, >20: {desc[w]["over20"]}, <20: {desc[w]["under20"]}')
ft = S.first_tooth_m
say(f'   first tooth: n={ft.notna().sum()}, mean {ft.mean():.1f} m (SD {ft.std():.1f}), median {ft.median():.0f}; no tooth at 12 m: {int((S.teething12 == 0).sum())}')
OUT['desc'] = desc
# internal consistency of the 12-month form: count vs reported eruption
c12 = S[S.teeth12.notna() & S.first_tooth_m.notna()]
say(f'   12-month consistency: Spearman(first tooth age, teeth at 12 m) = {stats.spearmanr(c12.first_tooth_m, c12.teeth12).correlation:.2f} (n={len(c12)})')
OUT['rho_first_vs_count12'] = float(stats.spearmanr(c12.first_tooth_m, c12.teeth12).correlation)
# determinants of eruption timing (biological plausibility check)
say('   determinants of age at first tooth (months, linear regression, available cases):')
m = smf.ols('first_tooth_m ~ sex + preterm + I(bw/500) + ses + C(educ_c)', S).fit(cov_type='HC0')
for t in ['sex', 'preterm', 'I(bw / 500)', 'ses', 'C(educ_c)[T.2.0]']:
    say(f'      {t:22s} {m.params[t]:+.2f} months ({m.conf_int().loc[t, 0]:+.2f} to {m.conf_int().loc[t, 1]:+.2f}) p={m.pvalues[t]:.3f}')
OUT['eruption_determinants'] = {t: [float(m.params[t]), *map(float, m.conf_int().loc[t]), float(m.pvalues[t])] for t in ['sex', 'preterm', 'I(bw / 500)', 'ses', 'C(educ_c)[T.2.0]']}

# ===================================================================== B. validation of extraction reports
say('\nB. TOOTH LOSS AFTER A COMPLETE PRIMARY DENTITION vs REPORTED EXTRACTION')
full_before = (S.teeth24 == 20) | (S.teeth36 == 20)
S['loss48'] = np.where(S.teeth48.notna() & full_before & (S.teeth48 <= 20), (S.teeth48 < 20).astype(float), np.nan)
S['n_lost48'] = np.where(S.loss48.notna(), 20 - S.teeth48, np.nan)
V = S[(S.valid5 == 1) & S.loss48.notna()]
tab = pd.crosstab(V.loss48, V.tx_ext, margins=True); say(tab.to_string())
a = int(((V.loss48 == 1) & (V.tx_ext == 1)).sum()); b_ = int(((V.loss48 == 1) & (V.tx_ext == 0)).sum())
c = int(((V.loss48 == 0) & (V.tx_ext == 1)).sum()); d = int(((V.loss48 == 0) & (V.tx_ext == 0)).sum())
OR, p = stats.fisher_exact([[a, b_], [c, d]])
say(f'   children with both: {len(V)}; tooth loss {a + b_}; extraction reported {a + c}; both {a}')
say(f'   P(extraction reported | tooth loss) = {a}/{a + b_} = {100 * a / max(a + b_, 1):.0f}%;  P(extraction | no loss) = {c}/{c + d} = {100 * c / max(c + d, 1):.1f}%;  Fisher OR {OR:.1f}, p={p:.2g}')
for k in ['ctx5', 'pulp5', 'visit5', 'visit4']:
    x = V.groupby('loss48')[k].mean().mul(100).round(1).to_dict(); say(f'   {k} by tooth loss (0/1): {x}')
OUT['validation'] = dict(n=len(V), loss=a + b_, ext=a + c, both=a, fisher_or=float(OR), p=float(p),
                         ext_given_loss=a / max(a + b_, 1), ext_given_noloss=c / max(c + d, 1),
                         by_loss={k: V.groupby('loss48')[k].mean().to_dict() for k in ['ctx5', 'pulp5', 'visit5', 'visit4']})
# mean count at 4 y by reported treatment (plausible counts only)
P48 = S[(S.valid5 == 1) & (S.teeth48 <= 20)]
for k in ['tx_ext', 'tx_endo', 'tx_fill']:
    g = P48.groupby(k).teeth48.agg(['mean', 'count']); say(f'   teeth at 4 y by {k}: ' + '; '.join(f'{int(i)}: {r["mean"]:.2f} (n={int(r["count"])})' for i, r in g.iterrows()))
# loss by education / SES (disease-and-access marker)
say('   tooth loss at 4 y by maternal education / SES (all singletons with the measure):')
L = S[S.loss48.notna()]
say('   ' + str(L.groupby('educ_c').loss48.agg(['mean', 'count']).round(3).to_dict()))
rr('loss48 ~ C(educ_c) + age', L, 'C(educ_c)[T.2.0]', 'Tooth loss at 4 y: university vs below diploma')
rr('loss48 ~ ses + age', L, 'ses', 'Tooth loss at 4 y: SES per quintile')

# ===================================================================== C. reporting accuracy
say('\nC. REPORTING ACCURACY (impossible tooth counts)')
imp = pd.DataFrame({'over24': S.teeth24 > 20, 'over36': S.teeth36 > 20, 'over48': S.teeth48 > 20,
                    'zero_late': (S.teeth24 == 0) | (S.teeth36 == 0) | (S.teeth48 == 0),
                    'no_teeth_but_count': (S.teething12 == 0) & (S.teeth12 > 0)})
anyc = S[['teeth24', 'teeth36', 'teeth48']].notna().any(axis=1)
S['implausible'] = imp.any(axis=1).astype(float).where(anyc)
say(f'   mothers with >=1 count at 2-4 y: {int(anyc.sum())}; any impossible count: {int(S.implausible.sum())} ({100 * S.implausible.mean():.1f}%)')
say('   by education: ' + str(S.groupby('educ_c').implausible.agg(['mean', 'count']).round(3).to_dict()))
rr('implausible ~ C(educ_c) + age', S, 'C(educ_c)[T.2.0]', 'Impossible count: university vs below diploma')
rr('implausible ~ ses + age', S, 'ses', 'Impossible count: SES per quintile')
D = S[S.valid5 == 1].copy()
say(f'   in the 870: with a count {int(D.implausible.notna().sum())}, impossible {int(D.implausible.sum())}')
rr('ctx5 ~ implausible + age + C(ses) + C(educ_c)', D, 'implausible', 'Treatment: impossible count reporter (adj. age, SES, education)')
say('   education gap in treatment:')
rr('ctx5 ~ C(educ_c) + age', D, 'C(educ_c)[T.2.0]', 'All 870 (available cases)')
rr('ctx5 ~ C(educ_c) + age', D[D.implausible.notna()], 'C(educ_c)[T.2.0]', 'Children with a tooth count at 2-4 y')
rr('ctx5 ~ C(educ_c) + age', D[D.implausible == 0], 'C(educ_c)[T.2.0]', 'Accurate reporters only (no impossible count)')
rr('ctx5 ~ C(educ_c) + age + implausible', D, 'C(educ_c)[T.2.0]', 'Adjusted for reporting accuracy')
rr('ctx5 ~ ses + age', D[D.implausible == 0], 'ses', 'SES per quintile, accurate reporters only')
rr('visit5 ~ C(educ_c) + age', D[D.implausible == 0], 'C(educ_c)[T.2.0]', 'Visit by 5 y, accurate reporters only')

# ===================================================================== D. time at risk
say('\nD. ERUPTION TIMING AND TOOTH COUNT (time at risk) -> TREATMENT, VISIT, TREATMENT ONCE SEEN')
D['early6'] = (D.first_tooth_m <= 6).astype(float).where(D.first_tooth_m.notna())
D['late10'] = (D.first_tooth_m >= 10).astype(float).where(D.first_tooth_m.notna())
D['t12_4'] = D.teeth12.where(D.teeth12 <= 20) / 4
D['full24'] = (D.teeth24 == 20).astype(float).where(D.teeth24.between(0, 20))
D['teeth24_4'] = D.teeth24.where(D.teeth24 <= 20) / 4
expo = [('first_tooth_m', 'Age at first tooth, per month later'), ('early6', 'First tooth by 6 months'), ('late10', 'First tooth at 10 months or later'),
        ('t12_4', 'Teeth at 12 months, per 4 more'), ('teeth24_4', 'Teeth at 24 months, per 4 more'), ('full24', 'All 20 teeth by 24 months')]
rows = []
for v, lab in expo:
    for y, sub, ylab in [('ctx5', None, 'Treatment by 5 y'), ('pulp5', None, 'Pulp therapy/extraction'), ('visit5', None, 'Visit by 5 y'),
                         ('ctx5', 'visit', 'Treatment once seen')]:
        d_ = D if sub is None else D[D.visit5 == 1]
        r = rr(f'{y} ~ {v} + {ADJ}', d_, v, f'{lab} -> {ylab}')
        if r: rows.append(dict(exposure=lab, outcome=ylab, RR=r[0], lo=r[1], hi=r[2], p=r[3], n=r[4], events=r[5]))
T = pd.DataFrame(rows); T.to_csv(os.path.join(R_, 'eruption_models.csv'), index=False)
# does the education gap change after adjusting for eruption timing? (it should not if eruption is not a confounder)
rr('ctx5 ~ C(educ_c) + age + first_tooth_m + sex', D, 'C(educ_c)[T.2.0]', 'Education gap adjusted for age at first tooth and sex')
json.dump(OUT, open(os.path.join(R_, 'eruption_results.json'), 'w'), indent=1, default=float)
S[['PID', 'loss48', 'implausible']].to_csv(os.path.join(PROJ, 'data', 'eruption_flags.csv'), index=False)
say('done')
