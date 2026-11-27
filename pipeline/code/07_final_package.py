"""Assemble the final IDJ submission zip.

- Corrects the wording about child dental examinations: the child follow-up did not include a dental
  examination, so child dmft was never recorded (manuscript and Supplementary file 1).
- Updates the main-text word count on the title page.
- Adds the treatment-count scripts to Supplementary file 3 (code).
- Copies the other package files unchanged; internal notes are left out.
The original package folder is not modified.

Usage: python 07_final_package.py <original IDJ_submission_package folder> <project folder>
"""
import sys, os, re, shutil, zipfile, io, copy
import docx, docx.text.paragraph
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

PKG, PROJ = sys.argv[1], sys.argv[2]
OUT_DIR = os.path.join(PROJ, 'IDJ_final_submission')
if os.path.exists(OUT_DIR): shutil.rmtree(OUT_DIR)
os.makedirs(OUT_DIR)


def replace_in_paragraph(par, old, new):
    """Replace text that may span several runs; keeps the formatting of the run where the match starts."""
    runs = par.runs; full = ''.join(r.text for r in runs)
    i = full.find(old)
    if i < 0: return False
    j = i + len(old); pos = 0; done = False
    for r in runs:
        a, b = pos, pos + len(r.text); pos = b
        if b <= i or a >= j: continue
        s, e = max(i, a) - a, min(j, b) - a
        if not done:
            r.text = r.text[:s] + new + r.text[e:]; done = True
        else:
            r.text = r.text[e:]
    return True


def fix(doc, pairs, name):
    for old, new in pairs:
        hits = sum(replace_in_paragraph(p, old, new) for p in doc.paragraphs)
        assert hits == 1, f'{name}: expected 1 match, found {hits}: {old[:70]}'


def main_text_words(path):
    ps = [p.text for p in docx.Document(path).paragraphs]
    s = [i for i, t in enumerate(ps) if t.strip() == 'Introduction' and i > 5][0]
    e = min(i for i, t in enumerate(ps) if i > s and t.strip() in ('Supplementary material', 'References', 'Acknowledgements'))
    return sum(len(re.findall(r'\S+', t)) for t in ps[s + 1:e])


