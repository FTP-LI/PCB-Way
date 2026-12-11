"""Pololu 3pi+ 32U4 f178eca8: replay the battery gate, not the rest of selfTest()."""
from pathlib import Path
import argparse
import hashlib
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1] / '资料归档/机器人硬件番外'
parser = argparse.ArgumentParser()
parser.add_argument('--src', type=Path, default=root/'Pololu/3pi-plus-32u4')
parser.add_argument('--cc', default=str(root/'全书核对/host-tcc/tcc/tcc.exe'))
args = parser.parse_args()

def lines(relative, expected):
    data = (args.src/relative).read_bytes().replace(b'\r\n',b'\n')
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError('Expected Pololu f178eca8: ' + relative)
    text = data.decode().splitlines()
    return lambda a,b: '\n'.join(text[a-1:b]) + '\n'

header = lines('src/Pololu3piPlus32U4.h','5e8e6dbb484c35fba7196ecec5005b4f629df4ee7c0d5f88357cba92615e5189')
lcd = lines('examples/DemoForLCDVersion/DemoForLCDVersion.ino','02adfd133a6634437fec91b4168998bfc3511fe0d9ba0dfdf6816ca09f25f601')
# Stub GPIO register, ADC, LCD and delay. Preserve the author's branches and returns.
code = """
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <assert.h>
#define VBUS 0
#define A1 1
#define F(x) x
#define delay(x) ((void)0)
#define ledYellow(x) ((void)0)
static unsigned USBSTA, reads, total, failed;
#define print(x) ignore()
static void ignore(void) {}
static void move_stub(int x,int y) {}
static struct { void (*ignore)(void); void (*gotoXY)(int,int); } display = {ignore,move_stub};
static void selfTestFail(void) { failed=1; }
static uint16_t analogRead(int pin) {
    assert(pin==A1 && reads<8);
    unsigned sample=total/8+(reads<total%8);
    reads++;
    assert(sample<=1023);
    return sample;
}
""" + header(72,93) + """
static void gate(void) {
""" + lcd(273,295) + """
}
int main(void) {
    unsigned first=9999,last=0,passed=0,skipped=0;
    for(total=0;total<=8184;total++) {
        reads=failed=USBSTA=0;
        gate();
        assert(reads==8);
        if (!failed) {
            if (passed==0) first=total;
            last=total;
            passed++;
        }
        if (total==2184 || total==2185 || total==3823 || total==3824 || total==3200 || total==1920) {
            reads=0;
            printf("sum=%u mV=%u fail=%u\\n",total,(unsigned)readBatteryMillivolts(),failed);
        }
        reads=failed=0; USBSTA=1;
        gate();
        assert(failed && reads==0);
        skipped++;
    }
    assert(first==2185 && last==3823 && passed==last-first+1 && skipped==8185);
    printf("first=%u last=%u pass=%u USB_skip=%u\\n",first,last,passed,skipped);
    return 0;
}
"""
with tempfile.TemporaryDirectory() as folder:
    path=Path(folder)/'battery.c'
    path.write_text(code,encoding='utf8')
    subprocess.run([args.cc,'-run',str(path)],check=True)
