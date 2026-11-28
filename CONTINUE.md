# How to continue this work

This file lets the analysis and the manuscript packages be rebuilt from scratch on a new computer or in a new working session.

## Two sets of code

| Folder | What it is |
|---|---|
| repository root (`01_build.py` … `11_figures.py`, `build/`, `eruption/`, `outcomewide/`, `pmr/p01_andersen.py`) | The analysis code published with the paper (Supplementary file 3). |
| `pipeline/` | The full working pipeline: data builds, verification, all analyses, and the scripts that assemble each journal package. Copy its sub-folders into the project folder and run from there. |

## Project folder layout (local, not in this repository)

```
<project>/            e.g. E:\کوهورت\child_treatment_count_analysis
  code/ verify/ eruption/ outcomewide/ ssm/ pmr/   <- from pipeline/
  data/      participant-level files (de-identified; NEVER upload)
  results/   model outputs (csv/json; keep local)
  figures/   figure files
<exports>/            cohort exports (.xls), e.g. E:\کوهورت\تمام اکسل متغیر ها
```

The cohort data are owned by the PERSIAN Birth Cohort and are not in this repository.

## Run order

Python 3.11+ with pandas, numpy, scipy, statsmodels, matplotlib, jdatetime, lxml, python-docx, pymupdf, pillow.
Run Python with `python -P` (so user site-packages such as statsmodels are found).

1. **Data**: `code/01_build.py` → `verify/v01_build.py <exports> <project>` → `eruption/e01_build.py <exports> <project>`
2. **Verification of the main models** (imputation cached in `data/verify_imputed_sets.pkl`): `verify/v02_deterministic.py`, `verify/v03_models.py`, `verify/v04_report.py`
3. **Treatment-count proxy**: `code/02_analysis.py`, `code/03_figures.py`, `code/04_report.py`
4. **Eruption and tooth counts**: `eruption/e02_analysis.py`, `eruption/e03_report.py`
5. **Outcome-wide analysis** (25 maternal factors × 9 outcomes): `outcomewide/o01_build_impute.py` → `o02_models.py` → `o03_figure.py` → `o04_texts.py`
6. **Andersen behavioral model** (Table 3 of the current paper): `pmr/p01_andersen.py <project>` → `results/andersen_models.csv`

## Journal packages (each builds on the previous one)

| Step | Script | Output |
|---|---|---|
| International Dental Journal version | `code/05`–`09_*.py`, `code/07_final_package.py` | `IDJ_final_submission/` |
| SSM – Population Health version (APA references, graphical abstract) | `ssm/s01_crossref.py`, `ssm/s02_build_ssm.py`, `ssm/s03_graphical_abstract.py` | `SSM_PH_submission/` |
| Preventive Medicine Reports version (current) | `pmr/p00_newrefs.py`, `pmr/p02_text.py` (all manuscript text), `pmr/p03_build_pmr.py` | `PMR_submission/` |
| PMR upload set (numbered, title page merged, declarations) | `pmr/p04_upload_set.py`, then `pipeline/tools/word_steps.ps1` | `PMR_upload/` |
| Code as PDF (the system did not accept .zip) | `pmr/p05_code_pdf.py <code zip> <docx>`, then `word_steps.ps1` | `PMR_upload/10_Supplementary_file_3_code.pdf` |

To change the manuscript text, edit `pmr/p02_text.py` and rerun `p03` → `p04` → `word_steps.ps1`.

## Other studies (`other_studies/`)

Code for related cohort papers, one folder per study (see README). The JEBDP scripts were rebuilt from the submitted code PDF:
`python -I pipeline/tools/pdf2py.py <Supplementary_analysis_code.pdf> <out folder>` (wrapped lines rejoined with tokenizer rules;
all 11 files parse; not yet test-run on data). Their inputs are `./obj1nc/` and `./objdiet/` working folders of that study.

## Status (28 November 2026)

- Submitted to Preventive Medicine Reports as a Research paper (section: Social Determinants of Health).
  The journal returned it once to have the structured abstract typed in the online form; the abstract text is `ABSTRACT` in `pmr/p02_text.py`.
- Key numbers: dental treatment by age 5, 25.5% (222/870); university vs below-diploma education, risk ratio 2.17 (95% CI 1.31–3.59);
  visit 2.17 (1.38–3.40) vs treatment once seen 1.02 (0.80–1.29); 9 of 225 outcome-wide tests pass false-discovery-rate control, all for care or hygiene.
- Child dmft was never recorded (no dental examination in the child follow-up); the outcome is mother-reported treatment.
- At revision: add this repository's link to the data availability statement.
