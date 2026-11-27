"""Risk factors for caries treatment by age 5 (parent-reported filling, extraction or pulp therapy).
Modified Poisson regression (log link, robust SE) -> risk ratios; each exposure adjusted for its own
DAG-based confounder set; covariates multiply imputed (MICE, PMM, 20 sets); Benjamini-Hochberg FDR."""
import pandas as pd, numpy as np, warnings, json
import statsmodels.api as sm, statsmodels.formula.api as smf
from statsmodels.imputation.mice import MICEData
warnings.filterwarnings('ignore')
rng = np.random.default_rng(2026)
A = pd.read_csv('out/child_analytic.csv')
D = A[A.has5 == 1].copy()
D = D[D.twin.fillna(0) == 0]            # singletons
D.loc[D.dmft_implausible == 1, ['DMFT', 'D', 'M', 'F']] = np.nan
code = {'no': 0, 'sometimes': 1, 'yes': 2}
for c in ['brush2', 'brush3', 'brush4', 'brush5']: D[c + 'n'] = D[c].map(code)
D['sex'] = D.sex.map({3: 0, 4: 1})
V = ['ctx5', 'pulp5', 'visit_any', 'age', 'ses_q5', 'educ3', 'employed', 'gravidity', 'bmi', 'tobacco', 'diabetes', 'dentvisit', 'center', 'rural3',
     'DMFT', 'D', 'M', 'F', 'bleed', 'brush', 'floss', 'water', 'ssb_gl', 'tea_gl', 'sugar25', 'm_vitd', 'm_vitd_pre', 'm_iron', 'ga_birth', 'bw', 'sex',
     'bf_dur_m', 'excl_bf_m', 'formula12', 'formula_2to3', 'sweets12_d', 'first_tooth_m', 'pacifier12', 'vitad_child12', 'brush2n', 'brush3n', 'brush4n']
X = D[V].astype(float).reset_index(drop=True)
print('n =', len(X), 'events =', int(X.ctx5.sum()))
miss = X.isna().mean().sort_values(ascending=False); miss.to_csv('out/missing.csv')

# ---------------- multiple imputation (outcomes used as predictors, never imputed: they are complete)
M_IMP = 20
imp = MICEData(X, k_pmm=5)
for c in X.columns:
    if X[c].isna().any(): imp.set_imputer(c, formula=' + '.join([v for v in X.columns if v != c]))
sets = []
imp.update_all(10)
for i in range(M_IMP):
    imp.update_all(5)
    d = imp.data.copy()
    for c in ['ses_q5', 'educ3', 'employed', 'gravidity', 'tobacco', 'diabetes', 'dentvisit', 'rural3', 'bleed', 'brush', 'floss', 'm_vitd', 'm_vitd_pre', 'm_iron',
              'sex', 'formula12', 'formula_2to3', 'pacifier12', 'vitad_child12', 'brush2n', 'brush3n', 'brush4n']:
        d[c] = d[c].round()
    sets.append(d)
print('imputed')

def derive(d):
    d = d.copy()
    d['ses_c'] = d.ses_q5.clip(1, 5).astype(int); d['educ_c'] = d.educ3.clip(0, 2).astype(int)
    d['dmft5'] = d.DMFT / 5; d['D_any'] = (d.D >= 1).astype(float); d['dmft_hi'] = (d.DMFT >= 15).astype(float)
    d['M2'] = d.M / 2; d['F2'] = d.F / 2; d['D2'] = d.D / 2
    d['brush_m2'] = (d.brush == 2).astype(float); d['floss_any'] = (d.floss >= 1).astype(float)
    d['preterm'] = (d.ga_birth < 37).astype(float); d['bw500'] = d.bw / 500
    d['bf24'] = (d.bf_dur_m >= 24).astype(float); d['bf6m'] = d.bf_dur_m / 6
    d['exclbf6'] = (d.excl_bf_m >= 6).astype(float)
    d['sweets_daily'] = (d.sweets12_d >= 1).astype(float)
    d['brush2_yes'] = (d.brush2n == 2).astype(float); d['brush3_yes'] = (d.brush3n == 2).astype(float); d['brush4_yes'] = (d.brush4n == 2).astype(float)
    d['grav_c'] = d.gravidity.clip(1, 4).astype(int)
    d['multip'] = (d.gravidity >= 2).astype(float)
    d['ses_trend'] = d.ses_c; d['educ_univ'] = (d.educ_c == 2).astype(float); d['educ_low'] = (d.educ_c == 0).astype(float)
    return d
sets = [derive(d) for d in sets]

