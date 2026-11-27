"""Checks that do not depend on imputation: flow, descriptive counts, Table 1, observed percentages in Tables 2-3,
longitudinal descriptives and GEE models (Table 4, available-case), complete-case sensitivity.
Writes results/verify_deterministic.csv with reported vs recomputed values.
Usage: python v02_deterministic.py <project folder>
"""
import sys, os, json, warnings
import numpy as np, pandas as pd
import statsmodels.api as sm, statsmodels.formula.api as smf
from scipy import stats
warnings.filterwarnings('ignore'); sys.stdout.reconfigure(encoding='utf-8')
PROJ = sys.argv[1]
A = pd.read_csv(os.path.join(PROJ, 'data', 'verify_analytic.csv'))
flow = pd.read_csv(os.path.join(PROJ, 'results', 'flow.csv'), index_col=0).n
S = A[A.twin.fillna(0) == 0].copy()                       # singleton mothers/children
D = S[S.valid5 == 1].copy()
D['care'] = (100 * D.F / (D.D + D.F)).where((D.D + D.F) > 0)
D['brush_m2'] = (D.m_brush == 2).astype(float).where(D.m_brush.notna())
D['preterm'] = (D.ga_birth < 37).astype(float).where(D.ga_birth.notna())
D['multip'] = (D.gravidity >= 2).astype(float).where(D.gravidity.notna())
OUT = []
def chk(section, item, reported, recomputed, tol=0.0):
    try: ok = abs(float(reported) - float(recomputed)) <= tol + 1e-9
    except Exception: ok = str(reported) == str(recomputed)
    OUT.append(dict(section=section, item=item, reported=reported, recomputed=recomputed, match='yes' if ok else 'NO'))

# ---------------- flow and outcome counts
chk('Flow', 'Women enrolled', 3110, int(flow['Mothers in base form']))
chk('Flow', 'Singleton pregnancies', 3090, int((A.twin.fillna(0) == 0).sum() - (A.born == 0).sum() * 0) if False else np.nan)
chk('Flow', 'Children with a 5-year form (singleton)', 1199, int(((S.has_f5 == 1)).sum()))
chk('Flow', 'Valid dental-care answer', 870, len(D))
n = len(D)
for item, rep, v in [('Visited a dentist for a dental problem', 273, D.visit5.sum()), ('Any treatment', 222, D.ctx5.sum()),
                     ('Filling', 156, D.tx_fill.sum()), ('Pulp therapy', 138, D.tx_endo.sum()), ('Extraction', 59, D.tx_ext.sum()),
                     ('Pulp therapy or extraction', 165, D.pulp5.sum()), ('Fissure sealing', 5, D.tx_seal.sum())]:
    chk('Outcome counts', item, rep, int(v))
chk('Outcome counts', 'Visited %', 31.4, round(100 * D.visit5.mean(), 1))
chk('Outcome counts', 'Treated %', 25.5, round(100 * D.ctx5.mean(), 1))
chk('Outcome counts', 'Treated among visitors %', 81.3, round(100 * D.loc[D.visit5 == 1, 'ctx5'].mean(), 1))
chk('Supplement S1', 'Valid 5-y answer: yes / no', '273/597', f'{int(D.visit5.sum())}/{int((D.visit5 == 0).sum())}')

# ---------------- participants paragraph and Table 1
chk('Participants', 'Mean maternal age', 28.6, round(D.age.mean(), 1))
chk('Participants', 'University education %', 50.1, round(100 * (D.educ3 == 2).sum() / D.educ3.notna().sum(), 1))
for k, rep in [('DMFT', 11.3), ('D', 2.3), ('M', 3.3), ('F', 5.6)]: chk('Participants', f'Mean {k}', rep, round(D[k].mean(), 1))
chk('Participants', 'Dental visit during pregnancy %', 8.8, round(100 * D.dentvisit.mean(), 1))
U, T = D[D.ctx5 == 0], D[D.ctx5 == 1]
chk('Table 1', 'n untreated / treated', '648/222', f'{len(U)}/{len(T)}')
def ms(x, d=1): x = x.dropna(); return f'{x.mean():.{d}f} ({x.std():.{d}f})'
def cnt(x, val=1): x = x.dropna(); return f'{int((x == val).sum())} ({100 * (x == val).mean():.1f})'
def mw(v): return round(stats.mannwhitneyu(U[v].dropna(), T[v].dropna()).pvalue, 2)
def chi(v): return round(stats.chi2_contingency(pd.crosstab(D.ctx5, D[v]))[1], 2)
rows = [('Age, years', ms(U.age), ms(T.age), mw('age'), '28.5 (5.4)', '29.0 (5.3)', 0.35),
        ('Below diploma', cnt(U.educ3, 0), cnt(T.educ3, 0), chi('educ3'), '86 (13.4)', '14 (6.4)', 0.004),
        ('Diploma', cnt(U.educ3, 1), cnt(T.educ3, 1), None, '252 (39.2)', '79 (35.9)', None),
        ('University', cnt(U.educ3, 2), cnt(T.educ3, 2), None, '305 (47.4)', '127 (57.7)', None)]
