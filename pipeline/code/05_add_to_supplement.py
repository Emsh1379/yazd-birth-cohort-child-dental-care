"""Add the treatment-count analysis to Supplementary file 1 as section S7, Tables S10-S11 and Figure S1.
Formatting is copied from the existing supplement. The original file is not changed.
Usage: python 05_add_to_supplement.py <original Supplementary_file_1.docx> <project folder>
"""
import sys, os, json, copy
import pandas as pd
import docx
from docx.shared import Cm
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

SRC, PROJ = sys.argv[1], sys.argv[2]
R_ = os.path.join(PROJ, 'results'); F_ = os.path.join(PROJ, 'figures')
OUT = os.path.join(PROJ, 'Supplementary_file_1_with_S7.docx')
desc = json.load(open(os.path.join(R_, 'descriptives.json')))
ALL = pd.read_csv(os.path.join(R_, 'all_models.csv'))
def m(prefix): return ALL[ALL.model.str.startswith(prefix)].set_index('exposure')
def ci(r): return f'{r.est:.2f} ({r.lo:.2f}–{r.hi:.2f})'          # tables
def cit(r): return f'{r.est:.2f}, 95% CI {r.lo:.2f}–{r.hi:.2f}'   # running text (no nested brackets)

d = docx.Document(SRC)
P = d.paragraphs
def find(start, nth=0):
    hits = [p for p in P if p.text.startswith(start)]
    return hits[nth]

# ---------------------------------------------------------------- paragraph helpers (clone existing formatting)
def clone_after(anchor_el, template_p, runs):
    """Insert a copy of template_p after anchor_el, replacing its runs with [(text, bold), ...]. Returns new element."""
    new = copy.deepcopy(template_p._p)
    for r in new.findall(qn('w:r')): new.remove(r)
    tmpl_run = template_p.runs[-1]._r
    for text, bold in runs:
        r = copy.deepcopy(tmpl_run)
        for t in r.findall(qn('w:t')): r.remove(t)
        b = r.find(qn('w:rPr')).find(qn('w:b'))
        if b is not None: b.set(qn('w:val'), 'true' if bold else '0')
        t = OxmlElement('w:t'); t.set(qn('xml:space'), 'preserve'); t.text = text; r.append(t)
        new.append(r)
    anchor_el.addnext(new)
    return new

toc_line = find('S6. Quantitative bias analysis and E-values', 0)        # contents list entry
toc_table = find('Table S9. Mutually adjusted', 0)                        # contents list entry
heading_t = find('S5. Mechanism analyses', 1) if len([p for p in P if p.text.startswith('S5. Mechanism analyses')]) > 1 else None
heading_t = [p for p in P if p.style.name.startswith('Heading') and p.text.startswith('S5.')][0]
body_t = find('Decomposition. Because')
cap_t = [p for p in P if p.text.startswith('Table S4. Sensitivity') and p.runs[0].bold][0]
note_t = find('Inverse-probability weights for having')
first_cap = [p for p in P if p.text.startswith('Table S1. All exposures') and p.runs[0].bold][0]

# ---------------------------------------------------------------- 1. contents list
e = clone_after(toc_line._p, toc_line, [('S7. Number of treatment types as a count outcome (Tables S10 and S11, Figure S1)', False)])
e = clone_after(toc_table._p, toc_table, [('Table S10. All exposures: mean ratios for the number of treatment types by age 5, with decomposition', False)])
e = clone_after(e, toc_table, [('Table S11. Sensitivity analyses for the number of treatment types', False)])
e = clone_after(e, toc_table, [('Figure S1. Reaching a dentist and treatment once seen', False)])

# ---------------------------------------------------------------- 2. section S7 text (before the first table caption)
n = int(desc['n']); dist = {int(float(k)): int(v) for k, v in desc['dist'].items()}
pc = {k: 100 * v / n for k, v in dist.items()}
M_, V_, W_ = m('Main'), m('Hurdle part 1'), m('Hurdle part 2')
am = desc['adjusted_means']
edu, ses, dec, care = ('Education: university vs below diploma', 'SES, per quintile higher', 'Maternal decayed teeth, per 2',
                       'Maternal restorative care index F/(D+F), per 25 points')
