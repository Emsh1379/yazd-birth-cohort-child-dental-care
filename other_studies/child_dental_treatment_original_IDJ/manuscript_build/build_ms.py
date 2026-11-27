import json, re, sys, pandas as pd, numpy as np
from scipy import stats
sys.path.insert(0, '.')
from common import *
import content as C
from refs import REFS
O = '/home/claude/child/out/'
# ---------------- citation numbering
order = []
def cite(text):
    def rep(m):
        keys = [k.strip() for k in m.group(1).split(',')]
        nums = []
        for k in keys:
            assert k in REFS, k
            if k not in order: order.append(k)
            nums.append(order.index(k) + 1)
        nums = sorted(nums); out = []; i = 0
        while i < len(nums):
            j = i
            while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1: j += 1
            out.append(f'{nums[i]}–{nums[j]}' if j - i >= 2 else (f'{nums[i]},{nums[j]}' if j == i + 1 else f'{nums[i]}'))
            i = j + 1
        return '^' + ','.join(out) + '^'
    return re.sub(r'\{([a-z0-9_, ]+)\}', rep, text)
WORDS = {'main': 0}
def body(d, items, count=True):
    for it in items:
        if isinstance(it, tuple):
            d.add_heading(it[1], level=2)
        else:
            t = cite(it); para(d, t)
            if count: WORDS['main'] += len(re.sub(r'\^[^^]+\^', '', t).split())
d = new_doc()
assert len(C.TITLE) <= 150 and len(C.SHORT) <= 45, (len(C.TITLE), len(C.SHORT))
para(d, C.TITLE, 'center', bold=True, size=14, after=12)
d.add_heading('Abstract', level=1)
aw = 0
for h, t in C.ABSTRACT:
    para(d, f'**{h}:** {t}'); aw += len((h + ' ' + t).split())
para(d, f'**Keywords:** {C.KEYWORDS}')
print('abstract words', aw)
d.add_heading('Introduction', level=1); body(d, C.INTRO)
d.add_heading('Methods', level=1); body(d, C.METHODS)
d.add_heading('Results', level=1); body(d, C.RESULTS)
d.add_heading('Discussion', level=1); body(d, C.DISCUSSION)
d.add_heading('Conclusion', level=1); body(d, [C.CONCLUSION])
print('main text words', WORDS['main'])
BACK = [
 ('Supplementary material', None),
 ('', '**Supplementary file 1.** Supplementary methods and results (.docx): outcome questions and coding, directed acyclic graph and adjustment sets, multiple imputation and missing data, all exposure estimates (crude and adjusted) for both outcomes, comparison of included and not-included children, sensitivity analyses, child sugar intake and specificity analyses, bias analysis and E-values, and additional longitudinal results.'),
 ('', '**Supplementary file 2.** STROBE checklist (.docx).'),
 ('', '**Supplementary file 3.** Analysis code (.zip): Python scripts for data preparation, statistical analysis, tables and figures.'),
 ('Ethics statement', 'This study followed the ethical principles of the Declaration of Helsinki and complied with all applicable institutional and national guidelines and regulations. The Yazd site of the PERSIAN Birth Cohort, from which the data were obtained, was approved by the Ethics Committee of Shahid Sadoughi University of Medical Sciences, Yazd, Iran (approval reference IR.SSU.REC.1393.070; project number 4044). Written informed consent was obtained from every mother, for herself and her child, before enrollment.'),
 ('Data availability statement', 'The data are owned by the PERSIAN Birth Cohort and are not publicly available because of participant privacy; they are available from the cohort on reasonable request and with the approval of its data access committee. The analysis code is provided in Supplementary file 3.'),
 ('Funding', 'This research did not receive any specific grant from funding agencies in the public, commercial, or not-for-profit sectors.'),
 ('Declaration of competing interest', 'The authors declare that they have no known competing financial interests or personal relationships that could have appeared to influence the work reported in this paper.'),
 ('Declaration of generative AI and AI-assisted technologies in the manuscript preparation process', 'During the preparation of this work the authors used Claude (Anthropic) to assist with writing and checking the statistical analysis code, preparing tables and figures, and editing the language of the manuscript. After using this tool, the authors reviewed and edited the content as needed and take full responsibility for the content of the published article. The tool was not used to generate or alter data.'),
]
for h, t in BACK:
    if h: d.add_heading(h, level=1)
    if t: para(d, t)
