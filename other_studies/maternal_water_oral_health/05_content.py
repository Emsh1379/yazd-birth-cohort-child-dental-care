"""Objective 1 - Step 5: format results into report tables and key numbers (out/content.json) and an Excel workbook."""
import pandas as pd, numpy as np, json

R = pd.read_csv('out/results_all.csv'); META = json.load(open('out/results_meta.json'))
UPD = pd.read_csv('out/results_upgrades.csv'); FDRq = json.load(open('out/fdr.json'))
T1 = pd.read_csv('out/table1.csv').fillna(''); T2 = pd.read_csv('out/table2_outcomes.csv').fillna('')
DES = pd.read_csv('out/ses_center_descriptive.csv').fillna(''); INT = pd.read_csv('out/interactions.csv')
MCA = pd.read_csv('out/ses_mca_categories.csv'); MINFO = json.load(open('out/ses_mca_info.json'))
FLOW = pd.read_csv('out/flow.csv', index_col=0).iloc[:, 0]
df = pd.read_csv('out/analytic_obj1.csv')

def fp(p): return '<0.001' if p < 0.001 else f'{p:.3f}'
def ci(r, d=3): return f'{r.est:.{d}f} ({r.lo:.{d}f}–{r.hi:.{d}f})'
def get(section, oc, model=None, term='water'):
    s = R[(R.section == section) & (R.outcome == oc) & (R.term == term)]
    if model is not None: s = s[s.model == model]
    return s.iloc[0]
OCL = {'DMFT': 'DMFT (IRR)', 'D': 'Decayed, D (IRR)', 'M': 'Missing, M (IRR)', 'F': 'Filled, F (IRR)', 'bleed': 'Gum bleeding (OR)'}
tables = {}
tables['t1'] = {'header': list(T1.columns), 'rows': T1.astype(str).values.tolist()}
tables['t2'] = {'header': list(T2.columns), 'rows': T2.astype(str).values.tolist()}

# Table 3: SES and center - descriptive + adjusted effects
MODELS = ['Crude', 'Model 1: age, SES, center', 'Model 2: fully adjusted', 'Model 3: Model 2 + other beverages and sugar']
rows = []
for var, title, levels in [('ses_q5', 'SES (cohort index quintile)', ['Very low', 'Low', 'Intermediate', 'High', 'Very high']), ('center', 'Recruitment center', ['Center 1', 'Center 2', 'Center 3', 'Center 4'])]:
    rows.append([title, '', '', '', '', '', '', ''])
    d = DES[DES['var'] == var].set_index('level')
    for i, lev in enumerate(levels):
        if var == 'ses_q5':
            if i == 0: e_d = e_b = '1 (reference)'
            else:
                t = f'C(ses_q5, Treatment(1))[T.{i + 1}.0]'
                e_d = ci(get('D_ses_categories', 'DMFT', term=t), 2); e_b = ci(get('D_ses_categories', 'bleed', term=t), 2)
        else:
            if i == 0: e_d = e_b = '1 (reference)'
            else:
                t = f'C(center)[T.{i + 1}.0]'
                e_d = ci(get('D_ses_center_effects', 'DMFT', term=t), 2); e_b = ci(get('D_ses_center_effects', 'bleed', term=t), 2)
        r = d.loc[lev]
        rows.append(['   ' + lev, str(r.n), r.water, r.DMFT, f'{r.D} / {r.M} / {r.F}', e_d, r.bleed, e_b])
    r = d.loc['P value']; rows.append(['   P (unadjusted)', '', r.water, r.DMFT, '', '', r.bleed, ''])
for oc, lab in [('DMFT', 'DMFT'), ('bleed', 'bleeding')]:
    pass
lin_d = get('D_ses_center_effects', 'DMFT', 'Model 2', 'ses_q5'); lin_b = get('D_ses_center_effects', 'bleed', 'Model 2', 'ses_q5')
ov_d = get('D_ses_overall', 'DMFT', term='SES (4 df Wald)'); ov_b = get('D_ses_overall', 'bleed', term='SES (4 df Wald)')
rows.append(['SES overall, i.SES (4 df pooled Wald test)', '', '', '', '', f'p {fp(ov_d.p)}', '', f'p {fp(ov_b.p)}'])
rows.append([f'SES as linear term (c.SES), per quintile', '', '', '', '', ci(lin_d, 3) + f', p {fp(lin_d.p)}', '', ci(lin_b, 3) + f', p {fp(lin_b.p)}'])
tables['t3'] = {'header': ['Group', 'n', 'Water, median (IQR)', 'DMFT, mean (SD)', 'D / M / F, means', 'Adjusted IRR for DMFT (95% CI)', 'Gum bleeding, n (%)', 'Adjusted OR for bleeding (95% CI)'], 'rows': rows}

# Table 3b: SES / center effects on components (Model 2)
rows = []
for t, lab in [('ses_q5', 'SES, per quintile (c.SES)'), ('C(center)[T.2.0]', 'Center 2 vs 1'), ('C(center)[T.3.0]', 'Center 3 vs 1'), ('C(center)[T.4.0]', 'Center 4 vs 1')]:
    row = [lab]
    for oc in ['DMFT', 'D', 'M', 'F', 'bleed']:
        r = get('D_ses_center_effects', oc, 'Model 2', t); row.append(ci(r, 2) + ('*' if r.p < 0.05 else ''))
    rows.append(row)
