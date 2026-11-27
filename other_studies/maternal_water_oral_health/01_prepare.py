"""
Objective 1 - Step 1: build the first-trimester (enrolment-visit) analytic dataset.

Exposure  : daily plain-water intake at the enrolment visit (glasses/day, season-weighted)
Outcomes  : DMFT (D + M + F) and gum bleeding on brushing, both recorded at the same enrolment visit
Other drinks: tea, sugar-sweetened beverages (soft/malt drinks + fruit juice), milk, doogh, total sugar
             from the baseline food-frequency questionnaire (usual intake in the past year)
SES       : cohort SES index quintiles (SES_Yazd, main; SES_ALL sensitivity); study-derived MCA of education, housing, assets, car price, income,
             food affordability, bill payment and insurance -> first dimension -> quintiles
             (PERSIAN Birth Cohort approach, Rezaeizadeh et al., Lancet Glob Health 2026)
Center    : recruitment center (4 hospitals of the Yazd cohort site)
All inputs are de-identified extracts (PID only).
"""
import pandas as pd, numpy as np, jdatetime, json

raw = pd.read_csv('data/raw_obj1.csv', dtype=str)
N = lambda df, c: pd.to_numeric(df[c], errors='coerce')
out = pd.DataFrame({'PID': raw.PID.astype('int64')})

# ---------------------------------------------------------------- center, age, gestational age at enrolment
out['center'] = raw.B_CenterName.str.extract(r'(\d)')[0].astype(float)
out['age'] = N(raw, 'B_Age')
def jdate(s):
    try:
        y, m, d = [int(x) for x in str(s).replace('-', '/').split('/')[:3]]
        return jdatetime.date(y, m, d).togregorian()
    except Exception:
        return None
enr = raw.B_AgreementSignJDate.map(jdate); lmp = raw.B_LMPJDate.map(jdate)
ga = [(e - l).days / 7 if (e is not None and l is not None) else np.nan for e, l in zip(enr, lmp)]
out['ga_enrol'] = pd.Series(ga).where(lambda x: x.between(2, 42))

# ---------------------------------------------------------------- exposure: water at enrolment visit
UNIT = {1: 1.0, 2: 7.0, 3: 30.0}           # per day / per week / per month
def glasses_per_day(q, u):
    q = N(raw, q); u = N(raw, u)
    div = u.map(UNIT)
    div = div.where(~(div.isna() & q.notna() & (u == 0)), 1.0)   # blank unit -> per day (>97% of answers are per day)
    g = q / div
    return g.where((g >= 0) & (g <= 30))
s = glasses_per_day('W0_WaterUsedInSummer', 'W0_WaterUsedTimeInSummer')
o = glasses_per_day('W0_WaterUsedInOtherSession', 'W0_WaterUsedTimeInOtherSession')
out['water_summer'], out['water_other'] = s, o
out['water'] = ((3 * s + 9 * o) / 12).where(s.notna() & o.notna())   # summer = 3 of 12 months

# ---------------------------------------------------------------- outcomes at enrolment visit
D, M, F = N(raw, 'OH_TotalNumberOfRottenTeeth'), N(raw, 'OH_NumberOfExtractedTeeth'), N(raw, 'OH_NumberOfFilledTeeth')
out['teeth_reported'] = N(raw, 'OH_TotalNumberOfTeeth')
bad = (D + M + F > 32) | (D > 32) | (M > 32) | (F > 32)
out['dmft_implausible'] = bad.astype(int)
for k, v in [('D', D), ('M', M), ('F', F), ('DMFT', D + M + F)]:
    out[k] = v.where(~bad)
out['inconsistent_count'] = ((out.teeth_reported + out.M > 32) | (out.D + out.F > out.teeth_reported)).astype(float).where(out.teeth_reported.notna() & out.DMFT.notna())
bo = N(raw, 'OH_GumsBleedingWhenBrushing').where(lambda x: x.between(1, 4))
out['bleed_ord'] = bo                                   # 1 never/rarely, 2 sometimes, 3 often, 4 almost always
out['bleed'] = (bo >= 2).astype(float).where(bo.notna())
b1 = N(raw, 'H1_BleedingGumsWhenBrushingInCurrentPregnancy').where(lambda x: x.between(1, 4))
out['bleed_T1q'] = (b1 >= 2).astype(float).where(b1.notna())   # first-trimester questionnaire item (sensitivity)

