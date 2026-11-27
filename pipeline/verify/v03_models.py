"""Re-run every imputation-based model of the IDJ paper on the rebuilt data, using the original definitions
(02_analysis, 03_access, 04_attrition, 05_extra, 07_strengthen, 08_specificity, 10_tables), and compare with the
numbers printed in the manuscript and in Supplementary Tables S1 and S5 (parsed from the submitted .docx).
MI results differ slightly between runs; a recomputed estimate is flagged when the point estimate differs by > 0.05
(or > 0.03 for estimates within 0.8-1.25) or when the q < 0.05 / >= 0.05 classification changes.
Usage: python v03_models.py <project folder> <final package folder>
"""
import sys, os, re, json, warnings
import numpy as np, pandas as pd, docx
import statsmodels.api as sm, statsmodels.formula.api as smf
from statsmodels.imputation.mice import MICEData
from statsmodels.stats.multitest import multipletests
from scipy import stats
warnings.filterwarnings('ignore'); sys.stdout.reconfigure(encoding='utf-8')
PROJ, PKG = sys.argv[1], sys.argv[2]
LOG = open(os.path.join(PROJ, 'results', 'log_verify_models.txt'), 'w', encoding='utf-8')
def say(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); LOG.write(s + '\n'); LOG.flush()

A = pd.read_csv(os.path.join(PROJ, 'data', 'verify_analytic.csv'))
D = A[(A.valid5 == 1) & (A.twin.fillna(0) == 0)].reset_index(drop=True)
D['visit_any'] = D[['visit3', 'visit4', 'visit5']].max(axis=1)
D['brush'], D['floss'], D['bleed'], D['tobacco'] = D.m_brush, D.m_floss, D.m_bleed, D.tobacco_all
D['brush2n'], D['brush3n'], D['brush4n'] = D.brush2 * 2, D.brush3 * 2, D.brush4 * 2      # original coding: 2 = yes, 0 = no
V = ['ctx5', 'pulp5', 'visit_any', 'age', 'ses_q5', 'educ3', 'employed', 'gravidity', 'bmi', 'tobacco', 'diabetes', 'dentvisit', 'center', 'rural3',
     'DMFT', 'D', 'M', 'F', 'bleed', 'brush', 'floss', 'water', 'ssb_gl', 'tea_gl', 'sugar25', 'm_vitd', 'm_vitd_pre', 'm_iron', 'ga_birth', 'bw', 'sex',
     'bf_dur_m', 'excl_bf_m', 'formula12', 'formula_2to3', 'sweets12_d', 'first_tooth_m', 'pacifier12', 'vitad_child12', 'brush2n', 'brush3n', 'brush4n']
X = D[V].astype(float).reset_index(drop=True)
IMP = os.path.join(PROJ, 'data', 'verify_imputed_sets.pkl')
if os.path.exists(IMP):
    sets = pd.read_pickle(IMP); say('loaded imputed sets')
else:
    np.random.seed(2026)
    imp = MICEData(X, k_pmm=5); imp.update_all(10); sets = []
    for i in range(20):
        imp.update_all(5); d = imp.data.copy()
        for c in ['ses_q5', 'educ3', 'employed', 'gravidity', 'tobacco', 'diabetes', 'dentvisit', 'rural3', 'bleed', 'brush', 'floss', 'm_vitd', 'm_vitd_pre',
                  'm_iron', 'sex', 'formula12', 'formula_2to3', 'pacifier12', 'vitad_child12', 'brush2n', 'brush3n', 'brush4n', 'center']:
            d[c] = d[c].round()
        sets.append(d)
    pd.to_pickle(sets, IMP); say('imputed 20 sets')

