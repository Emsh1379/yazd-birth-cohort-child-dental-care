"""Word report for the eruption / tooth-count analysis. Usage: python e03_report.py <project folder>"""
import sys, os, json
import pandas as pd
from docx import Document
from docx.shared import Pt, Cm
PROJ = sys.argv[1]; R_ = os.path.join(PROJ, 'results')
O = json.load(open(os.path.join(R_, 'eruption_results.json')))
T = pd.read_csv(os.path.join(R_, 'eruption_models.csv'))
doc = Document(); st = doc.styles['Normal']; st.font.name = 'Calibri'; st.font.size = Pt(10.5)
for s in doc.sections: s.left_margin = s.right_margin = Cm(2.2)
f = lambda r: f'{r[0]:.2f} ({r[1]:.2f}–{r[2]:.2f})'
def b(t, lead=None):
    p = doc.add_paragraph(style='List Bullet')
    if lead: p.add_run(lead).bold = True
    p.add_run(t)
def table(df, fs=8.5):
    t = doc.add_table(rows=1, cols=len(df.columns)); t.style = 'Light Grid Accent 1'
    for i, c in enumerate(df.columns): t.rows[0].cells[i].text = str(c)
    for _, r in df.iterrows():
        cells = t.add_row().cells
        for i, v in enumerate(r): cells[i].text = '' if pd.isna(v) else str(v)
    for row in t.rows:
        for c in row.cells:
            for p in c.paragraphs:
                for run in p.runs: run.font.size = Pt(fs)
    doc.add_paragraph()

doc.add_heading('Tooth eruption and tooth counts: can they strengthen the child dental-treatment paper?', 0)
doc.add_paragraph('Yazd site, PERSIAN Birth Cohort · 8 November 2026 · singleton children; data re-derived from the raw cohort exports')
doc.add_heading('Answer', 1)
doc.add_paragraph('Yes, modestly. They cannot replace a caries examination, and tooth loss is too rare to validate the extraction reports. '
                  'But they add two robustness checks that answer likely reviewer questions, using data already collected:')
b(f'Eruption timing is a biological measure of how long teeth have been exposed to caries, and it is unrelated to maternal education or SES. '
  f'If treatment tracked disease, earlier eruption should predict it; it did not (RR {f(O["Age at first tooth, per month later -> Treatment by 5 y"])} '
  'per month later), in any of 24 eruption-outcome tests. This supports the access interpretation.', 'Biology does not predict treatment. ')
b(f'Some mothers reported more than 20 primary teeth (5.3%). Among mothers who never did, the education gap was RR '
  f'{f(O["Accurate reporters only (no impossible count)"])}, as large as in the whole sample. Impossible counts were more common, not less, '
  f'at higher SES (RR {f(O["Impossible count: SES per quintile"])} per quintile), so better recall in advantaged families does not explain the gap.',
  'The education gap is not a reporting artefact. ')
doc.add_paragraph('Recommendation: add both as a short supplementary section (S8) with one table, and one sentence in the Results sensitivity '
                  'paragraph. The figure-and-table limit (7) is already reached, so nothing should go in the main text.')

doc.add_heading('Data', 1)
d = O['desc']
table(pd.DataFrame([[f'{w} months', d[str(w)]['n'], f'{d[str(w)]["median"]:.0f}', '' if d[str(w)]['full20'] is None else f'{d[str(w)]["full20"]:.1f}',
                     d[str(w)]['over20'], d[str(w)]['under20']] for w in (12, 24, 36, 48)],
                   columns=['Form', 'Children with a count', 'Median teeth', 'Exactly 20 (%)', '> 20 (impossible)', '< 20']))
doc.add_paragraph('Age at first tooth: 1,424 children, mean 7.5 months (SD 2.0); 71 had no tooth at the 12-month form. Earlier eruption went with more '
                  f'teeth at 12 months (Spearman ρ = {O["rho_first_vs_count12"]:.2f}), so the two items are internally consistent. The form registration date '
                  'is the data-entry date (12-month forms were entered at a median of 24 months), so child age at the visit could not be used.')

