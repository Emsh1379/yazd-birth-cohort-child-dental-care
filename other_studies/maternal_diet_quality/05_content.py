"""Diet objective - step 5: tables and key numbers for the Word report (out/content_diet.json)."""
import json, numpy as np, pandas as pd
A = pd.read_csv('out/sec_A_perSD.csv'); B = pd.read_csv('out/sec_B_quartiles.csv'); C = pd.read_csv('out/sec_C_meals.csv')
D = pd.read_csv('out/sec_D_water.csv'); E = pd.read_csv('out/sec_E_mutual.csv'); F = pd.read_csv('out/sec_F_modification.csv')
G = pd.read_csv('out/sec_G_sensitivity.csv'); H = pd.read_csv('out/sec_H_ordinal.csv'); I = pd.read_csv('out/sec_I_splines.csv')
Q = pd.read_csv('out/sec_J_fdr.csv'); EV = pd.read_csv('out/sec_K_evalues.csv')
DS = json.load(open('out/desc_tables.json')); FL = json.load(open('out/flow_diet.json')); PI = json.load(open('out/pca_info.json'))
df0 = pd.read_csv('out/analytic_diet.csv'); df = df0[df0.diet_ok == True]
LAB = {'hPDI': 'Healthful plant-based diet index (hPDI)', 'uPDI': 'Unhealthful plant-based diet index (uPDI)', 'PDI': 'Overall plant-based diet index (PDI)',
       'DASH': 'DASH score', 'aMED': 'Mediterranean diet score (aMED-8)', 'EDIP': 'Empirical dietary inflammatory pattern (EDIP)',
       'PC1': 'Pattern 1: refined-bread', 'PC2': 'Pattern 2: fast-food / hydrogenated fat', 'PC3': 'Pattern 3: sugar–tea',
       'free_sugar_g': 'Free sugar (g/day)', 'sugar_occ': 'Sugar intake occasions/day', 'SWT': 'Sugar, sweets and desserts', 'SSB': 'Sugar-sweetened beverages',
       'FV': 'Fruit and vegetables', 'FRU': 'Whole fruit', 'VEG': 'Vegetables', 'DAIRY': 'Dairy', 'WG': 'Whole grains (sangak bread)', 'RG': 'Refined grains',
       'NUT': 'Nuts and seeds', 'LEG': 'Legumes', 'RPMEAT': 'Red, processed and organ meat', 'FISH': 'Fish', 'TEA': 'Tea', 'water': 'Plain water (per glass/day)',
       'fried_4wk': 'Fried food ≥ 4 times/week', 'salt_table': 'Adding salt at the table (never / sometimes / yes)'}
GROUPS = [('Diet-quality indices', ['hPDI', 'uPDI', 'PDI', 'DASH', 'aMED', 'EDIP']), ('Dietary patterns (principal components)', ['PC1', 'PC2', 'PC3']),
          ('Sugar', ['sugar_occ', 'free_sugar_g', 'SWT', 'SSB']), ('Food groups', ['FV', 'FRU', 'VEG', 'DAIRY', 'WG', 'RG', 'NUT', 'LEG', 'RPMEAT', 'FISH', 'TEA'])]
MAIN = ['hPDI', 'uPDI', 'DASH', 'aMED', 'EDIP', 'sugar_occ', 'free_sugar_g', 'FV', 'DAIRY']
def fp(p): return '<0.001' if p < 0.001 else f'{p:.3f}'
def ci(r, star=False, q=None):
    s = f'{r.est:.3f} ({r.lo:.3f}–{r.hi:.3f})'
    if star:
        s += '**' if (q is not None and q < 0.05) else ('*' if r.p < 0.05 else '')
    return s
def get(df_, **kw):
    s = df_
    for k, v in kw.items(): s = s[s[k] == v]
    return s.iloc[0]
T = {}
# Table 3/4: per-SD, 4 models, DMFT and bleeding (main exposures)
for oc, key in [('DMFT', 't3'), ('bleed', 't4')]:
    rows = []
    for e in MAIN:
        r = [LAB[e]]
        for m in ['Crude', 'Model 1', 'Model 2', 'Model 3 (+ plain water)']:
            x = get(A, exposure=e, outcome=oc, model=m); r.append(ci(x) + ('*' if x.p < 0.05 else ''))
        x = get(A, exposure=e, outcome=oc, model='Model 2'); r.append(fp(x.p))
        rows.append(r)
    T[key] = dict(header=['Exposure (per 1 SD)', 'Crude', 'Model 1', 'Model 2 (main)', 'Model 3: + plain water', 'P (Model 2)'], rows=rows)
