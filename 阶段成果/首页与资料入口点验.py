"""在全书入口与原件复核.py后执行。覆盖导读脚本之外的14个页面。"""
from pathlib import Path
import sys,json,hashlib,re
from urllib.parse import unquote,urlsplit
root=Path.cwd()
sys.path.insert(0,str(root/'资料归档/机器人硬件番外/验页工具'))
from playwright.sync_api import sync_playwright
web='--online' in sys.argv
url='https://ftp-li.github.io/PCB-Way/' if web else (root/'index.html').as_uri()
out=root/'资料归档/全书交互/阅读顺序'
graph=json.loads((out/'paths.json').read_text('utf8'))
def read(p):return (root/p).read_text('utf-8-sig')
jobs={p:seq for p,seq in graph.items() if 'class="evidence-test"' not in read(p) or '从STM32H7到RK3566' in p}
assert len(jobs)==14
errors=[];seen=[]
def verify(page,dest,seq):
 page.set_viewport_size(dict(width=1280,height=880))
 page.goto(url,wait_until='domcontentloaded',timeout=75000)
 for href in seq:
  target=page.locator('a[href="'+href+'"]').first
  target.evaluate("""el=>{for(let a=el.parentElement;a;a=a.parentElement)if(a.matches('details'))a.open=true}""")
  with page.expect_navigation(wait_until='domcontentloaded',timeout=70000):
   target.evaluate('el=>el.click()')
 actual=unquote(urlsplit(page.url).path)
 assert not seq or actual.endswith(dest),actual
 assert page.locator('h1').count()>0,dest
 if '器件与资料入口核对' in dest:
  a=page.locator('#sheet-query')
  if not web:page.wait_for_function("document.querySelector('.sheet-local')?.hidden===false")
  links=page.locator('.sheet-local')
  assert links.count()==185 and links.evaluate_all('els=>els.every(el=>el.hidden===Boolean(location.protocol!=="file:"))')
  for query,total in [('RS3236',2),('TXB0302DQMR',2),('南工骁鹰 U6',1)]:
   a.fill(query)
   assert page.locator('.sheet-list li:visible .sheet-local').count()>=total,query
  a.fill('')
  with page.expect_download() as dl:page.locator('#catalog-file-check a').click()
  expected=(root/'学习手册/阅读资源/器件资料文件核对.csv').read_bytes().replace(b'\r\n',b'\n')
  assert dl.value.path().read_bytes().replace(b'\r\n',b'\n')==expected
 if '从STM32H7到RK3566' in dest:
  assert page.locator('.evidence-test .ev-start').count()==11
  page.evaluate("document.querySelectorAll('.evidence-test').forEach(e=>e.open=true)")
 for w in [1280,390]:
  page.set_viewport_size(dict(width=w,height=850))
  size=page.evaluate("""async w=>{
   document.documentElement.dataset.theme=w===390?'dark':'light';
   await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
   return document.documentElement.scrollWidth;
  }""",w)
  assert size<=w+2,(w,size)
 seen.append(dest)
 print('ok',dest,flush=True)
with sync_playwright()as pw:
 b=pw.chromium.launch(executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe',args=['--disable-quic'])
 p=b.new_page(offline=not web)
 p.set_default_timeout(12000 if web else 4000)
 p.on('pageerror',lambda e:errors.append(str(e)[:155]))
 for dest,seq in jobs.items():
  for j in range(3 if web else 1):
   try:verify(p,dest,seq);break
   except Exception as exc:
    print('retry',dest,str(exc)[:180],flush=True)
    if j==(2 if web else 0):errors.append([dest,str(exc)[:135]])
 b.close()
(out/('online' if web else 'offline')/'indexes.json').write_text(json.dumps([seen,errors],ensure_ascii=False),encoding='utf8')
print('indexes',len(seen),errors[:6])
assert len(seen)==14 and not errors
