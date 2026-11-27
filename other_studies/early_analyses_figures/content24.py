import pandas as pd, numpy as np, json
E = pd.read_csv('child_analytic.csv'); R = pd.read_csv('results24.csv'); D = json.load(open('desc24.json'))
flow = pd.read_csv('flow_child.csv', index_col=0).iloc[:, 0]
def fp(p): return '<0.001' if p < 0.001 else f'{p:.3f}'
def ci(r, d=2, log=True): return f"{r.est:.{d}f} ({r.lo:.{d}f}–{r.hi:.{d}f})" if log else f"{r.est:.{d}f} ({r.lo:.{d}f} to {r.hi:.{d}f})"
def get(obj, model, term, prefix):
    x = R[(R.objective == obj) & (R.model == model) & (R.term == term) & R.analysis.str.startswith(prefix)]
    return x.iloc[0] if len(x) else None

# ---- Table 6 child characteristics
def pct(v, val=1):
    s = E[v].dropna(); return f"{(s == val).sum()} ({(s == val).mean() * 100:.1f})"
def mean(v, d=1):
    s = E[v].dropna(); return f"{s.mean():.{d}f} ± {s.std():.{d}f}"
t6 = [['Singleton live births, n', f'{len(E)}', ''],
      ['Male sex, n (%)', pct('sex_male'), ''],
      ['Gestational age at birth, weeks', mean('ga_wk'), f"{E.ga_wk.notna().sum()}"],
      ['Preterm (<37 weeks), n (%)', pct('preterm'), f"{E.preterm.notna().sum()}"],
      ['Birth weight, g', mean('bw', 0), f"{E.bw.notna().sum()}"],
      ['Low birth weight (<2500 g), n (%)', pct('lbw'), f"{E.lbw.notna().sum()}"],
      ['Birth length, cm', mean('blen'), f"{E.blen.notna().sum()}"],
      ['Head circumference at birth, cm', mean('hc'), f"{E.hc.notna().sum()}"],
      ['Caesarean delivery, n (%)', pct('cesarean'), f"{E.cesarean.notna().sum()}"],
      ['Feeding in first 6 months: exclusive breast milk, n (%)', f"{(E.feed6 == 'exclusive breast milk').sum()} ({(E.feed6 == 'exclusive breast milk').sum() / E.feed6.notna().sum() * 100:.1f})", f"{E.feed6.notna().sum()}"],
      ['   mixed / formula only, n (%)', f"{(E.feed6 == 'mixed').sum()} / {(E.feed6 == 'formula only').sum()}", ''],
      ['Breastfed ≥12 months, n (%)', f"{(E.bf_dur_cat == '>=12 months').sum()} ({(E.bf_dur_cat == '>=12 months').sum() / E.bf_dur_cat.notna().sum() * 100:.1f})", f"{E.bf_dur_cat.notna().sum()}"],
      ['Age at complementary-food start, months (24-m recall)', mean('cf_start_m24'), f"{E.cf_start_m24.notna().sum()}"],
      ['Weight gain 0–6 months, g', mean('wgain06', 0), f"{E.wgain06.notna().sum()}"],
      ['Infant vitamin A+D drops (0–6 m), n (%)', pct('inf_vit06'), f"{E.inf_vit06.notna().sum()}"],
      ['Infant iron supplement (0–12 m), n (%)', pct('inf_iron012'), f"{E.inf_iron012.notna().sum()}"],
      ['Maternal supplement use in pregnancy (months 1–9), n (%)', '', ''],
      ['   Vitamin D', pct('vitD_any'), f"{E.vitD_any.notna().sum()}"], ['   Calcium', pct('calcium_any'), ''], ['   Iron', pct('iron_any'), ''], ['   Folic acid / iodofolic', pct('folic_any'), ''], ['   Prenatal multivitamin', pct('multivit_any'), ''],
      ['Age at first tooth, months (reported 3–24)', mean('first_tooth'), f"{E.first_tooth.notna().sum()}"],
      ['No tooth at 12-month visit, n (%)', f"{int((E.teething == 0).sum())} ({(E.teething == 0).mean() * 100:.1f})", f"{E.teething.notna().sum()}"],
      ['Number of teeth at 12 months', mean('teeth12'), f"{E.teeth12.notna().sum()}"],
      ['Number of teeth at 24 months', mean('teeth24'), f"{E.teeth24.notna().sum()}"],
      ['   full primary dentition (20) at 24 months, %', f"{D['full24_pct']:.1f}", ''],
      ['Number of teeth at 36 months', mean('teeth36'), f"{E.teeth36.notna().sum()}"],
      ['   full primary dentition (20) at 36 months, %', f"{D['full36_pct']:.1f}", '']]
