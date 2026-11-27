"""Table S18 (quantitative bias analysis) for Additional file 1."""
import json, pandas as pd
Q = json.load(open('out/qba.json'))
f3 = lambda e, l, h: f'{e:.3f} ({l:.3f}–{h:.3f})'
rows = [['Conventional estimate (observed counts, Model 2)', f"{Q['conv']['DMFT']:.3f}", f"{Q['conv']['D']:.3f}", f"{Q['conv']['F']:.3f}"],
        ['Deterministic scenarios: Se/Sp for D; Se/Sp for F', '', '', '']]
for s in Q['det']:
    rows.append([f"   {s['scenario']} ({s['se_d']:.2f}/{s['sp_d']:.3f}; {s['se_f']:.2f}/{s['sp_f']:.3f})", f"{s['DMFT']:.3f}", f"{s['D']:.3f}", f"{s['F']:.3f}"])
rows.append(['Probabilistic bias analysis (400 iterations)', '', '', ''])
p = Q['pba']
rows.append(['   Median (95% simulation interval, systematic error only)', *[f3(p[o]['median'], p[o]['sys_lo'], p[o]['sys_hi']) for o in ['DMFT', 'D', 'F']]])
rows.append(['   Median (95% simulation interval, systematic and random error)', *[f3(p[o]['median'], p[o]['tot_lo'], p[o]['tot_hi']) for o in ['DMFT', 'D', 'F']]])
tq = dict(header=['Analysis', 'DMFT (IRR)', 'Decayed (IRR)', 'Filled (IRR)'], rows=rows)
json.dump(dict(tQBA=tq), open('out/qba_tables.json', 'w'), indent=1, ensure_ascii=False)
for r in tq['rows']: print(r)
