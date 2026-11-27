"""Add section S8 (tooth eruption: time at risk and reporting accuracy) with Tables S12-S13 to Supplementary file 1.
Input: Supplementary_file_1_with_S7.docx (from 05_add_to_supplement.py). Output: Supplementary_file_1_with_S7_S8.docx.
Formatting is cloned from the existing supplement. Usage: python 08_add_S8.py <project folder>
"""
import sys, os, json, copy
import pandas as pd, docx
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
PROJ = sys.argv[1]; R_ = os.path.join(PROJ, 'results')
O = json.load(open(os.path.join(R_, 'eruption_results.json')))
T = pd.read_csv(os.path.join(R_, 'eruption_models.csv'))
d = docx.Document(os.path.join(PROJ, 'Supplementary_file_1_with_S7.docx'))
P = d.paragraphs
ci = lambda r: f'{r[0]:.2f} ({r[1]:.2f}–{r[2]:.2f})'
sg = lambda x: '0.00' if abs(x) < 0.005 else f'{x:+.2f}'.replace('-', '−')       # signed, no "-0.00"
cit = lambda r: f'{r[0]:.2f}, 95% CI {r[1]:.2f}–{r[2]:.2f}'

def clone_after(anchor_el, template_p, runs):
    new = copy.deepcopy(template_p._p)
    for r in new.findall(qn('w:r')): new.remove(r)
    tmpl_run = template_p.runs[-1]._r
    for text, bold in runs:
        r = copy.deepcopy(tmpl_run)
        for t in r.findall(qn('w:t')): r.remove(t)
        b = r.find(qn('w:rPr')).find(qn('w:b'))
        if b is not None: b.set(qn('w:val'), 'true' if bold else '0')
        t = OxmlElement('w:t'); t.set(qn('xml:space'), 'preserve'); t.text = text; r.append(t); new.append(r)
    anchor_el.addnext(new); return new
one = lambda start: [p for p in P if p.text.startswith(start)]
heading_t = [p for p in P if p.style.name.startswith('Heading') and p.text.startswith('S7.')][0]
body_t = one('Decomposition. Because')[0]
cap_t = [p for p in P if p.text.startswith('Table S4. Sensitivity') and p.runs[0].bold][0]
note_t = one('Inverse-probability weights for having')[0]
s7_last = one('Results mirrored those for any treatment')[0]
toc_s7 = [p for p in P if p.text.startswith('S7. Number of treatment types') and not p.style.name.startswith('Heading')][0]
toc_s11 = one('Table S11. Sensitivity analyses for the number of treatment types')[0]
assert len(one('Results mirrored those for any treatment')) == 1

# ---------------------------------------------------------------- contents list
clone_after(toc_s7._p, toc_s7, [('S8. Tooth eruption: time at risk and reporting accuracy (Tables S12 and S13)', False)])
e = clone_after(toc_s11._p, toc_s11, [('Table S12. Tooth eruption and the care pathway', False)])
clone_after(e, toc_s11, [('Table S13. Education and treatment by accuracy of maternal reporting', False)])

