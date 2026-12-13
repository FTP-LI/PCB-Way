"""在本机完整资料库核对同版物料、SPI原函数、固件和原始文件摘要。"""
from pathlib import Path
import hashlib,json,re,subprocess,struct,tempfile,sys,csv
root=Path(__file__).resolve().parent.parent
rd=root/'资料归档/机器人硬件番外/民用无人机与机器人项目调研'
wr=rd/'三项复核'
ks=['micromouse','ms-software','open_robot_actuator_hardware','master-board','udriver_firmware','open32drone']
def read(p):return p.read_text(encoding='utf-8-sig')
def check(cond,msg):
 if not cond:raise ValueError(msg)
def sha(data):return hashlib.sha256(data).hexdigest()
for f,item in json.loads(read(root/'阶段成果/三项工程证据.json'))['原件'].items():
 check(sha((rd/f).read_bytes())==item['SHA256'],f)

def ns(p,key):return re.findall(r'^\t\('+key+r'\b.*?^\t\)$',read(p),flags=re.M|re.S)
def props(s):return dict(re.findall(r'\(property "([^"]+)" "([^"]*)"',s))
def bom(d):
 p=d/'electronics/ms-pcb.kicad_sch';pcb=p.with_suffix('.kicad_pcb')
 sch={};land={}
 for s in ns(p,'symbol'):
  v=props(s);ref=v['Reference']
  if ref.startswith('#') or '(in_bom no)' in s:continue
  sch[ref]=(v['Value'],v['Footprint'],'DNP' if '(dnp yes)' in s else 'BOM')
 for s in ns(pcb,'footprint'):
  v=props(s)
  land[v.get('Reference')]=(v.get('Value'),s.split('"')[1],'DNP' if ' dnp)' in s else 'BOM')
 return sch,land
d0=wr/ks[0]/'pcb-v1.1.0';d1=rd/ks[0]
s0,p0=bom(d0);s1,p1=bom(d1)
import csv,io
old={t[0]:(t[1],t[3])for t in list(csv.reader(read(d1/'electronics/exports/algernon-v1.0.0-bom.csv').replace('\t','').splitlines()))[1:]}

check(len(s0)==len(s1)==35,'BOM')
for sch,pcb in ((s0,p0),(s1,p1)):
 check(all(pcb[k][1:]==v[1:]for k,v in sch.items()),'封装与装配属性')
 check({k for k,v in sch.items()if pcb[k]!=v}==({'D3','D4'}if sch is s0 else set()),'灯位名称')
check([r for r in s0 if s0[r]!=s1[r]]==['R4'],'R4')
print('主分支35项与PCB一致，标签的D3、D4名称相差LED_前缀。标签及主分支R4分别为',s0['R4'][0],s1['R4'][0])
def src(i,name,lo,hi):
 f,=[p for p in (rd/ks[i]).rglob(name) if 'source' not in p.parts]
 return '\n'.join(read(f).splitlines()[lo-1:hi])+'\n'
master=src(3,'spi_quad_packet.h',1,120)
drive=src(4,'spiapi.h',1,230)
for key in ('SPI_COMMAND_POS_1','SPI_COMMAND_POS_2','SPI_COMMAND_IQ_1','SPI_COMMAND_IQ_2','SPI_COMMAND_KP_1','SPI_COMMAND_KD_1','SPI_TOTAL_LEN','SPI_TOTAL_CRC','SPI_TOTAL_INDEX'):
 def get(s):return int(re.search(r'#define\s+'+key+r'\s+(\d+)',s).group(1))
 check(get(master)==get(drive),key)
# 校验实际收包路径的高字节先行。用主机定宽无符号整数代替C28x的寄存器。
code="""using uint32_t=unsigned int;using uint16_t=unsigned short;using uint8_t=unsigned char;
namespace master{
"""+src(3,'quad_crc.c',3,81)+"""
}
namespace driver{
"""+src(4,'spiapi.h',20,86)+src(4,'spiapi.h',253,254)+src(4,'spiapi.h',271,274)+"""
}
int main(){
uint8_t b[34]={}; b[14]=5;b[16]=0xfe;b[17]=0;
uint32_t c=master::CRC_compute(b,30);
for(int j=0;j<4;++j)b[30+j]=c>>(24-8*j);
if(c!=0x0e0a4310)return 1;
for(int i=-1;i<272;++i){
 if(i>=0)b[i/8]^=1<<(i%8);
 uint32_t rx=0xffffffff;
 for(int j=0;j<34;j+=2)driver::updateCRC(&rx,(b[j]<<8)|b[j+1]);
 if((rx==0)!=(i==-1))return 2;
 if(i>=0)b[i/8]^=1<<(i%8);
}
return 0;}
"""
zig=rd/'专篇编排/工具/ziglang/zig.exe'
cc=sys.argv[1:] or ([str(zig),'c++','-nostdlib++','-fno-exceptions'] if zig.exists() else ['g++'])
with tempfile.TemporaryDirectory()as tmp:
 p=Path(tmp)/'spi.cpp';p.write_text(code,encoding='utf8')
 exe=p.with_suffix('.exe')
 subprocess.run(cc+['-std=c++17','-O1',str(p),'-o',str(exe)],check=True,cwd=tmp)
 subprocess.run([str(exe)],check=True,cwd=tmp)
print('主板与驱动板CRC回放通过。原帧接收余数0，272个单比特翻转均检出。')
bld=wr/'构建/首次'

import struct
fw=rd/ks[-1]/'firmware';rel=rd/ks[-1]/'releases/open32drone'
dig=hashlib.sha256()
for f in sorted(fw.iterdir(),key=lambda q:q.name):
 if not f.is_file() or f.name=='source_identity.h':continue
 dig.update(f.name.encode()+b'\0'+f.read_bytes()+b'\0')
