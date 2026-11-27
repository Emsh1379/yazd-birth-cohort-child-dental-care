"""Verify the new Andersen-model references on Crossref and save their metadata (pmr/newrefs.json)."""
import sys, json, urllib.request, urllib.parse
sys.stdout.reconfigure(encoding='utf-8')
H = {'User-Agent': 'reference-check/1.0'}
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=40) as r: return json.load(r)
out = {}
for key, q in [('andersen1995', 'Revisiting the behavioral model and access to medical care: does it matter? Andersen 1995 Journal of Health and Social Behavior'),
               ('aday1974', 'A framework for the study of access to medical care Aday Andersen 1974 Health Services Research')]:
    it = get('https://api.crossref.org/works?rows=3&query.bibliographic=' + urllib.parse.quote(q))['message']['items']
    for m in it:
        print(key, '|', m.get('DOI'), '|', (m.get('title') or [''])[0], '|', (m.get('container-title') or [''])[0], m.get('volume'), m.get('issue'), m.get('page'),
              m.get('issued', {}).get('date-parts'), [(a.get('family'), a.get('given')) for a in m.get('author', [])])
    out[key] = it[0]
json.dump(out, open(sys.argv[1], 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