# ---------------------------------------------------------------- covariates
out['brush'] = N(raw, 'OH_DailyTeethBrushingQTY').map({1: 0, 2: 0, 6: 0, 3: 1, 4: 2, 5: 2})       # 0 <1/day, 1 once, 2 >=2/day
out['floss'] = N(raw, 'OH_DailyUsedDentalFlossQty').map({1: 0, 2: 1, 3: 2, 4: 2, 5: 2})           # 0 never, 1 <daily, 2 daily
out['dentures'] = N(raw, 'OH_HaveDentures').map({1: 1, 2: 0})
wt = N(raw, 'AN_WeightBeforCurrentPragnancy').where(lambda x: x.between(30, 180))
ht = N(raw, 'AN_Height').where(lambda x: x.between(120, 200))
out['bmi'] = wt / (ht / 100) ** 2
hp, pq = N(raw, 'PP_HavePergnantHistory'), N(raw, 'PP_PregnancyQty')
prev = pq.where(hp.isin([1, 2])).where(~(hp == 2), 0)
out['gravidity'] = prev + 1                                       # total pregnancies incl. current (as in the PERSIAN paper)
act = N(raw, 'S1_DailySmoking') == 1
hook = N(raw, 'T1_UsedOtherTobaccoTypeInPregnancy').between(1, 4)
shs = N(raw, 'P1_SecondhandSmokeInCurrentPregnancy') == 1
known = raw[['S1_DailySmoking', 'P1_SecondhandSmokeInCurrentPregnancy']].notna().any(axis=1)
out['tobacco'] = (act | hook | shs).astype(float).where(known)
dm = (N(raw, 'IL_DiabetesTreatedWithInsulinDiagnosedByDoctor') == 1) | (N(raw, 'IL_DiabetesWithoutInsulinTreatedDiagnosedByDoctor') == 1)
out['diabetes'] = dm.astype(float).where(raw.IL_DiabetesTreatedWithInsulinDiagnosedByDoctor.notna())
out['herbal'] = N(raw, 'FH_UsedHerbalTea').map({1: 1, 2: 0})
ed = N(raw, 'SE_EducationLevel')
out['educ3'] = ed.map({1: 0, 2: 0, 3: 0, 4: 0, 5: 1, 6: 2, 7: 2, 8: 2, 9: 2})      # <diploma / diploma / university

# ---------------------------------------------------------------- additional variables (reviewer checks)
# dental visit and severe nausea/vomiting in the current pregnancy (first-trimester health-status form; 1 = yes, 2 = no)
out['dentvisit'] = N(raw, 'H1_RespectToDentistInCurrentPregnancy').map({1: 1, 2: 0})
out['nausea'] = N(raw, 'H1_NauseaInCurrentPregnancy').map({1: 1, 2: 0})
# living in an area with a rural character (baseline general form: 1 yes, 2 no, 3 sometimes) -> 0 no, 1 sometimes, 2 yes
out['rural3'] = N(raw, 'GB_RuralLife').map({2: 0, 3: 1, 1: 2})
# main drinking-water source and home water purifier (water & food form; 2nd trimester, 3rd trimester if 2nd missing)
src = N(raw, 'W2_UsedWaterMainResource').where(lambda x: x.between(1, 6)).fillna(N(raw, 'W3_UsedWaterMainResource').where(lambda x: x.between(1, 6)))
out['wsource'] = src.map({2: 0, 4: 1, 1: 2, 3: 2, 5: 2, 6: 2})      # 0 piped (tap), 1 bottled mineral, 2 well/spring/tanker/other
pur = N(raw, 'W2_UsedWaterPurifier').where(lambda x: x.isin([1, 2])).fillna(N(raw, 'W3_UsedWaterPurifier').where(lambda x: x.isin([1, 2])))
out['purifier'] = pur.map({1: 1, 2: 0})
X2 = pd.read_csv('data/obj1_extra2.csv', dtype=str); X2['PID'] = X2.PID.astype('int64'); X2 = X2.set_index('PID').reindex(out.PID)
N2 = lambda c: pd.to_numeric(X2[c], errors='coerce').values
ptype = pd.Series(N2('W2_WaterPurifierType')).where(lambda x: x.between(1, 3))
ptype = ptype.fillna(pd.Series(N2('W3_WaterPurifierType')).where(lambda x: x.between(1, 3)))
p3 = np.where(out.purifier == 0, 0, np.where(ptype == 1, 1, np.where(ptype.isin([2, 3]), 2, np.nan)))
out['purifier3'] = pd.Series(p3).where(out.purifier.notna().values).values   # 0 none, 1 refrigerator filter only, 2 purification device
# leisure-time physical activity in the last 7 days (first-trimester IPAQ items 11-13: leisure walking, vigorous and moderate leisure activity)
mins = 0
for k in (11, 12, 13):
    dd = pd.Series(N2(f'PA_PA{k}DayInWeek')).clip(0, 7); hh = pd.Series(N2(f'PA_PA{k}H')).fillna(0); mm = pd.Series(N2(f'PA_PA{k}m')).fillna(0)
    mins = mins + (dd * (hh * 60 + mm)).fillna(0) if k > 11 else (dd * (hh * 60 + mm)).fillna(0)
