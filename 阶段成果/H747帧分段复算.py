"""H747帧分段复算。仅模拟接口，未接硬件。"""
sources=[('资料归档/机器人硬件番外/逐版原件/STMicroelectronics/stm32h747i-disco-bsp/c61d8f01d3fa/stm32h747i_discovery_camera.c', '86e0014bf85f64b20458a4064185eee4ebb501de498c7db442ef78cc3f6cdb67', 'https://raw.githubusercontent.com/STMicroelectronics/stm32h747i-disco-bsp/c61d8f01d3fa9a03b81c21ce83c0d334150ea3d4/stm32h747i_discovery_camera.c'), ('资料归档/机器人硬件番外/全书核对/STMicroelectronics/65e5c7e40456f4d76d79f972738a16cb3a17762c/stm32h7xx_hal_dcmi.c', 'a74ff70e4cdba55d2e7d48f10f3917dff3d381bcc91c9624d88fb4114f2f234f', 'https://raw.githubusercontent.com/STMicroelectronics/stm32h7xx-hal-driver/65e5c7e40456f4d76d79f972738a16cb3a17762c/Src/stm32h7xx_hal_dcmi.c')]
cpp=False
unit='#include <stdint.h>\n#include <stdio.h>\n#include <assert.h>\nenum {CAMERA_R160x120,CAMERA_R320x240,CAMERA_R480x272,CAMERA_R640x480,CAMERA_R800x480};\nenum {CAMERA_PF_RGB565,CAMERA_PF_RGB888};\nenum {HAL_OK,HAL_ERROR,HAL_DCMI_ERROR_DMA,HAL_DCMI_STATE_READY,DCMI_IT_FRAME};\nenum {MEMORY0,MEMORY1,DMA_SxCR_CT=1,DCMI_CR_CM=2,DCMI_MODE_SNAPSHOT=2};\ntypedef struct {uint32_t CR,M0AR,M1AR;} DMA_Stream_TypeDef;\ntypedef struct Handle {DMA_Stream_TypeDef *Instance;void *Parent;void (*XferM1CpltCallback)(struct Handle *);} DMA_HandleTypeDef;\ntypedef struct {uint32_t CR,DR;} Camera;\ntypedef struct {Camera *Instance; DMA_HandleTypeDef *DMA_Handle; uint32_t XferCount,XferTransferNumber,XferSize,pBuffPtr,ErrorCode,State;} DCMI_HandleTypeDef;\nstatic uint32_t words,interrupts;\n#define __HAL_UNLOCK(d) ((void)0)\n#define __HAL_DCMI_ENABLE_IT(d,flag) (++interrupts)\n#define HAL_DMA_Start_IT(d,src,dst,len) start(d,dst,0,len)\n#define HAL_DMAEx_MultiBufferStart_IT(d,src,dst,m1,len) start(d,dst,m1,len)\nstatic int start(DMA_HandleTypeDef *d,uint32_t dst,uint32_t m1,uint32_t n){\n d->Instance->M0AR=dst;d->Instance->M1AR=m1;words=n;return HAL_OK;\n}\nstatic int HAL_DMAEx_ChangeMemory(DMA_HandleTypeDef *d,uint32_t addr,int which){\n if(which==MEMORY0)d->Instance->M0AR=addr;else d->Instance->M1AR=addr;\n return HAL_OK;\n}\nGET_SIZE\nCALLBACK\nstatic int run(DCMI_HandleTypeDef *hdcmi,uint32_t pData,uint32_t Length){\n uint32_t SecondMemAddress;\nSTART\n return HAL_OK;\n}\nint main(void){\n const unsigned width[]={160,320,480,640,800},height[]={120,240,272,480,480};\n for(int id=0;id<5;id++){\n  DMA_Stream_TypeDef stream={0}; Camera camera={0};\n  DMA_HandleTypeDef dma={&stream,0,0};\n  DCMI_HandleTypeDef h={.Instance=&camera,.DMA_Handle=&dma};dma.Parent=&h;\n  uint32_t base=0xD0177000, length=GetSize(id,CAMERA_PF_RGB565);\n  assert(length==width[id]*height[id]/2);\n  assert(run(&h,base,length)==HAL_OK);\n  unsigned count=length/words;\n  assert(words*count==length && words<=65535);\n  printf("%ux%u total=%u words=%u blocks=%u\\n",width[id],height[id],length,words,count);\n  for(int frame=0;frame<2;frame++){\n   interrupts=0;\n   for(unsigned i=0;i<count;i++){\n    uint32_t addr=i%2?stream.M1AR:stream.M0AR;\n    assert(addr==base+i*words*4);\n    stream.CR=(count>1 && i%2==0)?DMA_SxCR_CT:0;\n    DCMI_DMAXferCplt(&dma);\n    assert(interrupts==(i+1==count));\n    if(id==3 && !frame)printf("  block=%u start=%08X count=%u frame_irq_en=%u\\n",i+1,addr,h.XferCount,interrupts);\n    if(count==1)stream.M0AR=base; /* model circular DMA reload */\n   }\n   assert(stream.M0AR==base);\n  }\n }\n puts("PASS");\n}\n'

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