# ---------------------------------------------------------------- section S8 text (after S7)
E = O['eruption_determinants']; V = O['validation']; dsc = O['desc']
ft = O['Age at first tooth, per month later -> Treatment by 5 y']
paras = [
    'The 12-month form recorded whether any tooth had erupted, the age at eruption of the first tooth and the number of teeth; the 2-, 3- and 4-year '
    'forms recorded the number of teeth. We used these data for two checks. First, eruption timing determines how long the primary teeth have been '
    'exposed to caries and is not expected to depend on access to care; if the treatment outcome mainly reflected disease, earlier eruption should '
    'predict treatment. Second, a reported count above 20 primary teeth is impossible and marks less accurate reporting; if better recall in advantaged '
    'families produced the education gap, the gap should shrink among mothers who reported accurately. Models were modified Poisson regressions with '
    'available cases, adjusted for maternal age, SES quintile, education, gravidity and child sex (eruption) or for maternal age (education gap).',
    f'Age at first tooth was reported for 1,424 singleton children (mean 7.5 months, SD 2.0), and earlier eruption went with more teeth at 12 months '
    f'(Spearman ρ = {sg(O["rho_first_vs_count12"])}). Boys erupted {abs(E["sex"][0]):.2f} months earlier than girls (95% CI {abs(E["sex"][2]):.2f}–{abs(E["sex"][1]):.2f}), '
    f'whereas eruption was not associated with SES ({sg(E["ses"][0])} months per quintile, P = {E["ses"][3]:.2f}) or university education '
    f'({sg(E["C(educ_c)[T.2.0]"][0])} months, P = {E["C(educ_c)[T.2.0]"][3]:.2f}). None of six eruption measures was associated with treatment, '
    f'pulp therapy or extraction, a dental visit, or treatment once seen (Table S12); for example, the RR for treatment was {cit(ft)} per month later '
    f'eruption, and adjustment for eruption left the education gap unchanged (RR {cit(O["Education gap adjusted for age at first tooth and sex"])}).',
    f'An impossible count (more than 20 primary teeth, or none at 2–4 years) was reported by 74 of 1,387 mothers (5.3%), more often at higher SES '
    f'(RR {cit(O["Impossible count: SES per quintile"])} per quintile). Among mothers who never reported an impossible count, the education gap in '
    f'treatment was RR {cit(O["Accurate reporters only (no impossible count)"])}, and the SES gradient {cit(O["SES per quintile, accurate reporters only"])} '
    f'per quintile (Table S13). Tooth loss after a complete primary dentition was too rare to validate the extraction reports: of {V["n"]} children '
    f'with 20 teeth at 2–3 years and a count at 4 years, {V["loss"]} had fewer teeth at 4 years and {V["ext"]} mothers reported an extraction at 5 years.']
h = copy.deepcopy(heading_t._p)
ts = h.findall('.//' + qn('w:t'))
for t in ts: t.text = ''
ts[0].text = 'S8. Tooth eruption: time at risk and reporting accuracy'
s7_last._p.addnext(h); last = h
for txt in paras: last = clone_after(last, body_t, [(txt, False)])

# ---------------------------------------------------------------- tables (appended at the end)
TBLPR = copy.deepcopy(d.tables[3]._tbl.find(qn('w:tblPr')))
def cell_par(tc, text, bold=False, align='left', header=False, width=1500):
    tcPr = tc.get_or_add_tcPr()
    w = OxmlElement('w:tcW'); w.set(qn('w:type'), 'dxa'); w.set(qn('w:w'), str(width)); tcPr.append(w)
    if header:
        bb = OxmlElement('w:tcBorders'); bt = OxmlElement('w:bottom')
        for k, v in (('w:val', 'single'), ('w:sz', '6'), ('w:color', '000000')): bt.set(qn(k), v)
        bb.append(bt); tcPr.append(bb)
    p = tc.find(qn('w:p'))
    pPr = OxmlElement('w:pPr'); sp = OxmlElement('w:spacing')
    for k, v in (('w:line', '240'), ('w:lineRule', 'auto'), ('w:after', '20'), ('w:before', '20')): sp.set(qn(k), v)
    jc = OxmlElement('w:jc'); jc.set(qn('w:val'), align); pPr.append(sp); pPr.append(jc); p.append(pPr)
    r = OxmlElement('w:r'); rPr = OxmlElement('w:rPr'); bo = OxmlElement('w:b')
    if not bold: bo.set(qn('w:val'), '0')
    it = OxmlElement('w:i'); it.set(qn('w:val'), '0'); sz = OxmlElement('w:sz'); sz.set(qn('w:val'), '17')
    rPr.append(bo); rPr.append(it); rPr.append(sz); r.append(rPr)
    t = OxmlElement('w:t'); t.set(qn('xml:space'), 'preserve'); t.text = text; r.append(t); p.append(r)
def add_table(header, rows, widths):
    t = d.add_table(rows=1 + len(rows), cols=len(header)); tbl = t._tbl
    tbl.remove(tbl.find(qn('w:tblPr'))); tbl.insert(0, copy.deepcopy(TBLPR))
    tbl.find(qn('w:tblPr')).find(qn('w:tblW')).set(qn('w:w'), str(sum(widths)))
    for gc, w in zip(tbl.find(qn('w:tblGrid')).findall(qn('w:gridCol')), widths): gc.set(qn('w:w'), str(w))
    trPr = OxmlElement('w:trPr'); th = OxmlElement('w:tblHeader'); th.set(qn('w:val'), 'true'); trPr.append(th); t.rows[0]._tr.insert(0, trPr)
    for j, hd in enumerate(header): cell_par(t.rows[0].cells[j]._tc, hd, True, 'left' if j == 0 else 'center', True, widths[j])
    for i, row in enumerate(rows, 1):
        for j, v in enumerate(row): cell_par(t.rows[i].cells[j]._tc, v, False, 'left' if j == 0 else 'center', False, widths[j])
