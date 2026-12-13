"""Check the handbook entry, reader guides, and lesson links in both themes."""
from pathlib import Path
import sys,re,json
from urllib.parse import unquote,urljoin,urlsplit,quote
root=Path.cwd()
sys.path.insert(0,str(root/'资料归档/机器人硬件番外/验页工具'))
from playwright.sync_api import sync_playwright
web='--online' in sys.argv
url='https://ftp-li.github.io/PCB-Way/' if web else (root/'index.html').as_uri()
out=root/'资料归档/全书交互/阅读顺序'/('online' if web else 'offline')
out.mkdir(exist_ok=True,parents=True)
problems=[];seen=[];tested={}
def getpage(p,u):
 p.goto(u,wait_until='domcontentloaded',timeout=75000)
def size(p,w):
 p.set_viewport_size(dict(width=w,height=860))
 p.evaluate("""async dark=>{
 document.documentElement.dataset.theme=dark?'dark':'light';
 await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
 }""",w==390)
 return p.evaluate("""()=>[document.documentElement.scrollWidth,window.innerWidth]""")
def check(p,u,i):
 getpage(p,u)
 name=unquote(urlsplit(p.url).path.split('/')[-1])
 a=p.locator('.lesson-guide')
 a.wait_for(state='visible')
 a.locator('summary').click()
 addr=a.locator('.lesson-exit > a').get_attribute('href')
 assert (root/'学习手册'/unquote(urlsplit(p.url).path).split('/学习手册/')[-1]).parent.joinpath(addr).exists(),addr
 n=a.locator('.lesson-jumps a').count()
 assert n==(2 if 'OpenIPC' in name else 3),(n,name)
 for w in (1280,390):
  page,view=size(p,w)
  if page>view+2:problems.append([name,w,page])
  if i in (0,1,10,28,43):
   p.evaluate('window.scrollTo({top:0,behavior:"instant"})')
   p.screenshot(path=out/(str(i)+'-'+str(w)+'.png'))
 for jump in a.locator('.lesson-jumps a').all():
  href=unquote(jump.get_attribute('href')[1:])
  jump.evaluate('e=>e.click()')
  assert p.evaluate("id=>document.getElementById(id)?.getClientRects().length>0",href),(name,href)
 links=a.locator('.lesson-cases a')
 assert links.count()==p.locator('.evidence-test').count()
 for q in links.all():
  q.evaluate("e=>e.click()")
  assert p.locator(q.get_attribute('href')).evaluate("el=>el.open && el.offsetWidth>0")
 booktests=p.evaluate("""()=>{
 const list=Array.from(document.querySelectorAll('details.evidence-test'));
 return list.map(t=>{
 for(let a=t.parentElement;a;a=a.parentElement)if(a.matches('details'))a.open=true;
 if(!t.open)t.querySelector('summary').click();
 const opt=[...t.querySelectorAll(':scope > details')];
 for(const c of opt)if(!c.open)c.querySelector('summary').click();
 return [t.firstElementChild.innerText,opt.length,t.open&&t.offsetWidth>0&&opt.every(c=>c.open&&c.lastElementChild.offsetHeight>0)]
 })
 }""")
 assert booktests and all(x[1:]==[2,True] for x in booktests),(name,booktests)
 entries=p.locator('.evidence-test .ev-notes')
 assert entries.count()==len(booktests)
 entry=entries.first
 entry.locator('.ev-start').press('Enter')
 fields=entry.locator('textarea')
 assert fields.count()==4 and entry.locator('.ev-save').is_disabled()
 fields.first.fill('读图验证α<测试>3.3V')
 if i in (0,10,21,35,45):
  with p.expect_download() as event:entry.locator('.ev-save').press('Enter')
  contents=event.value.path().read_text('utf-8-sig')
  assert booktests[0][0] in contents and '读图验证α<测试>3.3V' in contents
 for w in (1280,390):
  a1,b1=size(p,w)
  assert a1<=b1+2,(name,w,a1)
  if i in (0,10,21,35,45):p.locator('details.evidence-test').first.screenshot(path=out/('case-'+str(i)+'-'+str(w)+'.png'),timeout=9000)
 tested[name]=[x[0] for x in booktests]
 seen.append(name)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe',args=['--disable-quic'])
 p=b.new_page(offline=not web)
 p.set_default_timeout(45000 if web else 4000)
 p.on('pageerror',lambda e:problems.append(str(e)[:170]))
 if web:
  p.on('requestfailed',lambda r:print('retry resource',r.url.split('/')[-1][:52],r.failure,flush=True) if r.resource_type in ['document','script'] else None)
 getpage(p,url)
 for w in (1280,390):
  assert size(p,w)==[w,w]
  p.screenshot(path=out/('home-'+str(w)+'.png'))
 for j in range(5):
  for attempt in range(3 if web else 1):
   try:
    getpage(p,url)
    entry=p.locator('a.start') if not j else p.locator('.home-route li').nth(j-1).locator('a').first
    with p.expect_navigation(wait_until='domcontentloaded',timeout=55000):entry.click()
    assert p.locator('h1').count()>=1
    print('home',j,flush=True);break
   except Exception as e:
    if attempt==(2 if web else 0):raise
    print('retry home',j,str(e)[:100],flush=True)
 getpage(p,url)
 p.locator('a[href$="全书模块与学习目标.html#experiments"]').first.click()
 p.locator('.sim-category').first.wait_for(state='attached')
 urls=p.locator('.sim-category a').evaluate_all("es=>Array.from(new Set(es.map(a=>a.href.split('#')[0])))")
 print('unique targets',len(urls),flush=True)
 assert len(urls)==48
 for i,u in enumerate(urls):
  for attempt in range(3 if web else 1):
   try:
    check(p,u,i)
    if i%8==0:print(i,seen[-1],flush=True)
    break
   except Exception as e:
    print(i,unquote(u).split('/')[-1],str(e)[:140],flush=True)
    if attempt==(2 if web else 0):problems.append([i,str(e)[:140]])
 b.close()
titles=[t for v in tested.values() for t in v]
(out/'judgment.json').write_text(json.dumps(tested,ensure_ascii=False,indent=1),encoding='utf8')
print('Independent cases',len(titles),len(set(titles)),flush=True)
assert len(set(titles))==len(titles)==55
(out/'routes.json').write_text(json.dumps([seen,problems],ensure_ascii=False),encoding='utf8')
print('Checked',len(seen),'problems',len(problems),problems[:4])
assert len(set(seen))==48 and not problems
