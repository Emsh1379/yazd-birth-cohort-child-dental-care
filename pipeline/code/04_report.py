"""Write the results report (Word). Usage: python 04_report.py <project folder>"""
import sys, os, json
import pandas as pd
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

PROJ = sys.argv[1]; R_ = os.path.join(PROJ, 'results'); F_ = os.path.join(PROJ, 'figures')
desc = json.load(open(os.path.join(R_, 'descriptives.json')))
ALL = pd.read_csv(os.path.join(R_, 'all_models.csv'))
flow = pd.read_csv(os.path.join(R_, 'flow.csv'), index_col=0).n
G = pd.read_csv(os.path.join(R_, 'count_by_group.csv'))
EV = pd.read_csv(os.path.join(R_, 'evalues.csv'))
combos = pd.read_csv(os.path.join(R_, 'treatment_combinations.csv'))

def m(prefix):
    return ALL[ALL.model.str.startswith(prefix)].set_index('exposure')
def est(prefix, exp, q=True):
    r = m(prefix).loc[exp]
    s = f'{r.est:.2f} ({r.lo:.2f}–{r.hi:.2f})'
    if q and pd.notna(r.q): s += f'; q = {r.q:.3f}'
    return s

doc = Document()
st = doc.styles['Normal']; st.font.name = 'Calibri'; st.font.size = Pt(10.5)
for s in doc.sections: s.left_margin = s.right_margin = Cm(2.2)

def h(t, lvl=1): doc.add_heading(t, lvl)
def p(t, bold_lead=None):
    para = doc.add_paragraph()
    if bold_lead: para.add_run(bold_lead).bold = True
    para.add_run(t); return para
def bullet(t, bold_lead=None):
    para = doc.add_paragraph(style='List Bullet')
    if bold_lead: para.add_run(bold_lead).bold = True
    para.add_run(t)
def table(df, widths=None, fs=8.5):
    t = doc.add_table(rows=1, cols=len(df.columns)); t.style = 'Light Grid Accent 1'
    for i, c in enumerate(df.columns):
        t.rows[0].cells[i].text = str(c)
    for _, r in df.iterrows():
        cells = t.add_row().cells
        for i, v in enumerate(r): cells[i].text = '' if pd.isna(v) else str(v)
    for row in t.rows:
        for i, c in enumerate(row.cells):
            for para in c.paragraphs:
                for run in para.runs: run.font.size = Pt(fs)
            if widths: c.width = Cm(widths[i])
    doc.add_paragraph()

n = desc['n']; dist = {int(float(k)): v for k, v in desc['dist'].items()}
doc.add_heading('Number of dental treatments by age 5 as a caries-experience proxy', 0)
p('Yazd site, PERSIAN Birth Cohort · analysis of 8 November 2026 · supplements the child dental-treatment paper')

# ------------------------------------------------------------------ summary
h('Summary')
p('Child dmft (decayed, missing and filled primary teeth) was never recorded in the cohort exports or questionnaires. '
  'The closest available outcome is the number of treatment types the mother reported at the 5-year visit: filling, '
  'pulp therapy/root canal and extraction (0–3). This is the treated part ("m" and "f") of dmft; untreated decay ("d") is not observed.')
bullet(f'{n} singleton children had a valid 5-year dental answer. {dist.get(0,0)} had no treatment, {dist.get(1,0)} one type, '
       f'{dist.get(2,0)} two and {dist.get(3,0)} all three (mean {desc["mean"]:.2f}).', 'Outcome. ')
bullet(f'University vs below-diploma education: mean ratio {est("Main", "Education: university vs below diploma")}. '
       f'SES: {est("Main", "SES, per quintile higher")} per quintile. Adjusted mean count 0.20 (below diploma), 0.38 (diploma), '
       f'0.47 (university); 0.31 (lowest SES fifth) to 0.54 (highest).', 'Children of more advantaged mothers had more treatment. ')
bullet(f'Reaching a dentist: university RR {est("Hurdle part 1", "Education: university vs below diploma")}; SES RR '
       f'{est("Hurdle part 1", "SES, per quintile higher")}. Once seen, neither changed the amount of treatment '
       f'(MR {est("Hurdle part 2", "Education: university vs below diploma", False)} and {est("Hurdle part 2", "SES, per quintile higher", False)}).',
       'The gap arises at access, not at treatment. ')
bullet(f'More maternal decayed teeth, fewer child treatments (MR {est("Main", "Maternal decayed teeth, per 2")} per 2 teeth); '
       f'higher maternal restorative-care index, more (MR {est("Main", "Maternal restorative care index F/(D+F), per 25 points")} per 25 points). '
       'Both act mainly after the child reaches a dentist. Maternal total DMFT was unrelated because D and F point in opposite directions.',
       "The mother's own care pattern carries over. ")
