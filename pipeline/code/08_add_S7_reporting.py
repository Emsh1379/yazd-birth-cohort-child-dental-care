"""Add section S7 (accuracy of maternal reporting) with Table S10 to the original Supplementary file 1.
Usage: python 08_add_S7_reporting.py <original Supplementary_file_1.docx> <project folder>
Output: Supplementary_file_1_S7.docx (input for 09_add_S9.py, which adds the outcome-wide section S8)."""
import sys, os, json, copy
import docx
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
SRC, PROJ = sys.argv[1], sys.argv[2]
O = json.load(open(os.path.join(PROJ, 'results', 'eruption_results.json')))
d = docx.Document(SRC); P = d.paragraphs
ci = lambda r: f'{r[0]:.2f} ({r[1]:.2f}–{r[2]:.2f})'
cit = lambda r: f'{r[0]:.2f}, 95% CI {r[1]:.2f}–{r[2]:.2f}'
def clone_after(anchor_el, template_p, runs):
    new = copy.deepcopy(template_p._p)
    for r in new.findall(qn('w:r')): new.remove(r)
    tmpl = template_p.runs[-1]._r
    for text, bold in runs:
        r = copy.deepcopy(tmpl)
        for t in r.findall(qn('w:t')): r.remove(t)
        b = r.find(qn('w:rPr')).find(qn('w:b'))
        if b is not None: b.set(qn('w:val'), 'true' if bold else '0')
        t = OxmlElement('w:t'); t.set(qn('xml:space'), 'preserve'); t.text = text; r.append(t); new.append(r)
    anchor_el.addnext(new); return new
toc_s6 = [p for p in P if p.text.startswith('S6. Quantitative bias analysis') and not p.style.name.startswith('Heading')][0]
toc_s9 = [p for p in P if p.text.startswith('Table S9. Mutually adjusted')][0]
heading_t = [p for p in P if p.style.name.startswith('Heading') and p.text.startswith('S5.')][0]
body_t = [p for p in P if p.text.startswith('Decomposition. Because')][0]
cap_t = [p for p in P if p.text.startswith('Table S4. Sensitivity') and p.runs[0].bold][0]
note_t = [p for p in P if p.text.startswith('Inverse-probability weights for having')][0]
first_cap = [p for p in P if p.text.startswith('Table S1. All exposures') and p.runs[0].bold][0]
clone_after(toc_s6._p, toc_s6, [('S7. Accuracy of maternal reporting (Table S10)', False)])
clone_after(toc_s9._p, toc_s9, [('Table S10. Education and treatment by accuracy of maternal reporting', False)])
anchor = first_cap._p.getprevious()
while anchor is not None and (anchor.find('.//' + qn('w:sectPr')) is not None or not ''.join(anchor.itertext()).strip()):
    anchor = anchor.getprevious()                       # end of section S6, before the section break that starts the tables
h = copy.deepcopy(heading_t._p); ts = h.findall('.//' + qn('w:t'))
for t in ts: t.text = ''
ts[0].text = 'S7. Accuracy of maternal reporting'
anchor.addnext(h)
text = ('To examine whether more accurate reporting in advantaged families could explain the education gap, we used the tooth counts recorded at '
        '2, 3 and 4 years. A count above 20 primary teeth, no teeth at 2–4 years, or a tooth count at 12 months after reporting that no tooth had '
        'erupted is impossible and marks less accurate reporting. Such a count was reported by 74 of 1,387 mothers (5.3%), more often at higher SES '
        f'(RR {cit(O["Impossible count: SES per quintile"])} per quintile). Among mothers who never reported an impossible count, the education gap '
        f'in treatment was RR {cit(O["Accurate reporters only (no impossible count)"])}, and the SES gradient {cit(O["SES per quintile, accurate reporters only"])} '
        'per quintile (Table S10). Models were modified Poisson regressions with available cases, adjusted for maternal age.')
