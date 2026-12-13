"""Unpack the three published LTspice schematics. Test the feedback without re-exporting."""
import json,zipfile,runpy,argparse,subprocess
from pathlib import Path
import numpy as np
base=Path(__file__).resolve().parent
lib=runpy.run_path(str(base/'LTspice与ngspice实机对照.py'))
parser=argparse.ArgumentParser()
parser.add_argument('--source',choices=['offline','pages'],default='offline')
parser.add_argument('--lt',type=Path,default=lib['findlt']())
parser.add_argument('--ng',type=Path,default=next((lib['sp']/'tools').rglob('ngspice_con.exe'),None))
args=parser.parse_args()
report={}
for k,actual,changed,count,end,sig,drive,lo,hi in [
 ('regulation','cval=14u','cval=30.1u',1176,.00042,'v(out)','v(duty)',.00015,.00028),
 ('exchange','capval=1 ','capval=0.5 ',1000,.5,'i(lwire)','v(sw)',.025,.05),
 ('dq','lph=80u','lph=100u',1152,.012,'i(lq)','v(q)',.001,.003)]:
 folder=lib['sw']/args.source/k
 work=lib['out']/'feedback'/args.source/k
 work.mkdir(exist_ok=True,parents=True)
 with zipfile.ZipFile(folder/(k+'.zip')) as z:
  for name in [k+'.asc',k+'-memory.inc',k+'.plt',k+'.cir','ng.cir']:
   (work/name).write_bytes(z.read(name))
  assert z.read(k+'.cir')==(folder/'converted.cir').read_bytes()
  assert z.read('ng.cir')==(folder/'ng.cir').read_bytes()
 grid=np.arange(1,count+1)*end/count
 window=(grid>=lo-1e-12)&(grid<hi-1e-12)
 stim=work/(k+'.asc')
 lines=stim.read_text()
 deck=(work/'ng.cir').read_text()
 record={};report[k]=record
 def sample(file):
  data,log=lib['desktop'](args.lt,work,file)
  assert abs(data['time'][-1]-end)<1e-9 and 'probe1:' in log
  return np.array([np.interp(grid,data['time'],data[c]) for c in (sig,drive)])
 bare=sample(k+'.cir')
 for tag,a,b in [('lag1',actual,actual),('lag0','lag=1','lag=0'),('plant',actual,changed)]:
  assert lines.count(a)==1 and deck.count(a)==1
  name=tag+'.asc'
  (work/name).write_text(lines.replace(a,b),encoding='ascii')
  result=sample(name)
  (work/'variant.cir').write_text(deck.replace(a,b),encoding='ascii')
  (work/'wave.dat').unlink(missing_ok=True)
  subprocess.run([args.ng,'-n','-b','-o','test.log','variant.cir'],cwd=work,timeout=50,check=True,capture_output=True)
  wave=np.loadtxt(work/'wave.dat',skiprows=1)
  assert abs(wave[-1,0]-end)<1e-9
  cols={'regulation':[1,3],'exchange':[3,4],'dq':[2,4]}[k]
  ng=np.array([np.interp(grid,wave[:,0],wave[:,j]) for j in cols])
  diff=np.max(abs(ng-result),axis=1)
  assert np.all(diff<.003),(k,tag,diff)
  if tag=='lag1':assert np.max(abs(bare-result))<.001
  change=float(np.max(abs(bare[1]-result[1])))
  if tag!='lag1':assert change>.005,(k,tag,change)
  val=result[0,window]
  record[tag]=dict(minimum=float(min(val)),maximum=float(max(val)),drive_change=change,solver_delta=diff.tolist())
  print(k,tag,round(min(val),6),round(max(val),6),round(change,6),diff,flush=True)
(lib['out']/'feedback'/args.source/'metrics.json').write_text(json.dumps(report,indent=2))
