"""Stream-parse an FFQ 'rows' export (HTML table saved as .xls) into a small DataFrame with selected columns.
Identifier columns are never kept. Results are cached as pickles."""
import re, os, io
import pandas as pd

def parse(path, want, cache_dir):
    key = os.path.join(cache_dir, re.sub(r'[^A-Za-z0-9_]+', '_', os.path.basename(path)) + '__' + '_'.join(want) + '.pkl')
    if os.path.exists(key):
        return pd.read_pickle(key)
    raw = open(path, 'rb').read()
    try: t = raw.decode('utf-16')
    except Exception: t = raw.decode('utf-8', 'ignore')
    del raw
    for hm in re.finditer(r'<tr[^>]*>(.*?)</tr>', t, re.S | re.I):     # header = first row that contains PID
        hdr = [re.sub(r'<[^>]+>', '', c).strip() for c in re.findall(r'<t[hd][^>]*>(.*?)</t[hd]>', hm.group(1), re.S | re.I)]
        if 'PID' in hdr: break
    idx = [hdr.index(w) for w in want]
    rows = []
    cell = re.compile(r'<td[^>]*>(.*?)</td>', re.S | re.I)
    for m in re.finditer(r'<tr[^>]*>(.*?)</tr>', t[hm.end():], re.S | re.I):
        cells = cell.findall(m.group(1))
        if len(cells) < len(hdr): continue
        rows.append([re.sub(r'<[^>]+>|&nbsp;', '', cells[i]).strip() for i in idx])
    del t
    d = pd.DataFrame(rows, columns=want)
    d.to_pickle(key)
    return d
