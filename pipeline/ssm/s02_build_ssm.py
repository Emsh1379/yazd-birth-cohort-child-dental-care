"""Reformat the final (IDJ) package for SSM - Population Health (Elsevier), following its guide for authors (read 9 Nov 2026):
double-anonymized review; APA 7 author-date references (list alphabetical); numbered sections; abstract <= 250 words;
1-7 keywords; highlights 3-5 bullets <= 85 characters in a separate file; acknowledgements only on the title page;
total length <= 9,000 words including abstract, tables, figures and references.
Inputs : IDJ_final_submission/ (corrected package), ssm/refs_crossref.json (s01_crossref.py)
Output : SSM_PH_submission/ and SSM_PH_submission.zip
Usage  : python s02_build_ssm.py <project folder> <original IDJ package folder>
"""
import sys, os, re, json, copy, shutil, zipfile, unicodedata
import docx, docx.text.paragraph
from docx.shared import Inches, Pt
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
sys.stdout.reconfigure(encoding='utf-8')
PROJ, PKG = sys.argv[1], sys.argv[2]
SRC = os.path.join(PROJ, 'IDJ_final_submission'); OUT = os.path.join(PROJ, 'SSM_PH_submission')
if os.path.exists(OUT): shutil.rmtree(OUT)
os.makedirs(OUT)
CR = json.load(open(os.path.join(PROJ, 'ssm', 'refs_crossref.json'), encoding='utf-8'))
TITLE = "Maternal factors are linked to children's dental care but not dental development: a prospective Iranian birth cohort"

# ======================================================================= references (APA 7)
YEAR = {1: 2021, 2: 2024, 3: 2025, 4: 2026, 5: 2019, 6: 2022, 7: 1971, 8: 2018, 9: 2012, 10: 2013, 11: 2018, 12: 2011, 13: 2016, 14: 2015, 15: 2026,
        16: 2021, 17: 2007, 18: 2025, 19: 2019, 20: 2004, 21: 2002, 22: 1987, 23: 1995, 24: 2010, 25: 1986, 26: 2017, 27: 2014, 28: 2020}
TITLES = {  # sentence case, from the verified Vancouver list (capital after a colon, as APA requires)
 1: 'The global prevalence of early childhood caries: A systematic review with meta-analysis using the WHO diagnostic criteria',
 2: 'A systematic review and meta-analysis on early-childhood-caries global data',
 3: 'Iranian early childhood dental caries: A comprehensive systematic review and meta-analysis of prevalence and associated risk factors',
 4: 'Dental caries burden across age groups in Kerman province, Iran (1992–2025): A systematic review and meta-analysis',
 5: 'Oral diseases: A global public health challenge',
 7: 'The inverse care law',
 8: 'The impact of demographic, health-related and social factors on dental services utilization: Systematic review and meta-analysis',
 9: 'Predictors of dental visits for routine check-ups and for the resolution of problems among preschool children',
 10: 'Dental attendance in preschool children – a prospective study',
 11: "Influence of maternal characteristics and caregiving behaviours on children's caries experience: An intergenerational approach",
 12: "Maternal oral health predicts their children's caries experience in adulthood",
 13: 'Oral health-related beliefs, behaviors, and outcomes through the life course',
 14: "Caregiver's education level and child's dental caries in African Americans: A path analytic study",
 15: 'Impact of dental caries on the quality of life of preschool children: A cross-sectional study within a birth cohort',
 16: 'The prospective epidemiological research studies in IrAN (PERSIAN) birth cohort protocol: Rationale, design and methodology',
 17: 'The Strengthening the Reporting of Observational Studies in Epidemiology (STROBE) statement: Guidelines for reporting observational studies',
 18: 'Maternal socioeconomic status and early childhood growth and nutrition in the PERSIAN Birth Cohort with insights into the double burden of malnutrition',
 19: 'Measurement components of socioeconomic status in health-related studies in Iran',
 20: 'A modified Poisson regression approach to prospective studies with binary data',
 21: 'Causal knowledge as a prerequisite for confounding evaluation: An application to birth defects epidemiology',
 23: 'Controlling the false discovery rate: A practical and powerful approach to multiple testing',
 24: 'Negative controls: A tool for detecting confounding and bias in observational studies',
 25: 'Longitudinal data analysis for discrete and continuous outcomes',
 26: 'Sensitivity analysis in observational research: Introducing the E-value',
 27: 'Good practices for quantitative bias analysis',
 28: 'Decomposing socioeconomic inequality in dental caries in Iran: Cross-sectional results from the PERSIAN cohort study'}
