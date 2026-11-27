import pandas as pd, numpy as np, json, matplotlib, os
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
os.makedirs('fig', exist_ok=True)
BLUE, ORANGE, AQUA, YELLOW, MAGENTA = '#2a78d6', '#eb6834', '#1baf7a', '#eda100', '#e87ba4'
INK, INK2, GRID = '#0b0b0b', '#52514e', '#e4e3df'
BLK = {'Maternal': BLUE, 'Perinatal': ORANGE, 'Postnatal': AQUA}
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9, 'axes.edgecolor': INK2, 'axes.labelcolor': INK, 'xtick.color': INK2, 'ytick.color': INK2,
                     'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': 0.6, 'axes.axisbelow': True,
                     'savefig.dpi': 300, 'axes.titleweight': 'bold', 'axes.titlesize': 10, 'legend.frameon': False})
E = pd.read_csv('child_analytic.csv'); R = pd.read_csv('results24.csv'); D = json.load(open('desc24.json'))
flow = pd.read_csv('flow_child.csv', index_col=0).iloc[:, 0]
def save(fig, name): fig.savefig(f'fig/{name}.png', bbox_inches='tight', facecolor='white'); plt.close(fig)
def fp(p): return '<0.001' if p < 0.001 else f'={p:.3f}'

# ---------- Fig 11 flow
fig, ax = plt.subplots(figsize=(7.4, 6.4)); ax.axis('off'); ax.set_xlim(0, 10); ax.set_ylim(0, 10)
def box(x, y, w, h, t, fc='#f3f7fd'):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle='round,pad=0.02,rounding_size=0.12', fc=fc, ec=BLUE, lw=1.2)); ax.text(x, y, t, ha='center', va='center', fontsize=8.3)
def arr(x1, y1, x2, y2): ax.annotate('', (x2, y2), (x1, y1), arrowprops=dict(arrowstyle='-|>', color=INK2, lw=1))
f = flow
box(3.3, 9.3, 5.6, 0.75, f"Newborn records linked to cohort mothers: n = {int(f.iloc[0]):,}")
box(8.2, 8.45, 3.4, 1.35, f"Excluded\nmultiple birth: {f.iloc[1]}\nstillbirth / neonatal death: {f.iloc[2]}\ncongenital hypothyroidism or\ncraniofacial/genetic anomaly: {f.iloc[3]}", fc='#fdf2ec')
box(3.3, 7.6, 5.6, 0.75, f"Eligible singleton live births: n = {int(f.iloc[4]):,}")
box(3.3, 6.1, 5.6, 0.9, f"12-month questionnaire: n = {int(f.iloc[5]):,}\nvalid teething answer: n = {int(f.iloc[6]):,}")
box(1.9, 4.2, 3.4, 1.3, f"Objectives 2 & 4\nage at first tooth\nreported (3–24 m): n = {int(f.iloc[7]):,}\ninterval-censored survival:\nn = {int(f.iloc[6]):,}", fc='#eaf6f0')
box(5.9, 4.2, 4.0, 1.3, f"Objective 3 – number of teeth\n12 months: n = {int(f.iloc[9]):,}\n24 months: n = {int(f.iloc[10]):,}\n36 months: n = {int(f.iloc[11]):,}", fc='#eaf6f0')
box(5, 2.2, 9.6, 1.2, f"Supplement data (monthly, 1 month before LMP to 9th month)\ncomplete for all trimesters: n = {int(f.iloc[13]):,}\nMissing exposures/covariates: multiple imputation (20 sets); outcomes not imputed", fc='#f7f7f5')
arr(3.3, 8.9, 3.3, 8.0); arr(3.3, 8.45, 6.5, 8.45); arr(3.3, 7.2, 3.3, 6.55); arr(3.3, 5.65, 1.9, 4.9); arr(3.3, 5.65, 5.9, 4.9)
ax.set_title('Figure 11. Flow of children for Objectives 2–4', loc='left'); save(fig, 'Fig11_flow_children')

# ---------- Fig 12 supplement use by month
fig, ax = plt.subplots(figsize=(8, 4))
labs = ['1 month\nbefore LMP'] + [f'Month {i}' for i in range(1, 10)]
for g, n, c, mk in [('folic', 'Folic acid / iodofolic', AQUA, 'o'), ('iron', 'Iron (incl. Feroglobin)', ORANGE, 's'), ('vitD', 'Vitamin D', BLUE, 'D'), ('calcium', 'Calcium', YELLOW, '^'), ('multivit', 'Prenatal multivitamin', MAGENTA, 'v')]:
    y = D['supp_month'][g]; ax.plot(range(10), y, marker=mk, color=c, lw=2, ms=6, mec='white', label=n)
    ax.text(9.15, y[-1] + {'multivit': 2.2, 'folic': -2.2}.get(g, 0), n, va='center', fontsize=8, color=INK)
