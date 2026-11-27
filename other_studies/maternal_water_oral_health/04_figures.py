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

# ---------------------------------------------------------------- Figure 1: flow
fig, ax = plt.subplots(figsize=(7.4, 6.4)); ax.axis('off'); ax.set_xlim(0, 10); ax.set_ylim(0, 10)
def box(x, y, w, h, t, fc='#f3f7fd'):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle='round,pad=0.02,rounding_size=0.12', fc=fc, ec=BLUE, lw=1.2))
    ax.text(x, y, t, ha='center', va='center', fontsize=8.4, color=INK)
def arr(x1, y1, x2, y2): ax.annotate('', (x2, y2), (x1, y1), arrowprops=dict(arrowstyle='-|>', color=INK2, lw=1))
box(5, 9.3, 7.6, 0.85, f"Pregnant women enrolled, Yazd site of the PERSIAN Birth Cohort\n(4 recruitment centers): n = {FLOW['Women enrolled (Yazd site)']:,}")
box(5, 7.75, 7.0, 0.85, f"First-trimester enrolment visit (median {df.ga_enrol.median():.1f} weeks):\noral-health section completed n = {FLOW['Oral-health section completed at enrolment']:,}")
box(8.25, 6.2, 3.3, 0.9, f"Excluded from DMFT analysis:\nimplausible DMFT > 32: n = {FLOW['Excluded: implausible DMFT >32']}\nmissing D/M/F or water", fc='#fdf2ec')
box(2.6, 6.2, 4.4, 0.9, f"Valid DMFT: n = {FLOW['Valid DMFT (D, M, F recorded)']:,}\nValid gum bleeding: n = {FLOW['Valid gum-bleeding answer']:,}")
box(5, 4.6, 6.2, 0.8, f"Valid water intake at enrolment: n = {FLOW['Valid water intake at enrolment']:,}")
box(2.6, 2.85, 4.4, 1.05, f"Analytic sample – DMFT\nn = {FLOW['Analytic sample, DMFT']:,}\n(FFQ beverages: {FLOW['With FFQ beverage data (DMFT sample)']:,}; SES: {FLOW['SES (cohort index) available (DMFT sample)']:,})", fc='#eaf6f0')
box(7.4, 2.85, 4.4, 1.05, f"Analytic sample – gum bleeding\nn = {FLOW['Analytic sample, gum bleeding']:,}", fc='#eaf6f0')
box(5, 1.0, 9.6, 0.95, f"Missing covariates: multiple imputation by chained equations, predictive mean matching,\n{META['M']} data sets, Rubin's rules; complete-case analysis as sensitivity analysis", fc='#f7f7f5')
arr(5, 8.87, 5, 8.18); arr(5, 7.32, 2.6, 6.65); arr(5, 7.32, 8.25, 6.65); arr(2.6, 5.75, 5, 5.0); arr(5, 4.2, 2.6, 3.38); arr(5, 4.2, 7.4, 3.38)
ax.set_title('Figure 1. Participant flow (first-trimester data only)', loc='left'); save(fig, 'F01_flow')