DOI_MS = {1: '10.1111/ipd.12783', 2: '10.1186/s12903-024-04605-y', 3: '10.1038/s41432-024-01078-4', 4: '10.1186/s12903-026-08889-0',
          5: '10.1016/S0140-6736(19)31146-8', 7: '10.1016/s0140-6736(71)92410-x', 8: '10.1016/j.jdent.2018.04.010', 9: '10.1590/s0034-89102012005000004',
          10: '10.1111/j.1365-263X.2012.01227.x', 11: '10.1111/cdoe.12406', 12: '10.1177/0022034510393349', 13: '10.1177/0022034516634663',
          14: '10.1159/000368560', 15: '10.1186/s12903-025-07337-9', 16: '10.1332/175795920X16062247639874', 17: '10.1016/S0140-6736(07)61602-X',
          18: '10.1038/s41598-025-97619-7', 19: '10.1186/s13104-019-4101-y', 20: '10.1093/aje/kwh090', 21: '10.1093/aje/155.2.176',
          23: '10.1111/j.2517-6161.1995.tb02031.x', 24: '10.1097/EDE.0b013e3181d61eeb', 25: '10.2307/2531248', 26: '10.7326/M16-2607',
          27: '10.1093/ije/dyu149', 28: '10.1186/s13690-020-00457-4'}
JOURNAL_FIX = {23: 'Journal of the Royal Statistical Society: Series B (Methodological)'}
AUTH_FIX = {21: [('Hernán', 'Miguel A.'), ('Hernández-Díaz', 'Sonia'), ('Werler', 'Martha M.'), ('Mitchell', 'Allen A.')]}
PAGE_FIX = {25: '121-130', 3: '66'}
def initials(given):
    out = []
    for part in re.split(r'\s+', given.replace('.', '. ').strip()):
        if not part: continue
        sub = [s for s in part.split('-') if s]
        out.append('-'.join(s[0] + '.' for s in sub))
    return ' '.join(out)
def authors(n):
    a = AUTH_FIX.get(n) or [(x.get('family', ''), x.get('given', '')) for x in CR[str(n)].get('author', [])]
    a = [(f.title() if f.isupper() else f, g) for f, g in a]        # Crossref stores some surnames in capitals (e.g. LEROY)
    names = [f'{f}, {initials(g)}' if g else f for f, g in a]
    if len(names) == 1: s = names[0]
    elif len(names) <= 20: s = ', '.join(names[:-1]) + ', & ' + names[-1]
    else: s = ', '.join(names[:19]) + ', . . . ' + names[-1]
    return s, [f for f, _ in a]
REFS = {}
for n in range(1, 29):
    if n == 6:
        REFS[n] = dict(segs=[('World Health Organization. (2022). ', 0), ('Global oral health status report: Towards universal health coverage for oral health by 2030', 1),
                             ('. World Health Organization.', 0)], first=['World Health Organization'], group=True)
        continue
    if n == 22:
        REFS[n] = dict(segs=[('Rubin, D. B. (1987). ', 0), ('Multiple imputation for nonresponse in surveys', 1), ('. Wiley.', 0)], first=['Rubin'], group=False)
        continue
    m = CR[str(n)]; s, fam = authors(n)
    jour = JOURNAL_FIX.get(n) or (m.get('container-title') or [''])[0]
    vol = str(m.get('volume') or ''); iss = str(m.get('issue') or '')
    pg = PAGE_FIX.get(n) or m.get('page') or m.get('article-number') or ''
    pg = f'Article {pg}' if pg and '-' not in pg else pg.replace('-', '–')
    s_ = s if s.endswith('.') else s + '.'
    segs = [(f'{s_} ({YEAR[n]}). {TITLES[n]}. ', 0), (jour, 1), (', ', 0), (vol, 1), ((f'({iss})' if iss else '') + f', {pg}. https://doi.org/{DOI_MS[n]}', 0)]
    REFS[n] = dict(segs=segs, first=fam, group=False)
