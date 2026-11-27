"""Verification build: extend the analytic data set (code/01_build.py output) with every variable the IDJ paper uses,
re-derived from the raw exports using the definitions in the original scripts (01_build, 05_extra, 06_long, 07_strengthen, 08_specificity).
Output: data/verify_analytic.csv (participant level, de-identified; keep local).
Usage: python v01_build.py <exports folder> <project folder>
"""
import sys, os, re
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'code'))
from ffqrows import parse
sys.stdout.reconfigure(encoding='utf-8')
EXP, PROJ = sys.argv[1], sys.argv[2]
CACHE = os.path.join(PROJ, 'data', 'cache')
sys.argv = [sys.argv[0], EXP, PROJ]
import importlib.util
spec = importlib.util.spec_from_file_location('b', os.path.join(PROJ, 'code', '01_build.py'))
# reuse read() and num() from the build script without re-running it
src = open(os.path.join(PROJ, 'code', '01_build.py'), encoding='utf-8').read()
src = src.split('M = \'اطلاعات مادر قبل از بارداری/\'')[0]
ns = {}; exec(compile(src, '01_build_helpers', 'exec'), ns)
read, num = ns['read'], ns['num']

A = pd.read_csv(os.path.join(PROJ, 'data', 'child_analytic.csv'))
M = 'اطلاعات مادر قبل از بارداری/'; T1 = 'اطلاعات سه ماهه اول/'; C = 'نوزادان/اطلاعات نوزاد/'
add = []

# ---- water at enrolment (water paper 01_prepare.py)
w = read(M + 'اطلاعات تغذیه/Mother_Nutrition_UsedWater.xls')
UNIT = {1: 1.0, 2: 7.0, 3: 30.0}
def gpd(q, u):
    q, u = num(w[q]), num(w[u]); div = u.map(UNIT); div = div.where(~(div.isna() & q.notna() & (u == 0)), 1.0)
    g = q / div; return g.where((g >= 0) & (g <= 30))
s, o = gpd('WaterUsedInSummer', 'WaterUsedTimeInSummer'), gpd('WaterUsedInOtherSession', 'WaterUsedTimeInOtherSession')
add.append(pd.DataFrame({'PID': w.PID.values, 'water': ((3 * s + 9 * o) / 12).where(s.notna() & o.notna()).values}))

# ---- baseline FFQ beverages and sugar (reconstructed conversion: times per period x portion; interval 5 = never)
f = parse(os.path.join(EXP, M, 'اطلاعات تغذیه', 'Mother_FFORows.xls'),
          ['PID', 'FoodItemID', 'Unit', 'UsedAmount', 'UsedInterval', 'NormalUsedAmount', 'MonthInYear'], CACHE)
for c in f.columns: f[c] = pd.to_numeric(f[c], errors='coerce')
per = f.UsedInterval.map({1: 1, 2: 7, 3: 30, 4: 365, 5: np.inf})
f['a'] = ((f.UsedAmount / per).fillna(0) * f.NormalUsedAmount.fillna(1)).clip(upper=50)
W = f.pivot_table(index='PID', columns='FoodItemID', values='a', aggfunc='sum')
g = lambda k: W[k].fillna(0) if k in W else 0
FF = pd.DataFrame({'PID': W.index.astype('int64'), 'tea_gl': g(83).values, 'ssb_gl': (g(84) + g(63) + g(89)).values,
                   'total_sugar_g': (g(84) * 25 + g(63) * 22 + g(89) * 12 + g(75) * 4 + g(76) * 4 + g(80) * 4 + g(77) * 8 + g(78) * 8 + g(79) * 11
                                     + g(85) * 10 + g(86) * 9).values})
for c in ['tea_gl', 'ssb_gl', 'total_sugar_g']: FF[c] = FF[c].clip(upper=FF[c].quantile(0.995))
FF['sugar25'] = FF.total_sugar_g / 25
add.append(FF)

# ---- tobacco including other tobacco (hookah) in pregnancy
ot = read(T1 + 'پزشکی/Mother1st_Medical_UsedOtherTobacco.xls')
col = [c for c in ot.columns if c == 'UsedOtherTobaccoTypeInPregnancy']
if col: add.append(pd.DataFrame({'PID': ot.PID.values, 'hookah': num(ot[col[0]]).between(1, 4).astype(float).values}))
print('other-tobacco column:', col)

# ---- maternal supplements (first trimester; pre-pregnancy vitamin D; whole pregnancy vitamin D)
sp = read(T1 + 'تغذیه/Mother1st_Nutrition_Supplements.xls')
S = pd.DataFrame({'PID': sp.PID.values})
for k, pfx in [('m_vitd', 'DVit'), ('m_iron', 'Fe'), ('m_folic', 'FolicAcid'), ('m_calcium', 'Calcium')]:
    v = sp[[f'{pfx}UsedTimeInMonth{i}OfPregnancy' for i in (1, 2, 3)]].apply(num)
    S[k] = (v > 0).any(axis=1).astype(float).where(v.notna().any(axis=1)).values
