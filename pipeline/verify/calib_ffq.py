import sys, os
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from ffqrows import parse
sys.stdout.reconfigure(encoding='utf-8')
EXP, CACHE = sys.argv[1], sys.argv[2]
d = parse(os.path.join(EXP, 'اطلاعات مادر قبل از بارداری', 'اطلاعات تغذیه', 'Mother_FFORows.xls'),
          ['PID', 'FoodItemID', 'Unit', 'UsedAmount', 'UsedInterval', 'NormalUsedAmount', 'MonthInYear'], CACHE)
for c in d.columns: d[c] = pd.to_numeric(d[c], errors='coerce')
SUG = {84: 25, 63: 22, 89: 12, 75: 4, 76: 4, 80: 4, 77: 8, 78: 8, 79: 11, 85: 10, 86: 9}
def summ(x): return f'median {x.median():.2f} (IQR {x.quantile(.25):.2f}-{x.quantile(.75):.2f}) n={x.notna().sum()}'
for name, per in [('5=never', {1: 1, 2: 7, 3: 30, 4: 365, 5: np.inf}), ('5=year,4=month?', {1: 1, 2: 7, 3: 30, 4: 30, 5: 365})]:
    for mult in ['freq', 'freq*normal', 'normal/period']:
        x = d.copy()
        div = x.UsedInterval.map(per)
        f = (x.UsedAmount / div).fillna(0)
        if mult == 'freq': a = f
        elif mult == 'freq*normal': a = f * x.NormalUsedAmount.fillna(1)
        else: a = (x.NormalUsedAmount / div).fillna(0)
        x['a'] = a.clip(upper=50)
        w = x.pivot_table(index='PID', columns='FoodItemID', values='a', aggfunc='sum')
        tea = w.get(83); ssb = w.get(84) + w.get(63) + w.get(89).fillna(0)
        sug = sum(w.get(k).fillna(0) * g for k, g in SUG.items())
        print(f'{name:16s} {mult:14s} tea {summ(tea)} | ssb {summ(ssb)} | sugar {summ(sug)}')