def strip_acc(s): return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn').lower()
def cite_key(n):
    r = REFS[n]; f = r['first']
    if r['group'] or len(f) == 1: lead = f[0]
    elif len(f) == 2: lead = f'{f[0]} & {f[1]}'
    else: lead = f'{f[0]} et al.'
    return lead, YEAR[n]
ORDER = sorted(REFS, key=lambda n: (strip_acc(REFS[n]['first'][0]), YEAR[n], strip_acc(' '.join(REFS[n]['first']))))
keys = [cite_key(n) for n in range(1, 29)]
assert len(set(keys)) == 28, 'ambiguous author-year citations'
def parens(nums):
    items = sorted(nums, key=lambda n: (strip_acc(cite_key(n)[0]), YEAR[n]))
    return '(' + '; '.join(f'{cite_key(n)[0]}, {cite_key(n)[1]}' for n in items) + ')'
def parse_nums(t):
    out = []
    for part in t.replace(' ', '').split(','):
        if re.match(r'^\d+[–-]\d+$', part):
            a, b = map(int, re.split('[–-]', part)); out += list(range(a, b + 1))
        elif part.isdigit(): out.append(int(part))
    return out

# ======================================================================= manuscript
ms = docx.Document(os.path.join(SRC, 'Manuscript_anonymized.docx')); P = ms.paragraphs
T = [p.text for p in P]
# --- abstract: one unstructured paragraph (labels removed)
ai = T.index('Abstract'); labs = P[ai + 1:ai + 6]
assert [p.runs[0].text for p in labs] == ['Introduction and aims:', 'Methods:', 'Results:', 'Conclusions:', 'Clinical relevance:'], [p.runs[0].text for p in labs]
body = ' '.join(''.join(r.text for r in p.runs[1:]).strip() for p in labs)
labs[0].runs[0].text = ''; labs[0].runs[1].text = body
for r in labs[0].runs[2:]: r.text = ''
for p in labs[1:]: p._p.getparent().remove(p._p)
abstract_words = len(re.findall(r'\S+', body))
# --- citations: superscript numbers -> APA parenthetical citations
P = ms.paragraphs; T = [p.text for p in P]
ref_start = T.index('References')
ncite = 0; cited = set()
for p in P[:ref_start]:
    runs = p.runs
    for i, r in enumerate(runs):
        is_sup = r.font.superscript or 'w:val="superscript"' in r._r.xml
        if not (is_sup and re.match(r'^[\d,\s–-]+$', r.text or '') and r.text.strip()): continue
        nums = parse_nums(r.text); cited |= set(nums)
        punct = ''
        if i > 0:
            prev = runs[i - 1]; mt = re.search(r'([.,;:])$', prev.text)
            if mt: punct = mt.group(1); prev.text = prev.text[:-1]
        r.text = ' ' + parens(nums) + punct
        r.font.superscript = False
        for va in r._r.findall('.//' + qn('w:vertAlign')): va.getparent().remove(va)
        ncite += 1
assert cited == set(range(1, 29)), sorted(set(range(1, 29)) - cited)
# --- reference list: alphabetical APA with hanging indent
P = ms.paragraphs; T = [p.text for p in P]
ref_start = T.index('References'); old = P[ref_start + 1:ref_start + 29]
assert old[0].text.startswith('1.') and old[-1].text.startswith('28.')
tmpl = old[0]; anchor = old[-1]._p
new_ps = []
for n in ORDER:
    np_ = copy.deepcopy(tmpl._p)
    for rr in np_.findall(qn('w:r')): np_.remove(rr)
    anchor.addprevious(np_)
    par = docx.text.paragraph.Paragraph(np_, tmpl._parent)
    for text, ital in REFS[n]['segs']:
        if not text: continue
        run = par.add_run(text); run.italic = bool(ital)
    par.paragraph_format.left_indent = Inches(0.5); par.paragraph_format.first_line_indent = Inches(-0.5)
    new_ps.append(par)