tables['t3b'] = {'header': ['Term (Model 2)', 'DMFT', 'Decayed', 'Missing', 'Filled', 'Gum bleeding (OR)'], 'rows': rows}

# Table 4: main models water per glass/day
rows = []
for oc in ['DMFT', 'D', 'M', 'F', 'bleed']:
    row = [OCL[oc]]
    for m in MODELS:
        r = get('A_main', oc, m); row += [ci(r), fp(r.p)]
    row.append('primary' if oc == 'DMFT' else fp(FDRq[oc]))
    rows.append(row)
tables['t4'] = {'header': ['Outcome', 'Crude', 'P', 'Model 1', 'P', 'Model 2', 'P', 'Model 3', 'P', 'q (FDR), Model 2'], 'rows': rows}

# Table 4b: quartiles
rows = []
for oc in ['DMFT', 'D', 'M', 'F', 'bleed']:
    for m in ['Crude', 'Model 2: fully adjusted']:
        s = R[(R.section == 'B_quartile') & (R.outcome == oc) & (R.model == m)].set_index('term')
        rows.append([f'{OCL[oc]} – {m.split(":")[0]}', '1 (reference)', *[ci(s.loc[q], 2) for q in ['Q2', 'Q3', 'Q4']], fp(s.p_trend.iloc[0])])
Q = json.load(open('out/qlab.json'))['qlab']
tables['t4b'] = {'header': ['Outcome – model', *Q, 'P-trend'], 'rows': rows}

# Table 5: water and other beverages
rows = []
TL = [('water', 'Plain water, per glass/day'), ('tea_gl', 'Tea, per glass/day'), ('ssb_gl', 'Sugar-sweetened beverages, per glass/day'), ('soda_gl', '   Soft/malt drinks'),
      ('juice_gl', '   Fruit juice'), ('milk_gl', 'Milk, per glass/day'), ('doogh_gl', 'Doogh, per glass/day'), ('sugar25', 'Total sugar, per 25 g/day')]
for t, lab in TL:
    row = [lab]
    for oc in ['DMFT', 'D', 'M', 'F', 'bleed']:
        mdl = 'Model 3b (soft drinks and juice separately)' if t in ('soda_gl', 'juice_gl') else 'Model 3 (mutually adjusted)'
        r = get('C_beverages_mutual', oc, mdl, t); row.append(ci(r, 2) + ('*' if r.p < 0.05 else ''))
    rows.append(row)
rows.append(['Fluid-volume models (Model 2)', '', '', '', '', ''])
for lab in ['Plain water', 'Other drinks (tea, SSB, milk, doogh)', 'Total fluid (water + other drinks)']:
    row = ['   ' + lab + ', per glass/day']
    for oc in ['DMFT', 'D', 'M', 'F', 'bleed']:
        r = R[(R.section == 'C_plain_vs_total') & (R.outcome == oc) & (R.term == lab)].iloc[0]; row.append(ci(r, 3) + ('*' if r.p < 0.05 else ''))
    rows.append(row)
tables['t5'] = {'header': ['Beverage (mutually adjusted, Model 3)', 'DMFT', 'Decayed', 'Missing', 'Filled', 'Gum bleeding (OR)'], 'rows': rows}

# Table 6: effect modification
rows = []
for oc in ['DMFT', 'bleed']:
    ii = INT[INT.outcome == oc].set_index('modifier').p_int
    rows.append([OCL[oc], '', ''])
    rows.append(['   SES quintile', '', f'{fp(ii.iloc[1])} (i.SES); {fp(ii.iloc[0])} (c.SES)'])
    for lab in ['Very low', 'Low', 'Intermediate', 'High', 'Very high']:
        r = get('D_stratified', oc, 'SES ' + lab); rows.append(['      ' + lab, ci(r), ''])
    rows.append(['   Recruitment center', '', fp(ii.iloc[2])])
    for k in (1, 2, 3, 4):
        r = get('D_stratified', oc, f'Center {k}'); rows.append([f'      Center {k}', ci(r), ''])
tables['t6'] = {'header': ['Outcome / stratum', 'Water per glass/day, IRR or OR (95% CI)', 'P-interaction'], 'rows': rows}

# Table 7: sensitivity
S = R[R.section == 'F_sensitivity']
labs = list(dict.fromkeys(S.model))
rows = []
for m in labs:
    d = S[(S.model == m) & (S.outcome == 'DMFT')]; b = S[(S.model == m) & (S.outcome == 'bleed')]
    rows.append([m, (ci(d.iloc[0]) if len(d) else '—'), (fp(d.iloc[0].p) if len(d) else ''), (str(int(d.iloc[0].n)) if len(d) else ''),
                 (ci(b.iloc[0]) if len(b) else '—'), (fp(b.iloc[0].p) if len(b) else ''), (str(int(b.iloc[0].n)) if len(b) else '')])
tables['t7'] = {'header': ['Analysis', 'DMFT IRR (95% CI)', 'P', 'n', 'Gum bleeding OR (95% CI)', 'P', 'n'], 'rows': rows}

