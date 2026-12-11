"""Replay the Pololu LCD motor test with simulated peripherals using TinyCC."""
from pathlib import Path
from hashlib import sha256
import argparse
import re
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1] / '资料归档/机器人硬件番外'
parser = argparse.ArgumentParser()
parser.add_argument('--src', type=Path, default=root/'Pololu/3pi-plus-32u4')
parser.add_argument('--cc', default=str(root/'全书核对/host-tcc/tcc/tcc.exe'))
args = parser.parse_args()

def extract(relative, digest, first, last):
    raw = (args.src/relative).read_bytes().replace(b'\r\n', b'\n')
    if sha256(raw).hexdigest() != digest:
        raise ValueError('Expected Pololu revision f178eca8: '+relative)
    return '\n'.join(raw.decode().splitlines()[first-1:last])+'\n'

axes = extract('src/Pololu3piPlus32U4IMU.h',
    'aa5c4390546f36edc84191b775b1499b324ad34975188849bb1a1c920fb7e2a1',62,85)
read = extract('src/Pololu3piPlus32U4IMU.cpp',
    '142ccca2f79447e01bdb30f5119b80df2cb5745f3a9f3aaa60425fd6b1ddda70',174,180)
test = extract('examples/DemoForLCDVersion/DemoForLCDVersion.ino',
    '02adfd133a6634437fec91b4168998bfc3511fe0d9ba0dfdf6816ca09f25f601',317,389)
# Keep branch expressions and order. Replace C++ peripheral calls with C stubs.
axes = axes.replace('Wire.', '')
for prefix in ('imu.', 'motors.', 'encoders.', 'mainMenu.', 'display.'):
    test = test.replace(prefix, '')
test = re.sub(r'print\(F\(("[^"]*")\)\);', r'message(\1);', test)
test = test.replace('imu.g.z','g.z').replace('read();','readAll();')
code = r"""
#include <assert.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
static struct {int16_t x,y,z;} v,g;
static int lastError, bytes, indexByte, rawZ, leftCount, rightCount, tick, phase;
static int result, passed, failed, buttonIndex, displayed, shownZ;
static const char *keys;
static void beginTransmission(int addr) {}
static void write(int reg) {}
static int endTransmission(void) {return 0;}
static int requestFrom(int addr, int n) {indexByte=0; return bytes;}
static uint8_t read(void) {
    unsigned k=indexByte++;
    return k<4 ? 0 : (uint16_t)rawZ >> (8*(k-4));
}
static void axesRead(int addr, int firstReg)
""" + axes + r"""
static void readAcc(void) {lastError=0;}
static void readMag(void) {lastError=0;}
static void readGyro(void) {
    assert(phase==1 && tick==250);
    v=g;
    axesRead(0x6b,0x22);
    g=v;
}
static void readAll(void)
""" + read + r"""
static void configureForTurnSensing(void) {}
static void setSpeeds(int l,int r) {
    if(!phase) {assert(l==90 && r==-90 && tick==0);phase=1;}
    else {assert(l==0 && r==0 && tick==250);phase=2;}
}
static void delay(int ms) {tick+=ms;}
static int count(int n) {
    if (!phase) return 0;
    assert(phase==2 && tick==350);
    return n;
}
static int getCountsAndResetLeft(void) {return count(leftCount);}
static int getCountsAndResetRight(void) {return count(rightCount);}
static void message(const char *s) {
    if (!strcmp(s,"Standrd?")) result=1;
    if (!strcmp(s,"Turtle?")) result=2;
    if (!strcmp(s,"Hyper?")) result=3;
    if (!strcmp(s,"PASS    ")) passed=1;
}
static void clear(void) {}
static void gotoXY(int x,int y) {}
static void print(int n) {displayed++; shownZ=n;}
static void selfTestFail(void) {failed=1;}
static char buttonMonitor(void) {assert(keys[buttonIndex]);return keys[buttonIndex++];}
static void run(void) {
""" + test + r"""
}
static int check(int z,int l,int r,int length,int previous,const char *buttons) {
    rawZ=z; leftCount=l; rightCount=r; bytes=length; g.z=previous; keys=buttons;
    buttonIndex=displayed=result=passed=failed=tick=phase=0;
    run();
    assert(tick==350 && phase==2);
    return result;
}
int main(void) {
    int limits[3][6]={{-7000,-5000,212,288,-288,-212},
                      {-1800,-1200,140,200,-200,-140},
                      {9500,17000,130,370,-370,-130}};
    int tests=0;
    for(int m=0;m<3;m++) {
        int *b=limits[m];
        for(int j=0;j<3;j++) {
            int x[3]={(b[0]+b[1])/2,(b[2]+b[3])/2,(b[4]+b[5])/2};
            for(int side=0;side<2;side++) for(int d=-1;d<=1;d++) {
                x[j]=b[2*j+side]+d;
                int inside=side ? d<0 : d>0;
                int id=check(x[0],x[1],x[2],6,0,"B");
                assert(id==(inside?m+1:0) && passed==inside && failed==!inside);
                tests++;
            }
        }
    }
    printf("boundary tests=%d\n",tests);
    assert(check(-6000,250,-250,6,0,"AB")==1 && passed && shownZ==-6000 && displayed==3);
    assert(check(-6000,250,-250,6,0,"C")==1 && failed && !passed);
    assert(check(-6000,212,-250,6,0,"B")==0 && failed && shownZ==-60 && buttonIndex==0);
    assert(check(-6000,250,-250,5,0,"B")==0 && lastError==50 && g.z==0 && failed);
    puts("first short read: initialized Z=0, FAIL");
    assert(check(0,250,-250,5,-6000,"B")==1 && lastError==50 && g.z==-6000 && passed);
    printf("short read: bytes=%d error=%d retained=%d prompt=%d simulated B=%d\n",bytes,lastError,g.z,result,passed);
    assert(check(0,250,-250,6,-6000,"B")==0 && lastError==0 && g.z==0 && failed);
    puts("complete read: Z=0, FAIL; A/B/C checks OK");
    return 0;
}
"""
with tempfile.TemporaryDirectory() as tmp:
    source = Path(tmp)/'replay.c'
    source.write_text(code,encoding='utf8')
    subprocess.run([args.cc,'-run',str(source)],check=True)