def derive(d):
    d = d.copy()
    d['ses_c'] = d.ses_q5.clip(1, 5).astype(int); d['educ_c'] = d.educ3.clip(0, 2).astype(int)
    d['dmft5'] = d.DMFT / 5; d['D_any'] = (d.D >= 1).astype(float); d['dmft_hi'] = (d.DMFT >= 15).astype(float)
    d['M2'], d['F2'], d['D2'] = d.M / 2, d.F / 2, d.D / 2
    d['brush_m2'] = (d.brush == 2).astype(float); d['floss_any'] = (d.floss >= 1).astype(float)
    d['preterm'] = (d.ga_birth < 37).astype(float); d['bw500'] = d.bw / 500
    d['bf24'] = (d.bf_dur_m >= 24).astype(float); d['bf6m'] = d.bf_dur_m / 6; d['exclbf6'] = (d.excl_bf_m >= 6).astype(float)
    d['sweets_daily'] = (d.sweets12_d >= 1).astype(float)
    d['brush2_yes'], d['brush3_yes'], d['brush4_yes'] = (d.brush2n == 2).astype(float), (d.brush3n == 2).astype(float), (d.brush4n == 2).astype(float)
    d['grav_c'] = d.gravidity.clip(1, 4).astype(int); d['multip'] = (d.gravidity >= 2).astype(float)
    d['ses_trend'] = d.ses_c
    df_ = d.D + d.F
    d['care4'] = np.where(df_ > 0, 4 * d.F / df_.where(df_ > 0), np.nan)
    d['care_grp'] = np.select([df_ == 0, d.D == 0, d.F == 0], ['none', 'all_treated', 'all_untreated'], 'mixed')
    d['visit5'] = D.visit5.values
    for c in ['sug4', 'sug5', 'vd_preg_any', 'nc_multivit', 'nc_zinc', 'nc_antibiotic', 'nc_antiallergy', 'nc_hosp', 'fruit4', 'veg4', 'staple4', 'dairy4',
              'protein4', 'nonsugar4']:
        d[c] = D[c].values
    return d
sets = [derive(d) for d in sets]

def pool(fs, t, normal=False):
    q = np.array([r.params[t] for r in fs]); u = np.array([r.bse[t] ** 2 for r in fs]); m = len(q)
    qb, W, B = q.mean(), u.mean(), q.var(ddof=1); T = W + (1 + 1 / m) * B; se = np.sqrt(T)
    if normal: z = 1.96; p = 2 * stats.norm.sf(abs(qb / se))
    else:
        r = (1 + 1 / m) * B / W; dfm = (m - 1) * (1 + 1 / r) ** 2 if r > 0 else 1e6; z = stats.t.ppf(.975, dfm); p = 2 * stats.t.sf(abs(qb / se), dfm)
    return np.exp(qb), np.exp(qb - z * se), np.exp(qb + z * se), p
def fit(f, data=None, sub=None, w=None):
    fs = []
    for i, d in enumerate(data or sets):
        dd = d if sub is None else d[sub(d)]
        need = [c for c in ['care4', 'sug4', 'sug5', 'vd_preg_any', 'y'] if re.search(rf'\b{c}\b', f)]
        dd = dd.dropna(subset=need)
        fs.append(smf.glm(f, dd, family=sm.families.Poisson(), freq_weights=None if w is None else w.loc[dd.index].values).fit(cov_type='HC0'))
    return fs
fmt = lambda r: f'{r[0]:.2f} ({r[1]:.2f}–{r[2]:.2f})'
CHK = []
def chk(section, item, reported, est):
    try:
        rep = float(re.match(r'\s*([\d.]+)', str(reported)).group(1)); e = est[0]
        tol = 0.03 if 0.8 <= rep <= 1.25 else 0.05
        ok = abs(rep - e) <= tol + 1e-9
    except Exception: ok = False
    CHK.append(dict(section=section, item=item, reported=reported, recomputed=fmt(est), match='yes' if ok else 'CHECK'))

# ------------------------------------------------------------- exposure-wide (02_analysis.py), compared with Tables S1 and S5
S_ = 'age + C(ses_c) + C(educ_c)'; G = S_ + ' + C(grav_c)'
ADJ = {'SES': 'age', 'EDU': 'age', 'EMP': G, 'ORAL': G, 'DIET': G + ' + bmi', 'SUPP': G + ' + bmi + dentvisit', 'BIRTH': G + ' + tobacco + diabetes + bmi + sex',
       'CHILD': G + ' + dmft5 + sex + employed', 'HYG': G + ' + dmft5 + brush + sex'}