# Appendix table: MCA categories
rows = []
for it in MCA.item.unique():
    s = MCA[MCA.item == it].sort_values('coord_dim1')
    for _, r in s.iterrows():
        rows.append([it, r.category.split(': ')[1], f'{int(r.n)} ({100 * r.mass * MINFO["n_items"]:.1f})', f'{r.coord_dim1:.3f}', f'{r.weight_std_coord:.3f}', f'{r.contribution_pct:.1f}'])
tables['tA'] = {'header': ['SES item', 'Category', 'n (%)', 'Principal coordinate g(j)', 'Weight a(j) = g(j)/σ1', 'Contribution (%)'], 'rows': rows}

# SES index by quintile (range of the MCA score)
SQ = pd.read_csv('out/ses_quintile_index.csv'); QL = ['Very low', 'Low', 'Intermediate', 'High', 'Very high']
cps = MINFO['cutpoints']; rows = []
for i, r in SQ.iterrows():
    rule = f'SES ≤ {cps[0]:.3f}' if i == 0 else (f'SES > {cps[3]:.3f}' if i == 4 else f'{cps[i - 1]:.3f} < SES ≤ {cps[i]:.3f}')
    rows.append([f'{i + 1} – {QL[i]}', str(int(r['count'])), rule, f"{r['min']:.3f} to {r['max']:.3f}", f"{r['mean']:.3f} ({r['std']:.3f})"])
tables['tS'] = {'header': ['SES quintile', 'n', 'Classification rule', 'Observed score range', 'Mean (SD) score'], 'rows': rows}

# SES profile by quintile (validation of the index)
PR = pd.read_csv('out/ses_profile_by_quintile.csv'); rows = []
SHOW = [('Education', ['Illiterate/primary', 'Middle school', 'Bachelor', 'Postgraduate']), ('Monthly income', ['<1 M toman', '3-5 M', '>5 M']),
        ('Car price', ['No car', '>=40 M']), ('Home area', ['<90 m2', '>=150 m2']), ('Food affordability', ['Difficult', 'No difficulty']),
        ('Dishwasher', ['yes']), ('Computer/laptop', ['yes']), ('Internet access', ['yes'])]
for it, cats in SHOW:
    for c_ in cats:
        r = PR[(PR.item == it) & (PR.category == c_)].iloc[0]
        rows.append([f'{it}: {c_}', *[f'{r[f"q{q}"]:.1f}' for q in range(1, 6)]])
tables['tP'] = {'header': ['Category (% of women)', *[f'Q{q} {QL[q - 1].lower()}' for q in range(1, 6)]], 'rows': rows}

# Worked example (hypothetical woman, not a study participant)
EX = [('Education', 'High school'), ('Monthly income', '1-3 M'), ('Home tenure', 'Rent/mortgage'), ('Bedrooms', '2'), ('Home area', '90-119 m2'),
      ('Car price', '<20 M'), ('Freezer', 'yes'), ('Washing machine', 'yes'), ('Dishwasher', 'no'), ('Microwave', 'no'), ('Vacuum cleaner', 'yes'),
      ('Television', 'yes'), ('Computer/laptop', 'yes'), ('Motorcycle', 'no'), ('Internet access', 'no'), ('Food affordability', 'Slightly difficult'),
      ('Bill payment', 'On time'), ('Insurance', 'Social security')]
W = MCA.set_index('category').weight_std_coord; rows = []; tot = 0.0
for it, c_ in EX:
    w = float(W[f'{it}: {c_}']); tot += w; rows.append([it, c_, f'{w:+.3f}'])
ex_score = tot / MINFO['n_items']; ex_q = 1 + sum(ex_score > c for c in cps)
rows.append(['Sum of the 18 weights', '', f'{tot:+.3f}'])
rows.append([f'SES score = sum / {MINFO["n_items"]}', '', f'{ex_score:+.3f}'])
rows.append(['SES quintile', '', f'{ex_q} ({QL[ex_q - 1].lower()})'])
tables['tEx'] = {'header': ['SES item', "Woman's answer", 'Weight a(j)'], 'rows': rows}

# Missing data
MT = json.load(open('out/missing_tests.json')); MB = pd.read_csv('out/missing_by_variable.csv', index_col=0); MC = pd.read_csv('out/missing_compare.csv')
VL = {'dentvisit': 'Dental visit in the current pregnancy', 'nausea': 'Severe nausea/vomiting (sensitivity only)', 'rural3': 'Rural residence (sensitivity only)',
      'purifier': 'Home water purifier (effect modifier, not imputed)', 'leisure_pa': 'Leisure-time activity (negative control, not imputed)', 'ses_q5': 'SES (cohort index quintile)', 'bmi': 'Pre-pregnancy BMI', 'gravidity': 'Gravidity', 'tobacco': 'Tobacco / second-hand smoke', 'brush': 'Tooth-brushing',
      'floss': 'Dental floss', 'herbal': 'Herbal intake', 'tea_gl': 'Tea (FFQ)', 'ssb_gl': 'SSB (FFQ)', 'milk_gl': 'Milk (FFQ)', 'doogh_gl': 'Doogh (FFQ)', 'sugar25': 'Total sugar (FFQ)'}
