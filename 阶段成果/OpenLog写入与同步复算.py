"""OpenLog写入与同步复算。仅模拟接口，未接硬件。"""
sources=[('资料归档/机器人硬件番外/逐版原件/sparkfun/OpenLog_Artemis/f9c8e66b7da6/Firmware/OpenLog_Artemis/OpenLog_Artemis.ino', '3ea5a5bc39652d9a77369f0b43d635800dc61f408e4609066522c28059c3d44d', 'https://raw.githubusercontent.com/sparkfun/OpenLog_Artemis/f9c8e66b7da6f27a4bf9be55016c5b9231b9fb22/Firmware/OpenLog_Artemis/OpenLog_Artemis.ino')]
cpp=True
unit='#include <cstdint>\n#include <cassert>\n#include <cstdio>\n#include <cstring>\nstruct {bool enableTerminalOutput,outputSerial,logData,printDebugMessages,frequentFileAccessTimestamps;} settings;\nstruct {bool serialOutput,microSD;} online;\nstruct File {\n unsigned limit,writes,syncs;\n bool ok;\n char staged[64],saved[64];\n unsigned write(const char *src,unsigned n){\n  ++writes; if(n>limit)n=limit;\n  memcpy(staged,src,n);staged[n]=0;return n;\n }\n bool sync(){++syncs;if(ok)strcpy(saved,staged);return ok;}\n} sensorDataFile;\nstruct {void print(const char*){}} Serial1;\nunsigned now,lastDataLogSyncTime,terminal,warning;\nchar sdOutputData[64];\nvoid getData(char*p,unsigned n){snprintf(p,n,"42,12,-3\\r\\n");}\nvoid SerialPrint(const char*p){assert(!strcmp(p,"42,12,-3\\r\\n"));terminal++;}\n#define SerialPrintf3(...) (++warning)\n#define digitalWrite(...) ((void)0)\n#define updateDataFileAccess(...) ((void)0)\nunsigned rtcMillis(){return now;}\nvoid once(){\nLOGIC\n}\nint main(){\n for(int i=0;i<5;i++){\n  sensorDataFile={};terminal=warning=0;lastDataLogSyncTime=1000;\n  settings={true,false,i!=0,true,false};online={false,true};\n  now=i==1?1500:1501;\n  sensorDataFile.limit=i==2?4:10;\n  sensorDataFile.ok=i!=3;\n  once();\n  auto &f=sensorDataFile;\n  assert(terminal==1 && strlen(sdOutputData)==10);\n  assert(f.writes==(i!=0) && f.syncs==(i>1) && warning==(i==2));\n  assert(strlen(f.saved)==(i==2?4:i>=4?10:0));\n  printf("case=%d terminal=%u written=%u sync=%u saved=%u last=%u\\n",i,terminal,(unsigned)strlen(f.staged),f.syncs,(unsigned)strlen(f.saved),lastDataLogSyncTime);\n  if(i==3){\n    now=1502;once();assert(f.syncs==1 && lastDataLogSyncTime==1501);\n    printf("retry at 1502: writes=%u sync=%u\\n",f.writes,f.syncs);\n  }\n }\n puts("PASS");\n}\n'

import argparse, hashlib, os, shutil, subprocess, tempfile, urllib.request
from pathlib import Path
parser=argparse.ArgumentParser()
parser.add_argument('--cc',default='g++' if cpp else 'gcc')
parser.add_argument('--src',type=Path,help='原文件所在文件夹')
parser.add_argument('--fetch',action='store_true',help='从指定提交读取源码')
args=parser.parse_args()
lines=[]
for rel,digest,url in sources:
    f=args.src/Path(rel).name if args.src else Path(__file__).resolve().parent.parent/rel
    raw=urllib.request.urlopen(url,timeout=30).read() if args.fetch else f.read_bytes()
    raw=raw.replace(b'\r\n',b'\n')
    if hashlib.sha256(raw).hexdigest()!=digest:
        raise ValueError('源码校验失败 '+url)
    lines.append(raw.decode('utf8').splitlines())
def insert(marker,k,a,b,suffix=''):
    global unit
    unit=unit.replace('\n'+marker+'\n','\n'+'\n'.join(lines[k][a-1:b])+suffix+'\n')
if cpp:
    insert('LOGIC',0,769,799,'\n}')
else:
    insert('GET_SIZE',0,1425,1460)
    insert('CALLBACK',1,1131,1188)
    insert('START',1,393,449)
cc=shutil.which(args.cc)
if not cc:
    raise SystemExit('请用--cc指定编译器路径')
env=os.environ.copy()
env['PATH']=str(Path(cc).resolve().parent)+os.pathsep+env['PATH']
with tempfile.TemporaryDirectory() as folder:
    src=Path(folder)/('unit.cpp' if cpp else 'unit.c')
    exe=Path(folder)/'test.exe'
    src.write_text(unit,encoding='utf8')
    subprocess.run([cc,'-std=c++17' if cpp else '-std=c11','-O2',str(src),'-o',str(exe)],check=True,env=env)
    subprocess.run([str(exe)],check=True,env=env)
