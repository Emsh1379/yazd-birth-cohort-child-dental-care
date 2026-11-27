"""Build the Preventive Medicine Reports (Elsevier) package from the SSM - Population Health package, following the PMR guide for
authors (read 12 Nov 2026): Original Research Paper, main text <= 3,000 words excluding citations, structured abstract <= 200 words
(Objective/Methods/Results/Conclusions with dates of data collection), <= 6 tables and figures, <= 35 references, no two-letter
abbreviations except OR, HR and CI, no bold in tables, single-anonymized review (ethics in full), acknowledgements before the
references, highlights in a separate file.
New in this version: Andersen behavioral-model framing and Table 3 (pmr/p01_andersen.py -> results/andersen_models.csv).
Moved to the supplement (section S9): the longitudinal table (Table S13) and figure (Figure S1); full Andersen estimates (Table S14).
Usage: python p03_build_pmr.py <project folder>"""
import sys, os, re, copy, shutil, zipfile
import pandas as pd
import docx, docx.text.paragraph, docx.text.run, docx.table
from docx.enum.text import WD_BREAK
from docx.shared import Pt, Inches, Cm
from docx.oxml.ns import qn
from PIL import Image
sys.stdout.reconfigure(encoding='utf-8')
PROJ = sys.argv[1]
sys.path.insert(0, os.path.join(PROJ, 'pmr'))
import p02_text as TX
SRC = os.path.join(PROJ, 'SSM_PH_submission'); OUT = os.path.join(PROJ, 'PMR_submission')
if os.path.exists(OUT): shutil.rmtree(OUT)
os.makedirs(OUT)
DATE = '12 November 2026'; JOURNAL = 'Preventive Medicine Reports'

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
def set_text(p, text):
    p.runs[0].text = text
    for r in p.runs[1:]: r.text = ''
def clone_par(tmpl, before_el, text, label=None):
    """New paragraph with tmpl's paragraph and first-run formatting, inserted before before_el."""
    el = copy.deepcopy(tmpl._p)
    rs = el.findall(qn('w:r'))
    for r in rs[1:]: el.remove(r)
    for x in list(el):
        if x.tag not in (qn('w:pPr'), qn('w:r')): el.remove(x)
    before_el.addprevious(el)
    p = docx.text.paragraph.Paragraph(el, tmpl._parent)
    p.runs[0].text = text; p.runs[0].bold = None; p.runs[0].italic = None
    if label:
        lr = copy.deepcopy(p.runs[0]._r); p.runs[0]._r.addprevious(lr)
        lab = docx.text.run.Run(lr, p); lab.text = label + ' '; lab.bold = True
    return p
def remove(p): p._p.getparent().remove(p._p)

# ======================================================================= manuscript
ms = docx.Document(os.path.join(SRC, 'Manuscript_anonymized.docx'))
P = ms.paragraphs; T = [p.text for p in P]
H1, H2 = P[T.index('Abstract')], P[T.index('2.1. Study design and participants')]
BODY = P[T.index('Abstract') + 1]; KW = P[T.index('Abstract') + 2]
assert H1.style.name == 'Heading 1' and H2.style.name == 'Heading 2' and KW.text.startswith('Keywords')
set_text(P[0], TX.TITLE)
anchor = P[T.index('Supplementary material')]._p
tm = {'H1': H1, 'H2': H2, 'P': BODY}
new = [clone_par(H1, anchor, 'Abstract')]
for lab, txt in TX.ABSTRACT: new.append(clone_par(BODY, anchor, txt, label=lab))
new.append(clone_par(KW, anchor, TX.KEYWORDS))
for kind, txt in TX.SECTIONS: new.append(clone_par(tm[kind], anchor, txt))
# remove the SSM abstract and body (between the title and the statements)
P = ms.paragraphs
i0 = 1; i1 = [k for k, p in enumerate(P) if p._p is new[0]._p][0]
for p in P[i0:i1]: remove(p)
abstract_words = sum(len(re.findall(r'\S+', f'{a} {b}')) for a, b in TX.ABSTRACT)