for p in old: p._p.getparent().remove(p._p)
# --- numbered sections (Introduction .. Conclusion)
sec = 0; sub = 0; on = False
for p in ms.paragraphs:
    if p.style.name == 'Heading 1':
        on = p.text in ('Introduction', 'Methods', 'Results', 'Discussion', 'Conclusion')
        if on: sec += 1; sub = 0; p.runs[0].text = f'{sec}. ' + p.text; [setattr(r, 'text', '') for r in p.runs[1:]]
    elif p.style.name == 'Heading 2' and on:
        sub += 1; t = p.text; p.runs[0].text = f'{sec}.{sub}. ' + t; [setattr(r, 'text', '') for r in p.runs[1:]]
# --- acknowledgements only on the title page (double-anonymized review)
P = ms.paragraphs; T = [p.text for p in P]
k = T.index('Acknowledgements'); ack_text = T[k + 1]
for p in (P[k], P[k + 1]): p._p.getparent().remove(p._p)
# --- blind the institution in the ethics statement
def replace_in_paragraph(par, old, new):
    runs = par.runs; full = ''.join(r.text for r in runs); i = full.find(old)
    if i < 0: return False
    j = i + len(old); pos = 0; done = False
    for r in runs:
        a, b = pos, pos + len(r.text); pos = b
        if b <= i or a >= j: continue
        s, e = max(i, a) - a, min(j, b) - a
        if not done: r.text = r.text[:s] + new + r.text[e:]; done = True
        else: r.text = r.text[e:]
    return True
# --- APA polish: merge back-to-back parentheses; narrative citation where the author is named in the sentence
for old, new in [('(72%) (Maklennan et al., 2024)', '(72%; Maklennan et al., 2024)'), ('(62%) (Jabbarian et al., 2025)', '(62%; Jabbarian et al., 2025)'),
                 ('(log link, robust variance) (Zou, 2004)', '(log link, robust variance; Zou, 2004)'),
                 ('(Supplementary file 1) (Hernán et al., 2002)', '(Hernán et al., 2002; Supplementary file 1)'),
                 ('(q < 0.05) (Benjamini & Hochberg, 1995)', '(q < 0.05; Benjamini & Hochberg, 1995)'),
                 ('(log link, exchangeable correlation, robust variance) (Zeger & Liang, 1986)',
                  '(log link, exchangeable correlation, robust variance; Zeger & Liang, 1986)'),
                 ('Tudor Hart described the inverse care law: the availability of good care varies inversely with the need for it (Tudor Hart, 1971).',
                  'Tudor Hart (1971) described the inverse care law: the availability of good care varies inversely with the need for it.')]:
    assert sum(replace_in_paragraph(p, old, new) for p in ms.paragraphs) == 1, old
ETH_OLD = ('approved by the Ethics Committee of Shahid Sadoughi University of Medical Sciences, Yazd, Iran (approval reference IR.SSU.REC.1393.070, '
           'approved on 25 November 2014; project number 4044)')
ETH_NEW = 'approved by the Ethics Committee of [blinded for review] (approval reference [blinded for review], approved on 25 November 2014)'
assert sum(replace_in_paragraph(p, ETH_OLD, ETH_NEW) for p in ms.paragraphs) == 1
ms.save(os.path.join(OUT, 'Manuscript_anonymized.docx'))

# --- word counts as SSM defines them
D = docx.Document(os.path.join(OUT, 'Manuscript_anonymized.docx')); T = [p.text for p in D.paragraphs]
w = lambda xs: sum(len(re.findall(r'\S+', x)) for x in xs)
s_ = T.index('1. Introduction'); e_ = T.index('Supplementary material')
main_words = w(T[s_ + 1:e_])
ref_words = w(T[T.index('References') + 1:T.index('Figure legends')])
leg_words = w(T[T.index('Figure legends') + 1:])
tab_words = w(c.text for t in D.tables for r in t.rows for c in r.cells)
stmt_words = w(T[e_:T.index('References')])
total = abstract_words + main_words + ref_words + leg_words + tab_words
print(f'abstract {abstract_words}; main {main_words}; references {ref_words}; tables {tab_words}; figure legends {leg_words}; statements {stmt_words}; '
      f'TOTAL (SSM definition) {total} (+statements {total + stmt_words}) of 9,000; citations converted {ncite}')
