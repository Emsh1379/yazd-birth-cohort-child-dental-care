import pandas as pd, numpy as np, json, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from scipy import stats
import os
os.makedirs('fig', exist_ok=True)
BLUE, ORANGE, AQUA, YELLOW = '#2a78d6', '#eb6834', '#1baf7a', '#eda100'
SEQ = ['#b9d4f3', '#7fb0ea', '#3d86dc', '#1a5aa8']   # sequential blue, light -> dark (quartiles)
INK, INK2, GRID = '#0b0b0b', '#52514e', '#e4e3df'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9, 'axes.edgecolor': INK2, 'axes.labelcolor': INK,
                     'xtick.color': INK2, 'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': 0.6, 'axes.axisbelow': True,
                     'figure.dpi': 110, 'savefig.dpi': 300, 'axes.titleweight': 'bold', 'axes.titlesize': 10, 'legend.frameon': False})
df = pd.read_csv('analytic.csv'); R = json.load(open('results.json'))
T = pd.read_csv('results_main.csv', index_col=0)
S = pd.read_csv('results_sensitivity.csv'); EM = pd.read_csv('results_effectmod.csv')
flow = pd.read_csv('flow.csv', index_col=0).iloc[:, 0]
def save(fig, name):
    fig.savefig(f'fig/{name}.png', bbox_inches='tight', facecolor='white'); plt.close(fig)

# ---------- Fig 1 flow diagram
fig, ax = plt.subplots(figsize=(7.2, 6.2)); ax.axis('off'); ax.set_xlim(0, 10); ax.set_ylim(0, 10)
def box(x, y, w, h, t, fc='#f3f7fd'):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle='round,pad=0.02,rounding_size=0.12', fc=fc, ec=BLUE, lw=1.2))
    ax.text(x, y, t, ha='center', va='center', fontsize=8.5, color=INK)
def arr(x1, y1, x2, y2): ax.annotate('', (x2, y2), (x1, y1), arrowprops=dict(arrowstyle='-|>', color=INK2, lw=1))
box(5, 9.3, 7.4, 0.8, f"Mother–child pairs enrolled in the Yazd Mother & Newborn Cohort\n(Persian birth cohort, 2016–2019): n = {flow.iloc[0]:,}")
box(5, 7.7, 5.6, 0.8, f"Completed baseline oral-health section: n = {flow.iloc[1]:,}")
box(8.3, 6.35, 3.2, 0.95, f"Excluded from DMFT analysis:\nmissing D/M/F: n = {flow.iloc[1]-flow.iloc[2]-flow.iloc[3]:,}\nimplausible DMFT > 32: n = {flow.iloc[3]}", fc='#fdf2ec')
box(2.6, 6.0, 4.2, 0.95, f"Valid DMFT: n = {flow.iloc[2]:,}\nValid gum-bleeding answer: n = {flow.iloc[4]:,}")
box(5, 4.4, 5.6, 0.8, f"Valid baseline water intake (glasses/day): n = {flow.iloc[5]:,}")
box(2.6, 2.6, 4.2, 1.0, f"Analytic sample – DMFT\nn = {flow.iloc[6]:,}\n(complete covariates: n = {flow.iloc[8]:,})", fc='#eaf6f0')
box(7.4, 2.6, 4.2, 1.0, f"Analytic sample – gum bleeding\nn = {flow.iloc[7]:,}\nrepeated T1–T3 follow-up in GEE", fc='#eaf6f0')
box(5, 0.9, 9.6, 0.9, "Missing covariates handled by multiple imputation (chained equations, 20 data sets, Rubin's rules);\ncomplete-case analysis reported as sensitivity analysis", fc='#f7f7f5')
arr(5, 8.9, 5, 8.1); arr(5, 7.3, 2.6, 6.5); arr(5, 7.3, 8.3, 6.85); arr(2.6, 5.5, 5, 4.8); arr(5, 4.0, 2.6, 3.1); arr(5, 4.0, 7.4, 3.1)
ax.set_title('Figure 1. Participant flow for Objective 1', loc='left'); save(fig, 'Fig1_flow')