sid=dig.hexdigest()
check(sid in read(fw/'source_identity.h'),'源码标识')
app=next(rel.glob('*-app.bin')).read_bytes();full=next(rel.glob('*-full.bin')).read_bytes()
new=(bld/'firmware.ino.bin').read_bytes()
def csum(b):return hashlib.sha256(b).hexdigest()
for f in [app,full]:check(csum(f) in read(rel/'SHA256SUMS'),'发布清单')
def comp(x):
 return (len(x),csum(x),x.find(sid.encode()),x[48:80].split(b'\x00')[0],x[80:112].split(b'\x00')[0],x[112:144],x[144:176].split(b'\x00')[0])
def partsBin(x):
 o=24;out=[]
 for _ in range(x[1]):
  addr,n=struct.unpack_from('<II',x,o);o+=8;out.append((hex(addr),o,n));o+=n
 return out
def ranges(x,y):
 chunks=[]
 for j,(u,v) in enumerate(zip(x,y)):
  if u==v:continue
  if chunks and chunks[-1][-1]==j:chunks[-1][1]=j+1
  else:chunks.append([j,j+1])
 return chunks
delta=ranges(app,new)

check(full[65536:65536+len(app)]==app,'完整镜像中的应用')
check(all(sid.encode()in b for b in (app,new,full)),'嵌入标识')
for f in (wr/'构建').glob('*/firmware.ino.bin'):
 b=f.read_bytes()
 print(f.parent.name,len(b),csum(b),'共同长度内不同字节',sum(x!=y for x,y in zip(app,b)),'长度差',len(b)-len(app))

r=(wr/'构建/元数据对照/firmware.ino.bin').read_bytes()
check(len(r)==len(app)==1157200 and ranges(app,r)==[[176,208],[1157167,1157200]],'两段镜像差异')
check(hashlib.sha256((wr/'构建/元数据对照/firmware.ino.elf').read_bytes()).digest()==r[176:208],'本机ELF摘要')
for b in (app,r):
 check(b[-32:]==hashlib.sha256(b[:-32]).digest(),'整段摘要')
 crc=0xef
 for addr,o,n in partsBin(b):
  for x in b[o:o+n]:crc^=x
 check(crc==b[-33],'异或校验')
print('两段差异合计65字节，ELF摘要与两份镜像校验通过。')
d=wr/'构建/Algernon'
check(hashlib.sha256((d/'firmware.elf').read_bytes()).digest()==(d/'firmware.bin').read_bytes()[176:208],'Algernon链接产物')
print('Algernon应用与本机ELF一致。')

import zipfile
osh=wr/'Open32Drone-立创'

def netlist():
 lines=zipfile.ZipFile(osh/'PCB.epro2').read('PCB.epru').decode().splitlines()
 refs={};pads={}
 for i,t in enumerate(lines,1):
  if not t.startswith(('{"type":"ATTR"','{"type":"PAD_NET"')):continue
  k,v=t.split('||',1);
  if not v.startswith('{'):continue
  v=json.loads(v[:-1]);k=json.loads(k)
  if k['type']=='ATTR' and v.get('key')=='Designator':refs[v['parentId']]=v['value']
  if k['type']=='PAD_NET':
   _,id,pin,idx=json.loads(k['id']);pads.setdefault(id,{})[pin]=v['padNet']
 return {refs[id]:d for id,d in pads.items() if id in refs}

n=netlist()
check(n['BAT']['2']==n['SW']['1']=='VBAT' and n['SW']['2']==n['R10']['2']=='VBAT_SW','开关')
check(n['R10']['1']==n['R11']['2']==n['C5']['2']==n['U1']['1']==n['U4']['8']=='1_MISO_ADC','采样网')
check(n['C5']['1']==n['R11']['1']=='GND','接地')
check(n['R12']['1']=='3V3' and n['R12']['2']==n['R13']['1']==n['U4']['2'] and n['R13']['2']=='5V0','模块电源互选')
check(full[0x8000:0x8c00]==(wr/'构建/元数据对照/firmware.ino.partitions.bin').read_bytes(),'分区')
print('Open32Drone分压、共享焊盘、供电选件和分区核验通过。')

for i,tag,path,count in [(3,'v1.0.7','firmware/',36),(5,'v1.0','firmware/',32),(5,'v1.0','releases/open32drone/',7)]:
 k=ks[i]
 current={entry['path']:entry['sha'] for entry in json.loads(read(rd/k/'tree.json'))['tree'] if entry['type']=='blob' and entry['path'].startswith(path)}
 tagged={line.split('\t')[1]:line.split()[2] for line in read(wr/(k+'-'+tag+'.txt')).splitlines() if line.split('\t')[1].startswith(path)}
 check(current==tagged and len(current)==count,k+path)
 print(k,tag,path,len(current),'个Git对象匹配')
config=next(t for t in json.loads(read(rd/ks[4]/'tree.json'))['tree'] if t['path']=='firmware/config_f28069m_drv8305')
check(config['type']=='commit' and config['sha']=='8ab4879222142fd232037e8d2e30d248ecb7b674','配置子模块')
with (root/'阶段成果/Algernon同版原理图与PCB物料核对.csv').open(encoding='utf-8-sig',newline='') as f:
 rows=list(csv.reader(f))[1:]
 check(len(rows)==35 and {a[0] for a in rows}==set(s1),'物料范围')
 for ref,sch,pcb,pkg,sch0,pcb0,*tail in rows:
  check((sch,pcb,pkg,sch0,pcb0)==(s1[ref][0],p1[ref][0],s1[ref][1],s0[ref][0],p0[ref][0]),ref)
print('跨仓配置指针和物料表验证通过。')
