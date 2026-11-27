"""Figures for the treatment-count analysis. Usage: python 03_figures.py <project folder>"""
import sys, os
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
PROJ = sys.argv[1]; R_ = os.path.join(PROJ, 'results'); F_ = os.path.join(PROJ, 'figures')
INK, INK2, GRID, SURF = '#0b0b0b', '#52514e', '#e4e3df', '#ffffff'
BLUE = {300: '#6da7ec', 450: '#2a78d6', 600: '#184f95'}
ZERO = '#dddcd7'
SER = ['#2a78d6', '#eb6834', '#1baf7a']
plt.rcParams.update({'font.family': 'Arial', 'font.size': 9, 'axes.edgecolor': INK2, 'axes.labelcolor': INK, 'xtick.color': INK2,
                     'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False, 'figure.dpi': 300})

# ---------------------------------------------------------------- Fig 1: distribution of the count by education and SES
G = pd.read_csv(os.path.join(R_, 'count_by_group.csv'))
G = G[G.variable.isin(['educ3', 'ses_q5'])].reset_index(drop=True)
fig, ax = plt.subplots(figsize=(7.2, 3.6))
y = np.arange(len(G))[::-1].astype(float)
y[G.variable.values == 'educ3'] += 0.6          # gap between the two blocks
cols = [ZERO, BLUE[300], BLUE[450], BLUE[600]]
labs = ['No treatment', '1 type', '2 types', '3 types']
left = np.zeros(len(G))
for i in range(4):
    v = G[f'count_{i}_%'].values
    ax.barh(y, v, left=left, color=cols[i], height=0.7, edgecolor=SURF, linewidth=1.5, label=labs[i])
    left += v
for yy, (_, r) in zip(y, G.iterrows()):
    ax.text(101.5, yy, f'{100 - r["count_0_%"]:.0f}% treated · mean {r.mean_count:.2f} · n {r.n}', va='center', fontsize=8, color=INK2)
ax.set_yticks(y); ax.set_yticklabels(G.group, color=INK)
ax.set_xlim(0, 100); ax.set_xlabel('Children (%)')
ax.xaxis.grid(True, color=GRID, linewidth=0.6); ax.set_axisbelow(True)
ax.legend(ncol=4, loc='lower left', bbox_to_anchor=(0, 1.02), frameon=False, fontsize=8)
ax.set_title('Number of dental treatment types by age 5, by maternal education and SES', loc='left', fontsize=10, color=INK, pad=24)
fig.subplots_adjust(left=0.2, right=0.68, top=0.82, bottom=0.14)
fig.savefig(os.path.join(F_, 'Fig1_count_distribution.png')); fig.savefig(os.path.join(F_, 'Fig1_count_distribution.tif'))
plt.close(fig)

# ---------------------------------------------------------------- Fig 2: forest plot, main model
ALL = pd.read_csv(os.path.join(R_, 'all_models.csv'))
M = ALL[ALL.model.str.startswith('Main')].reset_index(drop=True)
fig, ax = plt.subplots(figsize=(7.2, 8.4))
yy, ylabels, ypos, dom_prev, k = [], [], [], None, 0
for _, r in M.iterrows():
    if r.domain != dom_prev:
        k += 0.6; ax.text(0.0, -k + 0.35, r.domain, transform=ax.get_yaxis_transform(), ha='right', fontsize=8.5, fontweight='bold', color=INK)
        dom_prev = r.domain
    ypos.append(-k); k += 1
ypos = np.array(ypos)
sig = (M.q < 0.10).values
ax.hlines(ypos, M.lo, M.hi, color=BLUE[450], linewidth=1.5)
ax.scatter(M.est[sig], ypos[sig], s=36, color=BLUE[450], zorder=3, edgecolor=SURF, linewidth=1)
ax.scatter(M.est[~sig], ypos[~sig], s=36, facecolor=SURF, edgecolor=BLUE[450], linewidth=1.5, zorder=3)
ax.axvline(1, color=INK2, linewidth=0.8)
ax.set_xscale('log'); ticks = [0.25, 0.5, 1, 2, 4]
ax.set_xticks(ticks); ax.set_xticklabels([str(t) for t in ticks]); ax.set_xlim(0.2, 5)
ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
ax.set_yticks(ypos); ax.set_yticklabels(M.exposure, fontsize=7.8, color=INK)
for yv, (_, r) in zip(ypos, M.iterrows()):
    qtxt = '' if pd.isna(r.q) else f'  q={r.q:.3f}'
    ax.text(5.3, yv, f'{r.est:.2f} ({r.lo:.2f}–{r.hi:.2f}){qtxt}', va='center', fontsize=7.4, color=INK2)
ax.xaxis.grid(True, color=GRID, linewidth=0.6); ax.set_axisbelow(True)
ax.set_xlabel('Adjusted mean ratio of treatment count (log scale)')
ax.set_title('Exposures and number of dental treatment types by age 5\nFilled marker: FDR q < 0.10', loc='left', fontsize=10, color=INK)
fig.subplots_adjust(left=0.47, right=0.72, top=0.94, bottom=0.06)
fig.savefig(os.path.join(F_, 'Fig2_forest_mean_ratio.png')); fig.savefig(os.path.join(F_, 'Fig2_forest_mean_ratio.tif'))
plt.close(fig)

# ---------------------------------------------------------------- Fig 3: hurdle decomposition for selected exposures
keys = ['Education: university vs below diploma', 'SES, per quintile higher', 'Maternal decayed teeth, per 2',
        'Maternal filled teeth, per 2', 'Maternal restorative care index F/(D+F), per 25 points', 'Tooth-brushing at 3 years',
        'Sweet snacks/drinks at 12 months, per time/day', 'Breastfeeding >=24 months']
mods = [('Main', 'Treatment count, all children (MR)'), ('Hurdle part 1', 'Reached a dentist (RR)'),
        ('Hurdle part 2', 'Treatment count once seen (MR)')]
fig, ax = plt.subplots(figsize=(7.2, 4.6))
base = np.arange(len(keys))[::-1] * 1.0
for j, (pfx, lab) in enumerate(mods):
    S = ALL[ALL.model.str.startswith(pfx)].set_index('exposure').reindex(keys)
    yv = base + (1 - j) * 0.25
    ax.hlines(yv, S.lo, S.hi, color=SER[j], linewidth=1.5)
    ax.scatter(S.est, yv, s=30, color=SER[j], edgecolor=SURF, linewidth=1, zorder=3, label=lab)
ax.axvline(1, color=INK2, linewidth=0.8)
ax.set_xscale('log'); ax.set_xticks([0.5, 1, 2, 4]); ax.set_xticklabels(['0.5', '1', '2', '4']); ax.set_xlim(0.4, 4.5)
ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
ax.set_yticks(base); ax.set_yticklabels([k.replace(' F/(D+F)', '').replace('>=', '≥') for k in keys], fontsize=8, color=INK)
ax.xaxis.grid(True, color=GRID, linewidth=0.6); ax.set_axisbelow(True)
ax.legend(loc='lower left', bbox_to_anchor=(-0.55, 1.0), ncol=3, frameon=False, fontsize=7.8)
ax.set_xlabel('Adjusted ratio (log scale)')
fig.suptitle('Where the association arises: reaching a dentist vs. treatment once seen', x=0.02, ha='left', fontsize=10, color=INK)
fig.subplots_adjust(left=0.38, right=0.97, top=0.86, bottom=0.12)
fig.savefig(os.path.join(F_, 'Fig3_hurdle_decomposition.png')); fig.savefig(os.path.join(F_, 'Fig3_hurdle_decomposition.tif'))
fig._suptitle.set_text(''); fig.subplots_adjust(top=0.9)            # supplement version: title goes in the caption
fig.savefig(os.path.join(F_, 'FigS1_decomposition_supplement.png')); fig.savefig(os.path.join(F_, 'FigS1_decomposition_supplement.tif'))
plt.close(fig)
print('figures written')