C_ = m('Sensitivity: + centre')
paras = [
    'Child dmft (decayed, missing and filled primary teeth) was not available in the cohort data exports, and the 2- to 5-year questionnaires contain no '
    'examination section. As a graded proxy for treated caries experience (the m and f components of dmft), we counted the caries-related treatment types '
    f'reported at 5 years: filling, pulp therapy and extraction (0–3); fissure sealants were not counted. Of the {n} children, {dist[0]} ({pc[0]:.1f}%) had none, '
    f'{dist[1]} ({pc[1]:.1f}%) one, {dist[2]} ({pc[2]:.1f}%) two and {dist[3]} ({pc[3]:.1f}%) all three (mean {desc["mean"]:.2f}, variance {desc["var"]:.2f}).',
    'The count was analyzed with Poisson regression with robust standard errors, giving mean ratios (MR). Adjustment sets were those in Table S-A, except that '
    'birth exposures were not adjusted for child sex. Covariates were imputed with the same procedure (20 data sets), and q values were computed across 28 primary '
    'exposures; maternal diet and supplement exposures were not re-analyzed. To locate each association on the care pathway, every exposure was also analyzed '
    f'for reaching a dentist for a dental problem (RR, all {n} children) and for the number of treatment types among the {int(desc["n_visitors"])} children who had '
    'visited (MR). Sensitivity analyses used negative binomial regression, proportional-odds ordinal logistic regression, complete cases, additional adjustment '
    'for recruitment center and rural-life history, and inverse-probability-of-follow-up weights (Table S11).',
    f'Results mirrored those for any treatment (Table S10, Figure S1). The number of treatment types was higher with university education (MR {cit(M_.loc[edu])}) '
    f'and higher SES (MR {cit(M_.loc[ses])} per quintile) and lower with more maternal decayed teeth (MR {cit(M_.loc[dec])} per 2 teeth), each with q = '
    f'{M_.loc[edu].q:.3f}; the restorative care index was positively associated (MR {cit(M_.loc[care])} per 25 points; q = {M_.loc[care].q:.2f}). The adjusted '
    f'mean number of treatment types was {am["education"]["0"]:.2f}, {am["education"]["1"]:.2f} and {am["education"]["2"]:.2f} for children of mothers with '
    f'below-diploma, diploma and university education. Education and SES were associated with reaching a dentist (RR {cit(V_.loc[edu])}; RR '
    f'{cit(V_.loc[ses])} per quintile) but not with the number of treatment types once seen (MR {cit(W_.loc[edu])}; MR {cit(W_.loc[ses])}), whereas maternal '
    f'decayed teeth (MR {cit(W_.loc[dec])}) and the care index (MR {cit(W_.loc[care])}) were associated with the number once seen. No infant-feeding, dietary or '
    'child tooth-brushing exposure was associated with the count. Estimates were similar in all sensitivity analyses (Table S11), except that the SES trend '
    f'weakened after adjustment for center (MR {cit(C_.loc[ses])}). Counting treatment types therefore added little to the binary outcome: like any treatment, '
    'the count reflects care received rather than disease.']
anchor = first_cap._p.getprevious()          # last element of section S6
while anchor is not None and anchor.find('.//' + qn('w:sectPr')) is not None:
    anchor = anchor.getprevious()            # stay before the section break that starts the tables
while anchor is not None and not ''.join(anchor.itertext()).strip():
    anchor = anchor.getprevious()            # skip empty spacer paragraphs
h = copy.deepcopy(heading_t._p)
for t in h.iter(qn('w:t')): t.text = ''
h.findall('.//' + qn('w:t'))[0].text = 'S7. Number of treatment types as a count outcome'
anchor.addnext(h); last = h
for txt in paras:
    last = clone_after(last, body_t, [(txt, False)])

# ---------------------------------------------------------------- 3. tables (appended at the end, cloned formatting)
TBLPR = copy.deepcopy(d.tables[3]._tbl.find(qn('w:tblPr')))
def cell_par(tc, text, bold=False, align='left', header=False, width=1500):
    tcPr = tc.get_or_add_tcPr()
    w = OxmlElement('w:tcW'); w.set(qn('w:type'), 'dxa'); w.set(qn('w:w'), str(width)); tcPr.append(w)
    if header:
        b = OxmlElement('w:tcBorders'); bb = OxmlElement('w:bottom')
        for k, v in (('w:val', 'single'), ('w:sz', '6'), ('w:color', '000000')): bb.set(qn(k), v)
        b.append(bb); tcPr.append(b)
    p = tc.find(qn('w:p'))
    pPr = OxmlElement('w:pPr'); sp = OxmlElement('w:spacing')
    for k, v in (('w:line', '240'), ('w:lineRule', 'auto'), ('w:after', '20'), ('w:before', '20')): sp.set(qn(k), v)
    jc = OxmlElement('w:jc'); jc.set(qn('w:val'), align); pPr.append(sp); pPr.append(jc); p.append(pPr)
    r = OxmlElement('w:r'); rPr = OxmlElement('w:rPr')
    bo = OxmlElement('w:b');
    if not bold: bo.set(qn('w:val'), '0')
    it = OxmlElement('w:i'); it.set(qn('w:val'), '0'); sz = OxmlElement('w:sz'); sz.set(qn('w:val'), '17')
    rPr.append(bo); rPr.append(it); rPr.append(sz); r.append(rPr)
    t = OxmlElement('w:t'); t.set(qn('xml:space'), 'preserve'); t.text = text; r.append(t); p.append(r)

