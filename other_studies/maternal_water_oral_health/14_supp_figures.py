"""Objective 1 - Step 4: figures (first-trimester / enrolment-visit analysis)."""
import pandas as pd, numpy as np, json, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

BLUE, ORANGE, AQUA, YELLOW, MAG = '#2a78d6', '#eb6834', '#1baf7a', '#eda100', '#e87ba4'
SEQ = ['#cfe0f6', '#9ec1ee', '#6a9fe3', '#3d7fd4', '#1a5aa8']
INK, INK2, GRID = '#0b0b0b', '#52514e', '#e4e3df'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9, 'axes.edgecolor': INK2, 'axes.labelcolor': INK,
                     'xtick.color': INK2, 'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': 0.6, 'axes.axisbelow': True,
                     'figure.dpi': 110, 'savefig.dpi': 300, 'axes.titleweight': 'bold', 'axes.titlesize': 10, 'legend.frameon': False})
df = pd.read_csv('out/analytic_obj1.csv')
R = pd.read_csv('out/results_all.csv'); META = json.load(open('out/results_meta.json'))
FLOW = pd.read_csv('out/flow.csv', index_col=0).iloc[:, 0]
MCA = pd.read_csv('out/ses_mca_categories.csv'); MINFO = json.load(open('out/ses_mca_info.json'))
INT = pd.read_csv('out/interactions.csv'); CUR = pd.read_csv('out/spline_curves.csv')
qlab = json.load(open('out/qlab.json'))['qlab']
A = df[df.water.notna() & df.DMFT.notna()]
OCL = {'DMFT': 'DMFT', 'D': 'Decayed (D)', 'M': 'Missing (M)', 'F': 'Filled (F)', 'bleed': 'Gum bleeding'}

def save(fig, name):
    fig.savefig(f'fig/{name}.png', bbox_inches='tight', facecolor='white'); plt.close(fig)
def fp(p): return '<0.001' if p < 0.001 else f'={p:.3f}'
def logticks(ax, cand):
    lo, hi = ax.get_xlim(); t = [v for v in cand if lo <= v <= hi]
    ax.set_xticks(t); ax.set_xticklabels([f'{v:.2f}' for v in t]); ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
def get(section, oc, model=None, term='water'):
    s = R[(R.section == section) & (R.outcome == oc) & (R.term == term)]
    if model is not None: s = s[s.model == model]
    return s.iloc[0]
def forest(ax, rows, xlabel, cand, text=True):
    y = np.arange(len(rows))[::-1]
    for yi, r in zip(y, rows):
        if r is None: continue
        lab, e, lo, hi, p, c = r
        ax.plot([lo, hi], [yi, yi], color=c, lw=1.6); ax.plot(e, yi, 'o', ms=6, color=c, mec='white', mew=1)
        if text: ax.text(1.02, yi, f'{e:.3f} ({lo:.3f}–{hi:.3f})  p{fp(p)}', transform=ax.get_yaxis_transform(), va='center', fontsize=7.3, color=INK)
    ax.set_yticks(y, [r[0] if r else '' for r in rows], fontsize=8); ax.axvline(1, color=INK2, lw=0.8)
    ax.set_xscale('log'); ax.set_xlabel(xlabel); ax.grid(axis='y', visible=False); logticks(ax, cand)

# ---------------------------------------------------------------- Figure 2: DAG
fig, ax = plt.subplots(figsize=(8.4, 4.8)); ax.axis('off'); ax.set_xlim(0, 10); ax.set_ylim(0, 6)
N_ = {'W': (1.4, 2.2, 'Water intake\n(glasses/day)', '#dbe9fb', BLUE), 'Y': (8.6, 2.2, 'DMFT /\ngum bleeding', '#fde3d7', ORANGE),
      'S': (1.4, 4.9, 'SES (quintile),\nage', '#f3f3f1', INK2), 'B': (3.9, 4.9, 'BMI, gravidity,\ndiabetes', '#f3f3f1', INK2),
      'H': (6.2, 4.9, 'Oral hygiene, dental\nvisit in pregnancy', '#f3f3f1', INK2), 'T': (8.6, 4.9, 'Tobacco /\nsecond-hand smoke', '#f3f3f1', INK2),
      'O': (5.0, 0.7, 'Other beverages and sugar\n(tea, SSB, milk, doogh; Model 3)', '#fbf1d6', YELLOW)}
for k, (x, y, t, fc, ec) in N_.items():
    w_ = 2.9 if k == 'O' else 2.1
    ax.add_patch(FancyBboxPatch((x - w_ / 2, y - 0.45), w_, 0.9, boxstyle='round,pad=0.02,rounding_size=0.1', fc=fc, ec=ec, lw=1.2))
    ax.text(x, y, t, ha='center', va='center', fontsize=8)
