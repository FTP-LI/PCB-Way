"""Run from PCB-Way repository root. Pass --online for the published handbook."""
import io,csv,runpy,json,sys,hashlib,subprocess,re,zipfile
from pathlib import Path
root=Path.cwd()
archive=root/'资料归档/SPICE实验'
sys.path.insert(0,str(root/'资料归档/机器人硬件番外/验页工具'))
from playwright.sync_api import sync_playwright
native=runpy.run_path(str(Path(__file__).with_name('LTspice与ngspice实机对照.py')))
web='--online' in sys.argv
dst=archive/'实时仿真/软件实操'/('pages' if web else 'offline')
dst.mkdir(parents=True,exist_ok=True)
app=next((archive/'tools').rglob('ngspice_con.exe')).resolve()
entry='https://ftp-li.github.io/PCB-Way/' if web else (root/'index.html').as_uri()
errors=[];report=[]
def run(folder,name,deck):
 folder.mkdir(parents=True,exist_ok=True)
 (folder/name).write_bytes(deck)
 log=folder/(name+'.log')
 if name.startswith('ng'): (folder/'wave.dat').unlink(missing_ok=True)
 subprocess.run([app,'-n','-b','-o',log.name,name],cwd=folder,capture_output=True,check=True,timeout=35)
 text=log.read_text(errors='replace')
 assert 'aborted' not in text and 'Error:' not in text and 'No. of Data Rows' in text,text[-260:]
 return text
def receive(locator):
 with p.expect_download() as obj:locator.click()
 return obj.value.path().read_bytes()
def check_schematic(asc,net):
 # Coordinates of R0 pins in the default voltage, res and cap symbols.
 pairs={'voltage':((0,16),(0,96)),'res':((16,16),(16,96)),'cap':((16,0),(16,64))}
 edges={};nets={};device={}
 for text in asc.splitlines():
  fields=text.split()
  if fields[0]=='WIRE':
   a,b,c,d=map(int,fields[1:])
   edges.setdefault((a,b),set()).add((c,d));edges.setdefault((c,d),set()).add((a,b))
  if fields[0]=='FLAG':nets[int(fields[1]),int(fields[2])]=fields[3].lower()
  if fields[0]=='SYMBOL':
   assert fields[-1]=='R0'
   pts=[(int(fields[2])+x,int(fields[3])+y) for x,y in pairs[fields[1]]]
  if fields[:2]==['SYMATTR','InstName']:name=fields[2]
  if fields[:2]==['SYMATTR','Value']:device[name]=(pts,' '.join(fields[2:]))
 for node,label in list(nets.items()):
  todo=[node]
  for xy in todo:
   for n in edges[xy]:
    if n not in todo:todo.append(n)
    assert nets.get(n,label)==label
    nets[n]=label
 assert len(device)==4
 for name,(pts,val) in device.items():
  assert ' '.join([name,*[nets[v] for v in pts],val]) in net.splitlines()
def images(loc,n):
 imgs=loc.locator('.lt-shot img')
 assert imgs.count()==n
 assert imgs.evaluate_all('async els=>{for(const i of els)i.loading="eager";await Promise.all(els.map(e=>e.decode()));return els.every(e=>e.naturalWidth>200&&e.src===e.parentElement.href)}')
def tutorial():
 p.goto(entry,wait_until='domcontentloaded')
 p.locator('a[href$="仿真软件实操.html"]').first.click()
 p.wait_for_selector('#chart svg')
 images(p,7)
 data=receive(p.locator('a[download]').first)
 kit=dst/'PCB-Way-SPICE.zip';kit.write_bytes(data)
 with zipfile.ZipFile(kit) as z:
  assert len(z.namelist())==6
  assert all(z.read(n).splitlines()==(root/'学习手册/阅读资源/SPICE/starter'/n).read_bytes().splitlines() for n in z.namelist())
  check_schematic(z.read('divider-lt.asc').decode(),z.read('divider-lt.cir').decode())
  for cap,v,fc in [(270,2.12715,648409),(370,2.10618,473163),(740,2.06455,236582)]:
   for name in ['divider-ng.cir','divider-lt.cir','ac-ng.cir']:
    log=run(dst/str(cap),name,z.read(name).replace(b'270p',f'{cap}p'.encode()))
    if name=='ac-ng.cir':assert abs(float(re.search(r'fc\s+=\s+([0-9.e+-]+)',log)[1])-fc)<2
    else:assert abs(float(re.search(r'v400\s+=\s+([0-9.e+-]+)',log)[1])-v)<1e-5
 assert '2.12715V'==p.locator('#probe-v0').inner_text()
 for n in [0,1,3]:
  p.locator('[data-node="'+str(n)+'"]').click()
  assert p.locator('[data-probe]').nth(n).get_attribute('aria-pressed')=='true'
 for n in [0,1,2,3,4]:
  p.locator('[data-probe]').nth(n).click()
  p.locator('#time').press('ArrowRight')
  p.locator('#jump').click()
  assert p.locator('#time').input_value()==('281' if n==4 else '80')
  assert 'NaN' not in p.locator('#chart').inner_html()
 p.locator('[data-probe]').nth(1).click()
 for w in [1240,390]:
  p.set_viewport_size(dict(width=w,height=960))
  p.evaluate("w=>{document.documentElement.dataset.theme=w>500?'light':'dark';document.querySelectorAll('details').forEach(d=>d.open=true)}",w)
  p.wait_for_function("()=>Math.abs(document.querySelector('#chart svg').viewBox.baseVal.width-document.querySelector('#chart').clientWidth)<2")
  assert p.evaluate('document.documentElement.scrollWidth-innerWidth')<2
  p.locator('#probe .card').screenshot(path=str(dst/f'practice-{w}.png'))
  if w>500:
   p.evaluate('scrollTo(0,0)');p.wait_for_timeout(550);p.screenshot(path=str(dst/'hero.png'))
 p.set_viewport_size(dict(width=1240,height=960))
 p.locator('a[href$="#spice-divider"]').first.click()
 p.locator('[data-spice=divider][data-ready]').wait_for()
 print('tutorial + 6 downloads + 9 deck runs + 5 probes',flush=True)
