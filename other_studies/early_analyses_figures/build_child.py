import pandas as pd, numpy as np, jdatetime, re
R = {k: pd.read_csv(f'raw/{k}.csv', dtype=str) for k in ['NB', 'RC', 'CD', 'SY', 'M3B', 'G2', 'G4', 'G6', 'G12', 'G24', 'G24b', 'G36', 'CX', 'SUP0', 'SUP1', 'SUP2', 'SUP3', 'A1', 'A3', 'IL', 'PP2', 'PP6']}
num = lambda s: pd.to_numeric(s.astype(str).str.replace(',', '.').str.strip(), errors='coerce')
def j2g(s):
    try:
        y, m, d = map(int, str(s).replace('-', '/').split('/')[:3])
        if y < 1300: return pd.NaT
        return pd.Timestamp(jdatetime.date(y, m, d).togregorian())
    except Exception: return pd.NaT
mom = pd.read_csv('../obj1/analytic.csv')  # maternal variables built for Objective 1
FLOW = {}

# ------------------------------------------------------------------ children (one row per child)
nb = R['NB'].copy(); nb['PID'] = nb.PID.astype(int); nb['RowID'] = nb.RowID.astype(int)
FLOW['Newborn records (live-birth registry file)'] = len(nb)
kids_per_mom = nb.groupby('PID').size()
cd = R['CD'].copy(); cd['PID'] = cd.PID.astype(int)
twin_m = set(cd.PID[cd.Twain_Accouchement == '1']) | set(kids_per_mom[kids_per_mom > 1].index) | set(nb.PID[nb.RowID > 1])
c = pd.DataFrame({'PID': nb.PID, 'RowID': nb.RowID})
c['sex_male'] = nb.NewBornGender.map({'4': 1, '3': 0})
c['vital'] = num(nb.NewBornVitalStatus)
bw = num(nb.NewBornWeightInAccouchement).where(lambda x: x.between(500, 6000))
bw2 = num(nb.NewBornWeight).where(lambda x: x.between(500, 6000))
c['bw'] = bw.fillna(bw2)
bl = num(nb.NewBornHeightInAccouchement).where(lambda x: x.between(35, 60)); c['blen'] = bl.fillna(num(nb.NewBornHeight).where(lambda x: x.between(35, 60)))
c['hc'] = num(nb.NewBornHeadCircumference).where(lambda x: x.between(25, 42))
ap = num(nb.ApgaFifthMinuts); c['apgar5'] = ap.where(ap <= 10)
c['anomaly_flag'] = (nb.ApparentAbnormalitiesInBewBornTime == '1').astype(int)
c['cancel'] = num(nb.ISCancel)
c['lmp'] = nb.LMPJDate.map(j2g)

# delivery (mother-level files)
rc = R['RC'].copy(); rc['PID'] = rc.PID.astype(int); rc['deliv_date'] = rc.AccouchementDate.map(j2g)
c = c.merge(rc[['PID', 'deliv_date']], on='PID', how='left')
cd['cesarean'] = num(cd.AccouchementType).map(lambda v: np.nan if pd.isna(v) or v == 0 else float(v == 7))
c = c.merge(cd[['PID', 'cesarean']], on='PID', how='left')
m3 = R['M3B'].copy(); m3['PID'] = m3.PID.astype(int); m3['preterm_rep'] = num(m3.has_Premature_Birth).map({1: 1.0, 2: 0.0}); m3['preterm_wk'] = num(m3.Premature_Birth_Week)
c = c.merge(m3[['PID', 'preterm_rep', 'preterm_wk']], on='PID', how='left')
lmp_m = mom[['PID']].copy()
c['ga_wk'] = (c.deliv_date - c.lmp).dt.days / 7
c.loc[~c.ga_wk.between(24, 44), 'ga_wk'] = np.nan
c['preterm'] = np.where(c.ga_wk.notna(), (c.ga_wk < 37).astype(float), c.preterm_rep)
c.loc[c.preterm_rep == 1, 'preterm'] = 1.0
c['lbw'] = (c.bw < 2500).astype(float).where(c.bw.notna())

# ------------------------------------------------------------------ infancy 2/4/6 months
def by_child(df):
    df = df.copy(); df['PID'] = df.PID.astype(int); df['RowID'] = num(df.RowID).fillna(1).astype(int)
    return df.drop_duplicates(['PID', 'RowID'])
