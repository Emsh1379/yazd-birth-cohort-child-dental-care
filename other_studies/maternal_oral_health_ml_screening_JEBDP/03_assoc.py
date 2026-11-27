"""Descriptives, social gradients, need-use gap, behaviour-profile determinants and profile-outcome associations."""
import pandas as pd, numpy as np, json, pickle, sys, warnings
import statsmodels.api as sm, statsmodels.formula.api as smf
warnings.filterwarnings('ignore')
K = int(sys.argv[1])
d = pd.read_csv('out/jebdp_analytic.csv', dtype={'PID': str})
L = pickle.load(open('out/lca_models.pkl', 'rb')); m = L['models'][K]; idx = L['idx']; IND = L['IND']
X = d.loc[idx, IND].values; P = m.predict_proba(X)
# order classes by probability of brushing >=2/day + daily flossing (best first)
params = m.get_parameters()['measurement']['pis']   # (K, sum of categories)
OUT = {'K': K, 'n_lca': len(idx)}
# class-conditional response probabilities
cats = {c: sorted(d[c].dropna().unique()) for c in IND}
prof = []
for j in range(K):
    w = P[:, j]
    row = {'class': j, 'size': float(w.mean())}
    for c in IND:
        v = d.loc[idx, c].values; ok = ~np.isnan(v)
        for k in cats[c]: row[f'{c}={int(k)}'] = float((w[ok] * (v[ok] == k)).sum() / w[ok].sum())
    prof.append(row)
prof = pd.DataFrame(prof)
score = prof['brush3=2'] + prof['floss3=2'] - prof['sugar3=2'] - prof['snack3=2'] - prof['hookah=1']
order = list(score.sort_values(ascending=False).index)
prof = prof.loc[order].reset_index(drop=True); P = P[:, order]
prof.to_csv('out/lca_profiles.csv', index=False); print(prof.round(2).T)
d['cls'] = np.nan; d.loc[idx, 'cls'] = P.argmax(1)
for j in range(K): d[f'pp{j}'] = np.nan; d.loc[idx, f'pp{j}'] = P[:, j]
OUT['avepp'] = [float(P[P.argmax(1) == j, j].mean()) for j in range(K)]
OUT['modal_n'] = [int((d.cls == j).sum()) for j in range(K)]
d.to_csv('out/jebdp_with_classes.csv', index=False)
# ---------------- descriptives
S = d[d.D.notna()]
desc = {'n_dmft': int(len(S)), 'D_mean': S.D.mean(), 'M_mean': S.M.mean(), 'F_mean': S.F.mean(), 'DMFT_mean': S.DMFT.mean(), 'DMFT_sd': S.DMFT.std(),
        'untreated': S.untreated.mean(), 'highneed': S.highneed.mean(), 'D0F0': ((S.D == 0) & (S.F == 0)).mean(),
        'care_idx_mean': S.careidx.mean(), 'visit_preg': d.visit_preg.mean(), 'visit_preg_n': int(d.visit_preg.notna().sum()),
        'visit_t1': d.visit_t1.mean(), 'visit_t2': d.visit_t2.mean(), 'visit_t3': d.visit_t3.mean(),
        'visit_among_untreated': S.loc[S.untreated == 1, 'visit_preg'].mean(), 'visit_among_highneed': S.loc[S.highneed == 1, 'visit_preg'].mean(),
        'visit_among_none': S.loc[S.untreated == 0, 'visit_preg'].mean(),
        'fill_preg': d.tx_fill_preg.mean(), 'ext_preg': d.tx_ext_preg.mean(),
        'brush2': (d.brush3 == 2).mean() / d.brush3.notna().mean(), 'brush_lt1': (d.brush3 == 0).mean() / d.brush3.notna().mean(),
        'floss_daily': (d.floss3 == 2).mean() / d.floss3.notna().mean(), 'floss_never': (d.floss3 == 0).mean() / d.floss3.notna().mean(),
        'snack2': (d.snack3 == 2).mean() / d.snack3.notna().mean(), 'hookah': d.hookah.mean(), 'sugar_occ_median': d.sugar_occ.median(),
        'bleed_t0': d.bleed.mean(), 'bleed_t1': d.bleed_t1.mean(), 'bleed_t2': d.bleed_t2.mean(), 'bleed_t3': d.bleed_t3.mean()}
