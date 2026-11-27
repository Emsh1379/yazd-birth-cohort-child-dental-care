import json, sys, pandas as pd, numpy as np
sys.path.insert(0, '.')
from common import *
import content as C
O = '/home/claude/child/out/'
d = new_doc(line_numbers=False, spacing=1.15)
para(d, '**Supplementary file 1**', 'left', size=12)
para(d, f'**{C.TITLE}**', 'left', size=13, after=6)
para(d, 'Supplementary methods and results', 'left', after=8)
TOC = ['S1. Outcome questions and coding', 'S2. Exposure definitions', 'S3. Directed acyclic graph and adjustment sets (Table S-A)', 'S4. Missing data and multiple imputation (Table S2)',
       'S5. Mechanism analyses: decomposition, negative controls and specificity', 'S6. Quantitative bias analysis and E-values',
       'Table S1. All exposures: crude and adjusted risk ratios for dental treatment by age 5', 'Table S2. Missing data in the analytic sample',
       'Table S3. Children included and not included in the main analysis', 'Table S4. Sensitivity analyses for the main associations',
       'Table S5. All exposures: adjusted risk ratios for pulp therapy or extraction by age 5', 'Table S6. Child sugar intake, maternal vitamin D across pregnancy and specificity analyses',
       'Table S7. Quantitative bias analysis and E-values', 'Table S8. Dental visits and tooth-brushing by age, maternal education and SES', 'Table S9. Mutually adjusted model and additional longitudinal models']