# ---------------------------------------------------------------- manuscript (starts from the copy with the S7 pointer)
ms_src = os.path.join(PROJ, 'Manuscript_anonymized_with_S7.docx')
ms = docx.Document(ms_src)
fix(ms, [
    ("At the 3-, 4- and 5-year follow-ups, the practitioner recorded the mother's answers and examined the child.",
     "At the 3-, 4- and 5-year follow-ups, the practitioner recorded the mother's answers; the child follow-up did not include a dental "
     "examination, so the children's decayed, missing and filled primary teeth (dmft) were not recorded."),
    ("The oral health practitioners also examined the children, but the examination findings (dmft) were not part of the data available for "
     "this analysis, so treated and untreated caries could not be separated.",
     "The child follow-up did not include a dental examination, so child dmft was not recorded and treated and untreated caries could not be separated."),
    ("Linking the practitioners' examination findings to these data would allow treated and untreated caries to be separated",
     "Adding a dental examination of the children (dmft) to future follow-up waves would allow treated and untreated caries to be separated"),
    # corrections found when every number was re-derived from the raw exports (verify/ scripts)
    ("their mean DMFT was 11.3 (D 2.3, M 3.3, F 5.6)", "their mean DMFT was 11.2 (D 2.3, M 3.4, F 5.6)"),
    ("Restorative care index: F/(D + F) in mothers with D + F > 0 (n = 836).",
     "Restorative care index: F/(D + F) in mothers with D + F > 0 (n = 779 with observed data; 836 on average after imputation)."),
    # Removed analyses (count outcome; eruption as exposure); kept: reporting accuracy -> Supplementary section S7 (code/08_add_S7_reporting.py)
    (" With the number of treatment types (0–3) as the outcome, results were similar (mean ratio for university education 2.33, 1.36–3.99; SES 1.15 "
     "per quintile, 1.04–1.27; maternal decayed teeth 0.84 per two teeth, 0.74–0.95), and the education and SES associations again arose at reaching "
     "a dentist (Supplementary file 1, section S7).",
     " The education gap persisted among mothers who never reported an impossible number of primary teeth (RR 2.41, 1.32–4.40; Supplementary file 1, "
     "section S7)."),
    ("additional longitudinal results, and the number of treatment types as a count outcome.",
     "additional longitudinal results, accuracy of maternal reporting, and the full outcome-wide results."),
    # association language (no causal verbs) and shortening
    ("The aim of this study was to identify maternal and child determinants of dental treatment by age 5 in an Iranian birth cohort, to locate where in "
     "the care pathway (reaching a dentist or receiving treatment once seen) socioeconomic differences arise, and to describe dental visits from age 3 to 5.",
     "The aim of this study was to identify maternal and child factors associated with dental treatment by age 5 in an Iranian birth cohort, to locate "
     "where in the care pathway (reaching a dentist or receiving treatment once seen) socioeconomic differences appear, to describe dental visits from "
     "age 3 to 5, and to compare the maternal factors associated with children's dental care with those associated with their dental development."),
    ("Third, the specificity of the child sugar association was tested with negative-control exposures: other food groups from the same questionnaire "
     "(fruit, vegetables, staple foods, protein foods and dairy), and adjustment of sugar for the total frequency of non-sugary foods.",
     "Third, the child sugar association was compared with that of other food groups from the same questionnaire."),
    ("The education and SES gaps arose entirely at the first step of the care pathway (Table 3).",
     "The education and SES gaps appeared at the first step of the care pathway (Table 3)."),
    ("In contrast, the mother's own care pattern acted after the visit:", "In contrast, the mother's own care pattern was associated with the step after the visit:"),
    ("Each additional daily occasion of sugary foods or drinks at 4 years was associated with treatment by 5 years (RR 1.11, 1.03–1.20). This association "
     "was not specific: fruit (RR 1.22 per SD), vegetables (1.17), staple foods (1.16) and protein foods (1.15) were associated with treatment to a similar "
     "degree as sugar (1.18 per SD), and sugar was no longer associated after adjustment for the total frequency of non-sugary foods (RR 1.09, 0.94–1.26) "
     "(Supplementary Table S6). Sugar intake also predicted multivitamin and zinc use (RR 1.10 and 1.20), so the association probably reflects reporting "
     "style or overall food frequency rather than cariogenic sugar.",
     "Sugary foods and drinks at 4 years were associated with treatment by 5 years (RR 1.11 per daily occasion, 1.03–1.20), but fruit, vegetables, staple "
     "foods and protein foods were associated to a similar degree, and the sugar association disappeared after adjustment for the total frequency of "
     "non-sugary foods (RR 1.09, 0.94–1.26; Supplementary Table S6), suggesting reporting style or overall food frequency rather than cariogenic sugar."),
    ("and both acted at the point of reaching a dentist: once a child had been seen, treatment did not depend on social position.",
     "and both were associated with reaching a dentist: once a child had been seen, treatment did not differ by social position."),
    ("and this association acted after the visit.", "and this association concerned the step after the visit."),
    ("The decomposition locates the gap precisely.", "The decomposition locates the gap."),
    ("and children followed the same pattern.", "and their children's treatment showed the same pattern."),
    ("because its components acted in opposite directions;", "because its components were associated in opposite directions;"),
    ("they show that such factors did not determine which children were treated. The child sugar association illustrates a further problem. Sugar "
     "intake at 4 years was associated with treatment, but so were fruit, vegetables, staple foods and protein foods, and the sugar association "
     "disappeared after adjustment for total food frequency. Associations between food-frequency questionnaires and dental outcomes in cohorts should "
     "therefore be tested for specificity before they are interpreted as dietary effects.",
     "they show that such factors were not associated with which children were treated. The child sugar association was not specific to sugar, so "
     "food-frequency associations with dental outcomes should be tested for specificity before they are interpreted as dietary effects."),
    ("dental treatment of young children followed the mother's education and her own pattern of dental care rather than biological or dietary risk factors.",
     "dental treatment of young children was associated with the mother's education and her own pattern of dental care rather than with biological or "
     "dietary risk factors."),
    ("The education gap arose at reaching a dentist, was present by age 3", "The education gap appeared at reaching a dentist, was present by age 3"),
    ("Where the socioeconomic gap arises:", "Where the socioeconomic gap appears:"),
    ("Where the gaps arise", "Where the gaps appear"),
    ("allow many candidate determinants to be examined prospectively", "allow many candidate factors to be examined prospectively"),
    # Discussion: remove repetition of the Introduction (references stay cited elsewhere: 9, 10 here; 11-13 in the Introduction)
    ("In the Pelotas cohort, most of the effect of the mother's dental attendance on her child's caries was mediated by the child's attendance,11 and in "
     "the Dunedin study the mother's oral health predicted her child's caries into adulthood.12,13 In our data", "In our data"),
    ("Brazil, where 37% of 5-year-olds had ever visited a dentist and maternal education predicted both routine and problem visits,", "Brazil"),
    ("Belgium, where maternal education and parents' own recent dental visits predicted children's early attendance.", "Belgium."),
    ("This pattern is what would be expected if education affects care-seeking rather than the burden of illness, and it argues against",
     "This argues against"),
    # IDJ guide: ethics statement must give the date and reference number of the approval (4 Azar 1393 = 25 November 2014)
    ("(approval reference IR.SSU.REC.1393.070; project number 4044)",
     "(approval reference IR.SSU.REC.1393.070, approved on 25 November 2014; project number 4044)"),
    # reference 4: article number added from the Crossref record of doi 10.1186/s12903-026-08889-0
    ("BMC Oral Health 2026;26. https://doi.org/10.1186/s12903-026-08889-0", "BMC Oral Health 2026;26:1835. https://doi.org/10.1186/s12903-026-08889-0"),
], 'manuscript')

