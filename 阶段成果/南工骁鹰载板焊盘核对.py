"""Check selected AD19 pad-to-net assignments in the author's four Jetson carrier files.
Run with Python 3 and olefile. Pass the unpacked board directory as an optional argument.
This checks net assignments only, not copper continuity or physical assembly.
"""
from pathlib import Path
import sys
import hashlib

base = Path(__file__).resolve().parents[1] / '资料归档/南工骁鹰'
sys.path.insert(0, str(base / '原图对读/工具'))
import olefile


def records(data, offset):
    size = int.from_bytes(data[offset:offset+4], 'little')
    end = offset + 4 + size
    if end > len(data):
        raise ValueError("Truncated AD19 record")
    return data[offset+4:end], end


def properties(data):
    offset = 0
    while offset < len(data):
        block, offset = records(data, offset)
        fields = block.rstrip(b'\0').decode('latin1').split('|')
        yield dict(field.split('=', 1) for field in fields if '=' in field)


def read_pads(path):
    with olefile.OleFileIO(str(path)) as board:
        nets = list(properties(board.openstream('Nets6/Data').read()))
        parts = list(properties(board.openstream('Components6/Data').read()))
        raw = board.openstream('Pads6/Data').read()
    offset = 0
    pads = {}
    while offset < len(raw):
        if raw[offset] != 2:
            raise ValueError(f"Unexpected pad record at {offset}")
        offset += 1
        blocks = []
        for _ in range(6):
            block, offset = records(raw, offset)
            blocks.append(block)
        pin = blocks[0][1:].decode('latin1')
        body = blocks[4]
        net = int.from_bytes(body[3:5], 'little')
        part = int.from_bytes(body[7:9], 'little')
        if part == 65535:
            continue
        ref = parts[part].get('SOURCEDESIGNATOR', '?')
        name = nets[net]['NAME'] if net != 65535 else 'NC'
        pads.setdefault(f'{ref}.{pin}', set()).add(name)
    return pads


checks = {
    'VIN_MEASURE': 'R56.2 R58.1 C59.2 U4.7',
    '5V_SYS_EN': 'U4.24 U10.5',
    '5V_SYS_PGOOD': 'U10.6 R64.1 U4.11',
    'NX_POWER_EN': 'U4.23 J1.237',
    'NX_SYS_RST': 'J1.239 U4.13',
    '3V3_SYS_EN': 'U4.26 U12.3',
    '5V_OUT_EN': 'U4.25 U11.7',
    '3V3_SYS_PG': 'U12.8 R68.1 U4.12',
    '3V3_AO': 'U4.1 U4.5 U4.17 R64.2 R68.2',
    'GND': 'U4.16 U4.28 U6.4 P4.3 C48.1 C49.1',
    '3V3_SYS': 'U6.1 U6.5 R48.1 C49.2',
    '1V8': 'U6.8 C48.2',
    'NX_DBG_UART2_RX': 'U6.7 J1.238',
    'DBG_UART2_RX': 'P4.1 R48.2 U6.2',
    '5V_OUT': 'P4.4',
}


def check(path):
    pads = read_pads(path)
    revb = path.stem.endswith('_REVB')
    if revb:
        inputs, outputs = 'U6.6', 'U6.3 P4.2'
        if {p for p in pads if p.startswith('U4.')} != {f'U4.{n}' for n in range(1, 29)}:
            raise ValueError("U4 numbering mismatch")
    elif path.stem.endswith('通用底板') and not path.stem.startswith('Copy of'):
        inputs, outputs = 'U11.6', 'U11.3 P5.2'
    else:
        inputs, outputs = 'U11.2', 'U11.7 P5.2'
    expected = checks.copy() if revb else {'UART1_TX': 'P4.2'}
    expected['NX_DBG_UART2_TX'] = 'J1.236 ' + inputs
    expected['DBG_UART2_TX'] = outputs
    print(path.name, hashlib.sha256(path.read_bytes()).hexdigest())
    for name, pins in expected.items():
        for pin in pins.split():
            if pads.get(pin) != {name}:
                raise ValueError(f'{pin} expected {name}, got {pads.get(pin)}')
        print(name, pins)


if __name__ == '__main__':
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else base / '作者原包选读/PCB源文件（AD19）'
    files = sorted(root.rglob('*底板*.PcbDoc'))
    if len(files) != 4 or sum(p.stem.endswith('_REVB') for p in files) != 1:
        raise SystemExit('Expected all four original PcbDoc files, including one REVB')
    for path in files:
        check(path)