# Table 5: all exposures x all outcomes, Model 2, with FDR marks
rows = []
for g, ex in GROUPS:
    rows.append([g, '', '', '', '', ''])
    for e in ex:
        r = [' ' + LAB[e]]
        for oc in ['DMFT', 'D', 'M', 'F', 'bleed']:
            x = get(A, exposure=e, outcome=oc, model='Model 2'); qv = get(Q, exposure=e, outcome=oc).q_fdr
            r.append(ci(x, True, qv))
        rows.append(r)
T['t5'] = dict(header=['Exposure (per 1 SD)', 'DMFT, IRR', 'Decayed, IRR', 'Missing, IRR', 'Filled, IRR', 'Gum bleeding, OR'], rows=rows)
# Table 6: quartiles
rows = []
for e in MAIN + ['PC3', 'SWT', 'RPMEAT', 'FISH', 'TEA']:
    for oc in ['DMFT', 'bleed']:
        s = B[(B.exposure == e) & (B.outcome == oc)]
        if not len(s): continue
        rng = df.groupby(e + '_q4')[e].median()
        r = [LAB[e] if oc == 'DMFT' else '', 'DMFT (IRR)' if oc == 'DMFT' else 'Bleeding (OR)', '1.00']
        r += [ci(x) + ('*' if x.p < 0.05 else '') for _, x in s.iterrows()] + [fp(s.p_trend.iloc[0])]
        rows.append(r)
T['t6'] = dict(header=['Exposure', 'Outcome', 'Q1 (ref)', 'Q2', 'Q3', 'Q4', 'P-trend'], rows=rows)
qmed = {e: [float(v) for v in df.groupby(e + '_q4')[e].median()] for e in MAIN}
# Table 7: water alongside diet
rows = [['A. Plain water (per glass/day) with each diet measure added to Model 2', '', '', '', '']]
for oc in ['DMFT', 'bleed']:
    for _, x in D[(D.section == 'D1') & (D.outcome == oc)].iterrows():
        lab = 'Model 2 (no diet term)' if x.adj_for.startswith('none') else ('+ ' + LAB.get(x.adj_for, 'hPDI, sugar occasions, fruit/vegetables and dairy together'))
        rows.append([' ' + lab, 'DMFT' if oc == 'DMFT' else 'Gum bleeding', ci(x), fp(x.p), '' if pd.isna(x['pct_change']) else f'{x["pct_change"]:+.1f}%'])
rows.append(['B. Joint categories: plain water (≥ median) × diet (favourable half); reference = low water and unfavourable diet', '', '', '', ''])
for oc in ['DMFT', 'bleed']:
    for e in ['sugar_occ', 'aMED', 'DASH', 'hPDI', 'EDIP', 'FV', 'DAIRY']:
        s = D[(D.section == 'D2') & (D.outcome == oc) & (D.exposure == e)]
        for _, x in s.iterrows():
            nm = {'sugar_occ': 'sugar frequency', 'hPDI': 'hPDI', 'DASH': 'DASH score', 'aMED': 'aMED-8 score', 'EDIP': 'EDIP', 'FV': 'fruit and vegetables', 'DAIRY': 'dairy'}[e]
            rows.append([' ' + x.term.replace(e, nm), 'DMFT' if oc == 'DMFT' else 'Gum bleeding', ci(x), fp(x.p), f'P-int {fp(x.p_int)}'])
T['t7'] = dict(header=['Model', 'Outcome', 'IRR / OR (95% CI)', 'P', '% change in water β / interaction'], rows=rows)
# Table 8: mutually adjusted diet model
rows = []
TE = ['sugar_occ', 'FV', 'DAIRY', 'WG', 'SSB', 'TEA', 'water']
for t in TE:
    r = [LAB[t] + ('' if t == 'water' else ' (per SD)')]
    for oc in ['DMFT', 'D', 'M', 'F', 'bleed']:
        x = get(E[E.section == 'E'], exposure=t, outcome=oc); r.append(ci(x) + ('*' if x.p < 0.05 else ''))
    rows.append(r)
