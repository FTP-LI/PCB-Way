"""Replay a pinned upstream source with a host C compiler."""
import argparse,hashlib,os,subprocess,tempfile
from pathlib import Path
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--src',type=Path,required=True)
parser.add_argument('--cc',default='gcc')
args=parser.parse_args()
files={'bmi08.h': '934341dc8cce663b82c2d4c29511b0af1fc9f4c51b57c47597b1a5e6fd96f8fb', 'bmi08_defs.h': '7176c7d6e4979901f0d2ef35ba83f5186c4a0d4e29abc081aece057fa478264b', 'bmi08a.c': '1ccb92d4551095271923f77ce173b94ef40786aa35da38eb937e4e70ce3a0426', 'bmi08g.c': 'e142fd16b7e32aee8f78fa39f532f10f2fb4747240305c82771732e75a197726', 'bmi08x.h': 'f533d673cdbf7c21d49725df026d8ce3c4eadb2b6ab6af4541fbdbd774d15a3a'}
for filename,digest in files.items():
    data=(args.src/filename).read_bytes().replace(b'\r\n',b'\n')
    if hashlib.sha256(data).hexdigest()!=digest:
        parser.error('Source mismatch: '+filename)
code=r"""
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "bmi08x.h"
static int acc,gyro,mode;
static int8_t rd(uint8_t reg,uint8_t *out,uint32_t n,void *ctx){
 const uint8_t a[]={0xa5,0x00,0x01,0,0,0,0};
 const uint8_t g[]={0,0xff,0,1,0,0};
 if(ctx==&acc){
  assert(reg==0x92 && n==7);
  memcpy(out,a,n);return 0;
 }
 assert(ctx==&gyro && reg==0x82 && n==6);
 if(mode==1){memcpy(out,g,4);return -1;}
 memcpy(out,g,n);return 0;
}
static int8_t wr(uint8_t reg,const uint8_t *p,uint32_t n,void *ctx){assert(0);return -1;}
static void delay(uint32_t t,void *ctx){}
int main(void){
 struct bmi08_dev d={0};
 d.intf=BMI08_SPI_INTF; d.dummy_byte=1;
 d.intf_ptr_accel=&acc;d.intf_ptr_gyro=&gyro;
 d.read=rd;d.write=wr;d.delay_us=delay;
 struct bmi08_sensor_data a={0},g={0};
 assert(bmi08a_get_data(&a,&d)==BMI08_OK && a.x==256 && a.y==0 && a.z==0);
 printf("accel 92 n=7 dummy=A5 xyz=%d,%d,%d\n",a.x,a.y,a.z);
 assert(bmi08g_get_data(&g,&d)==BMI08_OK && g.x==-256 && g.y==256 && g.z==0);
 printf("gyro 82 n=6 xyz=%d,%d,%d\n",g.x,g.y,g.z);
 g.x=77;g.y=88;g.z=99;mode=1;
 int rc=bmi08g_get_data(&g,&d);
 assert(rc==BMI08_E_COM_FAIL && g.x==77 && g.y==88 && g.z==99);
 printf("gyro short read rc=%d retained=%d,%d,%d\n",rc,g.x,g.y,g.z);
 mode=0;
 for(int i=0;i<2;i++){
  assert(bmi08g_get_data(&g,&d)==BMI08_OK && g.x==-256 && g.y==256 && g.z==0);
  printf("gyro success %d xyz=%d,%d,%d\n",i+1,g.x,g.y,g.z);
 }
 return 0;
}
"""
extra=[str(args.src/f) for f in ('bmi08a.c','bmi08g.c')]
with tempfile.TemporaryDirectory() as tmp:
    unit=Path(tmp)/'run.c'
    unit.write_text(code,encoding='utf8')
    exe=Path(tmp)/('run.exe' if os.name=='nt' else 'run')
    env=os.environ.copy()
    env['PATH']=str(Path(args.cc).resolve().parent)+os.pathsep+env['PATH']
    subprocess.run([args.cc,'-std=c11','-O2','-I'+str(args.src),*extra,str(unit),'-o',str(exe)],env=env,check=True)
    subprocess.run([str(exe)],env=env,check=True)