doc.add_heading('A. Eruption timing is biological, not social', 1)
E = O['eruption_determinants']
lab = {'sex': 'Boy vs girl', 'preterm': 'Preterm birth', 'I(bw / 500)': 'Birth weight, per 500 g', 'ses': 'SES, per quintile', 'C(educ_c)[T.2.0]': 'University vs below diploma'}
table(pd.DataFrame([[lab[k], f'{v[0]:+.2f} ({v[1]:+.2f} to {v[2]:+.2f})', f'{v[3]:.3f}'] for k, v in E.items()],
                   columns=['Factor', 'Difference in age at first tooth, months (95% CI)', 'P']))
doc.add_paragraph('Boys erupted slightly earlier, as in the literature; social position had no association with eruption.')

doc.add_heading('B. Time at risk and treatment', 1)
T2 = T.copy(); T2['RR (95% CI)'] = T2.apply(lambda r: f'{r.RR:.2f} ({r.lo:.2f}–{r.hi:.2f})', axis=1); T2['P'] = T2.p.map(lambda v: f'{v:.2f}')
table(T2[['exposure', 'outcome', 'RR (95% CI)', 'P', 'n', 'events']].rename(columns={'exposure': 'Eruption measure', 'outcome': 'Outcome'}), fs=8)
doc.add_paragraph('Modified Poisson regression adjusted for maternal age, SES quintile, education, gravidity and child sex; available cases. '
                  f'Adjusting the education gap for age at first tooth and sex left it unchanged (RR {f(O["Education gap adjusted for age at first tooth and sex"])}).')

doc.add_heading('C. Reporting accuracy and the education gap', 1)
table(pd.DataFrame([[k, f(O[k]), O[k][4], O[k][5]] for k in ['All 870 (available cases)', 'Children with a tooth count at 2-4 y',
                                                              'Accurate reporters only (no impossible count)', 'Adjusted for reporting accuracy']],
                   columns=['Sample', 'University vs below diploma, RR (95% CI)', 'n', 'Treated']))
for k in ['Impossible count: university vs below diploma', 'Impossible count: SES per quintile', 'SES per quintile, accurate reporters only',
          'Visit by 5 y, accurate reporters only', 'Treatment: impossible count reporter (adj. age, SES, education)']:
    b(f'{k}: RR {f(O[k])}')

doc.add_heading('D. Tooth loss as a check on extraction reports (not usable)', 1)
V = O['validation']
doc.add_paragraph(f'Among {V["n"]} children with a complete dentition at 2–3 years and a count at 4 years, only {V["loss"]} had fewer teeth at 4 years, '
                  f'and {V["ext"]} mothers reported an extraction at 5 years; {V["both"]} child had both (Fisher OR {V["fisher_or"]:.1f}, P = {V["p"]:.2f}). '
                  f'Children with tooth loss had more often visited a dentist by 4 years ({100 * V["by_loss"]["visit4"]["1.0"]:.0f}% vs '
                  f'{100 * V["by_loss"]["visit4"]["0.0"]:.0f}%), consistent with real extractions, but the numbers are too small to validate the outcome. '
                  'Tooth loss was not associated with education or SES (13 events).')

doc.add_heading('Proposed text', 1)
doc.add_paragraph('Results (Sensitivity analyses), one sentence:', style=None).runs[0].bold = True
doc.add_paragraph(f'Earlier tooth eruption, which lengthens the time teeth are at risk and was unrelated to maternal education or SES, was not associated '
                  f'with treatment (RR {f(O["Age at first tooth, per month later -> Treatment by 5 y"])} per month later), and the education gap persisted '
                  f'among mothers who never reported an impossible number of primary teeth (RR {f(O["Accurate reporters only (no impossible count)"])}) '
                  '(Supplementary file 1, section S8).')
doc.add_paragraph('Discussion (limitations), clause to add after the outcome limitation: ', style=None).runs[0].bold = True
doc.add_paragraph('…but treatment did not follow tooth-eruption timing, a biological marker of time at risk, and the education gap was not explained by '
                  'the accuracy of maternal reporting.')
doc.add_heading('Files', 1)
for t in ['eruption/e01_build.py, e02_analysis.py, e03_report.py', 'results/eruption_models.csv, eruption_results.json, log_eruption.txt']: b(t)
doc.save(os.path.join(PROJ, 'Eruption_tooth_count_report.docx')); print('saved')