assert abstract_words <= 250 and total + stmt_words <= 9000

# ======================================================================= title page (author details, acknowledgements, full ethics)
tp = docx.Document(os.path.join(SRC, 'Title_page.docx'))
# full postal address of the corresponding author (Shahid Sadoughi Hospital; postal code 8915887857, from the university's journal site and a map listing)
ADDR = ('Shahid Sadoughi University of Medical Sciences, Shahid Sadoughi Hospital, Ebn-e Sina Blvd, Shahid Ghandi Blvd, Safaieh, '
        'Yazd 8915887857, Iran')
corr = [p for p in tp.paragraphs if p.text.startswith('*Corresponding author:')]
assert len(corr) == 1 and replace_in_paragraph(corr[0], 'Shahid Sadoughi University of Medical Sciences, Yazd, Iran.', ADDR + '.')
for p in tp.paragraphs:
    replace_in_paragraph(p, 'Article type: Scientific Research Report (International public health)', 'Article type: Original research article')
    if p.text.startswith('Word count:'):
        p.runs[0].text = (f'Word count: abstract {abstract_words} words; main text {main_words:,} words; total {total:,} words including abstract, tables, '
                          f'figure legends and references (journal limit 9,000); 4 tables; 3 figures; 28 references.')
        for r in p.runs[1:]: r.text = ''
cred_h = [p for p in tp.paragraphs if p.text.startswith('CRediT authorship')][0]
cred_b = [p for p in tp.paragraphs if p.text.startswith('Mohammad Emad Sharifi:')][0]
def add_section(after_p, heading, text):
    h = copy.deepcopy(cred_h._p); b = copy.deepcopy(cred_b._p)
    after_p._p.addnext(h); h.addnext(b)
    hp, bp = docx.text.paragraph.Paragraph(h, after_p._parent), docx.text.paragraph.Paragraph(b, after_p._parent)
    hp.runs[0].text = heading; [setattr(r, 'text', '') for r in hp.runs[1:]]
    bp.runs[0].text = text; [setattr(r, 'text', '') for r in bp.runs[1:]]
    return bp
last = add_section(cred_b, 'Acknowledgements', ack_text)
last = add_section(last, 'Ethics approval (full details, removed from the anonymized manuscript)',
                   'The Yazd site of the PERSIAN Birth Cohort was approved by the Ethics Committee of Shahid Sadoughi University of Medical Sciences, Yazd, '
                   'Iran (approval reference IR.SSU.REC.1393.070, approved on 25 November 2014; project number 4044). Written informed consent was obtained '
                   'from every mother, for herself and her child, before enrollment.')
last = add_section(last, 'Declaration of competing interest',
                   'The authors declare that they have no known competing financial interests or personal relationships that could have appeared to influence '
                   'the work reported in this paper.')
add_section(last, 'Funding', 'This research did not receive any specific grant from funding agencies in the public, commercial, or not-for-profit sectors.')
tp.save(os.path.join(OUT, 'Title_page.docx'))

# ======================================================================= highlights
HL = ["Maternal education was linked to children's dental treatment by age 5.",
      'The education gap appeared at reaching a dentist, not in treatment once seen.',
      "Mothers' brushing and flossing were mirrored in their children's tooth-brushing.",
      'No maternal factor was linked to tooth eruption or number of teeth.',
      'Social position marked children\'s dental care, not their dental development.']
assert all(len(h) <= 85 for h in HL), [len(h) for h in HL]
hd = docx.Document(); hd.styles['Normal'].font.name = 'Times New Roman'; hd.styles['Normal'].font.size = Pt(12)
hd.add_paragraph().add_run('Highlights').bold = True
for h in HL: hd.add_paragraph(h, style='List Bullet')
hd.save(os.path.join(OUT, 'Highlights.docx'))

