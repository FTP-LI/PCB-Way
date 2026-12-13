"""用Python3和g++运行。默认使用本机归档，也可传入含两套原版驱动的目录。
目录可平放四个.cpp、.h文件或保留仓库子目录，脚本逐个核验SHA256。
只模拟I²C事务。无须连接设备，不写真实EEPROM。"""
from pathlib import Path
import hashlib, sys, tempfile, subprocess, shutil, os
home = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1] / '资料归档/机器人硬件番外/Adafruit'
sha = {'Adafruit_MCP4725.cpp': '59b67a38ea32375bc50fe02dcc5025ca806efbe04be4d1e1ca10d6fb52e5b69d', 'Adafruit_MCP4725.h': 'c4a1e5997941039a973358cdbc15cf3ae23f288af33b509a994eead3c78318b9', 'Adafruit_ADS1X15.cpp': '6945d58e17a6950e7ec464a3a0b378702d945d6ee395152f881fc4b3894aea51', 'Adafruit_ADS1X15.h': '6d0d4b767a9353169c7a4c44f0749ba4310a921a26e247825a316af00a26dc0a'}
cc = shutil.which('g++') or r'C:\Program Files\mingw64\bin\g++.exe'
os.environ['PATH'] = str(Path(cc).parent) + os.pathsep + os.environ['PATH']
stub = r"""
#pragma once
#include <cstdint>
#include <cstddef>
#include <cassert>
struct TwoWire {};
inline TwoWire Wire;
inline uint16_t regs[4]={};
inline uint8_t cmd, pointerReg;
inline uint16_t payload;
inline bool ack=true;
inline int polls=0;
struct Adafruit_I2CDevice {
  int addr;
  Adafruit_I2CDevice(int a,TwoWire*):addr(a){}
  bool begin(){return true;}
  bool setSpeed(unsigned){return true;}
  bool write(const uint8_t *b, size_t n){
    if(addr==0x62){assert(n==3);cmd=b[0];payload=b[1]*256+b[2];return ack;}
    assert(addr==0x48 && (n==1 || n==3) && b[0]<4);
    pointerReg=b[0];
    if(n==3){regs[pointerReg]=b[1]*256+b[2]; if(pointerReg==1) polls=0;}
    return true;
  }
  bool read(uint8_t *b,size_t n){
    assert(n==2 && addr==0x48);
    auto v=regs[pointerReg];
    if(pointerReg==1){
      if(++polls==1)v&=0x7FFF;
      assert(polls<=2);
    }
    b[0]=v>>8;b[1]=v&255;return true;
  }
};
"""
test = r"""
#include "Adafruit_MCP4725.h"
#include "Adafruit_ADS1X15.h"
#include <cstdio>
#include <cmath>
int main(){
  Adafruit_MCP4725 dac;
  Adafruit_ADS1115 adc;
  Adafruit_ADS1015 other;
  assert(dac.begin(0x62)&&adc.begin()&&other.begin());
  adc.setGain(GAIN_ONE); other.setGain(GAIN_ONE);
  for(int d=0;d<4096;d++){
    assert(dac.setVoltage(d,false));
    assert(cmd==0x40 && payload==d*16);
    assert(dac.setVoltage(d,true) && cmd==0x60 && payload==d*16);
  }
  ack=false;assert(!dac.setVoltage(2048,false));ack=true;
  for(int raw=0;raw<65536;raw++){
    regs[0]=raw;
    int signed16=raw>=32768?raw-65536:raw;
    int signed12=raw>=32768?(raw>>4)-4096:raw>>4;
    int n=adc.readADC_SingleEnded(0);
    assert(regs[1]==0xC380 && polls==2);
    assert(n==signed16 && std::abs(adc.computeVolts(n)-signed16*0.000125)<1e-6);
    int m=other.getLastConversionResults();
    assert(m==signed12 && std::abs(other.computeVolts(m)-signed12*0.002)<1e-6);
    if(raw==13200 || raw==13207 || raw==0xFFF0)
      std::printf("%04X ADS1115 %d %.6f ADS1015 %d %.6f\n",raw,n,adc.computeVolts(n),m,other.computeVolts(m));
  }
  assert(adc.readADC_SingleEnded(4)==0);
  adc.startADCReading(ADS1X15_REG_CONFIG_MUX_DIFF_0_1, false);
  assert(regs[1]==0x8380 && !adc.conversionComplete() && adc.conversionComplete());
  adc.startADCReading(ADS1X15_REG_CONFIG_MUX_DIFF_0_1, true);
  assert(regs[1]==0x8280 && regs[3]==0x8000 && regs[2]==0);
  std::puts("ADS1115 AIN0-AIN1 GAIN_ONE: single 8380 continuous 8280 Hi 8000 Lo 0000");
  std::puts("PASS DAC=4096 x 2 ADC=65536 x 2");
}
"""
with tempfile.TemporaryDirectory() as td:
    folder=Path(td)
    for name,h in sha.items():
        src=next((p for p in home.rglob(name) if hashlib.sha256(p.read_bytes()).hexdigest()==h),None)
        if not src: raise SystemExit("找不到匹配的原件 "+name)
        shutil.copyfile(src,folder/name)
    for name in ['Adafruit_I2CDevice.h','Wire.h','Adafruit_BusIO_Register.h','Arduino.h']:
        (folder/name).write_text(stub if name.startswith('Adafruit_I2C') else '#include "Adafruit_I2CDevice.h"\n',encoding='utf8')
    (folder/'host.cpp').write_text(test,encoding='utf8')
    exe=folder/'host.exe'
    subprocess.run([cc,'-std=c++17','-O2','-I.',*sorted(sha_name for sha_name in sha if sha_name.endswith('.cpp')),'host.cpp','-o',exe],cwd=folder,check=True)
    subprocess.run([exe],cwd=folder,check=True,timeout=30)
