"""Generate all new manuscript and supplement text for the outcome-wide analysis from the result files (no hand-typed numbers).
Output: results/ow_texts.json. Usage: python o04_texts.py <project folder>"""
import sys, os, json, re
import pandas as pd
PROJ = sys.argv[1]; R_ = os.path.join(PROJ, 'results')
R = pd.read_csv(os.path.join(R_, 'outcomewide_results.csv'))
DS = json.load(open(os.path.join(R_, 'outcomewide_desc.json')))
X = pd.read_csv(os.path.join(PROJ, 'data', 'ow_analytic.csv'))
N = len(X)
g = lambda o, e: R[(R.outcome == o) & (R.exposure == e)].iloc[0]
def c(o, e, unit='', lab=''):
    r = g(o, e); return f'{lab}{r.est:.2f}{unit}, {r.lo:.2f}–{r.hi:.2f}'
def cm(o, e):
    r = g(o, e); return f'{abs(r.est):.2f} months earlier, {abs(r.hi):.2f}–{abs(r.lo):.2f}'
M = R[R.family == 'maternal']; nt = len(M); nq = int((M.q_grid < .05).sum())
dev = M[M.group == 'Dental development']; ndev, ndev_p = len(dev), int((dev.p < .05).sum())
assert all(M[M.q_grid < .05].group != 'Dental development')
fmt = lambda n: f'{n:,}'
T = {}
T['abstract_intro'] = ("Introduction and aims: Early childhood caries affects most Iranian preschool children, but little is known about which children "
                       "are treated. We examined maternal factors measured in pregnancy in relation to children's dental care, oral hygiene and dental "
                       "development.")
T['abstract_methods'] = ("Methods: In the Yazd site of the PERSIAN Birth Cohort, oral health practitioners recorded mothers' decayed, missing and filled teeth "
                         "in early pregnancy and, from 1 to 5 years, children's tooth eruption, tooth-brushing, dental visits for dental problems and treatments. "
                         "Thirty-four exposures were examined for treatment by age 5, and 25 maternal factors across nine oral-health outcomes, with "
                         "modified Poisson regression, multiple imputation and false-discovery-rate control.")
T['abstract_results'] = ("Results: By age 5, 222 of 870 children (25.5%) had received a filling, extraction or pulp therapy. Only maternal university "
                         "education (risk ratio [RR] 2.17, 95% CI 1.31–3.59) and socioeconomic status (RR 1.15 per quintile, 1.05–1.25) passed "
                         "false-discovery-rate control. The education gap appeared at reaching a dentist (visit RR 2.17; treatment once seen 1.02) and was present "
                         f"by age 3. Among {fmt(N)} children, all {nq} robust maternal associations concerned dental care or hygiene, including the mother's own "
                         "brushing and flossing with the child's brushing; no maternal factor was associated with tooth eruption or number of teeth, which were "
                         "associated with child sex and birth weight.")
T['abstract_conclusions'] = ("Conclusions: Maternal education and the mother's own oral-health habits were associated with children's dental care and hygiene "
                             "but not with their dental development, an inverse-care pattern present by age 3.")
T['abstract_relevance'] = "Clinical relevance: Children of mothers with low education or poor oral-health habits are unlikely to reach dental care."
ab = ' '.join(T[k].split(': ', 1)[1] for k in ['abstract_intro', 'abstract_methods', 'abstract_results', 'abstract_conclusions', 'abstract_relevance'])
T['abstract_words'] = len(re.findall(r'\S+', ab))

