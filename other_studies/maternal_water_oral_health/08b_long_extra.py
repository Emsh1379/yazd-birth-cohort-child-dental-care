import pandas as pd, numpy as np, json, statsmodels.api as sm, statsmodels.formula.api as smf
L = pd.read_csv('out/long_trimesters.csv'); X = {}
for oc, fam in [('bleed', sm.families.Binomial()), ('filled', sm.families.Poisson()), ('water', sm.families.Gaussian())]:
    d = L.dropna(subset=[oc]).sort_values(['PID', 'tri'])
    r = smf.gee(f'{oc} ~ C(tri)', 'PID', d, family=fam, cov_struct=sm.cov_struct.Exchangeable()).fit()
    X[f'{oc}_trend'] = {k: [float(r.params[k]), float(r.bse[k]), float(r.pvalues[k])] for k in r.params.index if 'tri' in k}
w = L.pivot(index='PID', columns='tri', values='bleed'); f = L.pivot(index='PID', columns='tri', values='filled')
for a, b in [(1, 2), (2, 3)]:
    s = w[[a, b]].dropna(); X[f'bleed_change_{a}{b}'] = dict(n=len(s), onset=float(((s[a] == 0) & (s[b] == 1)).mean() * 100), resolve=float(((s[a] == 1) & (s[b] == 0)).mean() * 100))
    s = f[[a, b]].dropna(); X[f'filled_change_{a}{b}'] = dict(n=len(s), same=float((s[a] == s[b]).mean() * 100), up=float((s[b] > s[a]).mean() * 100), down=float((s[b] < s[a]).mean() * 100))
wa = L.pivot(index='PID', columns='tri', values='water')
X['water_sd_within'] = float(L.groupby('PID').water.std().mean()); X['water_change_12'] = float((wa[2] - wa[1]).median()); X['water_change_23'] = float((wa[3] - wa[2]).median())
json.dump(X, open('out/longitudinal_extra.json', 'w'), indent=1); print(json.dumps(X, indent=1))
