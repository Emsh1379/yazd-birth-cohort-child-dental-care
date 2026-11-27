"""Build the child analytic dataset: child dental outcomes (2-5 y, parent-reported) linked to maternal
pregnancy data (PID = mother ID). Output: out/child_analytic.csv (de-identified)."""
import pandas as pd, numpy as np, re, jdatetime, os
P = 'parts/'
os.makedirs('out', exist_ok=True)
def rd(n): return pd.read_pickle(P + n + '.pkl').replace({'nan': np.nan, '': np.nan})
def num(s):
    s = s.astype(str).str.replace('۰', '0').str.replace('۱', '1').str.replace('۲', '2').str.replace('۳', '3').str.strip()
    return pd.to_numeric(s.where(s.str.match(r'^\d+(\.\d+)?$')), errors='coerce')
def one(d):  # one record per mother (twins / duplicates: first row)
    return d.sort_values('RowID' if 'RowID' in d else 'PID').drop_duplicates('PID')

# ---------------- outcomes
f5 = one(rd('Newborn_Growth_60Months (6)'))
q15 = num(f5.Qry60_Q15)
valid5 = q15.isin([1, 2])
o = pd.DataFrame({'PID': f5.PID})
for k, c in [('tx_ext', 'Qry60_Q16_PullTooth'), ('tx_fill', 'Qry60_Q16_FillingTeeth'), ('tx_endo', 'Qry60_Q16_EndodonticTherapy'),
             ('tx_seal', 'Qry60_Q16_FissureSealing')]:
    o[k] = np.where(valid5, (num(f5[c]) == 1).astype(float), np.nan)
o['ctx5'] = np.where(valid5, ((o.tx_ext == 1) | (o.tx_fill == 1) | (o.tx_endo == 1)).astype(float), np.nan)
o['ntx5'] = np.where(valid5, o[['tx_ext', 'tx_fill', 'tx_endo']].sum(axis=1), np.nan)   # number of treatment types (0-3)
o['pulp5'] = np.where(valid5, ((o.tx_ext == 1) | (o.tx_endo == 1)).astype(float), np.nan)  # advanced caries (pulp therapy / extraction)
o['visit5'] = np.where(valid5, (q15 == 1).astype(float), np.nan)
b5 = num(f5.Qry60_Q12)
o['brush5'] = b5.map({1: 'yes', 3: 'sometimes', 2: 'no'})
o['floss5'] = num(f5.Qry60_Q13).map({1: 1.0, 2: 0.0})
bf = num(f5.Qry60_Q14_BrishingNO); o['brushfreq5'] = bf.where(bf <= 5)
o['vitd_child5'] = np.where(valid5, (num(f5.Qry60_Q11_VitaminD) == 1).astype(float), np.nan)
o['fluor_child5'] = np.where(valid5, (num(f5.Qry60_Q11_Fluoride) == 1).astype(float), np.nan)
o['f5_regyear'] = pd.to_datetime(f5.RegisterDate, errors='coerce').dt.year

# 2-4 y: brushing and dental visits
f2 = one(rd('Newborn_Growth_24Months')); f3 = one(rd('Newborn_Growth_36Months')); f4 = one(rd('Newborn_Growth_48Months_2'))
e = pd.DataFrame({'PID': f2.PID, 'brush2': num(f2.Qry24_Q17).map({1: 'yes', 3: 'sometimes', 2: 'no'}), 'brushstart2': num(f2.Qry24_Q18)})
e3 = pd.DataFrame({'PID': f3.PID, 'brush3': num(f3.Qry36_Q17).map({1: 'yes', 3: 'sometimes', 2: 'no'}), 'visit3': num(f3.Qry36_Q19).map({1: 1.0, 2: 0.0}),
                   'bf_years': num(f3.Cut_Breast_Milk_Age_Year), 'bf_months': num(f3.Cut_Breast_Milk_Age_Month),
                   'formula_2to3': num(f3.Use_Milk_Powder_Bwtween_2_And_3).map({1: 1.0, 2: 0.0})})