# ---------- Fig 2 DAG
fig, ax = plt.subplots(figsize=(8, 4.6)); ax.axis('off'); ax.set_xlim(0, 10); ax.set_ylim(0, 6)
spec = {'W': ('Water intake\n(glasses/day)', 1.3, 2.6, BLUE, 'white'), 'O': ('DMFT /\ngum bleeding', 8.7, 2.6, ORANGE, 'white'),
        'C1': ('Age, education,\nSES, centre', 2.2, 5.3, '#f3f3f1', INK), 'C2': ('BMI, parity,\ndiabetes', 4.2, 5.3, '#f3f3f1', INK),
        'C3': ('Oral hygiene\n(brushing, floss)', 6.0, 5.3, '#f3f3f1', INK), 'C4': ('Tobacco / SHS,\nherbal infusions', 7.9, 5.3, '#f3f3f1', INK),
        'M': ('Salivary flow / plaque clearance\n(unmeasured mediator)', 5, 0.7, '#ffffff', INK2)}
tx = {}
for k, (t, x, y, fc, tc) in spec.items():
    tx[k] = ax.text(x, y, t, ha='center', va='center', fontsize=8, color=tc, bbox=dict(boxstyle='round,pad=0.5', fc=fc, ec=INK2 if fc in ('#f3f3f1', '#ffffff') else fc, lw=1.1, ls='--' if k == 'M' else '-'))
fig.canvas.draw()
def a(p, q, c=INK2, lw=0.9):
    ax.annotate('', xy=(0.5, 0.5), xycoords=tx[q], xytext=(0.5, 0.5), textcoords=tx[p],
                arrowprops=dict(arrowstyle='-|>', color=c, lw=lw, patchA=tx[p].get_bbox_patch(), patchB=tx[q].get_bbox_patch(), shrinkA=2, shrinkB=2))
for c in ['C1', 'C2', 'C3', 'C4']: a(c, 'W'); a(c, 'O')
a('W', 'M', BLUE, 1.6); a('M', 'O', BLUE, 1.6); a('W', 'O', BLUE, 1.6)
ax.text(5, 2.85, 'association of interest', ha='center', fontsize=7.5, color=BLUE)
ax.set_title('Figure 2. Directed acyclic graph used to select confounders (grey = adjustment set)', loc='left'); save(fig, 'Fig2_DAG')

# ---------- Fig 3 exposure distribution
fig, axs = plt.subplots(1, 3, figsize=(10, 3.3), gridspec_kw={'width_ratios': [1.3, 1, 1]})
w = df.water.dropna()
axs[0].hist(w, bins=np.arange(0, 12.5, 0.5), color=BLUE, ec='white', lw=0.8)
for q in w.quantile([.25, .5, .75]): axs[0].axvline(q, color=INK2, lw=0.8, ls='--')
axs[0].set(xlabel='Water intake at baseline (glasses/day, season-weighted)', ylabel='Women', title='A. Baseline distribution')
axs[0].text(0.98, 0.95, f'median {w.median():.2f}\nIQR {w.quantile(.25):.2f}–{w.quantile(.75):.2f}\n(values >12 not shown: {int((w > 12).sum())})', transform=axs[0].transAxes, ha='right', va='top', fontsize=8, color=INK2)
data = [df.W0_annual.dropna(), df.W2_annual.dropna(), df.W3_annual.dropna()]
bp = axs[1].boxplot(data, widths=0.5, patch_artist=True, showfliers=False, medianprops=dict(color=INK))
for p, c in zip(bp['boxes'], SEQ[1:]): p.set(facecolor=c, edgecolor=INK2)
axs[1].set_xticks([1, 2, 3], [f'Baseline\nn={len(data[0])}', f'2nd trim.\nn={len(data[1])}', f'3rd trim.\nn={len(data[2])}'])
axs[1].set(ylabel='Glasses/day', title='B. Across pregnancy')
sm = [df.W0_summer.dropna(), df.W0_other.dropna()]
bp = axs[2].boxplot(sm, widths=0.5, patch_artist=True, showfliers=False, medianprops=dict(color=INK))
for p, c in zip(bp['boxes'], [ORANGE, BLUE]): p.set(facecolor=c, alpha=0.75, edgecolor=INK2)
axs[2].set_xticks([1, 2], ['Summer', 'Other seasons']); axs[2].set(ylabel='Glasses/day', title='C. By season (baseline)')
fig.suptitle('Figure 3. Daily water intake of pregnant women', x=0.01, ha='left', fontweight='bold'); fig.tight_layout(); save(fig, 'Fig3_water_distribution')

