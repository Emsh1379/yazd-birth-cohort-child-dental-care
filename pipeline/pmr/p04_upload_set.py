"""Upload set for the Preventive Medicine Reports Editorial Manager (Research paper), numbered in the order of the item list:
Cover letter, Highlights, Declarations, Manuscript (title page + manuscript; no separate title-page item, single-anonymized review),
Declaration of competing interests, Figures, Supplementary material.
Usage: python p04_upload_set.py <project folder>   (run after p03_build_pmr.py; the manuscript merge is done by Word in p04_merge.ps1)"""
import sys, os, shutil
import docx
from docx.shared import Pt
sys.stdout.reconfigure(encoding='utf-8')
PROJ = sys.argv[1]; SRC = os.path.join(PROJ, 'PMR_submission'); OUT = os.path.join(PROJ, 'PMR_upload')
if os.path.exists(OUT): shutil.rmtree(OUT)
os.makedirs(OUT)
TITLE = "Maternal factors are linked to children's dental care but not dental development: a prospective Iranian birth cohort"

# --- Declarations (statements gathered in one file)
ms = docx.Document(os.path.join(SRC, 'Manuscript.docx')); T = [p.text for p in ms.paragraphs]
tp = docx.Document(os.path.join(SRC, 'Title_page.docx')); TT = [p.text for p in tp.paragraphs]
def after(lst, head): return lst[lst.index(head) + 1]
d = docx.Document(); st = d.styles['Normal']; st.font.name = 'Times New Roman'; st.font.size = Pt(12)
d.add_paragraph().add_run('Declarations').bold = True
d.add_paragraph(TITLE).runs[0].italic = True
for head, text in [
    ('Ethics approval and consent to participate', after(T, 'Ethics statement')),
    ('Data availability', after(T, 'Data availability statement')),
    ('Funding', after(T, 'Funding')),
    ('Declaration of competing interest', after(T, 'Declaration of competing interest')),
    ('CRediT authorship contribution statement', after(TT, 'CRediT authorship contribution statement')),
    ('Declaration of generative AI and AI-assisted technologies in the manuscript preparation process',
     after(T, 'Declaration of generative AI and AI-assisted technologies in the manuscript preparation process'))]:
    d.add_paragraph().add_run(head).bold = True
    d.add_paragraph(text)
d.save(os.path.join(OUT, '03_Declarations.docx'))

for src, dst in [('Cover_letter.docx', '01_Cover_letter.docx'), ('Highlights.docx', '02_Highlights.docx'),
                 ('Declaration_of_interests.docx', '05_Declaration_of_competing_interests.docx'),
                 ('Fig1_flow.tif', '06_Figure_1_flow.tif'), ('Fig2_outcome_map.tif', '07_Figure_2_outcome_map.tif'),
                 ('Supplementary_file_1.docx', '08_Supplementary_file_1.docx'), ('Supplementary_file_2_STROBE.docx', '09_Supplementary_file_2_STROBE.docx'),
                 ('Supplementary_file_3_code.zip', '10_Supplementary_file_3_code.zip'), ('Graphical_abstract.tif', '11_Graphical_abstract_optional.tif')]:
    shutil.copy2(os.path.join(SRC, src), os.path.join(OUT, dst))
print('\n'.join(sorted(os.listdir(OUT))))
