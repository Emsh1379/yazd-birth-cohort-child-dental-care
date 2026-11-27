"""Build the child analytic dataset from the raw cohort exports (Yazd site, PERSIAN Birth Cohort).

Outcome  : number of dental treatment types by age 5 (extraction, filling, pulp therapy; 0-3),
           parent-reported on the 5-year form. A proxy for treated caries experience ("mf" part of dmft).
Exposures: maternal SES, education, oral health (D, M, F), hygiene; pregnancy, birth, infant feeding,
           child brushing.
Identifiers (names, national codes, phones, addresses, birth dates) are dropped on reading.
Output   : data/child_analytic.csv (participant level, de-identified; keep local).

Usage: python 01_build.py <exports folder> <project folder>
"""
import sys, io, os, re
import numpy as np, pandas as pd, jdatetime

EXP, PROJ = sys.argv[1], sys.argv[2]
CACHE = os.path.join(PROJ, 'data', 'cache'); os.makedirs(CACHE, exist_ok=True)
IDPAT = re.compile(r'(NationalCode|FirstName|LastName|FatherName|Mobile|Phone|Tel$|Address|Postal|Husband|Street|Village|'
                   r'Alley|Plaque|Email|BirthCertificate|^Name$|MotherName|ChildName|BirthDate)', re.I)


def read(rel, cols=None):
    """Read one export (HTML-in-.xls or real .xls), drop identifiers, cache as pickle."""
    key = os.path.join(CACHE, re.sub(r'[^A-Za-z0-9_]+', '_', os.path.basename(rel)) + '.pkl')
    if os.path.exists(key):
        d = pd.read_pickle(key)
    else:
        path = os.path.join(EXP, rel)
        if open(path, 'rb').read(4) == b'\xd0\xcf\x11\xe0':
            d = pd.read_excel(path, engine='xlrd').astype(str)
        else:
            raw = open(path, 'rb').read()
            try: t = raw.decode('utf-16')
            except Exception: t = raw.decode('utf-8', 'ignore')
            d = max(pd.read_html(io.StringIO(t), header=0, flavor='lxml'), key=len).astype(str)
        d.columns = [str(c) for c in d.columns]
        d = d[[c for c in d.columns if not IDPAT.search(c)]]
        d = d.replace({'nan': np.nan, '': np.nan, 'None': np.nan})
        d.to_pickle(key)
    if 'PID' not in d and 'MotherID' in d:
        d = d.rename(columns={'MotherID': 'PID'})
    d = d[d.PID.notna()].copy()
    d['PID'] = pd.to_numeric(d.PID, errors='coerce')
    d = d[d.PID.notna()]; d['PID'] = d.PID.astype('int64')
    if 'RowID' in d:
        d = d.assign(_r=pd.to_numeric(d.RowID, errors='coerce')).sort_values('_r').drop(columns='_r')
    if cols is not None:
        d = d[['PID'] + [c for c in cols if c in d]]
    return d.drop_duplicates('PID')


def num(s):
    s = s.astype(str).str.strip()
    for a, b in zip('۰۱۲۳۴۵۶۷۸۹', '0123456789'):
        s = s.str.replace(a, b)
    return pd.to_numeric(s.where(s.str.match(r'^-?\d+(\.\d+)?$')), errors='coerce')


def jd(s):
    try:
        y, m, d_ = [int(float(x)) for x in re.split(r'[-/]', str(s).strip())[:3]]
        return jdatetime.date(y, m, d_).togregorian()
    except Exception:
        return None


M = 'اطلاعات مادر قبل از بارداری/'
T1 = 'اطلاعات سه ماهه اول/'
C = 'نوزادان/اطلاعات نوزاد/'

# ============================================================ mother (pre-pregnancy / enrolment forms)
base = read(M + 'اطلاعات پایه/Mother_BaseInfo_Base.xls')
mo = pd.DataFrame({'PID': base.PID, 'age': num(base.Age).where(lambda x: x.between(14, 55)).values,
                   'center': base.CenterName.astype(str).str.extract(r'(\d)')[0].astype(float).values})
ga_e = [((jd(a) - jd(l)).days / 7) if jd(a) and jd(l) else np.nan for a, l in zip(base.get('AgreementSignJDate', base.PID), base.get('LMPJDate', base.PID))]
mo['ga_enrol'] = pd.Series(ga_e).where(lambda x: x.between(2, 42)).values