for k, t in [('G2', 2), ('G4', 4), ('G6', 6)]:
    g = by_child(R[k]); w = num(g.NewBorn_Weight); w = w.where(w > 30, w * 1000)
    lo, hi = {2: (2500, 9000), 4: (3500, 11000), 6: (4000, 13000)}[t]
    g[f'w{t}'] = w.where(w.between(lo, hi))
    g[f'milk{t}'] = num(g.NewBorn_Milk_Type).where(lambda x: x.between(1, 4))
    g[f'underlying{t}'] = num(g.NewBorn_Has_Underlying_Disease).map({1: 1.0, 2: 0.0})
    g[f'thyroid_drug{t}'] = num(g.Use_Hypothyroidism_Drug)
    g[f'inf_vit{t}'] = num(g.Use_Vitamin); g[f'inf_iron{t}'] = num(g.Use_Iron)
    g[f'hosp{t}'] = num(g.NewBorn_Has_Hospitalization).map({1: 1.0, 2: 0.0})
    g[f'uname{t}'] = g.UnderlyingDiseaseName
    cols = [f'w{t}', f'milk{t}', f'underlying{t}', f'thyroid_drug{t}', f'inf_vit{t}', f'inf_iron{t}', f'hosp{t}', f'uname{t}']
    if t in (4, 6): g[f'otherfood{t}'] = num(g.NewBorn_Use_OtherFood).map({1: 1.0, 2: 0.0}); cols.append(f'otherfood{t}')
    c = c.merge(g[['PID', 'RowID'] + cols], on=['PID', 'RowID'], how='left')
c['in_g2'] = c.w2.notna() | c.milk2.notna()

# feeding pattern in first 6 months (proposal: exclusive breast / mixed / formula)
mk = c[['milk2', 'milk4', 'milk6']]
def pattern(r):
    v = [x for x in r if not pd.isna(x)]
    if not v: return np.nan
    if all(x == 1 for x in v): return 'exclusive breast milk'
    if all(x in (2, 4) for x in v): return 'formula only'
    return 'mixed'
c['feed6'] = mk.apply(pattern, axis=1)
c['any_formula6'] = c.feed6.map({'exclusive breast milk': 0.0, 'mixed': 1.0, 'formula only': 1.0})
c['wgain06'] = c.w6 - c.bw
c.loc[~c.wgain06.between(1000, 9000), 'wgain06'] = np.nan

# ------------------------------------------------------------------ 12 months
g = by_child(R['G12'])
g['teething'] = num(g.NewBorn_Teething).map({1: 1.0, 2: 0.0})
fta = num(g.NewBorn_First_Teeth_Age); g['first_tooth_raw'] = fta
g['first_tooth'] = fta.where(fta.between(3, 24))
tc = num(g.NewBorn_Teeth_Count)
g['teeth12'] = np.where(g.teething == 0, 0, tc.where(tc.between(1, 20)))
g.loc[g.teething.isna(), 'teeth12'] = np.nan
g['bf_12'] = num(g.NewBorn_BreastFeeding_In_LastYear).map({1: 1.0, 2: 0.0})
g['bf_stopped12'] = num(g.Used_Mother_Milk_Cut).map({1: 1.0, 2: 0.0})
_mo = num(g.NewBorn_Age_When_Cut_Mother_Milk_Months); _wk = num(g.NewBorn_Age_When_Cut_Mother_Milk_Weeks)
bm = _mo.where(_mo > 0, _wk / 4.35)  # questionnaire: age in months OR weeks
g['bf_stop_age12'] = bm.where((g.bf_stopped12 == 1) & (bm > 0) & (bm <= 13))
g['cf_start_cat'] = num(g.Mac_Food_For_NewBorn_StartAge).map({1: '<=4 months', 2: '<=4 months', 3: 'end of 5th month', 4: '>=end of 6th month', 5: '>=end of 6th month'})
cnt = lambda col: (num(g[col]) > 0).astype(float).where(num(g[col]).notna())
g['inf_vitAD12'] = ((num(g.Vit_A_D_Count) > 0) | (num(g.Vit_D_Count) > 0)).astype(float)
g['inf_iron12'] = ((num(g.Fe_Count) > 0) | (num(g.Multi_Vit_Fe_Count) > 0)).astype(float)
g['inf_mv12'] = (num(g.Multi_Vit_Count) > 0).astype(float)
g['inf_fluoride12'] = (num(g.Fluoride_Count) > 0).astype(float)
w12 = num(g.NewBorn_Weight); w12 = w12.where(w12 < 30, w12 / 1000); g['w12'] = w12.where(w12.between(5, 16))
g['chronic12'] = num(g.NewBorn_Has_Chronic_Disease).map({1: 1.0, 2: 0.0}); g['cname12'] = g.NewBorn_Chronic_Disease_Name
g['in_g12'] = True
c = c.merge(g[['PID', 'RowID', 'teething', 'first_tooth_raw', 'first_tooth', 'teeth12', 'bf_12', 'bf_stopped12', 'bf_stop_age12', 'cf_start_cat', 'inf_vitAD12', 'inf_iron12', 'inf_mv12', 'inf_fluoride12', 'w12', 'chronic12', 'cname12', 'in_g12']], on=['PID', 'RowID'], how='left')
c['in_g12'] = c.in_g12.fillna(False)