table6 = {'header': ['Characteristic', 'Value (mean ± SD or n (%))', 'n with data'], 'rows': t6}

# ---- Table 7 obj2 main
t7 = []
for s in ['vitD_any', 'calcium_any', 'iron_any', 'folic_any', 'multivit_any']:
    o, a, c = get(2, 'ols', s, 'Main'), get(2, 'aft', s, 'Main'), get(2, 'cox', s, 'Main')
    t7.append([o.label.replace(' in pregnancy', ''), f"{(E[s] == 1).sum()}/{E[s].notna().sum()}", ci(o, 2, False), fp(o.p), ci(a, 3), fp(a.p), fp(a.q_BH), ci(c), fp(c.p)])
table7 = {'header': ['Supplement (any use, months 1–9)', 'Users / n', 'β months (95% CI)', 'P', 'Time ratio (95% CI)', 'P', 'q (BH)', 'Hazard ratio (95% CI)', 'P'], 'rows': t7}
# ---- Table 8 obj2 sensitivity (ols + aft where available)
t8 = []
for a in ['Crude (single supplement)', 'Supplements mutually adjusted, no confounders', 'Complete-case', '+ gestational age and birth weight (direct effect)', 'Duration: per 3 months of use', 'Timing: use in 2nd–3rd trimester', 'Regular use (≥4 times/week)']:
    x = R[(R.objective == 2) & (R.analysis == a) & (R.model == 'ols')]
    if not len(x): continue
    t8.append([a, '', '', '', ''])
    for _, r in x.iterrows():
        ra = R[(R.objective == 2) & (R.analysis == a) & (R.model == 'aft') & (R.term == r.term)]
        t8.append(['   ' + r.label.replace(' in pregnancy', ''), ci(r, 2, False), fp(r.p), ci(ra.iloc[0], 3) if len(ra) else '—', fp(ra.iloc[0].p) if len(ra) else '—'])
table8 = {'header': ['Analysis / exposure', 'β months (95% CI)', 'P', 'Time ratio (95% CI)', 'P'], 'rows': t8}

# ---- Table 9 obj4, Table 10 obj3
def factor_table(obj, models, heads):
    rows = []
    base = R[(R.objective == obj) & (R.model == models[0]) & R.analysis.str.startswith('Hierarchical')]
    for blk in ['Maternal', 'Perinatal', 'Postnatal']:
        rows.append([f'{blk} factors'] + [''] * (2 * len(models)))
        for _, r in base[base.analysis.str.contains(blk)].iterrows():
            row = ['   ' + r.label]
            for mdl in models:
                x = R[(R.objective == obj) & (R.model == mdl) & (R.term == r.term) & R.analysis.str.contains(blk)]
                xr = x.iloc[0]
                row += [ci(xr, 2, mdl not in ('ols', 'mixed')), fp(xr.p) + (f" (q {fp(xr.q_BH)})" if not pd.isna(xr.q_BH) else '')]
            rows.append(row)
    return {'header': ['Factor'] + sum([[h, 'P'] for h in heads], []), 'rows': rows}
table9 = factor_table(4, ['ols', 'aft', 'cox'], ['β months', 'Time ratio', 'Hazard ratio'])
table10 = factor_table(3, ['nb', 'mixed', 'logit'], ['IRR teeth at 12 m', 'β teeth 12–36 m', 'OR full dentition 24 m'])

