import pandas as pd, numpy as np, json
d = pd.read_csv('out/jebdp_analytic.csv', dtype={'PID': str}); d = d[d.D.notna()]
d['rural'] = (d.rural3 > 0).astype(float).where(d.rural3.notna())
rows = []
def cont(lab, v, dg=1):
    r = [lab, f'{d[v].mean():.{dg}f} ({d[v].std():.{dg}f})']
    for e in (0, 1, 2): x = d.loc[d.educ3 == e, v]; r.append(f'{x.mean():.{dg}f} ({x.std():.{dg}f})')
    rows.append(r + [int(d[v].isna().sum())])
def binv(lab, v, val=1):
    x = (d[v] == val).astype(float).where(d[v].notna())
    r = [lab, f'{int(x.sum())} ({100 * x.mean():.1f})']
    for e in (0, 1, 2): z = x[d.educ3 == e]; r.append(f'{int(z.sum())} ({100 * z.mean():.1f})')
    rows.append(r + [int(x.isna().sum())])
def head(t): rows.append([t, '', '', '', '', ''])
head('Sociodemographic'); cont('Age, years', 'age'); binv('Employed outside the home', 'employed')
for q in (1, 5): binv(f'SES quintile {q}' + (' (lowest)' if q == 1 else ' (highest)'), 'ses_q5', q)
binv('First pregnancy', 'gravidity', 1)
head('Oral-health behaviors'); binv('Brushing less than once a day', 'brush3', 0); binv('Brushing twice a day or more', 'brush3', 2)
binv('Never flossing', 'floss3', 0); binv('Daily flossing', 'floss3', 2); cont('Sugar-intake occasions/day', 'sugar_occ'); binv('Two or more snacks/day', 'snack3', 2)
cont('Tea, glasses/day', 'tea_gl'); cont('Sugar-sweetened beverages, glasses/day', 'ssb_gl', 2); cont('Plain water, glasses/day', 'water'); binv('Hookah use before pregnancy', 'hookah')
head('Oral health (first trimester examination)'); cont('Decayed teeth (D)', 'D'); cont('Missing teeth (M)', 'M'); cont('Filled teeth (F)', 'F'); cont('DMFT', 'DMFT')
binv('Untreated caries (D ≥ 1)', 'untreated'); binv('High treatment need (D ≥ 4)', 'highneed'); binv('Gum bleeding on brushing', 'bleed')
head('Dental care during pregnancy'); binv('Visited a dentist (any trimester)', 'visit_preg'); binv('Received a filling', 'tx_fill_preg'); binv('Had an extraction', 'tx_ext_preg')
n = [len(d)] + [int((d.educ3 == e).sum()) for e in (0, 1, 2)]
T = pd.DataFrame(rows, columns=['Characteristic', 'All', 'Below diploma', 'Diploma', 'University', 'missing'])
T.to_csv('out/table1.csv', index=False); json.dump(n, open('out/table1_n.json', 'w')); print(n); print(T.to_string())
#print('center D', d.groupby('center').agg(n=('D', 'size'), D=('D', 'mean'), un=('untreated', 'mean'), hn=('highneed', 'mean')).round(2))