# ---------------------------------------------------------------- Figure 2: DAG
fig, ax = plt.subplots(figsize=(8.4, 4.8)); ax.axis('off'); ax.set_xlim(0, 10); ax.set_ylim(0, 6)
N_ = {'W': (1.4, 2.2, 'Water intake\n(glasses/day)', '#dbe9fb', BLUE), 'Y': (8.6, 2.2, 'DMFT /\ngum bleeding', '#fde3d7', ORANGE),
      'S': (1.4, 4.9, 'SES (quintile),\nage, recruitment center', '#f3f3f1', INK2), 'B': (3.9, 4.9, 'BMI, gravidity,\ndiabetes', '#f3f3f1', INK2),
      'H': (6.2, 4.9, 'Oral hygiene, dental\nvisit in pregnancy', '#f3f3f1', INK2), 'T': (8.6, 4.9, 'Tobacco / SHS,\nherbal intake', '#f3f3f1', INK2),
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
ax.set_title('Figure 2. Directed acyclic graph used to select confounders', loc='left'); save(fig, 'F02_DAG')

# ---------------------------------------------------------------- Figure 3: SES by MCA
fig, axs = plt.subplots(1, 2, figsize=(11.5, 10.5), gridspec_kw={'width_ratios': [1.3, 1]})
ax = axs[0]; order = ['Education', 'Monthly income', 'Home tenure', 'Bedrooms', 'Home area', 'Car price', 'Food affordability', 'Bill payment', 'Insurance',
                      'Dishwasher', 'Microwave', 'Computer/laptop', 'Internet access', 'Freezer', 'Washing machine', 'Vacuum cleaner', 'Television', 'Motorcycle']
y = 0; yt, yl = [], []
for it in order:
    s = MCA[MCA.item == it].sort_values('coord_dim1')
    for _, r in s.iterrows():
        c = ORANGE if r.coord_dim1 < 0 else BLUE
        ax.plot([0, r.coord_dim1], [y, y], color=c, lw=1.2, alpha=0.5); ax.plot(r.coord_dim1, y, 'o', color=c, ms=4.5)
        yt.append(y); yl.append(f"{it}: {r.category.split(': ')[1]}"); y -= 1
    y -= 0.6
ax.set_yticks(yt, yl, fontsize=7.2); ax.axvline(0, color=INK2, lw=0.8); ax.grid(axis='y', visible=False)
ax.set_xlabel('Category coordinate on MCA dimension 1'); ax.set_title('A. Category coordinates (dimension 1 = SES)', loc='left')
ax = axs[1]; x = df.ses_mca.dropna()
ax.hist(x, bins=45, color=BLUE, edgecolor='white', linewidth=0.4)
for c in MINFO['cutpoints']: ax.axvline(c, color=ORANGE, ls='--', lw=1)
mids = np.r_[x.min(), MINFO['cutpoints'], x.max()]
for i, lab in enumerate(['Very low', 'Low', 'Intermediate', 'High', 'Very high']):
    ax.text((mids[i] + mids[i + 1]) / 2, ax.get_ylim()[1] * (1.02 + 0.05 * (i % 2)), lab, ha='center', va='bottom', fontsize=7.2, color=INK2)
ax.set_xlabel('SES score (MCA dimension 1)'); ax.set_ylabel('Women'); ax.set_ylim(0, ax.get_ylim()[1] * 1.12)
ax.set_title('B. Score distribution and quintile cut-points', loc='left')
ax.text(0.02, 0.62, f"{MINFO['n_items']} items, n = {MINFO['n_complete']:,}\nDimension 1: {MINFO['dim1_raw_inertia_pct']:.1f}% raw inertia\n({MINFO['dim1_benzecri_pct']:.1f}% Benzécri-corrected)",
        transform=ax.transAxes, fontsize=7.5, color=INK, va='top')
fig.suptitle('Figure 3. Socioeconomic status index by multiple correspondence analysis', x=0.01, ha='left', fontweight='bold', fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.96)); save(fig, 'F03_SES_MCA')

# ---------------------------------------------------------------- Figure 4: exposure and outcomes
fig, axs = plt.subplots(1, 3, figsize=(12, 3.9))
ax = axs[0]; ax.hist(A.water.clip(upper=12), bins=np.arange(0, 12.5, 0.5), color=BLUE, edgecolor='white', linewidth=0.5)
ax.axvline(A.water.median(), color=ORANGE, ls='--', lw=1.2); ax.text(A.water.median() + 0.2, ax.get_ylim()[1] * 0.9, f'median {A.water.median():.2f}', color=ORANGE, fontsize=7.5)
ax.set_xlabel('Water intake at enrolment (glasses/day; >12 shown at 12)'); ax.set_ylabel('Women'); ax.set_title('A. Plain-water intake', loc='left')
ax = axs[1]; x = np.arange(4)
mD = [A[A.water_q == k].D.mean() for k in (1, 2, 3, 4)]; mM = [A[A.water_q == k].M.mean() for k in (1, 2, 3, 4)]; mF = [A[A.water_q == k].F.mean() for k in (1, 2, 3, 4)]
ax.bar(x, mD, color=ORANGE, width=0.62, label='Decayed', edgecolor='white', linewidth=1.5)
ax.bar(x, mM, bottom=mD, color=YELLOW, width=0.62, label='Missing', edgecolor='white', linewidth=1.5)
ax.bar(x, mF, bottom=np.add(mD, mM), color=AQUA, width=0.62, label='Filled', edgecolor='white', linewidth=1.5)
for i in range(4):
    ax.text(i, mD[i] + mM[i] + mF[i] + 0.25, f'{mD[i] + mM[i] + mF[i]:.1f}', ha='center', fontsize=8, color=INK)
