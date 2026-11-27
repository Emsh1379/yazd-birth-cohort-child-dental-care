import sys, json
sys.path.insert(0, '.')
from common import *
import content as C
AUTH = [('Mohammad Emad Sharifi', 'a,b'), ('Mehran Karimi', 'b,d'), ('Seyedeh Zalfa Modarresi', 'd,e'), ('Amir Houshang Mehrparvar', 'c'), ('Shekoofeh Savabieh', 'd,e,*')]
AFF = [('a', 'School of Dentistry, Tehran University of Medical Sciences, Tehran, Iran'),
       ('b', 'Mother and Newborn Health Research Center, Shahid Sadoughi University of Medical Sciences, Yazd, Iran'),
       ('c', 'Department of Occupational Medicine, Shahid Sadoughi University of Medical Sciences, Yazd, Iran'),
       ('d', 'Children Growth Disorder Research Center, Comprehensive Research Institute for Maternal and Child Health, Shahid Sadoughi University of Medical Sciences, Yazd, Iran'),
       ('e', 'Department of Pediatrics, Shahid Sadoughi University of Medical Sciences, Yazd, Iran')]
# ---------------- title page
d = new_doc(line_numbers=False, spacing=1.5)
para(d, f'**{C.TITLE}**', 'center', size=14, after=10)
para(d, f'**Short title:** {C.SHORT}', 'center', after=10)
para(d, ', '.join(f'{n}^{s}^' for n, s in AUTH), 'center', after=10)
for k, v in AFF: para(d, f'^{k}^ {v}', 'left', after=2)
para(d, '', after=4)
para(d, '^*^**Corresponding author:** Shekoofeh Savabieh, Children Growth Disorder Research Center, Comprehensive Research Institute for Maternal and Child Health, Shahid Sadoughi University of Medical Sciences, Yazd, Iran. Email: <email removed>', 'left', after=6)
para(d, '**Author emails:** Mohammad Emad Sharifi, <email removed>; Mehran Karimi, <email removed>; Seyedeh Zalfa Modarresi, <email removed>; Amir Houshang Mehrparvar, <email removed>; Shekoofeh Savabieh, <email removed>', 'left', after=6)
para(d, '**Article type:** Scientific Research Report (International public health)', 'left', after=6)
para(d, '**Word count:** abstract 250 words; main text 3,434 words; 4 tables; 3 figures; 28 references.', 'left', after=10)
d.add_heading('Acknowledgements', level=2)
para(d, 'We thank the participants and the staff of the Yazd site of the PERSIAN Birth Cohort, and the oral health practitioners who collected the maternal and child oral-health data.')
d.add_heading('CRediT authorship contribution statement', level=2)
para(d, 'Mohammad Emad Sharifi: Methodology, Data curation, Formal analysis, Software, Visualization, Writing – original draft. Mehran Karimi: Conceptualization, Supervision, Writing – review & editing. Seyedeh Zalfa Modarresi: Methodology, Writing – review & editing. Amir Houshang Mehrparvar: Resources, Writing – review & editing. Shekoofeh Savabieh: Methodology, Writing – review & editing. All authors read and approved the final manuscript.')
d.save('out/Title_page.docx')
# ---------------- cover letter
d = new_doc(line_numbers=False, spacing=1.0); d.styles['Normal'].font.size = Pt(11); d.sections[0].top_margin = Cm(2); d.sections[0].bottom_margin = Cm(2)
for t in ['7 November 2026', '', 'The Editor-in-Chief', 'International Dental Journal', '', 'Dear Editor,']: para(d, t, 'left', after=2)
for t in [
 f'On behalf of all authors, I am pleased to submit our manuscript "{C.TITLE}" for consideration as a Scientific Research Report in the International Public Health section of the International Dental Journal.',
 'Early childhood caries affects about six in ten Iranian preschool children, yet it is not known which children are treated. Using a prospective birth cohort in which oral health practitioners recorded mothers\' decayed, missing and filled teeth in early pregnancy and children\'s dental visits and treatments at 3, 4 and 5 years, we tested 34 maternal and child factors, from socioeconomic position and maternal oral health to diet, supplements, infant feeding and tooth-brushing, as determinants of dental treatment by age 5 in 870 children.',
 'Only maternal education and socioeconomic status were robustly associated with treatment, and they acted entirely at the point of reaching a dentist: children of university-educated mothers were twice as likely to have visited a dentist for a dental problem, but once seen they were treated equally often. The mother\'s own dental record was the second clear signal. Children of mothers whose caries had been restored were twice as likely to be treated as children of mothers with untreated caries, so the families with the highest biological risk were the least likely to receive care. The education gap was present at age 3 and did not narrow by age 5. Negative-control outcomes (education predicted multivitamin purchases but not antibiotic use or hospitalization), specificity tests, bias analysis and E-values support the interpretation of an inverse-care pattern rather than confounding by disease.',
 'We believe the study fits the journal\'s focus on international public health and equity in oral health. It identifies two markers available during pregnancy, low maternal education and untreated maternal decay, that can be used by antenatal and child health services to refer families to dental care, and it shows why treatment-based outcomes and the total DMFT index can hide inequalities in access.',
 'This manuscript has not been published and is not under consideration elsewhere. All authors have approved the submission. The study used data from the PERSIAN Birth Cohort with ethics approval and informed consent; the declarations are provided in the manuscript and the title page.',
 'Thank you for considering our manuscript.']:
    para(d, t, after=6)
