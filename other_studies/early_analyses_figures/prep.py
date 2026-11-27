import pandas as pd, numpy as np
d = pd.read_csv('d.csv', dtype=str)
N = lambda c: pd.to_numeric(d[c], errors='coerce')
out = pd.DataFrame({'PID': d.PID})
out['center'] = d.B_CenterName.str.extract(r'(\d)').astype(float)
out['age'] = N('B_Age')

UNIT = {1: 1.0, 2: 7.0, 3: 30.0}
def gpd(q, u):
    q = N(q); u = N(u)
    div = u.map(UNIT)
    # unit left blank (0) while a quantity was entered -> assume "per day" (the default answer, >94% of responses)
    div = div.where(~(div.isna() & q.notna() & (u == 0)), 1.0)
    g = q / div
    return g.where((g >= 0) & (g <= 30))
for p in ['W0', 'W2', 'W3']:
    s = gpd(f'{p}_WaterUsedInSummer', f'{p}_WaterUsedTimeInSummer')
    o = gpd(f'{p}_WaterUsedInOtherSession', f'{p}_WaterUsedTimeInOtherSession')
    out[f'{p}_summer'] = s; out[f'{p}_other'] = o
    out[f'{p}_annual'] = (3 * s + 9 * o) / 12   # summer = 3 of 12 months
    out.loc[s.isna() | o.isna(), f'{p}_annual'] = np.nan
out['water'] = out['W0_annual']

D = N('OH_TotalNumberOfRottenTeeth'); M = N('OH_NumberOfExtractedTeeth'); F = N('OH_NumberOfFilledTeeth')
out['D'] = D; out['M'] = M; out['F'] = F
out['DMFT'] = D + M + F
out['teeth_total'] = N('OH_TotalNumberOfTeeth')
bad = (out.DMFT > 32) | (out.D > 32) | (out.M > 32) | (out.F > 32)
out['dmft_implausible'] = bad.astype(int)
for c in ['D', 'M', 'F', 'DMFT']:
    out.loc[bad, c] = np.nan

def bleed(c):
    v = N(c); return v.where(v.between(1, 4))
out['bleed_ord0'] = bleed('OH_GumsBleedingWhenBrushing')
for t, c in [(1, 'H1'), (2, 'H2'), (3, 'H3')]:
    out[f'bleed_ord{t}'] = bleed(f'{c}_BleedingGumsWhenBrushingInCurrentPregnancy')
for t in range(4):
    out[f'bleed{t}'] = (out[f'bleed_ord{t}'] >= 2).astype(float).where(out[f'bleed_ord{t}'].notna())
out['bleed'] = out['bleed0']

br = N('OH_DailyTeethBrushingQTY')
out['brush'] = br.map({1: '<1/day', 2: '<1/day', 6: '<1/day', 3: '1/day', 4: '>=2/day', 5: '>=2/day'})
fl = N('OH_DailyUsedDentalFlossQty')
out['floss'] = fl.map({1: 'never', 2: '<daily', 3: 'daily', 4: 'daily', 5: 'daily'})
dent = N('OH_HaveDentures'); out['dentures'] = dent.map({1: 1, 2: 0})

ed = N('SE_EducationLevel')
out['educ'] = ed.map({1: '<diploma', 2: '<diploma', 3: '<diploma', 4: '<diploma', 5: 'diploma', 6: 'university', 7: 'university', 8: 'university', 9: 'university'})
inc = N('SE_IncomeLevel'); out['income'] = inc.where(inc > 0)

# SES asset index: first principal component of 9 household assets + car value + home ownership
assets = ['SeparateFreezer', 'WashingMachine', 'DishWashingMachine', 'Microwave', 'VacuumCleaner', 'Television', 'ComputerOrLabtop', 'Motorcycle', 'InternetAccess']
A = pd.DataFrame({a: N('SE_' + a) for a in assets})
car = N('SE_YourCarPrices'); A['car'] = car.map({5: 0, 1: 1, 2: 2, 3: 3, 4: 4})
A['own_home'] = N('SE_HomeTenureStatus').map({1: 1, 2: 0, 3: 0, 4: 0})
valid = N('SE_HomeTenureStatus') > 0  # SES form not completed when all coded 0
Z = A[valid].dropna()
Zs = (Z - Z.mean()) / Z.std()
w, v = np.linalg.eigh(np.cov(Zs.T.values)); pc1 = v[:, -1]
if pc1[list(Z.columns).index('DishWashingMachine')] < 0: pc1 = -pc1
out.loc[Z.index, 'ses_index'] = Zs.values @ pc1
out['ses_q'] = pd.qcut(out.ses_index, 4, labels=['Q1 (lowest)', 'Q2', 'Q3', 'Q4 (highest)'])
out['ses_var_explained'] = w[-1] / w.sum()

