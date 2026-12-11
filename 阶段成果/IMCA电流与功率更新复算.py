"""Replay a pinned upstream source with a host C compiler."""
import argparse,hashlib,os,subprocess,tempfile
from pathlib import Path
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--src',type=Path,required=True)
parser.add_argument('--cc',default='gcc')
args=parser.parse_args()
files={'Core/MyCore/Control_buck_boost.c': 'd16e268b9c4bccfd907c712d27ee21b36ea107f0db2c7a5a564905e159b6d7c8', 'Core/MyCore/scheduler.c': 'ab095caad944a5067d14098c05378d62e2b755d44ea836dd5b3f763c0a193ccf', 'Core/Src/stm32g4xx_it.c': '9d866dd582a8507da9e987b0fd3aaf2d5cfb34ed7d7b2ef0c34f3a9ec426c5bf', 'Core/Src/adc.c': '8d4eb251d27cd1ca815b5544d6d2b380d62ae0ab518f61d6251544cbb1e02139', 'Core/Src/main.c': '357bc43448be41ecc5e4d869d73966bfe3cf6e39bbf92f766ec61adb4bb6c21c'}
for filename,digest in files.items():
    data=(args.src/filename).read_bytes().replace(b'\r\n',b'\n')
    if hashlib.sha256(data).hexdigest()!=digest:
        parser.error('Source mismatch: '+filename)
code=r"""
#include <stdio.h>
#include <stdint.h>
#include <assert.h>
struct {uint16_t adc_Cap_I,adc_Cap_V,adc_Pin24V_Battery_V,adc_Battery_I,adc_Chassis_I;} ADC_RawData;
struct {float sample_Battery_I,sample_Chassis_I,sample_Cap_I,sample_Cap_V,sample_Pin24V_V,sample_Battery_Power,sample_Cap_Power,sample_Chassis_Power;} Sample_Data;
INSERT_METHODS
int main(void){
 ADC_RawData.adc_Cap_V=39390;ADC_RawData.adc_Pin24V_Battery_V=47268;
 ADC_RawData.adc_Battery_I=ADC_RawData.adc_Chassis_I=32768;
 ADC_RawData.adc_Cap_I=32768;
 I_Loop_AdcToFloat();Calculate_AdcToFloat();
 assert(Sample_Data.sample_Cap_I==0 && Sample_Data.sample_Cap_Power==0);
 ADC_RawData.adc_Cap_I=28796;
 Calculate_AdcToFloat();
 assert(Sample_Data.sample_Cap_Power==0);
 printf("power first: V=%.6f I=%.6f P=%.6f\n",Sample_Data.sample_Cap_V,Sample_Data.sample_Cap_I,Sample_Data.sample_Cap_Power);
 I_Loop_AdcToFloat();
 assert(Sample_Data.sample_Cap_I < -4.99f && Sample_Data.sample_Cap_I > -5.01f && Sample_Data.sample_Cap_Power==0);
 printf("current next: I=%.6f P=%.6f\n",Sample_Data.sample_Cap_I,Sample_Data.sample_Cap_Power);
 Calculate_AdcToFloat();
 assert(Sample_Data.sample_Cap_Power< -99.9f && Sample_Data.sample_Cap_Power> -100.1f);
 printf("power next: I=%.6f P=%.6f\n",Sample_Data.sample_Cap_I,Sample_Data.sample_Cap_Power);
 for(unsigned i=0;i<=65520;i++){
  ADC_RawData.adc_Cap_I=i;I_Loop_AdcToFloat();
  double diff=Sample_Data.sample_Cap_I-((double)i-32768)*3.3/65536/0.04;
  assert(diff<0.00002 && diff> -0.00002);
 }
 puts("65521 sums PASS");return 0;
}
"""
lines=(args.src/'Core/MyCore/Control_buck_boost.c').read_text(encoding='utf8').splitlines()
code=code.replace("INSERT_METHODS","\n".join(lines[65:87]+lines[88:103]))
extra=[]
with tempfile.TemporaryDirectory() as tmp:
    unit=Path(tmp)/'run.c'
    unit.write_text(code,encoding='utf8')
    exe=Path(tmp)/('run.exe' if os.name=='nt' else 'run')
    env=os.environ.copy()
    env['PATH']=str(Path(args.cc).resolve().parent)+os.pathsep+env['PATH']
    subprocess.run([args.cc,'-std=c11','-O2','-I'+str(args.src),*extra,str(unit),'-o',str(exe)],env=env,check=True)
    subprocess.run([str(exe)],env=env,check=True)