OUT['desc'] = {k: float(v) for k, v in desc.items()}
# ---------------- social gradients (modified Poisson, adjusted for age)
def rr(f, data, terms):
    r = smf.glm(f, data, family=sm.families.Poisson()).fit(cov_type='HC0'); ci = r.conf_int()
    return {t: [float(np.exp(r.params[t])), float(np.exp(ci.loc[t, 0])), float(np.exp(ci.loc[t, 1])), float(r.pvalues[t])] for t in terms} | {'_n': int(r.nobs)}
d['b_good'] = (d.brush3 == 2).astype(float).where(d.brush3.notna()); d['fl_daily'] = (d.floss3 == 2).astype(float).where(d.floss3.notna())
d['hi_sugar'] = (d.sugar3 == 2).astype(float).where(d.sugar3.notna()); d['snack_hi'] = (d.snack3 == 2).astype(float).where(d.snack3.notna())
G = {}
for y in ['b_good', 'fl_daily', 'hi_sugar', 'snack_hi', 'hookah', 'bleed', 'untreated', 'highneed', 'visit_preg']:
    G[y] = {'educ': rr(f'{y} ~ C(educ3) + age', d, ['C(educ3)[T.1.0]', 'C(educ3)[T.2.0]']), 'ses': rr(f'{y} ~ ses_q5 + age', d, ['ses_q5'])}
    G[y]['pct_by_educ'] = d.groupby('educ3')[y].mean().mul(100).round(1).to_dict(); G[y]['pct_by_ses'] = d.groupby('ses_q5')[y].mean().mul(100).round(1).to_dict()
OUT['gradients'] = G
# relative concentration index by SES rank (Wagstaff), with delta-free bootstrap CI
def rci(y, rank):
    ok = ~(np.isnan(y) | np.isnan(rank)); y, rank = y[ok], rank[ok]
    fr = (pd.Series(rank).rank(method='average').values - 0.5) / len(rank)
    return 2 * np.cov(y, fr, bias=True)[0, 1] / y.mean()
rng = np.random.default_rng(2026); CI = {}
for y in ['untreated', 'highneed', 'visit_preg', 'b_good', 'fl_daily', 'bleed']:
    v, r_ = d[y].values.astype(float), d.SES_Yazd.values.astype(float)
    est = rci(v, r_); bs = [rci(v[ix], r_[ix]) for ix in (rng.integers(0, len(v), len(v)) for _ in range(500))]
    CI[y] = [float(est), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]
OUT['concentration_index'] = CI; print('RCI', {k: np.round(v, 3) for k, v in CI.items()})
# need-use gap: among women with untreated decay, who visited a dentist in pregnancy
U = d[(d.untreated == 1)].copy()
OUT['visit_if_untreated'] = rr('visit_preg ~ C(educ3) + ses_q5 + age + C(grav) + C(center)', U.assign(grav=U.gravidity.clip(1, 4)), ['C(educ3)[T.1.0]', 'C(educ3)[T.2.0]', 'ses_q5'])
OUT['visit_if_untreated_bleed'] = rr('visit_preg ~ bleed + D + C(educ3) + ses_q5 + age', U, ['bleed', 'D'])
# ---------------- determinants of profiles (proportional assignment: expanded data weighted by posterior)
Z = d.loc[idx].copy(); Z['grav'] = Z.gravidity.clip(1, 4); Z['emp_c'] = Z.employed.fillna(-1)
Z = Z.dropna(subset=['age', 'educ3', 'ses_q5', 'grav'])
rows = []
for j in range(K):
    t = Z.copy(); t['k'] = j; t['w'] = t[f'pp{j}']; rows.append(t)