# ---------- Fig 4 outcome distributions
fig, axs = plt.subplots(1, 3, figsize=(10.5, 3.4), gridspec_kw={'width_ratios': [1.3, 0.9, 1.2]})
dm = df.DMFT.dropna()
axs[0].hist(dm, bins=np.arange(-0.5, 33.5, 1), color=ORANGE, ec='white', lw=0.6)
axs[0].set(xlabel='DMFT', ylabel='Women', title='A. DMFT distribution'); axs[0].text(0.98, 0.95, f'mean {dm.mean():.1f} (SD {dm.std():.1f})\nmedian {dm.median():.0f}; zero: {(dm == 0).mean() * 100:.1f}%', transform=axs[0].transAxes, ha='right', va='top', fontsize=8, color=INK2)
means = [df.D.mean(), df.M.mean(), df.F.mean()]
axs[1].bar(['Decayed\n(D)', 'Missing\n(M)', 'Filled\n(F)'], means, color=[ORANGE, YELLOW, AQUA], width=0.55, ec='white', lw=2)
for i, m in enumerate(means): axs[1].text(i, m + 0.1, f'{m:.1f}', ha='center', fontsize=8.5)
axs[1].set(ylabel='Mean teeth per woman', title='B. DMFT components')
labs = ['No / rarely', 'Sometimes', 'Often', 'Almost always']; cols = ['#d9d8d3', '#f6c9b3', '#ef9165', '#c9471a']
bottom = np.zeros(4); tl = ['Baseline', '1st trim.', '2nd trim.', '3rd trim.']
for lev in range(1, 5):
    pr = np.array([(df[f'bleed_ord{t}'] == lev).sum() / df[f'bleed_ord{t}'].notna().sum() * 100 for t in range(4)])
    axs[2].bar(tl, pr, bottom=bottom, color=cols[lev - 1], ec='white', lw=1.5, label=labs[lev - 1], width=0.6); bottom += pr
axs[2].set(ylabel='% of women', title='C. Gum bleeding when brushing'); axs[2].legend(fontsize=7.5, loc='upper center', bbox_to_anchor=(0.5, -0.12), ncol=4)
axs[2].set_ylim(0, 100)
fig.suptitle('Figure 4. Maternal oral-health outcomes', x=0.01, ha='left', fontweight='bold'); fig.tight_layout(); save(fig, 'Fig4_outcomes')

# ---------- Fig 5 outcomes by water quartile
d5 = df.dropna(subset=['water_q'])
Q = ['Q1', 'Q2', 'Q3', 'Q4']; rng = R['QUART']['DMFT|nb']['ranges']
fig, axs = plt.subplots(1, 3, figsize=(11, 3.6))
m = [d5[d5.water_q == q].DMFT.mean() for q in Q]; ci = [1.96 * d5[d5.water_q == q].DMFT.sem() for q in Q]
for i in range(4): axs[0].errorbar(i, m[i], yerr=ci[i], fmt='o', color=SEQ[i] if i else SEQ[1], mec=INK2, ms=9, ecolor=INK2, capsize=4, lw=1.4)
axs[0].set_xticks(range(4), [f'{q}\n{r}' for q, r in zip(Q, rng)], fontsize=8); axs[0].set(ylabel='Mean DMFT (95% CI)', title='A. Crude mean DMFT (point = mean)', ylim=(9.5, 13))
axs[0].set_xlim(-0.5, 3.5)
bottom = np.zeros(4)
for comp, c in [('D', ORANGE), ('M', YELLOW), ('F', AQUA)]:
    v = np.array([d5[d5.water_q == q][comp].mean() for q in Q])
    axs[1].bar(range(4), v, bottom=bottom, color=c, ec='white', lw=2, width=0.6, label=comp)
    for i in range(4): axs[1].text(i, bottom[i] + v[i] / 2, f'{v[i]:.1f}', ha='center', va='center', fontsize=7.5, color=INK)
    bottom += v
axs[1].set_xticks(range(4), Q); axs[1].set(ylabel='Mean teeth', title='B. D, M and F components'); axs[1].legend(ncol=3, fontsize=8, loc='upper right')
pr = []; lo = []; hi = []
for q in Q:
    x = d5[d5.water_q == q].bleed.dropna(); k, n = x.sum(), len(x); p = k / n
    z = 1.96; den = 1 + z ** 2 / n; c = (p + z ** 2 / (2 * n)) / den; h = z * np.sqrt(p * (1 - p) / n + z ** 2 / (4 * n ** 2)) / den
    pr.append(p * 100); lo.append((p - (c - h)) * 100); hi.append(((c + h) - p) * 100)