for t in ['Yours sincerely,', '', 'Shekoofeh Savabieh', 'Corresponding author', 'Children Growth Disorder Research Center, Comprehensive Research Institute for Maternal and Child Health, Shahid Sadoughi University of Medical Sciences, Yazd, Iran', '<email removed>']:
    para(d, t, 'left', after=0)
d.save('out/Cover_letter.docx')
# ---------------- competing interests
d = new_doc(line_numbers=False, spacing=1.15)
para(d, '**Declaration of interests**', 'left', size=14, after=10)
para(d, f'**Manuscript:** {C.TITLE}', 'left', after=6)
para(d, '**Journal:** International Dental Journal', 'left', after=6)
para(d, '**Authors:** Mohammad Emad Sharifi, Mehran Karimi, Seyedeh Zalfa Modarresi, Amir Houshang Mehrparvar, Shekoofeh Savabieh', 'left', after=10)
para(d, '☒ The authors declare that they have no known competing financial interests or personal relationships that could have appeared to influence the work reported in this paper.', 'left', after=8)
para(d, '☐ The authors declare the following financial interests/personal relationships which may be considered as potential competing interests:', 'left', after=8)
para(d, '**Editorial roles:** none of the authors is currently, or has previously been, an editor or a member of the editorial board of the International Dental Journal.', 'left', after=10)
para(d, 'This declaration is made on behalf of all authors by the corresponding author.', 'left', after=6)
para(d, 'Shekoofeh Savabieh, corresponding author (<email removed>)', 'left'); para(d, '7 November 2026', 'left')
d.save('out/Declaration_of_interests.docx')
# ---------------- STROBE
items = [
 ('Title and abstract', '1', '(a) Indicate the study design in the title or abstract; (b) informative and balanced abstract', 'Title ("birth cohort"); Abstract'),
 ('Background/rationale', '2', 'Explain the scientific background and rationale', 'Introduction, paragraphs 1–3'),
 ('Objectives', '3', 'State specific objectives', 'Introduction, last paragraph'),
 ('Study design', '4', 'Present key elements of study design early', 'Methods: Study design and participants'),
 ('Setting', '5', 'Setting, locations, periods of recruitment, follow-up and data collection', 'Methods: Study design and participants; Outcomes'),
 ('Participants', '6', '(a) Eligibility criteria, sources and methods of selection and follow-up', 'Methods: Study design and participants; Fig. 1'),
 ('Variables', '7', 'Define outcomes, exposures, confounders and effect modifiers', 'Methods: Outcomes, Exposures, Statistical analysis; Supplementary S1–S3'),
 ('Data sources/measurement', '8', 'Sources of data and methods of assessment', 'Methods: Outcomes, Exposures; Supplementary S1–S2'),
 ('Bias', '9', 'Efforts to address potential sources of bias', 'Methods: Statistical analysis (negative controls, bias analysis, inverse-probability weighting)'),
 ('Study size', '10', 'Explain how the study size was arrived at', 'Results: Participants; Fig. 1 (all eligible children)'),
 ('Quantitative variables', '11', 'Explain how quantitative variables were handled', 'Methods: Exposures; Supplementary S2'),
 ('Statistical methods', '12', '(a) Methods incl. confounding control; (b) subgroups and interactions; (c) missing data; (d) loss to follow-up; (e) sensitivity analyses', 'Methods: Statistical analysis; Supplementary S3–S6'),
 ('Participants', '13', '(a) Numbers at each stage; (b) reasons for non-participation; (c) flow diagram', 'Results: Participants; Fig. 1'),
 ('Descriptive data', '14', '(a) Characteristics of participants; (b) missing data; (c) follow-up time', 'Table 1; Supplementary Tables S2–S3'),
 ('Outcome data', '15', 'Numbers of outcome events', 'Results: Participants; Table 2'),
 ('Main results', '16', '(a) Unadjusted and adjusted estimates with precision; (b) category boundaries; (c) absolute risks', 'Results; Tables 2–4; Fig. 2; Supplementary Table S1'),
 ('Other analyses', '17', 'Subgroups, interactions and sensitivity analyses', 'Results: Where the gaps arise, Child sugar intake, Sensitivity analyses; Supplementary Tables S4–S9'),
 ('Key results', '18', 'Summarize key results with reference to objectives', 'Discussion, paragraph 1'),
 ('Limitations', '19', 'Discuss limitations, including bias and imprecision', 'Discussion, limitations paragraph'),
 ('Interpretation', '20', 'Cautious overall interpretation', 'Discussion, paragraphs 2–6; Conclusion'),
 ('Generalisability', '21', 'Discuss external validity', 'Discussion, limitations paragraph'),
 ('Funding', '22', 'Source of funding and role of funders', 'Funding statement'),
]
d = new_doc(line_numbers=False, spacing=1.0)
para(d, '**Supplementary file 2. STROBE checklist for cohort studies**', 'left', size=12, after=4)
para(d, C.TITLE, 'left', after=8)
table(d, ['Section', 'Item', 'Recommendation', 'Where reported'], [list(x) for x in items], [3.4, 1.1, 6.6, 5.0], size=8.5)
d.save('out/Supplementary_file_2_STROBE.docx')
print('ok')