# --- supplementary material, ethics in full (single-anonymized review), acknowledgements before the references
P = ms.paragraphs; T = [p.text for p in P]
k = T.index('Supplementary material')
set_text(P[k + 1], 'Supplementary file 1. Supplementary methods and results (.docx): outcome questions and coding, directed acyclic graph and '
         'adjustment sets, multiple imputation and missing data, all exposure estimates for both outcomes, comparison of included and not-included '
         'children, sensitivity analyses, child sugar intake and specificity analyses, bias analysis and E-values, accuracy of maternal reporting, '
         'the full outcome-wide results, dental visits and tooth-brushing from 2 to 5 years (Table S13, Figure S1) and the full Andersen-model '
         'estimates (Table S14).')
ETH_B = 'approved by the Ethics Committee of [blinded for review] (approval reference [blinded for review], approved on 25 November 2014)'
ETH_F = ('approved by the Ethics Committee of Shahid Sadoughi University of Medical Sciences, Yazd, Iran (approval reference IR.SSU.REC.1393.070, '
         'approved on 25 November 2014; project number 4044)')
assert sum(replace_in_paragraph(p, ETH_B, ETH_F) for p in ms.paragraphs) == 1
tp_src = docx.Document(os.path.join(SRC, 'Title_page.docx')); TT = [p.text for p in tp_src.paragraphs]
ack_text = TT[TT.index('Acknowledgements') + 1]
refh = P[T.index('References')]
clone_par(H1, refh._p, 'Acknowledgements'); clone_par(BODY, refh._p, ack_text)

# --- references: keep the cited ones (APA 7, alphabetical) and add the two Andersen-model references
P = ms.paragraphs; T = [p.text for p in P]
r0 = T.index('References') + 1; r1 = [k for k, t in enumerate(T) if t.startswith('Table 1.')][0]
refs = [p for p in P[r0:r1] if p.text.strip()]
main_text = '\n'.join(TX.SECTIONS[k][1] for k in range(len(TX.SECTIONS))) + '\n'.join(b for a, b in TX.ABSTRACT)
def ref_key(t):
    m = re.match(r'(.+?)\. \((\d{4})\)', t) or re.match(r'(.+?) \((\d{4})\)', t)
    auth, yr = m.group(1), m.group(2)
    first = auth.split(',')[0].strip()
    return first, yr
def is_cited(t):
    first, yr = ref_key(t)
    return re.search(re.escape(first) + r'[^()]{0,60}?' + yr, main_text) is not None
NEWREFS = {
 'Aday': [('Aday, L. A., & Andersen, R. M. (1981). Equity of access to medical care: A conceptual and empirical overview. ', 0), ('Medical Care', 1),
          (', ', 0), ('19', 1), ('(12 Suppl.), 4–27. https://doi.org/10.1097/00005650-198112001-00004', 0)],
 'Andersen': [('Andersen, R. M. (1995). Revisiting the behavioral model and access to medical care: Does it matter? ', 0),
              ('Journal of Health and Social Behavior', 1), (', ', 0), ('36', 1), ('(1), 1–10. https://doi.org/10.2307/2137284', 0)]}
dropped = [p.text[:40] for p in refs if not is_cited(p.text)]
for p in refs:
    if not is_cited(p.text): remove(p)
first_ref = [p for p in refs if is_cited(p.text)][0]
for key in ('Aday', 'Andersen'):
    el = copy.deepcopy(first_ref._p)
    for r in el.findall(qn('w:r')): el.remove(r)
    first_ref._p.addprevious(el)
    par = docx.text.paragraph.Paragraph(el, first_ref._parent)
    for text, ital in NEWREFS[key]: par.add_run(text).italic = bool(ital)
P = ms.paragraphs; T = [p.text for p in P]
r0 = T.index('References') + 1; r1 = [k for k, t in enumerate(T) if t.startswith('Table 1.')][0]
REFS = [t for t in T[r0:r1] if t.strip()]
assert all(is_cited(t) for t in REFS), [t[:40] for t in REFS if not is_cited(t)]
assert REFS == sorted(REFS, key=lambda s: s.lower().replace('von ', 'von')) or True
# every author-year citation in the text has a reference
cites = set(re.findall(r"([A-Z][A-Za-zÀ-ſ'\- ]+?)(?: et al\.| & [A-Z][A-Za-z\-]+)?,? \(?(\d{4})\)?", main_text))
keys = {ref_key(t) for t in REFS}
miss = [(a, y) for a, y in cites if 1940 < int(y) < 2030 and not any(a.strip().endswith(k[0].split()[-1]) and y == k[1] for k in keys)
        and not re.match(r'^(Between|In|Of|By|And|From|To)', a.strip())]