def fix_table_cell(doc, row_label, old, new):
    hits = 0
    for t in doc.tables:
        for r in t.rows:
            if r.cells[0].text.strip().startswith(row_label):
                for c in r.cells[1:]:
                    for p in c.paragraphs: hits += replace_in_paragraph(p, old, new)
    assert hits == 1, f'table cell {row_label}: {hits} matches'
fix_table_cell(ms, 'University vs below diploma', '1,466/3,089', '1,395/2,954')     # brushing GEE: n actually fitted

# acknowledgements: IDJ asks for a separate section directly before the references, not on the title page
ai_head = [p for p in ms.paragraphs if p.text.startswith('Declaration of generative AI')][0]
ai_body = [p for p in ms.paragraphs if p.text.startswith('During the preparation of this work')][0]
h = copy.deepcopy(ai_head._p); b = copy.deepcopy(ai_body._p)
ai_body._p.addnext(h); h.addnext(b)
hp, bp = docx.text.paragraph.Paragraph(h, ai_body._parent), docx.text.paragraph.Paragraph(b, ai_body._parent)
for par, text in ((hp, 'Acknowledgements'), (bp, 'We thank the participants and the staff of the Yazd site of the PERSIAN Birth Cohort, '
                                                 'and the oral health practitioners who collected the maternal and child oral-health data.')):
    par.runs[0].text = text
    for r in par.runs[1:]: r.text = ''
# ---------------------------------------------------------------- outcome-wide analysis (outcomewide/ scripts; texts generated from results)
import json
OW = json.load(open(os.path.join(PROJ, 'results', 'ow_texts.json'), encoding='utf-8'))
def par(start):
    hits = [p for p in ms.paragraphs if p.text.startswith(start)]
    assert len(hits) == 1, f'{start}: {len(hits)}'; return hits[0]
def set_labeled(p, text):                          # keep the bold label run, replace the rest
    p.runs[1].text = ' ' + text.split(': ', 1)[1]
    for r in p.runs[2:]: r.text = ''
for start, key in [('Introduction and aims:', 'abstract_intro'), ('Methods: In the Yazd', 'abstract_methods'), ('Results: By age 5', 'abstract_results'),
                   ('Conclusions: Treatment of young', 'abstract_conclusions'), ('Clinical relevance:', 'abstract_relevance')]:
    set_labeled(par(start), OW[key])
SUP = copy.deepcopy([r for r in par('Sensitivity analyses included').runs if r.text.strip() == '26'][0]._r)
def insert_after(anchor, template, segments):
    """Clone template paragraph after anchor with segments [(text, superscript?)]; returns the new Paragraph."""
    new = copy.deepcopy(template._p)
    for r in new.findall(qn('w:r')): new.remove(r)
    base = template.runs[0]._r
    for text, sup in segments:
        r = copy.deepcopy(SUP if sup else base)
        for t in r.findall(qn('w:t')): r.remove(t)
        t = OxmlElement('w:t'); t.set(qn('xml:space'), 'preserve'); t.text = text; r.append(t); new.append(r)
    anchor._p.addnext(new); return docx.text.paragraph.Paragraph(new, anchor._parent)
