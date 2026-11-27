"""Screening model, additional analyses: models with recruitment center (local deployment), decision curves,
SHAP, subgroup performance and the full logistic model (odds ratios)."""
import pandas as pd, numpy as np, json, pickle, warnings
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import roc_auc_score, brier_score_loss
import statsmodels.api as sm, statsmodels.formula.api as smf
from xgboost import XGBClassifier
import shap
warnings.filterwarnings('ignore')
exec(open('04_ml.py').read().split("def models():")[0].split("warnings.filterwarnings('ignore')")[1])   # data prep + feature lists
rng = np.random.default_rng(2026)
def cal(y, p):
    p = np.clip(p, 1e-6, 1 - 1e-6); lp = np.log(p / (1 - p))
    s = sm.GLM(y, sm.add_constant(lp), family=sm.families.Binomial()).fit().params[1]
    i = sm.GLM(y, np.ones_like(lp), family=sm.families.Binomial(), offset=lp).fit().params[0]
    return float(i), float(s)
def bauc(y, p, B=500):
    a = [roc_auc_score(y[ix], p[ix]) for ix in (rng.integers(0, len(y), len(y)) for _ in range(B))]
    return [float(roc_auc_score(y, p)), float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))]
def nb(y, p, ts):
    n = len(y); return [float(((p >= t) & (y == 1)).sum() / n - ((p >= t) & (y == 0)).sum() / n * t / (1 - t)) for t in ts]
LR = lambda: make_pipeline(SimpleImputer(strategy='median', add_indicator=True), StandardScaler(), LogisticRegression(max_iter=3000, C=1e4))
XG = lambda: XGBClassifier(n_estimators=300, learning_rate=0.03, max_depth=2, min_child_weight=20, subsample=0.8, colsample_bytree=0.8, eval_metric='logloss', random_state=2026, n_jobs=4)
PRED = pickle.load(open('out/ml_oof.pkl', 'rb'))
OUT = {}
cen = pd.get_dummies(d.center.astype(int), prefix='c', drop_first=True).astype(float)
for outc in ['untreated', 'highneed']:
    y = d[outc].values.astype(int); O = {}
    # (1) local deployment: brief predictors + center indicators, 5-fold CV x 5 repeats
    Xc = np.hstack([d[BRIEF].values, cen.values]); Xb = d[BRIEF].values
    for nm, mk, X in [('LR + center', LR, Xc), ('XGBoost + center', XG, Xc), ('Center only', LR, cen.values)]:
        oofs = []
        for rep in range(5):
            oof = np.zeros(len(y))
            for tr, te in StratifiedKFold(5, shuffle=True, random_state=rep).split(X, y):
                m = mk(); m.fit(X[tr], y[tr]); oof[te] = m.predict_proba(X[te])[:, 1]
            oofs.append(oof)
        oof = np.mean(oofs, axis=0)
        O[nm] = {'auc': bauc(y, oof), 'brier': float(brier_score_loss(y, oof)), 'cal': cal(y, oof),
                 'within_center_auc': {int(c): float(roc_auc_score(y[(d.center == c).values], oof[(d.center == c).values])) for c in sorted(d.center.unique())}}
        PRED[f'{outc}|{nm}|CV'] = oof
        print(outc, nm, np.round(O[nm]['auc'], 3), np.round(O[nm]['cal'], 2), {k: round(v, 3) for k, v in O[nm]['within_center_auc'].items()}, flush=True)
    # (2) decision curves
    ts = np.round(np.arange(0.40, 0.91, 0.05), 2) if outc == 'untreated' else np.round(np.arange(0.05, 0.51, 0.05), 2)
    prev = y.mean()
    DC = {'thresholds': ts.tolist(), 'treat_all': [float(prev - (1 - prev) * t / (1 - t)) for t in ts]}
    for k in [f'{outc}|brief|Logistic regression|LOCO', f'{outc}|brief|XGBoost|LOCO', f'{outc}|LR + center|CV', f'{outc}|XGBoost + center|CV']:
        if k in PRED: DC[k] = nb(y, PRED[k], ts)
    O['decision_curve'] = DC
    # (3) subgroup performance of the LR LOCO and LR+center predictions
    SG = {}
    for key in [f'{outc}|brief|Logistic regression|LOCO', f'{outc}|LR + center|CV']:
        p = PRED[key]; s = {}
        for g, col in [('educ', 'educ3'), ('ses', 'ses_q5')]:
            for lv in sorted(d[col].dropna().unique()):
                m_ = (d[col] == lv).values
                if y[m_].min() == y[m_].max(): continue
                s[f'{g}={int(lv)}'] = [float(roc_auc_score(y[m_], p[m_])), float(y[m_].mean()), float(p[m_].mean()), int(m_.sum())]
        SG[key] = s
    O['subgroups'] = SG
    # (4) full logistic model (complete-case on brief predictors + center), odds ratios
    f = f'{outc} ~ age + C(educ3) + employed + C(grav) + rural + bmi + diabetes + nausea + C(brush3) + C(floss3) + C(bleed4) + dentures + hookah + C(snack3) + tea_gl + ssb_gl + dentvisit + C(center)'
    D2 = d.assign(grav=d.grav.clip(1, 4)); dd = D2.copy()
    for c in ['employed', 'hookah']: dd[c + '_m'] = dd[c].isna().astype(float); dd[c] = dd[c].fillna(0)
    f2 = f.replace('employed', 'employed + employed_m').replace('hookah', 'hookah + hookah_m')
    r = smf.glm(f2, dd, family=sm.families.Binomial()).fit(); ci = r.conf_int()
    O['logit_OR'] = {t: [float(np.exp(r.params[t])), float(np.exp(ci.loc[t, 0])), float(np.exp(ci.loc[t, 1])), float(r.pvalues[t])] for t in r.params.index if t != 'Intercept'}
    O['logit_n'] = int(r.nobs)
    # (5) SHAP on XGBoost (brief + center), fitted on all data
    names = BRIEF + list(cen.columns)
    m = XG(); m.fit(Xc, y); sv = shap.TreeExplainer(m).shap_values(Xc)
    imp = pd.Series(np.abs(sv).mean(0), index=names).sort_values(ascending=False)
    O['shap_mean_abs'] = imp.round(4).to_dict()
    np.save(f'out/shap_{outc}.npy', sv); pd.DataFrame(Xc, columns=names).to_csv(f'out/shap_X_{outc}.csv', index=False)
    OUT[outc] = O
    print(outc, 'SHAP', imp.head(8).round(3).to_dict(), flush=True)
pickle.dump(PRED, open('out/ml_oof_all.pkl', 'wb'))
json.dump(OUT, open('out/ml_extra.json', 'w'), indent=1)
