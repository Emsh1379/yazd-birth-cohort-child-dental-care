import pandas as pd, numpy as np, json, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from PIL import Image
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.edgecolor': '#555555', 'axes.linewidth': 0.6, 'xtick.color': '#333333', 'ytick.color': '#333333'})
C = '/home/claude/child/out/'
INK, MUTED, GRID = '#1f1f1f', '#6b6b6b', '#e3e3e3'
def save(fig, name):
    fig.savefig(f'fig/{name}.png', dpi=600, bbox_inches='tight', facecolor='white')
    im = Image.open(f'fig/{name}.png').convert('RGB'); im.save(f'fig/{name}.tif', compression='tiff_lzw', dpi=(600, 600))
    plt.close(fig)
# ---------------- Fig 1 flow chart
fig, ax = plt.subplots(figsize=(6.6, 6.4)); ax.set_xlim(0, 12); ax.set_ylim(0, 12.4); ax.axis('off')
def box(x, y, w, h, t, bold=False):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle='round,pad=0.02,rounding_size=0.12', fc='white', ec='#333333', lw=0.8))
    ax.text(x, y, t, ha='center', va='center', fontsize=7.2, weight='bold' if bold else 'normal', color=INK, linespacing=1.4)
def arrow(x1, y1, x2, y2): ax.annotate('', (x2, y2), (x1, y1), arrowprops=dict(arrowstyle='-|>', lw=0.8, color='#333333', mutation_scale=8, shrinkA=0, shrinkB=0))
X = 3.9; W = 6.6; RX = 10.0; RW = 3.6
box(X, 11.5, W, 1.3, 'Pregnant women enrolled in the first trimester\nPERSIAN Birth Cohort, Yazd site, 2016–2020\nn = 3,110', True)
box(RX, 10.15, RW, 0.8, 'Twin pregnancies excluded\nn = 20')
box(X, 8.9, W, 0.9, 'Singleton pregnancies\nn = 3,090')
box(RX, 7.65, RW, 1.0, 'No 5-year form yet\nor lost to follow-up\nn = 1,891')
box(X, 6.4, W, 0.9, 'Children with a 5-year follow-up form\nn = 1,199')
box(RX, 5.15, RW, 1.0, 'Dental-care question\nblank or not reported\nn = 329')
box(X, 3.85, W, 1.1, 'Main analysis: dental treatment by age 5\n(answer yes or no)\nn = 870; 222 treated (25.5%)', True)
box(X, 1.1, W, 1.5, 'Longitudinal analysis: singleton children with a\ndental-visit answer at 3, 4 and/or 5 years\nn = 1,401 children; 2,949 child-waves\n(496 with all three waves)', True)
arrow(X, 10.85, X, 9.35); arrow(X, 8.45, X, 6.85); arrow(X, 5.95, X, 4.4)
for yy in (10.15, 7.65, 5.15):
    arrow(X, yy, RX - RW / 2, yy)
