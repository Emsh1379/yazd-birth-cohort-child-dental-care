# yazd-birth-cohort-child-dental-care

Analysis code for:

> **Maternal factors are linked to children's dental care but not dental development: a prospective Iranian birth cohort.**
> Yazd site of the PERSIAN Birth Cohort (Prospective Epidemiological Research Studies in IrAN), Iran. Manuscript under review.

Mothers were enrolled in early pregnancy (2016–2020) and their children followed at 1–5 years (5-year assessments 2023–2026).
The scripts relate maternal factors measured in pregnancy to children's dental treatment, dental visits, tooth-brushing and
dental development, using modified Poisson regression, multiple imputation (20 data sets, Rubin's rules), false-discovery-rate
control, generalized estimating equations, negative-control outcomes, bias analysis and sequential models based on Andersen's
behavioral model of health services use.

## Data

The data are owned by the PERSIAN Birth Cohort and are **not included** in this repository because of participant privacy.
They are available from the cohort on reasonable request and with the approval of its data access committee.
Identifier columns are dropped when the cohort exports are read.

## Requirements

Python 3.11 with pandas, numpy, scipy, statsmodels, matplotlib and jdatetime.

## Order of the scripts

| Step | Script | Purpose |
|---|---|---|
| 1 | `ffq_parse.py`, `readx.py` | Read the cohort exports (identifiers dropped) |
| 2 | `01_build.py` | Analytic data set |
| 3 | `02_analysis.py` | Exposure-wide analysis with multiple imputation |
| 4 | `03_access.py` | Maternal care pattern and dental visits |
| 5 | `04_attrition.py` | Inverse-probability weighting for follow-up |
| 6 | `05_extra.py` | Child sugar intake, vitamin D across pregnancy |
| 7 | `06_long.py` | Longitudinal models (generalized estimating equations) |
| 8 | `07_strengthen.py` | Negative-control outcomes, care-pathway decomposition, E-values |
| 9 | `08_specificity.py` | Negative-control exposures, quantitative bias analysis |
| 10 | `09_table1.py`, `10_tables.py`, `11_figures.py` | Tables and figures |
| 11 | `build/01_build.py <exports> <project>` | Child and maternal data set rebuilt from the cohort exports |
| 12 | `eruption/v01_build.py`, `eruption/e01_build.py <exports> <project>` | Remaining maternal variables, tooth counts and eruption (`ffqrows.py` is a helper) |
| 13 | `eruption/e02_analysis.py <project>` | Accuracy of maternal reporting |
| 14 | `outcomewide/o01_build_impute.py`, `o02_models.py`, `o03_figure.py <project>` | 25 maternal factors × nine child oral-health outcomes |
| 15 | `pmr/p01_andersen.py <project>` | Andersen behavioral model: sequential models for reaching a dentist and treatment once seen |

`<exports>` is the folder of cohort exports and `<project>` the working folder.

## Full working pipeline

`pipeline/` holds every script used to build the data sets, verify the results, run all analyses and assemble the
manuscript packages. `CONTINUE.md` explains the folder layout and run order.

## Other studies from the same cohort

`other_studies/` holds the code of related analyses of the Yazd site of the PERSIAN Birth Cohort, one folder per study:

| Folder | Study |
|---|---|
| `maternal_oral_health_ml_screening_JEBDP/` | Oral health behaviors, plain-water intake, unmet dental need and machine-learning screening in pregnancy. Rebuilt from the code listing (PDF) with `pipeline/tools/pdf2py.py`; every file passes a Python syntax check, but line breaks inside comments may differ from the originals. |
| `maternal_water_oral_health/` | Plain-water intake in pregnancy and maternal oral health (cross-sectional and longitudinal) |
| `child_dental_treatment_original_IDJ/` | First version of the child dental-treatment analysis and its manuscript builders |
| `maternal_diet_quality/` | Maternal diet quality in pregnancy |
| `early_analyses_figures/` | Early exploratory analyses and figures |

The data are not included for any study.

## Licence

MIT (see `LICENSE`).
