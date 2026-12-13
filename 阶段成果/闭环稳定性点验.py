"""Run from repository root. Verify offline or pass --online for GitHub Pages."""
import sys,io,json,runpy,zipfile
from pathlib import Path
import numpy as np
root=Path.cwd()
sys.path.insert(0,str(root/'资料归档/机器人硬件番外/验页工具'))
from playwright.sync_api import sync_playwright
native=runpy.run_path(str(Path(__file__).with_name('LTspice与ngspice实机对照.py')))
app=native['findlt']()
web='--online' in sys.argv
dest=root/'资料归档/SPICE实验/实时仿真/软件实操/实机/stability'/('pages' if web else 'local')
dest.mkdir(parents=True,exist_ok=True)
entry='https://ftp-li.github.io/PCB-Way/' if web else (root/'index.html').as_uri()
records=[];errors=[]
def plant(k,f,lag,h):
    # Independent complex state-space solution for the comparison presets.
    T=dict(regulation=1/700000,exchange=.001,dq=.000125)[k]
    z=np.exp(2j*np.pi*f*T)
    if k=='dq':
        kp,ki=.65,650
        a=np.exp(-.1*T/.00008)
        P=(1-a)/(.1*(z-a))*z**(-lag)
    else:
        buck=k=='regulation'
        if buck:
            kp,ki,L,C,r=5,34000,22e-6,14e-6,.005
        else:
            kp,ki,L,C,r=.4,60,.001,1,.05
        R=.1+r
        A=np.array([[-R/L,-1/L],[1/C,0.]])
        eig,V=np.linalg.eig(A)
        Ad=V@np.diag(np.exp(T*eig))@np.linalg.inv(V)
        b=np.linalg.solve(A,(Ad-np.eye(2))@np.array([1/L,0]))
        G=L/6e-6 if buck else 1
        M=Ad+np.outer(b,[R-G if buck else 0,1])
        i,v=(np.linalg.inv(z[:,None,None]*np.eye(2)-M)@(b*G)).T
        P=(v+r*i)*z**(-lag) if buck else i*z**(-lag)+h*(v+r*i)
    return P*(kp+ki*T/(z-1))
def receive(loc):
    with p.expect_download() as obj:loc.click()
    return obj.value.path().read_bytes()
def desktop(name,data):
    (dest/name).write_bytes(data)
    tr,_=native['desktop'](app,dest,name)
    return tr['frequency'].real,tr['v(num)']/tr['v(den)']
def ring_test(k,arc):
    T,node,at,n,out,degree={
      'regulation':(1/700000,'v(out)',150e-6,74,3.3,4),
      'exchange':(.001,'i(lwire)',.025,28,-1.,3),
      'dq':(.000125,'i(lq)',.001,46,1.,3)
    }[k]
    for case in (['ring','grow'] if k=='dq' else ['ring']):
        name=k+'-'+case+'.cir'
        (dest/name).write_bytes(arc.read(name))
        tr,_=native['desktop'](app,dest,name)
        t=tr['time']
        if k=='dq':assert np.min(tr['v(scale)'][(t>=at)&(t<=at+n*T)])>.99999
        y=np.interp(at+(np.arange(n)+.98)*T,t,tr[node])-out
        X=np.lib.stride_tricks.sliding_window_view(y,degree+1)
        roots=np.roots([1,*-np.linalg.lstsq(X[:,:degree][:,::-1],X[:,-1],rcond=None)[0]])
        pole=roots[roots.imag.argmax()]
        theory=p.evaluate("""([k,caseName])=>{
          const d=window.circuitLab.config(k),v=d.controls.map(c=>c[3]);
          if(caseName==='grow')v[2]=7000;
          return window.bodeLab.loop(k,window.circuitLab.simulate(d,v)).roots
        }""",[k,case])
        pred=complex(*max(theory,key=lambda z:z[1]))
        hz=lambda z:np.angle(z)/(2*np.pi*T)
        assert abs(abs(pred)-abs(pole))<.001 and abs(hz(pole)/hz(pred)-1)<.001
        assert (abs(pole)>1)==(case=='grow')
        print(name,'fit %.5f @ %.3f Hz'%(abs(pole),hz(pole)),flush=True)
