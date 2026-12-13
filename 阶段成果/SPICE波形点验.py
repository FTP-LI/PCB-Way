"""Run from repository root with Python Playwright and Chrome, optionally --online."""
from pathlib import Path
import sys,json,re,hashlib
from urllib.parse import unquote,urlsplit
root=Path.cwd()
sys.path.insert(0,str(root/'资料归档/机器人硬件番外/验页工具'))
from playwright.sync_api import sync_playwright
web='--online' in sys.argv
url='https://ftp-li.github.io/PCB-Way/' if web else root.as_uri()+'/index.html'
dst=root/'资料归档/SPICE实验'/('pages' if web else 'offline')
dst.mkdir(exist_ok=True,parents=True)
records=[];errors=[]
check="""el=>{
 const k=el.dataset.spice,d=spiceRuns[k],$=s=>el.querySelector(s),sl=$('input'),ss=[...el.querySelectorAll('select')];
 const result=()=>$('.sp-read').textContent;
 const first=result(),all=()=>[...el.querySelectorAll('path.sp-signal')].map(s=>s.getAttribute('d')).join(' '),old=all();
 const paths=new Set(),y=new Set();
 $('.sp-actions button').click();
 const trial=result();
 if(old===all())throw Error(k+' preset');
 const controls=d.controls;
 for (const [id,run] of Object.entries(d.runs)){
   ss.forEach((s,j)=>s.value=id[j]);ss[0].dispatchEvent(new Event('change'));
   if($('.sp-net').textContent!==run.deck)throw Error(id+' deck');
   if(el.querySelectorAll('.sp-plot svg').length!==d.signals.length)throw Error('missing trace');
   paths.add([...el.querySelectorAll('.sp-signal')].map(a=>a.getAttribute('d')).join(' '));
   for(const i of [0,d.cursor,d.n]){
    sl.value=i;sl.dispatchEvent(new Event('input'));
    if(/NaN|undefined|Infinity/.test($('.sp-view').innerHTML))throw Error('NaN');
    [...el.querySelectorAll('.sp-values span')].forEach((v,j)=>{
      if(Math.abs(parseFloat(v.innerText)-run.y[j][i])>0.0000051)throw Error('wrong data');
    });
    y.add(result())
   }
 }
 el.querySelectorAll('.sp-actions button')[1].click();
 if(result()!==first||y.size<2||paths.size!==Object.keys(d.runs).length)throw Error(k+' reset or duplicate '+paths.size);
 return {k,first,trial,count:paths.size,n:d.n}
}"""
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe',args=['--disable-quic'])
 context=b.new_context(offline=not web,viewport={'width':1240,'height':960})
 p=context.new_page()
 p.set_default_timeout(55000 if web else 5000)
 p.on('pageerror',lambda e:errors.append(str(e)[:160]))
 for j in range(8):
  for t in range(3 if web else 1):
   try:
    p.goto(url,wait_until='domcontentloaded',timeout=60000)
    p.locator('a[href$="#spice"]').first.click()
    p.locator('.sp-index a').nth(j).click()
    a=p.locator('.sp-lab[data-ready]')
    a.wait_for(state='visible')
    assert p.url.endswith('#'+a.get_attribute('id')),p.url
    k=a.get_attribute('data-spice')
    a.locator('[data-mode="archive"]').click()
    data=a.evaluate(check)
    dataset=p.evaluate('k=>window.spiceRuns[k]',k)
    runs=root/'资料归档/SPICE实验/runs'/k
    if runs.is_dir():
     import numpy as np
     grid=np.linspace(0,dataset['stop']*(1e-9 if dataset['unit']=='ns' else 1e-6),dataset['n']+1)
     for code,case in dataset['runs'].items():
      path=runs/code
      assert case['deck'].encode()==(path/'case.cir').read_bytes()
      raw=np.loadtxt(path/'wave.dat',skiprows=1)
      expected=np.array([np.interp(grid,raw[:,0],v) for v in raw[:,1:].T]).round(7)
      assert np.array_equal(expected,case['y']), (k,code)
     data['points']=sum(len(v) for run in dataset['runs'].values() for v in run['y'])
    data['page']=unquote(p.url.split('/')[-1])
    a.locator('.sp-doc summary').click()
    if k!='phase':
     a.locator('.sp-doc img').first.scroll_into_view_if_needed()
     p.wait_for_function("document.querySelector('.sp-doc img').naturalWidth>150")
    link=a.locator('.sp-links a').first.get_attribute('href')
    if not web:assert '资料归档' in unquote(link),link
    else:assert link.startswith('https://'),link
    a.locator('.sp-doc summary').click()
    a.locator('.sp-repro summary').click()
    for ext in ['cir','csv']:
     with p.expect_download() as event:a.locator('.sp-'+ext).click()
     raw=event.value.path().read_bytes()
     if ext=='cir':
      assert raw.decode()==a.locator('.sp-net').text_content()
      data['sha256']=hashlib.sha256(raw).hexdigest()
     else:assert len(raw.splitlines())==data['n']+2
    a.locator('.sp-repro summary').click()
    a.locator('.sp-view button').first.click()
    for width in [1240,390]:
     p.set_viewport_size({'width':width,'height':960})
     p.evaluate('w=>document.documentElement.dataset.theme=w>500?"light":"dark"',width)
     a.evaluate("e=>{e.querySelectorAll('details').forEach(d=>d.open=true);e.scrollIntoView()}")
     p.wait_for_function("Math.abs(document.querySelector('.sp-plot svg').viewBox.baseVal.width-document.querySelector('.sp-plot').clientWidth)<2")
     over=a.evaluate("e=>[e.scrollWidth-e.clientWidth,document.documentElement.scrollWidth-window.innerWidth,e.querySelector('.sp-plot svg').clientWidth]")
     assert over[0]<3 and over[1]<3 and over[2]>199,over
     if j in (0,1,4,7):a.locator('.sp-view').screenshot(path=str(dst/f'{k}-{width}.png'))
     a.evaluate("e=>e.querySelectorAll('details').forEach(d=>d.open=false)")
    p.set_viewport_size({'width':1240,'height':960})
    a.locator('.sp-doc summary').click()
    dest=a.locator('.sp-links a').nth(1)
    fragment=dest.get_attribute('href')
    dest.click()
    p.locator(fragment).wait_for(state='visible')
    if p.locator(fragment).evaluate("e=>e.matches('details')"):assert p.locator(fragment).evaluate('e=>e.open')
    records.append(data)
    print(j,k,data['count'],data['trial'][:78],flush=True)
    break
   except Exception as e:
    print(j,'attempt',t,str(e)[:240],flush=True)
    if t==(2 if web else 0):errors.append((j,str(e)[:250]))
 b.close()
(dst/'report.json').write_text(json.dumps(dict(records=records,errors=errors),ensure_ascii=False,indent=2),encoding='utf8')
print(len(records),sum(x['count'] for x in records),errors[:4])
assert len(records)==8 and sum(x['count'] for x in records)==123 and not errors
