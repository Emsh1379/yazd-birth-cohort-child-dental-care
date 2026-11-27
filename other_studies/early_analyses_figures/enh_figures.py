import pandas as pd, numpy as np, matplotlib, json
matplotlib.use('Agg')
import matplotlib.pyplot as plt
BLUE, ORANGE, AQUA, YELLOW, MAG = '#2a78d6', '#eb6834', '#1baf7a', '#eda100', '#e87ba4'
INK, INK2, GRID = '#0b0b0b', '#52514e', '#e4e3df'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9, 'axes.edgecolor': INK2, 'axes.labelcolor': INK,
                     'xtick.color': INK2, 'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': 0.6, 'axes.axisbelow': True,
                     'figure.dpi': 110, 'savefig.dpi': 300, 'axes.titleweight': 'bold', 'axes.titlesize': 10, 'legend.frameon': False})
def save(fig, name): fig.savefig(f'fig/{name}.png', bbox_inches='tight', facecolor='white'); plt.close(fig)
def fp(p): return '<0.001' if p < 0.001 else f'{p:.3f}'
def ticks(ax, cand):
    lo, hi = ax.get_xlim(); t = [v for v in cand if lo <= v <= hi]
    ax.set_xticks(t); ax.set_xticklabels([f'{v:.2f}' for v in t]); ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
A = pd.read_csv('enh_quartile_models.csv'); PW = pd.read_csv('enh_piecewise.csv'); CU = pd.read_csv('enh_curves.csv')
SG = pd.read_csv('enh_subgroups.csv'); EM = pd.read_csv('enh_bev_freq_models.csv'); ED = pd.read_csv('enh_bev_freq_desc.csv')
META = json.load(open('enh_meta.json')); ql = META['qlab']
MC = {'Model I (crude)': INK2, 'Model II (age, education, SES, centre)': BLUE, 'Model III (full Model 2 covariates)': ORANGE, 'Model IV (Model III + tea, SSB, total sugar)': AQUA}
MS = {'Model I (crude)': 'Model I: crude', 'Model II (age, education, SES, centre)': 'Model II: age, education, SES, centre', 'Model III (full Model 2 covariates)': 'Model III: fully adjusted', 'Model IV (Model III + tea, SSB, total sugar)': 'Model IV: + tea, SSB, sugar'}

# ---- Fig 10c quartile x model
fig, axs = plt.subplots(1, 2, figsize=(10.5, 4.8), sharey=True)
for ax, oc, xl, cand in [(axs[0], 'DMFT', 'IRR for DMFT vs Q1 (log scale)', [0.80, 0.85, 0.90, 0.95, 1.00, 1.05]), (axs[1], 'bleed', 'OR for gum bleeding vs Q1 (log scale)', [0.70, 0.80, 0.90, 1.00, 1.20, 1.40])]:
    sub = A[A.outcome == oc]; ys = []
    for qi, q in enumerate(['Q2', 'Q3', 'Q4']):
        for mi, (m, c) in enumerate(MC.items()):
            r = sub[sub.model == m].iloc[0]; y = -(qi * 5 + mi)
            ax.plot([r[f'{q}_lo'], r[f'{q}_hi']], [y, y], color=c, lw=1.6); ax.plot(r[q], y, 'o', color=c, ms=5.5, mec='white', mew=1, label=MS[m] if qi == 0 else None)
        ys.append(-(qi * 5 + 1.5))
    ax.axvline(1, color=INK2, lw=0.8); ax.set_xscale('log'); ticks(ax, cand); ax.set_xlabel(xl); ax.grid(axis='y', visible=False)
    ptr = ', '.join([f"{MS[m].split(':')[0]} {fp(sub[sub.model == m].p_trend.iloc[0])}" for m in MC])
    ax.set_title(('A. DMFT' if oc == 'DMFT' else 'B. Gum bleeding') + ' by water quartile', loc='left')
    ax.text(0.0, -0.2, 'P for trend: ' + ptr, transform=ax.transAxes, fontsize=7, color=INK2)