answered = pd.Series(N2('PA_PA11DayInWeek')).notna()
days_any = sum(pd.Series(N2(f'PA_PA{k}DayInWeek')).fillna(0) for k in (11, 12, 13))
out['leisure_pa'] = ((days_any > 0).astype(float)).where(answered).values
out['leisure_min'] = pd.Series(mins).where(answered).values
# meals per day (pre-pregnancy food habits): 1 = 3 meals, 2 = 4, 3 = 5-6, 4 = > 6, 5 = < 3  -> regular snacking (>= 4 meals/day)
out['meals4'] = N(raw, 'FH_UsedNumberOfDailyMeals').map({1: 0, 5: 0, 2: 1, 3: 1, 4: 1})

# ---------------------------------------------------------------- SES: cohort index (main) and study-derived MCA index (sensitivity)
# Main SES = quintiles of the PERSIAN Birth Cohort SES index supplied by the cohort data center: SES_Yazd (quintiles within the Yazd
# site; main) and SES_ALL (quintiles across all cohort sites; sensitivity).
SC = pd.read_csv('data/ses_cohort.csv')
out = out.merge(SC, on='PID', how='left')
out['ses_q5'] = out.SES_Yazd; out['ses_q5_all'] = out.SES_ALL
S = pd.read_csv('data/ses_items.csv'); H = pd.read_csv('data/housing_items.csv')
S = S.merge(H, on='PID', how='left').set_index('PID').reindex(out.PID)
def cat(x, mp):
    return pd.to_numeric(x, errors='coerce').map(mp)
items = pd.DataFrame(index=S.index)
items['Education'] = cat(S.EducationLevel, {1: 'Illiterate/primary', 2: 'Illiterate/primary', 3: 'Illiterate/primary', 4: 'Middle school', 5: 'High school',
                                              6: 'Associate', 7: 'Bachelor', 8: 'Postgraduate', 9: 'Postgraduate'})
items['Monthly income'] = cat(S.IncomeLevel, {1: '<1 M toman', 2: '1-3 M', 3: '3-5 M', 4: '>5 M'})
items['Home tenure'] = cat(S.HomeTenureStatus, {1: 'Owner', 2: 'Rent/mortgage', 3: 'Other', 4: 'Other'})
bed = pd.to_numeric(S.BedRoomsCount, errors='coerce')
items['Bedrooms'] = pd.cut(bed, [-1, 1, 2, 99], labels=['0-1', '2', '3+']).astype(object)
area = pd.to_numeric(S.YourHomeArea, errors='coerce').where(lambda x: x.between(20, 1000))
items['Home area'] = pd.cut(area, [0, 90, 120, 150, 9999], right=False, labels=['<90 m2', '90-119 m2', '120-149 m2', '>=150 m2']).astype(object)
items['Car price'] = cat(S.YourCarPrices, {5: 'No car', 1: '<20 M', 2: '20-40 M', 3: '>=40 M', 4: '>=40 M'})
for a, lab in [('SeparateFreezer', 'Freezer'), ('WashingMachine', 'Washing machine'), ('DishWashingMachine', 'Dishwasher'), ('Microwave', 'Microwave'),
               ('VacuumCleaner', 'Vacuum cleaner'), ('Television', 'Television'), ('ComputerOrLabtop', 'Computer/laptop'), ('Motorcycle', 'Motorcycle'), ('InternetAccess', 'Internet access')]:
    items[lab] = pd.to_numeric(S[a], errors='coerce').map({1: 'yes', 0: 'no'})