se = read(M + 'اطلاعات پایه/Mother_SocialEconomic_Base.xls', ['EducationLevel', 'IncomeLevel'])
se = pd.DataFrame({'PID': se.PID, 'educ_raw': num(se.EducationLevel).values})
se['educ3'] = se.educ_raw.map({1: 0, 2: 0, 3: 0, 4: 0, 5: 1, 6: 2, 7: 2, 8: 2, 9: 2})   # <diploma / diploma / university

oh = read(M + 'اطلاعات پزشکی/Mother_Medical_OralHealth.xls')
D_, M_, F_ = num(oh.TotalNumberOfRottenTeeth), num(oh.NumberOfExtractedTeeth), num(oh.NumberOfFilledTeeth)
bad = (D_ + M_ + F_ > 32) | (D_ > 32) | (M_ > 32) | (F_ > 32)
moh = pd.DataFrame({'PID': oh.PID.values, 'D': D_.where(~bad).values, 'M': M_.where(~bad).values, 'F': F_.where(~bad).values})
moh['DMFT'] = moh.D + moh.M + moh.F
moh['care_idx'] = (100 * moh.F / (moh.D + moh.F)).where((moh.D + moh.F) > 0)       # restorative care index F/(D+F), %
moh['m_brush'] = num(oh.DailyTeethBrushingQTY).map({1: 0, 2: 0, 6: 0, 3: 1, 4: 2, 5: 2}).values   # 0 <1/day, 1 once, 2 >=2/day
moh['m_floss'] = num(oh.DailyUsedDentalFlossQty).map({1: 0, 2: 1, 3: 2, 4: 2, 5: 2}).values
bo = num(oh.GumsBleedingWhenBrushing).where(lambda x: x.between(1, 4))
moh['m_bleed'] = (bo >= 2).astype(float).where(bo.notna()).values

an = read(M + 'اطلاعات پزشکی/Mother_Medical_Anthropometric.xls', ['WeightBeforCurrentPragnancy', 'Height'])
wt = num(an.WeightBeforCurrentPragnancy).where(lambda x: x.between(30, 180)); ht = num(an.Height).where(lambda x: x.between(120, 200))
anth = pd.DataFrame({'PID': an.PID.values, 'bmi': (wt / (ht / 100) ** 2).values})

pp = read(M + 'اطلاعات پزشکی/Mother_Medical_PreviousPregnancyHistory.xls', ['HavePergnantHistory', 'PregnancyQty'])
hp, pq = num(pp.HavePergnantHistory), num(pp.PregnancyQty)
prev = pq.where(hp.isin([1, 2])).where(~(hp == 2), 0)
par = pd.DataFrame({'PID': pp.PID.values, 'gravidity': (prev + 1).clip(upper=10).values})

ill = read(M + 'اطلاعات پزشکی/Mother_Medical_IllnessHistory.xls',
           ['DiabetesTreatedWithInsulinDiagnosedByDoctor', 'DiabetesWithoutInsulinTreatedDiagnosedByDoctor'])
dm = (num(ill.DiabetesTreatedWithInsulinDiagnosedByDoctor) == 1) | (num(ill.DiabetesWithoutInsulinTreatedDiagnosedByDoctor) == 1)
dia = pd.DataFrame({'PID': ill.PID.values, 'diabetes': dm.astype(float).where(ill.DiabetesTreatedWithInsulinDiagnosedByDoctor.notna()).values})

gb = read(M + 'اطلاعات عمومی/Mother_General_Base.xls', ['RuralLife'])
rur = pd.DataFrame({'PID': gb.PID.values, 'rural3': num(gb.RuralLife).map({2: 0, 3: 1, 1: 2}).values})

sm1 = read(T1 + 'پزشکی/Mother1st_Medical_ActiveSmoking.xls', ['DailySmoking'])
sh1 = read(T1 + 'پزشکی/Mother1st_Medical_InactiveSmoking.xls', ['SecondhandSmokeInCurrentPregnancy'])
tob = sm1.merge(sh1, on='PID', how='outer')
tob = pd.DataFrame({'PID': tob.PID.values,
                    'tobacco': ((num(tob.DailySmoking) == 1) | (num(tob.SecondhandSmokeInCurrentPregnancy) == 1)).astype(float)
                    .where(tob[['DailySmoking', 'SecondhandSmokeInCurrentPregnancy']].notna().any(axis=1)).values})

js = read(T1 + 'مواجهات/Mother1st_Exposure_JobStatus.xls', ['JobStatus'])
j = num(js.JobStatus)
emp = pd.DataFrame({'PID': js.PID.values, 'employed': np.where(j.between(1, 4), 1.0, np.where(j.isin([5, 6]), 0.0, np.nan))})