e3['bf_dur_m'] = e3.bf_years * 12 + e3.bf_months.fillna(0)
e3.loc[e3.bf_years.isna(), 'bf_dur_m'] = np.nan
e4 = pd.DataFrame({'PID': f4.PID, 'brush4': num(f4.Qry48_Q50).map({1: 'yes', 3: 'sometimes', 2: 'no'}), 'visit4': num(f4.Qry48_Q52).map({1: 1.0, 2: 0.0}),
                   'brushstart4': num(f4.Qry48_Q51)})

# 12 months: feeding, sweets, teeth, supplements
f1 = one(rd('Newborn_Growth_12Months'))
def perday(pfx):
    d_, w_, m_ = (num(f1[f'{pfx}_InDay']), num(f1[f'{pfx}_InWeek'] if f'{pfx}_InWeek' in f1 else f1[f'{pfx}_Inweek']), num(f1[f'{pfx}_InMonth']))
    r = d_.fillna(w_ / 7).fillna(m_ / 30)
    return r.fillna(0)   # item not reported at any frequency on a completed 12-month form = not consumed
t = pd.DataFrame({'PID': f1.PID})
t['biscuit_d'] = perday('Used_Biscuit'); t['cake_d'] = perday('Used_Cack'); t['honey_d'] = perday('Used_Honey')
t['indjuice_d'] = perday('Used_InDustrial_Fruit_Juice'); t['natjuice_d'] = perday('Used_Natural_Fruit_Juice')
t['sweets12_d'] = t.biscuit_d + t.cake_d + t.honey_d + t.indjuice_d
t['formula12'] = num(f1.NewBorn_Use_Milk_Powder).map({1: 1.0, 2: 0.0})
su = num(f1.Used_Milk_Powder_Sugar)
t['formula_sugar'] = np.where(t.formula12 == 1, (su >= 2).astype(float), np.where(t.formula12 == 0, 0.0, np.nan))
t.loc[(t.formula12 == 1) & su.isna(), 'formula_sugar'] = np.nan
t['excl_bf_m'] = num(f1.Newborn_Only_BreastFeeding_Months).where(lambda s: s <= 12)
t['first_tooth_m'] = num(f1.NewBorn_First_Teeth_Age).where(lambda s: s <= 18)
t['pacifier12'] = num(f1.NewBorn_Used_Pacifier_InPast_3Months).map({1: 1.0, 2: 0.0})
t['vitad_child12'] = (num(f1.Vit_A_D_Count) >= 1).astype(float).where(f1.Vit_A_D_Count.notna() | f1.Vit_D_Count.notna() | f1.Multi_Vit_Count.notna())
t['vitad_child12'] = np.where((num(f1.Vit_A_D_Count) >= 1) | (num(f1.Vit_D_Count) >= 1), 1.0, t['vitad_child12'])

# birth
nb = rd('Newborn_NewbornInfo'); nb = nb[nb.ISCancel != '1'].sort_values('RowID').drop_duplicates('PID')
b = pd.DataFrame({'PID': nb.PID, 'sex': num(nb.NewBornGender), 'bw': num(nb.NewBornWeightInAccouchement).where(lambda s: s.between(500, 6000))})
rc = rd('Newborn_BaseInfo_Reception').drop_duplicates('PID')
def jd(s):
    try:
        y, m, d_ = [int(x) for x in re.split(r'[-/]', str(s).strip())[:3]]
        return jdatetime.date(y, m, d_).togregorian()
    except Exception: return None
ga = [(jd(a) - jd(l)).days / 7 if jd(a) and jd(l) else np.nan for a, l in zip(rc.AccouchementDate, rc.LMPJDate)]
g = pd.DataFrame({'PID': rc.PID, 'ga_birth': ga}); g.loc[~g.ga_birth.between(22, 45), 'ga_birth'] = np.nan
g['preterm'] = (g.ga_birth < 37).astype(float).where(g.ga_birth.notna())
cond = rd('Newborn_BaseInfo_ConditionsInOrBeforAccouchement (1)').drop_duplicates('PID')
tw = pd.DataFrame({'PID': cond.PID, 'twin': num(cond.Twain_Accouchement).map({1: 1.0, 2: 0.0})})