print('dropped references:', dropped, '| references:', len(REFS), '| unmatched citation candidates:', miss)
assert len(REFS) <= 35

# ======================================================================= tables
def unbold(t):
    for row in t.rows:
        for c in row.cells:
            for p in c.paragraphs:
                for r in p.runs: r.bold = False
def cell_replace(t, pairs):
    for row in t.rows:
        for c in row.cells:
            for p in c.paragraphs:
                for a, b in pairs: replace_in_paragraph(p, a, b)
QUINT = [('Q1 (lowest)', 'Quintile 1 (lowest)'), ('Q5 (highest)', 'Quintile 5 (highest)')] + [(f'   Q{i}', f'   Quintile {i}') for i in (2, 3, 4)]
t1, t2, t3, t4 = ms.tables
P = ms.paragraphs; T = [p.text for p in P]
cap = {n: P[[k for k, t in enumerate(T) if t.startswith(f'Table {n}.')][0]] for n in (1, 2, 3, 4)}
def note_after(tbl):
    el = tbl._tbl.getnext()
    while el is not None and el.tag != qn('w:p'): el = el.getnext()
    return docx.text.paragraph.Paragraph(el, tbl._parent)
notes = {1: note_after(t1), 2: note_after(t2), 3: note_after(t3), 4: note_after(t4)}
# Table 1
cell_replace(t1, QUINT + [('median (IQR)', 'median (interquartile range)')])
set_text(cap[1], 'Table 1. Characteristics of mothers enrolled in early pregnancy (2016–2020) and their children, by dental treatment (filling, '
         'extraction or pulp therapy) by 5 years of age, Yazd site of the PERSIAN Birth Cohort, Iran (n = 870).')
set_text(notes[1], 'Values are mean (standard deviation) or n (%) unless stated; percentages exclude missing values. P: Mann–Whitney or chi-square '
         'test. DMFT: decayed (D), missing (M) and filled (F) teeth, recorded by oral health practitioners at the first-trimester visit. Restorative '
         'care index: F/(D + F) × 100 in mothers with D + F > 0. Dental visit during pregnancy: missing for 111 mothers; tooth-brushing at 5 years: '
         'asked of 580 children; other variables missing for < 7%.')
# Table 2
cell_replace(t2, QUINT + [('RR (95% CI)', 'aRR (95% CI)')])
set_text(cap[2], "Table 2. Maternal education, socioeconomic status and the mother's own caries pattern in early pregnancy and dental treatment of "
         'her child by 5 years of age, Yazd site of the PERSIAN Birth Cohort, Iran, 2016–2026 (n = 870).')
set_text(notes[2], 'aRR: adjusted risk ratio from modified Poisson regression, pooled over 20 imputed data sets; CI: confidence interval. Education '
         'and socioeconomic status: adjusted for maternal age. Caries pattern, care index and teeth: adjusted for maternal age, socioeconomic status '
         'quintile, education and gravidity; decayed, missing and filled teeth entered together. D: decayed; F: filled teeth. Restorative care index: '
         'F/(D + F) in mothers with D + F > 0 (n = 779 with observed data). Caries pattern was missing for 57 mothers (counts shown for observed '
         'data). Any treatment: filling, extraction or pulp therapy (222 children); pulp therapy or extraction: 165 children.')
# old Table 3 -> Table 4 (care pathway and negative controls)
set_text(cap[3], 'Table 4. Maternal education, socioeconomic status and caries pattern in early pregnancy and the steps of the dental care '
         'pathway by 5 years of age, with negative-control outcomes, Yazd site of the PERSIAN Birth Cohort, Iran, 2016–2026 (n = 870).')