items['Food affordability'] = cat(S.FinancialSituationForNutrition, {1: 'Difficult', 2: 'Difficult', 3: 'Slightly difficult', 4: 'No difficulty'})
items['Bill payment'] = cat(S.PayBillsStatus, {1: 'On time', 2: 'Delayed'})
items['Insurance'] = cat(S.InsuranceType, {1: 'None', 2: 'Social security', 3: 'Medical services', 4: 'Iran health/rural', 5: 'Iran health/rural', 6: 'Other'})
form_done = pd.to_numeric(S.HomeTenureStatus, errors='coerce') > 0          # all items coded 0 when the SES form was not completed
items.loc[~form_done.values, 'Freezer':'Internet access'] = np.nan
X = items[items.notna().all(axis=1)]
Z = pd.get_dummies(X.astype(str), prefix_sep=': ').astype(float)         # indicator (disjunctive) matrix
P = Z.values / Z.values.sum(); r = P.sum(1); c = P.sum(0)
Sm = (P - np.outer(r, c)) / np.sqrt(np.outer(r, c))
U, sv, Vt = np.linalg.svd(Sm, full_matrices=False)
row1 = U[:, 0] * sv[0] / np.sqrt(r)                                         # principal row coordinates, dimension 1
col1 = Vt[0] * sv[0] / np.sqrt(c)                                           # principal column coordinates, dimension 1
Q = X.shape[1]; eig = sv ** 2
benz = [((Q / (Q - 1)) * (e - 1 / Q)) ** 2 for e in eig if e > 1 / Q]      # Benzecri-corrected inertia
if np.corrcoef(row1, (X['Monthly income'].map({'<1 M toman': 1, '1-3 M': 2, '3-5 M': 3, '>5 M': 4})).values)[0, 1] < 0:
    row1, col1 = -row1, -col1                                                # higher score = higher SES
out['ses_mca'] = pd.Series(row1, index=X.index).reindex(out.PID).values
out['ses_q5_mca'] = pd.qcut(out.ses_mca, 5, labels=False) + 1               # study-derived MCA quintiles (sensitivity)
# Weights for hand calculation: standard column coordinates a_j = g_j / sigma_1.
# Transition formula: SES_i = (1/Q) * sum_j z_ij * a_j  (= mean of the weights of the woman's Q categories)
std1 = col1 / sv[0]
check = Z.values @ std1 / Q
assert np.allclose(check, row1), 'transition formula check failed'
mca_info = {'n_items': Q, 'n_categories': int(Z.shape[1]), 'n_complete': int(len(X)), 'sigma1': float(sv[0]), 'lambda1': float(eig[0]),
            'total_inertia': float(eig.sum()), 'total_inertia_theory': float((Z.shape[1] - Q) / Q), 'n_dims_above_1_over_Q': len(benz),
            'dim1_raw_inertia_pct': float(100 * eig[0] / eig.sum()), 'dim2_raw_inertia_pct': float(100 * eig[1] / eig.sum()),
            'dim1_benzecri_pct': float(100 * benz[0] / sum(benz)), 'dim2_benzecri_pct': float(100 * benz[1] / sum(benz)),
            'lambda1_benzecri': float(benz[0]), 'max_abs_diff_transition_check': float(np.abs(check - row1).max()),
            'cutpoints': [float(v) for v in out.ses_mca.quantile([.2, .4, .6, .8])],
            'score_min': float(row1.min()), 'score_max': float(row1.max()), 'score_mean': float(row1.mean()), 'score_sd': float(row1.std())}
coords = pd.DataFrame({'category': Z.columns, 'n': Z.values.sum(0).astype(int), 'coord_dim1': col1, 'weight_std_coord': std1, 'mass': c,
                       'contribution_pct': 100 * c * col1 ** 2 / eig[0]})
coords['item'] = coords.category.str.split(': ').str[0]
coords.to_csv('out/ses_mca_categories.csv', index=False)
json.dump(mca_info, open('out/ses_mca_info.json', 'w'), indent=1)
# SES index by quintile (range and mean of the MCA score), cf. Supplemental Table 1 of the maternal-SES paper
sq = out.dropna(subset=['ses_mca']).groupby('ses_q5').ses_mca.agg(['count', 'min', 'max', 'mean', 'std']).reset_index()
sq.to_csv('out/ses_quintile_index.csv', index=False)
# item distribution by quintile (share with each category) for the SES profile table
prof = []
Xq = X.copy(); Xq['q'] = pd.Series(out.ses_q5.values, index=out.PID).reindex(X.index).values
for it in ['Education', 'Monthly income', 'Car price', 'Home area', 'Food affordability', 'Dishwasher', 'Computer/laptop', 'Internet access']:
    for cat_ in sorted(X[it].unique()):
        row = {'item': it, 'category': cat_}
        for q in range(1, 6):
            row[f'q{q}'] = 100 * (Xq.loc[Xq.q == q, it] == cat_).mean()
        prof.append(row)
pd.DataFrame(prof).to_csv('out/ses_profile_by_quintile.csv', index=False)

# previous asset-based PCA index (sensitivity analysis only)
A = pd.DataFrame({a: pd.to_numeric(S[a], errors='coerce') for a in ['SeparateFreezer', 'WashingMachine', 'DishWashingMachine', 'Microwave', 'VacuumCleaner',
                                                                   'Television', 'ComputerOrLabtop', 'Motorcycle', 'InternetAccess']})