# maternal supplements (first trimester) and employment
s = rd('Mother1st_Nutrition_Supplements')
sup = pd.DataFrame({'PID': s.PID})
for k, pfx in [('m_vitd', 'DVit'), ('m_folic', 'FolicAcid'), ('m_iron', 'Fe'), ('m_calcium', 'Calcium'), ('m_iodofolic', 'Iodofolic'), ('m_prenatal', 'Prenatal')]:
    cols = [f'{pfx}UsedTimeInMonth{i}OfPregnancy' for i in (1, 2, 3)]
    v = s[cols].apply(num)
    sup[k] = (v > 0).any(axis=1).astype(float).where(v.notna().any(axis=1))
sup['m_folic_any'] = ((sup.m_folic == 1) | (sup.m_iodofolic == 1)).astype(float).where(sup.m_folic.notna())
sup['m_iron_any'] = sup.m_iron
pre = rd('M_UsedSupplements'); pid_all = pre.PID.unique()
vd_pre = set(pre.loc[num(pre.SupplementID).isin([5, 6]), 'PID'])
sup_pre = pd.DataFrame({'PID': pid_all, 'm_vitd_pre': [1.0 if p in vd_pre else 0.0 for p in pid_all]})
j = rd('Mother1st_Exposure_JobStatus'); js = num(j.JobStatus)
emp = pd.DataFrame({'PID': j.PID, 'employed': np.where(js.between(1, 4), 1.0, np.where(js.isin([5, 6]), 0.0, np.nan))})

# maternal analytic (pregnancy data from the water paper; DMFT etc.)
m = pd.read_csv('/home/claude/obj1nc/out/analytic_obj1.csv', dtype={'PID': str})
keep = ['PID', 'center', 'age', 'ga_enrol', 'water', 'D', 'M', 'F', 'DMFT', 'dmft_implausible', 'bleed', 'brush', 'floss', 'bmi', 'gravidity', 'tobacco', 'diabetes',
        'educ3', 'dentvisit', 'rural3', 'purifier', 'SES_Yazd', 'ses_q5', 'tea_gl', 'ssb_gl', 'milk_gl', 'doogh_gl', 'total_sugar_g', 'sugar25']
m = m[keep]
for d_ in (o, e, e3, e4, t, b, g, tw, sup, sup_pre, emp): d_['PID'] = d_['PID'].astype(str)
A = m
for d_ in (o, e, e3, e4, t, b, g, tw, sup, sup_pre, emp):
    A = A.merge(d_, on='PID', how='left')
A['has5'] = A.ctx5.notna().astype(int)
A['visit_any'] = A[['visit3', 'visit4', 'visit5']].max(axis=1)
A.loc[A[['visit3', 'visit4', 'visit5']].notna().sum(axis=1) == 0, 'visit_any'] = np.nan
A.to_csv('out/child_analytic.csv', index=False)
print(A.shape, 'with 5-y dental data:', A.has5.sum(), 'ctx5 events:', A.ctx5.sum())
print(A.loc[A.has5 == 1, ['ctx5', 'tx_fill', 'tx_ext', 'tx_endo', 'pulp5', 'visit5', 'DMFT', 'water', 'ses_q5', 'educ3', 'employed', 'm_vitd', 'm_vitd_pre', 'm_folic_any',
                          'm_iron', 'm_calcium', 'bf_dur_m', 'formula_sugar', 'sweets12_d', 'first_tooth_m', 'brush2', 'brush3', 'brush5', 'ga_birth', 'bw', 'twin', 'sex',
                          'vitad_child12', 'visit3', 'visit4']].describe(include='all').T[['count', 'mean', 'top', 'freq']])
