import pandas as pd, numpy as np, json, pickle, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from PIL import Image
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.edgecolor': '#555', 'axes.linewidth': 0.6})
INK, MUTED, GRID = '#1f1f1f', '#6b6b6b', '#e4e4e4'
COL = {'Logistic regression': '#2a6fb0', 'Elastic-net logistic': '#7fb2e0', 'Random forest': '#3f9a5b', 'XGBoost': '#d1792b'}
def save(fig, n):
    fig.savefig(f'fig/{n}.png', dpi=1000, bbox_inches='tight', facecolor='white')
    Image.open(f'fig/{n}.png').convert('RGB').save(f'fig/{n}.tif', compression='tiff_lzw', dpi=(1000, 1000)); plt.close(fig)
d = pd.read_csv('out/jebdp_analytic.csv'); S = d[d.D.notna()].copy()
# ---------- Fig 1: need and use
fig, ax = plt.subplots(1, 2, figsize=(7.0, 2.9), gridspec_kw={'width_ratios': [1.25, 1]})
items = [('Untreated caries\n(D ≥ 1)', S.untreated.mean()), ('High treatment need\n(D ≥ 4)', S.highneed.mean()), ('Gum bleeding\non brushing', S.bleed.mean()),
         ('Visited a dentist\nin pregnancy', S.visit_preg.mean()), ('Received a filling\nin pregnancy', S.tx_fill_preg.mean()), ('Had an extraction\nin pregnancy', S.tx_ext_preg.mean())]
y = np.arange(len(items))[::-1]; cols = ['#b5452c', '#b5452c', '#b5452c', '#2a6fb0', '#2a6fb0', '#2a6fb0']
ax[0].barh(y, [100 * v for _, v in items], color=cols, height=0.62)
for yy, (_, v) in zip(y, items): ax[0].text(100 * v + 1.5, yy, f'{100 * v:.1f}%', va='center', fontsize=7.5, color=INK)
ax[0].set_yticks(y); ax[0].set_yticklabels([t for t, _ in items], fontsize=7.3); ax[0].set_xlim(0, 85); ax[0].set_xlabel('Women, %')
ax[0].set_title('A  Need (red) and use of dental care (blue)', loc='left', fontsize=8, weight='bold')
S['dcat'] = pd.cut(S.D, [-1, 0, 3, 40], labels=['0', '1–3', '≥4'])
g1 = S.groupby('dcat').visit_preg.agg(['mean', 'count']); g2 = S.groupby('bleed').visit_preg.agg(['mean', 'count'])
labs = ['0\ndecayed', '1–3\ndecayed', '≥4\ndecayed', 'No gum\nbleeding', 'Gum\nbleeding']
vals = list(g1['mean']) + list(g2['mean']); ns = list(g1['count']) + list(g2['count'])
x = [0, 1, 2, 3.6, 4.6]
for xi, v, n in zip(x, vals, ns):
    se = np.sqrt(v * (1 - v) / n); ax[1].bar(xi, 100 * v, color='#2a6fb0' if xi < 3 else '#6c9bc9', width=0.7)
    ax[1].errorbar(xi, 100 * v, yerr=196 * se, color=INK, lw=0.8, capsize=2)
ax[1].set_xticks(x); ax[1].set_xticklabels(labs, rotation=0, fontsize=6.0); ax[1].set_ylim(0, 30); ax[1].set_ylabel('Visited a dentist in pregnancy, %')
ax[1].set_title('B  Dental visits by need and symptoms', loc='left', fontsize=8, weight='bold')
for a in ax: a.xaxis.grid(False); a.yaxis.grid(True, color=GRID, lw=0.5) if a is ax[1] else None
fig.tight_layout(); save(fig, 'Fig1_need_use')
# ---------- Fig 2: social gradient by SES quintile
A = json.load(open('out/assoc_K3.json'))['gradients']
fig, ax = plt.subplots(figsize=(4.6, 3.1))
spec = [('highneed', 'High treatment need (D ≥ 4)', '#b5452c', 'o'), ('untreated', 'Untreated caries (D ≥ 1)', '#e08a6f', 's'), ('bleed', 'Gum bleeding', '#8a5fb5', 'D'),
        ('fl_daily', 'Daily flossing', '#3f9a5b', '^'), ('visit_preg', 'Visited a dentist in pregnancy', '#2a6fb0', 'v')]