S = 'age + C(ses_c) + C(educ_c)'
G = S + ' + C(grav_c)'
ADJ = {
 'SES': 'age', 'EDU': 'age', 'EMP': G,
 'ORAL': G, 'DIET': G + ' + bmi', 'SUPP': G + ' + bmi + dentvisit', 'BIRTH': G + ' + tobacco + diabetes + bmi + sex',
 'CHILD': G + ' + dmft5 + sex + employed', 'HYG': G + ' + dmft5 + brush + sex'}
EXPOS = [  # (label, domain, term(s) tested, formula part, adjustment key)
 ('SES quintile, per quintile higher (trend)', 'Socioeconomic', 'ses_trend', 'ses_trend', 'SES'),
 ('SES: very high vs very low', 'Socioeconomic', 'C(ses_c)[T.5]', 'C(ses_c)', 'SES'),
 ('Education: university vs below diploma', 'Socioeconomic', 'C(educ_c)[T.2]', 'C(educ_c)', 'EDU'),
 ('Employed outside home in pregnancy', 'Socioeconomic', 'employed', 'employed', 'EMP'),
 ('Maternal DMFT, per 5 teeth', 'Maternal oral health', 'dmft5', 'dmft5', 'ORAL'),
 ('Maternal DMFT >=15 vs <15', 'Maternal oral health', 'dmft_hi', 'dmft_hi', 'ORAL'),
 ('Maternal decayed teeth, per 2', 'Maternal oral health', 'D2', 'D2', 'ORAL'),
 ('Maternal untreated decay (D>=1)', 'Maternal oral health', 'D_any', 'D_any', 'ORAL'),
 ('Maternal missing teeth, per 2', 'Maternal oral health', 'M2', 'M2', 'ORAL'),
 ('Maternal filled teeth, per 2', 'Maternal oral health', 'F2', 'F2', 'ORAL'),
 ('Maternal gum bleeding', 'Maternal oral health', 'bleed', 'bleed', 'ORAL'),
 ('Maternal brushing >=2/day', 'Maternal oral health', 'brush_m2', 'brush_m2', 'ORAL'),
 ('Maternal flossing (any)', 'Maternal oral health', 'floss_any', 'floss_any', 'ORAL'),
 ('Maternal dental visit in pregnancy', 'Maternal oral health', 'dentvisit', 'dentvisit', 'ORAL'),
 ('Maternal plain water, per glass/day', 'Maternal diet in pregnancy', 'water', 'water', 'DIET'),
 ('Maternal sugar-sweetened beverages, per glass/day', 'Maternal diet in pregnancy', 'ssb_gl', 'ssb_gl', 'DIET'),
 ('Maternal tea, per glass/day', 'Maternal diet in pregnancy', 'tea_gl', 'tea_gl', 'DIET'),
 ('Maternal total sugar, per 25 g/day', 'Maternal diet in pregnancy', 'sugar25', 'sugar25', 'DIET'),
 ('Vitamin D supplement, first trimester', 'Maternal supplements', 'm_vitd', 'm_vitd', 'SUPP'),
 ('Vitamin D supplement, year before pregnancy', 'Maternal supplements', 'm_vitd_pre', 'm_vitd_pre', 'SUPP'),
 ('Iron supplement, first trimester', 'Maternal supplements', 'm_iron', 'm_iron', 'SUPP'),
 ('Multiparity (gravidity >=2)', 'Pregnancy and birth', 'multip', 'multip', 'SES'),
 ('Tobacco exposure in pregnancy', 'Pregnancy and birth', 'tobacco', 'tobacco', 'ORAL'),
 ('Maternal diabetes', 'Pregnancy and birth', 'diabetes', 'diabetes', 'ORAL'),
 ('Preterm birth (<37 weeks)', 'Pregnancy and birth', 'preterm', 'preterm', 'BIRTH'),
 ('Birth weight, per 500 g', 'Pregnancy and birth', 'bw500', 'bw500', 'BIRTH'),
 ('Breastfeeding >=24 months', 'Infant feeding and diet', 'bf24', 'bf24', 'CHILD'),
 ('Breastfeeding duration, per 6 months', 'Infant feeding and diet', 'bf6m', 'bf6m', 'CHILD'),
 ('Exclusive breastfeeding >=6 months', 'Infant feeding and diet', 'exclbf6', 'exclbf6', 'CHILD'),
 ('Formula feeding at 12 months', 'Infant feeding and diet', 'formula12', 'formula12', 'CHILD'),
 ('Formula feeding at 2-3 years', 'Infant feeding and diet', 'formula_2to3', 'formula_2to3', 'CHILD'),
 ('Sweet snacks/drinks at 12 months, per time/day', 'Infant feeding and diet', 'sweets12_d', 'sweets12_d', 'CHILD'),
 ('Sweet snacks/drinks at 12 months, daily', 'Infant feeding and diet', 'sweets_daily', 'sweets_daily', 'CHILD'),
 ('Pacifier use at 12 months', 'Infant feeding and diet', 'pacifier12', 'pacifier12', 'CHILD'),
 ('Vitamin A+D drops at 12 months', 'Infant feeding and diet', 'vitad_child12', 'vitad_child12', 'CHILD'),
 ('Age at first tooth, per month later', 'Child oral health and hygiene', 'first_tooth_m', 'first_tooth_m', 'CHILD'),
 ('Tooth-brushing at 2 years', 'Child oral health and hygiene', 'brush2_yes', 'brush2_yes', 'HYG'),
 ('Tooth-brushing at 3 years', 'Child oral health and hygiene', 'brush3_yes', 'brush3_yes', 'HYG'),
 ('Tooth-brushing at 4 years', 'Child oral health and hygiene', 'brush4_yes', 'brush4_yes', 'HYG'),
]
def fit(d, f, w=None):
    m = smf.glm(f, d, family=sm.families.Poisson(), freq_weights=w)
    return m.fit(cov_type='HC0')