for i in range(4): axs[2].errorbar(i, pr[i], yerr=[[lo[i]], [hi[i]]], fmt='o', color=SEQ[i] if i else SEQ[1], mec=INK2, ms=9, ecolor=INK2, capsize=4, lw=1.4)
axs[2].set_xlim(-0.5, 3.5)
axs[2].set_xticks(range(4), Q); axs[2].set(ylabel='% with gum bleeding (95% CI)', title='C. Gum bleeding prevalence (Wilson CI)', ylim=(25, 45))
for ax in axs: ax.set_xlabel('Water-intake quartile (glasses/day)')
fig.suptitle('Figure 5. Oral-health outcomes by quartile of daily water intake', x=0.01, ha='left', fontweight='bold'); fig.tight_layout(); save(fig, 'Fig5_by_quartile')

# ---------- Fig 6 dose–response splines
fig, axs = plt.subplots(2, 2, figsize=(10, 6), gridspec_kw={'height_ratios': [3.2, 1]}, sharex='col')
for j, (k, lab, col, meas) in enumerate([('DMFT_nb', 'DMFT', ORANGE, 'IRR'), ('bleed_logit', 'Gum bleeding', BLUE, 'OR')]):
    s = R['SPL'][k]; g = np.array(s['grid'])
    ax = axs[0, j]; ax.fill_between(g, s['lo'], s['hi'], color=col, alpha=0.18, lw=0); ax.plot(g, s['est'], color=col, lw=2)
    ax.axhline(1, color=INK2, lw=0.8); ax.axvline(s['ref'], color=INK2, lw=0.6, ls=':')
    lin = T.loc[f"{'DMFT|nb' if j == 0 else 'bleed|logit'}|adj2|MI|glass"]
    ax.plot(g, float(lin.est) ** (g - s['ref']), color=INK2, lw=1, ls='--', label=f'log-linear fit ({meas} {float(lin.est):.3f}/glass)')
    ax.set(ylabel=f'Adjusted {meas} (95% CI)', title=f"{'A' if j == 0 else 'B'}. {lab}: restricted cubic spline (4 df)")
    pnl = R['RES']['p_nonlinear_range']['DMFT_nb' if j == 0 else 'bleed_logit']
    ax.text(0.98, 0.95, f"reference = median ({s['ref']:.2f} glasses/day)\nP overall = {s['p_overall']:.3g}\nP non-linearity = {pnl[1]:.2f} (range over 20 imputations {pnl[0]:.2f}–{pnl[2]:.2f})",
            transform=ax.transAxes, ha='right', va='top', fontsize=7.5, color=INK2)
    ax.legend(loc='lower left', fontsize=7.5)
    h = axs[1, j]; wv = np.array(s['water']); h.hist(wv[(wv >= g.min()) & (wv <= g.max())], bins=40, color='#c9c8c2', ec='white')
    h.set(xlabel='Daily water intake (glasses/day)', ylabel='Women')
fig.suptitle('Figure 6. Dose–response association between water intake and maternal oral health (fully adjusted, imputation 1)', x=0.01, ha='left', fontweight='bold')
fig.tight_layout(); save(fig, 'Fig6_dose_response')

# ---------- Fig 7 forest: main models
def fp(p): return '<0.001' if p < 0.001 else f'={p:.3f}'
def ticks(ax):
    lo, hi = ax.get_xlim(); c = [0.70, 0.75, 0.80, 0.85, 0.90, 0.92, 0.94, 0.96, 0.98, 1.00, 1.02, 1.04, 1.06, 1.10]
    t = [v for v in c if lo <= v <= hi]
    if len(t) > 7: t = t[::2] if 1.0 in t[::2] else t[1::2]
    ax.set_xticks(t); ax.set_xticklabels([f'{v:.2f}' for v in t])
