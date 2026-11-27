"""SHAP values for XGBoost with the brief antenatal questions only (no recruitment-site indicators)."""
import pandas as pd, numpy as np, json, warnings, shap
from xgboost import XGBClassifier
warnings.filterwarnings('ignore')
exec(open('04_ml.py').read().split("def models():")[0].split("warnings.filterwarnings('ignore')")[1])
out = {}
for outc in ['untreated', 'highneed']:
    y = d[outc].values.astype(int); X = d[BRIEF]
    m = XGBClassifier(n_estimators=300, learning_rate=0.03, max_depth=2, min_child_weight=20, subsample=0.8, colsample_bytree=0.8, eval_metric='logloss', random_state=2026, n_jobs=4).fit(X.values, y)
    sv = shap.TreeExplainer(m).shap_values(X.values)
    np.save(f'out/shapB_{outc}.npy', sv); X.to_csv(f'out/shapB_X_{outc}.csv', index=False)
    out[outc] = pd.Series(np.abs(sv).mean(0), index=BRIEF).sort_values(ascending=False).round(4).to_dict()
    print(outc, list(out[outc].items())[:6])
json.dump(out, open('out/shap_brief.json', 'w'), indent=1)
