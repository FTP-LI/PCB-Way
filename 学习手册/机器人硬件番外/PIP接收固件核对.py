"""核对PIP彩屏功率计作者工程中AXF、HEX、MAP和接收向量。参数为解压后的代码目录。"""
from pathlib import Path
import hashlib
import re
import struct
import sys

root = Path(sys.argv[1])
obj = root / "Objects"
axf = (obj / "PIP_PowerMeter.axf").read_bytes()
hexfile = (obj / "PIP_PowerMeter.hex").read_bytes()
listing = (root / "Listings/PIP_PowerMeter.map").read_text(errors="replace")
for name, data in [("AXF", axf), ("HEX", hexfile)]:
    print(name, hashlib.sha256(data).hexdigest())

def insert(image, address, data):
    for offset, byte in enumerate(data):
        if image.setdefault(address + offset, byte) != byte:
            raise ValueError(f"地址冲突 {address+offset:#x}")

flash = {}
if axf[:6] != b"\x7fELF\x01\x01":
    raise ValueError("需要32位小端ELF")
phoff, = struct.unpack_from("<I", axf, 28)
size, count = struct.unpack_from("<HH", axf, 42)
for i in range(count):
    kind, offset, _, address, length = struct.unpack_from("<5I", axf, phoff + i*size)
    if kind == 1 and length:
        if offset + length > len(axf):
            raise ValueError("装载段不完整")
        insert(flash, address, axf[offset:offset+length])

image = {}
base = 0
end = False
for line in hexfile.decode("ascii").splitlines():
    record = bytes.fromhex(line[1:])
    if end or not line.startswith(":") or sum(record) % 256 or len(record) != record[0]+5:
        raise ValueError("HEX记录或校验和错误")
    kind = record[3]
    data = record[4:-1]
    if kind == 0:
        insert(image, base + int.from_bytes(record[1:3], "big"), data)
    elif kind == 4:
        base = int.from_bytes(data, "big") << 16
    elif kind == 1:
        end = True
    elif kind != 5:
        raise ValueError(f"未处理的记录类型 {kind}")
if not end or not image:
    raise ValueError("HEX不完整")
print("AXF", len(flash), "HEX", len(image), "AXF独有", len(flash.keys()-image.keys()),
      "HEX独有", len(image.keys()-flash.keys()), "同址不同值",
      sum(flash[k] != image[k] for k in flash.keys() & image.keys()))

def symbol(name):
    match = re.search(r"^\s*" + name + r"\s+(0x[0-9a-fA-F]+)\s+", listing, re.M)
    if not match:
        raise ValueError(name)
    return int(match[1], 16)

def read(address, count):
    return bytes(image[address+i] for i in range(count))

vector = int.from_bytes(read(0x08000090, 4), "little")
print("RX0", hex(vector), "MAP", hex(symbol("USB_LP_CAN1_RX0_IRQHandler")))
for name, expected in [("g_base_pages", b"\x00\x01\x02\x03\x04"),
                       ("g_can_pages", b"\x00\x01\x02\x03\x05\x04")]:
    address = symbol(name)
    actual = read(address, len(expected))
    print(name, hex(address), actual.hex(" "))
    if actual != expected:
        raise ValueError("页面表与预期不同")
if vector != symbol("USB_LP_CAN1_RX0_IRQHandler") or flash != image:
    raise ValueError("向量或装载字节不一致")

version = b"FW 1.9.13"
matches = [addr for addr in image if image[addr] == version[0] and
           all(image.get(addr+i) == value for i, value in enumerate(version))]
print("FW 1.9.13", [hex(addr) for addr in matches])
if not matches:
    raise ValueError("未找到版本字符串")