def forest(ax, rows, xlabel, log=True, ref=1.0, color=BLUE):
    y = np.arange(len(rows))[::-1]
    for yi, r in zip(y, rows):
        if r is None: continue
        lab, est, lo, hi, p, n, c = r
        ax.plot([lo, hi], [yi, yi], color=c, lw=1.6); ax.plot(est, yi, 'o', ms=6, color=c, mec='white', mew=1)
        ax.text(1.02, yi, f'{est:.3f} ({lo:.3f}–{hi:.3f})   p{fp(p)}   n={n}', transform=ax.get_yaxis_transform(), va='center', fontsize=7.5, color=INK)
    ax.set_yticks(y, [r[0] if r else '' for r in rows], fontsize=8)
    ax.axvline(ref, color=INK2, lw=0.8)
    if log: ax.set_xscale('log'); ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter()); ax.xaxis.set_major_formatter(matplotlib.ticker.FormatStrFormatter('%.2f'))
    ax.set_xlabel(xlabel); ax.grid(axis='y', visible=False)
    if log: ticks(ax)
def row(key, lab, c=BLUE):
    r = T.loc[key]; return (lab, float(r.est), float(r.lo), float(r.hi), float(r.p), int(r.n), c)
fig, axs = plt.subplots(2, 1, figsize=(9, 8.4), gridspec_kw={'height_ratios': [1.05, 1]})
rows = []
for dat, cc in [('CC', INK2), ('MI', ORANGE)]:
    for a, al in [('crude', 'Crude'), ('adj1', 'Model 1: socio-demographic'), ('adj2', 'Model 2: fully adjusted')]:
        rows.append(row(f'DMFT|nb|{a}|{dat}|glass', f"DMFT – {al} [{'complete-case' if dat == 'CC' else 'MI'}]", cc))
rows += [None, row('D|nb|adj2|MI|glass', 'Decayed teeth (D) – Model 2 [MI]', YELLOW), row('M|nb|adj2|MI|glass', 'Missing teeth (M) – Model 2 [MI]', YELLOW), row('F|nb|adj2|MI|glass', 'Filled teeth (F) – Model 2 [MI]', YELLOW)]
forest(axs[0], rows, 'Incidence-rate ratio per 1 glass/day (negative binomial, log scale)')
axs[0].set_title('A. DMFT and its components', loc='left')
rows = []
for dat, cc in [('CC', INK2), ('MI', BLUE)]:
    for a, al in [('crude', 'Crude'), ('adj1', 'Model 1: socio-demographic'), ('adj2', 'Model 2: fully adjusted')]:
        rows.append(row(f'bleed|logit|{a}|{dat}|glass', f"Gum bleeding – {al} [{'complete-case' if dat == 'CC' else 'MI'}]", cc))
rows += [None, row('bleed_ord|ordinal|adj2|MI|glass', 'Bleeding severity, 4-level ordinal – Model 2 [MI]', AQUA),
         row('bleed_long|gee|crude|CC|glass', 'Repeated bleeding T0–T3, GEE – crude', AQUA), row('bleed_long|gee|adj2|CC|glass', 'Repeated bleeding T0–T3, GEE – Model 2', AQUA)]
forest(axs[1], rows, 'Odds ratio per 1 glass/day (log scale)'); axs[1].set_title('B. Gum bleeding when brushing', loc='left')
fig.suptitle('Figure 7. Association of daily water intake with maternal oral health across model specifications', x=0.01, ha='left', fontweight='bold')
fig.tight_layout(); save(fig, 'Fig7_forest_main')

# ---------- Fig 8 sensitivity
fig, axs = plt.subplots(1, 2, figsize=(13, 5.4))
order = list(S[S.outcome == 'DMFT'].analysis)
for ax, oc, xl, c in [(axs[0], 'DMFT', 'IRR for DMFT per unit exposure', ORANGE), (axs[1], 'bleed', 'OR for gum bleeding per unit exposure', BLUE)]:
    s_ = S[S.outcome == oc].set_index('analysis'); rows = []
    for a_ in order:
        if a_ in s_.index:
            r = s_.loc[a_]; rows.append((a_, r.est, r.lo, r.hi, r.p, int(r.n), INK if 'Main' in a_ else c))
        else: rows.append((a_ + ' (n/a)', np.nan, np.nan, np.nan, np.nan, 0, c))
    y = np.arange(len(rows))[::-1]
    for yi, r in zip(y, rows):
        if np.isnan(r[1]): continue
        ax.plot([r[2], r[3]], [yi, yi], color=r[6], lw=1.6); ax.plot(r[1], yi, 'o', ms=6, color=r[6], mec='white')
        ax.text(1.02, yi, f'{r[1]:.3f} ({r[2]:.3f}–{r[3]:.3f})  p{fp(r[4])}', transform=ax.get_yaxis_transform(), va='center', fontsize=7.5)
    ax.set_yticks(y, [r[0] for r in rows] if oc == 'DMFT' else ['' for _ in rows], fontsize=8)
    ax.axvline(1, color=INK2, lw=0.8); ax.set_xscale('log'); ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter()); ticks(ax)
    ax.set_xlabel(xl); ax.grid(axis='y', visible=False); ax.set_title('A. DMFT' if oc == 'DMFT' else 'B. Gum bleeding', loc='left')