hs = read(T1 + 'پزشکی/Mother1st_Medical_HealthStatus.xls', ['RespectToDentistInCurrentPregnancy'])
dv = pd.DataFrame({'PID': hs.PID.values, 'dentvisit': num(hs.RespectToDentistInCurrentPregnancy).map({1: 1.0, 2: 0.0}).values})

ses = read('SES.xls', ['SES_Yazd', 'SES_ALL'])
ses = pd.DataFrame({'PID': ses.PID.values, 'ses_q5': num(ses.SES_Yazd).values, 'ses_q5_all': num(ses.SES_ALL).values})

# ============================================================ child: birth
nb = read(C + 'Newborn_NewbornInfo.xls')
if 'ISCancel' in nb: nb = nb[nb.ISCancel.astype(str) != '1']
birth = pd.DataFrame({'PID': nb.PID.values, 'sex': num(nb.NewBornGender).map({3: 0.0, 4: 1.0}).values,   # 1 = boy (code 4)
                      'bw': num(nb.NewBornWeightInAccouchement).where(lambda s: s.between(500, 6000)).values})
rc = read('نوزادان/پایه نوزاد/Newborn_BaseInfo_Reception.xls', ['AccouchementDate', 'LMPJDate'])
ga = [((jd(a) - jd(l)).days / 7) if jd(a) and jd(l) else np.nan for a, l in zip(rc.AccouchementDate, rc.LMPJDate)]
gab = pd.DataFrame({'PID': rc.PID.values, 'ga_birth': pd.Series(ga).where(lambda x: x.between(22, 45)).values})
cond = read('نوزادان/پایه نوزاد/Newborn_BaseInfo_ConditionsInOrBeforAccouchement (1).xls', ['Twain_Accouchement'])
tw = pd.DataFrame({'PID': cond.PID.values, 'twin': num(cond.Twain_Accouchement).map({1: 1.0, 2: 0.0}).values})

# ============================================================ child: 12 months
f1 = read(C + 'Newborn_Growth_12Months.xls')
def perday(p):
    w = f'{p}_InWeek' if f'{p}_InWeek' in f1 else f'{p}_Inweek'
    return num(f1[f'{p}_InDay']).fillna(num(f1[w]) / 7).fillna(num(f1[f'{p}_InMonth']) / 30).fillna(0)
t = pd.DataFrame({'PID': f1.PID.values})
t['sweets12_d'] = (perday('Used_Biscuit') + perday('Used_Cack') + perday('Used_Honey') + perday('Used_InDustrial_Fruit_Juice')).values
t['formula12'] = num(f1.NewBorn_Use_Milk_Powder).map({1: 1.0, 2: 0.0}).values
su = num(f1.Used_Milk_Powder_Sugar)
t['formula_sugar'] = np.where(t.formula12 == 1, (su >= 2).astype(float), np.where(t.formula12 == 0, 0.0, np.nan))
t.loc[(t.formula12 == 1).values & su.isna().values, 'formula_sugar'] = np.nan
t['excl_bf_m'] = num(f1.Newborn_Only_BreastFeeding_Months).where(lambda s: s <= 12).values
t['first_tooth_m'] = num(f1.NewBorn_First_Teeth_Age).where(lambda s: s.between(2, 18)).values
t['pacifier12'] = num(f1.NewBorn_Used_Pacifier_InPast_3Months).map({1: 1.0, 2: 0.0}).values
sl = num(f1.Howto_Sleep_With_BreastFeeding_InPast_3Months).where(lambda s: s.between(1, 5))
t['sleepfeed12_code'] = sl.values                                       # answer labels not in the exports (see report)
t['sleepfeed12'] = (sl <= 3).astype(float).where(sl.notna()).values     # codes 1-3 vs 4-5 (exploratory)

# ============================================================ child: 2-4 years
f2 = read(C + 'Newborn_Growth_24Months.xls', ['Qry24_Q16', 'Qry24_Q17'])
c2 = pd.DataFrame({'PID': f2.PID.values, 'brush2': num(f2.Qry24_Q17).map({1: 1.0, 2: 0.0}).values})
f3 = read(C + 'Newborn_Growth_36Months.xls', ['Qry36_Q17', 'Qry36_Q19', 'Cut_Breast_Milk_Age_Year', 'Cut_Breast_Milk_Age_Month',
                                              'Use_Milk_Powder_Bwtween_2_And_3'])
