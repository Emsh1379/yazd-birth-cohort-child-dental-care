import sys, json; sys.path.insert(0, '.')
from common import *
import content as C
d = new_doc(line_numbers=False, spacing=1.15)
para(d, '**Yazd site of the PERSIAN Birth Cohort: summary of all analyses and findings**', 'left', size=15, after=4)
para(d, 'Mohammad Emad Sharifi and co-authors · prepared 8 November 2026', 'left', after=10)
def H1(t): d.add_heading(t, level=1)
def H2(t): d.add_heading(t, level=2)
def B(t): p = para(d, '•  ' + t, 'left', after=3); p.paragraph_format.left_indent = Cm(0.5); p.paragraph_format.first_line_indent = Cm(-0.4)
def P(t): para(d, t, 'left', after=6)
H1('What is in this zip')
for t in ['01_Child_dental_treatment_study: the current paper (code, aggregate results, figures and the IDJ submission package).',
          '02_Maternal_water_oral_health_study: plain-water paper (code, aggregate results, figures, the IDJ package that was desk-rejected, the final BMC Oral Health package and the analysis report).',
          '03_Other_analyses: diet quality and maternal oral health; objectives 1–4 report (supplements and tooth eruption); earlier figure and code bundles.',
          'Not included, on purpose: participant-level data files (analytic data sets, imputed data sets, raw exports), even though identifiers were removed. They can be regenerated from the cohort exports with the code.']: B(t)
H1('1. Child dental treatment by age 5 (current paper)')
P(f'Title: {C.TITLE}. Target: International Dental Journal, Scientific Research Report (International public health). Package ready; main text 3,434 words, abstract 250 words, 4 tables, 3 figures, 28 references.')
H2('Design and data')
for t in ['Prospective birth cohort, Yazd site; mothers enrolled in the first trimester 2016–2020; 5-year forms 2023–2026.',
          'Flow: 3,110 mothers → 3,090 singleton pregnancies → 1,199 children with a 5-year form → 870 with a valid dental-care answer (main analysis). Longitudinal: 1,401 children, 2,949 child-waves, 496 with all three waves.',
          'Outcome: any filling, extraction or pulp therapy by age 5 (222 children, 25.5%); secondary: pulp therapy or extraction (165, 19.0%). Treatment was asked only of children who had ever visited a dentist for a dental problem (273, 31.4%).',
          'Codes: 1 yes, 2 no, 3 not reported (missing), 0 blank (missing). Child sex code 4 = boys (verified with the circumcision item). The oral health practitioner recorded the mother’s answers and examined the child; the examination findings (child dmft) were not in the data exports.',
          'Methods: modified Poisson regression (risk ratios), DAG-based adjustment sets, multiple imputation (20 sets), Benjamini–Hochberg false-discovery rate across 34 exposures, GEE for visits at 3–5 years and brushing at 2–5 years, decomposition of the care pathway, negative-control outcomes and exposures, inverse-probability weighting, complete-case and center-adjusted analyses, E-values and probabilistic bias analysis.']: B(t)
H2('Main findings')
for t in ['Only maternal education and SES passed false-discovery-rate control: university vs below diploma RR 2.17 (1.31–3.59), q = 0.04; SES RR 1.15 per quintile (1.05–1.25), q = 0.04. Treated: 14.0% (below diploma), 23.9% (diploma), 29.4% (university); 19.3% (lowest SES quintile) to 34.4% (highest).',
          "Mother’s own dental care carries over: children of mothers with only restored caries vs only untreated caries RR 1.94 (1.12–3.37) (29.6% vs 12.9% treated); restorative care index F/(D+F) RR 1.12 per 25 points (1.02–1.24); maternal decayed teeth RR 0.87 per 2 teeth (0.79–0.97; q = 0.11, consistent in all sensitivity analyses). Maternal total DMFT was not associated (RR 0.96) because D and F act in opposite directions.",
          'Where the gap arises: education acts only at reaching a dentist (visit RR 2.17, 1.38–3.40; treatment once seen RR 1.02, 0.80–1.29; 81% of children who visited were treated). SES the same (visit 1.17 per quintile; treatment once seen 0.99). The mother’s care pattern acts after the visit (care index RR 1.10 per 25 points among visitors, 1.03–1.17; maternal decayed teeth 0.93).',
          'Negative-control outcomes: university education predicted multivitamin use (RR 2.55, 1.55–4.22) but not antibiotics (1.02), anti-allergy medicines (1.10) or hospitalization (0.55) — consistent with care-seeking, not more illness.',
          'Longitudinal (3–5 years): ever visited a dentist for a dental problem 9.9% at 3, 18.1% at 4, 31.4% at 5 years; university RR 2.17 (1.48–3.18), SES 1.13 per quintile (1.06–1.21); the gap did not change with age (education × age 0.86, 0.71–1.04). Brushing rose from 36% (2 years) to 86% (5 years) and was higher with university education (RR 1.22), higher SES (1.06) and more frequent maternal brushing (1.23). Children who brushed were more likely to visit (RR 1.54).',
          'Null after FDR: maternal plain water, sugar-sweetened beverages, tea and sugar in pregnancy; vitamin D (first trimester, before pregnancy, any time in pregnancy RR 1.01); iron, tobacco, diabetes, preterm birth, birth weight; breastfeeding (≥ 24 months, exclusive ≥ 6 months), formula, sweet foods at 12 months, pacifier, vitamin A+D drops, first-tooth age, brushing at 2–4 years. Nominal only: iron 0.49, multiparity 0.72, birth weight 1.20 per 500 g (q 0.16–0.22).',
          'Child sugar is not specific: sugar at 4 years RR 1.11 per time/day (1.03–1.20), but fruit (1.22 per SD), vegetables (1.17), staples (1.16) and protein foods (1.15) gave similar RRs; sugar adjusted for total non-sugary foods 1.09 (0.94–1.26); sugar also predicted multivitamin and zinc use. Interpretation: reporting style or overall food frequency, not cariogenic sugar.',
          'Robustness: inverse-probability weighting (university 2.06; SES 1.14), complete cases (2.21), center and rural-life adjustment (2.00; maternal decayed teeth 0.82), pulp/extraction outcome (university 1.99; maternal decayed teeth 0.83). E-values: university 3.77 (CI 1.96); maternal care pattern 3.29 (1.48); maternal decayed teeth 1.55 (1.22). Bias analysis: estimated true caries prevalence at 5 years 61% (47–77%).']: B(t)