T['t8'] = dict(header=['Exposure (all in one model)', 'DMFT', 'Decayed', 'Missing', 'Filled', 'Gum bleeding'], rows=rows)
rows = []
for oc, lab in [('DMFT', 'DMFT'), ('D', 'Decayed'), ('bleed', 'Gum bleeding')]:
    a_ = get(E[E.section == 'E2'], exposure='free_sugar_g', outcome=oc); f_ = get(E[E.section == 'E2'], exposure='sugar_occ', outcome=oc)
    rows.append([lab, ci(a_) + ('*' if a_.p < 0.05 else ''), fp(a_.p), ci(f_) + ('*' if f_.p < 0.05 else ''), fp(f_.p)])
T['t8b'] = dict(header=['Outcome', 'Amount: free sugar, per SD', 'P', 'Frequency: sugar occasions/day, per SD', 'P'], rows=rows)
# Table 9: meals and eating habits
rows = []
mc = df.meals_cat.value_counts(normalize=True)
for oc, lab in [('DMFT', 'DMFT'), ('D', 'Decayed'), ('M', 'Missing'), ('F', 'Filled'), ('bleed', 'Gum bleeding')]:
    s = C[(C.outcome == oc) & (C.model == 'Model 2') & (C.exposure == 'meals')]
    rows.append([lab] + [ci(x) + ('*' if x.p < 0.05 else '') for _, x in s.iterrows()][:1] + ['1.00'] + [ci(x) + ('*' if x.p < 0.05 else '') for _, x in s.iterrows()][1:] + [fp(s.p_overall.iloc[0])])
T['t9'] = dict(header=['Outcome', f'< 3 meals ({100 * mc.get(0, 0):.0f}%)', f'3 meals, ref ({100 * mc.get(1, 0):.0f}%)', f'4 meals ({100 * mc.get(2, 0):.0f}%)', f'≥ 5 meals ({100 * mc.get(3, 0):.0f}%)', 'P overall'], rows=rows)
rows = []
for v in ['fried_4wk', 'salt_table']:
    for oc in ['DMFT', 'bleed']:
        x = get(C, exposure=v, outcome=oc); rows.append([LAB[v], 'DMFT (IRR)' if oc == 'DMFT' else 'Gum bleeding (OR)', ci(x), fp(x.p)])
T['t9b'] = dict(header=['Eating habit', 'Outcome', 'Estimate (95% CI)', 'P'], rows=rows)
# Supplementary: sensitivity
for oc, key in [('DMFT', 'tS3'), ('bleed', 'tS4')]:
    ex = ['hPDI', 'DASH', 'aMED', 'EDIP', 'sugar_occ', 'FV', 'DAIRY']
    scen = ['Model 2 (main analysis)'] + list(dict.fromkeys(G[G.outcome == oc].model))
    rows = []
    for sc in scen:
        r = [sc]
        for e in ex:
            s = get(A, exposure=e, outcome=oc, model='Model 2') if sc.startswith('Model 2 (main') else G[(G.model == sc) & (G.exposure == e) & (G.outcome == oc)]
            if isinstance(s, pd.DataFrame):
                if not len(s): r.append('–'); continue
                s = s.iloc[0]
            r.append(f'{s.est:.3f}' + ('*' if s.p < 0.05 else ''))
        rows.append(r)
    T[key] = dict(header=['Analysis'] + ['hPDI', 'DASH', 'aMED-8', 'EDIP', 'Sugar occ.', 'Fruit/veg', 'Dairy'], rows=rows)
# effect modification
rows = []
for e in ['sugar_occ', 'free_sugar_g', 'hPDI', 'DASH', 'EDIP', 'FV']:
    for oc in ['DMFT', 'bleed']:
        for mod in ['brush', 'ses']:
            s = F[(F.exposure == e) & (F.outcome == oc) & (F.modifier == mod)]
            rows.append([LAB[e], 'DMFT' if oc == 'DMFT' else 'Bleeding', 'Brushing' if mod == 'brush' else 'SES'] + [f'{x.term}: {ci(x)}' for _, x in s.iterrows()] + [fp(s.p_int.iloc[0])])
T['tS5'] = dict(header=['Exposure (per SD)', 'Outcome', 'Modifier', 'Stratum 1', 'Stratum 2', 'P-interaction'], rows=rows)
rows = []
for _, x in I.iterrows():
    o = get(H, exposure=x.exposure) if x.outcome == 'bleed' else None
    rows.append([LAB[x.exposure], 'DMFT' if x.outcome == 'DMFT' else 'Gum bleeding', x.knots, fp(x.p_overall), fp(x.p_nonlinear), ci(o) if o is not None else '–'])