def chapter(index,k):
    p.set_viewport_size(dict(width=1280,height=900))
    p.goto(entry,wait_until='domcontentloaded')
    p.locator('a[href$="#spice"]').first.click()
    p.locator('.sp-index a').nth(index).click()
    box=p.locator('.sp-lab[data-ready]')
    tab=box.locator('.rt-tabs button[data-mode="'+k+'"]')
    tab.wait_for(state='visible')
    tab.focus()
    tab.press('Enter')
    assert tab.get_attribute('aria-pressed')=='true'
    tag=box.locator('.bode-section')
    ui=tag.locator('.bode-ui')
    ui.locator('.bd-reset').click()
    assert ui.locator('path.actual').count()==2
    assert ui.locator('path.other').count()==2
    ui.screenshot(path=dest/(k+'-desktop.png'))
    tag.locator('.bd-lt summary').click()
    for im in tag.locator('img').all():
        im.scroll_into_view_if_needed()
        im.evaluate('e=>e.decode()')
        assert im.evaluate('e=>e.naturalWidth>400')
    arc=zipfile.ZipFile(io.BytesIO(receive(tag.locator('.bd-lt a[download]').first)))
    ring_test(k,arc)
    zoom=k+'-zoom-ac.cir'
    f,y=desktop(zoom,arc.read(zoom))
    assert np.max(abs(y/plant(k,f,1,0)-1))<1e-5
    tag.locator('.bd-lt summary').click()
    for mode in (['inner','charge','discharge'] if k=='exchange' else ['inner']):
        if k=='exchange':ui.locator('select').select_option(mode)
        for lag in [1,0]:
            s=ui.locator('[data-field="'+('5' if k=='exchange' else '4')+'"]')
            s.fill(str(lag))
            m=box.evaluate("""(box,mode)=>{
              const k=box.dataset.mode,d=window.circuitLab.config(k);
              const v=[...box.querySelectorAll('.sp-controls input[type=number]')].map(e=>+e.value);
              const {curve,point,...m}=window.bodeLab.loop(k,window.circuitLab.simulate(d,v),mode);
              return m
            }""",mode)
            assert m['delay']==lag
            assert abs(m['rho']-max(abs(np.roots(np.polynomial.polynomial.polyadd(m['N'],m['D'])))))<1e-7
            if k=='exchange' and mode!='inner':
                assert abs(m['h']-(60 if mode=='charge' else -140)/m['port']**2)<1e-10
                assert (m['rho']>1)==(mode=='discharge')
            ui.locator('.bd-g').click()
            assert '−180' in ui.locator('.bd-read').inner_text().replace('-','−')
            ui.locator('.bd-p').click()
            assert '0dB' in ui.locator('.bd-read').inner_text()
            data=receive(ui.locator('.bd-ac'))
            file=k+('' if mode=='inner' else '-'+mode)+('' if lag else '-zero')+'-ac.cir'
            assert data==arc.read(file),file
            csv=np.loadtxt(io.BytesIO(receive(ui.locator('.bd-csv'))),delimiter=',',skiprows=1)
            f,y=desktop(file,data)
            assert len(f)==len(csv)==1001
            assert np.allclose(f,csv[:,0],rtol=1e-9)
            residual=abs(y/plant(k,f,lag,m['h'])-1).max()
            diff=abs(20*np.log10(abs(y))-csv[:,3]).max()
            angle=abs((np.angle(y,deg=True)-csv[:,4]+180)%360-180).max()
            metrics=[float(a) for a in (diff,angle,residual)]
            print(file,'PM %.4f GM %.4f rho %.8f'%(m['P']['margin'],m['G']['margin'],m['rho']),metrics,flush=True)
            assert max(metrics)<1e-3
            records.append(dict(file=file,max_db=metrics[0],max_deg=metrics[1],max_relative=metrics[2],model=m))
    ui.locator('.bd-reset').click()
    if k=='exchange':ui.locator('select').select_option('inner')
    ui.locator('.bd-key input').check()
    ui.locator('.bd-cursor').fill('800')
    if k!='exchange':
        ui.locator('[data-field="2"]').fill('8' if k=='regulation' else '7000')
        assert '扰动放大' in ui.locator('.bd-cards').inner_text()
    p.set_viewport_size(dict(width=390,height=844))
    p.wait_for_timeout(250)
    assert ui.evaluate('e=>e.scrollWidth<=e.clientWidth+1')
    ui.screenshot(path=dest/(k+'-mobile.png'))
    box.locator('.sp-controls input[type=number]').first.fill('')
    p.wait_for_timeout(120)
    assert ui.locator('.bd-ac').is_disabled()
    ui.locator('.bd-reset').click()
    box.locator('.rt-tabs button').first.click()
    assert tag.is_hidden()
    tab.wait_for(state='visible')
    tab.focus()
    tab.press('Enter')
    assert tab.get_attribute('aria-pressed')=='true'
    assert ui.locator('path.actual').count()==2
    assert not errors,errors
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe',args=['--disable-quic'])
    p=browser.new_page(offline=not web)
    p.set_default_timeout(75000 if web else 5000)
    p.on('pageerror',lambda e:errors.append(str(e)[:180]))
    for i,k in [(1,'regulation'),(2,'exchange'),(7,'dq')]:chapter(i,k)
    browser.close()
assert len(records)==10
(dest/'bode-results.json').write_text(json.dumps(records,indent=1),encoding='utf8')
print('PASS',len(records),dest.name)