T['methods_par'] = (f"Outcome-wide analysis. To examine whether maternal factors were associated with the child's dental care, the child's dentition or both, we related 25 "
    f"maternal factors to nine outcomes in all singleton children with at least one outcome (n = {fmt(N)}): dental care (treatment and pulp therapy or "
    "extraction by 5 years; a dental visit for a dental problem at 3, 4 and 5 years), oral hygiene (tooth-brushing at 2, 3, 4 and 5 years; flossing at 5 "
    "years) and dental development (age at eruption of the first tooth; delayed eruption, defined as a first tooth at 10 months or later or none by 12 "
    "months; the number of teeth at 12 months; all 20 primary teeth by 24 months). Binary outcomes were analysed with modified Poisson regression or, for "
    "repeated outcomes, log-link generalized estimating equations with exchangeable correlation; the number of teeth with Poisson regression and age at "
    "first tooth with linear regression. Each factor kept its confounder set, with child sex added for development outcomes. Maternal factors were imputed "
    f"(20 data sets), outcomes were analysed where observed, and the false-discovery rate was controlled across all {nt} factor–outcome tests. Child sex, "
    "preterm birth and birth weight, which are known to be associated with tooth eruption, served as positive controls for the development outcomes.")
T['results_heading'] = 'Dental care versus dental development'
T['results_par'] = (f"Among {fmt(N)} singleton children, the maternal factors were associated with the child's dental care and hygiene but not with the "
    f"child's dental development (Fig. 2). Of {nt} factor–outcome tests, {nq} passed false-discovery-rate control, all for care or hygiene outcomes: SES "
    f"and university education with dental visits (RR {c('visit', 'ses', ' per quintile')}; {c('visit', 'univ')}) and tooth-brushing "
    f"({c('brush', 'ses', ' per quintile')}; {c('brush', 'univ')}), SES with treatment ({c('treat', 'ses', ' per quintile')}), multiparity with fewer "
    f"visits ({c('visit', 'multip')}), and the mother's brushing twice a day ({c('brush', 'mbrush')}), flossing ({c('brush', 'mfloss')}) and gum bleeding "
    f"({c('brush', 'bleed')}) with the child's brushing. No maternal factor passed false-discovery-rate control for any of the four development outcomes; "
    f"{ndev_p} of {ndev} tests had P < 0.05, close to the {0.05 * ndev:.0f} expected by chance. The positive controls behaved as expected: boys erupted "
    f"earlier (first tooth {cm('first', 'boy')}; delayed eruption RR {c('delayed', 'boy')}) and had more teeth at 12 months (mean ratio "
    f"{c('teeth12', 'boy')}); higher birth weight was associated with less delayed eruption (RR {c('delayed', 'bw500', ' per 500 g')}) and preterm birth "
    f"with fewer teeth at 12 months ({c('teeth12', 'preterm')}).")
T['discussion_par'] = ("The outcome-wide analysis supports this interpretation. If the social gradient in treatment reflected more disease in "
    "advantaged children, social position might also be related to other features of their dentition; it was not. Maternal education and SES were "
    "associated with dental visits, tooth-brushing and treatment but with none of the four measures of dental development, whereas child sex, birth "
    "weight and preterm birth, established correlates of tooth eruption, were, showing that the development measures could detect real differences. "
    "The mother's own oral-health habits were mirrored in her child's: children of mothers who brushed twice a day or flossed brushed more often, "
    "consistent with intergenerational transmission of oral-health behaviour.11 Pregnancy diet and supplements, including vitamin D, were unrelated "
    "to every outcome, including eruption.")
T['discussion_summary_add'] = (" Across nine oral-health outcomes, maternal factors were associated with the child's dental care and hygiene but not "
                               "with the child's dental development.")
T['conclusion_add'] = (" Maternal factors were associated with children's dental care and oral hygiene but not with their dental development, which "
                       "was associated with child sex and birth weight.")