for k, lab, c, m in spec:
    v = A[k]['pct_by_ses']; xs = [float(i) for i in v]; ys = [v[i] for i in v]
    ax.plot(xs, ys, color=c, marker=m, ms=4.5, lw=1.6, mec='white', mew=0.6, label=lab)
ax.set_xticks([1, 2, 3, 4, 5]); ax.set_xticklabels(['Q1\nlowest', 'Q2', 'Q3', 'Q4', 'Q5\nhighest']); ax.set_xlabel('Socioeconomic status quintile'); ax.set_ylabel('Women, %')
ax.set_ylim(0, 90); ax.yaxis.grid(True, color=GRID, lw=0.5); ax.set_axisbelow(True)
ax.legend(frameon=False, fontsize=6.8, loc='upper left', bbox_to_anchor=(1.0, 1.0))
save(fig, 'Fig2_social_gradient')
# ---------- Fig 3: discrimination of screening models
R = json.load(open('out/ml_results.json')); E = json.load(open('out/ml_extra.json'))
fig, axs = plt.subplots(1, 2, figsize=(7.0, 3.0), sharey=True)
models = ['Logistic regression', 'Elastic-net logistic', 'Random forest', 'XGBoost']
for ax, outc, title in [(axs[0], 'untreated', 'A  Untreated caries (D ≥ 1)'), (axs[1], 'highneed', 'B  High treatment need (D ≥ 4)')]:
    for j, m in enumerate(models):
        for s_i, (st, mk) in enumerate([('brief', 'o'), ('extended', 's')]):
            per = R[f'{outc}|{st}|{m}|LOCO']['per_center']; vals = [v[0] for v in per.values()]
            yy = j * 1.0 + (0.18 if st == 'brief' else -0.18)
            ax.plot(vals, [yy] * 4, mk, ms=3, color=COL[m], alpha=0.45, mec='none')
            ax.plot(np.mean(vals), yy, mk, ms=6, color=COL[m], mec=INK, mew=0.5)
        cv = R[f'{outc}|brief|{m}|CV5x3'][0]; ax.plot(cv, j - 0.42, '*', ms=7, color=COL[m], mec=INK, mew=0.4)
    ax.axvline(0.5, color='#555', lw=0.7); ax.set_xlim(0.4, 0.8); ax.set_title(title, loc='left', fontsize=8, weight='bold'); ax.set_xlabel('AUC')
    ax.xaxis.grid(True, color=GRID, lw=0.5); ax.set_axisbelow(True)
axs[0].set_yticks(range(4)); axs[0].set_yticklabels(models); axs[0].set_ylim(-0.7, 3.7)
from matplotlib.lines import Line2D
h = [Line2D([], [], marker='o', ls='', color='#777', mec=INK, mew=0.5, ms=6, label='New site, brief questions (mean of 4)'),
     Line2D([], [], marker='s', ls='', color='#777', mec=INK, mew=0.5, ms=6, label='New site, + SES, diet and water (mean of 4)'),
     Line2D([], [], marker='o', ls='', color='#777', alpha=0.45, ms=3, label='Individual held-out sites'),
     Line2D([], [], marker='*', ls='', color='#777', mec=INK, ms=8, label='Internal 5-fold cross-validation')]