ax.set_xticks(x, ['Q1', 'Q2', 'Q3', 'Q4']); ax.set_xlabel('Water quartile'); ax.set_ylabel('Mean number of teeth'); ax.set_ylim(0, 14)
ax.legend(loc='upper center', ncol=3, fontsize=7.5, bbox_to_anchor=(0.5, -0.2)); ax.set_title('B. Mean DMFT and components', loc='left')
ax = axs[2]; B = df[df.water.notna() & df.bleed.notna()]
cols = [('Sometimes', 2, '#9ec1ee'), ('Often', 3, '#3d7fd4'), ('Almost always', 4, '#1a5aa8')]; bottom = np.zeros(4)
for lab, code, c in cols:
    v = np.array([100 * (B[B.water_q == k].bleed_ord == code).mean() for k in (1, 2, 3, 4)])
    ax.bar(x, v, bottom=bottom, color=c, width=0.62, label=lab, edgecolor='white', linewidth=1.5); bottom += v
for i in range(4): ax.text(i, bottom[i] + 0.8, f'{bottom[i]:.1f}%', ha='center', fontsize=8)
ax.set_xticks(x, ['Q1', 'Q2', 'Q3', 'Q4']); ax.set_xlabel('Water quartile'); ax.set_ylabel('% of women'); ax.set_ylim(0, 45)
ax.legend(loc='upper center', ncol=3, fontsize=7.5, bbox_to_anchor=(0.5, -0.2)); ax.set_title('C. Gum bleeding on brushing', loc='left')
fig.suptitle('Figure 5. Water intake, DMFT and gum bleeding at the first-trimester visit', x=0.01, ha='left', fontweight='bold', fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.94)); save(fig, 'F04_distributions')

# ---------------------------------------------------------------- Figure 5: outcomes by SES quintile and center
fig, axs = plt.subplots(2, 2, figsize=(11, 7.2))
for row, (var, labs) in enumerate([('ses_q5', ['Very low', 'Low', 'Intermediate', 'High', 'Very high']), ('center', ['Center 1', 'Center 2', 'Center 3', 'Center 4'])]):
    ax = axs[row, 0]; x = np.arange(len(labs)); ks = range(1, len(labs) + 1)
    d_ = [A[A[var] == k].D.mean() for k in ks]; m_ = [A[A[var] == k].M.mean() for k in ks]; f_ = [A[A[var] == k].F.mean() for k in ks]
    ax.bar(x, d_, color=ORANGE, width=0.62, label='Decayed', edgecolor='white', linewidth=1.5)
    ax.bar(x, m_, bottom=d_, color=YELLOW, width=0.62, label='Missing', edgecolor='white', linewidth=1.5)
    ax.bar(x, f_, bottom=np.add(d_, m_), color=AQUA, width=0.62, label='Filled', edgecolor='white', linewidth=1.5)
    for i in range(len(labs)):
        ax.text(i, d_[i] + m_[i] + f_[i] + 0.25, f'{d_[i] + m_[i] + f_[i]:.1f}', ha='center', fontsize=8)
    ax.set_xticks(x, labs, fontsize=8); ax.set_ylabel('Mean number of teeth'); ax.set_ylim(0, 15)
    ax.set_title(('A. DMFT by SES quintile' if row == 0 else 'C. DMFT by recruitment center'), loc='left')
    if row == 0: ax.legend(loc='upper right', ncol=3, fontsize=7.5)
    ax = axs[row, 1]; B = df[df.water.notna() & df.bleed.notna()]
    v = [100 * B[B[var] == k].bleed.mean() for k in ks]; n = [B[B[var] == k].bleed.notna().sum() for k in ks]
    se = [np.sqrt(p / 100 * (1 - p / 100) / nn) * 100 for p, nn in zip(v, n)]
    ax.errorbar(x, v, yerr=1.96 * np.array(se), fmt='o', color=BLUE, ms=7, capsize=0, lw=1.6, mec='white', mew=1)
    for i in range(len(labs)): ax.text(i + 0.12, v[i], f'{v[i]:.1f}%', fontsize=7.5, va='center')
    ax.set_xticks(x, labs, fontsize=8); ax.set_ylabel('% with gum bleeding (95% CI)'); ax.set_ylim(15, 55); ax.set_xlim(-0.5, len(labs) - 0.3)
    ax.set_title(('B. Gum bleeding by SES quintile' if row == 0 else 'D. Gum bleeding by recruitment center'), loc='left')