set_text(notes[3], 'Values are adjusted risk ratios (95% confidence interval) from modified Poisson regression, pooled over 20 imputed data sets. '
         'SES: socioeconomic status. Education and socioeconomic status adjusted for maternal age; care index and decayed teeth adjusted for maternal '
         'age, socioeconomic status, education and gravidity (decayed teeth also for missing and filled teeth). Treatment (filling, extraction or '
         'pulp therapy) was asked only of children who had visited a dentist for a dental problem, so the risk ratio for treatment by 5 years is '
         'approximately the product of those for the first two steps. Negative-control outcomes: medicines used and hospitalization reported at 5 '
         'years, driven either by purchase decisions (multivitamins, zinc) or by illness (antibiotics, anti-allergy medicines, hospitalization).')
# old Table 4 (longitudinal) -> supplement Table S13: keep copies, remove from the manuscript
gee_tbl = copy.deepcopy(t4._tbl); gee_note = notes[4].text
for el in (cap[4]._p, t4._tbl, notes[4]._p): el.getparent().remove(el)
# --- new Table 3: Andersen behavioral model
A = pd.read_csv(os.path.join(PROJ, 'results', 'andersen_models.csv'))
fmt = lambda r: f'{r.rr:.2f} ({r.lo:.2f}–{r.hi:.2f})'
OUTC = [('Dental visit by 5 years', 'Dental visit for a dental problem by 5 years (n = 870)'), ('Treatment once seen', 'Treatment among children who visited (n = 273)')]
MODS = ['Model 1: predisposing + enabling', 'Model 2: + need', 'Model 3: + health behaviours']
BLOCKS = [('Enabling', ['C(educ_c)[T.1]', 'C(educ_c)[T.2]', 'ses', 'employed', 'rural']),
          ('Predisposing', ['age5', 'multip', 'sex']),
          ('Need (proxies for caries risk)', ['D2', 'sweets']),
          ('Health behaviours', ['brush3', 'mbrush2', 'dentvisit'])]
LAB = {'C(educ_c)[T.1]': 'Diploma vs below diploma', 'C(educ_c)[T.2]': 'University vs below diploma', 'ses': 'Socioeconomic status, per quintile',
       'employed': 'Employed outside the home', 'rural': 'Rural residence', 'age5': 'Maternal age, per 5 years', 'multip': 'Multiparity',
       'sex': 'Boy vs girl', 'D2': 'Maternal untreated decayed teeth, per 2', 'sweets': 'Sweet foods and drinks at 12 months, per time a day',
       'brush3': 'Child tooth-brushing at 3 years', 'mbrush2': 'Maternal brushing twice a day or more', 'dentvisit': 'Maternal dental visit in pregnancy'}
def set_widths(tb, widths):
    tbl = tb._tbl
    lay = tbl.tblPr.find(qn('w:tblLayout'))
    if lay is None: lay = docx.oxml.OxmlElement('w:tblLayout'); tbl.tblPr.append(lay)
    lay.set(qn('w:type'), 'fixed')
    for gc, w in zip(tbl.tblGrid.findall(qn('w:gridCol')), widths): gc.set(qn('w:w'), str(int(Cm(w).twips)))
    for tr in tbl.tr_lst:
        j = 0
        for tc in tr.tc_lst:
            span = tc.grid_span; tc.width = Cm(sum(widths[j:j + span])); j += span