EXPOS = [('SES', 'ses_trend', 'ses_trend', 'SES'), ('SES 5v1', 'C(ses_c)[T.5]', 'C(ses_c)', 'SES'), ('University', 'C(educ_c)[T.2]', 'C(educ_c)', 'EDU'),
 ('Employed', 'employed', 'employed', 'EMP'), ('DMFT/5', 'dmft5', 'dmft5', 'ORAL'), ('DMFT>=15', 'dmft_hi', 'dmft_hi', 'ORAL'), ('D/2', 'D2', 'D2', 'ORAL'),
 ('D>=1', 'D_any', 'D_any', 'ORAL'), ('M/2', 'M2', 'M2', 'ORAL'), ('F/2', 'F2', 'F2', 'ORAL'), ('Bleeding', 'bleed', 'bleed', 'ORAL'), ('Brush>=2', 'brush_m2', 'brush_m2', 'ORAL'),
 ('Floss', 'floss_any', 'floss_any', 'ORAL'), ('Dental visit', 'dentvisit', 'dentvisit', 'ORAL'), ('Water', 'water', 'water', 'DIET'), ('SSB', 'ssb_gl', 'ssb_gl', 'DIET'),
 ('Tea', 'tea_gl', 'tea_gl', 'DIET'), ('Sugar/25g', 'sugar25', 'sugar25', 'DIET'), ('VitD T1', 'm_vitd', 'm_vitd', 'SUPP'), ('VitD pre', 'm_vitd_pre', 'm_vitd_pre', 'SUPP'),
 ('Iron', 'm_iron', 'm_iron', 'SUPP'), ('Multiparity', 'multip', 'multip', 'SES'), ('Tobacco', 'tobacco', 'tobacco', 'ORAL'), ('Diabetes', 'diabetes', 'diabetes', 'ORAL'),
 ('Preterm', 'preterm', 'preterm', 'BIRTH'), ('BW/500', 'bw500', 'bw500', 'BIRTH'), ('BF>=24', 'bf24', 'bf24', 'CHILD'), ('BF/6m', 'bf6m', 'bf6m', 'CHILD'),
 ('ExclBF>=6', 'exclbf6', 'exclbf6', 'CHILD'), ('Formula 12m', 'formula12', 'formula12', 'CHILD'), ('Formula 2-3y', 'formula_2to3', 'formula_2to3', 'CHILD'),
 ('Sweets/day', 'sweets12_d', 'sweets12_d', 'CHILD'), ('Sweets daily', 'sweets_daily', 'sweets_daily', 'CHILD'), ('Pacifier', 'pacifier12', 'pacifier12', 'CHILD'),
 ('Vit A+D drops', 'vitad_child12', 'vitad_child12', 'CHILD'), ('First tooth', 'first_tooth_m', 'first_tooth_m', 'CHILD'), ('Brush 2y', 'brush2_yes', 'brush2_yes', 'HYG'),
 ('Brush 3y', 'brush3_yes', 'brush3_yes', 'HYG'), ('Brush 4y', 'brush4_yes', 'brush4_yes', 'HYG')]
NONPRIM = {'SES 5v1', 'DMFT>=15', 'BF/6m', 'Sweets daily', 'D>=1'}
def exposure_wide(y, adjust=True):
    rows = []
    for lab, term, part, key in EXPOS:
        adj = [a.strip() for a in ADJ[key].split('+')] if adjust else []
        adj = [a for a in adj if not (part.startswith('C(ses_c)') and a.startswith('C(ses_c)')) and not (part.startswith('C(educ_c)') and a.startswith('C(educ_c)'))
               and a != part and not (part == 'multip' and a.startswith('C(grav_c)')) and not (part == 'dmft5' and a == 'dmft5')]
        r = pool(fit(f'{y} ~ {part}' + (' + ' + ' + '.join(adj) if adj else '')), term)
        rows.append(dict(label=lab, est=r[0], lo=r[1], hi=r[2], p=r[3]))
    R = pd.DataFrame(rows); pr = ~R.label.isin(NONPRIM)
    R['q'] = np.nan; R.loc[pr, 'q'] = multipletests(R.loc[pr, 'p'], method='fdr_bh')[1]
    return R
