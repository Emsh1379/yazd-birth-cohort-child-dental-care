"""Fetch full bibliographic metadata (all authors, full journal title, volume, issue, pages/article number, year) from Crossref
for the 28 references, to build APA 7 references without retyping. Output: ssm/refs_crossref.json. Usage: python s01_crossref.py <project folder>"""
import sys, os, json, time, urllib.request, urllib.parse
sys.stdout.reconfigure(encoding='utf-8')
PROJ = sys.argv[1]
DOI = {1: '10.1111/ipd.12783', 2: '10.1186/s12903-024-04605-y', 3: '10.1038/s41432-024-01078-4', 4: '10.1186/s12903-026-08889-0',
       5: '10.1016/S0140-6736(19)31146-8', 7: '10.1016/s0140-6736(71)92410-x', 8: '10.1016/j.jdent.2018.04.010', 9: '10.1590/s0034-89102012005000004',
       10: '10.1111/j.1365-263X.2012.01227.x', 11: '10.1111/cdoe.12406', 12: '10.1177/0022034510393349', 13: '10.1177/0022034516634663',
       14: '10.1159/000368560', 15: '10.1186/s12903-025-07337-9', 17: '10.1016/S0140-6736(07)61602-X', 18: '10.1038/s41598-025-97619-7',
       19: '10.1186/s13104-019-4101-y', 20: '10.1093/aje/kwh090', 21: '10.1093/aje/155.2.176', 23: '10.1111/j.2517-6161.1995.tb02031.x',
       24: '10.1097/EDE.0b013e3181d61eeb', 26: '10.7326/M16-2607', 27: '10.1093/ije/dyu149', 28: '10.1186/s13690-020-00457-4'}
SEARCH = {16: 'The prospective epidemiological research studies in IrAN (PERSIAN) birth cohort protocol: rationale, design and methodology',
          25: 'Longitudinal data analysis for discrete and continuous outcomes Zeger Liang Biometrics 1986'}
H = {'User-Agent': 'manuscript-reference-check/1.0'}
def get(url):
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=40) as r: return json.load(r)
        except Exception as e:
            err = e; time.sleep(3)
    raise err
out = {}
for n, doi in DOI.items():
    m = get('https://api.crossref.org/works/' + urllib.parse.quote(doi))['message']; out[n] = m
    print(n, len(m.get('author', [])), 'authors |', (m.get('container-title') or [''])[0], '|', m.get('volume'), m.get('issue'), m.get('page') or m.get('article-number'))
for n, q in SEARCH.items():
    items = get('https://api.crossref.org/works?rows=3&query.bibliographic=' + urllib.parse.quote(q))['message']['items']
    m = items[0]; out[n] = m
    print(n, 'SEARCH ->', m.get('DOI'), '|', (m.get('title') or [''])[0][:80], '|', (m.get('container-title') or [''])[0], m.get('volume'), m.get('page'))
json.dump({str(k): v for k, v in out.items()}, open(os.path.join(PROJ, 'ssm', 'refs_crossref.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('saved', len(out))