axs[0].set_yticks(ys, [f'{ql[1]}', f'{ql[2]}', f'{ql[3]}']); axs[0].set_ylabel('Water quartile (glasses/day)')
h, l = axs[0].get_legend_handles_labels(); fig.legend(h, l, loc='lower center', ncol=4, fontsize=7.5, bbox_to_anchor=(0.5, -0.04))
fig.suptitle('Figure 10c. Water quartiles and oral health across four adjustment models (Li et al. design)', x=0.01, ha='left', fontweight='bold', fontsize=10)
fig.tight_layout(rect=(0, 0.04, 1, 0.95)); save(fig, 'Fig22_quartile_models')

# ---- Fig 10d smooth curves by age + threshold
fig, axs = plt.subplots(1, 2, figsize=(10.5, 4.3))
GC = {'All women': INK, 'Age <30 y': BLUE, 'Age ≥30 y': ORANGE}
for ax, oc, yl in [(axs[0], 'DMFT', 'Relative DMFT (IRR vs median intake)'), (axs[1], 'bleed', 'Odds ratio for gum bleeding vs median')]:
    for g, c in GC.items():
        s = CU[(CU.outcome == oc) & (CU.group == g)]
        if g == 'All women': ax.fill_between(s.water, s.lo.clip(upper=2.5), s.hi.clip(upper=2.5), color=GRID, alpha=0.9, lw=0)
        ax.plot(s.water, s.est, color=c, lw=2 if g == 'All women' else 1.6, ls='-' if g == 'All women' else '--', label=g)
    ax.axhline(1, color=INK2, lw=0.8)
    ax.set_ylim((0.7, 1.35) if oc == 'DMFT' else (0.3, 1.9))
    r = PW[(PW.outcome == oc) & (PW.subgroup == 'All women')].iloc[0]
    ax.axvline(r.K, color=YELLOW, lw=1.2, ls=':')
    ax.text(0.98, 0.97, f"Two-piece model (all women): turning point {r.K:.2f} glasses/day\nbelow: {r.below:.3f} ({r.below_lo:.3f}–{r.below_hi:.3f}) per glass\nabove: {r.above:.3f} ({r.above_lo:.3f}–{r.above_hi:.3f}) per glass\nLRT vs linear p = {fp(r.p_lrt)}",
            transform=ax.transAxes, ha='right', va='top', fontsize=7, color=INK, bbox=dict(fc='white', ec=GRID, lw=0.6))
    ax.set_xlabel('Daily water intake (glasses/day)'); ax.set_ylabel(yl)
axs[0].set_title('A. DMFT', loc='left'); axs[1].set_title('B. Gum bleeding', loc='left'); axs[0].legend(loc='lower left', fontsize=7.5)

fig.suptitle('Figure 10d. Smoothed dose–response curves stratified by age, with threshold (two-piecewise) analysis', x=0.01, ha='left', fontweight='bold', fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.95)); save(fig, 'Fig23_smooth_threshold')

# ---- Fig 10e subgroup forest (Q4 vs Q1)
fig, axs = plt.subplots(1, 2, figsize=(11, 7.6), sharey=True)
for ax, oc, xl, cand in [(axs[0], 'DMFT', 'IRR for DMFT, Q4 vs Q1', [0.70, 0.80, 0.90, 1.00, 1.10, 1.20, 1.40]), (axs[1], 'bleed', 'OR for gum bleeding, Q4 vs Q1', [0.25, 0.50, 1.00, 2.00])]:
    s = SG[SG.outcome == oc]; y = 0; yt, yl = [], []
    for var in s.variable.unique():
        ss = s[s.variable == var]
        yt.append(y); yl.append(f'{var}  (P-int {fp(ss.p_int.iloc[0])})'); y -= 1
        for _, r in ss.iterrows():
            ax.plot([r.q4_lo, r.q4_hi], [y, y], color=BLUE, lw=1.5); ax.plot(r.q4, y, 'o', color=BLUE, ms=5, mec='white', mew=1)
            yt.append(y); yl.append(f'    {r.level} (n={int(r.n)})'); y -= 1
        y -= 0.4
    ax.axvline(1, color=INK2, lw=0.8); ax.set_xscale('log'); ticks(ax, cand); ax.set_xlabel(xl); ax.grid(axis='y', visible=False)
    ax.set_title('A. DMFT' if oc == 'DMFT' else 'B. Gum bleeding', loc='left')
