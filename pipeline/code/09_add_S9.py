"""Add section S9 (outcome-wide analysis) with Tables S14-S15 to Supplementary file 1.
Input: Supplementary_file_1_with_S7_S8.docx. Output: Supplementary_file_1_with_S7_S8_S9.docx. Usage: python 09_add_S9.py <project folder>"""
import sys, os, json, copy
import pandas as pd, docx
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
PROJ = sys.argv[1]; R_ = os.path.join(PROJ, 'results')
R = pd.read_csv(os.path.join(R_, 'outcomewide_results.csv'))
T = json.load(open(os.path.join(R_, 'ow_texts.json'), encoding='utf-8'))
d = docx.Document(os.path.join(PROJ, 'Supplementary_file_1_S7.docx')); P = d.paragraphs     # from 08_add_S7_reporting.py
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
one = lambda s: [p for p in P if p.text.startswith(s)]
heading_t = [p for p in P if p.style.name.startswith('Heading') and p.text.startswith('S7.')][0]
body_t = one('Decomposition. Because')[0]
cap_t = [p for p in P if p.text.startswith('Table S4. Sensitivity') and p.runs[0].bold][0]
note_t = one('Inverse-probability weights for having')[0]
s8_last = one('To examine whether more accurate reporting')[0]          # last paragraph of section S7
toc_s8 = [p for p in P if p.text.startswith('S7. Accuracy of maternal reporting') and not p.style.name.startswith('Heading')][0]
toc_s13 = one('Table S10. Education and treatment by accuracy')[0]
clone_after(toc_s8._p, toc_s8, [('S8. Outcome-wide analysis: maternal factors and nine child oral-health outcomes (Tables S11 and S12)', False)])
e = clone_after(toc_s13._p, toc_s13, [('Table S11. Maternal factors, dental care and oral hygiene (outcome-wide analysis)', False)])
clone_after(e, toc_s13, [('Table S12. Maternal factors and dental development (outcome-wide analysis)', False)])
h = copy.deepcopy(heading_t._p); ts = h.findall('.//' + qn('w:t'))
for t in ts: t.text = ''
ts[0].text = 'S8. Outcome-wide analysis: maternal factors and nine child oral-health outcomes'
s8_last._p.addnext(h); last = h
for k in ('s9_par1', 's9_par2'): last = clone_after(last, body_t, [(T[k], False)])

TBLPR = copy.deepcopy(d.tables[3]._tbl.find(qn('w:tblPr')))
def cell_par(tc, text, bold=False, align='left', header=False, width=1500, sz='15'):
    tcPr = tc.get_or_add_tcPr(); w = OxmlElement('w:tcW'); w.set(qn('w:type'), 'dxa'); w.set(qn('w:w'), str(width)); tcPr.append(w)
    if header:
        bb = OxmlElement('w:tcBorders'); bt = OxmlElement('w:bottom')
        for k, v in (('w:val', 'single'), ('w:sz', '6'), ('w:color', '000000')): bt.set(qn(k), v)
        bb.append(bt); tcPr.append(bb)
    p = tc.find(qn('w:p')); pPr = OxmlElement('w:pPr'); sp = OxmlElement('w:spacing')
    for k, v in (('w:line', '240'), ('w:lineRule', 'auto'), ('w:after', '10'), ('w:before', '10')): sp.set(qn(k), v)
    jc = OxmlElement('w:jc'); jc.set(qn('w:val'), align); pPr.append(sp); pPr.append(jc); p.append(pPr)
    r = OxmlElement('w:r'); rPr = OxmlElement('w:rPr'); bo = OxmlElement('w:b')
    if not bold: bo.set(qn('w:val'), '0')
    it = OxmlElement('w:i'); it.set(qn('w:val'), '0'); s_ = OxmlElement('w:sz'); s_.set(qn('w:val'), sz)
    rPr.append(bo); rPr.append(it); rPr.append(s_); r.append(rPr)
    t = OxmlElement('w:t'); t.set(qn('xml:space'), 'preserve'); t.text = text; r.append(t); p.append(r)
