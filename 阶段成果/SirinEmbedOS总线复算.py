"""Compile the author’s ring and NOR driver with a synchronous HAL model."""
import argparse, hashlib, re, subprocess, tempfile, os
from pathlib import Path
root = Path(__file__).resolve().parent.parent / "资料归档/机器人硬件番外"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--src", type=Path, default=root / "西浦太仓OmniX/SirinEmbedOS")
parser.add_argument("--cc", default=str(root / "全书核对/host-tcc/tcc/tcc.exe"))
args = parser.parse_args()
sdk = args.src
expected = {'Board/Support/Devices/nor_board.c': '93b245dc60aba0893a39e60e610fd99065d82d19f321195897dc6d8dee507224', 'Source/Devices/NOR/nor.c': 'cc0d08a74bd19d75963577c15ea69342254f177f599e56ccd8c9b689cd2baec3', 'Source/Services/Blackbox/blackbox_ring.c': 'e98381dd0d01aa2df84661a1e9f2b43fa5a5c4f1b99d0f69f2413c03560a2472', 'Source/Core/CRC32.c': 'dab73836cc43a006d816c43ea255c33e1dbfb5217bde5b88741120e55b1aa003', 'Source/Services/Blackbox/blackbox.c': '9f848795ba3cecd1a16f51fca2dde252191007f0b5b3bdce68e5a71124eabe68'}
for name, digest in expected.items():
    if hashlib.sha256((sdk/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()!=digest:
        parser.error("Source mismatch at "+name)
board, driver, ring, crc, service = [sdk/name for name in expected]
transfer = "\n".join(board.read_text("utf8").splitlines()[96:133])+"\n"
lines = service.read_text("utf8").splitlines(keepends=True)
worker = "".join(lines[9:25]+lines[28:51]+lines[101:142]+lines[208:259])
fields = sorted(set(re.findall(r"command\.(\w+)",transfer)))
constants = sorted(set(re.findall(r"HAL_OSPI_[A-Z_0-9]+(?=\b)",transfer)))
types = "typedef struct { unsigned "+",".join(fields)+"; } OSPI_RegularCmdTypeDef;\n"
types += "enum { UNUSED,"+",".join(constants)+" };\n"
model = r"""
#include "blackbox_ring.h"
#include "Devices/nor_board.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static unsigned char flash[3*4096];
static int hospi1, transport_failed, wel, phase, reads;
static OSPI_RegularCmdTypeDef cmd;
#define SRNOS_NOR_BOARD_TRANSFER_TIMEOUT_MS 5
#define transfer_result(x) (x)
SRNOS_NORStatus SRNOS_NORBoardInitialize(void){return SRNOS_NOR_OK;}
bool SRNOS_NORBoardIsOwner(void){return true;}
uint32_t SRNOS_NORBoardTimeMs(void){return 0;}
SRNOS_NORStatus SRNOS_NORBoardYield(void){return SRNOS_NOR_OK;}
static unsigned char *memory_at(unsigned n){
 unsigned off=cmd.Address-SRNOS_BLACKBOX_PARTITION_BASE;
 assert(off<=sizeof flash && n<=sizeof flash-off);
 return flash+off;
}
static int HAL_OSPI_Command(int *h,OSPI_RegularCmdTypeDef *c,int timeout){
 cmd=*c;
 assert(cmd.InstructionMode==HAL_OSPI_INSTRUCTION_1_LINE && cmd.InstructionSize==HAL_OSPI_INSTRUCTION_8_BITS);
 assert(!cmd.DummyCycles);
 if(cmd.NbData) assert(cmd.DataMode==HAL_OSPI_DATA_1_LINE);
 if(cmd.Instruction==6) wel=1;
 if(cmd.Instruction==0x20){
  assert(wel && !(cmd.Address%4096));
  memset(memory_at(4096),255,4096);wel=0;
 }
 if(cmd.Instruction==2 || cmd.Instruction==3 || cmd.Instruction==0x20){
  assert(cmd.AddressMode==HAL_OSPI_ADDRESS_1_LINE && cmd.AddressSize==HAL_OSPI_ADDRESS_24_BITS);
  if(phase && (cmd.Address&~255u)==0x102100){
   printf("phase=%d op=%02X addr=%06X bytes=%u\n",phase,cmd.Instruction,cmd.Address,cmd.NbData);
   if(phase==2 && cmd.Instruction==3 && cmd.Address==0x102100 && cmd.NbData==256) reads++;
  }
 }
 return 0;
}
static int HAL_OSPI_Receive(int *h,unsigned char *p,int timeout){
 unsigned n=cmd.NbData;
 switch(cmd.Instruction){
 case 5:*p=wel?2:0;break;
 case 0x35:*p=2;break;
 case 0x15:*p=0;break;
 case 0x9f:assert(n==3);memcpy(p,"\xef\x40\x18",3);break;
 case 3:memcpy(p,memory_at(n),n);break;
 default:assert(0);
 }
 return 0;
}
static int HAL_OSPI_Transmit(int *h,unsigned char *p,int timeout){
 assert(wel && cmd.Instruction==2);
 unsigned char *dst=memory_at(cmd.NbData);
 for(unsigned i=0;i<cmd.NbData;i++) dst[i]&=p[i];
 wel=0;return 0;
}
typedef void *QueueHandle_t;
typedef void *TaskHandle_t;
typedef int StaticQueue_t;
#define SRNOS_KernelTaskContext() true
#define __get_PRIMASK() 0
#define __get_BASEPRI() 0
#define taskENTER_CRITICAL() ((void)0)
#define taskEXIT_CRITICAL() ((void)0)
#define xTaskNotifyGive(worker) ((void)0)
#define pdPASS 1
#define xQueueReceive(queue, record, ticks) 0
#define publish_ring() assert(0)
#define fail_service(status, failed) assert(0)
"""
scenario = r"""

int main(void){
 static SRNOS_BlackboxService state;
 service=&state;
 uint32_t id=0,ticket=0;
 memset(flash,255,sizeof flash);
 assert(SRNOS_NORInitialize(&id)==SRNOS_NOR_OK && id==0xef4018);
 SRNOS_BlackboxRingIO io={NULL,read_flash,program_flash,erase_flash,NULL};
 SRNOS_BlackboxRingConfig cfg={SRNOS_BLACKBOX_PARTITION_BASE,sizeof flash};
 assert(SRNOS_BlackboxRingMount(&state.ring,&io,&cfg)==SRNOS_BLACKBOX_OK);
 uint64_t seq=0;
 unsigned char data[]={0x12,0x34,0xab};
 for(unsigned i=1;i<=16;i++){
  phase=i==16;
  assert(SRNOS_BlackboxRingAppend(&state.ring,7,1000+i,data,3,&seq)==SRNOS_BLACKBOX_OK && seq==i);
 }
 assert(!memcmp(flash+0x211c,"CMIT",4));
 prepared=true;published.state=SRNOS_BLACKBOX_STATE_READY;
 assert(SRNOS_BlackboxRequestRead(15,&ticket)==SRNOS_BLACKBOX_DISABLED);
 configuration.enabled=true;
 SRNOS_BlackboxRecord r={0};
 phase=2;
 assert(SRNOS_BlackboxRequestRead(15,&ticket)==SRNOS_BLACKBOX_OK && ticket==1);
 assert(SRNOS_BlackboxPollRead(ticket,&r)==SRNOS_BLACKBOX_BUSY);
 step(NULL);
 assert(SRNOS_BlackboxPollRead(ticket,&r)==SRNOS_BLACKBOX_OK && reads);
 assert(r.sequence==16 && r.timestamp_us==1016 && r.type==7 && r.length==3);
 assert(!memcmp(r.data,data,3) && !memcmp(flash+0x2120,r.data,3));
 printf("ticket=%u seq=%u time_us=%u type=%u data=%02X %02X %02X PASS\n",ticket,(unsigned)r.sequence,(unsigned)r.timestamp_us,r.type,r.data[0],r.data[1],r.data[2]);
 for(unsigned k=0;k<2;k++){
  unsigned off=k?0x211c:0x2120;
  phase=3+k;
  flash[off]^=1;
  assert(SRNOS_BlackboxRequestRead(15,&ticket)==SRNOS_BLACKBOX_OK);
  step(NULL);
  assert(SRNOS_BlackboxPollRead(ticket,&r)==SRNOS_BLACKBOX_EMPTY);
  printf("flip=%06X cursor=15 EMPTY\n",SRNOS_BLACKBOX_PARTITION_BASE+off);
  flash[off]^=1;
 }
 return 0;
}
"""
with tempfile.TemporaryDirectory() as tmp:
    unit = Path(tmp)/"test.c"
    unit.write_text(types+model+transfer+worker+scenario,encoding="utf8")
    exe = Path(tmp)/("test.exe" if os.name=="nt" else "test")
    flags = ["-I"+str(p) for p in [sdk/"Include", sdk/"Source", sdk/"Board/Support", ring.parent]]
    env = os.environ.copy()
    env["PATH"] = str(Path(args.cc).resolve().parent)+os.pathsep+env["PATH"]
    subprocess.run([args.cc,*flags,str(driver),str(ring),str(crc),str(unit),"-o",str(exe)],check=True,env=env)
    subprocess.run([str(exe)],check=True,env=env)