ax.axvspan(3.5, 9.5, color='#f3f3f1', zorder=0); ax.text(6.5, 97, 'Calcification of primary teeth (≈ 4th month in utero onward)', ha='center', fontsize=7.5, color=INK2)
ax.set_xticks(range(10), labs, fontsize=7.5); ax.set_ylabel('% of mothers using'); ax.set_ylim(0, 100); ax.set_xlim(-0.3, 11.2)
ax.legend(loc='upper center', bbox_to_anchor=(0.45, -0.14), fontsize=7.5, ncol=5)
ax.set_title('Figure 12. Use of supplements by month of pregnancy (eligible singleton pregnancies)', loc='left'); save(fig, 'Fig12_supplement_use')

# ---------- Fig 13 outcomes
fig, axs = plt.subplots(1, 3, figsize=(11, 3.5))
ft = E.first_tooth.dropna()
axs[0].hist(ft, bins=np.arange(2.5, 17.6, 1), color=BLUE, ec='white'); axs[0].set(xlabel='Reported age at first tooth (months)', ylabel='Children', title='A. Age at first tooth')
axs[0].text(0.97, 0.95, f"mean {ft.mean():.1f} (SD {ft.std():.1f})\nmedian {ft.median():.0f} (IQR {ft.quantile(.25):.0f}–{ft.quantile(.75):.0f})\nno tooth by 12 m: {int((E.teething == 0).sum())}", transform=axs[0].transAxes, ha='right', va='top', fontsize=8, color=INK2)
# cumulative eruption (children with teething answer; unknown age among erupted excluded)
S = E[E.teething.notna() & ((E.teething == 0) | E.first_tooth.notna())]
ages = np.arange(3, 13)
cum = [((S.first_tooth <= a) & (S.teething == 1)).sum() / len(S) * 100 for a in ages]
axs[1].step(ages, cum, where='post', color=BLUE, lw=2); axs[1].set(xlabel='Age (months)', ylabel='% with ≥1 erupted tooth', title='B. Cumulative eruption by 12 months', ylim=(0, 100))
for a, v_ in zip(ages, cum):
    if a in (6, 9, 12): axs[1].annotate(f'{v_:.0f}%', (a, v_), textcoords='offset points', xytext=(-18, 4), fontsize=8)
data = [E.teeth12.dropna(), E.teeth24.dropna(), E.teeth36.dropna()]
bp = axs[2].boxplot(data, widths=0.5, patch_artist=True, showfliers=True, flierprops=dict(marker='.', ms=3, mfc=INK2, mec=INK2), medianprops=dict(color=INK))
for p_, c in zip(bp['boxes'], ['#b9d4f3', '#3d86dc', '#1a5aa8']): p_.set(facecolor=c, edgecolor=INK2)
axs[2].set_xticks([1, 2, 3], [f'12 m\nn={len(data[0])}', f'24 m\nn={len(data[1])}', f'36 m\nn={len(data[2])}']); axs[2].set(ylabel='Number of primary teeth', title='C. Tooth count by age')
axs[2].text(0.97, 0.05, f"full dentition (20): 24 m {D['full24_pct']:.0f}%, 36 m {D['full36_pct']:.0f}%", transform=axs[2].transAxes, ha='right', fontsize=7.5, color=INK2)
fig.suptitle('Figure 13. Primary-tooth eruption outcomes', x=0.01, ha='left', fontweight='bold'); fig.tight_layout(); save(fig, 'Fig13_eruption_outcomes')

# ---------- Fig 14 cumulative eruption by supplement use
fig, axs = plt.subplots(1, 2, figsize=(10, 3.7), sharey=True)
for ax, g, n in [(axs[0], 'vitD_any', 'vitamin D'), (axs[1], 'calcium_any', 'calcium')]:
    for val, lab_, c in [(0, f'No {n}', '#9a9993'), (1, f'Used {n}', BLUE)]:
        s = S[S[g] == val]; cum = [((s.first_tooth <= a) & (s.teething == 1)).sum() / len(s) * 100 for a in ages]
        ax.step(ages, cum, where='post', color=c, lw=2, label=f'{lab_} (n={len(s)})')
    ax.set(xlabel='Age (months)', title=f"{'A' if g == 'vitD_any' else 'B'}. Maternal {n} supplementation in pregnancy"); ax.legend(loc='upper left', fontsize=8)
    r = R[(R.objective == 2) & R.analysis.str.startswith('Main') & (R.model == 'aft') & (R.term == g)].iloc[0]
    ax.text(0.97, 0.05, f"adjusted time ratio {r.est:.3f} ({r.lo:.3f}–{r.hi:.3f}), p{fp(r.p)}", transform=ax.transAxes, ha='right', fontsize=7.5, color=INK2)