fig.legend(handles=h, loc='lower center', ncol=4, frameon=False, fontsize=6.5, bbox_to_anchor=(0.5, -0.06))
fig.tight_layout(rect=(0, 0.06, 1, 1)); save(fig, 'Fig3_discrimination')
# ---------- Fig 4: decision curves
fig, axs = plt.subplots(1, 2, figsize=(7.0, 2.9))
for ax, outc, title in [(axs[0], 'untreated', 'A  Untreated caries (prevalence 71%)'), (axs[1], 'highneed', 'B  High treatment need (prevalence 24%)')]:
    dc = E[outc]['decision_curve']; t = dc['thresholds']
    ax.plot(t, dc['treat_all'], color='#b5452c', lw=1.8, label='Examine and refer all')
    ax.plot(t, [0] * len(t), color='#555', lw=0.9, label='Refer none')
    ax.plot(t, dc[f'{outc}|brief|Logistic regression|LOCO'], color=COL['Logistic regression'], lw=1.5, label='Logistic regression, new site')
    ax.plot(t, dc[f'{outc}|brief|XGBoost|LOCO'], color=COL['XGBoost'], lw=1.5, label='XGBoost, new site')
    lo = min(-0.05, min(dc['treat_all']) * 0); ax.set_ylim(-0.05, max(dc['treat_all']) * 1.08); ax.set_xlim(t[0], t[-1])
    ax.set_xlabel('Threshold probability for referral'); ax.set_ylabel('Net benefit'); ax.set_title(title, loc='left', fontsize=8, weight='bold')
    ax.yaxis.grid(True, color=GRID, lw=0.5); ax.set_axisbelow(True)
axs[1].legend(frameon=False, fontsize=6.3, loc='upper right')
fig.tight_layout(); save(fig, 'Fig4_decision_curves')
# ---------- Fig 5: SHAP (high need, XGBoost + center)
import shap
sv = np.load('out/shapB_highneed.npy'); X = pd.read_csv('out/shapB_X_highneed.csv')
nice = {'age': 'Age', 'educ3': 'Education level', 'employed': 'Employed', 'grav': 'Gravidity', 'rural': 'Rural-life history', 'bmi': 'Body mass index', 'diabetes': 'Diabetes',
        'nausea': 'Severe nausea', 'brush3': 'Brushing frequency', 'floss3': 'Flossing frequency', 'bleed4': 'Gum bleeding (self-report)', 'dentures': 'Dentures',
        'hookah': 'Hookah use', 'snack3': 'Snacks/day', 'tea_gl': 'Tea, glasses/day', 'ssb_gl': 'Sugar-sweetened beverages', 'dentvisit': 'Dental visit this pregnancy',
        'c_2': 'Recruitment center 2', 'c_3': 'Recruitment center 3', 'c_4': 'Recruitment center 4'}
X.columns = [nice.get(c, c) for c in X.columns]
plt.figure(figsize=(5.2, 3.8)); shap.summary_plot(sv, X, max_display=12, show=False, plot_size=None, color_bar_label='Predictor value')
f = plt.gcf(); f.set_size_inches(5.6, 3.9)
for a in f.axes: a.tick_params(labelsize=7)
f.axes[-1].set_ylabel('Predictor value', fontsize=7)
f.axes[0].set_xlabel('SHAP value (impact on log-odds of high treatment need)', fontsize=7.5)
save(f, 'Fig5_shap')
# ---------- Fig S1: LCA profiles
P = pd.read_csv('out/lca_profiles.csv')
cats = [('brush3=2', 'Brushing ≥2/day'), ('floss3=2', 'Daily flossing'), ('sugar3=2', 'Sugar intake, top tertile'), ('snack3=2', '≥2 snacks/day'), ('tea3=2', 'Tea >2 glasses/day'),
        ('ssb3=2', 'Sugary drinks, top tertile'), ('hookah=1', 'Hookah use')]
fig, ax = plt.subplots(figsize=(6.4, 2.8)); w = 0.26
names = [f'Profile {i + 1} ({100 * P.loc[i, "size"]:.0f}%)' for i in range(len(P))]
for i in range(len(P)):
    ax.bar(np.arange(len(cats)) + (i - 1) * w, [100 * P.loc[i, c] for c, _ in cats], w, label=names[i], color=['#3f9a5b', '#d6a33a', '#b5452c'][i])
ax.set_xticks(range(len(cats))); ax.set_xticklabels([l for _, l in cats], fontsize=6.8); ax.set_ylabel('Probability, %'); ax.legend(frameon=False, fontsize=7)
ax.yaxis.grid(True, color=GRID, lw=0.5); ax.set_axisbelow(True); save(fig, 'FigS1_lca_profiles')
print('ok')