def a(p, q, c=INK2, ls='-'):
    (x1, y1), (x2, y2) = N_[p][:2], N_[q][:2]
    ax.annotate('', (x2, y2), (x1, y1), arrowprops=dict(arrowstyle='-|>', color=c, lw=0.9, ls=ls, shrinkA=22, shrinkB=22))
for k in 'SBHT':
    a(k, 'W'); a(k, 'Y')
a('W', 'Y', BLUE); a('O', 'W', YELLOW, '--'); a('O', 'Y', YELLOW, '--'); a('S', 'O', INK2, ':')
ax.text(5, 2.45, 'association of interest', ha='center', fontsize=8, color=BLUE)
save(fig, 'S1_DAG')

# ---------------------------------------------------------------- Figure 8: dose-response
fig, axs = plt.subplots(1, 2, figsize=(10.5, 4.2))
for ax, oc, yl in [(axs[0], 'DMFT', 'Relative DMFT (IRR vs median intake)'), (axs[1], 'bleed', 'OR for gum bleeding vs median intake')]:
    s = CUR[CUR.outcome == oc]
    ax.fill_between(s.water, s.lo, s.hi, color='#dbe9fb', lw=0); ax.plot(s.water, s.est, color=BLUE, lw=2.2)
    ax.axhline(1, color=INK2, lw=0.8); ax.axvline(s.ref.iloc[0], color=INK2, lw=0.6, ls=':')
    ax2 = ax.twinx(); ax2.hist(df.water.dropna().clip(upper=s.water.max()), bins=40, color=GRID, alpha=0.9); ax2.set_ylim(0, ax2.get_ylim()[1] * 4); ax2.set_yticks([]); ax2.grid(False)
    ax.set_zorder(ax2.get_zorder() + 1); ax.patch.set_visible(False)
    ax.set_xlabel('Water intake (glasses/day)'); ax.set_ylabel(yl)
    ax.set_title(('A. DMFT' if oc == 'DMFT' else 'B. Gum bleeding') + f'  (non-linearity p{fp(META["NL"][oc])})', loc='left')
    ax.set_ylim((0.75, 1.25) if oc == 'DMFT' else (0.4, 1.8))
fig.tight_layout(); save(fig, 'S2_dose_response')

# ---------------------------------------------------------------- Figure 11: sensitivity analyses (MI vs CCA etc.)
S = R[R.section == 'F_sensitivity']
fig, axs = plt.subplots(1, 2, figsize=(12, 5.2), sharey=False)
for ax, oc, xl, cand in [(axs[0], 'DMFT', 'IRR for DMFT per glass/day', [0.96, 0.97, 0.98, 0.99, 1.00]), (axs[1], 'bleed', 'OR for gum bleeding per glass/day', [0.85, 0.90, 0.95, 1.00, 1.05])]:
    s = S[S.outcome == oc]
    rows = [(r.model, r.est, r.lo, r.hi, r.p, INK if r.model.startswith('Main') else (ORANGE if 'Complete' in r.model else BLUE)) for _, r in s.iterrows()]
    y = np.arange(len(rows))[::-1]
    for yi, (lab, e, lo, hi, p, c) in zip(y, rows):
        ax.plot([lo, hi], [yi, yi], color=c, lw=1.6); ax.plot(e, yi, 'o', ms=6, color=c, mec='white', mew=1)
        ax.text(1.02, yi, f'{e:.3f}  p{fp(p)}', transform=ax.get_yaxis_transform(), va='center', fontsize=7)
    ax.set_yticks(y, [r[0] for r in rows], fontsize=7.6); ax.axvline(1, color=INK2, lw=0.8); ax.set_xscale('log'); ax.grid(axis='y', visible=False)
    logticks(ax, cand); ax.set_xlabel(xl); ax.set_title('A. DMFT' if oc == 'DMFT' else 'B. Gum bleeding', loc='left')
fig.tight_layout(); save(fig, 'S3_sensitivity')

