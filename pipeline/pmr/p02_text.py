"""Manuscript text for Preventive Medicine Reports (Original Research Paper: main text <= 3,000 words excluding citations;
structured abstract <= 200 words with Objective/Methods/Results/Conclusions and dates of data collection; no two-letter
abbreviations except OR, HR, CI). Numbers come from the verified result files (results/*.csv, *.json) and the published
verification (verify/). Imported by p03_build_pmr.py."""
TITLE = "Maternal factors are linked to children's dental care but not dental development: a prospective Iranian birth cohort"
ABSTRACT = [
 ('Objective:', "To examine, within Andersen's behavioral model of health services use, maternal factors associated with children's dental "
                'care, oral hygiene and dental development in Iran.'),
 ('Methods:', 'In the Yazd site of the PERSIAN Birth Cohort, mothers were enrolled in early pregnancy (2016–2020) and children were followed '
              'at 1–5 years (5-year assessments 2023–2026). Thirty-four factors were examined for dental treatment by age 5 (n = 870), '
              'and 25 maternal factors for nine oral-health outcomes (n = 1,736), using modified Poisson regression, multiple imputation and '
              'false-discovery-rate control.'),
 ('Results:', 'By age 5, 25.5% of children had received a filling, extraction or pulp therapy. Maternal university education (risk ratio '
              '2.17, 95% CI 1.31–3.59) and socioeconomic status (1.15 per quintile, 1.05–1.25) were associated with treatment. These '
              'enabling factors, but not need proxies, were associated with reaching a dentist, and treatment once seen did not differ by '
              'education (1.02, 0.80–1.29). All nine robust maternal associations concerned dental care or hygiene; none concerned tooth '
              'eruption or number of teeth.'),
 ('Conclusions:', "Children's dental care followed maternal enabling resources rather than need, an inequitable access pattern present "
                  'from early childhood.')]
KEYWORDS = 'Keywords: Early childhood caries; Dental care for children; Health services accessibility; Healthcare disparities; Educational status; Mothers; Cohort studies'