def add_table(header, rows, widths, bold_rows=()):
    t = d.add_table(rows=1 + len(rows), cols=len(header))
    tbl = t._tbl
    tbl.remove(tbl.find(qn('w:tblPr'))); tbl.insert(0, copy.deepcopy(TBLPR))
    tbl.find(qn('w:tblPr')).find(qn('w:tblW')).set(qn('w:w'), str(sum(widths)))
    grid = tbl.find(qn('w:tblGrid'))
    for gc, w in zip(grid.findall(qn('w:gridCol')), widths): gc.set(qn('w:w'), str(w))
    trPr = OxmlElement('w:trPr'); th = OxmlElement('w:tblHeader'); th.set(qn('w:val'), 'true'); trPr.append(th)
    t.rows[0]._tr.insert(0, trPr)
    for j, hd in enumerate(header):
        cell_par(t.rows[0].cells[j]._tc, hd, bold=True, align='left' if j == 0 else 'center', header=True, width=widths[j])
    for i, row in enumerate(rows, start=1):
        for j, v in enumerate(row):
            cell_par(t.rows[i].cells[j]._tc, v, bold=(i - 1) in bold_rows, align='left' if j == 0 else 'center', width=widths[j])
    return t

def caption(lead, rest):
    last_el = d.element.body[-2]      # element before the final sectPr
    return clone_after(last_el, cap_t, [(lead, True), (rest, False)])
def note(text):
    return clone_after(d.element.body[-2], note_t, [(text, False)])
def blank():
    return clone_after(d.element.body[-2], note_t, [('', False)])

# Table S10
blank()
caption('Table S10.', f' All exposures: adjusted mean ratios (MR) for the number of caries-related treatment types by age 5 (0–3; n = {n}), '
        'with risk ratios (RR) for reaching a dentist and MR for the number of treatment types once seen.')
rows, bold_rows, dom = [], [], None
for ex, r in M_.iterrows():
    if r.domain != dom:
        dom = r.domain; bold_rows.append(len(rows)); rows.append([dom, '', '', '', ''])
    q = '' if pd.isna(r.q) else (f'{r.q:.3f}' if r.q < 0.1 else f'{r.q:.2f}')
    rows.append(['   ' + ex.replace('>=', '≥'), ci(r), q, ci(V_.loc[ex]), ci(W_.loc[ex])])
add_table(['Exposure', 'Number of treatment types, MR (95% CI)', 'q', 'Reached a dentist, RR (95% CI)', 'Number once seen, MR (95% CI)'],
          rows, [3300, 1650, 650, 1650, 1650], bold_rows)
note(f'Poisson regression (log link, robust standard errors) for the number of treatment types and for the number among the {int(desc["n_visitors"])} '
     f'children who had visited a dentist for a dental problem; modified Poisson regression for having visited (all {n} children). Estimates pooled over 20 '
     'imputed data sets; adjustment sets as in Table S-A (birth exposures not adjusted for child sex). q: Benjamini–Hochberg false-discovery-rate adjusted P '
     'across 28 primary exposures; exposures without q were not in the family. Brushing at 5 years was recorded on the same form as the outcome. Falling asleep '
     'while feeding at 12 months: the answer labels of this item were not available in the exports, so codes 1–3 were compared with codes 4–5 (exploratory).')

# Table S11
blank()
caption('Table S11.', ' Sensitivity analyses for the number of caries-related treatment types by age 5: mean ratios (95% CI) unless stated.')
models = [('Main', 'Main: Poisson, multiple imputation'), ('Crude', 'Crude'), ('Any treatment', 'Any treatment (binary), RR'),
          ('Sensitivity: negative', 'Negative binomial'), ('Sensitivity: ordinal', 'Ordinal logistic, OR'), ('Sensitivity: complete', 'Complete cases'),
          ('Sensitivity: + centre', '+ center and rural-life history'), ('Sensitivity: inverse', 'Inverse-probability weighted')]
rows = [[lab] + [ci(m(pre).loc[k]) for k in (edu, ses, dec, care)] for pre, lab in models]
add_table(['Model', 'University vs below diploma', 'SES, per quintile', 'Maternal decayed teeth, per 2', 'Restorative care index, per 25 points'],
          rows, [2700, 1550, 1550, 1550, 1550])
note('Negative binomial and ordinal (proportional-odds) models pooled over the first 5 imputed data sets; complete cases: children with complete data for '
     'each model. Inverse-probability weights for having a valid 5-year dental answer among 1,939 singleton births were estimated from maternal age, education, '
     'SES quintile, gravidity, decayed and filled teeth, recruitment center, employment, brushing, child sex and birth weight (weights 0.70–1.48). '
     'Restorative care index F/(D+F) among mothers with D + F > 0 (n = 834).')

# Figure S1
blank()
caption('Figure S1.', ' Associations with the number of caries-related treatment types by age 5 (all children), with reaching a dentist for a dental '
        'problem, and with the number of treatment types once seen. Points: adjusted ratios; lines: 95% CI; log scale.')
fp = clone_after(d.element.body[-2], note_t, [('', False)])
pic_par = docx.text.paragraph.Paragraph(fp, d._body)
pic_par.runs[0].add_picture(os.path.join(F_, 'FigS1_decomposition_supplement.png'), width=Cm(15.5))
note('Models as in Table S10. MR, mean ratio; RR, risk ratio.')

d.save(OUT)
print('saved', OUT)
