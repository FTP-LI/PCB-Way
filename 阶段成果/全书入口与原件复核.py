"""核对全书静态入口、器件原件及各工程取证文件。在本地仓库根目录执行。"""
from pathlib import Path
import hashlib,json,csv,re,html,pymupdf
from collections import Counter,deque
base=Path('学习手册')
stage=Path('阶段成果')
R=base/'阅读资源'
outdir=base/'整机工程'
rd=Path('资料归档/机器人硬件番外/民用无人机与机器人项目调研')
P=sorted(p for p in base.rglob('*.html') if not {'原图','阅读资源','整机工程'}.intersection(p.parts))
def read(p):return p.read_text('utf-8-sig')
if not __debug__:raise RuntimeError('Run without -O')

from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
class Check(HTMLParser):
 def __init__(self):
  super().__init__();self.ids=set();self.hrefs=[]
 def handle_starttag(self,t,attrs):
  a=dict(attrs)
  if a.get('id'):self.ids.add(a['id'])
  for k in ['src','href','data-local-original','data-sheet-preview']:
   if a.get(k):self.hrefs.append(html.unescape(a[k]))
pages={}
for p in P+list(outdir.glob('*.html'))+[(base/'阅读资源/SPICE/仿真软件实操.html')]+[Path('index.html')]:
 x=Check();x.feed(read(p));pages[p.resolve()]=x
errs=[];targets=set();n=0;anchors=set()
for p,x in pages.items():
 for h in x.hrefs:
  u=urlsplit(h)
  if u.scheme or u.netloc:continue
  to=(p.parent/unquote(u.path)).resolve() if u.path else p
  if not to.is_file():errs.append((p.name,h[:80]))
  targets.add(to);n+=1
  if u.fragment and to in pages:
   anchors.add((to,unquote(u.fragment)))
   if unquote(u.fragment) not in pages[to].ids:errs.append((p.name,h[:80]))
print(len(pages),n,len(targets),len(anchors),len(errs),errs[:5])
m=json.loads(read(Path('阶段成果/整机工程原件核验.json')))['原件']
for s,v in m.items():
 b=(rd/s).read_bytes()
 assert len(b)==v['字节'] and hashlib.sha256(b).hexdigest()==v['SHA256']
 if v.get('Git对象'):assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==v['Git对象']
print(len(m),sum('Git对象' in v for v in m.values()),len([t for t in m if t.lower().endswith('.pdf')]))
print('repo total',len(set(t['来源'].split('/blob')[0] for t in m.values() if 'Git对象' in t)))

assert not errs and len(pages)==62
queue=deque([Path('index.html').resolve()])
paths={queue[0]:[]}
while queue:
 p=queue.popleft()
 for h in pages[p].hrefs:
  u=urlsplit(h)
  if u.scheme or u.netloc:continue
  dest=(p.parent/unquote(u.path)).resolve()
  if dest in pages and dest not in paths:
   paths[dest]=paths[p]+[h]
   queue.append(dest)
print('reachable',len(paths),[x.name for x in pages if x not in paths])
assert set(paths)==set(pages)
root=Path.cwd()
log=Path('资料归档/全书交互/阅读顺序')
log.mkdir(parents=True,exist_ok=True)
(log/'paths.json').write_text(json.dumps({k.relative_to(root).as_posix():v for k,v in paths.items()},ensure_ascii=False,indent=1),encoding='utf8')
def sec(p):return re.findall('<details class="evidence-test">.*?</details></details>',read(p),re.S)
combined=next(p for p in P if p.name.startswith('从STM32H7到'))
assert sec(combined)==sum([sec(x) for x in P[:11]],[]) and len(sec(combined))==11
cases=[sec(p) for p in pages if p!=combined.resolve() and sec(p)]
assert len(cases)==48 and len(set(sum(cases,[])))==55
links=re.findall('class="sheet-local"[^>]*?href="([^"]+)"',read(base/'器件与资料入口核对.html'))
rows=list(csv.reader(read(R/'器件资料文件核对.csv').splitlines()))[1:]
seen=[]
for link in links:
 p=base/unquote(urlsplit(link).path)
 with pymupdf.open(p) as pdf:
  seen.append((hashlib.sha256(p.read_bytes()).hexdigest(),pdf.page_count))
  if '#page=' in link:assert 0<int(link.split('#page=')[1])<=pdf.page_count
assert Counter(seen)==Counter((r[3],int(r[2])) for r in rows)
print('PDFs',len(rows),len(set(seen)))
for name in ['Adafruit模拟给定与采集原件','ODrive板载温度与限流原件','立创EDA三项工程原件','全书工程补读原件']:
 x=json.loads(read(stage/(name+'.json')))
 if isinstance(x,dict):x=x['文件']
 for r in x:
  p=Path('资料归档/立创工程补读')/r['归档文件'] if '归档文件' in r else Path(r.get('local_path') or r.get('文件') or r['路径'])
  assert hashlib.sha256(p.read_bytes()).hexdigest()==(r.get('sha256') or r['SHA256']),p
 print(name,len(x))
archive=Path('资料归档')
robots=archive/'机器人硬件番外'
od=robots/'ODrive'
n630=robots/'三板固件'
nx=archive/'南工骁鹰'
def compare(a,b):
 x=a.read_bytes()
 assert x and x==b.read_bytes(),(a,b)
 print(a.name,len(x),hashlib.sha256(x).hexdigest())
for voltage in (24,48):compare(od/f'fast{voltage}.elf',od/f'rebuilt{voltage}.elf')
for motor in (2006,3508):compare(n630/f'N630_M{motor}_V2.0_20261103.bin',n630/f'win{motor}.bin')
compare(robots/'南京邮电大学Potential/RM2025/N630固件_6.05.bin',n630/'forum605-windows.bin')
compare(next((nx/'作者原包选读').rglob('NX-SODIMM_L0.hex')),nx/'管理固件构建核验/rebuilt.hex')
print('PASS')
