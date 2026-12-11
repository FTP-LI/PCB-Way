"""Host replay of the ENTERPRIZE sampling and short circuit functions."""
import argparse, hashlib, os, subprocess, tempfile
from pathlib import Path
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--repo', type=Path, required=True)
parser.add_argument('--cxx', default='g++')
args=parser.parse_args()
expected={'Core/Src/PowerManager.cpp': '3e71055bb2649891832b74603458cc4f445584defd4ecf8c951c44b4aecf99ca', 'Core/Inc/PowerManager.hpp': 'dc26777e9b3c0eda85206d084c655afc1ed1da8efba40f5c1d3db74fd45fef14', 'Core/Inc/Config.hpp': '8976bf821387a719bc6e86103124948aaa0e8b4a21dac452a80f2955f05a1f7c', 'Core/Inc/calibration.hpp': 'be0d18bca5d56564a3f37e1aef389dee6eeff4beeae05ce2eb5a737b815a7af5', 'Core/Inc/MathUtil.hpp': '6888a9bdfaa3f8ed7d2225787c035a2cbbbf254316bc68a250af56f9c5cdd77e', 'Core/Src/adc.c': 'bdca561a370ea6b76ed23ff8b47d0b31b808bf4f8079dc4643dc9fffd3e01e86', 'Core/Src/hrtim.c': 'c4c937294a7d2918b03566bc0e6bfe181d2b77abadbd7943d91bedcce79b8933'}
source={}
for name,digest in expected.items():
    data=(args.repo/name).read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(data).hexdigest()!=digest:
        parser.error('Expected commit 788cea19 at '+name)
    source[Path(name).name]=data.decode('utf8').splitlines()
def lines(name,a,b):
    return '\n'.join(source[name][a-1:b])+'\n'
def pm(a,b):
    return lines('PowerManager.cpp',a,b)
code = r"""
#include <cassert>
#include <cstdio>
#include <cstdint>
#include "Config.hpp"
#include "calibration.hpp"
struct Status { bool outputEnabled=true; uint8_t errorCode=0; static Status status; };
Status Status::status;
struct ControlData { bool enableOutput=true; static ControlData controlData; };
ControlData ControlData::controlData;
namespace Buzzer {void play(int,int){}}
namespace TimerManager {
bool getHRTIMOutputState(){return Status::status.outputEnabled;}
void HRTIMDisableOutput(){Status::status.outputEnabled=false;}
}
"""
code+='\n'.join(l for l in source['MathUtil.hpp'] if l.startswith(('#define M_MAX(', '#define M_ABS(')))+'\n'
code+=lines('PowerManager.hpp',27,27)+lines('PowerManager.hpp',35,84)+pm(73,146)+'}\n'
code+=pm(191,207)+pm(290,336)+'}\n'
code+=r"""
using namespace SampleManager;
using namespace ErrorChecker;
int main(){
 auto &d=ProcessedData::processedData;
 for(int i=0;i<ADC_BUFFER_SIZE;i+=3){
  adc1Buffer[i]=2940; adc1Buffer[i+1]=2045; adc1Buffer[i+2]=400;
  adc2Buffer[i]=2044; adc2Buffer[i+1]=3000; adc2Buffer[i+2]=1234;
 }
 printf("ID=%d\n",HARDWARE_ID);
 for(int pass=1;pass<=4;pass++){
"""+pm(990,1000)+r"""
  assert(adcIA.sum==23520 && adcVA.sum==3200 && adcVB.sum==24000);
  assert(adcIB.sum==16352 && adcNTC.sum==9872 && adcIReferee.sum==16360);
  printf("%d VA=%.4f IA=%+.4f IB=%+.4f fault=%02X out=%d cnt=%u restart=%u error=%u\n",
   pass,d.vASide,d.iASide,d.iBSide,Status::status.errorCode,Status::status.outputEnabled,
   errorCheckData.shortCircuitCnt,errorCheckData.restartCoolDown,errorCheckData.errorCoolDown);
  assert((d.iASide>0)==(HARDWARE_ID==205));
  assert(Status::status.outputEnabled==(pass<3));
  assert(errorCheckData.shortCircuitCnt==(pass>=3));
 }
 assert(errorCheckData.restartCoolDown==200 && errorCheckData.errorCoolDown==500);
 for(int side=0;side<2;side++){
  for(float voltage:{3.99f,4.f,4.01f})for(float current:{-16.f,-15.5f,15.5f,16.f}){
   Status::status={};errorCheckData={};
   d.vASide=side?24:voltage;d.vBSide=side?voltage:24;
   d.iASide=side?0:current;d.iBSide=side?current:0;
   handleShortCircuit();
   bool hit=voltage<4 && (current>15.5f||current< -15.5f);
   assert(bool(Status::status.errorCode & ERROR_SHORT_CIRCUIT)==hit);
   assert(Status::status.outputEnabled!=hit);
  }
  errorCheckData={};ControlData::controlData.enableOutput=true;
  d.vASide=side?24:3;d.vBSide=side?3:24;d.iASide=16;d.iBSide=-16;
  for(int run=1;run<=6+side;run++){
   Status::status.outputEnabled=true; // inject an independent active-output event
   handleShortCircuit();
   assert(ControlData::controlData.enableOutput==(run<6+side));
  }
  printf("%c: 12 boundaries PASS, first inhibit at active event %d\n",'A'+side,6+side);
 }
}
"""
with tempfile.TemporaryDirectory() as tmp:
    unit=Path(tmp)/'check.cpp'
    unit.write_text('#include <initializer_list>\n'+code,encoding='utf8')
    exe=Path(tmp)/('check.exe' if os.name=='nt' else 'check')
    env=os.environ.copy()
    env['PATH']=str(Path(args.cxx).resolve().parent)+os.pathsep+env['PATH']
    for hw in (101,205):
        subprocess.run([args.cxx,'-std=c++17','-O2','-I'+str(args.repo/'Core/Inc'),
                        '-DHARDWARE_ID='+str(hw),str(unit),'-o',str(exe)],env=env,check=True)
        subprocess.run([str(exe)],env=env,check=True)