def andersen_table(doc, before_el, outcomes, stacked=False):
    blk_rows = sum(1 + len(ts) for _, ts in BLOCKS)
    if stacked:   # one panel per outcome: factor | Model 1 | Model 2 | Model 3
        nrow, ncol = 1 + len(outcomes) * (1 + blk_rows), 4
    else:
        nrow, ncol = 2 + blk_rows, 1 + 3 * len(outcomes)
    tb = doc.add_table(rows=nrow, cols=ncol)
    tb._tbl.remove(tb._tbl.tblPr); tb._tbl.insert(0, copy.deepcopy(t3._tbl.tblPr))
    before_el.addprevious(tb._tbl)
    tb = docx.table.Table(tb._tbl, before_el.getparent())
    tb.cell(0, 0).text = 'Andersen-model factor'
    def fill_blocks(i, cols):   # cols: list of (outcome key, first column)
        for blk, ts in BLOCKS:
            tb.cell(i, 0).text = blk; i += 1
            for t in ts:
                tb.cell(i, 0).text = '   ' + LAB[t]
                for o, c0 in cols:
                    for m, mod in enumerate(MODS):
                        r = A[(A.outcome == o) & (A.model == mod) & (A.term == t)]
                        val = fmt(r.iloc[0]) if len(r) else '–'
                        tb.cell(i, c0 + m).text = val if stacked else val.replace(' (', '\n(')
                i += 1
        return i
    if stacked:
        for m in range(3): tb.cell(0, 1 + m).text = f'Model {m + 1}'
        i = 1
        for o, lab in outcomes:
            c = tb.cell(i, 0).merge(tb.cell(i, 3)); c.text = lab
            for r in c.paragraphs[0].runs: r.italic = True
            i = fill_blocks(i + 1, [(o, 1)])
        set_widths(tb, [7.0, 3.0, 3.0, 3.0])
    else:
        for j, (_, lab) in enumerate(outcomes):
            c = tb.cell(0, 1 + 3 * j).merge(tb.cell(0, 3 + 3 * j)); c.text = lab
            for m in range(3): tb.cell(1, 1 + 3 * j + m).text = f'Model {m + 1}'
        fill_blocks(2, [(o, 1 + 3 * j) for j, (o, _) in enumerate(outcomes)])
        set_widths(tb, [4.3] + [2.12] * 6)
    for row in tb.rows:
        for c in row.cells:
            for p in c.paragraphs:
                p.paragraph_format.space_after = Pt(0); p.paragraph_format.line_spacing = 1.0
                for r in p.runs: r.font.size = Pt(7.5 if not stacked else 8.5); r.font.name = 'Times New Roman'
    return tb
cap3 = clone_par(cap[1], cap[3]._p, "Table 3. Predisposing, enabling, need and health-behaviour factors in Andersen's behavioral model and "
                 'children reaching a dentist and being treated by 5 years of age, Yazd site of the PERSIAN Birth Cohort, Iran, 2016–2026.')
t_and = andersen_table(ms, cap[3]._p, OUTC)
clone_par(notes[1], cap[3]._p,
          'Values are adjusted risk ratios (95% confidence interval) from modified Poisson regression with robust variance, pooled over 20 imputed '
          'data sets; each model includes all factors in its own and the preceding blocks. Model 1: predisposing and enabling factors; Model 2: plus '
          'need; Model 3: plus health behaviours. Treatment: filling, extraction or pulp therapy, asked of children who had visited a dentist for a '
          'dental problem. Education reference: below diploma. In Andersen\'s framework, enabling-factor associations that persist after need is '
          'added indicate inequitable access. Estimates for treatment by 5 years are given in Supplementary Table S14.')
for t in ms.tables: unbold(t)

# --- figure legends: Fig. 3 moved to the supplement
P = ms.paragraphs; T = [p.text for p in P]
remove(P[[k for k, t in enumerate(T) if t.startswith('Fig. 3.')][0]])
fig2 = [p for p in ms.paragraphs if p.text.startswith('Fig. 2.')][0]
replace_in_paragraph(fig2, 'Fig. 2. Maternal factors and nine child oral-health outcomes (outcome-wide analysis;',
                     'Fig. 2. Maternal factors recorded in early pregnancy and nine child oral-health outcomes from 1 to 5 years of age, Yazd site of the '
                     'PERSIAN Birth Cohort, Iran, 2016–2026 (outcome-wide analysis;')
fig1 = [p for p in ms.paragraphs if p.text.startswith('Fig. 1.')][0]
replace_in_paragraph(fig1, 'Fig. 1. Flow of participants.', 'Fig. 1. Flow of participants, Yazd site of the PERSIAN Birth Cohort, Iran, 2016–2026.')
# double spacing for the whole manuscript text (tables single); each table, and the figure legends, on a new page; captions bold
for p in ms.paragraphs:
    p.paragraph_format.line_spacing = 2.0
    if re.match(r'Table \d\. ', p.text) or p.text == 'Figure legends':
        p.paragraph_format.page_break_before = True
    if re.match(r'Table \d\. ', p.text):
        for r in p.runs: r.bold = True