ax.plot([0.35, 0.35], [8.9, 1.1], color='#333333', lw=0.8, ls=(0, (3, 2)))
ax.plot([0.35, X - W / 2], [8.9, 8.9], color='#333333', lw=0.8, ls=(0, (3, 2)))
arrow(0.35, 1.1, X - W / 2, 1.1)
save(fig, 'Fig1_flow')
# ---------------- Fig 2 forest plot (exposure-wide, FDR family)
R = pd.read_csv(C + 'rr_ctx5_adjusted.csv'); R = R[R.q.notna()].reset_index(drop=True)
lab = {'SES quintile, per quintile higher (trend)': 'SES, per quintile higher', 'Education: university vs below diploma': 'University vs below-diploma education',
       'Employed outside home in pregnancy': 'Employed outside the home', 'Maternal DMFT, per 5 teeth': 'DMFT, per 5 teeth', 'Maternal decayed teeth, per 2': 'Decayed teeth, per 2',
       'Maternal missing teeth, per 2': 'Missing teeth, per 2', 'Maternal filled teeth, per 2': 'Filled teeth, per 2', 'Maternal gum bleeding': 'Gum bleeding',
       'Maternal brushing >=2/day': 'Brushing ≥2 times/day', 'Maternal flossing (any)': 'Flossing', 'Maternal dental visit in pregnancy': 'Dental visit in pregnancy',
       'Maternal plain water, per glass/day': 'Plain water, per glass/day', 'Maternal sugar-sweetened beverages, per glass/day': 'Sugar-sweetened beverages, per glass/day',
       'Maternal tea, per glass/day': 'Tea, per glass/day', 'Maternal total sugar, per 25 g/day': 'Total sugar, per 25 g/day',
       'Vitamin D supplement, first trimester': 'Vitamin D, first trimester', 'Vitamin D supplement, year before pregnancy': 'Vitamin D, year before pregnancy',
       'Iron supplement, first trimester': 'Iron, first trimester', 'Multiparity (gravidity >=2)': 'Multiparity', 'Tobacco exposure in pregnancy': 'Tobacco exposure',
       'Maternal diabetes': 'Pre-existing diabetes', 'Preterm birth (<37 weeks)': 'Preterm birth', 'Birth weight, per 500 g': 'Birth weight, per 500 g',
       'Breastfeeding >=24 months': 'Breastfeeding ≥24 months', 'Exclusive breastfeeding >=6 months': 'Exclusive breastfeeding ≥6 months',
       'Formula feeding at 12 months': 'Formula at 12 months', 'Formula feeding at 2-3 years': 'Formula at 2–3 years',
       'Sweet snacks/drinks at 12 months, per time/day': 'Sweet foods/drinks at 12 months, per time/day', 'Pacifier use at 12 months': 'Pacifier at 12 months',
       'Vitamin A+D drops at 12 months': 'Vitamin A+D drops at 12 months', 'Age at first tooth, per month later': 'First tooth, per month later',
       'Tooth-brushing at 2 years': 'Tooth-brushing at 2 years', 'Tooth-brushing at 3 years': 'Tooth-brushing at 3 years', 'Tooth-brushing at 4 years': 'Tooth-brushing at 4 years'}
dom = {'Socioeconomic': 'Socioeconomic position', 'Maternal oral health': 'Maternal oral health (first trimester)', 'Maternal diet in pregnancy': 'Maternal diet in pregnancy',
       'Maternal supplements': 'Maternal supplements', 'Pregnancy and birth': 'Pregnancy and birth', 'Infant feeding and diet': 'Infant feeding and diet',
       'Child oral health and hygiene': 'Child teeth and hygiene'}
rows = []
for d in dom:
    rows.append(('h', dom[d], None))
    for _, r in R[R.domain == d].iterrows(): rows.append(('r', lab[r.exposure], r))
fig = plt.figure(figsize=(6.8, 8.0)); ax = fig.add_axes([0.44, 0.075, 0.27, 0.885]); n = len(rows); y = np.arange(n)[::-1]
from matplotlib.transforms import blended_transform_factory as btf
from matplotlib.ticker import NullFormatter, FixedLocator
T = btf(fig.transFigure, ax.transData)
ax.axvline(1, color='#9a9a9a', lw=0.7, zorder=0)
for yy, (k, t, r) in zip(y, rows):
    if k == 'h':
        fig.text(0.01, yy, t, transform=T, ha='left', va='center', weight='bold', fontsize=7.6, color=INK); continue
    sig = r.q < 0.05; col = '#1d4e89' if sig else '#7a7a7a'
    ax.plot([r.lo, r.hi], [yy, yy], color=col, lw=1.5 if sig else 1.0, solid_capstyle='round')
    ax.plot(r.RR, yy, 's' if sig else 'o', ms=5.2 if sig else 4, mfc=col if sig else 'white', mec=col, mew=1.0, zorder=3)
    fig.text(0.025, yy, t, transform=T, ha='left', va='center', fontsize=7.1, color=INK)
    fig.text(0.73, yy, f'{r.RR:.2f} ({r.lo:.2f}–{r.hi:.2f})', transform=T, ha='left', va='center', fontsize=7.0, color=INK)
    fig.text(0.92, yy, f'{r.q:.2f}' if r.q >= 0.01 else f'{r.q:.3f}', transform=T, ha='left', va='center', fontsize=7.0, color=INK, weight='bold' if sig else 'normal')