d.add_heading('References', level=1)
# references after numbering (tables cite nothing)
for i, k in enumerate(order, 1):
    p = para(d, f'{i}.\t{REFS[k]}', 'left'); p.paragraph_format.left_indent = Cm(0.8); p.paragraph_format.first_line_indent = Cm(-0.8)
unused = [k for k in REFS if k not in order]; print('refs', len(order), 'unused', unused)
# ---------------- tables
A = pd.read_csv(O + 'child_analytic.csv', dtype={'PID': str}); A = A[A.twin.fillna(0) == 0]
S = A[A.has5 == 1].copy()
T1 = pd.read_csv(O + 'table1.csv').fillna('')
T1 = T1[~T1.Characteristic.str.contains('Rural|Breastfeeding')]
def pf(p):
    if p == '' or p is None: return ''
    p = float(p); return '<0.001' if p < 0.001 else f'{p:.3f}' if p < 0.01 else f'{p:.2f}'
rows = []; bold = []
for _, r in T1.iterrows():
    name = r.Characteristic.replace('>=', '≥').replace('(<37', '(< 37')
    if name in ('Mother (first trimester)', 'Child'): bold.append(len(rows)); rows.append([name, '', '', '']); continue
    rows.append([name, r['No treatment'], r['Treatment'], pf(r.p_treat)])
# breastfeeding median (IQR)
a, b = S.loc[S.ctx5 == 0, 'bf_dur_m'].dropna(), S.loc[S.ctx5 == 1, 'bf_dur_m'].dropna()
ins = [i for i, r in enumerate(rows) if r[0].startswith('Tooth-brushing')][0]
rows.insert(ins, ['Breastfeeding duration, months, median (IQR)', f'{a.median():.0f} ({a.quantile(.25):.0f}–{a.quantile(.75):.0f})', f'{b.median():.0f} ({b.quantile(.25):.0f}–{b.quantile(.75):.0f})', pf(stats.mannwhitneyu(a, b).pvalue)])
page_break(d)
para(d, '**Table 1.** Characteristics of mothers and children by dental treatment (filling, extraction or pulp therapy) by age 5 years (n = 870).', 'left', after=4)
t = table(d, ['Characteristic', 'No treatment (n = 648)', 'Treatment (n = 222)', 'P'], rows, [7.6, 3.4, 3.4, 1.6], bold_rows=bold)
para(d, 'Mean (SD) or n (%) unless stated; percentages exclude missing values. P: Mann–Whitney or chi-square test. DMFT: decayed, missing and filled teeth, recorded by oral health practitioners at the first-trimester visit. Restorative care index: F/(D + F) × 100 in mothers with D + F > 0. Dental visit during pregnancy: missing for 111 mothers; tooth-brushing at 5 years: asked of 580 children; other variables missing for < 7%.', 'left', size=9, spacing=1.0)
# ---- Table 2
T = json.load(open(O + 'tables23.json'))
cnt = lambda m: f'{int(S.loc[m, "ctx5"].sum())}/{int(m.sum())} ({100 * S.loc[m, "ctx5"].mean():.1f})'
df_ = S.D + S.F; S.loc[S.dmft_implausible == 1, ['D', 'F']] = np.nan
grp = pd.Series(np.select([(S.D + S.F) == 0, S.D == 0, S.F == 0], ['none', 'all_treated', 'all_untreated'], 'mixed'), index=S.index).where(S.D.notna() & S.F.notna())
R = []; B = []; I = []
def sec(name): B.append(len(R)); R.append([name, '', '', ''])
sec('Maternal education')
R.append(['   Below diploma', cnt(S.educ3 == 0), '1 (reference)', '1 (reference)'])
for k, lab in [(1, 'Diploma'), (2, 'University')]:
    t_ = f'C(educ_c)[T.{k}]'; R.append([f'   {lab}', cnt(S.educ3 == k), f(T['ctx5']['educ'][t_]), f(T['pulp5']['educ'][t_])])
sec('Socioeconomic status quintile')
R.append(['   Q1 (lowest)', cnt(S.ses_q5 == 1), '1 (reference)', '1 (reference)'])
for k in (2, 3, 4, 5):
    t_ = f'C(ses_c)[T.{k}]'; R.append([f'   Q{k}' + (' (highest)' if k == 5 else ''), cnt(S.ses_q5 == k), f(T['ctx5']['ses'][t_]), f(T['pulp5']['ses'][t_])])