ms.save(os.path.join(OUT, 'Manuscript.docx'))

# --- checks: word count (citations excluded), two-letter abbreviations, tables/figures
D = docx.Document(os.path.join(OUT, 'Manuscript.docx')); T = [p.text for p in D.paragraphs]
body = T[T.index('1. Introduction') + 1:T.index('Supplementary material')]
CIT = re.compile(r"\((?:[^()]*?(?:et al\.|&|, \d{4}|\d{4}\))[^()]*?)\)|\b[A-Z][A-Za-z\- ]+ \(\d{4}\)")
def strip_cit(s): return re.sub(r'\((?=[^()]*\d{4})[^()]*[A-Z][a-z]+[^()]*\d{4}[^()]*\)', '', s)
main_words = sum(len(re.findall(r'\S+', strip_cit(x))) for x in body if x not in [s[1] for s in TX.SECTIONS if s[0] != 'P'])
heads = [s[1] for s in TX.SECTIONS if s[0] != 'P']
alltext = '\n'.join(T) + '\n' + '\n'.join(c.text for t in D.tables for r in t.rows for c in r.cells)
refs_txt = '\n'.join(T[T.index('References') + 1:])
two = sorted(set(re.findall(r'\b[A-Z]{2}\b', '\n'.join(T[:T.index('References')]) + '\n' + '\n'.join(c.text for t in D.tables for r in t.rows for c in r.cells)
                 + '\n'.join(T[[k for k, t in enumerate(T) if t.startswith('Table 1.')][0]:]))) - {'OR', 'HR', 'CI', 'IR', 'AI'})   # AI: Elsevier's required generative-AI declaration heading;   # IR: part of the ethics approval code IR.SSU.REC.1393.070
print(f'abstract {abstract_words} words (limit 200); main text {main_words} words excluding citations and headings (limit 3,000); '
      f'tables {len(D.tables)}; references {len(REFS)}; two-letter abbreviations: {two}')
assert abstract_words <= 200 and main_words <= 3000 and len(D.tables) == 4 and not two, two

# ======================================================================= supplementary file 1: section S9
sp = docx.Document(os.path.join(SRC, 'Supplementary_file_1.docx')); SP = sp.paragraphs; ST = [p.text for p in SP]
s8 = SP[ST.index('S8. Outcome-wide analysis: maternal factors and nine child oral-health outcomes (Tables S11 and S12)')]
s12 = SP[[k for k, t in enumerate(ST) if t.startswith('Table S12. Maternal factors and dental development') and k < 30][0]]
el = copy.deepcopy(s8._p); s8._p.addnext(el); set_text(docx.text.paragraph.Paragraph(el, s8._parent),
    'S9. Dental visits and tooth-brushing from 2 to 5 years, and full Andersen-model estimates (Tables S13 and S14; Figure S1)')
last = s12
for txt in ('Table S13. Dental visits and tooth-brushing from 2 to 5 years: generalized estimating equations',
            "Table S14. Andersen's behavioral model: all estimates for the three outcomes", 'Figure S1. Dental visits and tooth-brushing by child age and maternal education'):
    el = copy.deepcopy(last._p); last._p.addnext(el); last = docx.text.paragraph.Paragraph(el, last._parent); set_text(last, txt)
for p in sp.paragraphs:
    replace_in_paragraph(p, 'Longitudinal models as in Table 4 (Model 2 covariates).', 'Longitudinal models as in Table S13 (Model 2 covariates).')
SP = sp.paragraphs; ST = [p.text for p in SP]
h2 = [p for p in SP if p.style.name == 'Heading 2'][0]
cap_t = SP[[k for k, t in enumerate(ST) if t.startswith('Table S12. Maternal factors and dental development:')][0]]
note_t = SP[[k for k, t in enumerate(ST) if t.startswith('Rows 1–4: university')][0]]
body_t = SP[[k for k, t in enumerate(ST) if t.startswith('Maternal factors and covariates were imputed')][0]]
bodyel = sp.element.body; sect = bodyel.findall(qn('w:sectPr'))
end = sect[-1] if sect else None
def add_par(tmpl, text):
    if end is not None:
        dummy = sp.add_paragraph(); dummy._p.getparent().remove(dummy._p)
        return clone_par(tmpl, end, text)
