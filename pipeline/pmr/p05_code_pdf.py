"""Supplementary file 3 (analysis code) as a document, for submission systems that do not accept .zip files.
Writes a .docx listing (Word then converts it to PDF, which shapes the Persian questionnaire labels correctly).
Usage: python p05_code_pdf.py <code zip> <output docx>"""
import sys, zipfile
import docx
from docx.shared import Pt, Cm
from docx.oxml.ns import qn
sys.stdout.reconfigure(encoding='utf-8')
z = zipfile.ZipFile(sys.argv[1])
files = [i.filename for i in z.infolist() if not i.is_dir()]
files = ['README.txt'] + [f for f in files if f != 'README.txt']
TITLE = "Maternal factors are linked to children's dental care but not dental development: a prospective Iranian birth cohort"
d = docx.Document()
for s in d.sections:
    s.left_margin = s.right_margin = Cm(1.6); s.top_margin = s.bottom_margin = Cm(1.6)
st = d.styles['Normal']; st.font.name = 'Times New Roman'; st.font.size = Pt(11)
def para(text, font='Times New Roman', size=11, bold=False, after=0, page_break=False):
    p = d.add_paragraph(); pf = p.paragraph_format
    pf.space_after = Pt(after); pf.space_before = Pt(0); pf.line_spacing = 1.0; pf.page_break_before = page_break
    r = p.add_run(text); r.font.name = font; r.font.size = Pt(size); r.bold = bold
    rf = r._r.get_or_add_rPr().get_or_add_rFonts()
    for k in ('w:ascii', 'w:hAnsi', 'w:cs', 'w:eastAsia'): rf.set(qn(k), font if k != 'w:cs' else 'Tahoma')
    return p
para('Supplementary file 3. Analysis code', size=14, bold=True, after=6)
para(TITLE, size=11, after=6)
para('Python scripts for data preparation, statistical analysis, tables and figures, reproduced in full below '
     '(the same files are available from the authors as a .zip archive). Contents:', size=10, after=4)
for f in files: para('    ' + f, 'Courier New', 9)
for f in files:
    para(f, size=12, bold=True, after=4, page_break=True)
    for line in z.read(f).decode('utf-8').splitlines():
        para(line.expandtabs(4) or ' ', 'Courier New', 7.5)
d.save(sys.argv[2])
print('saved', sys.argv[2])