body_m = par('Sensitivity analyses included')
insert_after(body_m, body_m, [(OW['methods_par'], False)])
h_t = par('Dental visits from 3 to 5 years'); r_anchor = par('Among 1,401 children with at least one answer')
h_new = insert_after(r_anchor, h_t, [(OW['results_heading'], False)])
insert_after(h_new, r_anchor, [(OW['results_par'] + OW['results_pointer'], False)])
disc = par('The decomposition locates the gap')
a, b2 = OW['discussion_par'].split('behaviour.11 ')
insert_after(disc, disc, [(a + 'behaviour.', False), ('11', True), (' ' + b2, False)])
for p in ms.paragraphs:
    if p.text.startswith('In this Iranian birth cohort, one in four children'): replace_in_paragraph(p, 'did not narrow by 5 years.', 'did not narrow by 5 years.' + OW['discussion_summary_add'])
fix(ms, [
    ('negative-control outcomes and exposures, and bias analyses.', 'negative-control outcomes and exposures, bias analyses, and an outcome-wide comparison of dental care with dental development.'),
    ('measured with a food-frequency questionnaire close to the outcome.', 'measured with a food-frequency questionnaire close to the outcome, and tooth eruption and tooth counts were reported by the mother.'),
    ('with biological or dietary risk factors.', 'with biological or dietary risk factors.' + OW['conclusion_add']),
    ('grouped into seven domains (Fig. 2).', 'grouped into seven domains (Supplementary Table S1).'),
    ('(Fig. 2; Supplementary Table S1)', '(Supplementary Table S1; Fig. 2, first column)'),
], 'manuscript (outcome-wide)')
leg = par('Fig. 2. Exposure-wide analysis')
leg.runs[0].text = 'Fig. 2.'; leg.runs[1].text = ' ' + OW['fig2_legend'].split('Fig. 2. ', 1)[1]
for r in leg.runs[2:]: r.text = ''
ms_out = os.path.join(OUT_DIR, 'Manuscript_anonymized.docx'); ms.save(ms_out)

# word count: keep the original counting convention, add the change
orig_ms = os.path.join(PKG, 'Manuscript_anonymized.docx')
delta = main_text_words(ms_out) - main_text_words(orig_ms)
new_words = 3434 + delta
print('main text words: 3,434 ->', f'{new_words:,}', f'(+{delta})')

# ---------------------------------------------------------------- Supplementary file 1 (starts from the copy with S7)
sp = docx.Document(os.path.join(PROJ, 'Supplementary_file_1_S7_S8.docx'))     # from 08_add_S7_reporting.py + 09_add_S9.py
fix(sp, [
    ("who recorded the mother’s answers and examined the child; the examination findings were not part of the data available for this analysis.",
     "who recorded the mother’s answers; the child follow-up did not include a dental examination, so child dmft (decayed, missing and filled "
     "primary teeth) was not recorded."),
], 'supplement')
sp.save(os.path.join(OUT_DIR, 'Supplementary_file_1.docx'))

# ---------------------------------------------------------------- title page word count
tp = docx.Document(os.path.join(PKG, 'Title_page.docx'))
fix(tp, [('Short title: Maternal factors and child dental treatment', 'Short title: Maternal factors and child oral health'),
         ('main text 3,434 words', f'main text {new_words:,} words'), ('abstract 250 words', f'abstract {OW["abstract_words"]} words')], 'title page')
for p in [p for p in tp.paragraphs if p.text.strip() == 'Acknowledgements' or p.text.startswith('We thank the participants')]:
    p._p.getparent().remove(p._p)                                  # moved to the manuscript (IDJ guide)
tp.save(os.path.join(OUT_DIR, 'Title_page.docx'))

# cover letter: IDJ asks that it contain no author declarations
cl = docx.Document(os.path.join(PKG, 'Cover_letter.docx'))
fix(cl, [(' The study used data from the PERSIAN Birth Cohort with ethics approval and informed consent; the declarations are provided in the '
          'manuscript and the title page.', ''),
         ('rather than confounding by disease.', 'rather than confounding by disease.' + OW['cover_add']),
         ('as determinants of dental treatment by age 5', 'in relation to dental treatment by age 5'),
         ('and they acted entirely at the point of reaching a dentist:', 'and both were associated only with reaching a dentist:')], 'cover letter')
