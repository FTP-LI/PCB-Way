"""H747双中断与帧回调复算。仅模拟接口，未接硬件。"""
sources=[('资料归档/机器人硬件番外/逐版原件/STMicroelectronics/STM32CubeH7/afaead09f394/Projects/STM32H747I-DISCO/Examples/DCMI/DCMI_CaptureMode/CM7/Src/main.c', 'b1c55cb74d52f14cd3c2dc2ba534f38c3bec83680aad3fe4321300d13f5a7ac4', 'https://raw.githubusercontent.com/STMicroelectronics/STM32CubeH7/afaead09f394f29b4063571892ccd5c8d7da5daa/Projects/STM32H747I-DISCO/Examples/DCMI/DCMI_CaptureMode/CM7/Src/main.c'), ('资料归档/机器人硬件番外/逐版原件/STMicroelectronics/stm32h747i-disco-bsp/c61d8f01d3fa/stm32h747i_discovery_camera.c', '86e0014bf85f64b20458a4064185eee4ebb501de498c7db442ef78cc3f6cdb67', 'https://raw.githubusercontent.com/STMicroelectronics/stm32h747i-disco-bsp/c61d8f01d3fa9a03b81c21ce83c0d334150ea3d4/stm32h747i_discovery_camera.c'), ('资料归档/机器人硬件番外/全书核对/STMicroelectronics/65e5c7e40456f4d76d79f972738a16cb3a17762c/stm32h7xx_hal_dcmi.c', 'a74ff70e4cdba55d2e7d48f10f3917dff3d381bcc91c9624d88fb4114f2f234f', 'https://raw.githubusercontent.com/STMicroelectronics/stm32h7xx-hal-driver/65e5c7e40456f4d76d79f972738a16cb3a17762c/Src/stm32h7xx_hal_dcmi.c'), ('资料归档/机器人硬件番外/全书核对/STMicroelectronics/afaead09f394f29b4063571892ccd5c8d7da5daa/Projects/STM32H747I-DISCO/Examples/DCMI/DCMI_CaptureMode/CM7/Src/stm32h7xx_it.c', 'd9462cf3f342bc9f8248e6b01bfae12ec767612815c7717eda44f221228c21d7', 'https://raw.githubusercontent.com/STMicroelectronics/STM32CubeH7/afaead09f394f29b4063571892ccd5c8d7da5daa/Projects/STM32H747I-DISCO/Examples/DCMI/DCMI_CaptureMode/CM7/Src/stm32h7xx_it.c')]
cpp=False
unit='#include <stdint.h>\n#include <stdio.h>\n#include <assert.h>\nenum {DCMI_FLAG_FRAMERI=1, DCMI_FLAG_VSYNCRI=2, DCMI_FLAG_LINERI=4,\n      DCMI_FLAG_ERRRI=8, DCMI_FLAG_OVRRI=16,DCMI_IT_FRAME=1,\n      DCMI_IT_VSYNC=2,DCMI_IT_LINE=4,DCMI_IT_ERR=8,DCMI_IT_OVR=16,\n      DCMI_CR_CM=1,DCMI_MODE_SNAPSHOT=1,HAL_DCMI_ERROR_SYNC=1,\n      HAL_DCMI_ERROR_OVR=2, HAL_DCMI_STATE_ERROR=3,\n      CAMERA_STATE_CAPTURE_ONGOING=1,CAMERA_STATE_DISPLAY_ONGOING=2};\ntypedef struct {uint32_t MISR,CR;} Reg;\ntypedef struct {void (*XferAbortCallback)(void);} DMA;\ntypedef struct {Reg *Instance; DMA *DMA_Handle;unsigned ErrorCode,State;} DCMI_HandleTypeDef;\nstatic Reg reg;\nstatic DMA dma;\nstatic DCMI_HandleTypeDef hcamera_dcmi={&reg,&dma,0,0};\nstatic unsigned cameraState,suspended,converted,vsync,aborts,disabled,cleared,dmas;\n#define UNUSED(x) ((void)(x))\n#define READ_REG(x) (x)\n#define __HAL_DCMI_CLEAR_FLAG(d,m) (cleared|=(m))\n#define __HAL_DCMI_DISABLE_IT(d,m) (disabled|=(m))\nstatic void DCMI_DMAError(void){}\n#define HAL_DMA_Abort_IT(x) (++aborts)\n#define HAL_DMA_IRQHandler(x) (++dmas)\n#define HAL_DCMI_LineEventCallback(x) ((void)0)\n#define HAL_DCMI_VsyncEventCallback(x) (++vsync)\n#define BSP_CAMERA_Suspend(x) (++suspended)\n#define DMA2D_ConvertFrameToARGB8888(...) (++converted)\nAPP\nBRIDGE\nHALIRQ\nWRAPPER\nISR\nstatic void probe(const char*name,unsigned flags,unsigned state,unsigned v,unsigned stop,unsigned copy,unsigned abort){\n  reg.MISR=flags; cameraState=state;\n  vsync=suspended=converted=aborts=cleared=disabled=hcamera_dcmi.ErrorCode=hcamera_dcmi.State=0;\n  DCMI_IRQHandler();\n  assert(vsync==v && suspended==stop && converted==copy && aborts==abort);\n  assert(cleared==flags && disabled==(flags & DCMI_FLAG_FRAMERI));\n  assert((hcamera_dcmi.ErrorCode!=0)==(abort!=0));\n  if(copy)assert(cameraState==CAMERA_STATE_DISPLAY_ONGOING);\n  printf("%-14s %u %u %u %u\\n",name,vsync,suspended,converted,aborts);\n}\nint main(void){\n  DMA2_Stream3_IRQHandler();\n  assert(dmas==1 && !suspended && !converted);\n  puts("case           V S C A");\n  probe("none",0,1,0,0,0,0);\n  probe("vsync",DCMI_FLAG_VSYNCRI,1,1,0,0,0);\n  probe("frame",DCMI_FLAG_FRAMERI,1,0,1,1,0);\n  probe("frame_busy",DCMI_FLAG_FRAMERI,2,0,1,0,0);\n  probe("overrun",DCMI_FLAG_OVRRI,1,0,0,0,1);\n  probe("overrun_frame",DCMI_FLAG_OVRRI|DCMI_FLAG_FRAMERI,1,0,1,1,1);\n  probe("syncerr_frame",DCMI_FLAG_ERRRI|DCMI_FLAG_FRAMERI,1,0,1,1,1);\n  puts("PASS");\n}'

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
insert('APP',0,269,278)
insert('BRIDGE',1,1615,1621)
insert('HALIRQ',2,594,686)
insert('WRAPPER',1,1390,1409)
insert('ISR',3,147,160)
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