T['tS6'] = dict(header=['Exposure', 'Outcome', 'Spline knots (P10, P50, P90)', 'P overall', 'P non-linearity', 'Ordinal logit OR per SD (4-level bleeding)'], rows=rows)
T['tS7'] = dict(header=['Outcome', 'Exposure', 'Estimate per SD', 'E-value (point)', 'E-value (CI limit)'],
                rows=[['DMFT' if r.outcome == 'DMFT' else 'Gum bleeding', LAB[r.exposure], f'{r.est:.3f}', f'{r.E_point:.2f}', f'{r.E_ci:.2f}'] for _, r in EV.iterrows()])
T.update(t1=DS['t1'], t2=DS['t2'], tS1=DS['tS1'], tS2=DS['tS2'])

# ------------------------------------------------------------------ key numbers
K = {}
def k(name, e, oc, m='Model 2'):
    x = get(A, exposure=e, outcome=oc, model=m); K[name] = ci(x); K[name + '_p'] = fp(x.p)
for e in LAB:
    for oc in ['DMFT', 'D', 'M', 'F', 'bleed']:
        s = A[(A.exposure == e) & (A.outcome == oc) & (A.model == 'Model 2')]
        if len(s): k(f'{e}_{oc}', e, oc)
for e in MAIN:
    for oc in ['DMFT', 'bleed']:
        for m, tag in [('Model 1', 'm1'), ('Model 3 (+ plain water)', 'm3'), ('Crude', 'cr')]:
            k(f'{e}_{oc}_{tag}', e, oc, m)
    for oc in ['DMFT', 'bleed']:
        s = B[(B.exposure == e) & (B.outcome == oc)]
        K[f'{e}_{oc}_q4'] = ci(s.iloc[-1]); K[f'{e}_{oc}_ptr'] = fp(s.p_trend.iloc[0])
    for oc in ['DMFT', 'bleed']:
        for sc, tag in [('Complete-case analysis', 'cc'), ('Without oral-hygiene covariates (brushing, flossing)', 'nohyg')]:
            s = G[(G.model == sc) & (G.exposure == e) & (G.outcome == oc)]
            if len(s): K[f'{e}_{oc}_{tag}'] = ci(s.iloc[0]); K[f'{e}_{oc}_{tag}_p'] = fp(s.p.iloc[0])
for oc in ['DMFT', 'D', 'bleed']:
    for e in ['free_sugar_g', 'sugar_occ']:
        x = get(E[E.section == 'E2'], exposure=e, outcome=oc); K[f'E2_{e}_{oc}'] = ci(x); K[f'E2_{e}_{oc}_p'] = fp(x.p)
for oc in ['DMFT', 'D', 'M', 'F', 'bleed']:
    for t in ['sugar_occ', 'FV', 'DAIRY', 'SSB', 'water']:
        x = get(E[E.section == 'E'], exposure=t, outcome=oc); K[f'E_{t}_{oc}'] = ci(x); K[f'E_{t}_{oc}_p'] = fp(x.p)
d1 = D[D.section == 'D1']
for oc in ['DMFT', 'bleed']:
    s = d1[d1.outcome == oc]
    K[f'w_{oc}_base'] = ci(s.iloc[0]); K[f'w_{oc}_all'] = ci(s.iloc[-1]); K[f'w_{oc}_all_pct'] = f'{s.iloc[-1]["pct_change"]:+.0f}'
    K[f'w_{oc}_sugar'] = ci(s[s.adj_for == 'sugar_occ'].iloc[0]); K[f'w_{oc}_sugar_pct'] = f"{s[s.adj_for == 'sugar_occ']['pct_change'].iloc[0]:+.0f}"
    K[f'w_{oc}_pctrange'] = f"{s['pct_change'].abs().min():.0f}–{s['pct_change'].abs().max():.0f}"
d2 = D[D.section == 'D2']
for oc in ['DMFT', 'bleed']:
    for e in ['sugar_occ', 'aMED', 'DASH', 'DAIRY', 'hPDI', 'FV', 'EDIP']:
        s = d2[(d2.outcome == oc) & (d2.exposure == e)]
        K[f'j_{oc}_{e}_best'] = ci(s.iloc[2]); K[f'j_{oc}_{e}_lowwater_good'] = ci(s.iloc[0]); K[f'j_{oc}_{e}_hiwater_bad'] = ci(s.iloc[1]); K[f'j_{oc}_{e}_pint'] = fp(s.p_int.iloc[0])
