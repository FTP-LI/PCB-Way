"""对照Adafruit的EAGLE焊盘与Arduino驱动。需要Python3和g++。
默认读取本机归档，也可以传入含原版board.zip和lib.zip的目录。
仅在主机上执行驱动中的寄存器映射、位选择与读取逻辑，BusIO以字节数组代替。
"""
from pathlib import Path
from xml.etree import ElementTree as ET
import os, re, shutil, subprocess, sys, tempfile, zipfile

root = Path(__file__).resolve().parents[1]
src = Path(sys.argv[1]) if len(sys.argv)>1 else root / '资料归档/机器人硬件番外/Adafruit/MCP23017'
def source(name, commit, ends):
    with zipfile.ZipFile(src / name) as z:
        assert z.comment.decode() == commit
        return [z.read(next(p for p in z.namelist() if p.endswith(e))).decode() for e in ends]
board, schematic = source('board.zip','f73186f1b593f7a5a3e710d9ced889005b580c38',['.brd','.sch'])
signals = {s.get('name'):{p.get('element')+'.'+p.get('pad') for p in s.iter('contactref')}
           for s in ET.fromstring(board).iter('signal')}
for net, pads in {'GPA1':'IC1.18 JP2.2','INTA':'IC1.16 JP1.1','SCL':'IC1.8 R3.8 CONN3.4',
                  'SDA':'IC1.9 R3.7 CONN3.3','RESET':'IC1.14 JP5.5','VCC':'C1.1 IC1.5','GND':'IC1.6 C1.2'}.items():
    assert set(pads.split()) <= signals[net],net
assert ET.fromstring(schematic).find('.//part[@name="IC1"]').get('device')=='ML'
cpp, header, ino, ctor=source('lib.zip','9e67e3732d1af68d8894b2f98c57bd9efa54027c',
    ['Adafruit_MCP23XXX.cpp','Adafruit_MCP23XXX.h','mcp23xxx_interrupt.ino','Adafruit_MCP23X17.cpp'])
assert 'Adafruit_MCP23X08 mcp;' in ino and '//Adafruit_MCP23X17 mcp;' in ino and 'pinCount = 16;' in ctor
header=header.replace('\\\n','')
defs='\n'.join(x for x in header.splitlines() if x.startswith('#define MCP') and 'SPIREG' not in x)
funcs=['getRegister','setupInterruptPin','getLastInterruptPin','getCapturedInterrupt','clearInterrupts']
body='\n'.join(re.search(r'^\w+ Adafruit_MCP23XXX::'+name+r'\(.*?^\}',cpp,re.M|re.S).group() for name in funcs)
stub=r"""
#include <cassert>
#include <cstdint>
#include <iostream>
#include <vector>
constexpr int MCP23XXX_SPIREG=0,CHANGE=2,LOW=0;
uint8_t regs[32]{};
std::vector<int> reads;
struct Adafruit_BusIO_Register {
    int addr;
    Adafruit_BusIO_Register(int,int,int,int a):addr(a){}
    void read(uint8_t* dest){reads.push_back(addr); *dest=regs[addr];}
};
struct Adafruit_BusIO_RegisterBits {
    int addr,bit;
    Adafruit_BusIO_RegisterBits(Adafruit_BusIO_Register* r,int,int b):addr(r->addr),bit(b){}
    void write(int v){regs[addr]=(regs[addr]&~(1<<bit))|(v<<bit);}
};
struct Adafruit_MCP23XXX {
    int i2c_dev=1,spi_dev=0,hw_addr=0,pinCount=16;
    uint16_t getRegister(uint8_t,uint8_t);
    void setupInterruptPin(uint8_t,uint8_t);
    uint8_t getLastInterruptPin();
    uint16_t getCapturedInterrupt();
    void clearInterrupts();
};
"""
test=r"""
int main(){
    Adafruit_MCP23XXX m;
    m.setupInterruptPin(1,LOW);
    assert(regs[4]==2 && regs[6]==2 && regs[8]==2);
    regs[14]=2; regs[16]=0x01; regs[17]=0x05;
    assert(m.getLastInterruptPin()==1);
    assert(m.getCapturedInterrupt()==0x0501);
    assert((reads==std::vector<int>{14,16,17}));
    reads.clear(); regs[14]=0; regs[15]=4;
    assert(m.getLastInterruptPin()==10);
    assert((reads==std::vector<int>{14,15}));
    reads.clear(); regs[14]=6;
    assert(m.getLastInterruptPin()==1);
    m.clearInterrupts();
    assert((reads==std::vector<int>{14,16,17}));
    m.pinCount=8;
    assert(m.getRegister(MCP23XXX_INTCAP,0)==8);
    std::cout<<"MCP23X17 GPA1 LOW: 04/06/08 bit1; read 0E 10 11 -> 0501; B2 -> 10; A1+A2 -> 1; X08 capture=08\n";
}
"""
with tempfile.TemporaryDirectory() as td:
    path=Path(td)
    (path/'test.cpp').write_text('\n'.join([defs,stub,body,test]),encoding='utf8')
    cc=shutil.which('g++') or r'C:\Program Files\mingw64\bin\g++.exe'
    os.environ["PATH"]=str(Path(cc).parent)+os.pathsep+os.environ["PATH"]
    subprocess.run([cc,'-std=c++17','test.cpp','-o','test.exe'],cwd=td,check=True)
    subprocess.run([str(path/'test.exe')],check=True)