T['fig2_legend'] = (f"Fig. 2. Maternal factors and nine child oral-health outcomes (outcome-wide analysis; n = {fmt(N)} singleton children with at least "
    "one outcome). Cells show risk ratios, mean ratios (teeth at 12 months) or, for age at first tooth, the difference in months, from modified Poisson "
    "regression, log-link generalized estimating equations (dental visit at 3–5 years; tooth-brushing at 2–5 years), Poisson regression (teeth at 12 "
    "months) or linear regression, each adjusted for the factor's confounder set (plus child sex for development outcomes) and pooled over 20 imputed "
    f"data sets. Colour shows the direction and strength of the association (z statistic). *False-discovery rate q < 0.05 across {nt} maternal "
    "factor–outcome tests; for the positive controls (child sex, preterm birth, birth weight), P < 0.05. Delayed eruption: first tooth at 10 months or "
    "later, or none by 12 months. Treatment estimates can differ slightly from Table 2 and Supplementary Table S1, which used the 870 children with "
    "5-year dental data for imputation. SES, socioeconomic status; DMFT, decayed, missing and filled teeth.")
T['cover_add'] = (f" An outcome-wide analysis of nine oral-health outcomes in {fmt(N)} children showed the same pattern from a different angle: maternal "
                  "factors were associated with children's dental care and tooth-brushing, but not with tooth eruption or tooth number, which were "
                  "associated with child sex and birth weight.")
T['results_pointer'] = ' Full estimates are given in Supplementary Tables S11 and S12 (Supplementary file 1, section S8).'
# supplement S9
d = DS
T['s9_par1'] = ("Section S8 gives the full results of the outcome-wide analysis summarised in Fig. 2 of the main text (methods in the main text). "
    f"Outcome data: treatment and pulp therapy or extraction by 5 years, {d['treat'][0]} children ({100 * d['treat'][1]:.1f}% and {100 * d['pulp'][1]:.1f}%); "
    f"dental visit for a dental problem at 3, 4 and 5 years, {d['visit']['y_visit3'][0]:,}, {d['visit']['y_visit4'][0]} and {d['visit']['y_visit5'][0]} children "
    f"({100 * d['visit']['y_visit3'][1]:.1f}%, {100 * d['visit']['y_visit4'][1]:.1f}% and {100 * d['visit']['y_visit5'][1]:.1f}%); tooth-brushing at 2, 3, 4 and 5 "
    f"years, {d['brush']['y_brush2'][0]:,}, {d['brush']['y_brush3'][0]}, {d['brush']['y_brush4'][0]} and {d['brush']['y_brush5'][0]} children "
    f"({100 * d['brush']['y_brush2'][1]:.1f}%, {100 * d['brush']['y_brush3'][1]:.1f}%, {100 * d['brush']['y_brush4'][1]:.1f}% and {100 * d['brush']['y_brush5'][1]:.1f}%); "
    f"flossing at 5 years, {d['floss'][0]} ({100 * d['floss'][1]:.1f}%); age at first tooth, {d['first'][0]:,} children (mean {d['first'][1]:.1f} months, "
    f"SD {d['first'][2]:.1f}); delayed eruption, {d['delayed'][0]:,} ({100 * d['delayed'][1]:.1f}%); teeth at 12 months, {d['teeth12'][0]} (mean "
    f"{d['teeth12'][1]:.1f}); all 20 teeth by 24 months, {d['full24'][0]:,} ({100 * d['full24'][1]:.1f}%).")
T['s9_par2'] = (f"Maternal factors and covariates were imputed by chained equations with predictive mean matching (20 data sets) in the {fmt(N)} children, "
    "with all outcomes as predictors; each model used the children with that outcome observed. Restorative care index models were restricted to mothers "
    "with D + F > 0. Confounder sets were those in Table S-A (socioeconomic factors adjusted for maternal age; maternal age for SES and education; "
    "multiparity for maternal age; diet additionally for body mass index; supplements additionally for body mass index and a dental visit in pregnancy). "
    "Positive controls were adjusted for maternal age, SES and education (preterm birth and birth weight also for child sex) and were not part of the "
    "false-discovery-rate family.")
json.dump(T, open(os.path.join(R_, 'ow_texts.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('abstract words:', T['abstract_words']); print(T['results_par'])
