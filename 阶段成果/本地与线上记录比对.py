"""Compare corresponding local and published runs. Use after the browser checks."""
from pathlib import Path
import json
root=Path('资料归档')
doc=root/'全书交互'
routes=doc/'阅读顺序'
sp=root/'SPICE实验'
live=sp/'实时仿真'
sw=live/'软件实操'
desktop=sw/'实机'
def read(p):return json.loads(p.read_text('utf8'))
def pair(a,b,n):
 x,y=read(a),read(b)
 if isinstance(x,dict) and 'errors' in x:
  assert not x['errors'] and not y['errors'],(a,b)
  x,y=x['records'],y['records']
 assert len(x)==len(y)==n,(a,b,len(x),len(y))
 assert x==y,(a,b)
 print(a.name,len(x))
 return x
if not __debug__:raise RuntimeError("Run without -O")
for file,num in [('routes.json',48),('indexes.json',14)]:
 x,y=read(routes/'offline'/file),read(routes/'online'/file)
 assert x==y and not x[1] and len(set(x[0]))==num
 print(file,num)
q=pair(routes/'offline/judgment.json',routes/'online/judgment.json',48)
assert sum(len(v) for v in q.values())==55
ex=pair(doc/'本地实验.json',doc/'线上实验.json',66)
assert sum(e['fields']for e in ex)==166
wave=pair(sp/'offline/report.json',sp/'pages/report.json',8)
assert sum(row['count']for row in wave)==123
c=pair(live/'offline/report.json',live/'pages/report.json',11)
assert sum(row['controls']for row in c)==36
pair(sw/'offline/results.json',sw/'pages/results.json',11)
for suffix,name,n in [('stability','bode-results.json',10),('injection','checks.json',3)]:
 pair(desktop/suffix/'local'/name,desktop/suffix/'pages'/name,n)
print('PASS')
