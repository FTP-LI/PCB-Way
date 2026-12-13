"""Compare PCB-Way exported LTspice transient traces with ngspice, using both native solvers."""
import argparse,hashlib,json,math,os,re,subprocess,shutil
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[1]
sp=root/'资料归档/SPICE实验'
sw=sp/'实时仿真/软件实操'
out=sw/'实机/compare'
kit=root/'学习手册/阅读资源/SPICE/starter'
cases='divider buck regulation storage exchange kelvin phase gate bus foc dq'.split()
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def decode(data):
 if data.startswith((b'\xff\xfe',b'\xfe\xff')):return data.decode('utf-16')
 return data.decode('utf-16-le' if data[1:2]==b'\0' else 'utf-8-sig',errors='replace')
def rawfile(p):
 data=p.read_bytes()
 for encoding in ('utf-8','utf-16-le'):
  for sep in ('Binary:\n','Binary:\r\n'):
   marker=sep.encode(encoding)
   if marker in data:head,raw=data.split(marker,1);break
  else:continue
  break
 else:raise ValueError('Unrecognized header: '+str(p))
 text=decode(head).lower().replace('\r','')
 n=int(re.search(r'no\. points:\s*(\d+)',text)[1])
 width=int(re.search(r'no\. variables:\s*(\d+)',text)[1])
 names=[line.split()[1] for line in text.split('variables:\n')[-1].splitlines() if line.strip() and line.strip()[0].isdigit()]
 flags=re.search('flags:([^\n]+)',text)[1]
 if len(names)!=width:raise ValueError((names,text[:700]))
 fmt=['<c16']*width if 'complex' in flags else ['<f8']+['<f4' if len(raw)==n*(4*width+4) else '<f8']*(width-1)
 if 'fastaccess' in flags:
  idx=0;v={}
  for name,ty in zip(names,fmt):
   v[name]=np.frombuffer(raw,ty,count=n,offset=idx)
   idx+=n*np.dtype(ty).itemsize
  assert idx==len(raw)
 else:
  row=np.dtype(list(zip(names,fmt)))
  assert len(raw)==n*row.itemsize,(len(raw),n,width,text[:480])
  a=np.frombuffer(raw,row,count=n)
  v={name:a[name] for name in names}
 v[names[0]]=np.abs(v[names[0]])
 assert all(np.isfinite(col).all() for col in v.values())
 return v

def findlt():
 paths=[Path(os.getenv(env,'.'))/s/'LTspice.exe' for env,s in [('LOCALAPPDATA','Programs/ADI/LTspice'),('ProgramFiles','ADI/LTspice')]]
 return next((p for p in paths if p.is_file()),None)
def desktop(app,cwd,name):
 f=cwd/name
 for ext in ('.raw','.log'):f.with_suffix(ext).unlink(missing_ok=True)
 result=subprocess.run([app,'-b',name],cwd=cwd,capture_output=True,timeout=50)
 log=f.with_suffix('.log')
 if result.returncode or not f.with_suffix('.raw').is_file():
  raise RuntimeError((result.returncode,decode(log.read_bytes())[-600:] if log.exists() else result.stdout[:110]))
 return rawfile(f.with_suffix('.raw')),decode(log.read_bytes())

def run_case(k,args):
 source=sw/args.source/k
 dst=out/k;dst.mkdir(parents=True,exist_ok=True)
 shutil.copyfile(source/'converted.cir',dst/(k+'.cir'))
 shutil.copyfile(source/'ng.cir',dst/'ng.cir')
 deck=(dst/(k+'.cir')).read_text()
 expr=re.findall(r'\.meas TRAN probe\d+ FIND (\S+) AT=(\S+)',deck)
 t=float(expr[0][1]);assert all(float(m[1])==t for m in expr)
 (dst/'wave.dat').unlink(missing_ok=True)
 subprocess.run([args.ng,'-n','-b','-o','ng.log','ng.cir'],cwd=dst,timeout=30,capture_output=True,check=True)
 ref=np.loadtxt(dst/'wave.dat',skiprows=1)
 assert np.isfinite(ref).all() and ref.shape[1]==len(expr)+1
 trace,log=desktop(args.lt,dst,k+'.cir')
 tm=trace['time']
 assert abs(tm[-1]-ref[-1,0])<1e-7*ref[-1,0] and np.all(np.diff(tm)>=0)
 end=ref[-1,0];n=round(end/(4*seconds(deck.split('.tran ')[1].split()[0])))
 assert 10<n<10000
 grid=np.linspace(0,end,n+1)[1:]  # UIC may output a zero placeholder in LTspice only
 assert ref[0,0]<=grid[0] and tm[0]<=grid[0]
 rows=[]
 for j,(sig,_) in enumerate(expr,1):
  values=trace[sig.lower()]
  x=np.interp(grid,tm,values)
  y=np.interp(grid,ref[:,0],ref[:,j])
  ltval=float(np.interp(t,tm,values));ngval=float(np.interp(t,ref[:,0],ref[:,j]))
  d=np.abs(x-y)
  m=re.search(r'(?im)^probe'+str(j)+r'\s*[:=].*?([-+]?(?:\d*\.)?\d+(?:e[+-]?\d+)?)\s+(?:at|from)\s*=?',log)
  if not m:raise ValueError(log[-750:])
  measured=float(m[1])
  if d.max()>=.001 or abs(measured-ngval)>=.001:raise ValueError((k,sig,'tolerance exceeded',max(d),measured,ngval))
  rows.append(dict(node=sig,lt=ltval,meas=measured,ng=ngval,cursor_error=abs(measured-ngval),peak_error=float(d.max()),peak_at=float(grid[d.argmax()]),rms=float(np.sqrt(np.mean(d*d)))))
 result=dict(key=k,inputs=deck.splitlines()[1],cursor=t,end=end,grid_count=n,lt_rows=len(tm),ng_rows=len(ref),channels=rows,sha256={p.name:digest(p) for p in [dst/(k+'.cir'),dst/'ng.cir',dst/(k+'.raw'),dst/'wave.dat']})
 print(k,len(tm),[(a["node"],f"{a['cursor_error']:.2g}",f"{a['peak_error']:.2g}")for a in rows],flush=True)
 return result