for t in TOC: para(d, t, 'left')
def H(t): d.add_heading(t, level=2)
def P(t): para(d, t)
H('S1. Outcome questions and coding')
P('The maternal and child oral-health sections of the PERSIAN Birth Cohort questionnaires were administered by trained oral health practitioners, who recorded the mother’s answers and examined the child; the examination findings were not part of the data available for this analysis. At the 3-, 4- and 5-year follow-ups the mother was asked “Have you seen a dentist for dental problems?” about the child (cohort codebook item Qry36_Q19 at 3 years; Qry48_Q52 and Qry60_Q15 at 4 and 5 years), referring to any visit since birth (ever). At 5 years, for children who had visited, the practitioner recorded which treatments the child had received: extraction, filling, pulp therapy (endodontic treatment) and fissure sealing. Answers were coded 1 = yes, 2 = no and 3 = not reported; 0 indicated that the section was left blank. Codes 3 and 0 were treated as missing. Of 1,199 singleton children with a 5-year form, 870 had a yes (273) or no (597) answer to the 5-year visit question; 329 had a blank or not-reported answer.')
P('Primary outcome: any filling, extraction or pulp therapy by age 5 (caries-related treatment; 222 children). Secondary outcome: pulp therapy or extraction (165 children). Fissure sealing (5 children) was not counted as treatment. Tooth-brushing was recorded at 2, 3, 4 and 5 years as yes or no (not reported treated as missing).')
H('S2. Exposure definitions')
P('Socioeconomic status (SES) was measured with the standard index of the PERSIAN Birth Cohort, derived by multiple correspondence analysis of education, household income, housing, car and household assets, ease of affording food, bill payment and health insurance, and divided into quintiles within the Yazd site. Maternal education (cohort codebook: 1 illiterate, 2 elementary school, 3 basic literacy course, 4 middle school, 5 high-school diploma, 6 associate, 7 bachelor, 8 master, 9 doctoral degree) was categorized as below diploma (1–4), diploma (5) and university (6–9). Employment outside the home was taken from the first-trimester job-status question (codes 1–4, private, self- or public-sector employment, vs 5 student and 6 housewife; no woman in the sample reported codes 7–12). Maternal tooth-brushing (1 never, 2 less than once a day, 3 once, 4 twice, 5 three times or more, 6 never in life) was coded as twice a day or more (4–5) vs less; gum bleeding on brushing (1 no or rarely, 2 sometimes, 3 often, 4 always) as any (2–4). Child sex was coded 3 and 4 in the newborn export; code 4 was identified as boys because circumcision (asked only for boys at 3 years) was reported for 477 of 478 children with code 4 and 5 of 552 with code 3.')
P('Maternal teeth were recorded at the first-trimester visit by oral health practitioners who examined the women; three women with an implausible DMFT (> 32) were set to missing. The restorative care index was F/(D + F), calculated for mothers with D + F > 0 and expressed per 25 percentage points. Mothers were classified as having no decayed or filled teeth (D + F = 0), only untreated caries (D ≥ 1, F = 0), both untreated and restored caries (D ≥ 1, F ≥ 1), or only restored caries (D = 0, F ≥ 1). Maternal plain water (glasses/day), sugar-sweetened beverages, tea and total sugar were taken from the first-trimester questionnaires and food-frequency questionnaire as in previous analyses of this cohort. Vitamin D, folic acid, iron and calcium supplement use was recorded for each month of pregnancy in the three trimester questionnaires; vitamin D in the year before pregnancy came from the pre-pregnancy supplement list.')
P('At 12 months, the frequency (per day, week or month) of biscuits, cake, honey and industrial fruit juice was converted to times per day and summed. Breastfeeding duration came from the 3-year form; exclusive breastfeeding, formula feeding, pacifier use, vitamin A + D drops and age at first tooth from the 12-month form. Child sugary foods and drinks at 4 and 5 years were taken from the child food-frequency questionnaires: at 4 years flavored milk, fruit juice, soft drinks, ice cream, compote, honey, jam, sugar, sweets, chocolate, jelly, syrups, halva and sweet spreads (18 items); at 5 years flavored milk, fruit juice, soft drinks, ice cream, honey, jam, sugar or candy, biscuits or cake and chocolate (9 items). Frequencies were converted to times per day (capped at 10 per item) for children who answered at least 10 items. The 2-year food-frequency questionnaire used interval codes that could not be converted reliably and was not used.')
H('S3. Directed acyclic graph and adjustment sets')
P('Confounders were chosen a priori from a directed acyclic graph in which maternal age and socioeconomic position (SES and education) precede maternal health behaviors, oral health, diet and supplement use in pregnancy; these precede pregnancy and birth outcomes, which precede infant feeding, child diet and hygiene; and all may affect the child\'s use of dental care and treatment. For each exposure, the minimal set closing back-door paths without adjusting for mediators is listed in Table S-A. Center of recruitment was not included in the main models because it reflects the hospital of enrollment; adjustment for it was examined in a sensitivity analysis.')
adj = [['Socioeconomic position (SES, education)', 'Maternal age'],
       ['Employment outside the home', 'Age, SES quintile, education, gravidity'],
       ['Maternal oral health (DMFT, D, M, F, bleeding, brushing, flossing, dental visit); parity, tobacco, diabetes', 'Age, SES quintile, education, gravidity'],
       ['Maternal diet in pregnancy (water, sugar-sweetened beverages, tea, sugar)', 'Age, SES quintile, education, gravidity, body mass index'],
       ['Maternal supplements', 'Age, SES quintile, education, gravidity, body mass index, dental visit in pregnancy'],
       ['Preterm birth, birth weight', 'Age, SES quintile, education, gravidity, tobacco exposure, diabetes, body mass index, child sex'],
       ['Infant feeding and diet; age at first tooth', 'Age, SES quintile, education, gravidity, maternal DMFT, child sex, maternal employment'],
       ['Child tooth-brushing', 'Age, SES quintile, education, gravidity, maternal DMFT, maternal brushing, child sex'],
       ['Child sugar at 4 and 5 years', 'Age, SES quintile, education, gravidity, maternal DMFT, child sex, maternal brushing']]
