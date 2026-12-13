"""Rebuild offline transient traces with Python 3.12, numpy and ngspice 47."""
from pathlib import Path
import json, subprocess, hashlib, argparse, itertools, shutil, re, math
import numpy as np
root=Path(__file__).resolve().parents[1]
archive=root/'资料归档/SPICE实验'
assets=root/'学习手册/阅读资源/SPICE'
# Parameters in the units shown on the page. Output expressions in label order.
cases={}
def lab(key,time,unit,n,cursor,controls,signals,ref,test):
    def add(builder):
        cases[key]=(time,unit,n,cursor,controls,signals,ref,test,builder)
    return add

@lab('divider',2,'µs',500,0.4,[('R6','kΩ',[10,18]),('附加电容','pF',[0,100,470])],
     [('母线','V','v(bus)'),('VBUS_S','V','v(pin)')],[0,0],[0,2])
def divider(r,c):
    return f"""Vbus bus 0 PWL(0 22 0.1u 22 0.11u 24)
R6 bus pin {r}k
R7 pin 0 1k
C1 pin 0 270p
""" + (f'Cprobe pin 0 {c}p' if c else '* No external capacitive load')

@lab('buck',15,'µs',1200,5.76,[('有效输出电容','µF',[10,20,30.1]),('等效串联电阻','mΩ',[5,25,80]),('回路电感','nH',[1,5,20])],
     [('输出端','V','v(out)'),('电感电流','A','i(L1)'),('电容内部','V','v(core)')],[2,0,0],[2,0,2])
def buck(c,r,l):
    # Cycle starts at the current valley. Rising/falling edges each take 5 ns.
    T=1e6/700000
    ton=T*(3.32+.35)/24.35
    valley=.2-(24-3.32)*ton/44
    return f"""Vsw sw 0 PULSE(-0.35 24 0 5n 5n {ton-.005:.12f}u {T:.12f}u)
L1 sw x 22u IC={valley:.10f}
Rdc x out 0.10
Iload out 0 PWL(0 0.2 5.7u 0.2 5.8u 0.4)
Lesl out y {l}n IC={valley-.2:.10f}
Resr y core {r}m
Cbank core 0 {c}u IC=3.3"""

@lab('storage',500,'µs',1000,55,[('等效容量','F',[0.1,1,3]),('串联电阻','mΩ',[5,20,50]),('线束电感','nH',[10,100,500])],
     [('接线端','V','v(port)'),('储能电压','V','v(cell)'),('放电增量','A','i(Lwire)')],[1,1,1],[1,1,2])
def storage(c,r,l):
    return f"""Cstore cell 0 {c} IC=21
Resr cell mid {r}m
Lwire mid port {l}n IC=0
Iextra port 0 PWL(0 0 50u 0 120u 7 300u 7 370u 0 500u 0)"""

@lab('kelvin',12,'µs',600,3,[('共用铜阻','mΩ',[0,0.2,0.5]),('拾取电感','nH',[0.1,1,3])],
     [('取样差分','mV','v(diffmv)'),('R5两端','mV','v(ideal)')],[0,0],[1,2])
def kelvin(r,l):
    return f"""Idrive 0 tap PWL(0 0 2u 0 4u 8 8u 8 10u 0)
Lpick tap lead {l}n
""" + (f'Rshared lead shunt {r}m' if r else 'Vkelvin lead shunt 0') + """
R5 shunt 0 2m
Eprobe diffmv 0 tap 0 1000
Eshunt ideal 0 shunt 0 1000"""

@lab('phase',6,'µs',600,1.5,[('等效拾取电感','nH',[0.05,0.5,1]),('C29','nF',[1,4.7,10])],
     [('U5输出','V','v(amp)'),('CURR_A','V','v(pin)'),('分流电流','A','i(Lpick)')],[0,1],[2,0])
def phase(l,c):
    return f"""Iphase 0 tap PWL(0 0 0.5u 0 1u 6 3.5u 6 4u 0)
Lpick tap sh {l}n
R24 sh 0 1m
Vzero ref 0 1.65
Eg gain ref tap 0 50
Rbw gain pole 1k
Cbw pole 0 397.88736p
Ebuf amp 0 pole 0 1
R35 amp pin 100
C29 pin 0 {c}n"""

