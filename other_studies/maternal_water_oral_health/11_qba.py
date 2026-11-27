"""Objective 1 - Step 11: quantitative bias analysis for non-differential misclassification of self-reported decayed (D) and filled (F) teeth.
Record-level probabilistic bias analysis (predictive values within water quintiles) (Fox, MacLehose & Lash 2021; Lash et al. 2014), tooth-level misclassification model:
each truly decayed (filled) tooth is reported as such with sensitivity Se and each sound tooth is falsely reported as decayed (filled)
with probability 1 - Sp; Se and Sp are the same at every level of water intake (non-differential).
For each iteration: draw Se and Sp for D and F, derive the per-tooth true prevalence from the observed prevalence, compute positive and
negative predictive values, reconstruct each woman's true D and F by binomial draws (reported-positive teeth kept with probability PPV;
reported-sound teeth reclassified with probability 1 - NPV), recompute DMFT, refit Model 2 in one imputed data set (cycling over the 20),
and combine systematic and random error by drawing from the normal sampling distribution of the log-IRR.
Deterministic scenarios (fixed Se/Sp) are also reported."""
import json, warnings
import numpy as np, pandas as pd
import statsmodels.formula.api as smf
warnings.filterwarnings('ignore')
rng = np.random.default_rng(2026)
df = pd.read_csv('out/analytic_obj1.csv'); imps = pd.read_pickle('out/imputed_20_v4_cohortSES.pkl')
M2 = 'age + C(ses_q5) + bmi + gravidity + tobacco + diabetes + C(brush) + C(floss) + dentvisit'   # recruitment center and herbal intake removed (co-author review)
base = df[df.water.notna() & df.DMFT.notna()].copy()
N = base.teeth_reported.where(base.teeth_reported.between(20, 32), 28).fillna(28) if 'teeth_reported' in base else pd.Series(28, index=base.index)
# teeth present and assessable for D/F: present teeth = N; at least the reported D + F
present = np.maximum(N.values, (base.D + base.F).values)
idx = base.index

STRAT = pd.qcut(base.water.rank(method='first'), 5, labels=False).values      # water quintiles: predictive values by exposure level

def reconstruct(obs, other, se, sp):
    """obs: reported count of the condition; other: reported count of the other condition among present teeth.
    Pool of teeth at risk = present teeth not reported with the other condition. Predictive values are computed within
    quintiles of water intake, so that the true prevalence may differ by exposure while Se and Sp do not (non-differential)."""
    pool = np.maximum(present - other, obs)
    out = np.zeros(len(obs)); pis = []
    for s_ in range(5):
        k = STRAT == s_
        p_obs = obs[k].sum() / pool[k].sum()
        pi = float(np.clip((p_obs - (1 - sp)) / (se - (1 - sp)), 1e-4, 0.999)); pis.append(pi)
        ppv = se * pi / (se * pi + (1 - sp) * (1 - pi))
        fnr = (1 - se) * pi / ((1 - se) * pi + sp * (1 - pi))
        out[k] = rng.binomial(obs[k].astype(int), ppv) + rng.binomial((pool[k] - obs[k]).astype(int), fnr)
    return out, float(np.mean(pis)), None, None

def fit(d, oc):
    r = smf.negativebinomial(f'{oc} ~ water + {M2}', d).fit(disp=0, maxiter=300)
    return r.params['water'], r.bse['water']

def one_run(se_d, sp_d, se_f, sp_f, m):
    D = base.D.values.astype(float); F = base.F.values.astype(float); M = base.M.values.astype(float)
    Dt, pid, _, _ = reconstruct(D, F, se_d, sp_d)
    Ft, pif, _, _ = reconstruct(F, Dt, se_f, sp_f)
    d = imps[m].loc[idx].copy()
    d['D'] = Dt; d['F'] = Ft; d['DMFT'] = Dt + M + Ft
    return {oc: fit(d, oc) for oc in ['DMFT', 'D', 'F']}, pid, pif

# conventional (observed) estimates in the same data sets
conv = {}
for oc in ['DMFT', 'D', 'F']:
    es = [fit(imps[m].loc[idx], oc)[0] for m in range(20)]
    conv[oc] = float(np.exp(np.mean(es)))

# ---------------------------------------------------------------- deterministic scenarios
SCEN = [('D under-reported moderately; F accurate', 0.70, 0.995, 0.95, 0.995),
        ('D under-reported strongly; F accurate', 0.50, 0.99, 0.95, 0.995),
        ('D and F both under-reported', 0.60, 0.99, 0.85, 0.99),
        ('D under-reported, D and F over-reported', 0.60, 0.97, 0.90, 0.97),
        ('Worst plausible case', 0.40, 0.97, 0.80, 0.97)]
det = []
for lab, sed, spd, sef, spf in SCEN:
    rows = {oc: [] for oc in ['DMFT', 'D', 'F']}
    for k in range(10):                       # 10 reconstructions averaged (record-level randomness)
        res, pid, pif = one_run(sed, spd, sef, spf, k % 20)
        for oc in rows: rows[oc].append(res[oc][0])
    det.append(dict(scenario=lab, se_d=sed, sp_d=spd, se_f=sef, sp_f=spf, true_prev_d=round(pid, 3), true_prev_f=round(pif, 3),
                    **{oc: float(np.exp(np.mean(v))) for oc, v in rows.items()}))
    print(det[-1])

# ---------------------------------------------------------------- probabilistic bias analysis
def tri(a, c, b): return rng.triangular(a, c, b)
K = 400
sims = {oc: {'sys': [], 'tot': []} for oc in ['DMFT', 'D', 'F']}
for k in range(K):
    se_d, sp_d = tri(0.40, 0.60, 0.85), tri(0.97, 0.99, 1.00)
    se_f, sp_f = tri(0.80, 0.92, 0.99), tri(0.97, 0.99, 1.00)
    try:
        res, _, _ = one_run(se_d, sp_d, se_f, sp_f, k % 20)
    except Exception:
        continue
    for oc, (b, s) in res.items():
        sims[oc]['sys'].append(b); sims[oc]['tot'].append(b + rng.normal(0, s))
    if k % 50 == 0: print('iter', k)
pba = {}
for oc, v in sims.items():
    s = np.exp(np.array(v['sys'])); t = np.exp(np.array(v['tot']))
    pba[oc] = dict(conventional=conv[oc], median=float(np.median(s)), sys_lo=float(np.percentile(s, 2.5)), sys_hi=float(np.percentile(s, 97.5)),
                   tot_lo=float(np.percentile(t, 2.5)), tot_hi=float(np.percentile(t, 97.5)), p_ge1=float((t >= 1).mean()), n=len(s))
json.dump(dict(conv=conv, det=det, pba=pba, priors=dict(se_d='triangular(0.40, 0.60, 0.85)', sp_d='triangular(0.97, 0.99, 1.00)',
               se_f='triangular(0.80, 0.92, 0.99)', sp_f='triangular(0.97, 0.99, 1.00)', iterations=K)), open('out/qba.json', 'w'), indent=1)
print(json.dumps(pba, indent=1))