para(d, '**Table S-A.** Adjustment sets by exposure domain.', 'left', after=3)
table(d, ['Exposure domain', 'Adjusted for'], adj, [7.5, 8.5])
H('S4. Missing data and multiple imputation')
P('The outcome was complete in the analytic sample by definition. Covariates and exposures with missing values (Table S2) were imputed by multiple imputation by chained equations with predictive mean matching (five donors), using all analysis variables, the outcomes, recruitment center and rural-life history as predictors; ten burn-in cycles were followed by 20 data sets drawn five cycles apart (seed 2026). Estimates were combined with Rubin\'s rules. Categorical variables were rounded to their nearest category after imputation. Child sugar intake at 4 and 5 years and maternal vitamin D across pregnancy were not imputed (available-case analysis within each imputed data set). Longitudinal models used available data without imputation.')
H('S5. Mechanism analyses')
P('Decomposition. Because treatment was recorded only for children who had visited a dentist for a dental problem, P(treatment) = P(visit) × P(treatment | visit), and the RR for treatment is the product of the RRs for the two steps. Each RR was estimated separately with the same adjustment set; the share of the log-RR for treatment arising at the visit step was 99.8% for university education.')
P('Negative-control outcomes. Medicines used by the child (multivitamin, zinc, antibiotic, anti-allergy) and hospitalization were recorded in the 5-year form. Purchases of multivitamins and zinc are largely discretionary, whereas antibiotics, anti-allergy medicines and hospitalization are driven mainly by illness. If education affected dental treatment through care-seeking, it should predict discretionary but not need-driven care; if it marked more illness, it should predict both.')
P('Negative-control exposures. If the association of child sugar intake with treatment reflected cariogenic sugar, it should be stronger than that of other food groups from the same questionnaire and should persist after adjustment for the total frequency of non-sugary foods. Food groups at 4 years were fruit (17 items), vegetables (19), staple foods (bread, rice, potato, pasta; 5), protein foods (legumes, eggs, meat, fish; 16) and dairy (milk, cheese, yogurt, kashk; 5), each standardized per SD of times/day.')
H('S6. Quantitative bias analysis and E-values')
P('The outcome identifies caries only when it has been treated. We modeled the probability that a child with caries had been treated (ascertainment) as Uniform(0.20, 0.35) in the lowest SES quintile, increasing by Uniform(0.02, 0.07) per quintile, with specificity Uniform(0.97, 1.00) (treatment without caries, e.g. trauma). In each of 2,000 iterations, true caries status was drawn within SES × sugar-quartile cells from the observed treatment status using the implied positive predictive value and the probability of caries among untreated children, and the models were refitted with random error added. E-values were computed for the point estimate and the confidence limit closest to the null.')
# ---------------- Table S1
R = pd.read_csv(O + 'rr_ctx5_adjusted.csv'); Rc = pd.read_csv(O + 'rr_ctx5_crude.csv').set_index('exposure')
R2 = pd.read_csv(O + 'rr_pulp5_adjusted.csv')
def pv(p): return '<0.001' if p < 0.001 else f'{p:.3f}'
def qv(q): return '' if pd.isna(q) else f'{q:.2f}' if q >= 0.01 else f'{q:.3f}'
def fr(r): return f'{r.RR:.2f} ({r.lo:.2f}–{r.hi:.2f})'
rows = []; bold = []; cur = None
for _, r in R.iterrows():
    if r.domain != cur: cur = r.domain; bold.append(len(rows)); rows.append([cur, '', '', '', ''])
    c = Rc.loc[r.exposure]
    rows.append(['   ' + r.exposure.replace('>=', '≥'), f'{c.RR:.2f} ({c.lo:.2f}–{c.hi:.2f})', fr(r), pv(r.p), qv(r.q)])
portrait_section(d)
para(d, '**Table S1.** All exposures: crude and adjusted risk ratios (RR) for dental treatment (filling, extraction or pulp therapy) by age 5 (n = 870; 222 treated).', 'left', after=3)
table(d, ['Exposure', 'Crude RR (95% CI)', 'Adjusted RR (95% CI)', 'P', 'q'], rows, [7.4, 3.2, 3.2, 1.3, 1.1], bold_rows=bold, size=8.5)
para(d, 'Modified Poisson regression pooled over 20 imputed data sets; adjustment sets in Table S-A. q: Benjamini–Hochberg false-discovery-rate adjusted P across 34 primary exposures; alternative codings of the same exposure (no q) were not included in the correction.', 'left', size=8.5)
# ---------------- Table S2
M = pd.read_csv(O + 'missing.csv'); M.columns = ['var', 'p']
lab = {'brush3n': 'Tooth-brushing at 3 years', 'brush4n': 'Tooth-brushing at 4 years', 'bf_dur_m': 'Breastfeeding duration', 'formula_2to3': 'Formula at 2–3 years', 'brush2n': 'Tooth-brushing at 2 years',
       'vitad_child12': 'Vitamin A + D drops at 12 months', 'first_tooth_m': 'Age at first tooth', 'bw': 'Birth weight', 'dentvisit': 'Dental visit in pregnancy', 'bmi': 'Body mass index',
       'm_iron': 'Iron supplement', 'm_vitd': 'Vitamin D supplement, first trimester', 'tobacco': 'Tobacco exposure', 'employed': 'Employment', 'sugar25': 'Maternal total sugar',
       'pacifier12': 'Pacifier at 12 months', 'formula12': 'Formula at 12 months', 'D': 'Maternal decayed teeth', 'DMFT': 'Maternal DMFT', 'M': 'Maternal missing teeth', 'ssb_gl': 'Sugar-sweetened beverages',
       'F': 'Maternal filled teeth', 'tea_gl': 'Tea', 'water': 'Plain water', 'sweets12_d': 'Sweet foods at 12 months', 'bleed': 'Gum bleeding', 'excl_bf_m': 'Exclusive breastfeeding',
       'floss': 'Flossing', 'brush': 'Maternal brushing', 'diabetes': 'Diabetes', 'gravidity': 'Gravidity', 'rural3': 'Rural-life history', 'sex': 'Child sex', 'educ3': 'Education',
       'ga_birth': 'Gestational age at birth', 'ses_q5': 'SES quintile'}