E = pd.concat(rows)
import statsmodels.discrete.discrete_model as dm
Xd = pd.get_dummies(E[['educ3', 'emp_c', 'grav']].astype(int).astype(str), drop_first=True).astype(float)
Xd['age10'] = E.age / 10; Xd['ses'] = E.ses_q5; Xd = sm.add_constant(Xd)
# weighted multinomial via freq-weighted GLM one-vs-reference (class 0 = healthiest)
DET = {}
for j in range(1, K):
    sub = E[E.k.isin([0, j])]; ys = (sub.k == j).astype(float); Xs = Xd.loc[sub.index] if False else Xd[(E.k.isin([0, j])).values]
    r = sm.GLM(ys.values, Xs.values, family=sm.families.Binomial(), freq_weights=sub.w.values).fit(cov_type='HC0')
    names = Xs.columns
    DET[j] = {n: [float(np.exp(r.params[i])), float(np.exp(r.params[i] - 1.96 * r.bse[i])), float(np.exp(r.params[i] + 1.96 * r.bse[i]))] for i, n in enumerate(names) if n != 'const'}
OUT['determinants_OR_vs_class0'] = DET
# ---------------- profile -> outcomes (proportional assignment; adjusted for age, education, SES, gravidity, center)
R = {}
cov = 'age + C(educ3) + ses_q5 + C(grav) + C(center)'
for y, fam in [('D', 'nb'), ('M', 'nb'), ('F', 'nb'), ('DMFT', 'nb'), ('untreated', 'pois'), ('highneed', 'pois'), ('bleed', 'pois'), ('visit_preg', 'pois')]:
    sub = E.dropna(subset=[y]); f = f'{y} ~ C(k) + {cov}'
    fm = sm.families.NegativeBinomial(alpha=0.5) if fam == 'nb' else sm.families.Poisson()
    if fam == 'nb':
        # estimate alpha once from an unweighted NB on modal class
        a = smf.negativebinomial(f'{y} ~ C(cls) + {cov}', d.loc[idx].assign(grav=lambda x: x.gravidity.clip(1, 4)).dropna(subset=[y])).fit(disp=0).params['alpha']
        fm = sm.families.NegativeBinomial(alpha=a)
    r = smf.glm(f, sub, family=fm, freq_weights=sub.w).fit(cov_type='cluster', cov_kwds={'groups': pd.factorize(sub.PID)[0]})
    ci = r.conf_int()
    R[y] = {f'class{j}': [float(np.exp(r.params[f'C(k)[T.{j}]'])), float(np.exp(ci.loc[f'C(k)[T.{j}]', 0])), float(np.exp(ci.loc[f'C(k)[T.{j}]', 1])), float(r.pvalues[f'C(k)[T.{j}]'])] for j in range(1, K)}
    R[y]['mean_by_class'] = [float(np.average(sub.loc[sub.k == j, y], weights=sub.loc[sub.k == j, 'w'])) for j in range(K)]
# care index (linear) among D+F>0
sub = E.dropna(subset=['careidx']); r = smf.wls(f'careidx ~ C(k) + {cov}', sub, weights=sub.w).fit(cov_type='cluster', cov_kwds={'groups': pd.factorize(sub.PID)[0]})
R['careidx'] = {f'class{j}': [float(r.params[f'C(k)[T.{j}]']), *[float(x) for x in r.conf_int().loc[f'C(k)[T.{j}]']], float(r.pvalues[f'C(k)[T.{j}]'])] for j in range(1, K)}
R['careidx']['mean_by_class'] = [float(np.average(sub.loc[sub.k == j, 'careidx'], weights=sub.loc[sub.k == j, 'w'])) for j in range(K)]
OUT['profile_outcomes'] = R
# modal-assignment sensitivity for main outcomes
Mo = {}
dm_ = d.loc[idx].assign(grav=lambda x: x.gravidity.clip(1, 4))
for y in ['untreated', 'highneed', 'visit_preg']:
    Mo[y] = rr(f'{y} ~ C(cls) + {cov}', dm_.dropna(subset=[y]), [f'C(cls)[T.{float(j)}]' for j in range(1, K)])
OUT['profile_outcomes_modal'] = Mo
json.dump(OUT, open(f'out/assoc_K{K}.json', 'w'), indent=1, default=float)
for y, v in R.items(): print(y, {k: (np.round(x, 2).tolist() if isinstance(x, list) else x) for k, x in v.items()})
print(json.dumps({k: round(v, 3) for k, v in OUT['desc'].items()}))