for q, ru, rt in [(1, '121 (18.8)', '29 (13.2)'), (2, '134 (20.8)', '42 (19.1)'), (3, '157 (24.4)', '42 (19.1)'), (4, '133 (20.7)', '55 (25.0)'), (5, '99 (15.4)', '52 (23.6)')]:
    rows.append((f'SES Q{q}', cnt(U.ses_q5, q), cnt(T.ses_q5, q), chi('ses_q5') if q == 1 else None, ru, rt, 0.01 if q == 1 else None))
rows += [('Employed', cnt(U.employed), cnt(T.employed), chi('employed'), '89 (15.3)', '34 (18.1)', 0.43),
         ('Multiparous', cnt(U.multip), cnt(T.multip), chi('multip'), '441 (69.4)', '140 (63.6)', 0.13),
         ('DMFT', ms(U.DMFT), ms(T.DMFT), mw('DMFT'), '11.3 (5.7)', '11.1 (5.0)', 0.98),
         ('Decayed (D)', ms(U.D), ms(T.D), mw('D'), '2.4 (2.8)', '1.8 (2.0)', 0.02),
         ('Missing (M)', ms(U.M), ms(T.M), mw('M'), '3.4 (2.7)', '3.2 (2.4)', 0.57),
         ('Filled (F)', ms(U.F), ms(T.F), mw('F'), '5.4 (4.6)', '6.1 (4.3)', 0.02),
         ('Care index %', ms(U.care), ms(T.care), mw('care'), '63.5 (36.1)', '72.9 (29.6)', 0.007),
         ('Gum bleeding', cnt(U.m_bleed), cnt(T.m_bleed), chi('m_bleed'), '233 (36.8)', '69 (31.7)', 0.20),
         ('Brushing >=2/day', cnt(U.brush_m2), cnt(T.brush_m2), chi('brush_m2'), '114 (18.0)', '29 (13.3)', 0.14),
         ('Dental visit in pregnancy', cnt(U.dentvisit), cnt(T.dentvisit), chi('dentvisit'), '48 (8.3)', '19 (10.4)', 0.47),
         ('Plain water', ms(U.water), ms(T.water), mw('water'), '3.3 (1.9)', '3.3 (2.3)', 0.91),
         ('Boy', cnt(U.sex), cnt(T.sex), chi('sex'), '326 (51.0)', '113 (51.1)', 1.00),
         ('Preterm', cnt(U.preterm), cnt(T.preterm), chi('preterm'), '52 (8.1)', '23 (10.5)', 0.35),
         ('Birth weight', ms(U.bw, 0), ms(T.bw, 0), mw('bw'), '3089 (429)', '3174 (434)', 0.01),
         ('Breastfeeding months, median (IQR)', f'{D.bf_dur_m.median():.0f} ({D.bf_dur_m.quantile(.25):.0f}–{D.bf_dur_m.quantile(.75):.0f})', '', mw('bf_dur_m'), '22 (18–24)', '', 0.85),
         ('Brushing at 5 y', cnt(U.brush5), cnt(T.brush5), chi('brush5'), '376 (86.4)', '123 (84.8)', 0.73)]
for lab, u, t, p, ru, rt, rp in rows:
    chk('Table 1', lab + ' | no treatment', ru, u)
    if rt: chk('Table 1', lab + ' | treatment', rt, t)
    if rp is not None and p is not None: chk('Table 1', lab + ' | P', rp, p, tol=0.015 if rp >= 0.1 else 0.0051)
chk('Table 1 note', 'Dental visit in pregnancy missing', 111, int(D.dentvisit.isna().sum()))
chk('Table 1 note', 'Brushing at 5 y asked of', 580, int(D.brush5.notna().sum()))

