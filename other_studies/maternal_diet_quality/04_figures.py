"""Diet objective - step 4: figures."""
import json, numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm, LinearSegmentedColormap
from items import GROUP_LABEL

BLUE, ORANGE, AQUA, YELLOW, MAG = '#2a78d6', '#eb6834', '#1baf7a', '#eda100', '#e87ba4'
INK, INK2, GRID = '#0b0b0b', '#52514e', '#e4e3df'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9, 'axes.edgecolor': INK2, 'axes.labelcolor': INK,
                     'xtick.color': INK2, 'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': 0.6, 'axes.axisbelow': True,
                     'figure.dpi': 110, 'savefig.dpi': 300, 'axes.titleweight': 'bold', 'axes.titlesize': 10, 'legend.frameon': False})
A = pd.read_csv('out/sec_A_perSD.csv'); B = pd.read_csv('out/sec_B_quartiles.csv'); D = pd.read_csv('out/sec_D_water.csv')
E = pd.read_csv('out/sec_E_mutual.csv'); CUR = pd.read_csv('out/diet_spline_curves.csv'); FL = json.load(open('out/flow_diet.json'))
LOAD = pd.read_csv('out/pca_loadings.csv', index_col=0)
LAB = {'hPDI': 'Healthful plant-based index (hPDI)', 'uPDI': 'Unhealthful plant-based index (uPDI)', 'PDI': 'Overall plant-based index (PDI)',
       'DASH': 'DASH score', 'aMED': 'Mediterranean score (aMED-8)', 'EDIP': 'Inflammatory pattern (EDIP)',
       'PC1': 'Pattern 1: refined-bread', 'PC2': 'Pattern 2: fast-food / hydrogenated fat', 'PC3': 'Pattern 3: sugar–tea',
       'free_sugar_g': 'Free sugar (g/day)', 'sugar_occ': 'Sugar intake occasions/day', 'SWT': 'Sugar, sweets and desserts', 'SSB': 'Sugar-sweetened beverages',
       'FV': 'Fruit and vegetables', 'FRU': 'Whole fruit', 'VEG': 'Vegetables', 'DAIRY': 'Dairy', 'WG': 'Whole grains (sangak)', 'RG': 'Refined grains',
       'NUT': 'Nuts and seeds', 'LEG': 'Legumes', 'RPMEAT': 'Red, processed and organ meat', 'FISH': 'Fish', 'TEA': 'Tea', 'water': 'Plain water (per glass/day)'}
GROUPS = [('Diet-quality indices', ['hPDI', 'uPDI', 'PDI', 'DASH', 'aMED', 'EDIP']), ('Dietary patterns (PCA)', ['PC1', 'PC2', 'PC3']),
          ('Sugar', ['sugar_occ', 'free_sugar_g', 'SWT', 'SSB']),
          ('Food groups', ['FV', 'FRU', 'VEG', 'DAIRY', 'WG', 'RG', 'NUT', 'LEG', 'RPMEAT', 'FISH', 'TEA'])]
OCL = {'DMFT': 'DMFT', 'D': 'Decayed (D)', 'M': 'Missing (M)', 'F': 'Filled (F)', 'bleed': 'Gum bleeding'}
def save(fig, name): fig.savefig(f'fig/{name}.png', bbox_inches='tight', facecolor='white'); plt.close(fig)
def fp(p): return '< 0.001' if p < 0.001 else f'= {p:.3f}'
def logticks(ax, cand):
    lo, hi = ax.get_xlim(); t = [v for v in cand if lo <= v <= hi]
    ax.set_xticks(t); ax.set_xticklabels([f'{v:.2f}' for v in t]); ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
import os; os.makedirs('fig', exist_ok=True)