rows = [[VL[v], f'{int(r.n_missing)} ({r.pct_missing:.1f})'] for v, r in MB.iterrows()]
rows.append(['Age, recruitment center, diabetes, water, DMFT', '0 (0.0)'])
tables['tMv'] = {'header': ['Variable (DMFT analytic sample)', 'Missing, n (%)'], 'rows': rows}
rows = [[r.variable, r.complete, r.incomplete, fp(r.p)] for _, r in MC.iterrows()]
tables['tMc'] = {'header': ['Characteristic, mean (SD) or %', f'Complete Model 2 covariates (n = {MT["n_complete"]:,})', f'≥ 1 covariate missing (n = {MT["n_incomplete"]:,})', 'P'], 'rows': rows}

# Change-in-estimate
CS = pd.read_csv('out/cie_steps.csv'); rows = []
for oc in ['DMFT', 'bleed']:
    rows.append([OCL[oc], '', '', ''])
    for _, r in CS[CS.outcome == oc].iterrows():
        rows.append([f'   Step {int(r.step)}', r.variable.replace('ses_q5', 'SES (i.SES)'), f'{r.change_pct:.2f}', r.action])
    ce = R[(R.section == 'A_cie') & (R.outcome == oc)].iloc[0]; m2_ = get('A_main', oc, 'Model 2: fully adjusted')
    rows.append(['   Final model', ce.model.replace('Change-in-estimate model: ', '').replace('ses_q5', 'SES (i.SES)'), ci(ce), f'p {fp(ce.p)} (Model 2: {ci(m2_)})'])
tables['tCIE'] = {'header': ['Outcome / step', 'Covariate tested for removal', '% change in water coefficient', 'Decision'], 'rows': rows}

# Predicted margins
MR = pd.read_csv('out/margins.csv')
def mcell(r, d):
    return f'{r.pred:.{d}f} ({r.pred_lo:.{d}f}–{r.pred_hi:.{d}f})'
def ccell(r, d):
    return '0 (reference)' if pd.isna(r.contrast) else f'{r.contrast:+.{d}f} ({r.c_lo:+.{d}f} to {r.c_hi:+.{d}f})'
for by, key, levels in [('water', 'tMw', [f'{v} glasses/day' for v in (1, 2, 3, 4, 6, 8)]), ('ses', 'tMs', QL)]:
    rows = []
    for oc, lab, d in [('DMFT', 'DMFT', 2), ('D', 'Decayed (D)', 2), ('M', 'Missing (M)', 2), ('F', 'Filled (F)', 2), ('bleed', 'Gum bleeding, %', 1)]:
        rows.append([lab, '', ''])
        for lev in levels:
            r = MR[(MR.outcome == oc) & (MR.by == by) & (MR.scenario == lev)].iloc[0]
            rows.append(['   ' + lev.replace('1 glasses', '1 glass'), mcell(r, d), ccell(r, d)])
    ref = '1 glass/day' if by == 'water' else 'very low SES'
    tables[key] = {'header': ['Outcome / level', 'Predicted mean or % (95% CI)', f'Difference vs {ref} (95% CI)'], 'rows': rows}
# ---- reviewer-check tables
def u(section, oc, model=None, term=None):
    x = UPD[(UPD.section == section) & (UPD.outcome == oc)]
    if model is not None: x = x[x.model == model]
    if term is not None: x = x[x.term == term]
    return x.iloc[0]
rows = []
for _, r in UPD[UPD.section == 'J_ordinal'].iterrows():
    rows.append([r.model, ci(r), fp(r.p), str(int(r.n))])
tables['tOrd'] = {'header': ['Model for gum bleeding (4 levels: never/rarely, sometimes, often, almost always)', 'OR per glass/day (95% CI)', 'P', 'n'], 'rows': rows}
rows = []
for oc, lab in [('D', 'Decayed teeth (D)'), ('M', 'Missing teeth (M)'), ('F', 'Filled teeth (F)')]:
    a_ = UPD[(UPD.section == 'J_hurdle') & (UPD.outcome == oc)]
    std = get('A_main', oc, 'Model 2: fully adjusted')
    rows.append([lab, f'{int(a_.iloc[0].n_pos)} ({100 * a_.iloc[0].n_pos / a_.iloc[0].n:.1f})', ci(a_.iloc[0]) + f', p {fp(a_.iloc[0].p)}', ci(a_.iloc[1]) + f', p {fp(a_.iloc[1].p)}', ci(std)])
tables['tHur'] = {'header': ['Outcome', 'Women with ≥ 1, n (%)', 'Part 1: any (OR per glass/day)', 'Part 2: number if ≥ 1 (IRR per glass/day)', 'One-part negative binomial (IRR)'], 'rows': rows}
MODL = {'purifier': ('Home water purifier', {0: 'None', 1: 'Any purifier'}), 'purifier3': ('Type of home water purifier', {0: 'None', 1: 'Refrigerator filter only', 2: 'Purification device'}),
        'nontap': ('Main drinking-water source', {0: 'Piped (tap) water', 1: 'Bottled, well, spring or tanker'})}
rows = []
for oc in ['DMFT', 'F', 'D', 'bleed']:
    rows.append([OCL[oc], '', '', ''])
    for mod, (title, labs) in MODL.items():
        x = UPD[(UPD.section == 'J_modifier') & (UPD.outcome == oc) & UPD.model.str.startswith(mod + '=')]
        rows.append(['   ' + title, '', '', fp(x.p_int.iloc[0])])
        for _, r in x.iterrows():
            rows.append(['      ' + labs[int(float(r.model.split('=')[1]))], str(int(r.n)), ci(r), ''])
