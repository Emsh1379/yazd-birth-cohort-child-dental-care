"""Latent class analysis of oral-health behaviours (categorical indicators, missing values handled by FIML)."""
import pandas as pd, numpy as np, json, warnings
from stepmix.stepmix import StepMix
warnings.filterwarnings('ignore')
d = pd.read_csv('out/jebdp_analytic.csv', dtype={'PID': str})
IND = ['brush3', 'floss3', 'sugar3', 'snack3', 'tea3', 'ssb3', 'hookah']
X = d[IND].copy()
keep = X.notna().sum(axis=1) >= 4; X = X[keep]; print('women in LCA', keep.sum())
res = []
models = {}
for k in range(1, 7):
    best = None
    m = StepMix(n_components=k, measurement='categorical_nan', n_init=20, max_iter=2000, random_state=2026, verbose=0, progress_bar=0)
    m.fit(X.values)
    ll = m.score(X.values) * len(X); bic = m.bic(X.values); aic = m.aic(X.values)
    p = m.predict_proba(X.values)
    ent = 1 + (p * np.log(np.clip(p, 1e-12, 1))).sum() / (len(X) * np.log(k)) if k > 1 else np.nan
    sizes = np.bincount(p.argmax(1), minlength=k) / len(X)
    res.append(dict(k=k, LL=ll, AIC=aic, BIC=bic, entropy=ent, smallest=sizes.min(), avepp_min=min(p[p.argmax(1) == j, j].mean() for j in range(k)) if k > 1 else 1))
    models[k] = m; print(res[-1])
pd.DataFrame(res).to_csv('out/lca_fit.csv', index=False)
import pickle; pickle.dump({'models': models, 'idx': X.index.tolist(), 'IND': IND}, open('out/lca_models.pkl', 'wb'))
