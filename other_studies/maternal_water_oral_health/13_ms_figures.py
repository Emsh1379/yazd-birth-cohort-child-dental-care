"""Manuscript Figures 2-4 (BMC Oral Health): predicted outcomes by water intake, mutually adjusted beverages, longitudinal estimates."""
import numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FixedFormatter, NullLocator

BLUE, ORANGE, AMBER, GREEN, PINK, INK, INK2 = '#2a78d6', '#e8622c', '#eda100', '#13a777', '#e76fa0', '#222222', '#555555'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.edgecolor': INK2, 'axes.titleweight': 'bold', 'axes.titlesize': 10.5, 'axes.titlelocation': 'left',
                     'xtick.color': INK2, 'ytick.color': INK2, 'axes.labelcolor': INK, 'legend.frameon': False})
GRID = dict(color='#e3e3e3', lw=0.8, zorder=0)
R = pd.read_csv('out/results_all.csv'); MAR = pd.read_csv('out/margins.csv'); L = pd.read_csv('out/longitudinal_results.csv')
def save(fig, name):
    fig.savefig(f'fig/{name}.png', dpi=400, bbox_inches='tight', facecolor='white'); plt.close(fig)

# ---------------------------------------------------------------- Figure 2: predicted values by water intake
W = MAR[MAR['by'] == 'water'].copy(); W['x'] = W.scenario.str.extract(r'^(\d+)')[0].astype(int)
fig, axs = plt.subplots(1, 3, figsize=(12.5, 4.0))
def line(ax, s, col, lab=None, fmt='{:.1f}', annotate=True, dy=0.12):
    ax.fill_between(s.x, s.pred_lo, s.pred_hi, color=col, alpha=0.16, lw=0, zorder=1)
    ax.plot(s.x, s.pred, color=col, lw=2.2, marker='o', ms=6, mec='white', mew=1, zorder=3)
    if annotate:
        for x, y in zip(s.x, s.pred): ax.text(x, y + dy, fmt.format(y), ha='center', va='bottom', fontsize=8.3, color=INK)
    if lab: ax.text(s.x.iloc[-1] + 0.25, s.pred.iloc[-1], lab, va='center', fontsize=8.8, color=INK)
ax = axs[0]; s = W[W.outcome == 'DMFT'].sort_values('x'); line(ax, s, BLUE)
lo, hi = np.floor(s.pred_lo.min() * 2) / 2 - 0.25, np.ceil(s.pred_hi.max() * 2) / 2 + 0.25
ax.set_ylim(lo, hi); ax.set_ylabel('Predicted DMFT'); ax.set_title('A  DMFT')
ax = axs[1]
for oc, col, lab in [('F', GREEN, 'Filled (F)'), ('M', AMBER, 'Missing (M)'), ('D', ORANGE, 'Decayed (D)')]:
    line(ax, W[W.outcome == oc].sort_values('x'), col, lab, annotate=False)
ax.set_ylim(0, 7); ax.set_xlim(0.6, 10.2); ax.set_ylabel('Predicted number of teeth'); ax.set_title('B  DMFT components')
ax = axs[2]; s = W[W.outcome == 'bleed'].sort_values('x'); line(ax, s, BLUE, fmt='{:.0f}%', dy=0.6)
ax.set_ylim(20, 45); ax.set_ylabel('Predicted % with gum bleeding'); ax.set_title('C  Gum bleeding')
for ax in axs:
    ax.set_xticks([1, 2, 3, 4, 6, 8]); ax.set_xlabel('Plain-water intake (glasses/day)'); ax.grid(**GRID)
fig.tight_layout(w_pad=3); save(fig, 'Fig2')

# ---------------------------------------------------------------- Figure 3: beverages, mutually adjusted (Model 3)
C = R[(R.section == 'C_beverages_mutual') & (R.model == 'Model 3 (mutually adjusted)')]
TERMS = [('water', 'Plain water', BLUE), ('tea_gl', 'Tea', AMBER), ('ssb_gl', 'Sugar-sweetened beverages', ORANGE), ('milk_gl', 'Milk', GREEN),
         ('doogh_gl', 'Doogh', PINK), ('sugar25', 'Total sugar (per 25 g/day)', '#444444')]
