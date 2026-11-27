"""Tables S16-S17 for Additional file 1 from the outputs of 10_enhance.py."""
import json, pandas as pd
E = json.load(open('out/enhance.json')); R = pd.read_csv('out/enhance_results.csv')
f = lambda r: f'{r.est:.3f} ({r.lo:.3f}–{r.hi:.3f})'
rows = []
for mod in ['Model 3 (women with valid FFQ)', 'Model 3 + sugar-intake frequency', 'Model 4: Model 3 + sugar frequency, hPDI and total energy', 'Model 4 with uPDI instead of hPDI']:
    rows.append([mod, *[f(R[(R.section == 'diet') & (R.outcome == oc) & (R.model == mod)].iloc[0]) for oc in ['DMFT', 'D', 'M', 'F', 'bleed']]])
rows.append(['Sugar-intake occasions/day (Model 4)', *[f(R[(R.section == 'diet_terms') & (R.outcome == oc)].iloc[0]) for oc in ['DMFT', 'D', 'M', 'F', 'bleed']]])
n = R[(R.section == 'diet') & (R.outcome == 'DMFT')].n.iloc[0]
out = dict(tExcl=E['tExcl'], reasons=E['reasons'],
           tDiet=dict(header=['Model', 'DMFT', 'Decayed', 'Missing', 'Filled', 'Gum bleeding'], rows=rows), n_diet=int(n))
json.dump(out, open('out/enhance_tables.json', 'w'), indent=1, ensure_ascii=False); print('ok', n)
