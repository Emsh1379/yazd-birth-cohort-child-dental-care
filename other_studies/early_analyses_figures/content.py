import pandas as pd, numpy as np, json
T = pd.read_csv('results_main.csv', index_col=0); R = json.load(open('results.json'))
S = pd.read_csv('results_sensitivity.csv'); EM = pd.read_csv('results_effectmod.csv')
t1 = pd.read_csv('table1.csv').fillna('')
flow = pd.read_csv('flow.csv', index_col=0).iloc[:, 0]
df = pd.read_csv('analytic.csv')
def fp(p): return '<0.001' if p < 0.001 else f'{p:.3f}'
def e(k, d=3):
    r = T.loc[k]; return f'{r.est:.{d}f} ({r.lo:.{d}f}–{r.hi:.{d}f})'
Q = R['QUART']; SPL = R['SPL']; GEE = R['GEE']; EV = R['EV']; RES = R['RES']
SD = RES['SD_water']
lab = {'0.0': 'No', '1.0': 'Yes', '2.0': 'Centre 2', '3.0': 'Centre 3', '4.0': 'Centre 4'}
rows = []
for _, r in t1.iterrows():
    c0 = r.iloc[0]
    s = c0.strip()
    if 'centre' in t1.iloc[max(0, _ - 5):_ + 1, 0].str.cat().lower() and s in ('1.0', '2.0', '3.0', '4.0'):
        c0 = '   Centre ' + s[0]
    elif s in lab: c0 = '   ' + lab[s]
    rows.append([c0] + [str(x) for x in r.iloc[1:]])
table1 = {'header': list(t1.columns), 'rows': rows}

m = lambda k: T.loc[k]
t2 = []
for oc, k, meas, lab_ in [('DMFT', 'nb', 'IRR', 'DMFT – negative binomial (IRR)'), ('DMFT', 'ols', 'β', 'DMFT – linear regression, robust SE (β, teeth)'), ('bleed', 'logit', 'OR', 'Gum bleeding – logistic (OR)')]:
    t2.append([lab_, '', '', '', ''])
    for a, al in [('crude', 'Crude'), ('adj1', 'Model 1'), ('adj2', 'Model 2')]:
        cc, mi = m(f'{oc}|{k}|{a}|CC|glass'), m(f'{oc}|{k}|{a}|MI|glass')
        t2.append([f'   {al}', f'{cc.est:.3f} ({cc.lo:.3f}–{cc.hi:.3f})', f'{fp(cc.p)}; n={int(cc.n)}', f'{mi.est:.3f} ({mi.lo:.3f}–{mi.hi:.3f})', f'{fp(mi.p)}; n={int(mi.n)}'])
    sd = m(f'{oc}|{k}|adj2|MI|SD')
    t2.append([f'   Model 2, per 1 SD ({SD:.2f} glasses/day)', '', '', f'{sd.est:.3f} ({sd.lo:.3f}–{sd.hi:.3f})', fp(sd.p)])
table2 = {'header': ['Outcome / model', 'Complete-case estimate (95% CI)', 'P; n', 'Multiple imputation estimate (95% CI)', 'P; n'], 'rows': t2}

t3 = []
rg = Q['DMFT|nb']['ranges']
for key, lab_ in [('DMFT|nb', 'DMFT, IRR'), ('DMFT|ols', 'DMFT, β (teeth)'), ('bleed|logit', 'Gum bleeding, OR')]:
    q = Q[key]; ref = '0 (ref.)' if 'ols' in key else '1.00 (ref.)'
    t3.append([lab_, ref] + [f"{q[x]['est']:.2f} ({q[x]['lo']:.2f}–{q[x]['hi']:.2f})" for x in ['Q2', 'Q3', 'Q4']] + [fp(q['p_trend'])])
table3 = {'header': ['Outcome', f'Q1 {rg[0]}', f'Q2 {rg[1]}', f'Q3 {rg[2]}', f'Q4 {rg[3]}', 'P-trend'], 'rows': t3}

t4 = []
for k, lab_ in [('DMFT|nb|adj2|MI|glass', 'DMFT (IRR)'), ('D|nb|adj2|MI|glass', 'Decayed, D (IRR)'), ('M|nb|adj2|MI|glass', 'Missing, M (IRR)'), ('F|nb|adj2|MI|glass', 'Filled, F (IRR)'),
               ('DMFT|ols|adj2|MI|glass', 'DMFT (β, teeth)'), ('bleed|logit|adj2|MI|glass', 'Gum bleeding, binary (OR)'), ('bleed_ord|ordinal|adj2|MI|glass', 'Gum-bleeding severity, ordinal (OR)'),
               ('bleed_long|gee|adj2|CC|glass', 'Gum bleeding T0–T3, GEE (OR)')]:
    r = m(k); t4.append([lab_, f'{r.est:.3f} ({r.lo:.3f}–{r.hi:.3f})', fp(r.p), fp(r.q_BH), str(int(r.n))])
table4 = {'header': ['Outcome (fully adjusted, per 1 glass/day)', 'Estimate (95% CI)', 'P', 'Benjamini–Hochberg q', 'n'], 'rows': t4}

t5 = []
for a in S[S.outcome == 'DMFT'].analysis:
    d_ = S[(S.outcome == 'DMFT') & (S.analysis == a)].iloc[0]; b_ = S[(S.outcome == 'bleed') & (S.analysis == a)]
    t5.append([a, f'{d_.est:.3f} ({d_.lo:.3f}–{d_.hi:.3f})', fp(d_.p), f'{b_.iloc[0].est:.3f} ({b_.iloc[0].lo:.3f}–{b_.iloc[0].hi:.3f})' if len(b_) else '—', fp(b_.iloc[0].p) if len(b_) else '—'])