# ---------------- Table 2 and 3 observed percentages
for lab, cond, rep in [('Below diploma', D.educ3 == 0, '14/100 (14.0)'), ('Diploma', D.educ3 == 1, '79/331 (23.9)'), ('University', D.educ3 == 2, '127/432 (29.4)')] + \
                      [(f'SES Q{q}', D.ses_q5 == q, r) for q, r in [(1, '29/150 (19.3)'), (2, '42/176 (23.9)'), (3, '42/199 (21.1)'), (4, '55/188 (29.3)'), (5, '52/151 (34.4)')]]:
    g = D[cond]; chk('Table 2 observed', lab, rep, f'{int(g.ctx5.sum())}/{len(g)} ({100 * g.ctx5.mean():.1f})')
grp = np.select([(D.D + D.F) == 0, D.D == 0, D.F == 0], ['none', 'all_treated', 'all_untreated'], 'mixed')
grp = pd.Series(grp, index=D.index).where(D.D.notna() & D.F.notna())
for k, rep in [('all_untreated', '13/101 (12.9)'), ('mixed', '122/462 (26.4)'), ('all_treated', '64/216 (29.6)'), ('none', '7/34 (20.6)')]:
    g = D[grp == k]; chk('Table 2 observed', 'Caries pattern: ' + k, rep, f'{int(g.ctx5.sum())}/{len(g)} ({100 * g.ctx5.mean():.1f})')
chk('Table 2 note', 'Caries pattern missing', 57, int(grp.isna().sum()))
chk('Table 2 note', 'Care index n (D+F>0)', 836, int(D.care.notna().sum()))
for k, rep in [('nc_multivit', 28.0), ('nc_zinc', 14.7), ('nc_antibiotic', 87.9), ('nc_antiallergy', 84.3), ('nc_hosp', 7.8)]:
    chk('Table 3 prevalence', k, rep, round(100 * D[k].mean(), 1))

# ---------------- longitudinal (06_long.py), singletons, all children
L0 = S.copy()
L0['ses'] = L0.ses_q5; L0['univ'] = (L0.educ3 == 2).astype(float).where(L0.educ3.notna())
L0['D2'] = L0.D / 2; L0['F2'] = L0.F / 2; L0['grav'] = L0.gravidity.clip(1, 4); L0['sexc'] = L0.sex
L0['brush'] = L0.m_brush
for a in (2, 3, 4, 5): L0[f'b{a}'] = L0[f'brush{a}']
for a, rep in [(3, 9.9), (4, 18.1), (5, 31.4)]: chk('Longitudinal', f'Visited by {a} y %', rep, round(100 * L0[f'visit{a}'].mean(), 1))
for a, rep in [(2, 36.0), (5, 85.8)]: chk('Longitudinal', f'Brushing at {a} y %', rep, round(100 * L0[f'b{a}'].mean(), 1))
rows = []
for a in (3, 4, 5):
    d = L0[['PID', 'age', 'ses', 'univ', 'educ3', 'D2', 'F2', 'grav', 'sexc']].copy()
    d['wave'] = a; d['visit'] = L0[f'visit{a}']; d['brush_lag'] = L0[f'b{a - 1}']; rows.append(d)
L = pd.concat(rows).dropna(subset=['visit']).sort_values(['PID', 'wave']).reset_index(drop=True)
L['tc'] = L.wave - 3; L['pid'] = pd.factorize(L.PID)[0]
chk('Longitudinal', 'Children with >=1 answer', 1401, L.pid.nunique()); chk('Longitudinal', 'Child-waves', 2949, len(L))
chk('Longitudinal', 'Children with all three waves', 496, int((L.groupby('pid').wave.count() == 3).sum()))
def gee(f, d, terms):
    need = [v for v in ['visit', 'ses', 'educ3', 'D2', 'F2', 'grav', 'sexc', 'age', 'univ', 'brush_lag'] if v in f]
    d = d.dropna(subset=need)
    m = smf.gee(f, 'pid', d, family=sm.families.Poisson(), cov_struct=sm.cov_struct.Exchangeable()).fit()
    ci = m.conf_int()
    return {t: f'{np.exp(m.params[t]):.2f} ({np.exp(ci.loc[t, 0]):.2f}–{np.exp(ci.loc[t, 1]):.2f})' for t in terms}, f'{d.pid.nunique():,}/{len(d):,}'