tables['tMod'] = {'header': ['Outcome / modifier', 'n', 'Water per glass/day, IRR or OR (95% CI)', 'P-interaction'], 'rows': rows}
rows = []
for oc in ['DMFT', 'D', 'M', 'F', 'bleed']:
    w_ = u('J_negctrl', oc, term='water'); a_ = u('J_negctrl', oc, 'Leisure-time activity, adjusted for Model 2'); b_ = u('J_negctrl', oc, 'Leisure-time activity, adjusted for Model 2 + water')
    rows.append([OCL[oc], str(int(w_.n)), ci(w_) + f', p {fp(w_.p)}', ci(a_) + f', p {fp(a_.p)}', ci(b_) + f', p {fp(b_.p)}'])
lw = u('J_negctrl', 'leisure_pa')
tables['tNeg'] = {'header': ['Outcome', 'n', 'Water, per glass/day', 'Leisure-time activity (yes vs no)', 'Leisure-time activity + water in model'], 'rows': rows}
rows = []
for oc in ['DMFT', 'D', 'M', 'F', 'bleed']:
    x = UPD[(UPD.section == 'J_volume') & (UPD.outcome == oc)]
    rows.append([OCL[oc], *[ci(x[x.model == m].iloc[0]) for m in ['per glass (240 ml)', 'per 250 ml', 'per 1 litre']],
                 ci(x[x.term == 'meets_efsa'].iloc[0]) + f', p {fp(x[x.term == "meets_efsa"].iloc[0].p)}'])
tables['tVol'] = {'header': ['Outcome', 'Per glass (240 ml)', 'Per 250 ml', 'Per 1 litre', 'Total fluid ≥ 1.84 L/day vs less'], 'rows': rows}

def mk(oc, by, lev):
    return MR[(MR.outcome == oc) & (MR.by == by) & (MR.scenario == lev)].iloc[0]


# Table: recruitment centers - enrolment period and delivery hospitals (to identify the centers)
import jdatetime
raw = pd.read_csv('data/raw_obj1.csv', dtype=str)
raw['c'] = raw.B_CenterName.str.extract(r'(\d)')[0].astype(int)
def g(jd):
    y, m, d_ = [int(x) for x in jd.replace('-', '/').split('/')[:3]]
    return jdatetime.date(y, m, d_).togregorian()
CH = pd.read_csv('data/center_delivery_hospital_counts.csv', index_col=0)
CH.columns = [int(c) for c in CH.columns]
rows = []
for c in (1, 2, 3, 4):
    dts = raw[raw.c == c].B_AgreementSignJDate.sort_values()
    dts = dts[dts.str[:4].astype(int) >= 1395]                                  # drop 2 clearly mis-typed dates
    lo, hi = dts.iloc[int(0.01 * len(dts))], dts.iloc[int(0.99 * len(dts)) - 1]
    period = f'{lo[:7]} to {hi[:7]} ({g(lo):%b %Y} – {g(hi):%b %Y})'
    col = CH[c].drop(['Not recorded']); rec = int(col.sum())
    top = col.drop('Other', errors='ignore').sort_values(ascending=False).head(3)
    tops = '; '.join(f'{h} {100 * v / rec:.0f}%' for h, v in top.items())
    lead = top.index[0]; share = top.iloc[0] / rec
    ident = (f'{lead} Hospital' if share >= 0.75 else (f'probably {lead} Hospital' if share >= 0.5 else 'not identifiable from the data (mixed)'))
    rows.append([f'Center {c}', str(int((raw.c == c).sum())), period, f'{rec} of {int(CH[c].sum())}', tops, ident])
tables['tC'] = {'header': ['Recruitment center', 'Women enrolled', 'Enrolment period (Jalali; Gregorian)', 'Delivery hospital recorded', 'Most frequent delivery hospitals (% of recorded)', 'Likely identity'], 'rows': rows}

# ------------------------------------------------------------------ key numbers
K = {}
m2 = lambda oc: get('A_main', oc, 'Model 2: fully adjusted'); m3 = lambda oc: get('A_main', oc, 'Model 3: Model 2 + other beverages and sugar')
cr = lambda oc: get('A_main', oc, 'Crude')
for oc in ['DMFT', 'D', 'M', 'F', 'bleed']:
    K[f'{oc}_m2'] = ci(m2(oc)); K[f'{oc}_m2_p'] = fp(m2(oc).p); K[f'{oc}_m3'] = ci(m3(oc)); K[f'{oc}_m3_p'] = fp(m3(oc).p)
    K[f'{oc}_cr'] = ci(cr(oc)); K[f'{oc}_cr_p'] = fp(cr(oc).p)
    K[f'{oc}_pct'] = f'{100 * (1 - m2(oc).est):.1f}'
    K[f'{oc}_att'] = f'{100 * (m2(oc).b - m3(oc).b) / m2(oc).b:.0f}' if m2(oc).b != 0 else ''