axs[0].set_yticks(yt, yl, fontsize=7.5)
for t in axs[0].get_yticklabels():
    if not t.get_text().startswith('    '): t.set_fontweight('bold')
fig.suptitle('Figure 10e. Highest vs lowest water quartile within subgroups (P-int: water × subgroup interaction)', x=0.01, ha='left', fontweight='bold', fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.96)); save(fig, 'Fig24_subgroups_quartile')

# ---- Fig 10f AZAR-style beverage frequency
BEV = ['Milk', 'Doogh', 'Tea', 'Natural fruit juice', 'Sugar-sweetened beverages (soft/malt drinks, flavoured milk)']
BL = {b: b if not b.startswith('Sugar') else 'Sugar-sweetened beverages' for b in BEV}
CATS = ['Never', 'Occasionally (<1/week)', 'Weekly (≥1/week, <daily)', 'Daily']; CC = [INK2, BLUE, AQUA, ORANGE]
fig, axs = plt.subplots(1, 2, figsize=(11, 5.2), gridspec_kw={'width_ratios': [1, 1.1]})
ax = axs[0]
for bi, b in enumerate(BEV):
    s = ED[ED.beverage == b]
    for ci, c in enumerate(CATS):
        r = s[s.category == c].iloc[0]
        if r.dmft == '–': continue
        m = float(r.dmft.split(' ± ')[0]); sd = float(r.dmft.split(' ± ')[1]); se = sd / np.sqrt(r.n)
        y = -(bi * 5 + ci); ax.plot([m - 1.96 * se, m + 1.96 * se], [y, y], color=CC[ci], lw=1.5); ax.plot(m, y, 'o', color=CC[ci], ms=5, mec='white', mew=1, label=c if bi == 0 else None)
        ax.text(13.6, y, f'n={int(r.n)}', fontsize=6.5, va='center', color=INK2)
    ax.text(8.05, -(bi * 5) + 0.9, f"{BL[b]}  (ANOVA p {fp(s.p_anova.iloc[0])})", fontsize=7.5, fontweight='bold', color=INK)
ax.set_xlim(8, 14.3); ax.set_yticks([]); ax.set_xlabel('Mean DMFT (95% CI)'); ax.grid(axis='y', visible=False)
h, l = ax.get_legend_handles_labels(); fig.legend(h, l, loc='lower center', ncol=4, fontsize=7.5, bbox_to_anchor=(0.45, -0.03)); ax.set_title('A. Mean DMFT by consumption frequency', loc='left')
ax = axs[1]; M3 = EM[(EM.outcome == 'DMFT') & (EM.model == 'Model 3 (full + water)')]
for bi, b in enumerate(BEV):
    s = M3[M3.beverage == b]
    for ci, c in enumerate(CATS[:3]):
        r = s[s.category == c]
        if not len(r): continue
        r = r.iloc[0]; y = -(bi * 4 + ci)
        ax.plot([r.lo, r.hi], [y, y], color=CC[ci], lw=1.5); ax.plot(r.irr, y, 'o', color=CC[ci], ms=5, mec='white', mew=1)
        ax.text(1.02, y, f'{r.irr:.2f} ({r.lo:.2f}–{r.hi:.2f})  p={fp(r.p)}', transform=ax.get_yaxis_transform(), fontsize=6.8, va='center')
    ax.text(0.01, -(bi * 4) + 0.75, BL[b], transform=ax.get_yaxis_transform(), fontsize=7.5, fontweight='bold')
ax.axvline(1, color=INK2, lw=0.8); ax.set_xscale('log'); ax.set_xlim(0.7, 1.4); ticks(ax, [0.70, 0.80, 0.90, 1.00, 1.10, 1.25, 1.40])
ax.set_yticks([]); ax.grid(axis='y', visible=False); ax.set_xlabel('IRR for DMFT vs daily consumption (fully adjusted + water)')
ax.set_title('B. Adjusted IRR vs daily consumers (reference = daily)', loc='left')
fig.suptitle('Figure 10f. Beverage consumption frequency and DMFT (Hadilou et al. / AZAR cohort design)', x=0.01, ha='left', fontweight='bold', fontsize=10)
fig.tight_layout(rect=(0, 0.03, 0.93, 0.95)); save(fig, 'Fig25_beverage_frequency')
print('ok')