M = M[M.p > 0]
rows = [[lab.get(v, v), f'{round(p * 870):d}', f'{100 * p:.1f}'] for v, p in zip(M['var'], M.p)]
para(d, '', after=6); para(d, '**Table S2.** Missing data in the analytic sample (n = 870).', 'left', after=3)
table(d, ['Variable', 'Missing, n', 'Missing, %'], rows, [7.0, 2.5, 2.5], size=8.5)
para(d, 'Outcomes, maternal age, recruitment center and pre-pregnancy vitamin D were complete. Child brushing at 3 and 4 years was missing mainly because these follow-up forms had not been completed.', 'left', size=8.5)
# ---------------- Table S3
T1 = pd.read_csv(O + 'table1.csv').fillna('')
T1 = T1[~T1.Characteristic.str.contains('Rural|Tooth-brushing at 5')]
A = pd.read_csv(O + 'child_analytic.csv'); A = A[A.twin.fillna(0) == 0]
A['grp'] = A.has5
inc = A[A.has5 == 1]; ninc = A[A.has5 == 0]
def colmix(r):
    # included = combine untreated + treated using raw data recomputation is complex; show treated+untreated separately
    return r
rows = []; bold = []
for _, r in T1.iterrows():
    nm = r.Characteristic.replace('>=', '≥')
    if nm in ('Mother (first trimester)', 'Child'): bold.append(len(rows)); rows.append([nm, '', '', '']); continue
    rows.append([nm, f"{r['No treatment']}; {r['Treatment']}", r['Not included'], '' if r.p_incl == '' else pv(float(r.p_incl))])
para(d, '', after=6); para(d, '**Table S3.** Singleton children included (n = 870; shown as untreated; treated) and not included (n = 2,220) in the main analysis.', 'left', after=3)
table(d, ['Characteristic', 'Included: untreated; treated', 'Not included', 'P'], rows, [6.0, 5.2, 3.0, 1.6], bold_rows=bold, size=8.5)
para(d, 'Mean (SD) or n (%). P: comparison of all included with not-included children (Mann–Whitney or chi-square). Not included: no 5-year form (follow-up ongoing or lost) or no valid dental-care answer. Retention among the 2,201 singleton mothers with any child record was 35–43% across SES quintiles and 38–42% across education levels.', 'left', size=8.5)
# ---------------- Table S4
SE = json.load(open(O + 'sensitivity.json')); SJ = json.load(open(O + 'strengthen.json')); CR = SJ['center_rural']
T = json.load(open(O + 'tables23.json'))
g = lambda v: f'{v[0]:.2f} ({v[1]:.2f}–{v[2]:.2f})'
rows = [['SES, per quintile higher', g(SE['SES trend']['MI']), g(SE['SES trend']['MI+IPW']), g(SE['SES trend']['complete case']), g(CR['SES +center+rural']), g(T['pulp5']['ses_trend']['ses_trend'])],
        ['University vs below diploma', g(SE['University']['MI']), g(SE['University']['MI+IPW']), g(SE['University']['complete case']), g(CR['Univ +center+rural']), g(T['pulp5']['educ']['C(educ_c)[T.2]'])],
        ['Maternal decayed teeth, per 2', g(SE['Maternal decayed per 2']['MI']), g(SE['Maternal decayed per 2']['MI+IPW']), g(SE['Maternal decayed per 2']['complete case']), g(CR['Maternal D2 +center']), g(R2.set_index('term').loc['D2', ['RR', 'lo', 'hi']].tolist())],
        ['Visit for a dental problem: university', g(SE['Visit: university']['MI']), g(SE['Visit: university']['MI+IPW']), '', g(CR['Univ visit +center+rural']), '']]