fig.text(0.73, n + 0.1, 'RR (95% CI)', transform=T, ha='left', va='center', fontsize=7.2, weight='bold')
fig.text(0.92, n + 0.1, 'q', transform=T, ha='left', va='center', fontsize=7.2, weight='bold', style='italic')
ax.set_xscale('log'); ax.set_xlim(0.2, 4.5)
ax.xaxis.set_major_locator(FixedLocator([0.25, 0.5, 1, 2, 4])); ax.set_xticklabels(['0.25', '0.5', '1', '2', '4'])
ax.xaxis.set_minor_formatter(NullFormatter()); ax.xaxis.set_minor_locator(FixedLocator([]))
ax.set_ylim(-0.8, n + 0.6); ax.set_yticks([]); ax.spines['left'].set_visible(False)
ax.set_xlabel('Adjusted risk ratio (log scale)', fontsize=7.6)
ax.text(0.47, -0.065, '← less often treated', transform=ax.transAxes, ha='right', va='top', fontsize=6.6, color=MUTED)
ax.text(0.53, -0.065, 'more often treated →', transform=ax.transAxes, ha='left', va='top', fontsize=6.6, color=MUTED)
ax.xaxis.set_label_coords(0.5, -0.085)
save(fig, 'Fig2_forest')
# ---------------- Fig 3 longitudinal
G = pd.read_csv(C + 'long_by_group.csv'); A = pd.read_csv(C + 'child_analytic.csv'); A = A[A.twin.fillna(0) == 0]
cols = {0.0: '#9ecae1', 1.0: '#4a8cc4', 2.0: '#0b3d73'}; names = {0.0: 'Below diploma', 1.0: 'Diploma', 2.0: 'University'}
mk = {0.0: 'o', 1.0: 's', 2.0: 'D'}
fig, axs = plt.subplots(1, 2, figsize=(6.6, 2.9))
code = {'yes': 1.0, 'no': 0.0}
for e in (0.0, 1.0, 2.0):
    xs, ps, lo, hi = [], [], [], []
    for a in (3, 4, 5):
        v = A.loc[A.educ3 == e, f'visit{a}'].dropna(); p = v.mean(); se = np.sqrt(p * (1 - p) / len(v))
        xs.append(a); ps.append(100 * p); lo.append(100 * max(p - 1.96 * se, 0)); hi.append(100 * (p + 1.96 * se))
    off = {0.0: -0.08, 1.0: 0, 2.0: 0.08}[e]
    axs[0].errorbar(np.array(xs) + off, ps, yerr=[np.array(ps) - lo, np.array(hi) - ps], color=cols[e], marker=mk[e], ms=4.5, lw=1.6, capsize=0, elinewidth=0.9, mec='white', mew=0.6, label=names[e])
    xs, ps, lo, hi = [], [], [], []
    for a in (2, 3, 4, 5):
        v = A.loc[A.educ3 == e, f'brush{a}'].map(code).dropna(); p = v.mean(); se = np.sqrt(p * (1 - p) / len(v))
        xs.append(a); ps.append(100 * p); lo.append(100 * (p - 1.96 * se)); hi.append(100 * min(p + 1.96 * se, 1))
    axs[1].errorbar(np.array(xs) + off, ps, yerr=[np.array(ps) - lo, np.array(hi) - ps], color=cols[e], marker=mk[e], ms=4.5, lw=1.6, capsize=0, elinewidth=0.9, mec='white', mew=0.6, label=names[e])
axs[0].set_xticks([3, 4, 5]); axs[0].set_xlim(2.7, 5.3); axs[0].set_ylim(0, 45); axs[0].set_ylabel('Children, %'); axs[0].set_xlabel('Child age, years')
axs[0].set_title('A  Dental visit for a dental problem', loc='left', fontsize=8, weight='bold')
axs[1].set_xticks([2, 3, 4, 5]); axs[1].set_xlim(1.7, 5.3); axs[1].set_ylim(0, 100); axs[1].set_xlabel('Child age, years')
axs[1].set_title('B  Tooth-brushing reported', loc='left', fontsize=8, weight='bold')
for a in axs: a.yaxis.grid(True, color=GRID, lw=0.6); a.set_axisbelow(True)
axs[0].legend(title='Maternal education', frameon=False, fontsize=7, title_fontsize=7, loc='upper left')
fig.tight_layout(); save(fig, 'Fig3_longitudinal')
print('ok')