@lab('gate',800,'ns',800,120,[('R13','Ω',[1,10,33]),('栅极回路电感','nH',[3,12,40])],
     [('栅源电压','V','v(gate)'),('驱动电流','A','i(Lloop)')],[2,1],[0,2])
def gate(r,l):
    return f"""Vdrive drv 0 PWL(0 0 20n 0 25n 10)
Rout drv ghs 2
R13 ghs x {r}
Lloop x gate {l}n
Ciss gate 0 5117p"""

@lab('bus',10,'µs',500,1.5,[('上拉阻值','kΩ',[2.2,4.7,10]),('总线电容','pF',[50,150,300])],
     [('SDA','V','v(sda)'),('上拉电流','mA','v(ma)')],[2,0],[2,2])
def bus(r,c):
    return f"""Vdd avdd 0 3.3
R14 avdd sda {r}k
Cline sda 0 {c}p
Vcmd cmd 0 PWL(0 3.3 0.49u 3.3 0.51u 0)
Ssink sda 0 cmd 0 drain
.model drain SW(Ron=10 Roff=1e12 Vt=1.65 Vh=0)
Bsense ma 0 V=-1000*i(Vdd)"""

@lab('foc',125,'µs',1200,104.17,[('相电感','µH',[50,100,200]),('每相线束电阻','mΩ',[5,50,150]),('每相线束电感','µH',[0.2,2,5])],
     [('B与C线电压','V','v(b,c)'),('B相电流','A','i(Lb)'),('C相电流','A','i(Lc)'),('q轴电流','A','v(iq)')],[1,0,0],[0,2,0])
def foc(l,r,w):
    parts=[]
    for p,d in zip('abc',[.50,.60,.40]):
        t=2*3500/168
        parts.append(f"""V{p} {p} 0 PULSE(0 24 {(1-d)*t/2-.01:.12f}u 20n 20n {d*t-.02:.12f}u {t:.12f}u)
Rw{p} {p} x{p} {r}m
Lw{p} x{p} y{p} {w}u
R{p} y{p} z{p} 0.1
L{p} z{p} star {l}u""")
    return '\n'.join(parts)+'\nBpark iq 0 V=(i(Lb)-i(Lc))/sqrt(3)'

