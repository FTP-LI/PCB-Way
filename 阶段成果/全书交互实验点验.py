from pathlib import Path
import sys,json,re
from urllib.parse import unquote,urlsplit,quote
root=Path.cwd()
sys.path.insert(0,str(root/'资料归档/机器人硬件番外/验页工具'))
from playwright.sync_api import sync_playwright
web='--online' in sys.argv
url='https://ftp-li.github.io/PCB-Way/' if web else root.as_uri()+'/index.html'
output=root/'资料归档/全书交互'
output.mkdir(exist_ok=True,parents=True)
log=[];errors=[]
check=r"""el=>{
 const text=()=>el.querySelector('.sim-output,.interpret').innerText;
 const out=el.querySelector('.sim-output,.interpret');
 if(!out||!el.querySelector('svg'))throw Error(el.id+' missing output');
 const first=text(), tests=[];
 const inputs=[...el.querySelectorAll('input[type=range]')];
 const select=el.querySelector('select');
 const buttons=[...el.querySelectorAll('button')];
 function valid(){
   if(!el.querySelector('svg')||/undefined|NaN|Infinity/.test(text()+el.querySelector('svg').outerHTML))throw Error(el.id+' invalid');
 }
 function reset(){buttons.at(-1).click();valid();if(first!==text())throw Error(el.id+' failed reset')}
 for(const [i,w] of inputs.entries()){
   if(select){select.selectedIndex=i;select.dispatchEvent(new Event('change'))}
   for (const x of [w.min,w.max]) {
     w.value=x;w.dispatchEvent(new Event('input'));valid();tests.push(text());
   }
   reset()
 }
 if(!tests.some(v=>v!==first))throw Error('no change '+el.id);
 buttons[0].click();valid();const next=text();
 if(next===first)throw Error('preset '+el.id);
 if(select){buttons[1].click();if(!text().includes('变化0'))throw Error('pin '+el.id)}
 reset();
 return {name:el.id,fields:inputs.length,first,next};
}"""
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe',args=['--disable-quic'])
 ctx=browser.new_context(offline=not web,viewport={'width':1280,'height':900})
 page=ctx.new_page();page.on("pageerror",lambda e:errors.append(str(e)))
 page.set_default_timeout(12000)
 def enter():
  page.goto(url,wait_until='domcontentloaded',timeout=45000)
  a=page.locator('a[href$="全书模块与学习目标.html#experiments"]').first
  a.click(timeout=20000)
  page.wait_for_function("typeof document.querySelector('.sim-filter input')?.oninput==='function'",timeout=40000)
 def go(a):
  a.evaluate("a=>{for(let p=a;p;p=p.parentElement)if(p.tagName==='DETAILS')p.open=true}")
  with page.expect_navigation(wait_until='domcontentloaded',timeout=45000):a.click(timeout=20000)
 if web:
  page.on('requestfailed',lambda req:print('失败',unquote(req.url)[:100],req.failure,flush=True) if req.resource_type in ('script','document') else None)
 enter()
 rows=page.locator('.sim-category a').evaluate_all("as=>as.map(a=>a.getAttribute('href'))")
 assert len(rows)==len(set(rows))==66,len(rows)
 search=page.locator('.sim-filter input')
 for term in ('DMA','ODrive','SPEED','XYZnotfound',''):
  search.fill(term)
  visible=page.locator('.sim-category a:not([hidden])').count()
  assert (visible==0)==(term=='XYZnotfound'),(term,visible)
  assert visible==page.locator('.sim-category summary').evaluate_all("els=>els.reduce((n,e)=>n+Number(e.textContent.split('（').pop().split('）')[0]),0)")
 for i,h in enumerate(rows):
  for attempt in range(3 if web else 1):
   try:
    enter()
    go(page.locator('.sim-category a').nth(i))
    assert unquote(page.url).endswith(h),page.url
    a=page.locator('#'+h.split('#')[1])
    a.wait_for(state='visible')
    res=a.evaluate(check)
    res['url']=h
    if not web:
     for link in a.locator('.sim-backlinks a').all():
      link.evaluate("""a=>{a.closest('details').open=true;a.click()}""")
      back=page.locator('a.sim-resume')
      assert back.is_visible(),link.inner_text()
      back.evaluate('a=>a.click()')
      assert not back.count()
    if '#exp-cm3' in h:assert '0.46A' in res['first']
    expected={'exp-temp':'4A','exp-frame':'25920B','exp-aliasing':'16MiB','exp-via':'-20µm','exp-dqm':'15450码','exp-burger':'0m/s','exp-n630':'4.18码','exp-energy':'5mWh','exp-dvfs':'112.9%','exp-wrap':'-180°','exp-little':'-32768码','exp-sample':'-1µs'}
    if res['name'] in expected:assert expected[res['name']] in res['next'],res
    if i in range(43,53):
     assert ['324.1mA','-630µs','50计数/秒','8063mV','-0.5A','1632.0µs','654.5°/s','82.66%','4036码','3.774V'][i-43] in res['next'],res
    if not web:
     for width in (1240,390):
      page.set_viewport_size({'width':width,'height':900})
      page.evaluate('w=>document.documentElement.dataset.theme=w>500?"light":"dark"',width)
      a.evaluate("e=>{e.querySelectorAll('details').forEach(d=>d.open=true);e.scrollIntoView()}")
      extra=a.evaluate("e=>({w:e.getBoundingClientRect().width,over:e.scrollWidth-e.clientWidth,chart:e.querySelector('svg').getBoundingClientRect().width})")
      if extra['over']>2 or extra['chart']<180:errors.append((h,width,extra))
      if i in [0,2,5,15,22,32,40,60]:a.screenshot(path=str(output/f'case-{i}-{width}.png'))
     page.set_viewport_size({'width':1280,'height':900})
    log.append(res);print(i,h,res['first'].splitlines()[0],flush=True);break
   except Exception as e:
    if attempt==(2 if web else 0):errors.append((h,str(e)[:228]));print('ERR',errors[-1],flush=True)
 browser.close()
dest=output/('线上实验.json' if web else '本地实验.json')
dest.write_text(json.dumps({'records':log,'errors':errors},ensure_ascii=False,indent=1),encoding='utf8')
print('total',len(log),'errors',errors[:10])
assert len(log)==66 and not errors
