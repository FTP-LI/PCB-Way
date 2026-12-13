"""From index.html exercise all live circuits, both engines, numeric inputs and CSV/netlist downloads."""
from pathlib import Path
import sys,json,hashlib,math,time
from urllib.parse import unquote
root=Path.cwd()
sys.path.insert(0,str(root/'资料归档/机器人硬件番外/验页工具'))
from playwright.sync_api import sync_playwright
web='--online' in sys.argv
output=root/'资料归档/SPICE实验/实时仿真'/('pages' if web else 'offline')
output.mkdir(exist_ok=True,parents=True)
url='https://ftp-li.github.io/PCB-Way/' if web else root.as_uri()+'/index.html'
errors=[];records=[]
stress="""el=>{
 const {simulate,config}=circuitLab;
 const d=config(el.dataset.mode), controls=d.controls;
 const vals=controls.map(c=>c[2]);
 function run(v){
   const x=simulate(d,v);
   if(!x.deck.includes('wrdata')||x.y.some(row=>row.length!==d.n+1||row.some(s=>!Number.isFinite(s))))throw Error('invalid result');
   return x;
 }
 const a=run(vals);
 for(let j=0;j<controls.length;j++){
   const c=controls[j],v=vals.slice();
   if(d.key==='dq'&&j===1){v[0]=10;v[2]=6500}
   v[j]=c[4];const low=run(v);
   v[j]=c[5];const high=run(v);
   if(JSON.stringify(low.y)===JSON.stringify(high.y))throw Error(c[0]+' unchanged');
 }
 const art=run(controls.map(c=>c[3]));
 const k=d.key;
 if(k==='dq'&&(!art.detail.clips||Math.max(...a.y[1])<5.9))throw Error('current limit');
 if(k==='exchange'&&!(Math.min(...a.y[2])<0&&Math.max(...a.y[2])>0))throw Error('directions');
 if(k==='regulation'&&!(Math.min(...a.y[0])<3.27&&Math.abs(a.y[0].at(-1)-3.3)<.01))throw Error('regulation');
 return [controls.length,d.n,d.signals.length];
}"""
with sync_playwright()as pw:
 b=pw.chromium.launch(executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe',args=['--disable-quic'])
 ctx=b.new_context(offline=not web,viewport={'width':1240,'height':980})
 p=ctx.new_page()
 p.set_default_timeout(60000 if web else 8000)
 p.on('pageerror',lambda e:errors.append(str(e)[:160]))
 for j in range(8):
  for attempt in range(3 if web else 1):
   try:
    p.goto(url,wait_until='domcontentloaded',timeout=70000)
    p.locator('a[href$="#spice"]').first.click()
    p.locator('.sp-index a').nth(j).click()
    a=p.locator('.sp-lab[data-ready]')
    a.wait_for(state='visible')
    assert p.url.endswith('#'+a.get_attribute('id'))
    assert a.locator('.rt-tabs button').count() in (2,3)
    chapter=[]
    for mode in a.locator('.rt-tabs button:not([data-mode=archive])').all():
     mode.click()
     k=a.get_attribute('data-mode')
     size,n,traces=a.evaluate(stress)
     v=a.locator('.sp-view')
     initial=a.locator('.sp-net').text_content()
     inp=v.locator('input[type=number]').first
     x={'divider':12.347,'buck':22.37,'storage':1.137,'kelvin':.137,'phase':.317,'gate':15.37,'bus':6.137,'foc':143.37,'regulation':.227,'exchange':1.137,'dq':7.137}[k]
     inp.fill('-1')
     p.wait_for_function("document.querySelector('.rt-verify').disabled")
     assert a.locator('.sp-net').text_content()==initial
     inp.fill(str(x))
     p.wait_for_function("x=>document.querySelector('.sp-net').textContent.includes('* inputs '+x+' ')",arg=str(x))
     control=v.locator('.rt-field input[type=range]').nth(1)
     control.focus()
     control.press('ArrowRight')
     p.wait_for_timeout(100)
     custom=a.locator('.sp-net').text_content()
     assert custom!=initial and str(x) in custom
     if '--package' in sys.argv:
      pkg=root/'资料归档/SPICE实验/实时仿真/wasm.tgz'
      v.locator('.sp-import summary').click()
      pick=v.locator('.sp-import input[type=file]')
      if k=='divider':
       changed=bytearray(pkg.read_bytes());changed[31]^=1
       pick.set_input_files({'name':'wrong.tgz','mimeType':'application/gzip','buffer':bytes(changed)})
       p.wait_for_function("document.querySelector('.rt-notice').textContent.includes('引擎包校验失败')")
       assert not a.get_attribute('data-case').startswith('ng-')
      pick.set_input_files(pkg)
     else:v.locator('.rt-verify').click()
     p.wait_for_function("()=>!document.querySelector('.rt-verify').disabled",timeout=250000 if web else 20000)
     msg=v.locator('.rt-notice').inner_text()
     assert '实线已切换到ngspice' in msg,msg
     assert 'NaN' not in v.inner_text() and a.get_attribute('data-case').startswith('ng-')
     obs=v.locator('.sp-observe')
     obs.locator('summary').focus()
     obs.locator('summary').press('Enter')
     assert obs.evaluate("el=>el.open") and not any(w in obs.inner_text() for w in ('NaN','undefined','Infinity'))
     text=obs.inner_text()
     points=[]
     for btn in obs.locator('button').all():
      btn.focus()
      btn.press('Enter')
      assert v.locator('.sp-time input').evaluate('el=>document.activeElement===el')
      points.append(v.locator('.sp-time input').input_value())
     assert len(set(points))==2,(k,points)
     a.locator('.sp-repro summary').click()
     for ext in ['cir','csv']:
      with p.expect_download()as event:a.locator('.sp-'+ext).click()
      raw=event.value.path().read_bytes()
      if ext=='cir':assert raw==custom.encode()
      else:assert len(raw.splitlines())==n+2
     a.locator('.sp-repro summary').click()
     v.locator('button').first.click()
     assert a.locator('.sp-net').text_content()!=initial
     assert obs.inner_text()!=text,(k,text)
     for width in [1240,390]:
      p.set_viewport_size({'width':width,'height':980})
      p.evaluate('w=>document.documentElement.dataset.theme=w>500?"light":"dark"',width)
      p.wait_for_function("Math.abs(document.querySelector('.sp-plot svg').viewBox.baseVal.width-document.querySelector('.sp-plot').clientWidth)<2")
      assert a.evaluate("e=>e.scrollWidth-e.clientWidth<3 && document.documentElement.scrollWidth-window.innerWidth<3")
      obs.screenshot(path=str(output/f'observe-{k}-{width}.png'))
      if k in ('phase','regulation','exchange','dq'):
       v.screenshot(path=str(output/f'{k}-{width}.png'))
     p.set_viewport_size({'width':1240,'height':980})
     v.locator('button').nth(1).click()
     assert a.locator('.sp-net').text_content()==initial
     chapter.append(dict(key=k,n=n,channels=traces,controls=size,deck=hashlib.sha256(custom.encode()).hexdigest(),test=msg))
     print(k, msg[:98],flush=True)
    a.locator('.rt-tabs button').first.click()
    a.locator('.sp-doc summary').click()
    if a.locator('.sp-doc img').count():
     a.locator('.sp-doc img').scroll_into_view_if_needed()
     p.wait_for_function("document.querySelector('.sp-doc img').naturalWidth>150")
    elif a.get_attribute('data-spice')!='phase':raise ValueError('missing image')
    if j in (1,2,4):
     a.locator('.rt-source summary').click()
     assert a.locator('.rt-source svg').is_visible()
    link=a.locator('.sp-links a').nth(1)
    anchor=link.get_attribute('href')
    link.click();p.locator(anchor).wait_for(state='visible')
    records.extend(chapter);break
   except Exception as e:
    print('ERR',j,str(e)[:255],flush=True)
    if attempt==(2 if web else 0):errors.append((j,str(e)[:255]))
 b.close()
(output/'report.json').write_text(json.dumps(dict(errors=errors,records=records),ensure_ascii=False,indent=1),encoding='utf8')
print(len(records),sum(r['controls'] for r in records),errors[:3])
assert not errors and len(records)==11