# ---------------- Figure 1: flow
fig, ax = plt.subplots(figsize=(6.8, 5.6)); ax.axis('off'); ax.set_xlim(0, 10); ax.set_ylim(0, 10)
def box(x, y, w, h, t, fc='#f3f7fd'):
    ax.add_patch(matplotlib.patches.FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.02,rounding_size=0.12', fc=fc, ec=BLUE, lw=1))
    ax.text(x + w / 2, y + h / 2, t, ha='center', va='center', fontsize=8.3, color=INK)
def arr(x1, y1, x2, y2): ax.annotate('', (x2, y2), (x1, y1), arrowprops=dict(arrowstyle='-|>', color=INK2, lw=1))
k = list(FL.keys())
box(1.0, 8.6, 8.0, 1.0, f"Women enrolled, Yazd site of the PERSIAN Birth Cohort\nn = {FL[k[0]]:,}")
box(1.0, 6.9, 8.0, 1.0, f"Baseline food-frequency questionnaire recorded\nn = {FL[k[1]]:,}")
box(1.0, 5.2, 8.0, 1.0, f"Valid FFQ (≥ 85% of the 90 items answered)\nn = {FL[k[2]]:,}")
box(1.0, 3.5, 8.0, 1.0, f"Plausible energy intake (log energy within mean ± 3 SD;\n{FL['energy_cut'][0]:.0f}–{FL['energy_cut'][1]:.0f} kcal/day)  n = {FL[k[3]]:,}")
box(0.3, 1.1, 4.3, 1.2, f"DMFT analysis\nn = {FL[k[4]]:,}", '#e9f6f0'); box(5.4, 1.1, 4.3, 1.2, f"Gum-bleeding analysis\nn = {FL[k[5]]:,}", '#e9f6f0')
for y in (8.6, 6.9, 5.2): arr(5, y, 5, y - 0.7)
arr(4, 3.5, 2.45, 2.3); arr(6, 3.5, 7.55, 2.3)
ax.text(5.25, 8.25, f"Excluded, no FFQ: {FL[k[0]] - FL[k[1]]}", fontsize=7.5, color=INK2, va='center'); ax.text(5.25, 6.55, f"Excluded, < 85% of items answered: {FL[k[1]] - FL[k[2]]}", fontsize=7.5, color=INK2, va='center')
ax.text(5.25, 4.85, f"Excluded, implausible energy: {FL[k[2]] - FL[k[3]]}", fontsize=7.5, color=INK2, va='center')
save(fig, 'D01_flow')

# ---------------- Figure 2: forest, per SD, Model 2 (DMFT and gum bleeding)
m2 = A[A.model == 'Model 2']
fig, axes = plt.subplots(1, 2, figsize=(10.2, 8.6), sharey=True, gridspec_kw=dict(wspace=0.55))
rows = []
for g, ex in GROUPS:
    rows.append(('__' + g, None)); rows += [(e, e) for e in ex]
y = np.arange(len(rows))[::-1]
for ax, oc, col, xl in [(axes[0], 'DMFT', BLUE, 'IRR per SD (95% CI)'), (axes[1], 'bleed', ORANGE, 'OR per SD (95% CI)')]:
    for yi, (lab, e) in zip(y, rows):
        if e is None:
            ax.axhspan(yi - 0.5, yi + 0.5, color='#eef3fa', lw=0, zorder=0); continue
        r = m2[(m2.exposure == e) & (m2.outcome == oc)].iloc[0]
        c = col if r.p < 0.05 else '#9d9c98'
        ax.plot([r.lo, r.hi], [yi, yi], color=c, lw=1.6); ax.plot(r.est, yi, 'o', ms=5.5, color=c, mec='white', mew=0.8)
        ax.text(1.03, yi, f'{r.est:.3f} ({r.lo:.3f}–{r.hi:.3f})', transform=ax.get_yaxis_transform(), va='center', fontsize=6.9, color=INK if r.p < 0.05 else INK2)
    ax.axvline(1, color=INK2, lw=0.8); ax.set_xscale('log'); ax.set_xlabel(xl); ax.set_title(OCL[oc], loc='left')
    ax.set_ylim(-0.6, len(rows) - 0.4)
axes[0].set_xlim(0.9, 1.12); axes[1].set_xlim(0.78, 1.25)
logticks(axes[0], [0.90, 0.95, 1.0, 1.05, 1.10]); logticks(axes[1], [0.8, 0.9, 1.0, 1.1, 1.2])
axes[0].set_yticks(y, [(r[0][2:] if r[1] is None else LAB[r[1]]) for r in rows], fontsize=8)
for t, r in zip(axes[0].get_yticklabels(), rows):
    if r[1] is None: t.set_fontweight('bold')
fig.text(0.5, -0.01, 'Model 2: age, SES quintile, recruitment center, energy, BMI, gravidity, tobacco, diabetes, brushing, flossing, herbal intake and dental visit; 20 imputations.\nColoured = p < 0.05; grey = p ≥ 0.05. Scores and intakes standardised (per 1 SD).', ha='center', fontsize=7.4, color=INK2)
save(fig, 'D02_forest')

# ---------------- Figure 3: heatmap of all outcomes
ex = [e for _, g in GROUPS for e in g]; ocs = ['DMFT', 'D', 'M', 'F', 'bleed']
M = np.array([[np.log(m2[(m2.exposure == e) & (m2.outcome == o)].est.iloc[0]) for o in ocs] for e in ex])
P = np.array([[m2[(m2.exposure == e) & (m2.outcome == o)].p.iloc[0] for o in ocs] for e in ex])
fdr = pd.read_csv('out/sec_J_fdr.csv')
Q = np.array([[fdr[(fdr.exposure == e) & (fdr.outcome == o)].q_fdr.iloc[0] for o in ocs] for e in ex])
cmap = LinearSegmentedColormap.from_list('div', ['#1a5aa8', '#6a9fe3', '#f2f1ee', '#f0a07a', '#c2410c'])
fig, ax = plt.subplots(figsize=(6.6, 8.2)); ax.grid(False)
v = 0.13; im = ax.imshow(M, cmap=cmap, norm=TwoSlopeNorm(0, -v, v), aspect='auto')
for i in range(len(ex)):
    for j in range(len(ocs)):
        mark = '**' if Q[i, j] < 0.05 else ('*' if P[i, j] < 0.05 else '')
        ax.text(j, i, f'{np.exp(M[i, j]):.2f}{mark}', ha='center', va='center', fontsize=7.2, color=INK)
ax.set_xticks(range(len(ocs)), [OCL[o] for o in ocs], fontsize=8); ax.xaxis.tick_top()
ax.set_yticks(range(len(ex)), [LAB[e] for e in ex], fontsize=7.8)
pos = 0
for g, gl in GROUPS[:-1]:
    pos += len(gl); ax.axhline(pos - 0.5, color='white', lw=2.5)
cb = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02); cb.set_label('IRR or OR per SD (log scale)')
cb.set_ticks(np.log([0.88, 0.94, 1.0, 1.06, 1.13])); cb.set_ticklabels(['0.88', '0.94', '1.00', '1.06', '1.13'])
ax.set_xlabel('* p < 0.05;  ** FDR q < 0.05 (Benjamini–Hochberg across all 120 tests). Model 2.', fontsize=7.4, color=INK2)
save(fig, 'D03_heatmap')