def chapter(j):
 p.goto(entry,wait_until='domcontentloaded')
 p.locator('a[href$="#spice"]').first.click()
 p.locator('.sp-index a').nth(j).click()
 box=p.locator('.sp-lab[data-ready]')
 box.wait_for()
 desk=box.locator('.desktop-panel')
 records=[]
 for tab in box.locator('.rt-tabs button:not([data-mode=archive])').all():
  tab.click();k=box.get_attribute('data-mode')
  box.locator('.sp-view button').first.click()
  if not desk.evaluate('e=>e.open'):desk.locator(':scope > summary').click()
  folder=dst/k
  ng=receive(desk.locator('button').nth(0));lt=receive(desk.locator('button').nth(1))
  assert b'.control' in ng and b'.control' not in lt and b'.meas TRAN probe1' in lt
  panel=desk.locator('.lt-case[data-case="'+k+'"]')
  assert desk.locator('.lt-case:visible').count()==1 and panel.is_visible()
  panel.locator('summary').click()
  loop=k in ('regulation','exchange','dq')
  images(panel,2 if loop else 1)
  if loop:
   toggle=box.locator('.feedback-pair input')
   assert toggle.is_checked() and '1拍减0拍' in box.locator('.feedback-pair p').inner_text()
   toggle.uncheck()
   assert '基准' in box.locator('.sp-key').inner_text()
   toggle.check()
   assert 'clkA' in ng.decode() and 'sampled feedback' in lt.decode()
   assert 'lag=1' in ng.decode()
   box.locator('.loop-guide > details').first.locator('summary').click()
  bundle=receive(panel.locator('a[download]').first)
  (folder/(k+'.zip')).write_bytes(bundle)
  with zipfile.ZipFile(io.BytesIO(bundle)) as z:
   if loop:
    assert (k+'-memory.inc') in z.read(k+'.asc').decode()
    assert b'clkB' in z.read(k+'-memory.inc')
   assert z.read(k+'.cir')==lt and z.read('ng.cir')==ng and z.read(k+'.plt').decode('utf-16').startswith('[Transient Analysis]')
  rows=[r for r in list(csv.reader(io.StringIO(receive(panel.locator('a[download]').last).decode('utf-8-sig')))) if r[1]==k]
  assert panel.locator('tbody tr').count()==len(rows)>0
  assert all(r[-2:]==[hashlib.sha256(a).hexdigest() for a in (lt,ng)] for r in rows)
  run(folder,'ng.cir',ng)
  (folder/'converted.cir').write_bytes(lt)
  assert b'plotwinsize=0' in lt
  _,log=native['desktop'](native['findlt'](),folder,'converted.cir')
  probes=[float(v) for v in re.findall(r'probe\d+: .*?=([0-9.e+-]+) at',log)]
  expected=box.locator('.sp-values span').evaluate_all('els=>els.map(e=>parseFloat(e.textContent))')
  assert len(probes)==len(expected) and all(abs(a-b)<.02 for a,b in zip(probes,expected)),(k,probes,expected)
  assert len(probes)==len(rows) and all(abs(float(r[5])-a)<1e-6 for r,a in zip(rows,probes))
  picker=desk.locator('input[type=file]')
  picker.set_input_files(dict(name='bad.dat',mimeType='text/plain',buffer=b'time bad\n0 0\n1 1\n'))
  p.wait_for_function("document.querySelector('.desktop-panel [role=status]').textContent.includes('列名不符')")
  picker.set_input_files(str(folder/'wave.dat'))
  p.wait_for_function("document.querySelector('.desktop-panel [role=status]').textContent.includes('已对齐')",timeout=5000)
  note=desk.locator('[role=status]').inner_text()
  print(k,note[:76],flush=True)
  for w in [390,1240]:
   p.set_viewport_size(dict(width=w,height=940))
   assert box.evaluate("e=>e.scrollWidth-e.clientWidth<2&&document.documentElement.scrollWidth-innerWidth<2")
  if loop:
   box.locator('.feedback-pair').screenshot(path=str(dst/(k+'-pair.png')))
  if k=='kelvin':panel.screenshot(path=str(dst/'kelvin-panel.png'))
  records.append([k,hashlib.sha256(ng).hexdigest(),hashlib.sha256(lt).hexdigest(),probes,note])
 report.extend(records)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe',args=['--disable-quic'])
 p=b.new_page(offline=not web,viewport=dict(width=1240,height=960))
 p.on('pageerror',lambda e:errors.append(str(e)[:180]))
 p.set_default_timeout(60000 if web else 8000)
 for i in range(-1,8):
  for t in range(3 if web else 1):
   try:
    if i==-1:tutorial()
    else:chapter(i)
    break
   except Exception as exc:
    print('check',i,str(exc)[:300],flush=True)
    if t==(2 if web else 0):errors.append([i,str(exc)[:300]])
 b.close()
(dst/'results.json').write_text(json.dumps(dict(records=report,errors=errors),ensure_ascii=False,indent=1),encoding='utf8')
print(len(report),len(errors),errors[:2])
assert len(report)==11 and not errors
