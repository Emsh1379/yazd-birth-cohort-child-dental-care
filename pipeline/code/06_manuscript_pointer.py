"""Add a pointer to Supplementary section S7 in the manuscript (new copy; original unchanged).
Usage: python 06_manuscript_pointer.py <original Manuscript_anonymized.docx> <project folder>
"""
import sys, os, copy
import pandas as pd, docx
from docx.oxml.ns import qn

SRC, PROJ = sys.argv[1], sys.argv[2]
OUT = os.path.join(PROJ, 'Manuscript_anonymized_with_S7.docx')
ALL = pd.read_csv(os.path.join(PROJ, 'results', 'all_models.csv'))
M_ = ALL[ALL.model.str.startswith('Main')].set_index('exposure')
f = lambda k, unit='': f'{M_.loc[k].est:.2f}{unit}, {M_.loc[k].lo:.2f}–{M_.loc[k].hi:.2f}'   # manuscript style: RR 1.15 per quintile, 1.05–1.25

d = docx.Document(SRC)
def append(par, text):
    r = copy.deepcopy(par.runs[-1]._r)
    for t in r.findall(qn('w:t')): r.remove(t)
    t = r.makeelement(qn('w:t'), {}); t.set(qn('xml:space'), 'preserve'); t.text = text; r.append(t)
    par._p.append(r)

sens = [p for p in d.paragraphs if p.text.startswith('Estimates were similar with inverse-probability weighting')]
supp = [p for p in d.paragraphs if p.text.startswith('Supplementary file 1. Supplementary methods and results')]
assert len(sens) == 1 and len(supp) == 1, 'anchor paragraphs not found exactly once'

append(sens[0], ' With the number of treatment types (0–3) as the outcome, results were similar (mean ratio for university education '
       f'{f("Education: university vs below diploma")}; SES {f("SES, per quintile higher", " per quintile")}; maternal decayed teeth '
       f'{f("Maternal decayed teeth, per 2", " per two teeth")}), and the education and SES associations again arose at '
       'reaching a dentist (Supplementary file 1, section S7).')

p = supp[0]
last = p.runs[-1]
assert last.text.rstrip().endswith('bias analysis and E-values, and additional longitudinal results.'), last.text[-80:]
last.text = last.text.rstrip().replace('bias analysis and E-values, and additional longitudinal results.',
                                       'bias analysis and E-values, additional longitudinal results, and the number of treatment types as a count outcome.')
d.save(OUT)
print('saved', OUT)
print(sens[0].text[-420:]); print(p.text[-200:])
