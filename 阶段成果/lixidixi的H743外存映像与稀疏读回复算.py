"""核对lixidixi的H743IIT6_SDRAMT原包，重放测试循环。仅用标准库和GCC。"""
import sys, argparse, hashlib, os, shutil, struct, subprocess, tempfile
from pathlib import Path

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--src',type=Path,default=Path(__file__).resolve().parent.parent/'资料归档/立创工程补读/lixidixi/H743IIT6_PORT2/H743IIT6_PORT2/H743IIT6_SDRAMT')
parser.add_argument('--cc',default='gcc')
parser.add_argument('--arm',action='store_true',help='同时执行原包Thumb函数，需pyelftools和unicorn')
args=parser.parse_args()
if not __debug__:raise SystemExit('请保留断言')
expected={
    "Core/Src/main.c": "22931f07e327e2655991d8f352bba8db3e902c11d6e6ec335cef7b0468efed9c",
    "Core/Src/fmc.c": "0b04beb410cbee8550c31e63d9b38bd6dbd95b30010f1c45273e0fec5f40b027",
    "Core/Inc/fmc.h": "5e27b2a02f5f0b97339feca02ae923a67752daef11252230dd3a0973d01c5084",
    "MDK-ARM/H743IIT6_SDRAMT/H743IIT6_SDRAMT.axf": "32263048f673e8e5c5bb5b3e49019d63aa6ddee22a2686ba9737d8d0c6cbcbfe",
    "MDK-ARM/H743IIT6_SDRAMT/H743IIT6_SDRAMT.hex": "314c4dc1b4bdd9754528145244a9b7045d0fb3084517068b03ad0b1f1b379ff9",
    "MDK-ARM/H743IIT6_SDRAMT/H743IIT6_SDRAMT.map": "5324d657fb69ecdca2f8964a56d093d71a90f35e37bea1e040d713749c4b8b78",
    "H743IIT6_SDRAMT.ioc": "ba647f066e08561e8022bfc4900034941c4f042f20cbed4fb10725537e5d1385",
    "Core/Inc/stm32h7xx_hal_conf.h": "a300e248cb3fea2fc51544cb9be201d4cf287198aebd7030193ec1a8cfee0b26"
}
for path,sha in expected.items():
    if hashlib.sha256((args.src/path).read_bytes()).hexdigest()!=sha:
        raise ValueError('文件与本次核对版本不同 '+path)
prefix=args.src/'MDK-ARM/H743IIT6_SDRAMT/H743IIT6_SDRAMT'
elf=prefix.with_suffix('.axf').read_bytes()
assert elf[:6]==b'\x7fELF\x01\x01'
start=struct.unpack_from('<I',elf,28)[0]
size,count=struct.unpack_from('<HH',elf,42)
load={}
for i in range(count):
    kind,off,va,pa,n=struct.unpack_from('<5I',elf,start+i*size)
    if kind==1 and n:
        assert off+n<=len(elf)
        for j,value in enumerate(elf[off:off+n]):
            assert pa+j not in load
            load[pa+j]=value
rom={};base=0;end=False
for line in prefix.with_suffix('.hex').read_text('ascii').splitlines():
    assert not end and line.startswith(':')
    row=bytes.fromhex(line[1:])
    assert len(row)==row[0]+5 and sum(row)%256==0
    off=int.from_bytes(row[1:3],'big')
    kind,data=row[3],row[4:-1]
    if kind==4:
        assert len(data)==2 and off==0
        base=int.from_bytes(data,'big')<<16
    elif kind==0:
        for j,x in enumerate(data):
            assert base+off+j not in rom
            rom[base+off+j]=x
    elif kind==1:
        assert not data and off==0
        end=True
    elif kind==5:
        assert len(data)==4 and off==0
        print('HEX entry',data.hex())
    else:raise ValueError(kind)
diff=sum(load.get(a)!=rom.get(a) for a in load.keys()|rom.keys())
print(f'AXF={len(load)} HEX={len(rom)} {min(rom):08X}..{max(rom):08X} diff={diff}')
assert end and not diff and len(load)==15528
source=(args.src/'Core/Src/main.c').read_bytes().decode('gbk').splitlines()
fn='\n'.join(source[65:87])
# Replace only the two absolute accesses. Keep the loop and comparison intact.
write='*(__IO uint32_t*)(SDRAM_BANK_ADDR+i)=temp;'
read='temp=*(__IO uint32_t*)(SDRAM_BANK_ADDR+i);'
assert fn.count(write)==fn.count(read)==1
fn=fn.replace(write,'store(i,temp);').replace(read,'temp=fetch(i);')
pre=r"""
#include <stdio.h>
#include <stdint.h>
#include <assert.h>
#include <string.h>
#define __IO volatile
static uint32_t slots[2048],mode,wr,rd,lines,last,bad;
static void store(uint32_t off,uint32_t x){
    assert(off==wr*16384 && x==wr && wr<2048);
    slots[wr++]=x;
}
static uint32_t fetch(uint32_t off){
    assert(off==rd*16384 && rd<2048);
    uint32_t x=slots[rd];
    if(rd==512 && mode==1)x=513;
    if(rd==512 && mode==2)x=0;
    if(mode==3)x|=0x80000000u;
    if(x!=rd)bad++;
    rd++;
    return x;
}
static void capture(const char *fmt,int v){
    if(strstr(fmt,"Capacity")){lines++;last=v;}
}
#define printf capture
"""
post=r"""
#undef printf
int main(void){
  for(mode=0;mode<4;mode++){
    wr=rd=lines=last=bad=0;
    fsmc_sdram_test();
    assert(wr==2048 && rd==(mode==2?513:2048));
    assert(lines==(mode==2?512:2048) && last==(mode==2?8192:32768));
    assert(bad==(mode==3?2048:mode==0?0:1));
    printf("case=%u writes=%u reads=%u mismatches=%u lines=%u last_KB=%u\n",mode,wr,rd,bad,lines,last);
  }
}
"""
cc=shutil.which(args.cc)
if not cc:raise SystemExit('请用--cc指定GCC')
os.environ['PATH']=str(Path(cc).resolve().parent)+os.pathsep+os.environ['PATH']
with tempfile.TemporaryDirectory() as tmp:
    src=Path(tmp)/'test.c';exe=src.with_suffix('.exe')
    src.write_text(pre+fn+post,encoding='utf8')
    subprocess.run([cc,'-std=c11','-O2',str(src),'-o',str(exe)],check=True)
    sys.stdout.flush()
    subprocess.run([exe],check=True)