landscape_section(d)
para(d, '**Table S4.** Sensitivity analyses for the main associations: risk ratios (95% CI).', 'left', after=3)
table(d, ['Exposure', 'Main (multiple imputation)', 'Inverse-probability weighted', 'Complete cases', '+ center and rural-life history', 'Pulp therapy or extraction'], rows, [6.0, 3.8, 3.8, 3.5, 3.8, 3.8], size=8.5)
para(d, 'Inverse-probability weights for having 5-year dental data were estimated with logistic regression on SES quintile, education, age, DMFT, decayed and filled teeth, recruitment center, gravidity and water intake among 2,201 mothers with a child record (weights 0.67–1.39). Visit outcome in this table: any dental visit for a dental problem at 3, 4 or 5 years (main sensitivity set).', 'left', size=8.5)
# ---------------- Table S5
rows = []; bold = []; cur = None
for _, r in R2.iterrows():
    if r.domain != cur: cur = r.domain; bold.append(len(rows)); rows.append([cur, '', '', ''])
    rows.append(['   ' + r.exposure.replace('>=', '≥'), fr(r), pv(r.p), qv(r.q)])
portrait_section(d)
para(d, '**Table S5.** All exposures: adjusted risk ratios for pulp therapy or extraction by age 5 (n = 870; 165 events).', 'left', after=3)
table(d, ['Exposure', 'Adjusted RR (95% CI)', 'P', 'q'], rows, [8.4, 3.6, 1.6, 1.4], bold_rows=bold, size=8.5)
para(d, 'As in Table S1.', 'left', size=8.5)
# ---------------- Table S6
E = json.load(open(O + 'extra_results.json')); SP = json.load(open(O + 'specificity.json'))
h = lambda v: f'{v[0]:.2f} ({v[1]:.2f}–{v[2]:.2f})'
rows = []; bold = []
def sec(t): bold.append(len(rows)); rows.append([t, '', ''])
sec('Child sugar intake and treatment by 5 years')
for k, lab_ in [('Child sugary foods/drinks at 4 y, per time/day', 'Sugary foods and drinks at 4 years, per time/day'), ('Child sugary foods/drinks at 5 y, per time/day', 'Sugary foods and drinks at 5 years, per time/day'),
                ('Child sugary drinks at 4 y, per time/day', 'Sugary drinks at 4 years, per time/day'), ('Child sugary drinks at 5 y, per time/day', 'Sugary drinks at 5 years, per time/day'),
                ('Child sugary foods/drinks at 4 y -> pulp/extraction', 'Sugar at 4 years → pulp therapy or extraction'), ('Child sugary foods/drinks at 4 y -> dental visit', 'Sugar at 4 years → any dental visit 3–5 years'),
                ('sugar 4y, SES Q1-3', 'Sugar at 4 years, SES quintiles 1–3'), ('sugar 4y, SES Q4-5', 'Sugar at 4 years, SES quintiles 4–5')]:
    rows.append(['   ' + lab_, h(E[k]), f'{E[k][4]}'])
p_ = SJ['prospective_sugar4_visit5']; rows.append(['   Sugar at 4 years → visit at 5 years, not adjusted for brushing', h(p_), f'{p_[4]}'])
sec('Negative-control exposures at 4 years, per SD of times/day')
for k, lab_ in [('sugar', 'Sugary foods and drinks'), ('fruit', 'Fruit'), ('vegetables', 'Vegetables'), ('staples', 'Staple foods'), ('protein', 'Protein foods'), ('dairy', 'Dairy'), ('water', 'Plain water'), ('total_nonsugar', 'Total non-sugary foods')]:
    rows.append(['   ' + lab_, h(SP[k]), f'{SP[k][4]}'])