H2('Conclusion and next step')
P('Dental treatment of young children followed maternal education and the mother’s own dental-care pattern rather than biological or dietary risk — an inverse-care pattern already present at age 3. Recommended before submission: obtain the children’s examination findings (decayed, missing and filled primary teeth at 3–5 years) from the cohort data center; with them, untreated caries can be measured directly and the paper becomes much stronger. Superseded: the earlier file Child_dental_treatment_analysis_results.docx, which reported child sugar as a risk factor.')
H1('2. Plain water and maternal oral health in pregnancy')
for t in ['Sample: 2,816 women with DMFT and 2,893 with gum-bleeding data (first trimester). Mean DMFT 11.3 (D 2.3, M 3.3, F 5.6); median water 2.75 glasses/day.',
          'Each extra glass/day: 1.9% lower DMFT (IRR 0.981, 0.972–0.990), through fewer filled (0.964) and missing (0.981) teeth but not decayed teeth (1.012, 0.991–1.034). Adjusting for other beverages, sugar and diet quality changed little.',
          'Sugar-sweetened beverages (IRR 1.46) and tea (1.08) were associated with more decayed teeth. Water was weakly associated with less gum bleeding (OR 0.955, 0.917–0.995). Across trimesters, usual intake, not within-woman change, was associated with fewer filled teeth and less bleeding.',
          'Interpretation: water drinking marks health behavior and dental-care history rather than direct protection. Status: desk-rejected by IDJ (IDENTJ-D-26-02691, 6 Nov 2026); a BMC Oral Health package (final v7) is included.']: B(t)
H1('3. Diet quality and maternal oral health')
for t in ['2,941 women with a valid food-frequency questionnaire. Free sugar median 36 g/day; 37% above the WHO 10% limit.',
          'Sugar frequency is the clearest finding: per SD more sugar occasions, DMFT IRR 1.070 (1.050–1.091); graded and robust (q < 0.001). Frequency mattered more than amount.',
          'Dairy was associated with lower DMFT (IRR 0.965), tea and red/processed meat with higher DMFT, fish with lower DMFT. Diet-quality scores (DASH, Mediterranean) were weak and not robust; dietary associations with gum bleeding were weak.',
          'Water and sugar frequency acted independently and additively (high water + low sugar frequency: DMFT IRR 0.862 vs low water + frequent sugar).']: B(t)
H1('4. Supplements and primary-tooth eruption (objectives 2–4)')
for t in ['No pregnancy supplement (vitamin D, calcium, iron, folic acid, multivitamin) was associated with age at first tooth (1,376 children).',
          'Mean tooth count 6.4 at 12, 18.0 at 24 and 19.8 at 36 months; boys and maternal calcium use slightly more teeth at 12 months, maternal diabetes lower odds of full dentition at 24 months (none survived FDR).',
          'Male sex was the only robust factor for earlier eruption (time ratio 0.951, q = 0.015).']: B(t)
H1('Data protection')
P('All analyses used de-identified data; names, national codes, birth dates, addresses and contact fields were removed on reading. The raw exports shared through Google Drive contain identifiers: keep that link restricted. Copies of the raw RAR export in the analysis workspace were deleted.')
d.save('out/00_FINDINGS_SUMMARY.docx'); print('ok')