K['pint_min'] = fp(d2.p_int.min()); K['pint_range'] = f'{d2.p_int.min():.2f}–{d2.p_int.max():.2f}'
K['water_med'] = f"{d2.water_median.dropna().iloc[0]:.2f}"
# meals
s = C[(C.outcome == 'bleed') & (C.model == 'Model 2') & (C.exposure == 'meals')]
K['meals_bleed_p'] = fp(s.p_overall.iloc[0]); K['meals_bleed_5'] = ci(s.iloc[2]); K['meals_bleed_lt3'] = ci(s.iloc[0])
s = C[(C.outcome == 'DMFT') & (C.model == 'Model 2') & (C.exposure == 'meals')]; K['meals_DMFT_p'] = fp(s.p_overall.iloc[0])
K['fried_bleed'] = ci(get(C, exposure='fried_4wk', outcome='bleed')); K['fried_bleed_p'] = fp(get(C, exposure='fried_4wk', outcome='bleed').p)
# modification
x = F[(F.exposure == 'sugar_occ') & (F.outcome == 'DMFT') & (F.modifier == 'brush')]
K['brush_sugar_lo'] = ci(x.iloc[0]); K['brush_sugar_hi'] = ci(x.iloc[1]); K['brush_sugar_pint'] = fp(x.p_int.iloc[0])
x = F[(F.exposure == 'sugar_occ') & (F.outcome == 'bleed') & (F.modifier == 'ses')]
K['ses_sugar_bleed_lo'] = ci(x.iloc[0]); K['ses_sugar_bleed_hi'] = ci(x.iloc[1]); K['ses_sugar_bleed_pint'] = fp(x.p_int.iloc[0])
K['n_pint_lt01'] = int((F.drop_duplicates(['exposure', 'outcome', 'modifier']).p_int < 0.1).sum()); K['n_pint'] = int(len(F.drop_duplicates(['exposure', 'outcome', 'modifier'])))
# FDR
qa = Q.copy(); K['n_tests'] = len(qa); K['n_fdr'] = int((qa.q_fdr < 0.05).sum()); K['n_fdr_bleed'] = int(((qa.q_fdr < 0.05) & (qa.outcome == 'bleed')).sum())
K['q_sugar_DMFT'] = fp(get(Q, exposure='sugar_occ', outcome='DMFT').q_fdr); K['q_dairy_DMFT'] = fp(get(Q, exposure='DAIRY', outcome='DMFT').q_fdr)
K['q_DASH_DMFT'] = fp(get(Q, exposure='DASH', outcome='DMFT').q_fdr); K['q_aMED_DMFT'] = fp(get(Q, exposure='aMED', outcome='DMFT').q_fdr)
K['q_FRU_bleed'] = fp(get(Q, exposure='FRU', outcome='bleed').q_fdr); K['q_FV_bleed'] = fp(get(Q, exposure='FV', outcome='bleed').q_fdr)
K['ev_sugar'] = f"{get(EV, exposure='sugar_occ', outcome='DMFT').E_point:.2f}"; K['ev_sugar_ci'] = f"{get(EV, exposure='sugar_occ', outcome='DMFT').E_ci:.2f}"
K['ev_dairy'] = f"{get(EV, exposure='DAIRY', outcome='DMFT').E_point:.2f}"
# splines
for e in ['sugar_occ', 'free_sugar_g', 'DAIRY', 'DASH', 'aMED', 'EDIP', 'FV']:
    for oc in ['DMFT', 'bleed']:
        x = get(I, exposure=e, outcome=oc); K[f'sp_{e}_{oc}'] = fp(x.p_overall); K[f'sp_{e}_{oc}_nl'] = fp(x.p_nonlinear)
for e in MAIN:
    K[f'ord_{e}'] = ci(get(H, exposure=e))
# descriptives
K.update(n_all=FL['Women enrolled (Objective 1 file)'], n_ffq=FL['FFQ records'], n_valid=FL['FFQ valid (>=85% items answered)'], n_diet=FL['Plausible energy (log energy within mean +/- 3 SD)'],
         n_dmft=FL['Diet sample with valid DMFT'], n_bleed=FL['Diet sample with valid gum bleeding'], e_mean=f"{FL['energy_mean']:.0f}", e_sd=f"{FL['energy_sd']:.0f}",
         e_cut=f"{FL['energy_cut'][0]:.0f}–{FL['energy_cut'][1]:.0f}")
