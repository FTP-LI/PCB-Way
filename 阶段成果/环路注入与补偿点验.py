import sys,io,json,runpy,zipfile,subprocess,hashlib
from pathlib import Path
import numpy as np
root=Path.cwd()
sys.path.insert(0,str(root/'资料归档/机器人硬件番外/验页工具'))
from playwright.sync_api import sync_playwright
native=runpy.run_path(str(Path(__file__).with_name('LTspice与ngspice实机对照.py')))
app=native['findlt']()
web='--online' in sys.argv
dest=root/'资料归档/SPICE实验/实时仿真/软件实操/实机/injection'/('pages' if web else 'local')
dest.mkdir(parents=True,exist_ok=True)
entry='https://ftp-li.github.io/PCB-Way/' if web else (root/'index.html').as_uri()
records=[];errors=[]
def receive(loc):
 with p.expect_download() as obj:loc.click()
 return obj.value.path().read_bytes()
def chapter(index,k):
 folder=dest/k;folder.mkdir(exist_ok=True)
 p.set_viewport_size(dict(width=1280,height=950))
 p.goto(entry,wait_until='domcontentloaded')
 p.locator('a[href$="#spice"]').first.click()
 p.locator('.sp-index a').nth(index).click()
 box=p.locator('.sp-lab[data-ready]')
 box.locator('.rt-tabs button[data-mode="'+k+'"]').click()
 lab=box.locator('.inj-section')
 lab.wait_for(state='visible')
 b=receive(lab.locator('.ij-pack'))
 assert b==(root/'学习手册/阅读资源/SPICE/injection'/(k+'.zip')).read_bytes()
 z=zipfile.ZipFile(io.BytesIO(b))
 assert len(z.namelist())==17 and z.testzip() is None
 for name in z.namelist():
  assert Path(name).name==name
  (folder/name).write_bytes(z.read(name))
 for detail in lab.locator('details').all():
  detail.locator('summary').click()
 for im in lab.locator('img').all():
  im.scroll_into_view_if_needed();im.evaluate('e=>e.decode()')
  assert im.evaluate('e=>e.naturalWidth>1000')
 assert lab.locator('img').count()==2
 work=lab.locator('.ij-work')
 work.locator('path.actual').first.wait_for()
 assert work.locator('path.actual').count()==2
 for tag,button in [('initial','.ij-first'),('rc','.ij-best')]:
  lab.locator(button).click()
  ref=p.evaluate("tag=>[injectionData[tag].pm,injectionData[tag].gm]",tag)
  assert str(round(ref[0],2)).rstrip('0').rstrip('.')+'°' in work.inner_text()
  assert str(round(ref[1],2)).rstrip('0').rstrip('.')+'dB' in work.inner_text()
  assert p.evaluate("""([k,tag])=>{
   const d=injectionLab.cfg[k],m=injectionLab.model(k,tag==='initial'?d.start:d.end);
   return m.curve.every((q,j)=>Math.max(Math.abs(q.db-injectionData[tag].ac[j][0]),Math.abs(q.phase-injectionData[tag].ac[j][1]))<1e-5)
  }""",[k,tag])
 lab.locator('.ij-g').click()
 lab.locator('.ij-p').click()
 lab.locator('.ij-cursor').fill('400')
 lab.locator('.ij-time').fill('1020')
 lab.locator('.ij-tone').select_option('0')
 assert '相量' in lab.locator('.ij-meters').inner_text()
 lab.locator('.bd-tools input').first.fill('')
 assert lab.locator('.ij-asc').is_disabled()
 lab.locator('.ij-tol').click()
 lab.locator('.bd-tools input').last.fill('0')
 data=receive(lab.locator('.ij-asc'))
 (folder/'custom.asc').write_bytes(data)
 expected=p.evaluate("""k=>injectionLab.model(k,[...document.querySelectorAll('.inj-section .bd-tools input')].map(e=>e.valueAsNumber)).curve.map(p=>[p.db,p.phase])""",k)
 for w in [1280,390]:
  p.set_viewport_size(dict(width=w,height=930));p.wait_for_timeout(300)
  assert lab.evaluate("e=>e.scrollWidth<=e.clientWidth+2")
  work.screenshot(path=folder/(str(w)+'.png'))
 assert not errors,errors
 print(k,'interface ok',flush=True)
 traces={}
 for tag in ['initial','rc','initial-step','rc-step','tone','custom']:
  name=(k+'-'+tag if tag!='custom' else tag)+'.asc'
  tr,_=native['desktop'](app,folder,name)
  if tag=='custom':
   ratio=-tr['v(ret)']/tr['v(send)']
   assert np.max(abs(np.c_[20*np.log10(abs(ratio)),np.unwrap(np.angle(ratio))*180/np.pi]-expected))<1e-5
  if tag=='tone':
   sig=tr['v(scale)' if k=='dq' else 'v(cmd)'][tr['time']>.01*tr['time'][-1]]
   assert min(sig)>.99 if k=='dq' else min(sig)>0 and max(sig)<(.6 if k=='regulation' else 30)
  traces[tag]=len(next(iter(tr.values())))
 subprocess.run([sys.executable,'measure.py'],cwd=folder,capture_output=True,timeout=35,check=True)
 for f in folder.glob(k+'-*.csv'):
  new=np.loadtxt(f,skiprows=1,delimiter=',')
  old=np.loadtxt(io.BytesIO(z.read(f.name)),skiprows=1,delimiter=',')
  assert np.allclose(new,old,atol=1e-5,rtol=1e-5),f.name
  if f.stem.endswith('-tone'):
   assert len(new)==7
   err=np.max(abs(new[:,-2:]),axis=0)
   assert err[0]<.002 and err[1]<.006
 records.append(dict(key=k,sha256=hashlib.sha256(b).hexdigest(),traces=traces,error=err.tolist()))
 print(k,'verified',traces,err,flush=True)
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe',args=['--disable-quic'])
 p=browser.new_page(offline=not web)
 p.set_default_timeout(90000 if web else 6500)
 p.on('pageerror',lambda e:errors.append(str(e)[:180]))
 for i,k in [(7,'dq'),(1,'regulation'),(2,'exchange')]:
  for trial in range(3 if web else 1):
   try:
    chapter(i,k);break
   except Exception as exc:
    print(k,p.url,str(exc)[:230],flush=True)
    if not web or trial==2 or errors:raise
 browser.close()
assert len(records)==3 and not errors
(dest/'checks.json').write_text(json.dumps(records,indent=1),encoding='utf8')
print('PASS',dest.name)