EW = os.path.join(PROJ, 'data', 'verify_exposure_wide.pkl')
if os.path.exists(EW): Radj, Rcr, Rpulp = pd.read_pickle(EW)
else:
    Radj, Rcr, Rpulp = exposure_wide('ctx5'), exposure_wide('ctx5', False), exposure_wide('pulp5'); pd.to_pickle((Radj, Rcr, Rpulp), EW)
say('exposure-wide done')

def supp_table(caption_start):
    d = docx.Document(os.path.join(PKG, 'Supplementary_file_1.docx'))
    body = list(d.element.body.iterchildren()); ti = -1; found = False
    for el in body:
        tag = el.tag.split('}')[1]
        if tag == 'p':
            txt = ''.join(el.itertext())
            if txt.startswith('Table S'): found = txt.startswith(caption_start)   # the latest table caption decides
        if tag == 'tbl':
            ti += 1
            if found: return [[c.text.strip() for c in r.cells] for r in d.tables[ti].rows]
S1, S5 = supp_table('Table S1.'), supp_table('Table S5.')
def compare_table(rows, R, cols, section):
    data = [r for r in rows[1:] if len(r) > 1 and r[1].strip() and r[1] != r[0]]   # skip domain header rows (merged cells)
    say(section, 'rows', len(data), 'models', len(R))
    for row, (_, r) in zip(data, R.iterrows()):
        lab = row[0]
        if section == 'Table S1':
            chk(section, lab + ' | crude', row[1], (Rcr.loc[_, 'est'], Rcr.loc[_, 'lo'], Rcr.loc[_, 'hi']))
            chk(section, lab + ' | adjusted', row[2], (r.est, r.lo, r.hi))
            rq = row[4] if len(row) > 4 else ''
        else:
            chk(section, lab + ' | adjusted', row[1], (r.est, r.lo, r.hi)); rq = row[3] if len(row) > 3 else ''
        if rq:
            same = (float(rq) < 0.05) == (r.q < 0.05)
            CHK.append(dict(section=section + ' q', item=lab, reported=rq, recomputed=f'{r.q:.2f}', match='yes' if same and abs(float(rq) - r.q) < 0.1 else ('CHECK' if same else 'NO')))
def _row(lab, rows):
    return [r for r in rows if r[0] == lab][0]
compare_table(S1, Radj, None, 'Table S1'); compare_table(S5, Rpulp, None, 'Table S5')
say('compared S1/S5; S1 data rows', len([r for r in S1[1:] if r[1].strip()]))

# ------------------------------------------------------------- Table 2 (10_tables.py)
for y, col in [('ctx5', 'any'), ('pulp5', 'pulp')]:
    e = {t: pool(fit(f'{y} ~ C(educ_c) + age'), t) for t in ['C(educ_c)[T.1]', 'C(educ_c)[T.2]']}
    s = {t: pool(fit(f'{y} ~ C(ses_c) + age'), t) for t in [f'C(ses_c)[T.{k}]' for k in (2, 3, 4, 5)]}
    st = pool(fit(f'{y} ~ ses_trend + age'), 'ses_trend')
    cg = {k: pool(fit(f"{y} ~ C(care_grp, Treatment('all_untreated')) + {G}"), f"C(care_grp, Treatment('all_untreated'))[T.{k}]") for k in ('mixed', 'all_treated', 'none')}
    c4 = pool(fit(f'{y} ~ care4 + {G}'), 'care4')
    df_ = {t: pool(fit(f'{y} ~ D2 + F2 + M2 + {G}'), t) for t in ['D2', 'M2', 'F2']}
    rep = {'any': ['1.74 (1.04–2.93)', '2.17 (1.31–3.59)', '1.25 (0.82–1.90)', '1.10 (0.72–1.68)', '1.54 (1.04–2.29)', '1.77 (1.19–2.62)', '1.15 (1.05–1.25)',
                   '1.77 (1.03–3.02)', '1.94 (1.12–3.37)', '1.61 (0.70–3.70)', '1.12 (1.02–1.24)', '0.88 (0.79–0.97)', '0.99 (0.90–1.08)', '1.01 (0.95–1.06)'],
           'pulp': ['1.67 (0.92–3.04)', '1.99 (1.11–3.56)', '1.23 (0.76–2.01)', '1.02 (0.62–1.68)', '1.33 (0.83–2.13)', '1.68 (1.06–2.67)', '1.12 (1.01–1.25)',
                    '1.72 (0.92–3.21)', '1.98 (1.04–3.77)', '1.77 (0.70–4.52)', '1.11 (0.99–1.24)', '0.83 (0.73–0.94)', '0.94 (0.84–1.06)', '0.99 (0.92–1.05)']}[col]
    est = [e['C(educ_c)[T.1]'], e['C(educ_c)[T.2]']] + [s[f'C(ses_c)[T.{k}]'] for k in (2, 3, 4, 5)] + [st, cg['mixed'], cg['all_treated'], cg['none'], c4,
                                                                                                         df_['D2'], df_['M2'], df_['F2']]
    labs = ['Diploma', 'University', 'SES Q2', 'SES Q3', 'SES Q4', 'SES Q5', 'SES per quintile', 'Untreated+restored', 'Only restored', 'No D or F',
            'Care index /25', 'D per 2', 'M per 2', 'F per 2']
    for l, r_, e_ in zip(labs, rep, est): chk(f'Table 2 ({col})', l, r_, e_)
