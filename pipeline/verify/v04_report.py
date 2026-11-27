"""Write the verification report (Word). Usage: python v04_report.py <project folder>"""
import sys, os
import pandas as pd
from docx import Document
from docx.shared import Pt, Cm
PROJ = sys.argv[1]; R_ = os.path.join(PROJ, 'results')
Dt = pd.read_csv(os.path.join(R_, 'verify_deterministic.csv'))
Mo = pd.read_csv(os.path.join(R_, 'verify_models.csv'))
doc = Document(); st = doc.styles['Normal']; st.font.name = 'Calibri'; st.font.size = Pt(10)
for s in doc.sections: s.left_margin = s.right_margin = Cm(2)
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
def b(text, lead=None):
    p = doc.add_paragraph(style='List Bullet')
    if lead: p.add_run(lead).bold = True
    p.add_run(text)

doc.add_heading('Verification of the IDJ child dental-treatment paper against the raw cohort data', 0)
doc.add_paragraph('Prepared 8 November 2026. Every analysis was re-derived from the raw Yazd PERSIAN Birth Cohort exports '
                  '(E:\\کوهورت\\تمام اکسل متغیر ها) with the variable definitions written in the original analysis scripts, and compared with the '
                  'numbers in the manuscript and Supplementary file 1.')
doc.add_heading('Result', 1)
nd, nm = len(Dt), len(Mo)
doc.add_paragraph(f'{(Dt.match == "yes").sum()} of {nd} exact checks (counts, percentages, Table 1, Table 4 GEE models) and '
                  f'{(Mo.match == "yes").sum()} of {nm} imputation-based estimates reproduced. All headline findings reproduce, and no exposure '
                  'changed its false-discovery-rate classification.')
for t, l in [
    ('Flow (3,110 → 3,090 → 1,199 → 870), treatment counts (273 visited; 222 treated; 156/138/59; 165), Table 1, observed percentages in Tables 2–3, '
     'longitudinal percentages and every Table 4 model reproduced exactly.', 'Exact. '),
    ('Education (RR 2.17), SES (1.15 per quintile), caries pattern (1.94), care index (1.12), maternal decayed teeth (0.88), the decomposition '
     '(Table 3A), negative controls (Table 3B), vitamin D, child sugar and its specificity, and IPW, complete-case and center-adjusted sensitivity '
     'analyses all reproduced within imputation noise.', 'Imputation-based. '),
    ('16 null exposures with 30–50% missing data (or with an approximate rebuild of the maternal sugary-drink conversion) differed by more '
     'than the tolerance; none moved across q = 0.05. Details: results/verify_models.csv.', 'Flagged, not material. ')]:
    b(t, l)

doc.add_heading('Errors found and corrected in the final package', 1)
table(pd.DataFrame([
    ['Results, Participants', 'mean DMFT 11.3 (D 2.3, M 3.3, F 5.6)', '11.2 (D 2.3, M 3.4, F 5.6)', 'Old values were for all 2,918 mothers, not the 870 analysed'],
    ['Table 2 note', 'care index n = 836', 'n = 779 observed (836 after imputation)', '836 was the post-imputation count'],
    ['Table 4, brushing model', '1,466/3,089', '1,395/2,954', 'Old n counted rows before missing covariates were dropped'],
    ['Methods, Limitations, final paragraph; Supplement S1, S7', 'children were examined; findings not in the data', 'no child dental examination; dmft not recorded',
     'Corrected earlier at your request']], columns=['Where', 'Was', 'Now', 'Why']))
doc.add_paragraph('Small differences left unchanged: SES × age interaction 0.98 (0.92–1.05) reported vs 0.99 (0.92–1.06) recomputed; Table 1 breastfeeding '
                  'P 0.85 vs 0.82 (rebuild caps duration at 48 months). Both are rounding-level and do not affect any statement.')

doc.add_heading('Not re-run', 1)
for t in ['Probabilistic bias analysis (true caries prevalence 61%, 47–77%): simulation; inputs verified, simulation not repeated.',
          'Supplementary Tables S3 (included vs not included), S6 sugar quartiles, S8 and S9 (mutually adjusted model): not individually re-run; their '
          'inputs are the variables verified above.',
          'E-values were recalculated by hand from the verified estimates and match (3.77/1.96; 3.29/1.48; 1.55).',
          'Maternal tea, sugary drinks and sugar: the original conversion of the food-frequency answers is not in the code bundles. A reconstruction '
          '(times per period × portion) gives medians within 2 g/day of the published values; these exposures remain null either way.']:
    b(t)

doc.add_heading('IDJ Guide for Authors (Scientific Research Report)', 1)
table(pd.DataFrame([
    ['Title ≤ 120 characters', '116 characters (new title)', 'Met'],
    ['Short title ≤ 45 characters', '38 ("Maternal factors and child oral health")', 'Met'],
    ['Structured abstract ≤ 250–300 words', '250', 'Met'],
    ['Keywords 1–7', '6', 'Met'],
    ['Figures + tables combined ≤ 7', '4 tables + 3 figures = 7', 'Met (no room for more)'],
    ['Figures as separate files, ≥ 300 dpi', 'TIFF, 600 dpi, ≥ 3,189 px wide', 'Met'],
    ['Acknowledgements only in a section directly before References', 'Was on the title page', 'Fixed'],
    ['Cover letter without declarations, funding or reviewers', 'Mentioned declarations', 'Fixed'],
    ['Ethics statement with approval date and reference number', 'IR.SSU.REC.1393.070, approved 25 November 2014 (4 Azar 1393)', 'Fixed'],
    ['Generative-AI statement before references', 'Present', 'Met'],
    ['Funding and competing-interest statements', 'Present (+ declarations file)', 'Met'],
    ['Data availability statement', 'Present', 'Met'],
    ['References: numbered, ≤ 6 authors then et al., DOIs', 'Yes; ref. 4 article number 1835 added (checked against Crossref)', 'Fixed'],
    ['STROBE checklist for observational studies', 'Supplementary file 2', 'Met'],
    ['Single-anonymized review', 'Anonymized manuscript + title page', 'Acceptable']], columns=['Requirement', 'Package', 'Status']))
doc.add_paragraph('Source: International Dental Journal, Guide for authors, ScienceDirect (accessed 8 November 2026).')
doc.add_heading('Files', 1)
for t in ['verify/v01_build.py – rebuilds every variable from the raw exports', 'verify/v02_deterministic.py, verify/v03_models.py – the checks',
          'results/verify_deterministic.csv, results/verify_models.csv – every reported vs recomputed value',
          'code/07_final_package.py – applies the corrections and builds IDJ_final_submission.zip']:
    b(t)
doc.save(os.path.join(PROJ, 'Verification_report.docx')); print('saved')