fig.suptitle('Figure 6. Oral-health outcomes by socioeconomic status (MCA quintiles) and recruitment center', x=0.01, ha='left', fontweight='bold', fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.96)); save(fig, 'F05_ses_center_outcomes')

# ---------------------------------------------------------------- Figure 6: main models forest
MODS = [('Crude', 'Crude', INK2), ('Model 1: age, SES, center', 'Model 1: age, SES, center', BLUE), ('Model 2: fully adjusted', 'Model 2: fully adjusted', ORANGE),
        ('Model 3: Model 2 + other beverages and sugar', 'Model 3: + other beverages, sugar', AQUA)]
fig, axs = plt.subplots(2, 1, figsize=(9.2, 8.6), gridspec_kw={'height_ratios': [4.3, 1]})
rows = []
for oc in ['DMFT', 'D', 'M', 'F']:
    for m, lab, c in MODS:
        r = get('A_main', oc, m); rows.append((f'{OCL[oc]} – {lab}', r.est, r.lo, r.hi, r.p, c))
    rows.append(None)
forest(axs[0], rows[:-1], 'IRR per 1 glass/day of water (log scale)', [0.94, 0.96, 0.98, 1.00, 1.02, 1.04])
axs[0].set_title('A. DMFT and its components (negative binomial)', loc='left')
rows = [(f'Gum bleeding – {lab}', get('A_main', 'bleed', m).est, get('A_main', 'bleed', m).lo, get('A_main', 'bleed', m).hi, get('A_main', 'bleed', m).p, c) for m, lab, c in MODS]
forest(axs[1], rows, 'OR per 1 glass/day of water (log scale)', [0.90, 0.92, 0.94, 0.96, 0.98, 1.00])
axs[1].set_title('B. Gum bleeding (logistic)', loc='left')
fig.suptitle('Figure 7. Association of daily water intake with oral health across adjustment models', x=0.01, ha='left', fontweight='bold', fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.97)); save(fig, 'F06_forest_main')

# ---------------------------------------------------------------- Figure 7: quartiles
fig, axs = plt.subplots(1, 2, figsize=(10.5, 4.2))
for ax, oc, yl in [(axs[0], 'DMFT', 'Adjusted IRR for DMFT vs Q1'), (axs[1], 'bleed', 'Adjusted OR for gum bleeding vs Q1')]:
    s = R[(R.section == 'B_quartile') & (R.outcome == oc) & (R.model == 'Model 2: fully adjusted')]
    est = [1.0] + list(s.est); lo = [1.0] + list(s.lo); hi = [1.0] + list(s.hi); x = np.arange(4)
    ax.errorbar(x, est, yerr=[np.subtract(est, lo), np.subtract(hi, est)], fmt='o', color=BLUE, ms=8, lw=1.8, mec='white', mew=1.2)
    for i in range(4): ax.text(i + 0.1, est[i], f'{est[i]:.2f}' if i else 'ref', fontsize=8, va='center')
    ax.axhline(1, color=INK2, lw=0.8); ax.set_xticks(x, [l.replace(' (', '\n(') for l in qlab], fontsize=7.5); ax.set_xlabel('Water quartile, glasses/day')
    ax.set_ylabel(yl); ax.set_xlim(-0.4, 3.5)
    ax.set_title(('A. DMFT' if oc == 'DMFT' else 'B. Gum bleeding') + f'  (P-trend {fp(s.p_trend.iloc[0]).replace("=", "")})', loc='left')