K = {}
for nm, (obj, mdl, term, pre) in {'o2_d_b': (2, 'ols', 'vitD_any', 'Main'), 'o2_d_tr': (2, 'aft', 'vitD_any', 'Main'), 'o2_d_hr': (2, 'cox', 'vitD_any', 'Main'),
                                 'o2_c_b': (2, 'ols', 'calcium_any', 'Main'), 'o2_c_tr': (2, 'aft', 'calcium_any', 'Main'), 'o2_c_hr': (2, 'cox', 'calcium_any', 'Main'),
                                 'o2_fe_b': (2, 'ols', 'iron_any', 'Main'), 'o2_fa_b': (2, 'ols', 'folic_any', 'Main'), 'o2_mv_b': (2, 'ols', 'multivit_any', 'Main'),
                                 'o2_cdur': (2, 'aft', 'calcium_months3', 'Duration'), 'o2_fadur': (2, 'aft', 'folic_months3', 'Duration'), 'o2_creg': (2, 'ols', 'calcium_regular', 'Regular'),
                                 'o4_sex_b': (4, 'ols', 'sex_male', 'Hierarchical'), 'o4_sex_tr': (4, 'aft', 'sex_male', 'Hierarchical'), 'o4_sex_hr': (4, 'cox', 'sex_male', 'Hierarchical'),
                                 'o4_vit_b': (4, 'ols', 'inf_vit06', 'Hierarchical'), 'o4_vit_tr': (4, 'aft', 'inf_vit06', 'Hierarchical'), 'o4_vit_hr': (4, 'cox', 'inf_vit06', 'Hierarchical'),
                                 'o4_dm_b': (4, 'ols', 'any_diabetes', 'Hierarchical'), 'o4_dm_tr': (4, 'aft', 'any_diabetes', 'Hierarchical'),
                                 'o4_bw_tr': (4, 'aft', 'bw', 'Hierarchical'), 'o4_ga_tr': (4, 'aft', 'ga_wk', 'Hierarchical'), 'o4_bf_tr': (4, 'aft', 'bf12plus', 'Hierarchical'),
                                 'o3_ca_irr': (3, 'nb', 'calcium_any', 'Hierarchical'), 'o3_ca_mx': (3, 'mixed', 'calcium_any', 'Hierarchical'), 'o3_ca_or': (3, 'logit', 'calcium_any', 'Hierarchical'),
                                 'o3_sex_irr': (3, 'nb', 'sex_male', 'Hierarchical'), 'o3_sex_mx': (3, 'mixed', 'sex_male', 'Hierarchical'), 'o3_sex_or': (3, 'logit', 'sex_male', 'Hierarchical'),
                                 'o3_dm_or': (3, 'logit', 'any_diabetes', 'Hierarchical'), 'o3_dm_irr': (3, 'nb', 'any_diabetes', 'Hierarchical'), 'o3_bl_or': (3, 'logit', 'blen', 'Hierarchical'),
                                 'o3_ghtn_mx': (3, 'mixed', 'ghtn', 'Hierarchical'), 'o3_form_or': (3, 'logit', 'any_formula6', 'Hierarchical'), 'o3_bf_or': (3, 'logit', 'bf12plus', 'Hierarchical')}.items():
    r = get(obj, mdl, term, pre)
    K[nm] = ci(r, 2 if mdl in ('ols', 'mixed') else 3, mdl not in ('ols', 'mixed')); K[nm + '_p'] = fp(r.p)
    if not pd.isna(r.q_BH): K[nm + '_q'] = fp(r.q_BH)
inter = R[R.analysis == 'Interaction with child sex']
K['int_d_p'] = fp(inter.iloc[0].p); K['int_c_p'] = fp(inter.iloc[1].p)
K['n_elig'] = int(flow.iloc[4]); K['n_12m'] = int(flow.iloc[5]); K['n_teeth_ans'] = int(flow.iloc[6]); K['n_first'] = int(flow.iloc[7])
K['n_t12'] = int(flow.iloc[9]); K['n_t24'] = int(flow.iloc[10]); K['n_t36'] = int(flow.iloc[11]); K['n_supp_complete'] = int(flow.iloc[13])
K['ex_mult'] = str(flow.iloc[1]); K['ex_death'] = str(flow.iloc[2]); K['ex_cond'] = str(flow.iloc[3]); K['n_nb'] = int(flow.iloc[0])
K['ft_mean'] = f"{E.first_tooth.mean():.1f}"; K['ft_sd'] = f"{E.first_tooth.std():.1f}"; K['ft_med'] = f"{E.first_tooth.median():.0f}"
K['no_tooth12'] = int((E.teething == 0).sum()); K['t12'] = f"{E.teeth12.mean():.1f}"; K['t24'] = f"{E.teeth24.mean():.1f}"; K['t36'] = f"{E.teeth36.mean():.1f}"
K['full24'] = f"{D['full24_pct']:.0f}"; K['full36'] = f"{D['full36_pct']:.0f}"
for g in ['vitD', 'calcium', 'iron', 'folic', 'multivit']: K[f'use_{g}'] = f"{D['supp_any'][g]:.0f}"
K['n_sig_o4'] = int(((R.objective == 4) & (R.model == 'aft') & (R.p < 0.05)).sum()); K['n_fac'] = int(((R.objective == 4) & (R.model == 'aft')).sum())
json.dump(dict(K=K, tables=dict(t6=table6, t7=table7, t8=table8, t9=table9, t10=table10)), open('content24.json', 'w'), ensure_ascii=False, indent=1)
with pd.ExcelWriter('Objectives2-4_results_tables.xlsx') as w:
    for k, t in [('Table6_child_characteristics', table6), ('Table7_Obj2_main', table7), ('Table8_Obj2_sensitivity', table8), ('Table9_Obj4_factors', table9), ('Table10_Obj3_factors', table10)]:
        pd.DataFrame(t['rows'], columns=t['header']).to_excel(w, sheet_name=k, index=False)
    R.round(5).to_excel(w, sheet_name='All_model_estimates', index=False)
    flow.to_frame('n').to_excel(w, sheet_name='Flow_children')
print(json.dumps(K, indent=0, ensure_ascii=False))