# ======================================================================= cover letter (rewritten for SSM - Population Health)
cl = docx.Document(os.path.join(SRC, 'Cover_letter.docx')); CP = cl.paragraphs
def set_text(p, text):
    p.runs[0].text = text
    for r in p.runs[1:]: r.text = ''
texts = {0: '9 November 2026', 2: 'The Editors-in-Chief', 3: 'SSM – Population Health', 5: 'Dear Editors,',
 6: f'On behalf of all authors, I am pleased to submit our original research article "{TITLE}" for consideration in SSM – Population Health.',
 7: "Children's use of dental care is a clear example of the inverse care law, yet birth-cohort evidence that separates who receives care from who "
    'needs it is scarce, particularly from the Middle East. In the Yazd site of the PERSIAN Birth Cohort, we followed children from pregnancy to age 5 '
    'and related 25 maternal factors measured in pregnancy to nine child oral-health outcomes covering dental care, oral hygiene and dental development '
    'in 1,736 children.',
 8: "Maternal education and socioeconomic status were associated with children's dental treatment, dental visits and tooth-brushing, and the education "
    'gap appeared at the point of reaching a dentist rather than in treatment once a child was seen. The mother\'s own oral-health habits were mirrored '
    "in her child's brushing. In contrast, no maternal factor was associated with tooth eruption or the number of teeth, which were associated with child "
    'sex and birth weight. Negative-control outcomes, false-discovery-rate control, multiple imputation and bias analysis support an interpretation in '
    'terms of the social patterning of care rather than differences in disease.',
 9: 'We believe the paper suits SSM – Population Health because it uses a population-based cohort to show how social position is linked to the use of '
    'health care from the first years of life, and because its contrast between care-related and biological outcomes offers a transferable design for '
    'separating the social patterning of care from differences in need.',
 10: 'This manuscript has not been published and is not under consideration elsewhere, and all authors have approved the submission.'}
assert CP[3].text == 'International Dental Journal' and CP[10].text.startswith('This manuscript has not been published')
for i, t in texts.items(): set_text(CP[i], t)
assert replace_in_paragraph(CP[16], 'Shahid Sadoughi University of Medical Sciences, Yazd, Iran', ADDR), CP[16].text
cl.save(os.path.join(OUT, 'Cover_letter.docx'))

# ======================================================================= other files
dc = docx.Document(os.path.join(SRC, 'Declaration_of_interests.docx'))
for p in dc.paragraphs:
    replace_in_paragraph(p, 'Journal: International Dental Journal', 'Journal: SSM – Population Health')
    replace_in_paragraph(p, '7 November 2026', '9 November 2026')
dc.save(os.path.join(OUT, 'Declaration_of_interests.docx'))
for f in ('Supplementary_file_1.docx', 'Supplementary_file_2_STROBE.docx', 'Fig1_flow.tif', 'Fig2_outcome_map.tif', 'Fig3_longitudinal.tif'):
    shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, f))
shutil.copy2(os.path.join(PROJ, 'figures', 'Graphical_abstract.tif'), os.path.join(OUT, 'Graphical_abstract.tif'))   # from ssm/s03_graphical_abstract.py
zin = zipfile.ZipFile(os.path.join(SRC, 'Supplementary_file_3_code.zip'))
with zipfile.ZipFile(os.path.join(OUT, 'Supplementary_file_3_code.zip'), 'w', zipfile.ZIP_DEFLATED) as zout:
    for it in zin.infolist():
        data = zin.read(it.filename)
        if it.filename.endswith('.py'): data = data.replace(b'the IDJ paper', b'the paper')
        zout.writestr(it, data)
ZIP = os.path.join(PROJ, 'SSM_PH_submission.zip')
if os.path.exists(ZIP): os.remove(ZIP)
with zipfile.ZipFile(ZIP, 'w', zipfile.ZIP_DEFLATED) as z:
    for f in sorted(os.listdir(OUT)): z.write(os.path.join(OUT, f), f)
print('saved', ZIP); print('\n'.join(f'  {f}' for f in sorted(os.listdir(OUT))))