axs[0].set_ylabel('% with ≥1 erupted tooth'); axs[0].set_ylim(0, 100)
fig.suptitle('Figure 14. Cumulative eruption of the first primary tooth by maternal supplement use', x=0.01, ha='left', fontweight='bold'); fig.tight_layout(); save(fig, 'Fig14_cumulative_by_supplement')

# ---------- generic forest
def ticks(ax, log):
    lo, hi = ax.get_xlim()
    if log:
        c = [0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1.0, 1.05, 1.1, 1.2, 1.3, 1.5, 2.0, 3.0]
    else:
        c = list(np.round(np.arange(-3, 3.01, 0.25), 2))
    t = [v for v in c if lo <= v <= hi]
    tr = np.log if log else (lambda z: z)
    span = tr(hi) - tr(lo); ref = 1.0 if log else 0.0
    keep = [ref] if ref in t else []
    for v in sorted(t, key=lambda z: abs(tr(z) - tr(ref))):
        if all(abs(tr(v) - tr(k)) >= span / 7 for k in keep): keep.append(v)
    t = sorted(keep)
    ax.set_xticks(t); ax.set_xticklabels([f'{v:.2f}' for v in t])
def forest(ax, rows, xlabel, log=True, show_labels=True, title=''):
    y = np.arange(len(rows))[::-1]
    for yi, r in zip(y, rows):
        if r.get('header'):
            continue
        c = r['color']; ax.plot([r['lo'], r['hi']], [yi, yi], color=c, lw=1.6); ax.plot(r['est'], yi, 'o', ms=5.5, color=c, mec='white')
        ci = f"({r['lo']:.2f}–{r['hi']:.2f})" if log else f"({r['lo']:.2f} to {r['hi']:.2f})"
        ax.text(1.02, yi, f"{r['est']:.2f} {ci} p{fp(r['p'])}", transform=ax.get_yaxis_transform(), va='center', fontsize=7)
    ax.set_yticks(y, [(r['label'] if show_labels else '') for r in rows], fontsize=7.8)
    for tl, r in zip(ax.get_yticklabels(), rows):
        if r.get('header'): tl.set_fontweight('bold'); tl.set_color(BLK.get(r['label'], INK))
    ax.axvline(1 if log else 0, color=INK2, lw=0.8)
    if log: ax.set_xscale('log'); ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ticks(ax, log); ax.set_xlabel(xlabel); ax.grid(axis='y', visible=False); ax.set_title(title, loc='left')
def rows_for(obj, model, analysis_prefix, block_headers=True):
    x = R[(R.objective == obj) & (R.model == model) & R.analysis.str.startswith(analysis_prefix)]
    rows = []
    for blk in ['Maternal', 'Perinatal', 'Postnatal']:
        xb = x[x.analysis.str.contains(blk)]
        if not len(xb): continue
        if block_headers: rows.append(dict(label=blk, header=True))
        for _, r in xb.iterrows(): rows.append(dict(label=r.label, est=r.est, lo=r.lo, hi=r.hi, p=r.p, color=BLK[blk]))
    return rows

# ---------- Fig 15 Obj2 main forest (3 models)
fig, axs = plt.subplots(1, 3, figsize=(14, 3.6))
for ax, mdl, xl, lg, tt in [(axs[0], 'ols', 'β, months (negative = earlier)', False, 'A. Linear regression (erupted children)'),
                            (axs[1], 'aft', 'Time ratio (<1 = earlier)', True, 'B. Weibull AFT, interval-censored'),
                            (axs[2], 'cox', 'Hazard ratio (>1 = earlier)', True, 'C. Cox model (censored at 12 m)')]:
    x = R[(R.objective == 2) & R.analysis.str.startswith('Main') & (R.model == mdl)]
    rows = [dict(label=r.label.replace(' in pregnancy', ''), est=r.est, lo=r.lo, hi=r.hi, p=r.p, color=BLUE) for _, r in x.iterrows()]
    forest(ax, rows, xl, log=lg, show_labels=(mdl == 'ols'), title=tt)