c['inf_vit06'] = (c[['inf_vit2', 'inf_vit4', 'inf_vit6']] == 1).any(axis=1).astype(float).where(c[['inf_vit2', 'inf_vit4', 'inf_vit6']].notna().any(axis=1))
c['inf_iron012'] = ((c[['inf_iron4', 'inf_iron6']] == 1).any(axis=1) | (c.inf_iron12 == 1)).astype(float).where(c[['inf_iron4', 'inf_iron6', 'inf_iron12']].notna().any(axis=1))
c['hosp06'] = (c[['hosp2', 'hosp4', 'hosp6']] == 1).any(axis=1).astype(float).where(c[['hosp2', 'hosp4', 'hosp6']].notna().any(axis=1))
# ------------------------------------------------------------------ 24 & 36 months
g = by_child(R['G24']); t = num(g.Qry24_Q16); g['teeth24'] = t.where(t.between(0, 20)); g['teeth24_raw'] = t
c = c.merge(g[['PID', 'RowID', 'teeth24', 'teeth24_raw']], on=['PID', 'RowID'], how='left')
g = by_child(R['G24b'])
cfm = num(g.Qry24_Q92_Years).fillna(0) * 12 + num(g.Qry24_Q92_Months).fillna(0) + num(g.Qry24_Q92_Weeks).fillna(0) / 4.35
g['cf_start_m24'] = cfm.where(cfm.between(1, 18))
c = c.merge(g[['PID', 'RowID', 'cf_start_m24']], on=['PID', 'RowID'], how='left')
g = by_child(R['G36']); t = num(g.Qry36_Q16); g['teeth36'] = t.where(t.between(0, 20)); g['teeth36_raw'] = t
bs = num(g.Cut_Breast_Milk_Age_Year).fillna(0) * 12 + num(g.Cut_Breast_Milk_Age_Month).fillna(0) + num(g.Cut_Breast_Milk_Age_Week).fillna(0) / 4.35
g['bf_stop_age36'] = bs.where(bs.between(0.5, 40))
c = c.merge(g[['PID', 'RowID', 'teeth36', 'teeth36_raw', 'bf_stop_age36']], on=['PID', 'RowID'], how='left')
# breastfeeding duration (months)
c['bf_dur'] = c.bf_stop_age12.where(c.bf_stopped12 == 1)
c['bf_dur'] = c.bf_dur.fillna(c.bf_stop_age36.where(c.bf_stopped12 == 0))
c.loc[(c.bf_12 == 0), 'bf_dur'] = c.loc[(c.bf_12 == 0), 'bf_dur'].fillna(0)
c['bf_dur_cat'] = pd.cut(c.bf_dur, [-0.1, 5.99, 11.99, 100], labels=['<6 months', '6-11 months', '>=12 months'])
c.loc[c.bf_dur_cat.isna() & (c.bf_stopped12 == 0), 'bf_dur_cat'] = '>=12 months'

# ------------------------------------------------------------------ maternal supplements (monthly grid, months -1..9)
GROUPS = {'vitD': ['DVit'], 'calcium': ['Calcium'], 'iron': ['Fe', 'Feroglobin'], 'folic': ['FolicAcid', 'Iodofolic'], 'multivit': ['Prenatal']}
sup = pd.DataFrame({'PID': mom.PID})
for k, gate, months in [('SUP1', 'UsedSupplementsBeforOrAfterPregnancy', ['In1MonthBeforLastperiod', 'InMonth1OfPregnancy', 'InMonth2OfPregnancy', 'InMonth3OfPregnancy']),
                        ('SUP2', 'UsedSupplementsFor2st', ['InMonth4OfPregnancy', 'InMonth5OfPregnancy', 'InMonth6OfPregnancy']),
                        ('SUP3', 'UsedSupplementsFor3st', ['InMonth7OfPregnancy', 'InMonth8OfPregnancy', 'InMonth9OfPregnancy'])]:
    s = R[k].copy(); s['PID'] = s.PID.astype(int); gt = num(s[gate])
    answered = gt.isin([1, 2])
    tri = k[-1]
    for gname, prefixes in GROUPS.items():
        for mth in months:
            vals = pd.concat([num(s[f'{p}UsedTime{mth}']) for p in prefixes if f'{p}UsedTime{mth}' in s], axis=1)
            anyuse = (vals.isin([1, 2, 3, 4])).any(axis=1).astype(float)
            regular = (vals.isin([1, 2])).any(axis=1).astype(float)
            anyuse[~answered] = np.nan; regular[~answered] = np.nan
            anyuse[gt == 2] = 0; regular[gt == 2] = 0
            mlab = 'm0' if 'Befor' in mth else 'm' + re.search(r'Month(\d)', mth).group(1)
            s[f'{gname}_{mlab}'] = anyuse; s[f'{gname}_{mlab}_reg'] = regular
    s[f'sup_answered_T{tri}'] = answered.astype(float)
    sup = sup.merge(s[['PID'] + [x for x in s.columns if re.match(r'(vitD|calcium|iron|folic|multivit)_m\d', x) or x.startswith('sup_answered')]], on='PID', how='left')
