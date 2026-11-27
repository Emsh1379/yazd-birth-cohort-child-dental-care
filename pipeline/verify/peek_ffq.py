import sys, os, re
import pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from ffqrows import parse
sys.stdout.reconfigure(encoding='utf-8')
EXP, CACHE = sys.argv[1], sys.argv[2]
p = os.path.join(EXP, 'اطلاعات مادر قبل از بارداری', 'اطلاعات تغذیه', 'Mother_FFORows.xls')
raw = open(p, 'rb').read(200000)
try: t = raw.decode('utf-16')
except Exception: t = raw.decode('utf-8', 'ignore')
for hm in list(re.finditer(r'<tr[^>]*>(.*?)</tr>', t, re.S | re.I))[:3]:
    print('row:', [re.sub(r'<[^>]+>', '', c).strip() for c in re.findall(r'<t[hd][^>]*>(.*?)</t[hd]>', hm.group(1), re.S | re.I)][:20])
d = parse(p, ['PID', 'FoodItemID', 'Unit', 'UsedAmount', 'UsedInterval', 'NormalUsedAmount', 'MonthInYear'], CACHE)
for c in d.columns: d[c] = pd.to_numeric(d[c], errors='coerce')
print(d.shape, d.PID.nunique(), 'mothers', d.FoodItemID.nunique(), 'items')
print('UsedInterval', d.UsedInterval.value_counts(dropna=False).sort_index().to_dict())
print('MonthInYear', d.MonthInYear.value_counts(dropna=False).sort_index().head(15).to_dict())
for it in (83, 84, 63, 76, 75, 85):
    x = d[d.FoodItemID == it]
    print(f'item {it}: n={len(x)}  amount>0 {int((x.UsedAmount > 0).sum())}', 'interval', x.UsedInterval.value_counts().to_dict(),
          'amount q', x.UsedAmount.quantile([.25, .5, .75, .95]).round(2).to_dict(), 'normal', x.NormalUsedAmount.quantile([.5, .9]).round(2).to_dict())