wt = N('AN_WeightBeforCurrentPragnancy'); ht = N('AN_Height')
wt = wt.where(wt.between(30, 180)); ht = ht.where(ht.between(120, 200))
out['bmi'] = wt / (ht / 100) ** 2
out['bmi_cat'] = pd.cut(out.bmi, [0, 18.5, 25, 30, 100], labels=['<18.5', '18.5-24.9', '25-29.9', '>=30'], right=False)

hp = N('PP_HavePergnantHistory'); pq = N('PP_PregnancyQty')
par = pq.where(hp.isin([1, 2]))
par = par.where(~(hp == 2), 0)
out['prev_preg'] = par
out['prev_preg_cat'] = pd.cut(out.prev_preg, [-1, 0, 1, 99], labels=['0', '1', '>=2'])

act = N('S1_DailySmoking') == 1
hook = N('T1_UsedOtherTobaccoTypeInPregnancy').between(1, 4)
shs = N('P1_SecondhandSmokeInCurrentPregnancy') == 1
known = d[['S1_DailySmoking', 'P1_SecondhandSmokeInCurrentPregnancy']].notna().any(axis=1)
out['tobacco'] = (act | hook | shs).astype(float).where(known)
out['active_tobacco'] = (act | hook).astype(float).where(known)
out['shs'] = shs.astype(float).where(N('P1_SecondhandSmokeInCurrentPregnancy').isin([1, 2]))

dm = (N('IL_DiabetesTreatedWithInsulinDiagnosedByDoctor') == 1) | (N('IL_DiabetesWithoutInsulinTreatedDiagnosedByDoctor') == 1)
out['diabetes'] = dm.astype(float).where(d.IL_DiabetesTreatedWithInsulinDiagnosedByDoctor.notna())
gdm = pd.concat([N(f'{c}_PregnancyDiabetesInCurrentPregnancy') == 1 for c in ['H1', 'H2', 'H3']], axis=1).any(axis=1)
out['gdm_any'] = gdm.astype(float)
out['herbal'] = N('FH_UsedHerbalTea').map({1: 1, 2: 0})
out['rural'] = N('GB_RuralLife').map({1: 'yes', 2: 'no', 3: 'sometimes'})
out['dentist_visit_preg'] = pd.concat([N(f'{c}_RespectToDentistInCurrentPregnancy') == 1 for c in ['H1', 'H2', 'H3']], axis=1).any(axis=1).astype(float)
out['water_q'] = pd.qcut(out.water, 4, labels=['Q1', 'Q2', 'Q3', 'Q4'], duplicates='drop')
out.to_csv('analytic.csv', index=False)

# flow
f = {}
f['Enrolled mother-child pairs (cohort)'] = len(out)
f['With oral-health section completed'] = int(d.OH_DailyTeethBrushingQTY.notna().sum())
f['With valid DMFT (D, M and F recorded, <=32)'] = int(out.DMFT.notna().sum())
f['   excluded: implausible DMFT >32'] = int(out.dmft_implausible.sum())
f['With valid gum-bleeding answer'] = int(out.bleed.notna().sum())
f['With valid baseline water intake'] = int(out.water.notna().sum())
f['Analytic sample DMFT (water + DMFT)'] = int((out.water.notna() & out.DMFT.notna()).sum())
f['Analytic sample gum bleeding (water + bleeding)'] = int((out.water.notna() & out.bleed.notna()).sum())
cov = ['age', 'educ', 'ses_index', 'bmi', 'prev_preg', 'tobacco', 'brush', 'floss', 'diabetes', 'herbal']
f['Complete-case (all covariates) DMFT'] = int((out.water.notna() & out.DMFT.notna() & out[cov].notna().all(axis=1)).sum())
pd.Series(f).to_csv('flow.csv')
print(pd.Series(f)); print('SES PC1 var explained', w[-1] / w.sum())
print(out[['water', 'W2_annual', 'W3_annual', 'DMFT', 'D', 'M', 'F', 'bmi', 'ses_index', 'age']].describe().T.round(2))
print(out[cov].isna().mean().round(3))