for oc in ['DMFT', 'bleed']:
    s = R[(R.section == 'B_quartile') & (R.outcome == oc) & (R.model == 'Model 2: fully adjusted')].set_index('term')
    K[f'{oc}_q4'] = ci(s.loc['Q4'], 2); K[f'{oc}_ptr'] = fp(s.p_trend.iloc[0])
    K[f'{oc}_nl'] = fp(META['NL'][oc]); K[f'{oc}_ev'] = f"{META['EV'][oc]['point']:.2f}"; K[f'{oc}_evci'] = f"{META['EV'][oc]['ci']:.2f}"
    ii = INT[INT.outcome == oc].set_index('modifier').p_int; K[f'{oc}_pint_ses'] = fp(ii.iloc[0]); K[f'{oc}_pint_sesi'] = fp(ii.iloc[1]); K[f'{oc}_pint_cen'] = fp(ii.iloc[2])
    cc = get('F_sensitivity', oc, 'Complete-case analysis'); K[f'{oc}_cc'] = ci(cc); K[f'{oc}_cc_p'] = fp(cc.p); K[f'{oc}_cc_n'] = int(cc.n)
    K[f'{oc}_n'] = int(m2(oc).n)
for t in ['tea_gl', 'ssb_gl', 'milk_gl', 'doogh_gl', 'sugar25']:
    for oc in ['DMFT', 'D', 'F', 'bleed']:
        r = get('C_beverages_mutual', oc, 'Model 3 (mutually adjusted)', t); K[f'{t}_{oc}'] = ci(r, 2); K[f'{t}_{oc}_p'] = fp(r.p)
for lab, key in [('Plain water', 'plain'), ('Other drinks (tea, SSB, milk, doogh)', 'other'), ('Total fluid (water + other drinks)', 'total')]:
    for oc in ['DMFT', 'bleed']:
        r = R[(R.section == 'C_plain_vs_total') & (R.outcome == oc) & (R.term == lab)].iloc[0]; K[f'{key}_{oc}'] = ci(r); K[f'{key}_{oc}_p'] = fp(r.p)
for oc in ['DMFT', 'D', 'M', 'F', 'bleed']:
    r = get('D_ses_center_effects', oc, 'Model 2', 'ses_q5'); K[f'ses_{oc}'] = ci(r); K[f'ses_{oc}_p'] = fp(r.p)
sens = R[(R.section == 'F_sensitivity') & (R.outcome == 'DMFT')]
K['sens_dmft_min'] = f'{sens.est.min():.3f}'; K['sens_dmft_max'] = f'{sens.est.max():.3f}'
A = df[df.water.notna() & df.DMFT.notna()]; B = df[df.water.notna() & df.bleed.notna()]
K.update(dict(n_total=int(FLOW.iloc[0]), n_dmft=len(A), n_bleed=len(B), ga_med=f'{A.ga_enrol.median():.1f}', ga_lt14=f'{100 * (A.ga_enrol < 14).mean():.0f}',
              water_med=f'{A.water.median():.2f}', water_iqr=f'{A.water.quantile(.25):.2f}–{A.water.quantile(.75):.2f}',
              dmft_mean=f'{A.DMFT.mean():.1f}', dmft_sd=f'{A.DMFT.std():.1f}', D=f'{A.D.mean():.1f}', M=f'{A.M.mean():.1f}', F=f'{A.F.mean():.1f}',
              bleed_pct=f'{100 * B.bleed.mean():.1f}', M_imp=META['M'], mca_items=MINFO['n_items'], mca_n=MINFO['n_complete'],
              mca_raw=f"{MINFO['dim1_raw_inertia_pct']:.1f}", mca_benz=f"{MINFO['dim1_benzecri_pct']:.1f}",
              ses_missing=int(A.ses_q5.isna().sum()), tob_missing=f'{100 * A.tobacco.isna().mean():.0f}',
              dmft_q1=f"{A[A.water_q == 1].DMFT.mean():.1f}", dmft_q4=f"{A[A.water_q == 4].DMFT.mean():.1f}"))
ab = df[df.water.notna() & df.DMFT.notna()]
K.update(dict(dv_n=int((ab.dentvisit == 1).sum()), dv_obs=int(ab.dentvisit.notna().sum()), dv_pct=f"{100 * ab.dentvisit.mean():.1f}",
              pur_n=int((ab.purifier == 1).sum()), pur_obs=int(ab.purifier.notna().sum()), pur_dev=int((ab.purifier3 == 2).sum()), pur_fr=int((ab.purifier3 == 1).sum()),
              tap_pct=f"{100 * (ab.wsource == 0).mean() / ab.wsource.notna().mean():.1f}", lpa_pct=f"{100 * ab.leisure_pa.mean():.1f}", lpa_obs=int(ab.leisure_pa.notna().sum()),
              efsa_pct=f"{100 * ab.meets_efsa.mean():.1f}", fluid_L=f"{ab.total_fluid_L.median():.2f}", water_L=f"{ab.water_L.median():.2f}"))
prev_m2 = get('F_sensitivity', 'DMFT', 'Without dental visit (previous Model 2)'); K['DMFT_nodv'] = ci(prev_m2)
K['bleed_nodv'] = ci(get('F_sensitivity', 'bleed', 'Without dental visit (previous Model 2)'))
for lab, key in [('+ severe nausea/vomiting in pregnancy', 'naus'), ('+ rural residence', 'rur'), ('+ nausea/vomiting and rural residence', 'nr')]:
    K[f'DMFT_{key}'] = ci(get('F_sensitivity', 'DMFT', lab)); K[f'bleed_{key}'] = ci(get('F_sensitivity', 'bleed', lab))