def replay_arm():
    from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
    from unicorn.arm_const import UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1
    from elftools.elf.elffile import ELFFile
    with prefix.with_suffix('.axf').open('rb') as f:
        sym={s.name:s.entry.st_value for s in ELFFile(f).get_section_by_name('.symtab').iter_symbols()}
    base=0xc0000000
    assert sym['testsram']==base
    cpu=Uc(UC_ARCH_ARM,UC_MODE_THUMB|UC_MODE_MCLASS)
    stop=0x08008000
    cpu.mem_map(0x08000000,0x10000)
    cpu.mem_write(min(load),bytes(load[a] for a in range(min(load),max(load)+1)))
    cpu.mem_map(0x24000000,0x80000)
    cpu.mem_map(base,32*1024*1024)
    def call(fn):
        cpu.reg_write(UC_ARM_REG_SP,0x2407ff00)
        cpu.reg_write(UC_ARM_REG_LR,stop|1)
        cpu.emu_start(sym[fn]|1,stop,count=800000)
        assert cpu.reg_read(UC_ARM_REG_PC)==stop
    cpu.mem_map(0x52004000,0x1000)
    writes_fmc=[]
    def registers(u,access,addr,size,value,user):
        writes_fmc.append((addr,value))
    cpu.hook_add(UC_HOOK_MEM_WRITE,registers,None,0x52004000,0x52004fff)
    commands=[];prints=[]
    def observe(u,addr,size,name):
        r0=u.reg_read(UC_ARM_REG_R0);r1=u.reg_read(UC_ARM_REG_R1)
        if name=='__2printf':prints.append(r1)
        elif name=='HAL_SDRAM_SendCommand':commands.append(struct.unpack('<4I',u.mem_read(r1,16)))
        elif name=='HAL_Delay':commands.append(('delay',r0))
        elif name=='HAL_SDRAM_ProgramRefreshRate':commands.append(('refresh',r1))
        if name.startswith('HAL_SDRAM_') and name!='HAL_SDRAM_MspInit':return
        u.reg_write(UC_ARM_REG_R0,0)
        u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
    for name in ['__2printf','HAL_SDRAM_MspInit','HAL_SDRAM_SendCommand','HAL_Delay','HAL_SDRAM_ProgramRefreshRate']:
        addr=sym[name]&~1
        cpu.hook_add(UC_HOOK_CODE,observe,name,addr,addr)
    call('MX_FMC_Init')
    print('FMC writes', ' '.join(f'{a:08X}={v:08X}' for a,v in writes_fmc))
    assert [v for a,v in writes_fmc if a==0x52004150]==[0x11,0x12,0x73,0x44014]
    assert [v for a,v in writes_fmc if a==0x52004154]==[761<<1]
    print('HAL calls',commands)
    assert commands==[(1,16,1,0),('delay',1),(2,16,1,0),(3,16,4,0),(4,16,1,0x220),('refresh',761)]
    reads=[];writes=[]
    def store(u,access,addr,size,value,data):
        assert size==4 and addr==base+len(writes)*16384 and value==len(writes)
        writes.append(addr)
    def fetch(u,access,addr,size,value,data):
        idx=len(reads)
        assert size==4 and addr==base+idx*16384
        v=idx
        if idx==512 and mode==1:v=513
        if idx==512 and mode==2:v=0
        if mode==3:v|=0x80000000
        if v!=idx:u.mem_write(addr,struct.pack('<I',v))
        reads.append(v)
    cpu.hook_add(UC_HOOK_MEM_WRITE,store,None,base,base+0x1ffffff)
    cpu.hook_add(UC_HOOK_MEM_READ,fetch,None,base,base+0x1ffffff)
    for mode in range(4):
        reads.clear();writes.clear();prints.clear()
        call('fsmc_sdram_test')
        bad=sum(v!=i for i,v in enumerate(reads))
        capacity=prints[2048:]
        assert len(writes)==2048 and len(reads)==(513 if mode==2 else 2048)
        assert bad==[0,1,1,2048][mode]
        assert len(capacity)==(512 if mode==2 else 2048)
        assert capacity[-1]==(8192 if mode==2 else 32768)
        assert capacity==[((v-reads[0]+1)&65535)*16 for v in reads[:len(capacity)]]
        print('Thumb',mode,'bad',bad,'lines',len(capacity),'last_KB',capacity[-1])
if args.arm:replay_arm()

print('PASS')