# ---------------- Figure 4: quartiles for key exposures
def qplot(ax, e, oc, col):
    s = B[(B.exposure == e) & (B.outcome == oc)]
    est = [1.0] + list(s.est); lo = [1.0] + list(s.lo); hi = [1.0] + list(s.hi); x = np.arange(4)
    ax.errorbar(x, est, yerr=[np.array(est) - np.array(lo), np.array(hi) - np.array(est)], fmt='o', color=col, ms=6, capsize=3, lw=1.5, mec='white')
    ax.axhline(1, color=INK2, lw=0.8); ax.set_xticks(x, ['Q1\n(ref)', 'Q2', 'Q3', 'Q4']); ax.set_yscale('log')
    ax.set_title(f'{LAB[e]}', loc='left', fontsize=9)
    ax.text(0.98, 0.04, f'P-trend {fp(s.p_trend.iloc[0])}', transform=ax.transAxes, ha='right', fontsize=7.8, color=INK)
    ax.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
fig, axes = plt.subplots(2, 4, figsize=(11, 5.8), gridspec_kw=dict(hspace=0.55, wspace=0.35))
for ax, e in zip(axes[0], ['sugar_occ', 'free_sugar_g', 'aMED', 'DAIRY']):
    qplot(ax, e, 'DMFT', BLUE); ax.set_ylim(0.85, 1.3); ax.set_yticks([0.9, 1.0, 1.1, 1.2], ['0.90', '1.00', '1.10', '1.20'])
axes[0, 0].set_ylabel('DMFT: IRR (95% CI)')
for ax, e in zip(axes[1], ['FV', 'aMED', 'DASH', 'sugar_occ']):
    qplot(ax, e, 'bleed', ORANGE); ax.set_ylim(0.5, 1.8); ax.set_yticks([0.6, 0.8, 1.0, 1.25, 1.6], ['0.60', '0.80', '1.00', '1.25', '1.60'])
axes[1, 0].set_ylabel('Gum bleeding: OR (95% CI)')
save(fig, 'D04_quartiles')

