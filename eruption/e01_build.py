"""Tooth eruption and tooth counts at 12, 24, 36 and 48 months, with the child's age at each visit.
Adds them to data/verify_analytic.csv -> data/eruption_analytic.csv (participant level, de-identified; keep local).
Usage: python e01_build.py <exports folder> <project folder>
"""
import sys, os, re
import numpy as np, pandas as pd, jdatetime
sys.stdout.reconfigure(encoding='utf-8')
EXP, PROJ = sys.argv[1], sys.argv[2]
src = open(os.path.join(PROJ, 'code', '01_build.py'), encoding='utf-8').read().split("M = 'اطلاعات مادر قبل از بارداری/'")[0]
ns = {}; sys.argv = [sys.argv[0], EXP, PROJ]; exec(compile(src, '01_build_helpers', 'exec'), ns)
read, num = ns['read'], ns['num']
C = 'نوزادان/اطلاعات نوزاد/'

def jd(s):
    try:
        y, m, d = [int(float(x)) for x in re.split(r'[-/]', str(s).strip())[:3]]
        return pd.Timestamp(jdatetime.date(y, m, d).togregorian())
    except Exception:
        return pd.NaT
rc = read('نوزادان/پایه نوزاد/Newborn_BaseInfo_Reception.xls', ['AccouchementDate'])
dob = pd.Series([jd(x) for x in rc.AccouchementDate], index=rc.PID.values)

A = pd.read_csv(os.path.join(PROJ, 'data', 'verify_analytic.csv'))
out = pd.DataFrame({'PID': A.PID})
for wave, rel, col in [(12, C + 'Newborn_Growth_12Months.xls', 'NewBorn_Teeth_Count'), (24, C + 'Newborn_Growth_24Months.xls', 'Qry24_Q16'),
                       (36, C + 'Newborn_Growth_36Months.xls', 'Qry36_Q16'), (48, C + 'Newborn_Growth_48Months_2.xls', 'Qry48_Q49')]:
    f = read(rel)
    reg = pd.to_datetime(f.RegisterDate, errors='coerce', format='mixed')
    age_m = (reg.values - dob.reindex(f.PID.values).values) / np.timedelta64(1, 'D') / 30.4375
    t = pd.DataFrame({'PID': f.PID.values, f'teeth{wave}': num(f[col]).values, f'agev{wave}': age_m})
    t.loc[~t[f'agev{wave}'].between(wave - 6, wave + 18), f'agev{wave}'] = np.nan     # implausible visit ages (date errors)
    if wave == 12:
        t['teething12'] = num(f.NewBorn_Teething).map({1: 1.0, 2: 0.0}).values
        t['first_tooth_raw'] = num(f.NewBorn_First_Teeth_Age).values
    out = out.merge(t, on='PID', how='left')
A = A.merge(out, on='PID', how='left')
A.to_csv(os.path.join(PROJ, 'data', 'eruption_analytic.csv'), index=False)
S = A[A.twin.fillna(0) == 0]
print('singletons', len(S))
for w in (12, 24, 36, 48):
    v = S[f'teeth{w}']
    print(f'\n== {w} months: answered {v.notna().sum()}, age at visit median {S[f"agev{w}"].median():.1f} m (IQR {S[f"agev{w}"].quantile(.25):.1f}-{S[f"agev{w}"].quantile(.75):.1f})')
    print('   count distribution:', v.value_counts().sort_index().to_dict())
print('\nfirst tooth raw:', S.first_tooth_raw.value_counts().sort_index().to_dict())
print('teething12:', S.teething12.value_counts(dropna=False).to_dict())