SECTIONS = [
('H1', '1. Introduction'),
('P', 'Early childhood caries is one of the most common chronic diseases of childhood. About half of preschool children worldwide have caries '
      '(Maklennan et al., 2024; Uribe et al., 2021), and pooled estimates are higher in the Middle East (72%; Maklennan et al., 2024) and in Iran '
      '(62%; Jabbarian et al., 2025), where caries in young children has increased in some provinces (Rostami Pourfard et al., 2026). Most of this '
      'disease is never treated (Peres et al., 2019; World Health Organization, 2022), so whether a child receives care depends on whether the child '
      'reaches a dentist at all.'),
('P', "Andersen's behavioral model explains the use of health services by predisposing characteristics, enabling resources and need (Andersen, 1995). "
      'Within this model, access is equitable when need and demographic characteristics account for use and inequitable when enabling resources '
      'such as education and income do (Aday & Andersen, 1981); the inverse care law describes the extreme case in which care reaches those who '
      'need it least (Tudor Hart, 1971). In dentistry, use of services is lower in young children and in disadvantaged families (Reda et al., 2018), '
      "maternal education and the mother's own dental attendance predict preschool children's visits (Camargo et al., 2012; Leroy et al., 2013), "
      'and maternal oral health and oral-health behaviours are transmitted across generations (Broadbent et al., 2016; Goettems et al., 2018; '
      'Shearer et al., 2011).'),
('P', 'Testing these ideas in young children is difficult, because dental treatment combines need and access. Birth cohorts that measure maternal '
      "factors in pregnancy and follow children's dental care allow both to be examined prospectively, and they can contrast care-related outcomes "
      'with biological features of the dentition, which should not depend on access. In Iran, a birth cohort has examined caries and quality of '
      'life in preschool children (Raji et al., 2026), but no study has examined which young children receive dental care.'),
('P', "Using Andersen's model, we aimed (1) to identify maternal and child factors associated with dental treatment by age 5 in an Iranian birth "
      'cohort; (2) to test whether enabling factors or need were associated with reaching a dentist and with treatment once seen; and (3) to '
      "compare the maternal factors associated with children's dental care and oral hygiene with those associated with their dental development."),
('H1', '2. Methods'),
('H2', '2.1. Study Design and Population'),
('P', 'This prospective study used data from the Yazd site of the Prospective Epidemiological Research Studies in IrAN (PERSIAN) Birth Cohort, a '
      'population-based cohort of pregnant women and their children (Zare Sakhvidi et al., 2021). Women were enrolled in the first trimester at '
      'four recruitment centers between 2016 and 2020, and their children were followed with standardized questionnaires at 1, 2, 3, 4 and 5 years; '
      '5-year assessments took place between 2023 and 2026. The main analysis included singleton children whose 5-year form contained a valid '
      'answer to the dental-care question, and the outcome-wide analysis included all singleton children with at least one oral-health outcome. '
      'The study is reported according to the STROBE statement (von Elm et al., 2007).'),
('H2', '2.2. Measures'),
('P', 'At the 3-, 4- and 5-year follow-ups, trained oral health practitioners recorded the mother\'s answer to the question "Have you seen a dentist '
      'for dental problems?" about the child. At 5 years, mothers of children who had visited were asked which treatments the child had received '
      '(extraction, filling, pulp therapy or fissure sealing). The primary outcome was dental treatment by age 5 (any filling, extraction or pulp '
      'therapy); the secondary outcome was pulp therapy or extraction. The child follow-up did not include a dental examination, so the children\'s '
      'decayed, missing and filled primary teeth were not recorded. Oral-hygiene outcomes were tooth-brushing at 2, 3, 4 and 5 years and flossing '
      'at 5 years. Dental-development outcomes, reported by the mother, were age at eruption of the first tooth, delayed eruption (first tooth at '
      '10 months or later, or none by 12 months), the number of teeth at 12 months and all 20 primary teeth by 24 months.'),
('P', "Maternal factors were recorded in the first trimester and grouped according to Andersen's model. Predisposing factors were maternal age, "
      'parity and child sex. Enabling factors were maternal education (below diploma, diploma, university), the cohort\'s socioeconomic status '
      '(SES) index, derived by multiple correspondence analysis of education, income, housing and assets and divided into quintiles (Rezaeizadeh '
      'et al., 2025; Shafiei et al., 2019), employment outside the home and rural residence. Need was represented by proxies for the child\'s caries '
      "risk: the mother's untreated decayed teeth, recorded by practitioners who examined the women, and the frequency of sweet foods and drinks "
      "at 12 months. Health behaviours were the child's tooth-brushing at 3 years, maternal brushing at least twice a day and a maternal dental "
      "visit in pregnancy. The mother's restorative care index, filled/(decayed + filled) teeth, described her own pattern of dental care. In the "
      'exposure-wide analysis, 34 factors, including maternal diet, supplements, pregnancy and birth characteristics and infant feeding, were '
      'examined (Supplementary Table S1).'),
('H2', '2.3. Statistical Analysis'),
('P', 'Adjusted risk ratios (aRR) were estimated with modified Poisson regression (Zou, 2004), each factor adjusted for its own confounder set '
      'selected with a directed acyclic graph (Hernán et al., 2002; Supplementary file 1). Missing covariates were imputed by chained equations with '
      "predictive mean matching, and 20 data sets were combined with Rubin's rules (Rubin, 1987). The false-discovery rate (FDR) was controlled "
      'across the 34 factors with the Benjamini–Hochberg method (Benjamini & Hochberg, 1995).'),
('P', "To apply Andersen's model, we fitted three sequential models for a dental visit by 5 years and for treatment among children who had visited: "
      'predisposing and enabling factors (Model 1), plus need (Model 2) and plus health behaviours (Model 3). Persistence of enabling-factor '
      'associations after need was added was taken to indicate inequitable access (Aday & Andersen, 1981). The education and SES associations with '
      'treatment were also decomposed into a dental visit and treatment once seen, and negative-control outcomes recorded at 5 years (Lipsitch et '
      'al., 2010) were examined: multivitamin and zinc use, which are discretionary, and antibiotic and anti-allergy medicine use and '
      'hospitalization, which follow illness.'),
('P', 'In the outcome-wide analysis, 25 maternal factors were related to nine outcomes; repeated outcomes were analyzed with log-link generalized '
      'estimating equations (Zeger & Liang, 1986), age at first tooth with linear regression and the number of teeth with Poisson regression, adding '
      'child sex for development outcomes. The FDR was controlled across all 225 tests, and child sex, preterm birth and birth weight, known '
      'correlates of eruption, served as positive controls. Sensitivity analyses included inverse-probability weighting for having 5-year data, '
      'complete-case analysis, adjustment for recruitment center, the pulp therapy or extraction outcome, restriction to mothers who never reported '
      'an impossible number of teeth, E-values (VanderWeele & Ding, 2017) and a probabilistic bias analysis of under-ascertainment of caries (Lash '
      'et al., 2014). Analyses were performed in Python 3.11 (statsmodels).'),
('H1', '3. Results'),
('H2', '3.1. Participants'),
('P', 'Of 3,110 women enrolled, 3,090 had singleton pregnancies; 1,199 children had a 5-year form and 870 had a valid answer to the dental-care '
      'question (Fig. 1). Mothers had a mean age of 28.6 years, 50.1% had a university education, their mean DMFT was 11.2 (decayed 2.3, missing '
      '3.4, filled 5.6), and 8.8% had visited a dentist during pregnancy (Table 1). By age 5, 273 children (31.4%) had visited a dentist for a '
      'dental problem and 222 (25.5%) had been treated: 156 (17.9%) with a filling, 138 (15.9%) with pulp therapy and 59 (6.8%) with an extraction. '
      'Among 1,401 children with any answer, the proportion who had ever visited rose from 9.9% at 3 years to 18.1% at 4 and 31.4% at 5 years '
      '(Supplementary Table S13 and Figure S1).'),
('H2', '3.2. Factors associated with treatment'),
('P', 'Of 34 factors, only maternal education and SES passed FDR control (Supplementary Table S1). Treatment rose from 14.0% when the mother had '
      'less than a diploma to 29.4% with a university education (aRR 2.17, 95% CI 1.31–3.59; q = 0.04) and from 19.3% to 34.4% across SES '
      'quintiles (aRR 1.15 per quintile, 1.05–1.25; q = 0.04) (Table 2). Children of mothers whose caries had all been restored were treated more '
      'often than those of mothers with only untreated caries (29.6% vs 12.9%; aRR 1.94, 1.12–3.37), and each two untreated maternal decayed '
      'teeth were associated with less treatment (aRR 0.88, 0.79–0.97; q = 0.11). Maternal diet, vitamin D and other supplements, pregnancy and '
      'birth factors, breastfeeding and infant sweet foods were not associated with treatment after FDR control.'),
('H2', '3.3. Enabling factors, need and the care pathway'),
('P', "In Andersen's model (Table 3), university education and SES were associated with a dental visit when entered together (aRR 1.66, "
      '1.03–2.68; 1.10 per quintile, 1.01–1.20). Adding the need proxies did not change these associations (education aRR 1.65, 1.02–2.66), and '
      'neither proxy was associated with a visit (maternal untreated decayed teeth 0.95, 0.87–1.04; sweet foods 0.92, 0.81–1.04). Adding health '
      'behaviours attenuated the education association slightly (1.55, 0.96–2.51). Among children who had visited, enabling factors were not '
      'associated with treatment (education 1.12–1.14; SES 0.96–0.98), whereas maternal untreated decay was associated with less treatment '
      '(aRR 0.92, 0.86–0.98).'),
('P', 'The decomposition gave the same picture (Table 4): university education was associated with a visit (aRR 2.17, 1.38–3.40) but not with '
      'treatment once seen (1.02, 0.80–1.29), and 81.3% of children who visited were treated. University education was associated with multivitamin '
      'use (aRR 2.55, 1.55–4.22) but not with antibiotic use (1.02, 0.94–1.11), anti-allergy medicines (1.10, 0.99–1.23) or hospitalization '
      '(0.55, 0.30–1.03).'),
('H2', '3.4. Dental care versus dental development'),
('P', 'Among 1,736 singleton children, 9 of 225 maternal factor–outcome tests passed FDR control, all for care or hygiene outcomes (Fig. 2): SES '
      'and university education with dental visits (aRR 1.16 per quintile, 1.09–1.23; 2.32, 1.61–3.34) and tooth-brushing (1.11, 1.08–1.14; 1.45, '
      "1.27–1.66), SES with treatment, multiparity with fewer visits (0.73, 0.60–0.89), and the mother's brushing (1.18, 1.10–1.27), flossing "
      "(1.16, 1.08–1.24) and gum bleeding (0.86, 0.80–0.93) with the child's brushing. No maternal factor passed FDR control for any development "
      'outcome; 6 of 100 tests had P < 0.05, close to the 5 expected by chance. The positive controls behaved as expected: boys erupted earlier '
      '(delayed eruption aRR 0.68, 0.55–0.84), higher birth weight was associated with less delayed eruption (0.88 per 500 g, 0.78–0.99) and '
      'preterm birth with fewer teeth at 12 months (mean ratio 0.89, 0.80–1.00) (Supplementary Tables S11 and S12).'),
('H2', '3.5. Sensitivity analyses'),
('P', 'The education association was similar with inverse-probability weighting (aRR 2.06, 1.28–3.31), in complete cases (2.21, 1.31–3.72), with '
      'adjustment for recruitment center (2.00, 1.20–3.32), for pulp therapy or extraction (1.99, 1.11–3.56) and among mothers who never reported '
      'an impossible number of teeth (2.41, 1.32–4.40) (Supplementary Tables S4, S5 and S10). An unmeasured confounder would need associations of '
      '3.77 with both education and treatment to explain the education association (E-value; 1.96 for the confidence limit). Under plausible '
      'under-ascertainment, the estimated true caries prevalence at 5 years was 61% (95% simulation interval 47–77%) (Supplementary Table S7).'),
('H1', '4. Discussion'),
('P', 'In this Iranian birth cohort, one in four children had received dental treatment by age 5. Maternal education and SES were the factors most '
      "clearly associated with treatment, and in Andersen's terms they acted as enabling factors: they were associated with reaching a dentist, "
      'the association did not change when need was taken into account, and once a child had been seen, treatment did not differ by social '
      "position. Across nine outcomes, maternal factors were associated with children's dental care and hygiene but not with their dental development."),
('P', 'These findings describe inequitable access (Aday & Andersen, 1981). In Iran, caries affects about 62% of preschool children and is more common '
      'with lower parental education (Jabbarian et al., 2025); in our cohort, the estimated true prevalence was about 61%, yet only a quarter of '
      'children had been treated, and treatment was most common in the most advantaged families. Need proxies were not associated with reaching a '
      "dentist, and the mother's untreated decay was associated with less, not more, treatment. A treatment outcome therefore measures access to "
      'care at least as much as disease, and its socioeconomic gradient runs opposite to that of need, as reported in Brazil (Camargo et al., 2012) '
      'and Belgium (Leroy et al., 2013). Among Iranian adults, caries is concentrated among the socioeconomically disadvantaged, and missing teeth '
      'far outnumber filled teeth (Najafi et al., 2020).'),
('P', 'Two further results support an access interpretation. Education was associated with multivitamin use, a discretionary purchase, but not with '
      'antibiotic use or hospitalization, which follow illness; this argues against more dental disease in advantaged children. Social position '
      'was associated with dental visits, tooth-brushing and treatment but with none of four measures of dental development, whereas child sex, '
      'birth weight and preterm birth, established correlates of eruption, were, showing that the development measures could detect real '
      "differences. The mother's own oral-health habits were mirrored in her child's brushing, consistent with intergenerational transmission of "
      'oral-health behaviour (Goettems et al., 2018).'),
('P', "The mother's restorative care pattern was associated with treatment after the visit rather than with the visit, which suggests that families "
      'who accept or can afford restorative treatment for themselves do the same for their children. Mothers with untreated decay, whose children '
      'are at higher biological risk (Shearer et al., 2011) but were less likely to be treated, are therefore a priority group. Only 8.8% of mothers '
      'had visited a dentist in pregnancy; antenatal care and well-child visits are opportunities to examine mothers, refer mothers and children '
      "to dental care and, in Andersen's terms, strengthen enabling resources for families with low education."),
('P', 'Strengths include maternal oral health recorded by practitioners in early pregnancy, prospective child follow-up at several ages, an explicit '
      'theoretical framework, correction for multiple testing and negative and positive controls. The study also has limitations. The outcome was '
      'dental treatment reported by the mother; the child follow-up did not include a dental examination, so treated and untreated caries could not '
      'be separated and need was represented only by proxies. Treatment was recorded only after visits for a dental problem, so preventive visits '
      'could not be studied. Only 1,199 of 3,090 children had a 5-year form, although inverse-probability weighting did not change the results. The '
      'maternal decayed-teeth association did not pass FDR control, eruption and tooth counts were reported by the mother, and the study was '
      'conducted in one province. Adding a dental examination to future follow-up waves would allow need to be measured directly.'),
('H1', '5. Conclusion'),
('P', "In this Iranian birth cohort, children's dental care was associated with maternal enabling resources, education and SES, rather than with need, "
      "and maternal factors were associated with children's dental care and hygiene but not with their dental development. The education gap "
      'appeared at reaching a dentist and was present by age 3. Maternal education and untreated maternal decay, both identifiable in pregnancy, '
      'can be used to direct preventive and restorative care to the children least likely to receive it.'),
]
HIGHLIGHTS = ["Maternal education was linked to children's dental treatment by age 5.",
              'Enabling factors, not need proxies, were linked to reaching a dentist.',
              'The education gap appeared at reaching a dentist, not in treatment once seen.',
              "Mothers' brushing and flossing were mirrored in their children's tooth-brushing.",
              'No maternal factor was linked to tooth eruption or number of teeth.']