def pool(fs, term):
    q = np.array([r.params[term] for r in fs]); u = np.array([r.bse[term] ** 2 for r in fs])
    m = len(q); qb = q.mean(); W = u.mean(); B = q.var(ddof=1); T = W + (1 + 1 / m) * B
    from scipy import stats
    r = (1 + 1 / m) * B / W if W > 0 else 0; df = (m - 1) * (1 + 1 / r) ** 2 if r > 0 else 1e6
    se = np.sqrt(T); p = 2 * stats.t.sf(abs(qb / se), df)
    return np.exp(qb), np.exp(qb - stats.t.ppf(.975, df) * se), np.exp(qb + stats.t.ppf(.975, df) * se), p
def run(outcome, weights=None, data=None, adjust=True):
    data = data or sets; rows = []
    for lab, dom, term, part, key in EXPOS:
        f = f'{outcome} ~ {part}' + (' + ' + ADJ[key] if adjust else '')
        # avoid duplicating the exposure inside its own adjustment set
        if adjust:
            adj = [a.strip() for a in ADJ[key].split('+')]
            adj = [a for a in adj if not (part.startswith('C(ses_c)') and a.startswith('C(ses_c)')) and not (part.startswith('C(educ_c)') and a.startswith('C(educ_c)'))
                   and a != part and not (part == 'multip' and a.startswith('C(grav_c)')) and not (part == 'dmft5' and a == 'dmft5')]
            f = f'{outcome} ~ {part}' + (' + ' + ' + '.join(adj) if adj else '')
        fs = [fit(d, f, None if weights is None else weights) for d in data]
        rr, lo, hi, p = pool(fs, term)
        rows.append(dict(domain=dom, exposure=lab, term=term, adjust=key if adjust else 'crude', RR=rr, lo=lo, hi=hi, p=p))
    R = pd.DataFrame(rows)
    from statsmodels.stats.multitest import multipletests
    prim = ~R.exposure.isin(['SES: very high vs very low', 'Maternal DMFT >=15 vs <15', 'Breastfeeding duration, per 6 months',
                             'Sweet snacks/drinks at 12 months, daily', 'Maternal untreated decay (D>=1)'])
    R['q'] = np.nan; R.loc[prim, 'q'] = multipletests(R.loc[prim, 'p'], method='fdr_bh')[1]
    return R
R = run('ctx5'); R.to_csv('out/rr_ctx5_adjusted.csv', index=False)
Rc = run('ctx5', adjust=False); Rc.to_csv('out/rr_ctx5_crude.csv', index=False)
R2 = run('pulp5'); R2.to_csv('out/rr_pulp5_adjusted.csv', index=False)
pd.set_option('display.width', 220)
show = lambda R: print(R.assign(est=R.apply(lambda r: f'{r.RR:.2f} ({r.lo:.2f}-{r.hi:.2f})', axis=1))[['domain', 'exposure', 'est', 'p', 'q']].to_string(index=False))
print('\n=== ADJUSTED, caries treatment by 5'); show(R)
print('\n=== CRUDE'); show(Rc)
print('\n=== ADJUSTED, pulp therapy or extraction'); show(R2)

# descriptive prevalence
desc = {'n': int(len(X)), 'events': int(X.ctx5.sum()), 'prev': float(X.ctx5.mean()), 'fill': float(D.tx_fill.mean()), 'ext': float(D.tx_ext.mean()),
        'endo': float(D.tx_endo.mean()), 'pulp': float(D.pulp5.mean()), 'seal': float(D.tx_seal.mean()), 'visit5': float(D.visit5.mean())}
json.dump(desc, open('out/desc.json', 'w'), indent=1); print(desc)
pd.to_pickle(sets, 'out/imputed_sets.pkl')