add.append(S)
pre = read(M + 'اطلاعات تغذیه/Mother_Nutrition_UsedSupplements.xls')     # read() keeps the first row per mother -> re-read all rows
pre_all = pd.read_pickle([os.path.join(CACHE, x) for x in os.listdir(CACHE) if x.startswith('Mother_Nutrition_UsedSupplements')][0])
pre_all['PID'] = pd.to_numeric(pre_all.PID, errors='coerce')
pids = pre_all.PID.dropna().astype('int64').unique()
vdpre = set(pre_all.loc[num(pre_all.SupplementID).isin([5, 6]), 'PID'].dropna().astype('int64'))
add.append(pd.DataFrame({'PID': pids, 'm_vitd_pre': [1.0 if p in vdpre else 0.0 for p in pids]}))
vd = None
for k, ms in [('اطلاعات سه ماهه اول/تغذیه/Mother1st_Nutrition_Supplements.xls', (1, 2, 3)), ('اطلاعات سه ماهه دوم/تغذیه/Mother2st_Nutrition_Supplements.xls', (4, 5, 6)),
              ('اطلاعات سه ماهه سوم/تغذیه/Mother3st_Nutrition_Supplements.xls', (7, 8, 9))]:
    s_ = read(k); v = s_[[f'DVitUsedTimeInMonth{m}OfPregnancy' for m in ms]].apply(num)
    t = pd.DataFrame({'PID': s_.PID.values, f'vd{ms[0]}': (v > 0).sum(axis=1).where(v.notna().any(axis=1)).values})
    vd = t if vd is None else vd.merge(t, on='PID', how='outer')
vd['vd_months'] = vd[['vd1', 'vd4', 'vd7']].sum(axis=1, min_count=2)
vd['vd_preg_any'] = (vd.vd_months > 0).astype(float).where(vd.vd_months.notna())
add.append(vd[['PID', 'vd_preg_any']])

# ---- child: 12-month vitamin A+D drops; 5-year negative controls; visit3/4 already in A
f1 = read(C + 'Newborn_Growth_12Months.xls')
vad = ((num(f1.Vit_A_D_Count) >= 1) | (num(f1.Vit_D_Count) >= 1)).astype(float)
vad = vad.where(f1.Vit_A_D_Count.notna() | f1.Vit_D_Count.notna() | f1.Multi_Vit_Count.notna() | (vad == 1))
add.append(pd.DataFrame({'PID': f1.PID.values, 'vitad_child12': vad.values}))
f5 = read('نوزادان/Newborn_Growth_60Months (6).xls')
valid = num(f5.Qry60_Q15).isin([1, 2])
NC = pd.DataFrame({'PID': f5.PID.values})
for k, c in [('nc_multivit', 'Qry60_Q11_MultiVitamin'), ('nc_zinc', 'Qry60_Q11_Zinc'), ('nc_antibiotic', 'Qry60_Q11_AntiBiotic'), ('nc_antiallergy', 'Qry60_Q11_AntiAllergy')]:
    NC[k] = num(f5[c]).where(valid).values
NC['nc_hosp'] = num(f5.Qry60_Q4).map({1: 1.0, 2: 0.0}).values
add.append(NC)

# ---- child FFQ at 4 and 5 years (05_extra / 08_specificity definitions)
def perday(path):
    d = parse(path, ['PID', 'FoodItemID', 'UsedQty_InDay', 'UsedQty_InWeek', 'UsedQty_InMonth', 'NerverUsed'], CACHE)
    for c in d.columns: d[c] = pd.to_numeric(d[c], errors='coerce')
    d['pd'] = d.UsedQty_InDay.fillna(d.UsedQty_InWeek / 7).fillna(d.UsedQty_InMonth / 30)
    d.loc[d.NerverUsed == 1, 'pd'] = 0; d['pd'] = d.pd.clip(upper=10)
    return d
d48 = perday(os.path.join(EXP, C, 'Newborn_Growth_48Months_FFQRows.xls'))
ok = d48.groupby('PID').pd.count() >= 10
GROUPS = {'sug4': [2, 5, 7, 13, 93, 94, 95, 96, 97, 98, 99, 100, 101, 102, 104, 105, 106, 107], 'fruit4': list(range(14, 31)),
          'veg4': list(range(31, 50)), 'staple4': [50, 51, 52, 53, 54], 'dairy4': [1, 3, 10, 11, 12], 'protein4': list(range(56, 72))}
G4 = pd.DataFrame({k: d48[d48.FoodItemID.isin(v)].groupby('PID').pd.sum() for k, v in GROUPS.items()})
G4['nonsugar4'] = d48[~d48.FoodItemID.isin(GROUPS['sug4'] + [8, 9, 110, 111])].groupby('PID').pd.sum()
G4 = G4[ok.reindex(G4.index).fillna(False)].reset_index().rename(columns={'index': 'PID'})
add.append(G4)
d60 = perday(os.path.join(EXP, C, 'Newborn_Growth_60Months_FFQRows.xls'))
ok5 = d60.groupby('PID').pd.count() >= 10
s5 = d60[d60.FoodItemID.isin([2, 4, 6, 10, 45, 46, 47, 48, 49])].groupby('PID').pd.sum()
add.append(s5[ok5.reindex(s5.index).fillna(False)].rename('sug5').reset_index())

for d_ in add:
    d_['PID'] = pd.to_numeric(d_['PID'], errors='coerce'); d_.dropna(subset=['PID'], inplace=True); d_['PID'] = d_.PID.astype('int64')
    A = A.merge(d_.drop_duplicates('PID'), on='PID', how='left')
A['tobacco_all'] = A.tobacco
if 'hookah' in A: A.loc[A.hookah == 1, 'tobacco_all'] = 1.0
A.to_csv(os.path.join(PROJ, 'data', 'verify_analytic.csv'), index=False)
V = A[(A.valid5 == 1) & (A.twin.fillna(0) == 0)]
print('rows', len(A), 'analytic', len(V))
print(V[['water', 'tea_gl', 'ssb_gl', 'total_sugar_g', 'm_vitd', 'm_iron', 'm_vitd_pre', 'vd_preg_any', 'vitad_child12', 'sug4', 'sug5',
         'nc_multivit', 'nc_hosp', 'tobacco_all']].describe().T[['count', 'mean', '50%']].round(3).to_string())