def solve(exe,key,ids,factor):
    stop,unit,n,_,controls,signals,ref,_,make=cases[key]
    vals=[c[2][i] for c,i in zip(controls,ids)]
    suffix={'ns':'n','µs':'u'}[unit]
    step=f'{stop/n/4/factor:.13g}'+suffix
    uic=' uic' if key in ('storage','buck') else ''
    deck=f"""PCB-Way / {key} / transient
{make(*vals)}
.control
set wr_singlescale
set wr_vecnames
set numdgt=12
tran {step} {stop}{suffix} 0 {step}{uic}
wrdata wave.dat {' '.join(s[2] for s in signals)}
quit
.endc
.end
"""
    code=''.join(map(str,ids))
    dst=archive/'runs'/key/(code+('-fine' if factor==2 else ''))
    dst.mkdir(exist_ok=True,parents=True)
    (dst/'case.cir').write_bytes(deck.encode('ascii'))
    (dst/'wave.dat').unlink(missing_ok=True)
    subprocess.run([exe,'-n','-b','-o','run.log','case.cir'],check=True,cwd=dst,capture_output=True,timeout=30)
    log=(dst/'run.log').read_text(errors='replace')
    if re.search('aborted|error:|failed|timestep too small',log,re.I):raise ValueError((dst,log[-520:]))
    data=np.loadtxt(dst/'wave.dat',skiprows=1,ndmin=2)
    sec=stop*(1e-9 if unit=='ns' else 1e-6)
    assert data.shape[1]==len(signals)+1 and np.isfinite(data).all() and abs(data[-1,0]-sec)<sec*1e-7
    t=np.linspace(0,sec,n+1)
    y=np.array([np.interp(t,data[:,0],v) for v in data[:,1:].T])
    # Place the first UIC sample at its analytic initial value for the energy store.
    if key=='storage':
        y[:,0]=[21,21,0]
        assert abs(y[1,-1]-(21-7*250e-6/vals[0]))<1e-6
    if key=='kelvin':assert abs(y[0,n//2]-8*(2+vals[0]))<1e-5
    if key=='phase':assert abs(y[1,-1]-1.65)<.07
    if key=='divider':assert abs(y[1,-1]-24/(1+vals[0]))<.03
    if key=='foc':assert np.max(abs(y[3]-(y[1]-y[2])/math.sqrt(3)))<1e-6
    if key=='gate':assert abs(y[0,-1]-10)<.18
    if key=='bus':assert abs(y[0,-1]-3.3)<.15
    if key=='buck':assert y[1].min()>0 and 3<y[0,-1]<3.32
    run={'id':code,'deck':deck,'y':y.round(7).tolist()}
    return run,dict(id=code,steps=len(data),sha256=hashlib.sha256(deck.encode()).hexdigest(),
                    raw=hashlib.sha256((dst/'wave.dat').read_bytes()).hexdigest(),
                    low=data[:,1:].min(0).tolist(),high=data[:,1:].max(0).tolist())

# Preserve all seven decimal places. Integer second differences concentrate near
# zero even on ramps. Use zero runs and unsigned base-128 integers for offline JS.
def encode(trace):
    import base64
    stream=bytearray()
    def put(n):
        while n>=128:
            stream.append(128 | (n & 127))
            n >>= 7
        stream.append(n)
    prev=slope=zeros=0
    for x in trace:
        sample=round(x*10000000)
        diff=sample-prev
        a=diff-slope
        prev,slope=sample,diff
        if not a:
            zeros+=1
            continue
        if zeros:put(0);put(zeros);zeros=0
        put(2*a if a>0 else -2*a-1)
    if zeros:put(0);put(zeros)
    return base64.b64encode(stream).decode('ascii')

decoder="""(d=>{
  function unpack(encoded){
    const bytes=atob(encoded),values=[];
    let i=0,slope=0,value=0;
    function get(){
      let total=0,mul=1,b;
      do{
        if(i>=bytes.length)throw Error('Incomplete SPICE trace');
        b=bytes.charCodeAt(i++);
        total+=(b%128)*mul;
        mul*=128;
      }while(b>=128);
      return total;
    }
    while(i<bytes.length){
      const a=get(),count=a===0?get():1;
      slope+=a%2?-(a+1)/2:a/2;
      for(let n=0;n<count;n++)values.push((value+=slope)/10000000);
    }
    if(values.length!==d.n+1)throw Error('SPICE trace length mismatch');
    return values;
  }
  for(const run of Object.values(d.runs))run.y=run.y.map(unpack);
  window.spiceRuns=window.spiceRuns||{};
  window.spiceRuns[d.key]=d;
})"""

def export(key,data):
    data['key']=key
    for run in data['runs'].values():
        run['y']=[encode(trace) for trace in run['y']]
    encoded=json.dumps(data,ensure_ascii=False,separators=(',',':'))
    (assets/(key+'.js')).write_text(decoder+'('+encoded+');\n',encoding='utf8',newline='\n')

def build(exe,keys):
    ver=subprocess.check_output([exe,'-v']).decode(errors='replace')
    assert 'ngspice-47' in ver, ver[:128]
    assets.mkdir(exist_ok=True,parents=True)
    for key in keys:
        stop,unit,n,cursor,controls,signals,ref,test,_=cases[key]
        data=dict(stop=stop,unit=unit,n=n,cursor=round(cursor*n/stop),controls=controls,signals=signals,ref=ref,test=test,runs={})
        manifest=[]
        for seq in itertools.product(*[range(len(p[2])) for p in controls]):
            run,check=solve(exe,key,seq,1)
            if list(seq)==ref:
                fine,detail=solve(exe,key,seq,2)
                err=np.max(abs(np.array(run['y'])-fine['y']),axis=1)
                print(key,'grid diff',err,'raw range',np.round(check['low'],5),np.round(check['high'],5),flush=True)
                check.update(gridDelta=err.tolist(),fine=detail)
            data['runs'][run['id']]=run
            manifest.append(check)
        (archive/'runs'/key/'results.json').write_text(json.dumps(manifest,indent=2))
        export(key,data)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--exe',default=next((archive/'tools').rglob('ngspice_con.exe'),shutil.which('ngspice')))
    parser.add_argument('keys',nargs='*')
    a=parser.parse_args()
    build(Path(a.exe).resolve(),a.keys or cases)
