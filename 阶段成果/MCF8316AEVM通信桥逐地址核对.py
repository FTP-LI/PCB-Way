"""Compare the TI Motor Studio 0.0.9 ELF load bytes and TI-TXT, then inspect the ADC vector."""
from pathlib import Path
import hashlib
import struct
import sys

NAME = 'MCxGUI_Comm_Bridge_MSP430FR2355_v0.0.9'
DEFAULT = Path(__file__).resolve().parents[1] / '资料归档/电调器件/MCF8316AEVM/固件' / NAME

def put(image, start, payload):
    for address, byte in enumerate(payload, start):
        if address in image:
            raise ValueError(f'overlap at {address:#x}')
        image[address] = byte

def load_elf(blob):
    if blob[:6] != b'\x7fELF\x01\x01' or struct.unpack_from('<H',blob,18)[0] != 105:
        raise ValueError('expected a little-endian MSP430 ELF32')
    offset, = struct.unpack_from('<I', blob, 28)
    size, count = struct.unpack_from('<HH', blob, 42)
    image = {}
    for i in range(count):
        kind, pos, _, addr, length, mem, _, _ = struct.unpack_from('<8I', blob, offset + size*i)
        if kind == 1 and length:
            if length > mem or pos + length > len(blob):
                raise ValueError('truncated load segment')
            put(image, addr, blob[pos:pos+length])
            print(f'0x{addr:04X}..0x{addr+length-1:04X}  {length} bytes')
    return image

def load_txt(text):
    image, pos = {}, None
    for line in text.splitlines():
        line = line.strip()
        if line == 'q':
            return image
        if line.startswith('@'):
            pos = int(line[1:],16)
        elif line:
            if pos is None:
                raise ValueError('missing address')
            chunk = bytes.fromhex(line)
            put(image,pos,chunk)
            pos += len(chunk)
    raise ValueError('missing end marker')

def main(folder):
    debug = folder / 'Debug'
    blob = (debug / (NAME+'.out')).read_bytes()
    text = (debug / (NAME+'.txt')).read_bytes()
    for ext, content in [('out',blob),('txt',text)]:
        print(ext,hashlib.sha256(content).hexdigest())
    a, b = load_elf(blob), load_txt(text.decode('ascii'))
    diff = sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))
    print(f'ELF={len(a)} TI-TXT={len(b)} differences={len(diff)}')
    if diff:
        raise ValueError(f'first difference at 0x{diff[0]:04X}')
    vector = a[0xffdc] | a[0xffdd]<<8
    code = bytes(a[k] for k in range(vector,vector+26))
    print(f'ADC 0xFFDC -> 0x{vector:04X}:',code.hex(' '))
    if vector != 0xb2c2 or code != bytes.fromhex('0f14 b290 0c00 1e07 0620 1f42 1207 824f 3e24 824f 1604 0f16 0013'):
        raise ValueError('unexpected ADC handler for the archived build')
    if hashlib.sha256(blob).hexdigest() != '426fe1be6eb9628494e5a5df27ae0cbfb31b6fd4651fa689f6bb8c919cfd7c18':
        raise ValueError('ELF differs from archived 0.0.9')

if __name__ == '__main__':
    main(Path(sys.argv[1]) if len(sys.argv)>1 else DEFAULT)
