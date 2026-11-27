import pandas as pd, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
BLUE, ORANGE, AQUA, YELLOW, MAG = '#2a78d6', '#eb6834', '#1baf7a', '#eda100', '#e87ba4'
INK, INK2, GRID = '#0b0b0b', '#52514e', '#e4e3df'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9, 'axes.edgecolor': INK2, 'axes.labelcolor': INK,
                     'xtick.color': INK2, 'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': 0.6, 'axes.axisbelow': True,
                     'figure.dpi': 110, 'savefig.dpi': 300, 'axes.titleweight': 'bold', 'axes.titlesize': 10, 'legend.frameon': False})
R = pd.read_csv('ffq_results.csv'); C = pd.read_csv('ffq_cor.csv', index_col=0); BQ = pd.read_csv('ffq_by_waterq.csv')
def save(fig, name): fig.savefig(f'fig/{name}.png', bbox_inches='tight', facecolor='white'); plt.close(fig)
def fp(p): return '<0.001' if p < 0.001 else f'={p:.3f}'
def get(oc, model, term='water'):
    r = R[(R.outcome == oc) & (R.model == model) & (R.term == term)].iloc[0]; return r
def ticks(ax, cand):
    lo, hi = ax.get_xlim(); t = [v for v in cand if lo <= v <= hi]
    ax.set_xticks(t); ax.set_xticklabels([f'{v:.2f}' for v in t]); ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
MODS = [('M2: main model (no diet)', 'Main model (Model 2)', INK2),
        ('M2 + tea', '+ tea', BLUE), ('M2 + sugar-sweetened beverages', '+ sugar-sweetened beverages', BLUE),
        ('M2 + added sugar (cubes, sugar, nabat)', '+ added sugar', BLUE), ('M2 + total sugar', '+ total sugar', BLUE),
        ('M3: M2 + tea + SSB + total sugar', 'Model 3: + tea + SSB + total sugar', ORANGE),
        ('M3b: soft drinks and juice separately', 'Model 3b: soft drinks & juice separate', ORANGE),
        ('M2 restricted to women with FFQ data', 'Model 2, women with FFQ data', AQUA),
        ('M3 restricted to women with FFQ data', 'Model 3, women with FFQ data', AQUA)]

# ---- Fig 20: water estimate across diet-adjusted models (DMFT, bleeding)
fig, axs = plt.subplots(2, 1, figsize=(9, 7.4))
for ax, oc, xl, cand in [(axs[0], 'DMFT', 'IRR for DMFT per 1 glass/day of water (log scale)', [0.96, 0.97, 0.98, 0.99, 1.00]),
                         (axs[1], 'bleed', 'OR for gum bleeding per 1 glass/day of water (log scale)', [0.90, 0.92, 0.94, 0.96, 0.98, 1.00, 1.02])]:
    y = np.arange(len(MODS))[::-1]
    for yi, (m, lab, c) in zip(y, MODS):
        r = get(oc, m); ax.plot([r.lo, r.hi], [yi, yi], color=c, lw=1.6); ax.plot(r.est, yi, 'o', ms=6, color=c, mec='white', mew=1)
        ax.text(1.02, yi, f'{r.est:.3f} ({r.lo:.3f}–{r.hi:.3f})   p{fp(r.p)}   n={int(r.n)}', transform=ax.get_yaxis_transform(), va='center', fontsize=7.5, color=INK)
    ax.set_yticks(y, [m[1] for m in MODS], fontsize=8); ax.axvline(1, color=INK2, lw=0.8)
    ax.set_xscale('log'); ax.set_xlabel(xl); ax.grid(axis='y', visible=False); ticks(ax, cand)
axs[0].set_title('A. DMFT (negative binomial)', loc='left'); axs[1].set_title('B. Gum bleeding when brushing (logistic)', loc='left')
fig.suptitle('Figure 10a. Water–oral health association before and after adjustment for tea, sugary drinks and sugar', x=0.01, ha='left', fontweight='bold', fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.97)); save(fig, 'Fig20_water_diet_adjusted')

# ---- Fig 21: components + diet exposures + correlations
fig = plt.figure(figsize=(10, 8.2)); gs = fig.add_gridspec(2, 2, height_ratios=[1, 1.05], hspace=0.4, wspace=0.55)
ax = fig.add_subplot(gs[0, 0]); ocs = ['DMFT', 'D', 'M', 'F']; labs = ['DMFT', 'Decayed (D)', 'Missing (M)', 'Filled (F)']
y = np.arange(len(ocs))[::-1]
for k, (m, lab, c, off) in enumerate([('M2: main model (no diet)', 'Model 2', INK2, 0.15), ('M3: M2 + tea + SSB + total sugar', 'Model 3 (+ diet)', ORANGE, -0.15)]):
    for yi, oc in zip(y, ocs):
        r = get(oc, m); ax.plot([r.lo, r.hi], [yi + off] * 2, color=c, lw=1.6); ax.plot(r.est, yi + off, 'o', ms=5.5, color=c, mec='white', mew=1, label=lab if yi == y[0] else None)
