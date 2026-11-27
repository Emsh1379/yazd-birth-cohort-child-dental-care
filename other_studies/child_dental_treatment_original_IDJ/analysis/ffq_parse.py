import re, sys, glob, os, pandas as pd, numpy as np
def parse(path):
    raw = open(path, 'rb').read()
    for enc in ('utf-16', 'utf-8'):
        try: t = raw.decode(enc); break
        except Exception: pass
    del raw
    hdr_m = re.search(r'<tr[^>]*>(.*?)</tr>', t, re.S)
    hdr = [re.sub(r'<[^>]+>', '', c).strip() for c in re.findall(r'<t[hd][^>]*>(.*?)</t[hd]>', hdr_m.group(1), re.S)]
    want = ['PID', 'FoodItemID', 'UsedQty_InDay', 'UsedQty_InWeek', 'UsedQty_InMonth', 'NerverUsed', 'UsedAmount']
    alt = {c: c for c in hdr}
    idx = [hdr.index(w) if w in hdr else None for w in want]
    rows = []
    for m in re.finditer(r'<tr[^>]*>(.*?)</tr>', t[hdr_m.end():], re.S):
        cells = re.findall(r'<td[^>]*>(.*?)</td>', m.group(1), re.S)
        if len(cells) < len(hdr): continue
        rows.append([re.sub(r'<[^>]+>|&nbsp;', '', cells[i]).strip() if i is not None else '' for i in idx])
    return hdr, pd.DataFrame(rows, columns=want)
if __name__ == '__main__':
    f = sys.argv[1]; out = sys.argv[2]
    hdr, d = parse(f)
    print('columns:', [h for h in hdr if not re.search('Name|National|Birth', h)])
    d.to_csv(out, index=False); os.remove(f); print(out, d.shape)
