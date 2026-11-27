"""Analytic data set for the maternal oral-health behavior paper (de-identified; PID = cohort code only)."""
import pandas as pd, numpy as np
A = pd.read_csv('./obj1nc/out/analytic_obj1.csv', dtype={'PID': str})
Dt = pd.read_csv('./objdiet/out/analytic_diet.csv', dtype={'PID': str})[['PID', 'sugar_occ', 'sweets_occ', 'free_sugar_g', 'energy', 'diet_ok', 'DASH', 'FV', 'DAIRY']]
R = pd.read_csv('./obj1nc/data/raw_obj1.csv', dtype={'PID': str})
N = lambda c: pd.to_numeric(R[c], errors='coerce')
r = pd.DataFrame({'PID': R.PID})
r['brush_raw'] = N('OH_DailyTeethBrushingQTY'); r['floss_raw'] = N('OH_DailyUsedDentalFlossQty'); r['bleed_raw'] = N('OH_GumsBleedingWhenBrushing')
pass
r['hookah'] = np.where(N('T1_UsedOtherTobaccoType3MonthsBeforePregnancy').isin([1, 2, 3, 4]), 1.0, np.where(N('T1_UsedOtherTobaccoType3MonthsBeforePregnancy') == 6, 0.0, np.nan))
r['eversmoke'] = N('S1_DailySmoking').map({1: 1.0, 2: 0.0})
m = N('FH_UsedNumberOfDailyMeals'); r['snacks'] = m.map({5: 0, 1: 0, 2: 1, 3: 2, 4: 3})          # between-meal snacks/day: 0, 1, 2-3, >3
for t in (1, 2, 3):
    v = N(f'H{t}_RespectToDentistInCurrentPregnancy'); r[f'visit_t{t}'] = np.where(v == 1, 1.0, np.where(v.isin([0, 2]), 0.0, np.nan))
    b = N(f'H{t}_BleedingGumsWhenBrushingInCurrentPregnancy'); r[f'bleed_t{t}'] = np.where(b.isin([2, 3, 4]), 1.0, np.where(b == 1, 0.0, np.nan))
    tx = N(f'H{t}_TypeOfDentalTreatments'); r[f'tx_t{t}'] = tx.where(tx.isin([1, 2, 3]))
r['visit_preg'] = r[['visit_t1', 'visit_t2', 'visit_t3']].max(axis=1)
r['visit_n_forms'] = r[['visit_t1', 'visit_t2', 'visit_t3']].notna().sum(axis=1)
r['tx_fill_preg'] = r[['tx_t1', 'tx_t2', 'tx_t3']].isin([1, 3]).any(axis=1).astype(float).where(r.visit_preg.notna())
r['tx_ext_preg'] = (r[['tx_t1', 'tx_t2', 'tx_t3']] == 2).any(axis=1).astype(float).where(r.visit_preg.notna())
r['emp'] = np.nan
d = A.merge(Dt, on='PID', how='left').merge(r, on='PID', how='left')
d = d[d.dmft_implausible != 1].copy()
# behaviours (indicators)
d['brush3'] = d.brush_raw.map({1: 0, 6: 0, 2: 0, 3: 1, 4: 2, 5: 2})      # 0 <1/day, 1 once, 2 >=2/day
d['floss3'] = d.floss_raw.map({1: 0, 2: 1, 3: 2, 4: 2, 5: 2})             # 0 never, 1 <daily, 2 daily
d['sugar3'] = pd.qcut(d.sugar_occ.where(d.diet_ok == 1), 3, labels=False)  # tertiles of sugar-intake occasions/day
d['snack3'] = d.snacks.clip(upper=2)                                      # 0, 1, >=2 snacks/day
d['tea3'] = pd.cut(d.tea_gl, [-0.1, 0.99, 2.0, 100], labels=False)         # <1, 1-2, >2 glasses/day
d['ssb_any'] = (d.ssb_gl > 0).astype(float).where(d.ssb_gl.notna())
d['ssb3'] = pd.qcut(d.ssb_gl, 3, labels=False, duplicates='drop')
# outcomes
d['untreated'] = (d.D >= 1).astype(float).where(d.D.notna()); d['highneed'] = (d.D >= 4).astype(float).where(d.D.notna())
d['careidx'] = (d.F / (d.D + d.F)).where((d.D + d.F) > 0)
d['center_c'] = d.center.astype('category').cat.codes
emp = pd.read_pickle('./child/parts/Mother1st_Exposure_JobStatus.pkl')[['PID', 'JobStatus']].drop_duplicates('PID'); emp['PID'] = emp.PID.astype(str)
js = pd.to_numeric(emp.JobStatus, errors='coerce'); emp['employed'] = np.where(js.between(1, 4), 1.0, np.where(js.isin([5, 6]), 0.0, np.nan))
d = d.drop(columns='emp').merge(emp[['PID', 'employed']], on='PID', how='left')
d.to_csv('out/jebdp_analytic.csv', index=False)
print(d.shape, 'DMFT n', d.DMFT.notna().sum())
for c in ['brush3', 'floss3', 'sugar3', 'snack3', 'tea3', 'ssb3', 'hookah', 'eversmoke', 'dentures', 'untreated', 'highneed', 'visit_preg', 'visit_t1', 'visit_t2', 'visit_t3', 'tx_fill_preg', 'tx_ext_preg', 'bleed', 'bleed_t1', 'bleed_t2', 'bleed_t3', 'employed', 'educ3', 'ses_q5', 'center']:
    print(c, d[c].value_counts(dropna=False).sort_index().to_dict())