# ---------------------------------------------------------------- Figure 14: reviewer checks (negative control, purifier, hurdle)
UPD = pd.read_csv('out/results_upgrades.csv')
fig, axs = plt.subplots(2, 1, figsize=(9.0, 8.4), gridspec_kw={'height_ratios': [1.2, 0.8]})
ax = axs[0]; rows = []
for oc in ['DMFT', 'F', 'bleed']:
    s_ = UPD[(UPD.section == 'J_modifier') & (UPD.outcome == oc) & UPD.model.str.startswith('purifier3=')]
    for _, r in s_.iterrows():
        lab = {0: 'no purifier', 1: 'refrigerator filter', 2: 'purification device'}[int(r.model[-1])]
        rows.append((f'{OCL[oc]} – {lab}', r.est, r.lo, r.hi, r.p, [INK2, YELLOW, AQUA][int(r.model[-1])]))
    rows.append((f'   P-interaction {s_.p_int.iloc[0]:.2f}', np.nan, np.nan, np.nan, 1, 'white')); rows.append(None)
rows = rows[:-1]; y = np.arange(len(rows))[::-1]
for yi, r in zip(y, rows):
    if r is None or np.isnan(r[1]): continue
    ax.plot([r[2], r[3]], [yi, yi], color=r[5], lw=1.6); ax.plot(r[1], yi, 'o', ms=6, color=r[5], mec='white', mew=1)
ax.set_yticks(y, [r[0] if r else '' for r in rows], fontsize=8.5); ax.axvline(1, color=INK2, lw=0.8); ax.set_xscale('log'); ax.grid(axis='y', visible=False)
for t in ax.get_yticklabels():
    if 'P-interaction' in t.get_text(): t.set_fontstyle('italic')
logticks(ax, [0.7, 0.8, 0.9, 1.0, 1.1]); ax.set_xlabel('IRR or OR per glass/day (log scale)'); ax.set_title('A. Water effect by home water purifier', loc='left')
ax = axs[1]; rows = []
for oc in ['D', 'M', 'F']:
    s_ = UPD[(UPD.section == 'J_hurdle') & (UPD.outcome == oc)]
    rows += [(f'{oc}: any (OR)', s_.iloc[0].est, s_.iloc[0].lo, s_.iloc[0].hi, s_.iloc[0].p, BLUE), (f'{oc}: count if ≥ 1 (IRR)', s_.iloc[1].est, s_.iloc[1].lo, s_.iloc[1].hi, s_.iloc[1].p, ORANGE), None]
forest(ax, rows[:-1], 'OR or IRR per glass/day (log scale)', [0.92, 0.96, 1.0, 1.04, 1.08], text=True)
ax.set_title('B. Two-part (hurdle) models', loc='left')
fig.tight_layout(); save(fig, 'S4_checks')

# ---------------------------------------------------------------- Figure S5: predicted D, M, F and bleeding by SES quintile
MR = pd.read_csv('out/margins.csv'); QL = ['Very low', 'Low', 'Intermediate', 'High', 'Very high']; x = np.arange(5)
fig, axs = plt.subplots(1, 2, figsize=(12, 4.0), gridspec_kw={'width_ratios': [1.15, 1]})
ax = axs[0]
for oc, c, off, labc in [('D', ORANGE, -0.24, 'Decayed'), ('M', YELLOW, 0, 'Missing'), ('F', AQUA, 0.24, 'Filled')]:
    s_ = MR[(MR.outcome == oc) & (MR.by == 'ses')].set_index('scenario').loc[QL]
    ax.bar(x + off, s_.pred, width=0.22, color=c, label=labc, edgecolor='white', linewidth=1)
    ax.errorbar(x + off, s_.pred, yerr=[s_.pred - s_.pred_lo, s_.pred_hi - s_.pred], fmt='none', ecolor=INK2, lw=0.9)
ax.set_xticks(x, QL); ax.set_ylabel('Predicted number of teeth'); ax.set_xlabel('Socioeconomic status quintile'); ax.legend(ncol=3, loc='upper left')
ax.set_ylim(0, 8); ax.grid(axis='x', visible=False); ax.set_title('A  Decayed, missing and filled teeth', loc='left')
ax = axs[1]; s_ = MR[(MR.outcome == 'bleed') & (MR.by == 'ses')].set_index('scenario').loc[QL]
ax.errorbar(x, s_.pred, yerr=[s_.pred - s_.pred_lo, s_.pred_hi - s_.pred], fmt='o', color=BLUE, ms=7, lw=1.8, mec='white')
for i in range(5): ax.text(i + 0.12, s_.pred.iloc[i], f'{s_.pred.iloc[i]:.0f}%', fontsize=8, va='center')
ax.set_xticks(x, QL); ax.set_ylabel('Predicted % with gum bleeding'); ax.set_xlabel('Socioeconomic status quintile'); ax.set_ylim(25, 47.5); ax.set_yticks([25, 30, 35, 40, 45])
ax.set_title('B  Gum bleeding', loc='left')
fig.tight_layout(); save(fig, 'S5_ses')
print('supplement figures done')