def mi(v, d=1): s = df[v]; return f'{s.median():.{d}f} (IQR {s.quantile(.25):.{d}f}–{s.quantile(.75):.{d}f})'
def ms(v, d=1): s = df[v]; return f'{s.mean():.{d}f} (SD {s.std():.{d}f})'
K.update(sugar_g=mi('free_sugar_g'), sugar_occ=mi('sugar_occ'), fv=mi('FV'), dairy=mi('DAIRY'), hpdi=ms('hPDI'), dash=ms('DASH'), amed=ms('aMED'), edip=ms('EDIP', 2),
         who10=f"{100 * (df.free_sugar_g / 4 * 4 > 0.10 * df.energy / 4).mean():.0f}",
         fv5=f"{100 * (df.FV >= 5).mean():.0f}", meals4=f"{100 * (df.meals_cat >= 2).mean():.0f}", tea=mi('TEA'),
         sd_sugar_occ=f"{df.sugar_occ.std():.2f}", sd_free_sugar=f"{df.free_sugar_g.std():.1f}", sd_dairy=f"{df.DAIRY.std():.2f}", sd_fv=f"{df.FV.std():.2f}",
         sd_dash=f"{df.DASH.std():.1f}", sd_amed=f"{df.aMED.std():.2f}", sd_hpdi=f"{df.hPDI.std():.1f}", sd_edip=f"{df.EDIP.std():.2f}", sd_fru=f"{df.FRU.std():.2f}", sd_leg=f"{df.LEG.std():.2f}",
         dmft_mean=f"{df.DMFT.mean():.1f}", bleed_pct=f"{100 * df.bleed.mean():.1f}", pca_var=', '.join(f'{100 * v:.1f}%' for v in PI['var_expl']),
         pca_tot=f"{100 * sum(PI['var_expl']):.1f}", eig=', '.join(f'{v:.2f}' for v in PI['eigen'][:5]))
K['n_high'] = int(sum(1 for r in DS['tS1']['rows'] if r[3] == 'high')); K['n_mod'] = int(sum(1 for r in DS['tS1']['rows'] if r[3] == 'moderate')); K['n_low'] = int(sum(1 for r in DS['tS1']['rows'] if r[3] == 'low'))
# spearman correlations
cr = df[['hPDI', 'DASH', 'aMED', 'EDIP', 'sugar_occ', 'free_sugar_g', 'water']].corr(method='spearman')
K['r_occ_g'] = f"{cr.loc['sugar_occ', 'free_sugar_g']:.2f}"; K['r_water_dash'] = f"{cr.loc['water', 'DASH']:.2f}"; K['r_water_amed'] = f"{cr.loc['water', 'aMED']:.2f}"
K['r_water_occ'] = f"{cr.loc['water', 'sugar_occ']:.2f}"; K['r_dash_amed'] = f"{cr.loc['DASH', 'aMED']:.2f}"; K['r_hpdi_edip'] = f"{cr.loc['hPDI', 'EDIP']:.2f}"
# predicted DMFT difference for sugar occasions Q4 vs Q1 in teeth (approx: mean DMFT in Q1 x (IRR-1))
q1m = df.loc[df.sugar_occ_q4 == 1, 'DMFT'].mean(); irr = get(B[(B.exposure == 'sugar_occ') & (B.outcome == 'DMFT')], term='Q4').est
K['occ_q1_med'] = f"{df.loc[df.sugar_occ_q4 == 1, 'sugar_occ'].median():.1f}"; K['occ_q4_med'] = f"{df.loc[df.sugar_occ_q4 == 4, 'sugar_occ'].median():.1f}"
K['occ_q4_teeth'] = f"{q1m * (irr - 1):.1f}"; K['occ_q4_pct'] = f"{100 * (irr - 1):.0f}"
json.dump(dict(K=K, tables=T), open('out/content_diet.json', 'w'), ensure_ascii=False, indent=0)
print(len(K), 'keys'); print({k: K[k] for k in ['sugar_occ_DMFT', 'E2_sugar_occ_D', 'w_DMFT_all', 'w_DMFT_all_pct', 'j_DMFT_sugar_occ_best', 'who10', 'fv5', 'occ_q4_teeth', 'occ_q4_pct', 'n_fdr', 'n_tests', 'pint_range']})