bullet('Breastfeeding, sweets and formula at 12 months, pacifier, age at first tooth and child brushing at 2–4 years were not associated '
       'with the treatment count. Sweet snacks pointed slightly the "wrong" way (MR 0.89).', 'No biological or dietary risk factor showed up. ')
bullet('The education, SES and maternal-decay results held in negative-binomial, ordinal, complete-case, follow-up-weighted and '
       'centre-adjusted models. The SES trend weakened after centre adjustment (MR 1.12, q = 0.22).', 'Robust. ')
p('Interpretation: like the yes/no outcome in the current paper, the treatment count measures care received rather than disease. '
  'Counting treatment types adds little: among children who reached a dentist, the count did not differ by education or SES. '
  'This proxy cannot replace dmft; it confirms an inverse-care pattern.', 'Bottom line. ')

# ------------------------------------------------------------------ data and outcome
h('Data and outcome')
p('Data were rebuilt from the raw cohort exports (identifiers removed on reading). The flow matches the earlier paper exactly.')
table(pd.DataFrame({'Step': flow.index, 'n': flow.values}), [10, 3])
p('Outcome. Q15 of the 5-year form asks whether the child ever visited a dentist for a dental problem. Q16 (tick boxes, asked only if Q15 = yes) '
  'lists extraction, filling, root canal/pulp therapy, dental groove and fissure sealant. The outcome is the number of the three caries-related treatments '
  'ticked (0–3). Children who never visited score 0. Sealants (n = 5) are preventive and were not counted.')
cm = combos.copy(); cm['%'] = (100 * cm.n / cm.n.sum()).round(1)
p('Treatment combinations among treated children:')
table(cm.rename(columns={'combination': 'Treatments'}), [7, 2, 2])
g = G.copy()
g = g[['group', 'n', 'visit_%', 'any_tx_%', 'pulp_or_ext_%', 'mean_count', 'count_0_%', 'count_1_%', 'count_2_%', 'count_3_%']].round(1)
g.columns = ['Group', 'n', 'Visited %', 'Any tx %', 'Pulp/ext %', 'Mean count', '0 %', '1 %', '2 %', '3 %']
p('Distribution by maternal education, SES and child sex:')
table(g, fs=8)
doc.add_picture(os.path.join(F_, 'Fig1_count_distribution.png'), width=Cm(16.5))
p('Figure 1. Number of treatment types by maternal education and SES quintile.').italic = True

# ------------------------------------------------------------------ methods
h('Methods')
for t in [
    'Main model: Poisson regression with log link and robust standard errors, giving mean ratios (MR) of the treatment count. '
    f'The count was moderately over-dispersed (Pearson dispersion {desc["pearson_dispersion_null"]:.2f}), which robust errors handle; negative binomial was a sensitivity model.',
    'Confounder sets as in the current paper (DAG-based): SES and education adjusted for maternal age; maternal oral-health and pregnancy exposures for age, SES, '
    'education and gravidity; birth factors additionally for tobacco, diabetes and BMI; infant feeding for these plus maternal DMFT, child sex and employment; '
    'child brushing for these plus maternal brushing.',
    'Hurdle decomposition: (1) reaching a dentist for a dental problem (modified Poisson, RR, all children); (2) treatment count among children who reached a dentist (Poisson MR).',
    'Missing covariates: chained-equation imputation with predictive mean matching (20 sets; outcomes used as predictors, not imputed), pooled with Rubin\'s rules.',
    'Multiplicity: Benjamini–Hochberg false-discovery rate across 28 primary exposures. The diploma contrast, highest-vs-lowest SES, the 12-month sleep item and brushing at 5 years '
    '(same form as the outcome) were reported but not in the FDR family.',
    'Sensitivity: negative binomial; ordinal logistic (proportional odds; OR); complete cases; additional adjustment for recruitment centre and rural life; '
    'inverse-probability-of-follow-up weights (valid 5-year answer among 1,939 singleton births, modelled on maternal age, education, SES, gravidity, D, F, centre, '
    'employment, brushing, child sex and birth weight; weights 0.70–1.48). E-values for the main findings.',
    'The 12-month "falls asleep with bottle/breast/juice" item is analysed as exploratory: its answer labels are not in the exports or the questionnaire files, '
    'so codes 1–3 vs 4–5 were compared without knowing what they mean. It needs the cohort codebook before it can be interpreted.']:
    bullet(t)

# ------------------------------------------------------------------ main results
h('Results')
h('Main model', 2)
M_ = m('Main').reset_index()
tb = pd.DataFrame({'Domain': M_.domain, 'Exposure': M_.exposure,
                   'MR (95% CI)': M_.apply(lambda r: f'{r.est:.2f} ({r.lo:.2f}–{r.hi:.2f})', axis=1),
                   'p': M_.p.map(lambda v: f'{v:.3f}'), 'q (FDR)': M_.q.map(lambda v: '' if pd.isna(v) else f'{v:.3f}')})