fig.suptitle('Figure 8. Oral health by quartile of water intake (Model 2, multiple imputation)', x=0.01, ha='left', fontweight='bold', fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.94)); save(fig, 'F07_quartiles')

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
fig.suptitle('Figure 9. Dose–response curves (restricted cubic splines, Model 2; grey bars = intake distribution)', x=0.01, ha='left', fontweight='bold', fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.94)); save(fig, 'F08_dose_response')

# ---------------------------------------------------------------- Figure 9: water and other beverages
TERMS = [('water', 'Plain water', BLUE), ('tea_gl', 'Tea', YELLOW), ('ssb_gl', 'Sugar-sweetened beverages', ORANGE), ('milk_gl', 'Milk', AQUA),
         ('doogh_gl', 'Doogh', MAG), ('sugar25', 'Total sugar (per 25 g/day)', INK2)]
fig, axs = plt.subplots(1, 4, figsize=(13, 4.6), sharey=True)
for ax, oc in zip(axs, ['DMFT', 'D', 'F', 'bleed']):
    y = np.arange(len(TERMS))[::-1]
    for yi, (t, lab, c) in zip(y, TERMS):
        r = get('C_beverages_mutual', oc, 'Model 3 (mutually adjusted)', t)
        ax.plot([r.lo, r.hi], [yi, yi], color=c, lw=1.8); ax.plot(r.est, yi, 'o', ms=6.5, color=c, mec='white', mew=1)
        ax.text(0.98, yi + 0.28, f'{r.est:.2f}', transform=ax.get_yaxis_transform(), ha='right', fontsize=7, color=INK2)
    ax.axvline(1, color=INK2, lw=0.8); ax.set_xscale('log'); ax.grid(axis='y', visible=False)
    logticks(ax, [0.6, 0.8, 1.0, 1.25, 1.5] if oc in ('D', 'bleed') else [0.8, 0.9, 1.0, 1.1])
    ax.set_title(OCL[oc], loc='left'); ax.set_xlabel('OR per glass/day' if oc == 'bleed' else 'IRR per glass/day')
axs[0].set_yticks(np.arange(len(TERMS))[::-1], [t[1] for t in TERMS])
fig.suptitle('Figure 11. Plain water and other beverages, mutually adjusted (Model 3)', x=0.01, ha='left', fontweight='bold', fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.93)); save(fig, 'F09_beverages')

# ---------------------------------------------------------------- Figure 10: effect modification by SES and center
fig, axs = plt.subplots(1, 2, figsize=(11, 4.8))
for ax, oc, xl, cand in [(axs[0], 'DMFT', 'IRR for DMFT per glass/day', [0.94, 0.96, 0.98, 1.00, 1.02]), (axs[1], 'bleed', 'OR for gum bleeding per glass/day', [0.8, 0.9, 1.0, 1.1, 1.2])]:
    rows = [('All women (Model 2)',) + tuple(get('A_main', oc, 'Model 2: fully adjusted')[['est', 'lo', 'hi', 'p']]) + (INK,)]
    pi = INT[INT.outcome == oc].set_index('modifier').p_int
    rows.append((f'SES quintile (P-int i.SES {pi.iloc[1]:.2f})', np.nan, np.nan, np.nan, 1, 'white'))
    for lab in ['Very low', 'Low', 'Intermediate', 'High', 'Very high']:
        r = get('D_stratified', oc, 'SES ' + lab); rows.append(('   ' + lab, r.est, r.lo, r.hi, r.p, BLUE))
    rows.append((f'Recruitment center (P-int {pi.iloc[2]:.2f})', np.nan, np.nan, np.nan, 1, 'white'))
    for k in (1, 2, 3, 4):
        r = get('D_stratified', oc, f'Center {k}'); rows.append((f'   Center {k}', r.est, r.lo, r.hi, r.p, ORANGE))
    y = np.arange(len(rows))[::-1]
    for yi, (lab, e, lo, hi, p, c) in zip(y, rows):
        if np.isnan(e): continue
        ax.plot([lo, hi], [yi, yi], color=c, lw=1.6); ax.plot(e, yi, 'o', ms=6, color=c, mec='white', mew=1)
    ax.set_yticks(y, [r[0] for r in rows], fontsize=8)
    for t in ax.get_yticklabels():
        if not t.get_text().startswith('   '): t.set_fontweight('bold')
    ax.axvline(1, color=INK2, lw=0.8); ax.set_xscale('log'); ax.grid(axis='y', visible=False); logticks(ax, cand); ax.set_xlabel(xl)
    ax.set_title('A. DMFT' if oc == 'DMFT' else 'B. Gum bleeding', loc='left')