def add_table(header, rows, widths, bold_rows):
    t = d.add_table(rows=1 + len(rows), cols=len(header)); tbl = t._tbl
    tbl.remove(tbl.find(qn('w:tblPr'))); tbl.insert(0, copy.deepcopy(TBLPR))
    tbl.find(qn('w:tblPr')).find(qn('w:tblW')).set(qn('w:w'), str(sum(widths)))
    for gc, w in zip(tbl.find(qn('w:tblGrid')).findall(qn('w:gridCol')), widths): gc.set(qn('w:w'), str(w))
    trPr = OxmlElement('w:trPr'); th = OxmlElement('w:tblHeader'); th.set(qn('w:val'), 'true'); trPr.append(th); t.rows[0]._tr.insert(0, trPr)
    for j, hd in enumerate(header): cell_par(t.rows[0].cells[j]._tc, hd, True, 'left' if j == 0 else 'center', True, widths[j])
    for i, row in enumerate(rows, 1):
        for j, v in enumerate(row): cell_par(t.rows[i].cells[j]._tc, v, (i - 1) in bold_rows, 'left' if j == 0 else 'center', False, widths[j])
end = lambda: d.element.body[-2]
cap = lambda lead, rest: clone_after(end(), cap_t, [(lead, True), (rest, False)])
note = lambda text: clone_after(end(), note_t, [(text, False)])
blank = lambda: clone_after(end(), note_t, [('', False)])
def cell(o, e):
    x = R[(R.outcome == o) & (R.exposure == e)]
    if x.empty: return '–'
    r = x.iloc[0]; mark = '*' if (r.family == 'maternal' and r.q_grid < .05) or (r.family != 'maternal' and r.p < .05) else ''
    return (f'{r.est:+.2f} ({r.lo:+.2f} to {r.hi:+.2f})' if o == 'first' else f'{r.est:.2f} ({r.lo:.2f}–{r.hi:.2f})') + mark
order = R.drop_duplicates('exposure')[['exposure', 'exposure_label', 'domain']]
def table(outs, heads, widths):
    rows, bold, dom = [], [], None
    for _, r in order.iterrows():
        if r.domain != dom: dom = r.domain; bold.append(len(rows)); rows.append([dom] + [''] * len(outs))
        rows.append(['   ' + r.exposure_label] + [cell(o, r.exposure) for o in outs])
    add_table(['Factor'] + heads, rows, widths, bold)
NOTE = ('Pooled over 20 imputed data sets; adjustment as described in section S8. *False-discovery rate q < 0.05 across 225 maternal factor–outcome tests '
        '(positive controls: P < 0.05). ')
blank()
cap('Table S11.', ' Maternal factors, dental care and oral hygiene: risk ratios (95% CI).')
table(['treat', 'pulp', 'visit', 'brush', 'floss'], ['Treatment by 5 y', 'Pulp therapy or extraction', 'Dental visit, 3–5 y', 'Tooth-brushing, 2–5 y',
      'Flossing at 5 y'], [2900, 1250, 1250, 1250, 1250, 1250])
note(NOTE + 'Dental visit and tooth-brushing: log-link generalized estimating equations over the repeated waves, adjusted also for child age (wave). '
     '–, not estimated.')
blank()
cap('Table S12.', ' Maternal factors and dental development: difference in age at first tooth (months) and risk ratios or mean ratios (95% CI).')
table(['first', 'delayed', 'teeth12', 'full24'], ['Age at first tooth, months', 'Delayed eruption', 'Teeth at 12 months (mean ratio)',
      'All 20 teeth by 24 months'], [2900, 1650, 1450, 1450, 1450])
note(NOTE + 'All models adjusted also for child sex (except the sex row). Delayed eruption: first tooth at 10 months or later, or no tooth by 12 months. '
     'Positive values for age at first tooth mean later eruption.')
OUT = os.path.join(PROJ, 'Supplementary_file_1_S7_S8.docx'); d.save(OUT); print('saved', OUT)