say('Table 2 done')

# ------------------------------------------------------------- Table 3 A decomposition (5-y visit) and B negative controls
for lab, f, t, rv, rt, rr in [('Diploma', 'C(educ_c) + age', 'C(educ_c)[T.1]', '1.74 (1.09–2.76)', '1.02 (0.80–1.30)', '1.74 (1.04–2.93)'),
                              ('University', 'C(educ_c) + age', 'C(educ_c)[T.2]', '2.17 (1.38–3.40)', '1.02 (0.80–1.29)', '2.17 (1.31–3.59)'),
                              ('SES per quintile', 'ses_trend + age', 'ses_trend', '1.17 (1.08–1.26)', '0.99 (0.95–1.03)', '1.15 (1.05–1.25)'),
                              ('Care index /25', 'care4 + ' + G, 'care4', '1.03 (0.95–1.12)', '1.10 (1.03–1.17)', '1.12 (1.02–1.24)'),
                              ('D per 2', 'D2 + F2 + M2 + ' + G, 'D2', '0.95 (0.87–1.04)', '0.93 (0.87–0.99)', '0.88 (0.79–0.97)')]:
    chk('Table 3A visit', lab, rv, pool(fit(f'visit5 ~ {f}'), t))
    chk('Table 3A treated|visited', lab, rt, pool(fit(f'ctx5 ~ {f}', sub=lambda d: d.visit5 == 1), t))
    chk('Table 3A treatment', lab, rr, pool(fit(f'ctx5 ~ {f}'), t))
for k, rs, ru in [('nc_multivit', '1.24 (1.14–1.35)', '2.55 (1.55–4.22)'), ('nc_zinc', '1.08 (0.95–1.21)', '1.32 (0.76–2.29)'),
                  ('nc_antibiotic', '0.99 (0.97–1.01)', '1.02 (0.94–1.11)'), ('nc_antiallergy', '1.02 (0.99–1.04)', '1.10 (0.99–1.23)'),
                  ('nc_hosp', '0.89 (0.75–1.06)', '0.55 (0.30–1.03)')]:
    ds = [d.assign(y=d[k]) for d in sets]
    chk('Table 3B', k + ' | SES', rs, pool(fit('y ~ ses_trend + age', data=ds), 'ses_trend', normal=True))
    chk('Table 3B', k + ' | university', ru, pool(fit('y ~ C(educ_c) + age', data=ds), 'C(educ_c)[T.2]', normal=True))
say('Table 3 done')

