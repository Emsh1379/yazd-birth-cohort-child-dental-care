"""Outcome-wide analysis, step 1: data set of all singleton live-born children with at least one oral-health outcome,
and multiple imputation of maternal factors and covariates (outcomes are used as predictors but analysed only where observed).
Input : data/eruption_analytic.csv (built from the raw exports by code/01_build.py, verify/v01_build.py, eruption/e01_build.py)
Output: data/ow_analytic.csv, data/ow_imputed.pkl (participant level, de-identified; keep local)
Usage : python o01_build_impute.py <project folder>
"""
import sys, os, warnings
import numpy as np, pandas as pd
from statsmodels.imputation.mice import MICEData
warnings.filterwarnings('ignore'); sys.stdout.reconfigure(encoding='utf-8')
PROJ = sys.argv[1]
A = pd.read_csv(os.path.join(PROJ, 'data', 'eruption_analytic.csv'))
S = A[A.twin.fillna(0) == 0].copy()        # singletons (10 of the paper's 870 lack a birth record, so 'born' is not required)

# ------------------------------------------------------------- outcomes
S['y_treat'] = S.ctx5; S['y_pulp'] = S.pulp5
S['y_floss5'] = S.floss5
S['y_first_tooth'] = S.first_tooth_m                                              # months, children with an erupted tooth
S['y_delayed'] = np.where(S.teething12 == 0, 1.0, np.where(S.first_tooth_m.notna(), (S.first_tooth_m >= 10).astype(float), np.nan))
S['y_teeth12'] = S.teeth12.where(S.teeth12 <= 20)
S['y_full24'] = (S.teeth24 == 20).astype(float).where(S.teeth24.between(0, 20))
for a in (3, 4, 5): S[f'y_visit{a}'] = S[f'visit{a}']
for a in (2, 3, 4, 5): S[f'y_brush{a}'] = S[f'brush{a}']
OUTC = ['y_treat', 'y_pulp', 'y_floss5', 'y_first_tooth', 'y_delayed', 'y_teeth12', 'y_full24'] + [f'y_visit{a}' for a in (3, 4, 5)] + [f'y_brush{a}' for a in (2, 3, 4, 5)]
S = S[S[OUTC].notna().any(axis=1)].copy()

# ------------------------------------------------------------- maternal factors and covariates
S['m_brush2'] = (S.m_brush == 2).astype(float).where(S.m_brush.notna())
S['m_floss_any'] = (S.m_floss >= 1).astype(float).where(S.m_floss.notna())
EXP = ['ses_q5', 'educ3', 'employed', 'age', 'gravidity', 'bmi', 'diabetes', 'tobacco_all', 'D', 'M', 'F', 'm_bleed', 'm_brush2', 'm_floss_any',
       'dentvisit', 'water', 'ssb_gl', 'tea_gl', 'sugar25', 'm_vitd', 'vd_preg_any', 'm_iron', 'm_folic', 'm_calcium']
COV = ['sex', 'center']
keep = ['PID'] + EXP + COV + OUTC
X = S[keep].reset_index(drop=True)
X.to_csv(os.path.join(PROJ, 'data', 'ow_analytic.csv'), index=False)
print('children', len(X)); print(X[OUTC].notna().sum().to_string())
print('missing share, maternal factors:'); print(X[EXP + COV].isna().mean().round(3).sort_values(ascending=False).head(12).to_string())

# ------------------------------------------------------------- imputation
M = X.drop(columns='PID').astype(float)
M = M.rename(columns=lambda c: c)              # statsmodels needs formula-safe names (all are)
np.random.seed(2026)
imp = MICEData(M, k_pmm=5)
imp.update_all(10)
sets = []
for i in range(20):
    imp.update_all(5)
    d = imp.data.copy()
    for c in OUTC: d[c] = M[c].values                                   # outcomes: observed values only
    for c in ['ses_q5', 'educ3', 'employed', 'diabetes', 'tobacco_all', 'm_bleed', 'm_brush2', 'm_floss_any', 'dentvisit', 'm_vitd', 'vd_preg_any',
              'm_iron', 'm_folic', 'm_calcium', 'sex', 'center']:
        d[c] = d[c].round()
    d['PID'] = X.PID.values
    sets.append(d)
    print('set', i + 1, flush=True)
pd.to_pickle(sets, os.path.join(PROJ, 'data', 'ow_imputed.pkl'))
print('done')