PANELS = [('DMFT', 'A  DMFT', 'IRR'), ('D', 'B  Decayed teeth', 'IRR'), ('F', 'C  Filled teeth', 'IRR'), ('bleed', 'D  Gum bleeding', 'OR')]
fig, axs = plt.subplots(1, 4, figsize=(14.5, 4.3), sharey=True)
for ax, (oc, title, meas) in zip(axs, PANELS):
    s = C[C.outcome == oc].set_index('term')
    for i, (t, lab, col) in enumerate(TERMS):
        r = s.loc[t]; y = -i; sig = r.p < 0.05
        ax.plot([r.lo, r.hi], [y, y], color=col, lw=2.4, zorder=2)
        ax.plot(r.est, y, 'o', ms=8, mfc=col if sig else 'white', mec=col, mew=2, zorder=3)
        ax.text(r.est, y + 0.17, f'{r.est:.2f}', ha='center', va='bottom', fontsize=8.3, color=INK)
    ax.axvline(1, color=INK, lw=1.1, zorder=1.5); ax.set_xscale('log')
    lo, hi = s.lo.min(), s.hi.max(); ax.set_xlim(lo / 1.02, hi * 1.02)
    cand = [0.7, 0.8, 0.9, 1.0, 1.1, 1.25, 1.5, 1.75, 2.0]; tk = [c for c in cand if lo / 1.02 <= c <= hi * 1.02]
    ax.xaxis.set_major_locator(FixedLocator(tk)); ax.xaxis.set_major_formatter(FixedFormatter([f'{c:.2f}' for c in tk])); ax.xaxis.set_minor_locator(NullLocator())
    ax.grid(axis='x', **GRID); ax.set_title(title); ax.set_xlabel(f'{meas} per glass/day (log scale)')
axs[0].set_yticks([-i for i in range(len(TERMS))]); axs[0].set_yticklabels([t[1] for t in TERMS]); axs[0].set_ylim(-len(TERMS) + 0.4, 0.6)
fig.tight_layout(w_pad=1.5); save(fig, 'Fig3')

# ---------------------------------------------------------------- Figure 4: longitudinal estimates
ROWS = [('main', 'Adjusted (Model 2 covariates, time-varying dental visit)', 'All trimesters, pooled', 0),
        ('within_between', 'Between-woman mean (per glass/day)', 'Between women (usual intake)', 1.5),
        ('within_between', 'Within-woman change (per glass/day)', 'Within woman (change over time)', 2.5),
        ('by_trimester', 'Trimester 1', 'Trimester 1', 4.25), ('by_trimester', 'Trimester 2', 'Trimester 2', 5.25), ('by_trimester', 'Trimester 3', 'Trimester 3', 6.25),
        ('lagged', None, 'Previous-trimester water', 8.0)]
fig, axs = plt.subplots(1, 2, figsize=(12, 4.2), sharey=True)
for ax, (oc, title, meas, col) in zip(axs, [('bleed', 'A  Gum bleeding', 'OR', BLUE), ('filled', 'B  Number of filled teeth', 'IRR', GREEN)]):
    s = L[L.outcome == oc]; xs = []
    for sec, model, lab, y in ROWS:
        q = s[s.section == sec]
        q = q[q.model == model] if model else q[q.model.str.contains('previous', case=False)]
        r = q.iloc[0]; sig = r.p < 0.05; xs += [r.lo, r.hi]
        ax.plot([r.lo, r.hi], [-y, -y], color=col, lw=2.4, zorder=2)
        ax.plot(r.est, -y, 'o', ms=8, mfc=col if sig else 'white', mec=col, mew=2, zorder=3)
        ax.text(r.hi, -y, f'   {r.est:.3f}', va='center', fontsize=8.3, color=INK)
    ax.axvline(1, color=INK, lw=1.1, zorder=1.5); ax.grid(axis='x', **GRID); ax.set_title(title)
    ax.set_xlim(min(xs) - 0.005, max(xs) + 0.02)
    ax.set_xlabel(f'{meas} per glass/day of plain water (95% CI)')
axs[0].set_yticks([-r[3] for r in ROWS]); axs[0].set_yticklabels([r[2] for r in ROWS]); axs[0].set_ylim(-8.7, 0.7)
fig.tight_layout(w_pad=2); save(fig, 'Fig4')
print('figures done')