# ---------------- Figure 5: dose-response curves
XL = {'sugar_occ': 'Sugar intake occasions/day', 'free_sugar_g': 'Free sugar, g/day', 'aMED': 'aMED-8 score', 'DAIRY': 'Dairy, servings/day',
      'FV': 'Fruit and vegetables, servings/day', 'DASH': 'DASH score'}
fig, axes = plt.subplots(2, 3, figsize=(10.5, 6.2), gridspec_kw=dict(hspace=0.5, wspace=0.3))
spl = pd.read_csv('out/sec_I_splines.csv')
for ax, (e, oc, col) in zip(axes.flat, [('sugar_occ', 'DMFT', BLUE), ('free_sugar_g', 'DMFT', BLUE), ('DAIRY', 'DMFT', BLUE),
                                        ('FV', 'bleed', ORANGE), ('aMED', 'bleed', ORANGE), ('sugar_occ', 'bleed', ORANGE)]):
    c = CUR[(CUR.exposure == e) & (CUR.outcome == oc)]
    ax.fill_between(c.x, c.lo, c.hi, color=col, alpha=0.16, lw=0); ax.plot(c.x, c.est, color=col, lw=2)
    ax.axhline(1, color=INK2, lw=0.8); ax.set_yscale('log'); ax.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_xlabel(XL[e]); ax.set_ylabel('IRR (DMFT)' if oc == 'DMFT' else 'OR (gum bleeding)')
    s = spl[(spl.exposure == e) & (spl.outcome == oc)].iloc[0]
    ax.set_title(f"{'DMFT' if oc == 'DMFT' else 'Gum bleeding'}: {XL[e].split(',')[0]}", loc='left', fontsize=9)
    ax.text(0.03, 0.93, f"Overall p {fp(s.p_overall)}\nNon-linearity p {fp(s.p_nonlinear)}", transform=ax.transAxes, fontsize=7.3, va='top', color=INK)
    tk = [0.8, 0.9, 1.0, 1.1, 1.25] if oc == 'DMFT' else [0.6, 0.8, 1.0, 1.25, 1.6]
    lo, hi = ax.get_ylim(); ax.set_yticks([t for t in tk if lo <= t <= hi], [f'{t:.2f}' for t in tk if lo <= t <= hi])
save(fig, 'D05_splines')

# ---------------- Figure 6: plain water alongside diet
fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.2), gridspec_kw=dict(wspace=1.25, width_ratios=[1, 1.05]))
ax = axes[0]; d1 = D[(D.section == 'D1') & (D.outcome == 'DMFT')].reset_index(drop=True)
labs = ['Model 2 (no diet term)'] + [f'+ {LAB.get(a, a)}' if a in LAB else '+ hPDI, sugar occasions,\n   fruit/vegetables and dairy' for a in d1.adj_for[1:]]
y = np.arange(len(d1))[::-1]
for yi, (_, r) in zip(y, d1.iterrows()):
    c = BLUE if yi != y[0] else INK
    ax.plot([r.lo, r.hi], [yi, yi], color=c, lw=1.6); ax.plot(r.est, yi, 'o', color=c, ms=5.5, mec='white')
    ax.text(1.03, yi, f'{r.est:.3f} ({r.lo:.3f}–{r.hi:.3f})', transform=ax.get_yaxis_transform(), va='center', fontsize=7)
ax.set_yticks(y, labs, fontsize=7.6); ax.axvline(1, color=INK2, lw=0.8); ax.set_xlim(0.965, 1.002)
ax.set_xlabel('DMFT: IRR per glass/day of plain water'); ax.set_title('A. Plain water, adjusted for each diet measure', loc='left')
ax = axes[1]; d2 = D[(D.section == 'D2') & (D.outcome == 'DMFT') & D.exposure.isin(['sugar_occ', 'aMED', 'DAIRY', 'DASH'])]
rows = []
for e in ['sugar_occ', 'aMED', 'DASH', 'DAIRY']:
    s = d2[d2.exposure == e]
    rows.append((f'{LAB[e]}', None, None, None, None, s.p_int.iloc[0]))
    rows.append(('   Low water, unfavourable (ref)', 1, 1, 1, 0, None))
    for _, r in s.iterrows():
        rows.append(('   ' + r.term.replace(f' {e}', '').replace('favourable', 'favourable'), r.est, r.lo, r.hi, 1, None))