table5 = {'header': ['Analysis', 'DMFT IRR (95% CI)', 'P', 'Gum bleeding OR (95% CI)', 'P'], 'rows': t5}

d = m('DMFT|nb|adj2|MI|glass'); b = m('bleed|logit|adj2|MI|glass'); bcc = m('bleed|logit|adj2|CC|glass'); dl = m('DMFT|ols|adj2|MI|glass')
q4 = Q['DMFT|nb']['Q4']; q4o = Q['DMFT|ols']['Q4']; bq4 = Q['bleed|logit']['Q4']
g = GEE['adj2']
n_dmft = int(flow.iloc[6]); n_bl = int(flow.iloc[7])
mis = df[['educ', 'ses_index', 'bmi', 'prev_preg', 'tobacco', 'brush', 'floss', 'diabetes', 'herbal']].isna().mean()
C = dict(
 n_total=int(flow.iloc[0]), n_dmft=n_dmft, n_bl=n_bl, n_cc=int(flow.iloc[8]),
 water_med=f"{df.water.median():.2f}", water_iqr=f"{df.water.quantile(.25):.2f}–{df.water.quantile(.75):.2f}",
 w2=f"{df.W2_annual.median():.2f}", w3=f"{df.W3_annual.median():.2f}",
 dmft_mean=f"{df.DMFT.mean():.1f}", dmft_sd=f"{df.DMFT.std():.1f}", D=f"{df.D.mean():.1f}", M=f"{df.M.mean():.1f}", F=f"{df.F.mean():.1f}",
 bleed0=f"{df.bleed0.mean() * 100:.1f}", bleed3=f"{df.bleed3.mean() * 100:.1f}",
 d=e('DMFT|nb|adj2|MI|glass'), d_p=fp(d.p), dpct=f"{(1 - d.est) * 100:.1f}", dl=e('DMFT|ols|adj2|MI|glass', 2), dsd=e('DMFT|nb|adj2|MI|SD'),
 q4=f"{q4['est']:.2f} ({q4['lo']:.2f}–{q4['hi']:.2f})", q4o=f"{q4o['est']:.2f} ({q4o['lo']:.2f}–{q4o['hi']:.2f})", ptr=fp(Q['DMFT|nb']['p_trend']),
 D_=e('D|nb|adj2|MI|glass'), M_=e('M|nb|adj2|MI|glass'), F_=e('F|nb|adj2|MI|glass'),
 b=e('bleed|logit|adj2|MI|glass'), b_p=fp(b.p), bcc=e('bleed|logit|adj2|CC|glass'), bcc_p=fp(bcc.p), bsd=e('bleed|logit|adj2|MI|SD'),
 bq4=f"{bq4['est']:.2f} ({bq4['lo']:.2f}–{bq4['hi']:.2f})", bptr=fp(Q['bleed|logit']['p_trend']), bord=e('bleed_ord|ordinal|adj2|MI|glass'),
 gee=f"{g['OR']:.3f} ({g['lo']:.3f}–{g['hi']:.3f})", gee_p=f"{g['p']:.2f}", gee_n=g['n_women'], gee_obs=g['n_obs'],
 pnl_d=f"{RES['p_nonlinear_range']['DMFT_nb'][1]:.2f}", pnl_b=f"{RES['p_nonlinear_range']['bleed_logit'][1]:.2f}",
 disp=f"{RES['dispersion_poisson']:.2f}", alpha=f"{RES['nb_alpha']:.3f}",
 ev_d=f"{EV['DMFT|nb|adj2|MI|SD']['E_point']:.2f}", ev_dci=f"{EV['DMFT|nb|adj2|MI|SD']['E_CI']:.2f}", ev_b=f"{EV['bleed|logit|adj2|MI|SD']['E_point']:.2f}", ev_bci=f"{EV['bleed|logit|adj2|MI|SD']['E_CI']:.2f}",
 q_b=fp(T.loc['bleed|logit|adj2|MI|glass'].q_BH), q_d=fp(T.loc['DMFT|nb|adj2|MI|glass'].q_BH),
 tob_miss=f"{mis.tobacco * 100:.0f}", bmi_miss=f"{mis.bmi * 100:.0f}",
 bmi_q1=t1.iloc[5, 1], bmi_q4=t1.iloc[5, 4], ses_var=f"{df.ses_var_explained.iloc[0] * 100:.0f}",
)
json.dump(dict(C=C, tables=dict(t1=table1, t2=table2, t3=table3, t4=table4, t5=table5)), open('content.json', 'w'), ensure_ascii=False, indent=1)
# results workbook
with pd.ExcelWriter('Objective1_results_tables.xlsx') as w:
    pd.DataFrame(table1['rows'], columns=table1['header']).to_excel(w, sheet_name='Table1_characteristics', index=False)
    pd.DataFrame(table2['rows'], columns=table2['header']).to_excel(w, sheet_name='Table2_main_models', index=False)
    pd.DataFrame(table3['rows'], columns=table3['header']).to_excel(w, sheet_name='Table3_quartiles', index=False)
    pd.DataFrame(table4['rows'], columns=table4['header']).to_excel(w, sheet_name='Table4_all_outcomes_FDR', index=False)
    pd.DataFrame(table5['rows'], columns=table5['header']).to_excel(w, sheet_name='Table5_sensitivity', index=False)
    EM.round(4).to_excel(w, sheet_name='Table6_subgroups', index=False)
    T.round(5).to_excel(w, sheet_name='All_model_estimates')
    flow.to_frame('n').to_excel(w, sheet_name='Flow')
print(json.dumps(C, indent=0, ensure_ascii=False))