base = 'visit ~ C(wave) + age + C(grav) + sexc'
r, nn = gee(base + ' + ses', L, ['ses', 'C(wave)[T.4]', 'C(wave)[T.5]'])
chk('Table 4', 'M1 SES per quintile', '1.13 (1.06–1.21)', r['ses']); chk('Table 4', 'Age 4 vs 3', '1.89 (1.56–2.30)', r['C(wave)[T.4]'])
chk('Table 4', 'Age 5 vs 3', '3.32 (2.73–4.05)', r['C(wave)[T.5]']); chk('Table 4', 'M1 SES n', '1,328/2,826', nn)
r, nn = gee(base + ' + C(educ3)', L, ['C(educ3)[T.1.0]', 'C(educ3)[T.2.0]'])
chk('Table 4', 'M1 diploma', '1.71 (1.16–2.53)', r['C(educ3)[T.1.0]']); chk('Table 4', 'M1 university', '2.17 (1.48–3.18)', r['C(educ3)[T.2.0]'])
chk('Table 4', 'M1 education n', '1,320/2,805', nn)
r, nn = gee(base + ' + ses + C(educ3) + D2 + F2', L, ['ses', 'C(educ3)[T.2.0]', 'D2', 'F2'])
chk('Table 4', 'M2 SES', '1.05 (0.98–1.13)', r['ses']); chk('Table 4', 'M2 university', '1.72 (1.15–2.59)', r['C(educ3)[T.2.0]'])
chk('Table 4', 'M2 decayed per 2', '0.94 (0.87–1.02)', r['D2']); chk('Table 4', 'M2 filled per 2', '1.04 (1.00–1.08)', r['F2']); chk('Table 4', 'M2 n', '1,247/2,643', nn)
r, nn = gee(base + ' + ses + C(educ3) + D2 + F2 + brush_lag', L, ['brush_lag'])
chk('Table 4', 'M3 brushing at previous wave', '1.54 (1.17–2.02)', r['brush_lag']); chk('Table 4', 'M3 n', '987/1,627', nn)
r, nn = gee(base + ' + ses*tc', L, ['ses:tc']); chk('Table 4', 'SES x age', '0.98 (0.92–1.05)', r['ses:tc'])
r, nn = gee(base + ' + univ*tc', L, ['univ:tc']); chk('Table 4', 'University x age', '0.86 (0.71–1.04)', r['univ:tc'])
full = L.groupby('pid').wave.transform('count') == 3
r, nn = gee(base + ' + ses + C(educ3) + D2 + F2', L[full], ['ses', 'C(educ3)[T.2.0]'])
chk('Table 4', 'All 3 waves SES', '1.13 (1.00–1.28)', r['ses']); chk('Table 4', 'All 3 waves university', '1.50 (0.85–2.63)', r['C(educ3)[T.2.0]'])
chk('Table 4', 'All 3 waves n', '444/1,332', nn)
B = []
for a in (2, 3, 4, 5):
    d = L0[['PID', 'age', 'ses', 'educ3', 'grav', 'sexc', 'brush']].copy(); d['wave'] = a; d['b'] = L0[f'b{a}']; B.append(d)
B = pd.concat(B).dropna(subset=['b', 'educ3', 'ses']).sort_values(['PID', 'wave']); B['pid'] = pd.factorize(B.PID)[0]
Bm = B.dropna(subset=['brush', 'age', 'grav', 'sexc'])
m = smf.gee('b ~ C(wave) + C(educ3) + ses + age + C(grav) + sexc + brush', 'pid', Bm, family=sm.families.Poisson(), cov_struct=sm.cov_struct.Exchangeable()).fit()
ci = m.conf_int(); fm = lambda t: f'{np.exp(m.params[t]):.2f} ({np.exp(ci.loc[t, 0]):.2f}–{np.exp(ci.loc[t, 1]):.2f})'
chk('Table 4', 'Brushing: university', '1.22 (1.06–1.41)', fm('C(educ3)[T.2.0]')); chk('Table 4', 'Brushing: SES', '1.06 (1.03–1.09)', fm('ses'))
chk('Table 4', 'Brushing: maternal brushing', '1.23 (1.16–1.31)', fm('brush')); chk('Table 4', 'Brushing: age 5 vs 2', '2.29 (2.11–2.49)', fm('C(wave)[T.5]'))
chk('Table 4', 'Brushing n (as reported: before dropping missing covariates)', '1,466/3,089', f'{B.pid.nunique():,}/{len(B):,}')
chk('Table 4', 'Brushing n (model actually fitted)', '1,466/3,089', f'{Bm.pid.nunique():,}/{len(Bm):,}')

R = pd.DataFrame(OUT); R.to_csv(os.path.join(PROJ, 'results', 'verify_deterministic.csv'), index=False, encoding='utf-8-sig')
pd.set_option('display.width', 250); pd.set_option('display.max_colwidth', 60)
print(R.to_string(index=False))
print('\nMISMATCHES:', (R.match == 'NO').sum(), 'of', len(R))
