"""Antenatal screening model for untreated caries (D>=1) and high treatment need (D>=4) from non-dental intake questions.Logistic regression vs elastic-net vs random forest vs XGBoost; internal-external (leave-one-center-out) validation andrepeated 5-fold cross-validation; discrimination, calibration, decision curves, SHAP and subgroup performance."""
import pandas as pd, numpy as np, json, warnings, pickle, sys
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedKFold, GridSearchCV
from sklearn.metrics import roc_auc_score, brier_score_loss
import statsmodels.api as sm
from xgboost import XGBClassifier
warnings.filterwarnings('ignore')
rng = np.random.default_rng(2026)
d = pd.read_csv('out/jebdp_analytic.csv', dtype={'PID': str})
d = d[d.D.notna()].reset_index(drop=True)
d['bleed4'] = d.bleed_raw.where(d.bleed_raw.between(1, 4))
d['rural'] = (d.rural3 > 0).astype(float).where(d.rural3.notna())
d['grav'] = d.gravidity.clip(upper=5)
BRIEF = ['age', 'educ3', 'employed', 'grav', 'rural', 'bmi', 'diabetes', 'nausea', 'brush3', 'floss3', 'bleed4', 'dentures', 'hookah', 'snack3', 'tea_gl', 'ssb_gl', 'dentvisit']
EXT = BRIEF + ['ses_q5', 'sugar_occ', 'sweets_occ', 'free_sugar_g', 'DASH', 'water']
def models():
    return {
     'Logistic regression': make_pipeline(SimpleImputer(strategy='median', add_indicator=True), StandardScaler(), LogisticRegression(max_iter=2000, C=1e4)),
     'Elastic-net logistic': GridSearchCV(make_pipeline(SimpleImputer(strategy='median', add_indicator=True), StandardScaler(),
                LogisticRegression(penalty='elasticnet', solver='saga', l1_ratio=0.5, max_iter=5000)), {'logisticregression__C': [0.01, 0.05, 0.2, 1]}, cv=3, scoring='roc_auc'),
     'Random forest': GridSearchCV(make_pipeline(SimpleImputer(strategy='median', add_indicator=True), RandomForestClassifier(n_estimators=400, random_state=2026, n_jobs=-1)),
                {'randomforestclassifier__min_samples_leaf': [10, 30], 'randomforestclassifier__max_features': ['sqrt', 0.5]}, cv=3, scoring='roc_auc'),
     'XGBoost': GridSearchCV(XGBClassifier(n_estimators=300, learning_rate=0.03, subsample=0.8, colsample_bytree=0.8, eval_metric='logloss', random_state=2026, n_jobs=4),
                {'max_depth': [2, 3], 'min_child_weight': [5, 20]}, cv=3, scoring='roc_auc')}
def cal(y, p):
    p = np.clip(p, 1e-6, 1 - 1e-6); lp = np.log(p / (1 - p))
    s = sm.GLM(y, sm.add_constant(lp), family=sm.families.Binomial()).fit().params[1]
    i = sm.GLM(y, np.ones_like(lp), family=sm.families.Binomial(), offset=lp).fit().params[0]
    return float(i), float(s)
def boot_auc(y, p, B=500):
    n = len(y); a = []
    for _ in range(B):
        ix = rng.integers(0, n, n)
        if y[ix].min() == y[ix].max(): continue
        a.append(roc_auc_score(y[ix], p[ix]))
    return [float(roc_auc_score(y, p)), float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))]
def netbenefit(y, p, ts):
    n = len(y); out = []
    for t in ts:
        tp = ((p >= t) & (y == 1)).sum(); fp = ((p >= t) & (y == 0)).sum()
        out.append(tp / n - fp / n * t / (1 - t))
    return out
OUT = {}; PRED = {}
for outc in ['untreated', 'highneed']:
    y = d[outc].values.astype(int); OUT[outc] = {'prevalence': float(y.mean()), 'n': int(len(y))}
    for setname, feats in [('brief', BRIEF), ('extended', EXT)]:
        X = d[feats].values
        # (a) leave-one-center-out
        for mname in models():
            oof = np.zeros(len(y)); per = {}
            for c in sorted(d.center.unique()):
                tr, te = (d.center != c).values, (d.center == c).values
                m = models()[mname]; m.fit(X[tr], y[tr]); oof[te] = m.predict_proba(X[te])[:, 1]
                per[int(c)] = [float(roc_auc_score(y[te], oof[te])), int(te.sum())]
            key = f'{outc}|{setname}|{mname}|LOCO'
            OUT[key] = {'auc': boot_auc(y, oof), 'brier': float(brier_score_loss(y, oof)), 'cal': cal(y, oof), 'per_center': per,
                        'auc_center_mean': float(np.mean([v[0] for v in per.values()]))}
            PRED[key] = oof; print(key, np.round(OUT[key]['auc'], 3), 'cal', np.round(OUT[key]['cal'], 2), {k: round(v[0], 3) for k, v in per.items()}, flush=True)
        # (b) repeated 5-fold CV (3 repeats) for the brief set only: stability
        if setname == 'brief':
            for mname in models():
                aucs = []
                for rep in range(3):
                    oof = np.zeros(len(y))
                    for tr, te in StratifiedKFold(5, shuffle=True, random_state=rep).split(X, y):
                        m = models()[mname]; m.fit(X[tr], y[tr]); oof[te] = m.predict_proba(X[te])[:, 1]
                    aucs.append(roc_auc_score(y, oof))
                OUT[f'{outc}|brief|{mname}|CV5x3'] = [float(np.mean(aucs)), float(np.min(aucs)), float(np.max(aucs))]
                print(outc, mname, 'CV5x3', np.round(OUT[f'{outc}|brief|{mname}|CV5x3'], 3), flush=True)
pickle.dump(PRED, open('out/ml_oof.pkl', 'wb')); json.dump(OUT, open('out/ml_results.json', 'w'), indent=1)
d[['PID', 'center', 'untreated', 'highneed', 'educ3', 'ses_q5']].to_csv('out/ml_ids.csv', index=False)