R.append(['   Per quintile higher', '', f(T['ctx5']['ses_trend']['ses_trend']), f(T['pulp5']['ses_trend']['ses_trend'])])
sec("Mother's caries pattern (first trimester)")
R.append(['   Only untreated caries (D ≥ 1, F = 0)', cnt(grp == 'all_untreated'), '1 (reference)', '1 (reference)'])
for k, lab in [('mixed', 'Untreated and restored caries'), ('all_treated', 'Only restored caries (D = 0, F ≥ 1)'), ('none', 'No decayed or filled teeth')]:
    t_ = f"C(care_grp, Treatment('all_untreated'))[T.{k}]"; R.append([f'   {lab}', cnt(grp == k), f(T['ctx5']['care_grp'][t_]), f(T['pulp5']['care_grp'][t_])])
R.append(['   Restorative care index, per 25 points', '', f(T['ctx5']['care4']['care4']), f(T['pulp5']['care4']['care4'])])
sec("Mother's teeth (mutually adjusted)")
for k, lab in [('D2', 'Decayed teeth, per 2'), ('M2', 'Missing teeth, per 2'), ('F2', 'Filled teeth, per 2')]:
    R.append([f'   {lab}', '', f(T['ctx5']['DF'][k]), f(T['pulp5']['DF'][k])])
para(d, '', after=6)
page_break(d)
para(d, "**Table 2.** Maternal socioeconomic position, the mother's own caries pattern and dental treatment of her child by age 5 years (n = 870).", 'left', after=4)
table(d, ['', 'Treated/total (%)', 'Any treatment, RR (95% CI)', 'Pulp therapy or extraction, RR (95% CI)'], R, [6.8, 3.0, 3.6, 3.6], bold_rows=B)
para(d, "RR: risk ratio from modified Poisson regression, pooled over 20 imputed data sets. Education and SES: adjusted for maternal age. Caries pattern, care index and teeth: adjusted for age, SES quintile, education and gravidity; D, M and F entered together. Restorative care index: F/(D + F) in mothers with D + F > 0 (n = 836). Caries pattern was missing for 57 mothers (counts shown for observed data). Any treatment: filling, extraction or pulp therapy (222 children); pulp therapy or extraction: 165 children.", 'left', size=9, spacing=1.0)
# ---- Table 3
SJ = json.load(open(O + 'strengthen.json')); NC = SJ['negative_control']; DC = T['decomp']
R = []; B = []
R.append(['A. Steps of the care pathway', 'Visit for a dental problem by 5 years (n = 870)', 'Treatment among children who visited (n = 273)', 'Treatment by 5 years (n = 870)']); B.append(0)
for k, lab in [('diploma', 'Diploma vs below diploma'), ('univ', 'University vs below diploma'), ('ses', 'SES, per quintile higher'), ('care4', 'Maternal restorative care index, per 25 points'), ('D2', 'Maternal decayed teeth, per 2')]:
    R.append(['   ' + lab, f(DC[k]['visit']), f(DC[k]['treat_given_visit']), f(DC[k]['treat'])])
B.append(len(R)); R.append(['B. Negative-control outcomes at 5 years', 'Prevalence, %', 'SES, per quintile higher', 'University vs below diploma'])
for k, lab in [('nc_multivit', 'Multivitamin use'), ('nc_zinc', 'Zinc supplement use'), ('nc_antibiotic', 'Antibiotic use'), ('nc_antiallergy', 'Anti-allergy medicine use'), ('nc_hosp', 'Hospitalization')]:
    s_ = NC[f'{k} | SES per quintile']; u_ = NC[f'{k} | University vs below diploma']
    R.append(['   ' + lab, f'{100 * s_[5]:.1f}', f(s_), f(u_)])