dvD = get('D_ses_center_effects', 'DMFT', 'Model 2', 'ses_q5')
for oc in ['D', 'M', 'F', 'bleed']:
    K[f'q_{oc}'] = fp(FDRq[oc])
o_ = u('J_ordinal', 'bleed_ord', 'Ordinal logistic (proportional odds), Model 2'); K['ord_bleed'] = ci(o_); K['ord_bleed_p'] = fp(o_.p)
for cut, lab in [(2, '≥ sometimes vs never/rarely'), (3, '≥ often vs less'), (4, 'almost always vs less')]:
    r_ = u('J_ordinal', 'bleed_ord', f'Binary logistic: {lab}'); K[f'cut{cut}'] = ci(r_); K[f'cut{cut}_p'] = fp(r_.p)
for oc in ['D', 'M', 'F']:
    a_ = UPD[(UPD.section == 'J_hurdle') & (UPD.outcome == oc)]
    K[f'h1_{oc}'] = ci(a_.iloc[0]); K[f'h1_{oc}_p'] = fp(a_.iloc[0].p); K[f'h2_{oc}'] = ci(a_.iloc[1]); K[f'h2_{oc}_p'] = fp(a_.iloc[1].p)
for oc in ['DMFT', 'F', 'D', 'bleed']:
    for mod in ['purifier', 'purifier3', 'nontap']:
        x = UPD[(UPD.section == 'J_modifier') & (UPD.outcome == oc) & UPD.model.str.startswith(mod + '=')]
        K[f'pint_{mod}_{oc}'] = fp(x.p_int.iloc[0])
        for _, r in x.iterrows(): K[f'{mod}{r.model.split("=")[1]}_{oc}'] = ci(r)
for oc in ['DMFT', 'D', 'M', 'F', 'bleed']:
    b_ = u('J_negctrl', oc, 'Leisure-time activity, adjusted for Model 2 + water'); K[f'nc_{oc}'] = ci(b_); K[f'nc_{oc}_p'] = fp(b_.p)
    K[f'efsa_{oc}'] = ci(UPD[(UPD.section == 'J_volume') & (UPD.outcome == oc) & (UPD.term == 'meets_efsa')].iloc[0])
    K[f'L_{oc}'] = ci(u('J_volume', oc, 'per 1 litre')); K[f'ml250_{oc}'] = ci(u('J_volume', oc, 'per 250 ml'))
K['nc_water_or'] = ci(lw); K['nc_water_p'] = fp(lw.p)
K.update(dict(mca_J=MINFO['n_categories'], mca_sigma=f"{MINFO['sigma1']:.4f}", mca_lambda=f"{MINFO['lambda1']:.4f}", mca_tot=f"{MINFO['total_inertia']:.3f}",
              mca_ndim=MINFO['n_dims_above_1_over_Q'], mca_raw2=f"{MINFO['dim2_raw_inertia_pct']:.1f}", mca_benz2=f"{MINFO['dim2_benzecri_pct']:.1f}",
              mca_lstar=f"{MINFO['lambda1_benzecri']:.4f}", mca_sd=f"{MINFO['score_sd']:.3f}", mca_min=f"{MINFO['score_min']:.3f}", mca_max=f"{MINFO['score_max']:.3f}",
              mca_chk=f"{MINFO['max_abs_diff_transition_check']:.0e}", cut=[f'{c:.3f}' for c in cps], ex_score=f'{ex_score:+.3f}', ex_q=f'{ex_q} ({QL[ex_q - 1].lower()})',
              ex_sum=f'{tot:+.3f}'))
for kk in ['all', 'ses_q5', 'bmi', 'tobacco', 'dentvisit']:
    t_ = MT[f'little_{kk}']; K[f'mcar_{kk}'] = f"χ² = {t_['chi2']:.1f}, df = {t_['df']}, p {fp(t_['p'])}"
K['mcar_patterns'] = MT['little_all']['n_patterns']; K['n_cc'] = MT['n_complete']; K['n_inc'] = MT['n_incomplete']; K['pct_inc'] = f"{100 * MT['n_incomplete'] / (MT['n_complete'] + MT['n_incomplete']):.1f}"
for oc in ['DMFT', 'bleed']:
    ce = R[(R.section == 'A_cie') & (R.outcome == oc)].iloc[0]; K[f'{oc}_cie'] = ci(ce); K[f'{oc}_cie_p'] = fp(ce.p)
    K[f'{oc}_cie_set'] = ce.model.replace('Change-in-estimate model: ', '').replace('ses_q5', 'SES').replace('center', 'recruitment center')
    K[f'{oc}_ses_all_p'] = fp(get('D_ses_overall', oc, term='SES (4 df Wald)').p)