cl.save(os.path.join(OUT_DIR, 'Cover_letter.docx'))

# ---------------------------------------------------------------- Supplementary file 3: code
zin = zipfile.ZipFile(os.path.join(PKG, 'Supplementary_file_3_code.zip'))
buf = os.path.join(OUT_DIR, 'Supplementary_file_3_code.zip')
with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zout:
    for it in zin.infolist():
        data = zin.read(it.filename)
        if it.filename == 'README.txt':
            data = (data.decode('utf-8').replace(
                        'Maternal education, maternal restorative care and dental treatment in early childhood: a prospective Iranian birth cohort',
                        "Maternal factors are linked to children's dental care but not dental development: a prospective Iranian birth cohort").rstrip() +
                '\n\nAdditional analyses (run in this order; <exports> = folder of cohort exports, <project> = working folder):\n'
                'build/01_build.py <exports> <project> - child and maternal data set rebuilt from the cohort exports.\n'
                'eruption/v01_build.py <exports> <project>, eruption/e01_build.py <exports> <project> - remaining maternal variables, tooth counts\n'
                '  and eruption (ffqrows.py is a helper); eruption/e02_analysis.py <project> - accuracy of maternal reporting (Supplementary file 1, S7).\n'
                'outcomewide/o01_build_impute.py, o02_models.py, o03_figure.py <project> - 25 maternal factors x nine child oral-health outcomes\n'
                '  (Fig. 2; Supplementary file 1, S8).\n').encode('utf-8')
        zout.writestr(it, data)
    zout.write(os.path.join(PROJ, 'code', '01_build.py'), 'build/01_build.py')
    for sub, f in (('verify', 'v01_build.py'), ('verify', 'ffqrows.py'), ('eruption', 'e01_build.py'), ('eruption', 'e02_analysis.py')):
        zout.write(os.path.join(PROJ, sub, f), 'eruption/' + f)
    for f in ('o01_build_impute.py', 'o02_models.py', 'o03_figure.py'):
        zout.write(os.path.join(PROJ, 'outcomewide', f), 'outcomewide/' + f)

# ---------------------------------------------------------------- unchanged files
for f in ('Declaration_of_interests.docx', 'Supplementary_file_2_STROBE.docx',
          'Fig1_flow.tif', 'Fig3_longitudinal.tif'):
    shutil.copy2(os.path.join(PKG, f), os.path.join(OUT_DIR, f))
shutil.copy2(os.path.join(PROJ, 'figures', 'Fig2_outcome_map.tif'), os.path.join(OUT_DIR, 'Fig2_outcome_map.tif'))   # new Figure 2

# ---------------------------------------------------------------- title: IDJ limit is 120 characters (old title had 121)
OLD_T = 'Maternal education, maternal restorative care and dental treatment in early childhood: a prospective Iranian birth cohort'
NEW_T = "Maternal factors are linked to children's dental care but not dental development: a prospective Iranian birth cohort"   # chosen by the authors
assert len(NEW_T) <= 120, len(NEW_T)
for fn in sorted(os.listdir(OUT_DIR)):
    if not fn.endswith('.docx'): continue
    p_ = os.path.join(OUT_DIR, fn); d_ = docx.Document(p_); hits = 0
    pars = list(d_.paragraphs) + [p for t in d_.tables for r in t.rows for c in r.cells for p in c.paragraphs]
    for s in d_.sections: pars += list(s.header.paragraphs) + list(s.footer.paragraphs)
    for p in pars:
        while replace_in_paragraph(p, OLD_T, NEW_T): hits += 1
    d_.save(p_); print(f'title replaced in {fn}: {hits}')

# ---------------------------------------------------------------- zip
ZIP = os.path.join(PROJ, 'IDJ_final_submission.zip')
if os.path.exists(ZIP): os.remove(ZIP)
with zipfile.ZipFile(ZIP, 'w', zipfile.ZIP_DEFLATED) as z:
    for f in sorted(os.listdir(OUT_DIR)):
        z.write(os.path.join(OUT_DIR, f), f)
print('zip:', ZIP)
for i in zipfile.ZipFile(ZIP).infolist(): print(f'  {i.filename:40s} {i.file_size:>10,}')