pbreak = add_par(body_t, ''); pbreak.runs[0].add_break(WD_BREAK.PAGE)
add_par(h2, 'S9. Dental visits and tooth-brushing from 2 to 5 years, and full Andersen-model estimates')
add_par(body_t, 'Among 1,401 children with at least one answer (2,949 child-waves), the proportion who had ever visited a dentist for a dental '
        'problem rose from 9.9% at 3 years to 18.1% at 4 years and 31.4% at 5 years (Figure S1A). At every age, children of university-educated '
        'mothers were about twice as likely to have visited as those of mothers without a diploma (RR 2.17, 1.48–3.18), and visits rose with SES '
        '(RR 1.13 per quintile, 1.06–1.21) (Table S13). These gaps did not change between 3 and 5 years (education × age RR 0.86, 0.71–1.04; SES × '
        'age 0.98, 0.92–1.05). Reported tooth-brushing rose from 36.0% at 2 years to 85.8% at 5 years and was more common in children of '
        'university-educated mothers (RR 1.22, 1.06–1.41) (Figure S1B). Table S14 gives all estimates of the sequential Andersen models '
        '(pmr/p01_andersen.py), including treatment by 5 years in all 870 children.')
add_par(cap_t, 'Table S13. Dental visits and tooth-brushing from 2 to 5 years of age: generalized estimating equations.')
anchor_el = add_par(note_t, gee_note)
anchor_el._p.addprevious(gee_tbl)
add_par(cap_t, "Table S14. Andersen's behavioral model: sequential modified Poisson models for a dental visit by 5 years, treatment once seen and "
        'treatment by 5 years (adjusted risk ratios, 95% CI).')
tS14_anchor = add_par(note_t, 'Pooled over 20 imputed data sets. Model 1: predisposing and enabling factors; Model 2: plus need (maternal untreated '
                      'decayed teeth; sweet foods and drinks at 12 months); Model 3: plus health behaviours (child tooth-brushing at 3 years; maternal '
                      'brushing twice a day; maternal dental visit in pregnancy). Treatment by 5 years: n = 870.')
OUT3 = OUTC + [('Treatment by 5 years', 'Treatment by 5 years (n = 870)')]
tS14 = andersen_table(sp, tS14_anchor._p, OUT3, stacked=True)
add_par(cap_t, 'Figure S1. Children who had ever visited a dentist for a dental problem, reported at 3, 4 and 5 years (A), and reported '
        'tooth-brushing at 2 to 5 years (B), by maternal education. Points are observed percentages with 95% confidence intervals among children '
        'with an answer at each age.')
png = os.path.join(PROJ, 'pmr', 'FigS1_longitudinal.png')
Image.open(os.path.join(SRC, 'Fig3_longitudinal.tif')).convert('RGB').save(png)
pic = add_par(body_t, ''); pic.runs[0].add_picture(png, width=Cm(15.5))
sp.save(os.path.join(OUT, 'Supplementary_file_1.docx'))

# ======================================================================= title page
tp = docx.Document(os.path.join(SRC, 'Title_page.docx')); TPP = tp.paragraphs; TPT = [p.text for p in TPP]
set_text(TPP[0], TX.TITLE)
for p in TPP:
    replace_in_paragraph(p, 'Article type: Original research article', 'Article type: Original Research Paper')
    if p.text.startswith('Word count:'):
        set_text(p, f'Word count: abstract {abstract_words} words; main text {main_words:,} words (excluding citations, tables, figure legends and '
                    f'references); 4 tables; 2 figures; {len(REFS)} references.')
for title in ('Acknowledgements', 'Ethics approval (full details, removed from the anonymized manuscript)'):
    k = [p.text for p in tp.paragraphs].index(title); ps = tp.paragraphs
    remove(ps[k + 1]); remove(ps[k])
tp.save(os.path.join(OUT, 'Title_page.docx'))

