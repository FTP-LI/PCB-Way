"""逐项对照手册中独立读图题的三个输入与数值。只用Python标准库。
从任意目录运行。读取HTML中的输入，不执行网页里的任何程序。
"""
from pathlib import Path
from html.parser import HTMLParser
import math

def signed(high, low):
    return int.from_bytes(bytes([low, int(high)]), 'little', signed=True)

def loaded_divider(x):
    lower = 1 / (1 / 1000 + 1 / (1000 * x))
    return 22 * lower / (10000 + lower) * 11

def linkzap(x):
    first = ((int(x) - 2048) * 4096 >> 12) >> 4
    return first if abs(first) > 1 else 0

def nor(cursor):
    sector, page = divmod(int(cursor), 15)
    return (sector+1) * 0x1000 + (page+1) * 0x100

derive = {
    'adc-code': loaded_divider,
    'why01': lambda x: sum((x, x)),
    'dq-vias': lambda x: (200-x)-150,
    'why03': lambda x: (5252.899-4458.120)*25.4/1000,
    'shark-dm-chain': lambda x: signed(x, 0x4C),
    'uart-start': lambda x: x/960*1000,
    'h743-fmc-sdram': lambda x: int.from_bytes(bytes([int(x),0xA5]),'little'),
    'guided-trace': lambda x: 50-abs(170-x),
    'cm3-power-reset': lambda x: (5000-80*x)/1000,
    'hw-myry-byte0': lambda x: (502-x*1000)/1000,
    'roc-ddr-reset': lambda x: x-8,
    'superpixel-btb-power': lambda x: (3/x)**2*0.020*1000,
    'jsm24c02': lambda x: 255-(x+15),
    'rk860-rail': lambda x: (3.3/100000-x/1e6)/(1/100000+1/120000),
    'port2-check': lambda x: 4*len(range(0,32*1024*1024,int(x)*1024)),
    'plus-camera': lambda x: x/30*1000,
    'fab': lambda x: 2.5*x,
    'sense': lambda x: x/2*0.010*11000/1500*1000,
    'loop': lambda x: (x*1000-1650)/20/2,
    'fg-read': lambda x: 60*4/(0.040*x),
    'divider': lambda x: (6-x/1000)*10/30,
    'buck': lambda x: 0.765+(0.765/8450)*x*1000,
    'pip-clock': lambda x: 2*x*1100/1000,
    'measurement': lambda x: round((x*0.001*50)/(3.3/4096)),
    'vin-adc': lambda x: sum([x]*16)-0x19DC,
    'first-sample': lambda x: signed(x, 254),
    'boot': lambda x: 1000*1000/x,
    'pololu-wheel': lambda x: abs(x)*2/16,
    'burger-command-age': lambda x: x-1500,
    'alarm-path': lambda x: x*x*(0.030/10),
    'omnix-sample-chain': lambda x: 21*8/x,
    'dcmi-word-count': lambda x: 119*x-119*160*2,
    'can-mailbox': lambda x: 36e6/(x*(1+14+3))/1000,
    'cursor-example': nor,
    'linkzap-sample': linkzap,
    'g4-resistor-proof': lambda x: 1/(x/120),
    'burger-power': lambda x: ((int(x)>>2)*1881//1023)*0.01,
    'ze-debugger': lambda x: (5000-x*200)/1000,
    'measure-pair': lambda x: (x-100000)*200/(120000-100000),
    'drive-gripper': lambda x: 9.81*0.2*x*0.001,
    'bms-c1-protection': lambda x: (3600-x)/1000,
    'serialplotter-clock': lambda x: (x-7)-2*1000/100,
    'omni-btb': lambda x: 3300/(4700/x),
    'esp32-antenna': lambda x: x-15,
}

class Cases(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = {}
        self.name = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'details' and a.get('class') == 'lab-item':
            self.name = a['id'].removeprefix('trace-')
            if self.name in self.rows: raise ValueError(self.name)
            self.rows[self.name] = []
        if tag == 'option' and 'data-y' in a:
            self.rows[self.name].append((float(a['value']),float(a['data-y'])))

def check():
    root = Path(__file__).resolve().parents[1]/'学习手册'
    unique, copies = {}, {}
    for p in root.rglob('*.html'):
        txt = p.read_text(encoding='utf-8-sig')
        if 'class="lab-item"' not in txt: continue
        parser = Cases()
        parser.feed(txt)
        target = copies if p.name.startswith('从STM32H7到RK3566') else unique
        for key, rows in parser.rows.items():
            if key in target or len(set(x for x,y in rows)) != 3: raise ValueError((p,key))
            target[key] = rows
            for x,y in rows:
                if not math.isclose(derive[key](x),y,rel_tol=0,abs_tol=0.000050001):
                    raise ValueError((p,key,x,y,derive[key](x)))
    if set(unique)!=set(derive) or len(copies)!=11 or any(unique[k]!=r for k,r in copies.items()):
        raise ValueError('检查题目清单与合订本')
    print(f'独立题目{len(unique)}道，复算{sum(map(len,unique.values()))}组。合订本同步{len(copies)}道。')

if __name__=='__main__':
    check()
