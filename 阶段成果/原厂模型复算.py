"""Reproduce fixed TI reference tests with the original model archives and ngspice 47."""
from pathlib import Path
import argparse,hashlib,zipfile,subprocess,base64,shutil,json
import numpy as np
root=Path(__file__).resolve().parents[1]
sp=root/'资料归档/SPICE实验'
live=sp/'实时仿真'
archives={
 'snvm690b':'9d562433338553735fa1f73d89e3be09922afebb3c6ee4290a6677cc61d1c252',
 'sbombe4':'9076581fe4e24655997c421fdd4fc691f275a3644a6f0a0043cc18b2796c5586',
 'sbombg4':'4458d527db90f8c955a2f4d133cfbeff15b9530c14605a6d9678e8ddc1382d24',
}
def digest(data):return hashlib.sha256(data).hexdigest()
def offline():
 data=(live/'wasm.tgz').read_bytes()
 if digest(data)!='fdf6c2e257a4c9104b8df0bea35349fa18c13734b8cbbcf960f1c428d0664ca3':raise ValueError('Unexpected npm archive')
 (live/'本机引擎.js').write_text('window.spiceBinary="'+base64.b64encode(data).decode()+'";',encoding='ascii')
def run(key,exe):
 path=live/(key+'.zip')
 if digest(path.read_bytes())!=archives[key]:raise ValueError(path)
 with zipfile.ZipFile(path) as z:
  model=z.read(next(k for k in z.namelist() if k.lower().endswith('.lib')))
 dst=live/('t2' if key=='snvm690b' else key)
 dst.mkdir(parents=True,exist_ok=True)
 (dst/'.spiceinit').write_bytes(b'set ngbehavior=psa\n')
 if key=='snvm690b':
  (dst/'ascii.lib').write_bytes(model.replace(b'\xa0',b' '))
  deck="""LMR16006X PIP passive network
.include ascii.lib
Vin in 0 24
R3 in shdn 10k
XU cb 0 fb shdn in sw LMR16006X_TRANS SS=1
Cb cb sw 100n
Bfree 0 sw I=max(0,(-v(sw)-0.35)/0.12)
Csw sw 0 120p
.model ds d(Is=1u N=1.1 Rs=.08 Cjo=90p)
L1 sw ll 22u
Rd ll out 0.1
Rtop out fb 28k
Rbot fb 0 8.45k
Resr out mid 5m
Cout mid 0 30.1u
.ic v(out)=3.3 v(mid)=3.3 v(fb)=0.765
Rload out 0 16.5
Iload out 0 PWL(0 0 150u 0 151u .2 280u .2 281u 0)
.options method=gear reltol=.001 itl4=100
.control
set wr_singlescale
set wr_vecnames
tran 20n 420u
wrdata wave.dat v(out) i(L1) v(sw) v(fb)
quit
.endc
.end
"""
 else:
  (dst/'part.lib').write_bytes(model)
  deck="""INA240A2 phase-A test
.include part.lib
Vrail vcc 0 3.3
Vcm low 0 12
Vdiff pos low PWL(0 0 5u 0 5.5u 6m 20u 6m 20.5u 0 35u 0)
XU5 amp pos low vcc 0 vcc 0 INA240A2
R35 amp pin 100
C29 pin 0 4.7n
.control
set wr_singlescale
set wr_vecnames
tran 5n 35u
wrdata wave.dat v(amp) v(pin)
quit
.endc
.end
"""
  if key=='sbombe4':deck=deck.replace('INA240A2','INA240A1').replace('phase-A','3A capacitor current')
 (dst/'bench.cir').write_bytes(deck.encode('ascii'))
 (dst/'wave.dat').unlink(missing_ok=True)
 subprocess.run([exe,'-b','-o','run.log','bench.cir'],cwd=dst,check=True,capture_output=True,timeout=480)
 out=dst/'wave.dat'
 a=np.loadtxt(out,skiprows=1)
 assert np.isfinite(a).all() and abs(a[-1,0]-(420e-6 if key=='snvm690b' else 35e-6))<1e-10
 if key=='snvm690b':
  low=min(a[(a[:,0]>=150e-6)&(a[:,0]<280e-6),1])
  high=max(a[a[:,0]>=280e-6,1])
  assert 3.25<low<3.28 and 3.31<high<3.35
  print(key,low,high)
 else:
  v=a[np.argmin(abs(a[:,0]-18e-6)),1]
  assert abs(v-(1.77 if key=='sbombe4' else 1.95))<.002
  print(key,v)
 print(digest(out.read_bytes()),len(a))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('--exe',default=next((sp/'tools').rglob('ngspice_con.exe'),shutil.which('ngspice')))
 p.add_argument('--offline',action='store_true')
 options=p.parse_args()
 if options.offline:offline()
 else:
  for key in archives:run(key,Path(options.exe).resolve())
