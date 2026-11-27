import io, pandas as pd, re
def read(path):
    raw=open(path,'rb').read()
    for enc in ('utf-16','utf-8'):
        try: t=raw.decode(enc); break
        except Exception: pass
    ds=pd.read_html(io.StringIO(t),header=0)
    d=max(ds,key=len).astype(str); d.columns=[str(c) for c in d.columns]; return d
IDPAT=re.compile(r'(NationalCode|FirstName|LastName|FatherName|Mobile|Phone|Tel$|Address|Postal|Husband|Street|Village|Alley|Plaque|Email|BirthCertificate|^Name$|MotherName|ChildName)',re.I)