for gname in GROUPS:
    preg = [f'{gname}_m{i}' for i in range(1, 10)]
    M = sup[preg]
    sup[f'{gname}_any'] = (M == 1).any(axis=1).astype(float).where(M.notna().any(axis=1))
    sup[f'{gname}_months'] = (M == 1).sum(axis=1).where(M.notna().sum(axis=1) >= 7)   # need >=2 of 3 trimester forms
    sup[f'{gname}_T23'] = (sup[[f'{gname}_m{i}' for i in range(4, 10)]] == 1).any(axis=1).astype(float).where(sup[[f'{gname}_m{i}' for i in range(4, 10)]].notna().any(axis=1))
    sup[f'{gname}_T1'] = (sup[[f'{gname}_m{i}' for i in range(0, 4)]] == 1).any(axis=1).astype(float).where(sup[[f'{gname}_m{i}' for i in range(0, 4)]].notna().any(axis=1))
    sup[f'{gname}_regular'] = (sup[[f'{gname}_m{i}_reg' for i in range(1, 10)]] == 1).any(axis=1).astype(float).where(M.notna().any(axis=1))
    sup[f'{gname}_complete'] = M.notna().all(axis=1)
supcols = ['PID'] + [c_ for c_ in sup.columns if re.search(r'_(any|months|T23|T1|regular|complete)$', c_) or re.match(r'(vitD|calcium|iron|folic|multivit)_m\d$', c_) or c_.startswith('sup_answered')]
c = c.merge(sup[supcols], on='PID', how='left')

# ------------------------------------------------------------------ other maternal variables
il = R['IL'].copy(); il['PID'] = il.PID.astype(int)
il['m_hypothyroid'] = (num(il.HypothyroidismDiagnosedByDoctor) == 1).astype(float)
il['m_anemia'] = (num(il.AnemiaDiagnosedByDoctor) == 1).astype(float)
c = c.merge(il[['PID', 'm_hypothyroid', 'm_anemia']], on='PID', how='left')
a3 = R['A3'].copy(); a3['PID'] = a3.PID.astype(int); a3['w_T3'] = num(a3.Weight).where(lambda x: x.between(35, 180))
c = c.merge(a3[['PID', 'w_T3']], on='PID', how='left')
hs = pd.read_csv('../obj1/d.csv', dtype=str)
ghtn = pd.concat([pd.to_numeric(hs[f'{k}_PregnancyHypertentionInCurrentPregnancy'], errors='coerce') == 1 for k in ['H1', 'H2', 'H3']], axis=1).any(axis=1)
mx = pd.DataFrame({'PID': hs.PID.astype(int), 'ghtn': ghtn.astype(float)})
mcols = ['PID', 'center', 'age', 'educ', 'ses_index', 'bmi', 'prev_preg', 'tobacco', 'diabetes', 'gdm_any', 'herbal', 'water', 'DMFT', 'bleed']
c = c.merge(mom[mcols].rename(columns={'age': 'm_age', 'educ': 'm_educ', 'bmi': 'm_bmi', 'DMFT': 'm_DMFT', 'bleed': 'm_bleed', 'water': 'm_water', 'tobacco': 'm_tobacco'}), on='PID', how='left').merge(mx, on='PID', how='left')
wt0 = pd.to_numeric(hs.set_index(hs.PID.astype(int))['AN_WeightBeforCurrentPragnancy'], errors='coerce')
c['gwg'] = c.w_T3 - c.PID.map(wt0)
c.loc[~c.gwg.between(-15, 40), 'gwg'] = np.nan
c['any_diabetes'] = ((c.diabetes == 1) | (c.gdm_any == 1)).astype(float)