rows.append(['   Sugar, adjusted for total non-sugary foods', h(SP['sugar | adj total_nonsugar']), f"{SP['sugar | adj total_nonsugar'][4]}"])
rows.append(['   Sugar, adjusted for fruit and vegetables', h(SP['sugar | adj fruit + vegetables']), f"{SP['sugar | adj fruit + vegetables'][4]}"])
sec('Sugar at 4 years and negative-control outcomes at 5 years, per time/day')
for k, lab_ in [('nc_multivit', 'Multivitamin use'), ('nc_zinc', 'Zinc use'), ('nc_antibiotic', 'Antibiotic use'), ('nc_antiallergy', 'Anti-allergy medicine use'), ('nc_hosp', 'Hospitalization')]:
    v = SJ['negative_control'][f'{k} | Child sugar at 4 y, per time/day']; rows.append(['   ' + lab_, h(v), f'{v[4]}'])
sec('Maternal vitamin D across pregnancy (three trimester questionnaires)')
for k, lab_ in [('Maternal vitamin D any time in pregnancy', 'Any use in pregnancy'), ('Maternal vitamin D >=3 months of pregnancy', 'Use for ≥ 3 months')]:
    rows.append(['   ' + lab_, h(E[k]), f'{E[k][4]}'])
para(d, '', after=6); para(d, '**Table S6.** Child sugar intake, specificity analyses and maternal vitamin D across pregnancy: risk ratios for dental treatment by age 5 unless stated.', 'left', after=3)
table(d, ['Exposure', 'RR (95% CI)', 'n'], rows, [10.0, 3.8, 1.6], bold_rows=bold, size=8.5)
para(d, 'Child sugar models adjusted for maternal age, SES quintile, education, gravidity, maternal DMFT, child sex and maternal brushing; negative-control exposure models additionally for child brushing at 3 years. Vitamin D models adjusted for age, SES quintile, education, gravidity, body mass index and dental visit in pregnancy. Available-case analysis within 20 imputed data sets.', 'left', size=8.5)
# ---------------- Table S7
Q = SP['qba_cells']; EV = SJ['evalues']
rows = [['Bias analysis (2,000 iterations)', '', ''],
        ['   Estimated true caries prevalence at 5 years', f"{100 * Q['true_prev'][0]:.0f}% ({100 * Q['true_prev'][1]:.0f}–{100 * Q['true_prev'][2]:.0f}%)", ''],
        ['   SES, per quintile: observed RR for treatment vs bias-adjusted RR for caries', '1.15 (1.05–1.25)', h(Q['ses_trend_RR'])],
        ['   Child sugar at 4 years, per time/day: observed vs bias-adjusted', h(E['Child sugary foods/drinks at 4 y, per time/day']), h(Q['sugar_RR_per_time'])],
        ['E-values', 'Point estimate', 'Confidence limit']]
for k, lab_ in [('University vs below diploma', 'University vs below diploma (RR 2.17)'), ('Mother all caries treated vs all untreated', 'Mother only restored vs only untreated caries (RR 1.94)'),
                ('Maternal decayed teeth, per 2', 'Maternal decayed teeth, per 2 (RR 0.87)'), ('Child sugar at 4 y, per time/day', 'Child sugar at 4 years, per time/day (RR 1.11)')]:
    rows.append(['   ' + lab_, f'{EV[k][0]:.2f}', f'{EV[k][1]:.2f}'])
para(d, '', after=6); para(d, '**Table S7.** Quantitative bias analysis for under-ascertainment of caries by the treatment outcome, and E-values.', 'left', after=3)
table(d, ['', 'Observed / estimate', 'Bias-adjusted'], rows, [9.2, 3.6, 3.6], bold_rows=(0, 4), size=8.5)
para(d, 'Bias-analysis assumptions in section S6. Values are medians (95% simulation intervals). Under the assumed rise in ascertainment with SES, the SES gradient in underlying caries is compatible with no gradient, i.e. the observed gradient in treatment could reflect access alone. E-value: minimum strength of association (risk-ratio scale) that an unmeasured confounder would need with both exposure and outcome to explain the estimate or its confidence limit.', 'left', size=8.5)
# ---------------- Table S8
G = pd.read_csv(O + 'long_by_group.csv')
A['b'] = 0
def pct(age, grp, lvl):
    x = G[(G.age == age) & (G.group == grp) & (G.level == lvl)]; return '' if x.empty else f'{x.pct.iloc[0]:.1f}'