A['car'] = pd.to_numeric(S.YourCarPrices, errors='coerce').map({5: 0, 1: 1, 2: 2, 3: 3, 4: 4})
A['own'] = pd.to_numeric(S.HomeTenureStatus, errors='coerce').map({1: 1, 2: 0, 3: 0, 4: 0})
A = A[form_done.values].dropna(); Zs = (A - A.mean()) / A.std()
w, v = np.linalg.eigh(np.cov(Zs.T.values)); pc = v[:, -1] * np.sign(v[list(A.columns).index('DishWashingMachine'), -1])
out['ses_pca'] = pd.Series(Zs.values @ pc, index=A.index).reindex(out.PID).values

# ---------------------------------------------------------------- other beverages and sugar (baseline FFQ)
FF = pd.read_csv('data/ffq_amounts.csv')
FF['flavmilk_gl'] = FF.flavmilk_gl.fillna(0)                                 # item added to the FFQ later (absent = not asked)
FF['total_sugar_g'] = (FF.soda_gl * 25 + FF.juice_gl * 22 + FF.flavmilk_gl * 12 + FF.sugarcube_n * 4 + FF.sugar_tsp * 4 + FF.nabat_n * 4
                       + FF.jam_honey1 * 8 + FF.jam_honey2 * 8 + FF.molasses_tbsp * 11 + FF.pastry_n * 10 + FF.choc_n * 9)
FF['ssb_gl'] = FF.soda_gl + FF.juice_gl + FF.flavmilk_gl
bev = ['tea_gl', 'ssb_gl', 'soda_gl', 'juice_gl', 'milk_gl', 'doogh_gl', 'total_sugar_g']
for v_ in bev:
    FF[v_] = FF[v_].clip(upper=FF[v_].quantile(0.995))
FF['other_drinks_gl'] = FF.tea_gl + FF.ssb_gl + FF.milk_gl + FF.doogh_gl
out = out.merge(FF[['PID'] + bev + ['other_drinks_gl']], on='PID', how='left')
out['total_fluid_gl'] = out.water + out.other_drinks_gl
out['sugar25'] = out.total_sugar_g / 25
# volumes: one glass assumed = 240 ml (Iranian household-measure convention; the questionnaire does not define it)
GLASS_ML = 240
out['water_ml'] = out.water * GLASS_ML; out['water_250'] = out.water_ml / 250; out['water_L'] = out.water_ml / 1000
out['total_fluid_L'] = out.total_fluid_gl * GLASS_ML / 1000
# EFSA (2010): adequate intake of total water in pregnancy 2.3 L/day; with ~20% from food, ~1.84 L/day should come from drinks
out['meets_efsa'] = (out.total_fluid_L >= 1.84).astype(float).where(out.total_fluid_L.notna())

out['water_q'] = pd.qcut(out.water, 4, labels=False) + 1
out.to_csv('out/analytic_obj1.csv', index=False)

# ---------------------------------------------------------------- flow
f = {'Women enrolled (Yazd site)': len(out),
     'Oral-health section completed at enrolment': int(raw.OH_DailyTeethBrushingQTY.notna().sum()),
     'Valid DMFT (D, M, F recorded)': int(out.DMFT.notna().sum()),
     'Excluded: implausible DMFT >32': int(out.dmft_implausible.sum()),
     'Valid gum-bleeding answer': int(out.bleed.notna().sum()),
     'Valid water intake at enrolment': int(out.water.notna().sum()),
     'Analytic sample, DMFT': int((out.water.notna() & out.DMFT.notna()).sum()),
     'Analytic sample, gum bleeding': int((out.water.notna() & out.bleed.notna()).sum()),
     'With FFQ beverage data (DMFT sample)': int((out.water.notna() & out.DMFT.notna() & out.tea_gl.notna()).sum()),
     'SES (cohort index) available (DMFT sample)': int((out.water.notna() & out.DMFT.notna() & out.ses_q5.notna()).sum()),
     'SES (study MCA) available (DMFT sample)': int((out.water.notna() & out.DMFT.notna() & out.ses_mca.notna()).sum())}
pd.Series(f).to_csv('out/flow.csv')
print(pd.Series(f)); print(mca_info)
print(coords.sort_values('coord_dim1').to_string())
print(out[['water', 'DMFT', 'bleed', 'ses_mca', 'ga_enrol', 'tea_gl', 'ssb_gl', 'total_fluid_gl']].describe().T.round(2))
print(out.center.value_counts(), out.ses_q5.value_counts().sort_index())