c3 = pd.DataFrame({'PID': f3.PID.values, 'brush3': num(f3.Qry36_Q17).map({1: 1.0, 2: 0.0}).values,
                   'visit3': num(f3.Qry36_Q19).map({1: 1.0, 2: 0.0}).values,
                   'formula_2to3': num(f3.Use_Milk_Powder_Bwtween_2_And_3).map({1: 1.0, 2: 0.0}).values})
by, bm = num(f3.Cut_Breast_Milk_Age_Year), num(f3.Cut_Breast_Milk_Age_Month)
c3['bf_dur_m'] = (by * 12 + bm.fillna(0)).where(by.notna()).where(lambda x: x <= 48).values
f4 = read(C + 'Newborn_Growth_48Months_2.xls', ['Qry48_Q50', 'Qry48_Q52'])
c4 = pd.DataFrame({'PID': f4.PID.values, 'brush4': num(f4.Qry48_Q50).map({1: 1.0, 2: 0.0}).values,
                   'visit4': num(f4.Qry48_Q52).map({1: 1.0, 2: 0.0}).values})

# ============================================================ child: 5 years (outcome)
f5 = read('نوزادان/Newborn_Growth_60Months (6).xls')
q15 = num(f5.Qry60_Q15); valid = q15.isin([1, 2]).values
o = pd.DataFrame({'PID': f5.PID.values, 'has_f5': 1})
for k, c in [('tx_ext', 'Qry60_Q16_PullTooth'), ('tx_fill', 'Qry60_Q16_FillingTeeth'), ('tx_endo', 'Qry60_Q16_EndodonticTherapy'),
             ('tx_seal', 'Qry60_Q16_FissureSealing'), ('tx_groove', 'Qry60_Q16_DentalGroove')]:
    o[k] = np.where(valid, (num(f5[c]) == 1).astype(float).values, np.nan)
o['visit5'] = np.where(valid, (q15 == 1).astype(float).values, np.nan)
o['ntx5'] = o[['tx_ext', 'tx_fill', 'tx_endo']].sum(axis=1).where(valid)          # 0-3 treatment types (main outcome)
o['ctx5'] = (o.ntx5 >= 1).astype(float).where(valid)
o['pulp5'] = ((o.tx_ext == 1) | (o.tx_endo == 1)).astype(float).where(valid)
# severity-ordered category: 0 none, 1 filling only, 2 pulp therapy or extraction
o['sev5'] = np.where(o.pulp5 == 1, 2, np.where(o.tx_fill == 1, 1, 0)).astype(float); o.loc[~valid, 'sev5'] = np.nan
o['brush5'] = num(f5.Qry60_Q12).map({1: 1.0, 2: 0.0}).values
o['floss5'] = num(f5.Qry60_Q13).map({1: 1.0, 2: 0.0}).values
o['f5_year'] = pd.to_datetime(f5.RegisterDate, errors='coerce').dt.year.values

# ============================================================ merge on mother PID
A = mo
for d_ in (se, moh, anth, par, dia, rur, tob, emp, dv, ses, birth, gab, tw, t, c2, c3, c4, o):
    A = A.merge(d_, on='PID', how='outer' if d_ is o else 'left')
A['has_f5'] = A.has_f5.fillna(0).astype(int)
A['valid5'] = A.ntx5.notna().astype(int)
A['born'] = A.PID.isin(birth.PID).astype(int)
A.to_csv(os.path.join(PROJ, 'data', 'child_analytic.csv'), index=False)

flow = {'Mothers in base form': int(len(mo)), 'Live births recorded': int(A.born.sum()),
        'Singleton births': int(((A.born == 1) & (A.twin.fillna(0) == 0)).sum()),
        'Children with a 5-year form': int(A.has_f5.sum()),
        'Valid dental-visit answer at 5 years': int(A.valid5.sum()),
        'Valid, singleton': int(((A.valid5 == 1) & (A.twin.fillna(0) == 0)).sum()),
        '5-year forms not linked to the base form': int((A.has_f5.eq(1) & A.age.isna() & A.center.isna()).sum())}
pd.Series(flow).to_csv(os.path.join(PROJ, 'results', 'flow.csv'), header=['n'])
print(pd.Series(flow).to_string())
V = A[A.valid5 == 1]
print('\nntx5 distribution:\n', V.ntx5.value_counts().sort_index().to_string())
print('\nsleepfeed12 codes:', V.sleepfeed12_code.value_counts().sort_index().to_dict())
print('\nmissing share among valid:')
print(V.drop(columns=['PID']).isna().mean().round(3).sort_values(ascending=False).to_string())