clone_after(h, body_t, [(text, False)])
# Table S10 at the end
TBLPR = copy.deepcopy(d.tables[3]._tbl.find(qn('w:tblPr')))
def cell_par(tc, txt, bold, align, header, width):
    tcPr = tc.get_or_add_tcPr(); w = OxmlElement('w:tcW'); w.set(qn('w:type'), 'dxa'); w.set(qn('w:w'), str(width)); tcPr.append(w)
    if header:
        bb = OxmlElement('w:tcBorders'); bt = OxmlElement('w:bottom')
        for k, v in (('w:val', 'single'), ('w:sz', '6'), ('w:color', '000000')): bt.set(qn(k), v)
        bb.append(bt); tcPr.append(bb)
    p = tc.find(qn('w:p')); pPr = OxmlElement('w:pPr'); sp = OxmlElement('w:spacing')
    for k, v in (('w:line', '240'), ('w:lineRule', 'auto'), ('w:after', '20'), ('w:before', '20')): sp.set(qn(k), v)
    jc = OxmlElement('w:jc'); jc.set(qn('w:val'), align); pPr.append(sp); pPr.append(jc); p.append(pPr)
    r = OxmlElement('w:r'); rPr = OxmlElement('w:rPr'); bo = OxmlElement('w:b')
    if not bold: bo.set(qn('w:val'), '0')
    it = OxmlElement('w:i'); it.set(qn('w:val'), '0'); sz = OxmlElement('w:sz'); sz.set(qn('w:val'), '17')
    rPr.append(bo); rPr.append(it); rPr.append(sz); r.append(rPr)
    t = OxmlElement('w:t'); t.set(qn('xml:space'), 'preserve'); t.text = txt; r.append(t); p.append(r)
end = lambda: d.element.body[-2]
clone_after(end(), note_t, [('', False)])
clone_after(end(), cap_t, [('Table S10.', True), (" Education and dental treatment by 5 years by accuracy of maternal reporting of the child's teeth: risk ratios (95% CI).", False)])
rows = [(lab, O[k]) for lab, k in [('All children (available cases)', 'All 870 (available cases)'), ('Children with a tooth count at 2–4 years', 'Children with a tooth count at 2-4 y'),
        ('Accurate reporters only', 'Accurate reporters only (no impossible count)'), ('Adjusted for reporting accuracy', 'Adjusted for reporting accuracy'),
        ('SES per quintile, accurate reporters only', 'SES per quintile, accurate reporters only'),
        ('Visit by 5 years, university vs below diploma, accurate reporters only', 'Visit by 5 y, accurate reporters only'),
        ('Impossible count, university vs below diploma (all mothers with a count)', 'Impossible count: university vs below diploma'),
        ('Impossible count, SES per quintile (all mothers with a count)', 'Impossible count: SES per quintile')]]
widths = [5000, 1900, 900, 900]
t = d.add_table(rows=1 + len(rows), cols=4); tbl = t._tbl
tbl.remove(tbl.find(qn('w:tblPr'))); tbl.insert(0, copy.deepcopy(TBLPR)); tbl.find(qn('w:tblPr')).find(qn('w:tblW')).set(qn('w:w'), str(sum(widths)))
for gc, w in zip(tbl.find(qn('w:tblGrid')).findall(qn('w:gridCol')), widths): gc.set(qn('w:w'), str(w))
for j, hd in enumerate(['Sample or outcome', 'RR (95% CI)', 'n', 'Events']): cell_par(t.rows[0].cells[j]._tc, hd, True, 'left' if j == 0 else 'center', True, widths[j])
for i, (lab, r) in enumerate(rows, 1):
    for j, v in enumerate([lab, ci(r), f'{int(r[4]):,}', f'{int(r[5])}']): cell_par(t.rows[i].cells[j]._tc, v, False, 'left' if j == 0 else 'center', False, widths[j])
clone_after(end(), note_t, [('Rows 1–4: university vs below-diploma education, treatment by 5 years, adjusted for maternal age. Impossible count: more than 20 '
                             'primary teeth at 2, 3 or 4 years, no teeth at 2–4 years, or a tooth count at 12 months after reporting that no tooth had erupted. '
                             'Accurate reporters: mothers with at least one count and no impossible count.', False)])
OUT = os.path.join(PROJ, 'Supplementary_file_1_S7.docx'); d.save(OUT); print('saved', OUT)