table(tb, [3.2, 7.5, 3.2, 1.4, 1.6], fs=8)
doc.add_picture(os.path.join(F_, 'Fig2_forest_mean_ratio.png'), width=Cm(15))
p('Figure 2. Adjusted mean ratios of the treatment count. Filled markers: FDR q < 0.10.').italic = True

h('Where the gap arises', 2)
keys = ['Education: university vs below diploma', 'SES, per quintile higher', 'Maternal decayed teeth, per 2',
        'Maternal restorative care index F/(D+F), per 25 points', 'Maternal brushing >=2/day', 'Multiparity (gravidity >=2)', 'Birth weight, per 500 g']
rows = []
for k in keys:
    rows.append({'Exposure': k, 'Count, all (MR)': est('Main', k), 'Reached a dentist (RR)': est('Hurdle part 1', k),
                 'Count once seen (MR)': est('Hurdle part 2', k, False)})
table(pd.DataFrame(rows), [5, 4, 4, 3.5], fs=8)
p('Education, SES and multiparity act at reaching a dentist. Once a child is seen, about four in five are treated, '
  f'and the number of treatments (mean {desc["mean_among_visitors"]:.2f} among {desc["n_visitors"]} visitors) does not depend on education or SES. '
  'Maternal decayed teeth and the restorative-care index act mainly after the visit: children of mothers whose own decay was left untreated '
  'received less treatment once seen.')
doc.add_picture(os.path.join(F_, 'Fig3_hurdle_decomposition.png'), width=Cm(16.5))
p('Figure 3. Each exposure split into its association with reaching a dentist and with the amount of treatment once seen.').italic = True

h('Sensitivity analyses', 2)
mods = [('Main', 'Main (Poisson)'), ('Crude', 'Crude'), ('Any treatment', 'Any treatment (RR)'), ('Sensitivity: negative', 'Neg. binomial'),
        ('Sensitivity: ordinal', 'Ordinal (OR)'), ('Sensitivity: complete', 'Complete cases'), ('Sensitivity: + centre', '+ Centre, rural'),
        ('Sensitivity: inverse', 'IPW follow-up')]
rows = []
for pre, lab in mods:
    S = m(pre)
    rows.append({'Model': lab, **{k.split(',')[0].replace('Education: university vs below diploma', 'University vs <diploma')
                                  .replace('Maternal restorative care index F/(D+F)', 'Care index'): f'{S.loc[k].est:.2f} ({S.loc[k].lo:.2f}–{S.loc[k].hi:.2f})'
                                  for k in keys[:4]}})
table(pd.DataFrame(rows), fs=8)
p('E-values (strength of an unmeasured confounder needed to explain away the estimate / its confidence limit):')
ev = EV.copy(); ev = ev.round(2)
table(ev.rename(columns={'exposure': 'Exposure', 'MR': 'MR', 'E_value': 'E-value', 'E_value_CI': 'E-value (CI)'}), [7, 2, 2.5, 2.5])

# ------------------------------------------------------------------ limitations
h('Limitations')
for t in [
    'Not dmft. The outcome counts kinds of treatment, not teeth; a child with eight filled teeth and one with one filled tooth both score 1. '
    'Untreated decay is invisible, and it is likely concentrated in the children who never reached a dentist (the earlier bias analysis estimated true caries prevalence near 61%).',
    'Access bias. Treatment requires a dentist visit, which follows maternal education and SES. Risk factors for disease and for care-seeking cannot be separated with this outcome.',
    'Parent report. Treatments were reported by the mother and recorded by the oral-health practitioner; recall and labelling (for example, filling vs pulp therapy) may differ by education.',
    'Missing data. Child brushing at 3–4 years and breastfeeding duration were missing for 30–53% of children (imputed).',
    'Attrition. 870 of 1,939 singleton births had a valid 5-year answer; weighting for follow-up did not change the results.']:
    bullet(t)

h('Recommended next step')
p('Ask the cohort data center whether the oral-health practitioner\'s examination of the child at 3–5 years was stored in a separate table '
  '(tooth-level decayed, missing and filled codes, or dmft totals). With those, untreated caries can be measured directly. '
  'The code here is written so the same models can be re-run on dmft as soon as it arrives (replace ntx5 in 01_build.py).')

h('Files')
for t in ['code/01_build.py – rebuilds the analytic dataset from the raw exports',
          'code/02_analysis.py – all models (imputed sets cached in data/imputed_sets.pkl)',
          'code/03_figures.py, code/04_report.py – figures and this report',
          'results/all_models.csv – every estimate from every model; log_analysis.txt – full output',
          'data/ – participant-level de-identified data; keep local, do not share']:
    bullet(t)

doc.save(os.path.join(PROJ, 'Child_treatment_count_report.docx'))
print('report written')
