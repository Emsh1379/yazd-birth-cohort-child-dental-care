import sys; sys.path.insert(0, '.')
from common import *
import content as C
d = new_doc(line_numbers=False, spacing=1.15)
para(d, '**Notes for the authors: IDJ submission of the child dental-treatment paper**', 'left', size=14, after=8)
def H(t): d.add_heading(t, level=2)
def B(t): p = para(d, '•  ' + t, 'left', after=3); p.paragraph_format.left_indent = Cm(0.5); p.paragraph_format.first_line_indent = Cm(-0.4)
H('Package contents')
for t in ['Manuscript_anonymized.docx: blinded manuscript (abstract 250 words, main text 3,434 words, 4 tables, figure legends, 28 references; line and page numbers). No author names, affiliations or acknowledgements.',
          'Title_page.docx: title, short title, authors, affiliations, corresponding author, emails, word count, acknowledgements and CRediT statement.',
          'Cover_letter.docx; Declaration_of_interests.docx (competing interests form).',
          'Fig1_flow.tif, Fig2_forest.tif, Fig3_longitudinal.tif: 600 dpi TIFF (LZW).',
          'Supplementary_file_1.docx (methods and Tables S1–S9), Supplementary_file_2_STROBE.docx, Supplementary_file_3_code.zip (no data).']: B(t)
H('Title')
B(f'{C.TITLE} ({len(C.TITLE)} characters). Short title: {C.SHORT} ({len(C.SHORT)} characters).')
H('Main messages')
for t in ['222 of 870 children (25.5%) had a filling, extraction or pulp therapy by age 5; all treated children had visited a dentist for a dental problem (31.4%).',
          'Of 34 exposures, only maternal education (university vs below diploma RR 2.17, 1.31–3.59) and SES (RR 1.15 per quintile, 1.05–1.25) passed false-discovery-rate control (q = 0.04).',
          "The mother's own care pattern: children of mothers with only restored caries vs only untreated caries RR 1.94 (1.12–3.37); care index per 25 points 1.12; untreated maternal decayed teeth per 2: 0.87 (q = 0.11). Maternal total DMFT was null (0.96) because D and F act in opposite directions.",
          'Education and SES act at reaching a dentist (visit RR 2.17; treatment once seen 1.02). The maternal care pattern acts after the visit (treatment once seen 1.10 per 25 points).',
          'Negative controls: education predicts multivitamin use (2.55) but not antibiotics (1.02) or hospitalization (0.55), i.e. care-seeking rather than more illness.',
          'Visits for a dental problem: 9.9% at 3, 18.1% at 4 and 31.4% at 5 years; the education gap (RR 2.17) did not change with age.',
          'Null: maternal diet, plain water, sugar-sweetened beverages, tea, vitamin D (first trimester, before pregnancy, whole pregnancy), breastfeeding, formula, pacifier, early brushing.',
          'Child sugar at 4 years (RR 1.11 per time/day) is NOT specific: fruit, vegetables, staples and protein foods give similar RRs, and sugar adjusted for total non-sugary foods is 1.09 (0.94–1.26). It is reported honestly as non-specific; the earlier results file that described sugar as a risk factor is superseded by this package.']: B(t)
H('Confirmed by the authors (7 November 2026)')
for t in ['Child sex code 4 = boys (verified from the circumcision item: 477 of 478 children with code 4 vs 5 of 552 with code 3). All maternal codes match the codebook; 48- and 60-month items use yes/no/not reported.',
          'The oral health practitioner recorded the mother\'s answers and also examined the child. The manuscript now says so; the examination findings (child dmft) were not in the data exports used, and this is stated as a limitation.',
          'The dental-visit question refers to any visit since birth (ever); Methods, Results, Table 4 and Fig. 3 legend now say \u201cever visited\u201d.',
          'Ethics approval IR.SSU.REC.1393.070 (project 4044) covers the 3- to 5-year follow-ups.']: B(t)
H('Strongly recommended before submission')
for t in ['Ask the cohort data center for the children\'s examination findings (dmft or decayed/filled teeth) at the 3- to 5-year visits. With them, the paper could measure untreated caries directly and show the inverse-care pattern (more caries but less treatment in low-education families), which would make it much stronger for IDJ. The analysis code is ready to add this.',
          'Funding: stated as no specific grant. Please change if the PERSIAN Birth Cohort or the university funded this work.',
          'Check the current IDJ limits for words, tables and references in the Guide for Authors before upload.',
          'Related work: the plain-water paper uses the same mothers. If it is under review elsewhere, mention it in the cover letter.',
          'Update the cover letter and declaration dates on the day of submission.']: B(t)
H('Data protection')
B('All analyses used de-identified data; identifier columns were removed on reading. The raw exports you shared contain identifiers: keep the Google Drive link restricted. The copies of the RAR export in the analysis workspace have been deleted.')
d.save('out/00_Notes_child_paper.docx'); print('ok')