fig.suptitle('Figure 8. Sensitivity analyses (fully adjusted; per 1 glass/day unless stated)', x=0.01, ha='left', fontweight='bold'); fig.tight_layout(); fig.subplots_adjust(wspace=0.55); save(fig, 'Fig8_sensitivity')

# ---------- Fig 9 effect modification
fig, axs = plt.subplots(1, 2, figsize=(12, 5.4))
for ax, oc, xl, c in [(axs[0], 'DMFT', 'IRR for DMFT per 1 glass/day', ORANGE), (axs[1], 'bleed', 'OR for gum bleeding per 1 glass/day', BLUE)]:
    e = EM[EM.outcome == oc]; rows = []
    for mod, g in e.groupby('modifier', sort=False):
        rows.append((f"{mod}  (P interaction = {g.p_int.iloc[0]:.2f})", np.nan, np.nan, np.nan, np.nan, 0, c))
        for _, r in g.iterrows(): rows.append((f"    {r.group}", r.est, r.lo, r.hi, r.p, int(r.n), c))
    y = np.arange(len(rows))[::-1]
    for yi, r in zip(y, rows):
        if np.isnan(r[1]): continue
        ax.plot([r[2], r[3]], [yi, yi], color=c, lw=1.6); ax.plot(r[1], yi, 'o', color=c, ms=6, mec='white')
        ax.text(1.02, yi, f'{r[1]:.3f} ({r[2]:.3f}–{r[3]:.3f})  n={r[5]}', transform=ax.get_yaxis_transform(), va='center', fontsize=7.5)
    ax.set_yticks(y, [r[0] for r in rows] if oc == 'DMFT' else ['' for _ in rows], fontsize=8); ax.axvline(1, color=INK2, lw=0.8); ax.set_xscale('log')
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter()); ticks(ax)
    ax.set_xlabel(xl); ax.grid(axis='y', visible=False); ax.set_title('A. DMFT' if oc == 'DMFT' else 'B. Gum bleeding', loc='left')
fig.suptitle('Figure 9. Subgroup analyses (fully adjusted, multiple imputation)', x=0.01, ha='left', fontweight='bold'); fig.tight_layout(); fig.subplots_adjust(wspace=0.7); save(fig, 'Fig9_subgroups')

# ---------- Fig 10 longitudinal bleeding
pw = pd.read_csv('prev_time_w.csv')
fig, ax = plt.subplots(figsize=(6.6, 3.8))
for lab, c, mk in [('Low', '#8fbcef', 'o'), ('Middle', '#3d86dc', 's'), ('High', '#123f78', 'D')]:
    x = pw[pw.wt == lab]; p = x['mean'].values; n = x['count'].values; se = np.sqrt(p * (1 - p) / n)
    ax.errorbar(x.time + {'Low': -0.06, 'Middle': 0, 'High': 0.06}[lab], p * 100, yerr=1.96 * se * 100, color=c, marker=mk, ms=6, lw=2, capsize=3, label=f'{lab} water-intake tertile', mec='white')
ax.set_xticks([0, 1, 2, 3], ['Baseline', '1st trimester', '2nd trimester', '3rd trimester']); ax.set(ylabel='% with gum bleeding (95% CI)', ylim=(25, 52))
g = R['GEE']['adj2']
ax.text(0.02, 0.04, f"GEE (exchangeable), time-varying intake, fully adjusted:\nOR {g['OR']:.3f} ({g['lo']:.3f}–{g['hi']:.3f}) per glass/day, p = {g['p']:.2f}; {g['n_women']:,} women, {g['n_obs']:,} obs.",
        transform=ax.transAxes, fontsize=7.5, color=INK2)
ax.legend(fontsize=8, loc='upper left'); ax.set_title('Figure 10. Gum bleeding across pregnancy by tertile of concurrent water intake', loc='left')
save(fig, 'Fig10_longitudinal')
print(sorted(os.listdir('fig')))