# ------------------------------------------------------------- results text: vitamin D, child sugar and specificity
chk('Text', 'Vitamin D any time in pregnancy', '1.01 (0.77–1.34)', pool(fit(f'ctx5 ~ vd_preg_any + {G} + bmi + dentvisit'), 'vd_preg_any'))
chk('Text', 'Child sugar at 4 y per time/day', '1.11 (1.03–1.20)', pool(fit(f'ctx5 ~ sug4 + {G} + dmft5 + sex + brush'), 'sug4'))
G8 = G + ' + dmft5 + sex + brush'
for g, rep in [('fruit4', '1.22'), ('veg4', '1.17'), ('staple4', '1.16'), ('protein4', '1.15'), ('sug4', '1.18')]:
    ds = [d.assign(y=d[g] / D[g].std()).dropna(subset=[g]) for d in sets]
    chk('Text (per SD)', g, rep, pool(fit(f'ctx5 ~ y + {G8}', data=ds), 'y', normal=True))
ds = [d.assign(y=d.sug4 / D.sug4.std()).dropna(subset=['sug4', 'nonsugar4']) for d in sets]
r_ = pool(fit(f'ctx5 ~ sug4 + nonsugar4 + {G8}', data=[d.dropna(subset=['sug4', 'nonsugar4']) for d in sets]), 'sug4')
chk('Text', 'Sugar adjusted for non-sugary foods (per time/day)', '1.09 (0.94–1.26)', r_)
for k, rep in [('nc_multivit', '1.10'), ('nc_zinc', '1.20')]:
    ds = [d.assign(y=d[k]).dropna(subset=['sug4']) for d in sets]
    chk('Text', f'Sugar 4 y -> {k}', rep, pool(fit(f'y ~ sug4 + {G} + sex', data=ds), 'sug4', normal=True))

# ------------------------------------------------------------- sensitivity (04_attrition.py) and center adjustment
S = A[A.twin.fillna(0) == 0].copy()
born = S[S.ga_birth.notna() | S.bw.notna() | S.sex.notna()].copy()
for c in ['ses_q5', 'educ3', 'age', 'DMFT', 'D', 'F', 'gravidity', 'water']: born[c] = born[c].fillna(born[c].median())
born['center'] = born.center.fillna(born.center.mode()[0])
m = smf.logit('valid5 ~ C(ses_q5) + C(educ3) + age + DMFT + D + F + C(center) + gravidity + water', born).fit(disp=0)
born['ps'] = m.predict(born); pm = born.valid5.mean()
wmap = pd.Series((pm / born.ps).values, index=born.PID.values)
w = pd.Series(D.PID.map(wmap).fillna(1).values)
chk('Sensitivity IPW', 'University', '2.06 (1.28–3.31)', pool(fit('ctx5 ~ C(educ_c) + age', w=w), 'C(educ_c)[T.2]', normal=True))
chk('Sensitivity IPW', 'SES per quintile', '1.14 (1.05–1.23)', pool(fit('ctx5 ~ ses_trend + age', w=w), 'ses_trend', normal=True))
X0 = D.copy(); X0['educ_c'] = X0.educ3; X0['ses_trend'] = X0.ses_q5; X0['D2'] = X0.D / 2; X0['grav_c'] = X0.gravidity.clip(1, 4)
r = smf.glm('ctx5 ~ C(educ_c) + age', X0.dropna(subset=['ses_trend', 'educ_c', 'D2', 'grav_c']), family=sm.families.Poisson()).fit(cov_type='HC0')
chk('Sensitivity complete case', 'University', '2.21 (1.31–3.72)', np.exp([r.params['C(educ_c)[T.2.0]'], *r.conf_int().loc['C(educ_c)[T.2.0]']]))
chk('Sensitivity center', 'University (+ center, rural)', '2.00 (1.20–3.32)', pool(fit('ctx5 ~ C(educ_c) + age + C(center) + rural3'), 'C(educ_c)[T.2]'))
chk('Sensitivity center', 'Maternal D per 2 (+ center)', '0.82 (0.74–0.92)', pool(fit(f'ctx5 ~ D2 + {G} + C(center) + rural3'), 'D2'))

R = pd.DataFrame(CHK); R.to_csv(os.path.join(PROJ, 'results', 'verify_models.csv'), index=False, encoding='utf-8-sig')
pd.set_option('display.width', 250)
say(R.to_string(index=False))
say('\nflagged:', int((R.match != 'yes').sum()), 'of', len(R))
