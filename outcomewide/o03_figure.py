"""Figure 2 (new): maternal factors x child oral-health outcomes map. Usage: python o03_figure.py <project folder>"""
import sys, os
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
PROJ = sys.argv[1]; R = pd.read_csv(os.path.join(PROJ, 'results', 'outcomewide_results.csv')); F_ = os.path.join(PROJ, 'figures')
INK, INK2 = '#0b0b0b', '#52514e'
plt.rcParams.update({'font.family': 'Arial', 'font.size': 7, 'figure.dpi': 600})
cmap = LinearSegmentedColormap.from_list('div', ['#184f95', '#6da7ec', '#f0efec', '#ec8a89', '#b3302f'])
OUT = [('treat', 'Any\ntreatment'), ('pulp', 'Pulp therapy/\nextraction'), ('visit', 'Dental\nvisit'), ('brush', 'Tooth-\nbrushing'),
       ('floss', 'Flossing'), ('first', 'First tooth,\nmonths'), ('delayed', 'Delayed\neruption'), ('teeth12', 'Teeth at\n12 months'),
       ('full24', '20 teeth by\n24 months')]
GROUPS = [('Dental care', 0, 3), ('Oral hygiene', 3, 5), ('Dental development', 5, 9)]
order = R.drop_duplicates('exposure')[['exposure', 'exposure_label', 'domain']].reset_index(drop=True)
# row positions with a gap between domains
ys, y, prev, dom_pos = [], 0.0, None, []
for _, r in order.iterrows():
    if r.domain != prev:
        if prev is not None: y += 0.6
        dom_pos.append((r.domain, y)); prev = r.domain
    ys.append(y); y += 1
ys = np.array(ys)
fig, ax = plt.subplots(figsize=(7.0, 8.6))
for j, (ok, _) in enumerate(OUT):
    for i, (_, r) in enumerate(order.iterrows()):
        c = R[(R.outcome == ok) & (R.exposure == r.exposure)]
        if c.empty:
            ax.add_patch(plt.Rectangle((j, ys[i]), 1, 1, color='#ffffff', ec='#e4e3df', lw=0.4)); ax.text(j + .5, ys[i] + .5, '–', ha='center', va='center', color=INK2); continue
        c = c.iloc[0]; z = np.clip(c.z, -4, 4)
        ax.add_patch(plt.Rectangle((j, ys[i]), 1, 1, color=cmap((z + 4) / 8), ec='#ffffff', lw=0.8))
        sig = (c.q_grid < 0.05) if c.family == 'maternal' else (c.p < 0.05)
        txt = (f'{c.est:+.2f}' if ok == 'first' else f'{c.est:.2f}') + ('*' if sig else '')
        ax.text(j + .5, ys[i] + .5, txt, ha='center', va='center', fontsize=6.3, color='#ffffff' if abs(z) > 2.6 else INK,
                fontweight='bold' if sig else 'normal')
ax.set_xlim(0, len(OUT)); ax.set_ylim(ys.max() + 1, -1.0)
ax.set_yticks(ys + .5); ax.set_yticklabels(order.exposure_label, fontsize=6.6, color=INK)
for dom, yy in dom_pos: ax.text(-0.08, yy - 0.12, dom, transform=ax.get_yaxis_transform(), ha='right', va='bottom', fontsize=6.8, fontweight='bold', color=INK)
ax.set_xticks(np.arange(len(OUT)) + .5); ax.set_xticklabels([o[1] for o in OUT], fontsize=6.2, color=INK); ax.xaxis.tick_top()
from matplotlib.lines import Line2D
import matplotlib.transforms as mtrans
tr = mtrans.offset_copy(ax.get_xaxis_transform(), fig=fig, y=24, units='points')     # 24 pt above the column labels
for g, a, b in GROUPS:                                                               # outcome-group labels with a rule underneath
    ax.annotate(g, xy=((a + b) / 2, 1.0), xycoords=('data', 'axes fraction'), xytext=(0, 26), textcoords='offset points',
                ha='center', va='bottom', fontsize=7.2, fontweight='bold', color=INK)
    ax.add_line(Line2D([a + .08, b - .08], [1, 1], transform=tr, color=INK2, lw=0.8, clip_on=False))
for x in (3, 5): ax.axvline(x, color=INK, lw=1.0)
ax.tick_params(length=0)
for s in ax.spines.values(): s.set_visible(False)
cax = fig.add_axes([0.42, 0.035, 0.36, 0.012])
cb = fig.colorbar(plt.cm.ScalarMappable(cmap=cmap, norm=plt.Normalize(-4, 4)), cax=cax, orientation='horizontal')
cb.set_ticks([-4, -2, 0, 2, 4]); cb.ax.tick_params(labelsize=6, length=2); cb.outline.set_visible(False)
cb.set_label('Direction and strength of association (z statistic; blue lower, red higher)', fontsize=6.3, color=INK2)
fig.subplots_adjust(left=0.36, right=0.99, top=0.91, bottom=0.08)
fig.savefig(os.path.join(F_, 'Fig2_outcome_map.png')); fig.savefig(os.path.join(F_, 'Fig2_outcome_map.tif'), pil_kwargs={'compression': 'tiff_lzw'})
print('saved')