fig.suptitle('Figure 15. Objective 2 – Maternal supplement use in pregnancy and age at first primary tooth (supplements mutually adjusted + confounders, MI)', x=0.01, ha='left', fontweight='bold')
fig.tight_layout(); fig.subplots_adjust(wspace=0.55); save(fig, 'Fig15_obj2_forest')

# ---------- Fig 16 Obj2 duration / timing / sensitivity
x = R[(R.objective == 2) & (R.model == 'ols') & R.analysis.str.match(r'(Duration|Timing|Regular|Crude|Complete|\+ gest)')]
order = ['Crude (single supplement)', 'Complete-case', '+ gestational age and birth weight (direct effect)', 'Duration: per 3 months of use', 'Timing: use in 2nd–3rd trimester', 'Regular use (≥4 times/week)']
rows = []
for a in order:
    xa = x[x.analysis == a]
    if not len(xa): continue
    rows.append(dict(label=a, header=True))
    for _, r in xa.iterrows(): rows.append(dict(label='   ' + r.label.replace(' in pregnancy', ''), est=r.est, lo=r.lo, hi=r.hi, p=r.p, color=BLUE))
fig, ax = plt.subplots(figsize=(8.5, 8))
forest(ax, rows, 'β, months difference in age at first tooth (negative = earlier)', log=False)
ax.set_title('Figure 16. Objective 2 – crude, complete-case, direct-effect, duration, timing and regular-use analyses (linear model)', loc='left', fontsize=9)
save(fig, 'Fig16_obj2_sensitivity')

# ---------- Fig 17 Obj4 forest
fig, axs = plt.subplots(1, 2, figsize=(13, 9.5))
forest(axs[0], rows_for(4, 'ols', 'Hierarchical'), 'β, months (negative = earlier eruption)', log=False, title='A. Linear regression (erupted children)')
forest(axs[1], rows_for(4, 'aft', 'Hierarchical'), 'Time ratio (<1 = earlier eruption)', log=True, show_labels=False, title='B. Weibull AFT, interval-censored')
fig.suptitle('Figure 17. Objective 4 – Maternal, perinatal and postnatal factors and age at first primary tooth (hierarchical models, MI)', x=0.01, ha='left', fontweight='bold')
fig.tight_layout(); fig.subplots_adjust(wspace=0.45); save(fig, 'Fig17_obj4_forest')

# ---------- Fig 18 Obj3 forest
fig, axs = plt.subplots(1, 3, figsize=(17, 9.5))
forest(axs[0], rows_for(3, 'nb', 'Hierarchical'), 'IRR, teeth at 12 months', log=True, title='A. Number of teeth at 12 months (NB)')
forest(axs[1], rows_for(3, 'mixed', 'Hierarchical'), 'β, teeth (12/24/36 m pooled)', log=False, show_labels=False, title='B. Linear mixed model, 12–36 months')
forest(axs[2], rows_for(3, 'logit', 'Hierarchical'), 'OR, full dentition (20) at 24 m', log=True, show_labels=False, title='C. Complete primary dentition at 24 months')
fig.suptitle('Figure 18. Objective 3 – Maternal, perinatal and postnatal factors and number of erupted primary teeth (hierarchical models, MI)', x=0.01, ha='left', fontweight='bold')
fig.tight_layout(); fig.subplots_adjust(wspace=0.5); save(fig, 'Fig18_obj3_forest')

# ---------- Fig 19 tooth count trajectories by sex and by preterm
fig, axs = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
for ax, var, groups, tt in [(axs[0], 'sex_male', [(0, 'Girls', ORANGE), (1, 'Boys', BLUE)], 'A. By sex'), (axs[1], 'preterm', [(0, 'Term', BLUE), (1, 'Preterm (<37 wk)', ORANGE)], 'B. By gestational age')]:
    for val, lab_, c in groups:
        m = [E[E[var] == val][f'teeth{a}'].mean() for a in (12, 24, 36)]; s = [1.96 * E[E[var] == val][f'teeth{a}'].sem() for a in (12, 24, 36)]
        ax.errorbar([12, 24, 36], m, yerr=s, color=c, marker='o', lw=2, capsize=3, label=lab_, mec='white')
    ax.set(xlabel='Age (months)', title=tt); ax.set_xticks([12, 24, 36]); ax.legend(fontsize=8, loc='lower right')
axs[0].set_ylabel('Mean number of teeth (95% CI)')
fig.suptitle('Figure 19. Mean number of erupted primary teeth at 12, 24 and 36 months', x=0.01, ha='left', fontweight='bold'); fig.tight_layout(); save(fig, 'Fig19_teeth_trajectory')
print(sorted(os.listdir('fig')))
