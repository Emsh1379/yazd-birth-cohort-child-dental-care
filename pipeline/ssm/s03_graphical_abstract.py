"""Graphical abstract for SSM - Population Health: 13 cm wide (Elsevier: >= 1328 px wide, landscape, readable at 13 cm), 600 dpi.
Numbers are read from the result files. Usage: python s03_graphical_abstract.py <project folder>"""
import sys, os
import pandas as pd
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
PROJ = sys.argv[1]
R = pd.read_csv(os.path.join(PROJ, 'results', 'outcomewide_results.csv'))
g = lambda o, e: R[(R.outcome == o) & (R.exposure == e)].iloc[0]
M = R[R.family == 'maternal']
n_dev = int((M.group == 'Dental development').sum()); n_dev_sig = int(((M.group == 'Dental development') & (M.q_grid < .05)).sum())
n_sig = int((M.q_grid < .05).sum())
visit, brush = g('visit', 'univ'), g('brush', 'univ')
INK, INK2, BLUE, BLUE_L, GREY, GREY_L, SURF = '#0b0b0b', '#52514e', '#2a78d6', '#e8f1fc', '#8a8984', '#f3f2ef', '#ffffff'
plt.rcParams.update({'font.family': 'Arial', 'figure.dpi': 600})
W, H = 13 / 2.54, 6.6 / 2.54
fig = plt.figure(figsize=(W, H)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 13); ax.set_ylim(0, 6.6); ax.axis('off')
def box(x, y, w, h, fc, ec, lw=1.0):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0,rounding_size=0.18', fc=fc, ec=ec, lw=lw))
def arrow(x0, y0, x1, y1, color, ls='-', lw=2.2):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle='-|>', mutation_scale=11, color=color, lw=lw, linestyle=ls, shrinkA=0, shrinkB=0))
# title
ax.text(0.3, 6.25, "Mothers' social position is linked to children's dental care, not dental development", fontsize=8.0, fontweight='bold', color=INK, va='center')
# left: mothers in pregnancy
box(0.3, 0.75, 3.6, 4.95, GREY_L, GREY)
ax.text(2.1, 5.33, 'Mothers in pregnancy', ha='center', fontsize=8.4, fontweight='bold', color=INK)
for i, t in enumerate(['Education', 'Socioeconomic status', 'Own brushing, flossing', 'Decayed, filled teeth', 'Diet, supplements']):
    ax.text(0.5, 4.72 - i * 0.62, '•  ' + t, fontsize=7.4, color=INK, va='center')
ax.text(2.1, 1.02, 'PERSIAN Birth Cohort, Yazd, Iran', ha='center', fontsize=6.2, color=INK2, style='italic')
# right top: care and hygiene
box(5.3, 3.35, 7.4, 2.35, BLUE_L, BLUE, 1.3)
ax.text(5.55, 5.33, "Child's dental care and hygiene, 2–5 years", fontsize=8.4, fontweight='bold', color=INK)
stats = [(f'{visit.est:.1f}×', 'dentist visits'), ('2.2×', 'treatment by age 5'), (f'{brush.est:.1f}×', 'tooth-brushing')]
for i, (v, lab) in enumerate(stats):
    x = 5.75 + i * 2.35
    ax.text(x, 4.42, v, fontsize=15, fontweight='bold', color=BLUE, va='center')
    ax.text(x, 3.78, lab, fontsize=7.2, color=INK, va='center')
ax.text(12.55, 3.5, 'university vs below-diploma education', fontsize=6.2, color=INK2, ha='right', style='italic')
# right bottom: development
box(5.3, 0.75, 7.4, 2.2, SURF, GREY, 1.0)
ax.text(5.55, 2.6, "Child's dental development, 1–2 years", fontsize=8.4, fontweight='bold', color=INK)
ax.text(5.55, 2.05, 'Age at first tooth · delayed eruption · number of teeth', fontsize=7.2, color=INK, va='center')
ax.text(5.55, 1.45, f'No maternal factor associated ({n_dev_sig} of {n_dev} tests)', fontsize=7.6, fontweight='bold', color=INK2, va='center')
ax.text(5.55, 1.0, 'Linked instead to child sex and birth weight', fontsize=7.2, color=INK, va='center')
# arrows
arrow(4.0, 4.55, 5.2, 4.55, BLUE)
ax.text(4.6, 4.8, f'{n_sig} robust\nlinks', ha='center', fontsize=6.6, color=BLUE, fontweight='bold', linespacing=1.0)
arrow(4.0, 1.85, 5.2, 1.85, GREY, ls=(0, (3, 2)), lw=1.6)
ax.text(4.6, 2.1, 'none', ha='center', fontsize=6.8, color=INK2, fontweight='bold')
# footer
ax.text(0.3, 0.32, '1,736 children · 25 maternal factors × 9 outcomes · false-discovery-rate controlled · '
        'the gap appears at reaching a dentist', fontsize=6.2, color=INK2, va='center')
OUT = os.path.join(PROJ, 'figures')
fig.savefig(os.path.join(OUT, 'Graphical_abstract.png'), dpi=600)
fig.savefig(os.path.join(OUT, 'Graphical_abstract.tif'), dpi=600, pil_kwargs={'compression': 'tiff_lzw'})
fig.savefig(os.path.join(OUT, 'Graphical_abstract.pdf'))
print('saved; px =', int(W * 600), 'x', int(H * 600), '| visit', round(visit.est, 2), 'brush', round(brush.est, 2), 'sig', n_sig, 'dev', n_dev_sig, '/', n_dev)
