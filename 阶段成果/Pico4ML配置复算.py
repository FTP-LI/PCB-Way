"""Host check for ArduCAM/RPI-Pico-Cam e3347e20e03ece81c1afaf28e0a2f1e273e4937d.
python Pico4ML配置复算.py path/to/rp2040_hm01b0 path/to/cc
Use a C99 compiler with -o. Source files are read locally, never modified.
"""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile

hashes = {
    "arducam/arducam.c": "c7b92e55c2457b82f96204a585533c11e2d0436f0b456e54ae30c2e6d599fdb5",
    "arducam/hm01b0_init.h": "790c57265e2c80ac4e32b0f5085193f6a41dd0d1dd0d62f465fe96448a44f709",
    "arducam/arducam.h": "a92edea8e1cc4bf5960753db4ffd32d32245b88d1ac31adc3429d8f362deeaf7",
    "main.c": "81267313402d3b88f66abebf2dfc8c83d8b1936535d80654443ac4d60f6fe23d"
}


def load(path):
    data = (Path(sys.argv[1]) / path).read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(data).hexdigest() != hashes[path]:
        raise ValueError("Unexpected source revision: " + path)
    return data.decode().splitlines()


def part(lines, first, last):
    return "\n".join(lines[first-1:last]) + "\n"


preamble = r"""
#include <stdint.h>
#include <stdio.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
typedef unsigned int uint;
typedef void *PIO;
typedef int i2c_inst_t;
static i2c_inst_t bus, *i2c0 = &bus;
static int transactions, count, reject, faults, starts[256], widths[256];
static unsigned char bytes[256][4], hw[2];
static int hw_len;
#define REQUIRE(test) do { if (!(test)) {puts(#test);exit(1);} } while(0)
static void reset(int at) {
    transactions=count=faults=hw_len=0;
    reject=at;
    memset(bytes,0,sizeof bytes);
}
static void sccb_bus_start(void) {
    REQUIRE(transactions<256);
    starts[transactions]=count;
}
static void sccb_bus_stop(void) {
    widths[transactions]=count-starts[transactions];
    transactions++;
}
static unsigned char sccb_bus_write_byte(unsigned char data) {
    int i=count-starts[transactions];
    REQUIRE(i>=0 && i<4);
    bytes[transactions][i]=data;
    if(count++==reject){faults++;return 0;}
    return 1;
}
static void sleep_us(int unused) {(void)unused;}
static unsigned char sccb_bus_read_byte(void) {return 0x5a;}
static void sccb_bus_send_noack(void) {}
static int i2c_write_blocking(i2c_inst_t *p,int addr,uint8_t *data,int length,bool nostop) {
    REQUIRE(p==i2c0 && addr==0x24 && length<=2);
    memcpy(hw,data,length);hw_len=length;return length;
}
static int i2c_read_blocking(i2c_inst_t *p,int addr,uint8_t *data,int length,bool nostop) {
    REQUIRE(p==i2c0 && addr==0x24 && length==1);
    *data=0x5a;return 1;
}
"""
body = r"""
    int window=-1, rows=0, i;
    unsigned char value=0;
    reset(-1);
    arducam_regs_write(&config,hm01b0_324x244);
    for(i=0;hm01b0_324x244[i].reg!=0xffff;i++){
        unsigned reg=hm01b0_324x244[i].reg;
        REQUIRE(widths[i]==4 && bytes[i][0]==0x48);
        REQUIRE(bytes[i][1]==(reg>>8) && bytes[i][2]==(reg&255));
        REQUIRE(bytes[i][3]==hm01b0_324x244[i].val);
        if(reg==0x3010)window=i;
        rows++;
    }
    REQUIRE(window>=0 && rows==transactions && count==4*rows);
    printf("ACK: %d transactions, %d bytes; window #%d\n",rows,count,window+1);
    for(i=0;i<rows*4;i++){
        reset(i);
        arducam_regs_write(&config,hm01b0_324x244);
        REQUIRE(faults==1 && transactions==rows && widths[i/4]==(i%4)+1);
        if(i/4<rows-1) REQUIRE(!memcmp(bytes[rows-1],"\x48\x01\x00\x01",4));
    }
    printf("NACK: %d single-byte positions tested; %d before final command\n",rows*4,(rows-1)*4);
    reset(window*4+3);
    arducam_regs_write(&config,hm01b0_324x244);
    REQUIRE(faults==1 && !memcmp(bytes[window],"\x48\x30\x10\x00",4));
    REQUIRE(!memcmp(bytes[rows-1],"\x48\x01\x00\x01",4));
    puts("Window data NACK: 48 30 10 00; final attempt: 48 01 00 01");
    reset(-1);
    REQUIRE(rdSensorReg16_8(0x24,0x3010,&value)==1 && value==0x5a);
    REQUIRE(transactions==2 && widths[0]==3 && widths[1]==1);
    REQUIRE(!memcmp(bytes[0],"\x48\x30\x10",3) && bytes[1][0]==0x49);
    puts("Software read: 48 30 10 / 49 (synthetic response)");
    REQUIRE(arducam_reg_read(&config,0x3010)==0x5a);
    REQUIRE(hw_len==1 && hw[0]==0x10);
    puts("Generic read: hardware API, register payload 10 only");
    return 0;
}
"""
driver = load("arducam/arducam.c")
source = (preamble + part(load("arducam/arducam.h"), 7, 38)
          + part(load("arducam/hm01b0_init.h"), 5, 89)
          + part(driver, 148, 218) + part(driver, 279, 337)
          + "int main(void) {\n" + part(load("main.c"), 14, 17) + body)
with tempfile.TemporaryDirectory() as work:
    folder = Path(work)
    (folder/"probe.c").write_text(source, encoding="utf-8")
    exe = folder/("probe.exe" if os.name=="nt" else "probe")
    env = os.environ.copy()
    compiler = Path(sys.argv[2])
    if compiler.is_file():
        env["PATH"] = str(compiler.resolve().parent) + os.pathsep + env.get("PATH", "")
    subprocess.run([sys.argv[2], str(folder/"probe.c"), "-o", str(exe)], check=True, env=env)
    subprocess.run([str(exe)], check=True)