fig.suptitle('Figure 12. Water–oral health association within SES quintiles and recruitment centers', x=0.01, ha='left', fontweight='bold', fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.94)); save(fig, 'F10_effect_modification')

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
fig.suptitle('Figure 13. Sensitivity analyses, including multiple imputation vs complete-case analysis', x=0.01, ha='left', fontweight='bold', fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.94)); save(fig, 'F11_sensitivity')

# ---------------------------------------------------------------- Figure 12: predicted margins (water and SES)
MR = pd.read_csv('out/margins.csv')
fig, axs = plt.subplots(2, 2, figsize=(11, 7.6))
for ax, oc, yl, lab in [(axs[0, 0], 'DMFT', 'Predicted mean DMFT', 'A. Predicted DMFT by water intake'), (axs[0, 1], 'bleed', 'Predicted % with gum bleeding', 'B. Predicted gum bleeding by water intake')]:
    s_ = MR[(MR.outcome == oc) & (MR.by == 'water')]; xv = s_.scenario.str.split(' ').str[0].astype(float)
    ax.fill_between(xv, s_.pred_lo, s_.pred_hi, color='#dbe9fb', lw=0); ax.plot(xv, s_.pred, 'o-', color=BLUE, lw=2, ms=6, mec='white')
    for x_, y_ in zip(xv, s_.pred): ax.text(x_, y_ + (0.12 if oc == 'DMFT' else 0.6), f'{y_:.1f}', ha='center', fontsize=7.5, color=INK)
    ax.set_xlabel('Water intake (glasses/day)'); ax.set_ylabel(yl); ax.set_title(lab, loc='left'); ax.set_xticks([1, 2, 3, 4, 6, 8])
ax = axs[1, 0]; QL = ['Very low', 'Low', 'Intermediate', 'High', 'Very high']; x = np.arange(5)
for oc, c, off, labc in [('D', ORANGE, -0.22, 'Decayed'), ('M', YELLOW, 0, 'Missing'), ('F', AQUA, 0.22, 'Filled')]:
    s_ = MR[(MR.outcome == oc) & (MR.by == 'ses')].set_index('scenario').loc[QL]
    ax.bar(x + off, s_.pred, width=0.2, color=c, label=labc, edgecolor='white', linewidth=1)
    ax.errorbar(x + off, s_.pred, yerr=[s_.pred - s_.pred_lo, s_.pred_hi - s_.pred], fmt='none', ecolor=INK2, lw=0.9)
ax.set_xticks(x, QL, fontsize=8); ax.set_ylabel('Predicted mean number of teeth'); ax.legend(ncol=3, fontsize=7.5, loc='upper left')
ax.set_title('C. Predicted D, M and F teeth by SES quintile', loc='left'); ax.set_ylim(0, 8.5)
ax = axs[1, 1]; s_ = MR[(MR.outcome == 'bleed') & (MR.by == 'ses')].set_index('scenario').loc[QL]
ax.errorbar(x, s_.pred, yerr=[s_.pred - s_.pred_lo, s_.pred_hi - s_.pred], fmt='o', color=BLUE, ms=7, lw=1.6, mec='white')
for i in range(5): ax.text(i + 0.1, s_.pred.iloc[i], f'{s_.pred.iloc[i]:.1f}%', fontsize=7.5, va='center')
ax.set_xticks(x, QL, fontsize=8); ax.set_ylabel('Predicted % with gum bleeding'); ax.set_title('D. Predicted gum bleeding by SES quintile', loc='left'); ax.set_xlim(-0.4, 4.6)
fig.suptitle('Figure 10. Adjusted predicted margins (Model 2, averaged over the sample, pooled over imputations; 95% CI)', x=0.01, ha='left', fontweight='bold', fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.96)); save(fig, 'F12_margins')