rows = []; bold = []
for grp, title, levels in [('Education', 'Visit for a dental problem, by education', [(0.0, 'Below diploma'), (1.0, 'Diploma'), (2.0, 'University')]),
                           ('SES', 'Visit for a dental problem, by SES quintile', [(float(k), f'Q{k}') for k in range(1, 6)]),
                           ('Education_brush', 'Tooth-brushing, by education', [(0.0, 'Below diploma'), (1.0, 'Diploma'), (2.0, 'University')]),
                           ('SES_brush', 'Tooth-brushing, by SES quintile', [(float(k), f'Q{k}') for k in range(1, 6)])]:
    bold.append(len(rows)); rows.append([title, '', '', '', ''])
    for lv, nm in levels: rows.append(['   ' + nm] + [pct(a, grp, lv) for a in (2, 3, 4, 5)])
LD = json.load(open(O + 'long_results.json'))['desc']
rows.append(['All children: visit (n)', '', f"{LD['visit3']['pct']} ({LD['visit3']['n']:,})", f"{LD['visit4']['pct']} ({LD['visit4']['n']:,})", f"{LD['visit5']['pct']} ({LD['visit5']['n']:,})"])
rows.append(['All children: brushing (n)', f"{LD['brush2']['pct']} ({LD['brush2']['n']:,})", f"{LD['brush3']['pct']} ({LD['brush3']['n']:,})", f"{LD['brush4']['pct']} ({LD['brush4']['n']:,})", f"{LD['brush5']['pct']} ({LD['brush5']['n']:,})"])
para(d, '', after=6); para(d, '**Table S8.** Dental visits for a dental problem and tooth-brushing by child age, maternal education and SES (%).', 'left', after=3)
table(d, ['', '2 years', '3 years', '4 years', '5 years'], rows, [6.4, 2.4, 2.4, 2.4, 2.4], bold_rows=bold, size=8.5)
para(d, f"Percentages among singleton children with an answer at each age. Ever visited by 4 years among children with both 3- and 4-year answers: {LD['ever_by_4_complete']}%; by 5 years among children with all three answers: {LD['ever_by_5_complete']}%.", 'left', size=8.5)
# ---------------- Table S9
AC = json.load(open(O + 'access_results.json')); MU = AC['mutual (D, F; all mothers)']; LJ = json.load(open(O + 'long_results.json'))['models']
nm = {'ses_trend': 'SES, per quintile higher', 'C(educ_c)[T.2]': 'University vs below diploma', 'D2': 'Maternal decayed teeth, per 2', 'F2': 'Maternal filled teeth, per 2', 'brush_m2': 'Maternal brushing ≥ 2/day',
      'bw500': 'Birth weight, per 500 g', 'sweets_daily': 'Daily sweet foods at 12 months', 'brush3_yes': 'Tooth-brushing at 3 years', 'C(grav_c)[T.2]': 'Gravidity 2 vs 1'}
rows = [['Mutually adjusted model, treatment by 5 years (n = 870)', '']]
for k, v in MU.items(): rows.append(['   ' + nm[k], h(v)])
rows.append(['Additional longitudinal models (dental visit at 3–5 years)', ''])
rows.append(['   Daily sweet foods at 12 months (+ Model 2)', h(LJ['M4 sweets12']['sweets_daily'])])
rows.append(['   Sugary foods/drinks at the same wave, 4–5 years, per time/day', h(LJ['M5 sugar']['sug_t'])])
rows.append(['   Sugar at 4 years → visit at 5 years, per time/day (+ brushing)', h(LJ['M6 sugar lag']['sug_lag'])])
para(d, '', after=6); para(d, '**Table S9.** Mutually adjusted model and additional longitudinal models: risk ratios (95% CI).', 'left', after=3)
table(d, ['', 'RR (95% CI)'], rows, [10.5, 4.0], bold_rows=(0, len(MU) + 1), size=8.5)
para(d, 'Mutually adjusted model: all listed variables plus maternal age, gravidity and child sex, pooled over 20 imputed data sets. Longitudinal models as in Table 4 (Model 2 covariates).', 'left', size=8.5)
d.save('out/Supplementary_file_1.docx'); print('ok')