ax.set_yticks(y, labs); ax.axvline(1, color=INK2, lw=0.8); ax.set_xscale('log'); ticks(ax, [0.94, 0.96, 0.98, 1.00, 1.02, 1.04])
ax.set_xlabel('IRR per 1 glass/day of water'); ax.grid(axis='y', visible=False); ax.legend(loc='lower right', fontsize=7.5)
ax.set_title('A. Water and DMFT components', loc='left')
ax = fig.add_subplot(gs[0, 1])
terms = [('tea_gl', 'Tea (per glass/day)', BLUE), ('ssb_gl', 'SSB (per glass/day)', ORANGE), ('sugar25', 'Total sugar (per 25 g/day)', AQUA)]
for k, (t, lab, c) in enumerate(terms):
    off = 0.22 - 0.22 * k
    for yi, oc in zip(y, ocs):
        r = get(oc, 'M3: M2 + tea + SSB + total sugar', t)
        ax.plot([r.lo, r.hi], [yi + off] * 2, color=c, lw=1.6); ax.plot(r.est, yi + off, 'o', ms=5.5, color=c, mec='white', mew=1, label=lab if yi == y[0] else None)
ax.set_yticks(y, labs); ax.axvline(1, color=INK2, lw=0.8); ax.set_xscale('log'); ticks(ax, [0.70, 0.80, 1.00, 1.20, 1.50])
ax.set_xlabel('IRR (Model 3, mutually adjusted with water)'); ax.grid(axis='y', visible=False)
ax.set_ylim(-0.5, 4.1); ax.legend(loc='upper right', fontsize=7, handletextpad=0.3, borderaxespad=0.2); ax.set_title('B. Tea, sugary drinks and sugar', loc='left')
ax = fig.add_subplot(gs[1, 0])
vs = [('tea_gl', 'Tea'), ('soda_gl', 'Soft drinks'), ('juice_gl', 'Fruit juice'), ('ssb_gl', 'SSB (soft drinks + juice)'), ('added_sugar_g', 'Added sugar'), ('total_sugar_g', 'Total sugar'), ('nonwater_gl', 'All non-water drinks')]
vals = [C.loc['water', v] for v, _ in vs]; yy = np.arange(len(vs))[::-1]
ax.barh(yy, vals, color=[BLUE if v >= 0 else ORANGE for v in vals], height=0.55)
for yi, v in zip(yy, vals): ax.text(v + (0.005 if v >= 0 else -0.005), yi, f'{v:.2f}', va='center', ha='left' if v >= 0 else 'right', fontsize=7.5, color=INK)
ax.set_yticks(yy, [l for _, l in vs]); ax.axvline(0, color=INK2, lw=0.8); ax.set_xlim(-0.2, 0.2); ax.set_xticks([-0.2, -0.1, 0, 0.1, 0.2]); ax.grid(axis='y', visible=False)
ax.set_xlabel('Spearman correlation with water intake'); ax.set_title('C. How water intake relates to other drinks', loc='left')
ax = fig.add_subplot(gs[1, 1]); q = np.arange(4); lab = ['Q1', 'Q2', 'Q3', 'Q4']
ax.plot(q, BQ.added_sugar_g, 'o-', color=ORANGE, lw=2, ms=6, label='Added sugar, g/day')
ax.plot(q, BQ.total_sugar_g, 's-', color=AQUA, lw=2, ms=6, label='Total sugar, g/day')
ax.set_xticks(q, lab); ax.set_xlabel('Quartile of water intake'); ax.set_ylabel('Median intake (g/day)'); ax.set_ylim(0, 45)
ax2 = ax.twinx() if False else None
ax.legend(loc='lower left', fontsize=7.5); ax.set_title('D. Sugar intake by water quartile', loc='left')
for x, a, t in zip(q, BQ.added_sugar_g, BQ.total_sugar_g):
    ax.text(x, a - 3.2, f'{a:.0f}', ha='center', fontsize=7, color=INK2); ax.text(x, t + 1.5, f'{t:.0f}', ha='center', fontsize=7, color=INK2)
fig.suptitle('Figure 10b. DMFT components, dietary exposures and correlations (food-frequency questionnaire)', x=0.01, ha='left', fontweight='bold', fontsize=10)
save(fig, 'Fig21_diet_components')
print('ok')