page_break(d)
para(d, '**Table 3.** Where the socioeconomic gap arises: steps of the care pathway and negative-control outcomes.', 'left', after=4)
table(d, [], R, [6.4, 3.5, 3.6, 3.5], bold_rows=B, rule_rows=B)
para(d, 'Risk ratios (95% CI) from modified Poisson regression, pooled over 20 imputed data sets. Education and SES adjusted for maternal age; care index and decayed teeth adjusted for age, SES, education and gravidity (decayed teeth also for missing and filled teeth). Treatment (filling, extraction or pulp therapy) was asked only of children who had visited a dentist for a dental problem, so the treatment RR is approximately the product of the RRs of the first two steps. Negative-control outcomes: medicines used and hospitalization reported at 5 years; they are driven either by purchase decisions (multivitamins, zinc) or by illness (antibiotics, anti-allergy medicines, hospitalization).', 'left', size=9, spacing=1.0)
# ---- Table 4
LJ = json.load(open(O + 'long_results.json'))['models']
R = []; B = []
def sec(name): B.append(len(R)); R.append([name, '', ''])
sec('Ever visited a dentist for a dental problem, reported at 3, 4 and 5 years')
M = LJ['M1 SES']; R.append(['Model 1: SES, per quintile higher', f(M['ses']), f"{M['_n'][0]:,}/{M['_n'][1]:,}"])
R.append(['   Age 4 vs 3 years', f(M['C(wave)[T.4]']), '']); R.append(['   Age 5 vs 3 years', f(M['C(wave)[T.5]']), ''])
M = LJ['M1 educ']; R.append(['Model 1: education, diploma vs below diploma', f(M['C(educ3)[T.1.0]']), f"{M['_n'][0]:,}/{M['_n'][1]:,}"])
R.append(['   University vs below diploma', f(M['C(educ3)[T.2.0]']), ''])
M = LJ['M2 maternal']; R.append(["Model 2: + mother's teeth", '', f"{M['_n'][0]:,}/{M['_n'][1]:,}"])
for k, lab in [('ses', 'SES, per quintile higher'), ('C(educ3)[T.2.0]', 'University vs below diploma'), ('D2', 'Maternal decayed teeth, per 2'), ('F2', 'Maternal filled teeth, per 2')]:
    R.append(['   ' + lab, f(M[k]), ''])
M = LJ['M3 brushing']; R.append(['Model 3: + child brushing at the previous wave', f(M['brush_lag']), f"{M['_n'][0]:,}/{M['_n'][1]:,}"])
M = LJ['M7 SESxage']; R.append(['Change in SES gradient per year of age (interaction)', f(M['ses:tc']), f"{M['_n'][0]:,}/{M['_n'][1]:,}"])
M = LJ['M7 educxage']; R.append(['Change in university RR per year of age (interaction)', f(M['univ:tc']), f"{M['_n'][0]:,}/{M['_n'][1]:,}"])
M = LJ['S complete 3 waves']; R.append(['Children with all three waves: SES, per quintile', f(M['ses']), f"{M['_n'][0]:,}/{M['_n'][1]:,}"])
R.append(['   University vs below diploma', f(M['C(educ3)[T.2.0]']), ''])
sec('Tooth-brushing reported at 2, 3, 4 and 5 years')
M = LJ['Brushing']
for k, lab in [('C(educ3)[T.2.0]', 'University vs below diploma'), ('ses', 'SES, per quintile higher'), ('brush', 'Maternal brushing frequency, per category'), ('C(wave)[T.5]', 'Age 5 vs 2 years')]:
    R.append(['   ' + lab, f(M[k]), f"{M['_n'][0]:,}/{M['_n'][1]:,}" if k == 'C(educ3)[T.2.0]' else ''])
page_break(d)
para(d, '**Table 4.** Dental visits and tooth-brushing from 2 to 5 years of age: generalized estimating equations.', 'left', after=4)
table(d, ['', 'RR (95% CI)', 'Children/observations'], R, [9.6, 3.8, 3.4], bold_rows=B)
para(d, 'RR: risk ratio from log-link generalized estimating equations with exchangeable correlation and robust variance, adjusted for wave (child age), maternal age, gravidity and child sex; Model 2 adds SES, education and maternal decayed and filled teeth; Model 3 adds child brushing reported at the previous wave. Brushing model adjusted for wave, education, SES, maternal age, gravidity, child sex and maternal brushing frequency. Available-case analysis.', 'left', size=9, spacing=1.0)
# ---- figure legends
page_break(d)
d.add_heading('Figure legends', level=1)
for t_ in ['**Fig. 1.** Flow of participants. PERSIAN, Prospective Epidemiological Research Studies in IrAN.',
           '**Fig. 2.** Exposure-wide analysis of 34 maternal and child factors and dental treatment (filling, extraction or pulp therapy) by age 5 years (n = 870). Adjusted risk ratios (RR) with 95% confidence intervals from modified Poisson regression, each adjusted for its own confounder set and pooled over 20 imputed data sets; q, Benjamini–Hochberg false-discovery-rate adjusted P value. Filled squares: q < 0.05. SES, socioeconomic status; DMFT, decayed, missing and filled teeth.',
           '**Fig. 3.** Children who had ever visited a dentist for a dental problem, reported at 3, 4 and 5 years (A) and reported tooth-brushing at 2 to 5 years (B), by maternal education. Points are observed percentages with 95% confidence intervals among children with an answer at each age.']:
    para(d, t_)
d.save('out/Manuscript_anonymized.docx'); json.dump(order, open('out/ref_order.json', 'w'))
print('saved')