y = np.arange(len(rows))[::-1]
for yi, r in zip(y, rows):
    if r[1] is None:
        ax.axhspan(yi - 0.5, yi + 0.5, color='#eef3fa', lw=0, zorder=0)
        ax.text(1.03, yi, f'P-interaction {fp(r[5])}', transform=ax.get_yaxis_transform(), va='center', fontsize=7, color=INK2); continue
    col = AQUA if 'High water, favourable' in r[0] else (BLUE if r[4] else INK2)
    ax.plot([r[2], r[3]], [yi, yi], color=col, lw=1.6); ax.plot(r[1], yi, 's' if not r[4] else 'o', color=col, ms=5.5, mec='white')
    if r[4]: ax.text(1.03, yi, f'{r[1]:.3f} ({r[2]:.3f}–{r[3]:.3f})', transform=ax.get_yaxis_transform(), va='center', fontsize=7)
ax.set_yticks(y, [r[0] for r in rows], fontsize=7.4)
for t, r in zip(ax.get_yticklabels(), rows):
    if r[1] is None: t.set_fontweight('bold')
ax.axvline(1, color=INK2, lw=0.8); ax.set_xlabel('DMFT: IRR (95% CI)'); ax.set_title('B. Joint categories: plain water × diet (median splits)', loc='left')
fig.text(0.5, -0.04, f'High water = ≥ median ({D.water_median.dropna().iloc[0]:.2f} glasses/day). Favourable = below-median sugar occasions or above-median aMED, DASH or dairy. Model 2 (energy-adjusted), 20 imputations.', ha='center', fontsize=7.3, color=INK2)
save(fig, 'D06_water_diet')

# ---------------- Figure 7: PCA loadings
fig, ax = plt.subplots(figsize=(5.6, 6.4)); ax.grid(False)
Lm = LOAD.values; im = ax.imshow(Lm, cmap=cmap, norm=TwoSlopeNorm(0, -0.9, 0.9), aspect='auto')
for i in range(Lm.shape[0]):
    for j in range(Lm.shape[1]):
        ax.text(j, i, f'{Lm[i, j]:.2f}', ha='center', va='center', fontsize=7.4, color=INK, fontweight='bold' if abs(Lm[i, j]) >= 0.3 else 'normal')
ax.set_xticks(range(3), ['Refined-bread', 'Fast-food /\nhydrogenated fat', 'Sugar–tea'], fontsize=8); ax.xaxis.tick_top()
ax.set_yticks(range(len(LOAD)), [GROUP_LABEL[g] for g in LOAD.index], fontsize=7.8)
cb = fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02); cb.set_label('Varimax-rotated loading')
info = json.load(open('out/pca_info.json'))
ax.set_xlabel(f"Loadings |≥ 0.30| in bold. Variance explained: {', '.join(f'{100 * v:.1f}%' for v in info['var_expl'])}.", fontsize=7.4, color=INK2)
save(fig, 'D07_pca')

# ---------------- Figure 8: sugar amount vs frequency (mutually adjusted)
E2 = E[E.section == 'E2']
fig, ax = plt.subplots(figsize=(6.4, 3.2))
rows = [(OCL[o], e) for o in ['DMFT', 'D', 'bleed'] for e in ['free_sugar_g', 'sugar_occ']]
y = np.arange(len(rows))[::-1]
for yi, (o, e) in zip(y, rows):
    oc = [k for k, v in OCL.items() if v == o][0]; r = E2[(E2.outcome == oc) & (E2.exposure == e)].iloc[0]
    col = ORANGE if e == 'sugar_occ' else YELLOW
    ax.plot([r.lo, r.hi], [yi, yi], color=col, lw=1.8); ax.plot(r.est, yi, 'o', color=col, ms=6, mec='white')
    ax.text(1.02, yi, f'{r.est:.3f} ({r.lo:.3f}–{r.hi:.3f}), p {fp(r.p)}', transform=ax.get_yaxis_transform(), va='center', fontsize=7)
ax.set_yticks(y, [f"{o}: {'frequency (occasions/day)' if e == 'sugar_occ' else 'amount (free sugar g/day)'}" for o, e in rows], fontsize=7.8)
ax.axvline(1, color=INK2, lw=0.8); ax.set_xscale('log'); ax.set_xlim(0.83, 1.28); logticks(ax, [0.85, 0.9, 1.0, 1.1, 1.2])
ax.set_xlabel('IRR / OR per SD, amount and frequency in the same model (Model 2)')
save(fig, 'D08_sugar_amount_frequency')
print('figures written')