# ------------------------------------------------------------------ exclusions
txt = c[['uname2', 'uname4', 'uname6', 'cname12']].fillna('').agg(' '.join, axis=1)
bad_txt = txt.str.contains('تیروئید|شکاف کام|سندر|ژنتیک|هیدروسفال|اسپاینا|نقص لوله|داون')
nbc = nb.set_index(['PID', 'RowID']).ApparentAbnormalitiesComments.fillna('')
anom_txt = c.set_index(['PID', 'RowID']).index.map(lambda i: nbc.get(i, '')).to_series(index=c.index)
bad_anom = anom_txt.str.contains('سندر|ژنتیک|هیدروسفال|اسپاینا|نقص لوله|چانه کوچک|گوش')
c['ex_multiple'] = c.PID.isin(twin_m)
c['ex_death'] = c.vital.isin([2, 3])
c['ex_eruption_condition'] = bad_txt | bad_anom | (c[['thyroid_drug2', 'thyroid_drug4', 'thyroid_drug6']] == 1).any(axis=1)
FLOW['Excluded: multiple birth (twins/triplets)'] = int(c.ex_multiple.sum())
FLOW['Excluded: stillbirth/neonatal death'] = int((c.ex_death & ~c.ex_multiple).sum())
FLOW['Excluded: congenital hypothyroidism, craniofacial/genetic anomaly'] = int((c.ex_eruption_condition & ~c.ex_multiple & ~c.ex_death).sum())
c['eligible'] = ~(c.ex_multiple | c.ex_death | c.ex_eruption_condition)
FLOW['Eligible singleton live births'] = int(c.eligible.sum())
E = c[c.eligible].copy()
FLOW['   with 12-month questionnaire'] = int(E.in_g12.sum())
FLOW['   with valid teething answer at 12 months'] = int(E.teething.notna().sum())
FLOW['   with first-tooth age (3-24 months)'] = int(E.first_tooth.notna().sum())
FLOW['   first-tooth age outside 3-24 months (set missing)'] = int((E.first_tooth_raw.notna() & E.first_tooth.isna()).sum())
FLOW['   tooth count at 12 months'] = int(E.teeth12.notna().sum())
FLOW['   tooth count at 24 months'] = int(E.teeth24.notna().sum())
FLOW['   tooth count at 36 months'] = int(E.teeth36.notna().sum())
FLOW['   count >20 set missing (24m / 36m)'] = f"{int((E.teeth24_raw > 20).sum())} / {int((E.teeth36_raw > 20).sum())}"
FLOW['   with supplement data in all three trimesters'] = int(E.vitD_complete.fillna(False).sum())

# survival representation of age at first tooth (months)
E['erupted_by12'] = E.teething
E['t_lower'] = np.where(E.teething == 1, np.where(E.first_tooth.notna(), E.first_tooth - 0.5, 0), np.where(E.teething == 0, 12, np.nan))
E['t_upper'] = np.where(E.teething == 1, np.where(E.first_tooth.notna(), E.first_tooth + 0.5, 12), np.nan)
later = (E.teething == 0) & (E.teeth24 > 0)
E.loc[later, 't_upper'] = 24
E.loc[(E.teething == 0) & ~later, 't_upper'] = np.inf
E['t_event'] = np.where(E.teething == 1, E.first_tooth, np.where(E.teething == 0, 12, np.nan))  # for Cox: event time or censoring at 12
E['event'] = E.teething
E.to_csv('child_analytic.csv', index=False)
pd.Series(FLOW).to_csv('flow_child.csv')
print(pd.Series(FLOW).to_string())
v = ['first_tooth', 'teeth12', 'teeth24', 'teeth36', 'bw', 'ga_wk', 'blen', 'hc', 'wgain06', 'bf_dur', 'cf_start_m24', 'gwg', 'm_age', 'm_bmi', 'vitD_months', 'calcium_months']
print(E[v].describe().T.round(2))
for x in ['any_formula6','inf_vit06','inf_iron012','hosp06','sex_male', 'preterm', 'lbw', 'cesarean', 'feed6', 'bf_dur_cat', 'cf_start_cat', 'inf_vitAD12', 'inf_iron12', 'vitD_any', 'calcium_any', 'iron_any', 'folic_any', 'multivit_any', 'vitD_T23', 'm_hypothyroid', 'ghtn', 'any_diabetes', 'teething']:
    print(x, E[x].value_counts(dropna=False).to_dict())