def seconds(s):
 return float(s[:-1])*{'m':1e-3,'u':1e-6,'n':1e-9}[s[-1]]
def run_intro(args):
 dest=out/'intro';dest.mkdir(exist_ok=True,parents=True)
 reference={};results={}
 for c in [270,370,740]:
  work=dest/str(c);work.mkdir(exist_ok=True)
  for mode in ['divider','ac']:
   name=mode+'-ng.cir'
   (work/name).write_bytes((kit/name).read_bytes().replace(b'270p',str(c).encode()+b'p'))
   subprocess.run([args.ng,'-n','-b','-o',mode+'.log',name],cwd=work,check=True,timeout=30,capture_output=True)
  a=np.loadtxt(work/'wave.dat',skiprows=1)
  reference[c]=np.interp([4e-7,2e-6],a[:,0],a[:,2])
 a=np.loadtxt(dest/'270/response.dat',skiprows=1)
 for name in ['divider-lt.asc','divider-lt.cir','ac-lt.cir','sweep-lt.cir']:
  path=dest/('schematic' if name.endswith('.asc') else 'plain')
  path.mkdir(exist_ok=True)
  shutil.copyfile(kit/name,path/name)
  data,log=desktop(args.lt,path,name)
  if 'frequency' in data:
   freq=data['frequency'];db=20*np.log10(abs(11*data['v(pin)']/data['v(bus)']))
   fc=np.interp(-10*math.log10(2),db[::-1],freq[::-1]);fcng=np.interp(-10*math.log10(2),a[::-1,1],a[::-1,0])
   assert abs(fc-fcng)<1 and abs(freq[0]-1e3)<.1 and abs(freq[-1]-1e8)<1
   comparison=dict(points=len(freq),fc=fc,fcng=fcng,delta_db=float(max(abs(np.interp(a[:,0],freq,db)-a[:,1]))))
  else:
   tm=data['time'];idx=np.where(np.diff(tm)<0)[0]+1
   groups=np.split(np.arange(len(tm)),idx)
   sizes=[270,370,740] if 'sweep' in name else [270]
   assert len(groups)==len(sizes),(name,len(groups))
   comparison=[]
   for c,ix in zip(sizes,groups):
    ts=tm[ix];v=data['v(pin)'][ix];assert ts[-1]>=1.99999e-6
    sampled=np.interp([4e-7,2e-6],ts,v)
    assert np.max(abs(sampled-reference[c]))<.001
    comparison.append(dict(cap=c,rows=len(ix),lt=sampled.tolist(),ng=reference[c].tolist()))
  results[name]=comparison
  print(name,comparison,flush=True)
 (out/'intro.json').write_text(json.dumps(results,indent=2),encoding='utf8')

def main():
 parser=argparse.ArgumentParser()
 parser.add_argument('--lt',type=Path,default=findlt())
 parser.add_argument('--ng',type=Path,default=next((sp/'tools').rglob('ngspice_con.exe'),None))
 parser.add_argument('--source',choices=['offline','pages'],default='offline')
 args=parser.parse_args()
 if not args.lt or not args.ng:parser.error('Specify --lt and --ng')
 run_intro(args)
 records=[]
 for k in cases:
  try:records.append(run_case(k,args))
  except Exception as e:print('ERROR',k,str(e)[:400],flush=True)
 if len(records)!=len(cases):raise RuntimeError('Comparison incomplete')
 (out/'results.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':main()