for oc, d in [('DMFT', 2), ('D', 2), ('M', 2), ('F', 2), ('bleed', 1)]:
    a1, a8 = mk(oc, 'water', '1 glasses/day'), mk(oc, 'water', '8 glasses/day'); v1, v5 = mk(oc, 'ses', 'Very low'), mk(oc, 'ses', 'Very high')
    K[f'mw_{oc}_1'] = f'{a1.pred:.{d}f}'; K[f'mw_{oc}_8'] = f'{a8.pred:.{d}f}'; K[f'mw_{oc}_d'] = f'{a8.contrast:+.{d}f} ({a8.c_lo:+.{d}f} to {a8.c_hi:+.{d}f})'
    K[f'ms_{oc}_1'] = f'{v1.pred:.{d}f}'; K[f'ms_{oc}_5'] = f'{v5.pred:.{d}f}'; K[f'ms_{oc}_d'] = f'{v5.contrast:+.{d}f} ({v5.c_lo:+.{d}f} to {v5.c_hi:+.{d}f})'
# agreement between the cohort SES index (SES_Yazd, main), the all-site version (SES_ALL) and the study-derived MCA quintiles
from scipy.stats import spearmanr
def wkappa(a, b, k=5):
    O = pd.crosstab(a, b).reindex(index=range(1, k + 1), columns=range(1, k + 1), fill_value=0).values.astype(float)
    W = np.array([[((i - j) / (k - 1)) ** 2 for j in range(k)] for i in range(k)]); n = O.sum()
    E = np.outer(O.sum(1), O.sum(0)) / n
    return 1 - (W * O).sum() / (W * E).sum()
ag = A.dropna(subset=['ses_q5', 'ses_q5_mca']).copy(); ag[['ses_q5', 'ses_q5_mca']] = ag[['ses_q5', 'ses_q5_mca']].astype(int)
ga = A.dropna(subset=['ses_q5', 'ses_q5_all']).copy(); ga[['ses_q5', 'ses_q5_all']] = ga[['ses_q5', 'ses_q5_all']].astype(int)
K.update(dict(ses_n_agree=len(ag), ses_rho=f"{spearmanr(ag.ses_q5, ag.ses_mca)[0]:.2f}", ses_exact=f"{100 * (ag.ses_q5 == ag.ses_q5_mca).mean():.1f}",
              ses_within1=f"{100 * ((ag.ses_q5 - ag.ses_q5_mca).abs() <= 1).mean():.1f}", ses_kappa=f"{wkappa(ag.ses_q5, ag.ses_q5_mca):.2f}",
              sesall_exact=f"{100 * (ga.ses_q5 == ga.ses_q5_all).mean():.1f}", sesall_kappa=f"{wkappa(ga.ses_q5, ga.ses_q5_all):.2f}",
              ses_miss_cohort=int(A.ses_q5.isna().sum()), ses_miss_mca=int(A.ses_q5_mca.isna().sum()),
              ses_pct_miss_cohort=f"{100 * A.ses_q5.isna().mean():.1f}", ses_pct_miss_mca=f"{100 * A.ses_q5_mca.isna().mean():.1f}"))
ct = pd.crosstab(ag.ses_q5_mca, ag.ses_q5)
QL5 = ['Very low', 'Low', 'Intermediate', 'High', 'Very high']
tables['tAg'] = {'header': ['Study MCA quintile \\ cohort SES quintile'] + QL5 + ['Total'],
                 'rows': [[QL5[i - 1]] + [str(int(ct.loc[i, j])) if (i in ct.index and j in ct.columns) else '0' for j in range(1, 6)] + [str(int(ct.loc[i].sum()))] for i in range(1, 6)]}
for oc in ['DMFT', 'bleed']:
    for lab, key in [('SES quintiles across all cohort sites (SES_ALL)', 'sesall'), ('SES by the study-derived MCA index (quintiles)', 'sesmca')]:
        K[f'{oc}_{key}'] = ci(get('F_sensitivity', oc, lab))
json.dump({'K': K, 'tables': tables}, open('out/content.json', 'w'), ensure_ascii=False, indent=1)

with pd.ExcelWriter('out/Objective1_results_tables.xlsx') as w:
    names = {'t1': 'T1 Characteristics', 't2': 'T2 Outcomes', 't3': 'T3 SES and center', 't3b': 'T3b SES-center effects', 't4': 'T4 Water main models',
             't4b': 'T4b Water quartiles', 't5': 'T5 Water and beverages', 't6': 'T6 Effect modification', 't7': 'T7 Sensitivity', 'tA': 'A1 SES MCA weights', 'tC': 'Centers and hospitals',
             'tS': 'SES quintile rules', 'tP': 'SES profile by quintile', 'tEx': 'SES worked example', 'tMv': 'Missing by variable', 'tMc': 'Complete vs incomplete',
             'tCIE': 'Change-in-estimate', 'tMw': 'Margins by water', 'tMs': 'Margins by SES', 'tOrd': 'Ordinal bleeding', 'tHur': 'Two-part models',
             'tMod': 'Purifier and water source', 'tNeg': 'Negative control', 'tVol': 'Water in ml and EFSA'}
    for k, n in names.items():
        pd.DataFrame(tables[k]['rows'], columns=tables[k]['header']).to_excel(w, sheet_name=n, index=False)
    R.to_excel(w, sheet_name='All model estimates', index=False)
    INT.to_excel(w, sheet_name='Interaction tests', index=False)
    UPD.to_excel(w, sheet_name='Reviewer-check estimates', index=False)
print(json.dumps(K, indent=0)[:3000])
