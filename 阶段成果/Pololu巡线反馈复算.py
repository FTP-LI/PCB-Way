"""Replay the integer calculations of Pololu 3pi+ 32U4 revision f178eca8."""
from pathlib import Path
from hashlib import sha256
import argparse
import subprocess
import tempfile

archive = Path(__file__).resolve().parents[1] / '资料归档/机器人硬件番外'
parser = argparse.ArgumentParser()
parser.add_argument('--src', type=Path, default=archive/'Pololu/3pi-plus-32u4')
parser.add_argument('--cc', default=str(archive/'全书核对/host-tcc/tcc/tcc.exe'))
args = parser.parse_args()

def source(name, digest):
    data = (args.src/name).read_bytes().replace(b'\r\n',b'\n')
    if sha256(data).hexdigest() != digest:
        raise ValueError('Expected Pololu f178eca8: '+name)
    lines = data.decode().splitlines()
    return lambda first,last: '\n'.join(lines[first-1:last])+'\n'

sensor = source('src/Pololu3piPlus32U4LineSensors.cpp','6ed04ff6c27184ecfbe6a8328c9e9fa3bb3220d24e5575bdfb9d87e1afb3af06')
app = source('examples/LineFollowerPID/LineFollowerPID.ino','db5fc4ad989b098ea42317edf218512018f64757084473fc21f80ba73e162674')
motor = source('src/Pololu3piPlus32U4Motors.cpp','fe4f23154c7187f53e7506d94093ea74319cab7b50fb883da6bd35a34d4b3f04')
# Fixed calibration and measured discharge times replace the optical hardware.
code = """
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#define constrain(x,lo,hi) ((x)<(lo)?(lo):((x)>(hi)?(hi):(x)))
static uint16_t _lastPosition,OCR1A,OCR1B;
static int16_t lastError,minSpeed;
static uint16_t proportional,derivative,maxSpeed,baseSpeed,calibrationSpeed;
static const uint8_t _sensorCount=5;
static uint16_t read_position(uint16_t *sensorValues){
  for(int i=0;i<5;i++){
    uint16_t calmin=200, calmax=2200;
""" + sensor(187,199) + """
  const bool invertReadings=false;
""" + sensor(205,208) + sensor(214,246) + app(81,89) + """
static void left(int16_t speed){
""" + motor(55,67) + """
}
static void right(int16_t speed){
""" + motor(76,88) + """
}
static void step(uint16_t *raw) {
  int16_t position=read_position(raw);
""" + app(241,262) + """
  left(leftSpeed); right(rightSpeed);
  printf("%d %d %d %d %d\\n", (int)position,(int)error,(int)speedDifference,(int)OCR1B,(int)OCR1A);
}
int main(void){
  selectStandard();
  uint16_t inputs[][5] = {
    {200,200,2200,200,200}, {200,200,2000,400,200},
    {200,200,2000,400,200}, {200,200,600,200,200},
    {200,200,2200,200,200}, {200,400,2000,200,200},
    {200,200,200,200,200}
  };
  for(unsigned i=0;i<sizeof inputs/sizeof inputs[0];i++) step(inputs[i]);
  return 0;
}
"""
expected = [(2000,0,0,200,200),(2100,100,125,200,75),(2100,100,25,200,175),
            (4000,2000,2400,200,0),(2000,0,-2000,0,200),
            (1900,-100,-125,75,200),(0,-2000,-2400,0,200)]
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'pololu.c'
    path.write_text(code, encoding='utf8')
    result=subprocess.run([args.cc,'-run',str(path)],check=True,stdout=subprocess.PIPE,text=True)
    actual=[tuple(map(int,row.split())) for row in result.stdout.splitlines()]
    print('position error difference OCR1B OCR1A')
    print(result.stdout,end='')
    if actual!=expected:
        raise ValueError('unexpected line follower result')