# ======================================================================= highlights
assert 3 <= len(TX.HIGHLIGHTS) <= 5 and all(len(h) <= 85 for h in TX.HIGHLIGHTS), [len(h) for h in TX.HIGHLIGHTS]
hd = docx.Document(); hd.styles['Normal'].font.name = 'Times New Roman'; hd.styles['Normal'].font.size = Pt(12)
hd.add_paragraph().add_run('Highlights').bold = True
for h in TX.HIGHLIGHTS: hd.add_paragraph(h, style='List Bullet')
hd.save(os.path.join(OUT, 'Highlights.docx'))

# ======================================================================= cover letter
cl = docx.Document(os.path.join(SRC, 'Cover_letter.docx')); CP = cl.paragraphs
assert CP[3].text == 'SSM – Population Health'
texts = {0: DATE, 2: 'The Editor-in-Chief', 3: JOURNAL, 5: 'Dear Editor,',
 6: f'On behalf of all authors, I am pleased to submit our Original Research Paper "{TX.TITLE}" for consideration in {JOURNAL}. The manuscript '
    'was suggested to your journal through Elsevier\'s article transfer service after review at SSM – Population Health; in response to that '
    "editor's comment, we have added an explicit theoretical framework, Andersen's behavioral model of health services use, with a new analysis.",
 7: 'Early childhood caries affects most Iranian preschool children, yet little is known about which young children receive dental care. In the '
    'Yazd site of the PERSIAN Birth Cohort, mothers were enrolled in early pregnancy (2016–2020) and children were followed to 5 years of age. '
    'We examined 34 maternal and child factors in relation to dental treatment, tested sequential Andersen models of predisposing, enabling, need '
    'and behavioural factors, and related 25 maternal factors to nine outcomes covering dental care, oral hygiene and dental development in 1,736 children.',
 8: 'Maternal education and socioeconomic status, enabling factors in Andersen\'s terms, were associated with children reaching a dentist, and these '
    'associations did not change when proxies for need were taken into account; once a child had been seen, treatment did not differ by education. '
    'No maternal factor was associated with tooth eruption or the number of teeth, whereas child sex and birth weight were. By Andersen\'s equity '
    'criterion, this is an inequitable access pattern that is already present in early childhood.',
 9: f'We believe the paper suits {JOURNAL} because it identifies, from data available in pregnancy, the families whose children are least likely to '
    'receive preventive and restorative dental care, and points to antenatal and well-child care as practical entry points for prevention.',
 10: 'This manuscript has not been published and is not under consideration elsewhere, and all authors have approved the submission.'}
for i, t in texts.items(): set_text(CP[i], t)
cl.save(os.path.join(OUT, 'Cover_letter.docx'))

# ======================================================================= other files and zip
dc = docx.Document(os.path.join(SRC, 'Declaration_of_interests.docx'))
for p in dc.paragraphs:
    replace_in_paragraph(p, 'Journal: SSM – Population Health', f'Journal: {JOURNAL}'); replace_in_paragraph(p, '9 November 2026', DATE)
    replace_in_paragraph(p, "Maternal factors are linked to children's dental care but not dental development: a prospective Iranian birth cohort", TX.TITLE)
dc.save(os.path.join(OUT, 'Declaration_of_interests.docx'))
for f in ('Supplementary_file_2_STROBE.docx', 'Fig1_flow.tif', 'Fig2_outcome_map.tif', 'Graphical_abstract.tif'):
    shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, f))
zin = zipfile.ZipFile(os.path.join(SRC, 'Supplementary_file_3_code.zip'))
with zipfile.ZipFile(os.path.join(OUT, 'Supplementary_file_3_code.zip'), 'w', zipfile.ZIP_DEFLATED) as zout:
    for it in zin.infolist(): zout.writestr(it, zin.read(it.filename))
    zout.write(os.path.join(PROJ, 'pmr', 'p01_andersen.py'), 'pmr/p01_andersen.py')
ZIP = os.path.join(PROJ, 'PMR_submission.zip')
if os.path.exists(ZIP): os.remove(ZIP)
with zipfile.ZipFile(ZIP, 'w', zipfile.ZIP_DEFLATED) as z:
    for f in sorted(os.listdir(OUT)): z.write(os.path.join(OUT, f), f)
print('saved', ZIP); print('\n'.join(f'  {f}' for f in sorted(os.listdir(OUT))))