end = lambda: d.element.body[-2]
def caption(lead, rest): clone_after(end(), cap_t, [(lead, True), (rest, False)])
def note(text): clone_after(end(), note_t, [(text, False)])
def blank(): clone_after(end(), note_t, [('', False)])

blank()
caption('Table S12.', ' Tooth eruption and the care pathway: risk ratios (95% CI) for treatment, pulp therapy or extraction, a dental visit for a dental '
        'problem by 5 years, and treatment among children who visited.')
outs = ['Treatment by 5 y', 'Pulp therapy/extraction', 'Visit by 5 y', 'Treatment once seen']
rows = []
for ex in T.exposure.unique():
    g = T[T.exposure == ex].set_index('outcome')
    rows.append([ex] + [f'{g.loc[o, "RR"]:.2f} ({g.loc[o, "lo"]:.2f}–{g.loc[o, "hi"]:.2f})' for o in outs] + [f'{int(g.loc[outs[0], "n"])}'])
add_table(['Eruption measure', 'Treatment by 5 years', 'Pulp therapy or extraction', 'Visit by 5 years', 'Treatment once seen', 'n'],
          rows, [2650, 1450, 1450, 1450, 1450, 550])
note('Modified Poisson regression, available cases, adjusted for maternal age, SES quintile, education, gravidity and child sex. Age at first tooth and '
     'teeth at 12 months from the 12-month form; teeth at 24 months from the 2-year form (counts above 20 excluded). Treatment once seen: children who '
     'had visited a dentist for a dental problem by 5 years (n shown is for the first three outcomes).')
blank()
caption('Table S13.', ' Education and dental treatment by 5 years by accuracy of maternal reporting of the child\'s teeth: risk ratios (95% CI).')
rows = [[lab, ci(O[k]), f'{O[k][4]}', f'{O[k][5]}'] for lab, k in [
    ('All children (available cases)', 'All 870 (available cases)'), ('Children with a tooth count at 2–4 years', 'Children with a tooth count at 2-4 y'),
    ('Accurate reporters only', 'Accurate reporters only (no impossible count)'), ('Adjusted for reporting accuracy', 'Adjusted for reporting accuracy')]]
rows += [['SES per quintile, accurate reporters only', ci(O['SES per quintile, accurate reporters only']), f'{O["SES per quintile, accurate reporters only"][4]}',
          f'{O["SES per quintile, accurate reporters only"][5]}'],
         ['Visit by 5 years, university vs below diploma, accurate reporters only', ci(O['Visit by 5 y, accurate reporters only']),
          f'{O["Visit by 5 y, accurate reporters only"][4]}', f'{O["Visit by 5 y, accurate reporters only"][5]}'],
         ['Impossible count, university vs below diploma (all mothers with a count)', ci(O['Impossible count: university vs below diploma']),
          f'{O["Impossible count: university vs below diploma"][4]}', f'{O["Impossible count: university vs below diploma"][5]}'],
         ['Impossible count, SES per quintile (all mothers with a count)', ci(O['Impossible count: SES per quintile']),
          f'{O["Impossible count: SES per quintile"][4]}', f'{O["Impossible count: SES per quintile"][5]}']]
add_table(['Sample or outcome', 'RR (95% CI)', 'n', 'Events'], [[r[0], r[1], f'{int(r[2]):,}', r[3]] for r in rows], [5000, 1900, 900, 900])
note('Rows 1–4: university vs below-diploma education, treatment by 5 years, adjusted for maternal age. Impossible count: more than 20 primary teeth at '
     '2, 3 or 4 years, no teeth at 2–4 years, or a tooth count at 12 months after reporting that no tooth had erupted. Accurate reporters: mothers with '
     'at least one count and no impossible count.')
OUT = os.path.join(PROJ, 'Supplementary_file_1_with_S7_S8.docx'); d.save(OUT); print('saved', OUT)