# ---------------------------------------------------------------- Figure 13: SES quintile distribution by recruitment center
fig, ax = plt.subplots(figsize=(8.4, 3.6))
tab = pd.crosstab(df.center, df.ses_q5, normalize='index') * 100; left = np.zeros(4)
for k, c in zip(range(1, 6), SEQ):
    v = tab[float(k)].values
    ax.barh(np.arange(4)[::-1], v, left=left, color=c, edgecolor='white', linewidth=1.5, label=QL[k - 1])
    for i in range(4):
        if v[i] > 6: ax.text(left[i] + v[i] / 2, 3 - i, f'{v[i]:.0f}%', ha='center', va='center', fontsize=7.5, color=INK if k < 4 else 'white')
    left += v
nC = df.dropna(subset=['ses_q5']).center.value_counts().sort_index()
ax.set_yticks(np.arange(4)[::-1], [f'Center {k} (n = {nC[float(k)]:,})' for k in (1, 2, 3, 4)]); ax.set_xlim(0, 100); ax.set_xlabel('% of women'); ax.grid(axis='y', visible=False)
ax.legend(ncol=5, fontsize=7.5, loc='upper center', bbox_to_anchor=(0.45, -0.2))
ax.set_title('Figure 4. Distribution of SES quintiles within recruitment centers', loc='left')
fig.tight_layout(); save(fig, 'F13_ses_by_center')

# ---------------------------------------------------------------- Figure 14: reviewer checks (negative control, purifier, hurdle)
UPD = pd.read_csv('out/results_upgrades.csv')
fig, axs = plt.subplots(3, 1, figsize=(9.0, 12.5), gridspec_kw={'height_ratios': [1.25, 1.2, 0.8]})
ax = axs[0]; rows = []
for oc in ['DMFT', 'M', 'F', 'D', 'bleed']:
    w_ = UPD[(UPD.section == 'J_negctrl') & (UPD.outcome == oc) & (UPD.term == 'water')].iloc[0]
    n_ = UPD[(UPD.section == 'J_negctrl') & (UPD.outcome == oc) & (UPD.model == 'Leisure-time activity, adjusted for Model 2 + water')].iloc[0]
    rows += [(f'{OCL[oc]} – water (per glass)', w_.est, w_.lo, w_.hi, w_.p, BLUE), (f'{OCL[oc]} – leisure activity (yes vs no)', n_.est, n_.lo, n_.hi, n_.p, ORANGE), None]
forest(ax, rows[:-1], 'IRR or OR (log scale)', [0.7, 0.8, 0.9, 1.0, 1.1, 1.2], text=True)
ax.set_title('A. Water vs negative-control exposure', loc='left')
ax = axs[1]; rows = []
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
logticks(ax, [0.7, 0.8, 0.9, 1.0, 1.1]); ax.set_xlabel('IRR or OR per glass/day (log scale)'); ax.set_title('B. Water effect by home water purifier', loc='left')
ax = axs[2]; rows = []
for oc in ['D', 'M', 'F']:
    s_ = UPD[(UPD.section == 'J_hurdle') & (UPD.outcome == oc)]
    rows += [(f'{oc}: any (OR)', s_.iloc[0].est, s_.iloc[0].lo, s_.iloc[0].hi, s_.iloc[0].p, BLUE), (f'{oc}: count if ≥ 1 (IRR)', s_.iloc[1].est, s_.iloc[1].lo, s_.iloc[1].hi, s_.iloc[1].p, ORANGE), None]
forest(ax, rows[:-1], 'OR or IRR per glass/day (log scale)', [0.92, 0.96, 1.0, 1.04, 1.08], text=True)
ax.set_title('C. Two-part (hurdle) models', loc='left')
fig.suptitle('Figure 14. Reviewer checks (Model 2, multiple imputation)', x=0.01, ha='left', fontweight='bold', fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.97)); save(fig, 'F14_checks')
print('figures done')
