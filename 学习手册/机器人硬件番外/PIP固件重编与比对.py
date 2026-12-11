"""Rebuild PIP FW1.9.13 in a new directory. Run from Windows with Python 3.10+."""
import argparse
import os
import hashlib
from pathlib import Path
import shutil
import struct
import re
import subprocess
import xml.etree.ElementTree as ET

parser = argparse.ArgumentParser()
parser.add_argument("source", type=Path)
parser.add_argument("bin", type=Path)
parser.add_argument("output", type=Path)
parser.add_argument("--comparison", action="store_true", help="allow a different compiler for comparison only")
parser.add_argument("--lite", action="store_true", help="select the MDK Lite product configuration")
args = parser.parse_args()
if args.lite:
    os.environ["ARM_TOOL_VARIANT"] = "mdk_lite"
src, tools, work = (x.resolve() for x in (args.source, args.bin, args.output))
for path, expected in {
    "MDK-ARM/PIP_PowerMeter.uvprojx": "ec3914e71a39d23b24ce474471c3785c3db4f67f22df866e374bd6405f4dde62",
    "MDK-ARM/PIP_PowerMeter.sct": "47f4bafbc7d66b0565deea5e9cbc212737bb1cc535ed6757b84546e1d7d8c1bf",
    "Objects/PIP_PowerMeter.lnp": "c9cf1f7ae906356402dff5e45a1c9c593eabaff69a1049344a459602dd961701",
    "Objects/PIP_PowerMeter_PIP_PowerMeter.dep": "39656ec98aa328769f97b0a6ef318aed82d589395d9bee74fd90b2b164817763",
}.items():
    if hashlib.sha256((src / path).read_bytes()).hexdigest() != expected:
        raise ValueError("Different project input: " + path)
version = subprocess.check_output([tools / "armclang.exe", "--version"], text=True)
print(version, flush=True)
if "ARM Compiler 6.16" not in version and not args.comparison:
    raise SystemExit("Expected Arm Compiler 6.16")
target = ET.parse(src / "MDK-ARM/PIP_PowerMeter.uvprojx").find(".//Target")
if target.findtext("pCCUsed") != "6160000::V6.16::ARMCLANG":
    raise ValueError("Unexpected project version")
work.mkdir(parents=True, exist_ok=False)
for name in ("Application", "Drivers", "CMSIS", "Startup"):
    shutil.copytree(src / name, work / name)
mdk = work / "MDK-ARM"
mdk.mkdir()
out = work / "Objects"
out.mkdir()
(work / "Listings").mkdir()
shutil.copy2(src / "MDK-ARM/PIP_PowerMeter.sct", mdk)
lnp = src / "Objects/PIP_PowerMeter.lnp"
shutil.copy2(lnp, out)
def run(tool, *argv):
    subprocess.run([tools / (tool + ".exe"), *argv], check=True, cwd=mdk)

flags = "-xc -std=c99 --target=arm-arm-none-eabi -mcpu=cortex-m3 -c -fno-rtti -Werror -funsigned-char -fshort-enums -fshort-wchar -gdwarf-4 -O1 -ffunction-sections -Weverything -Wno-packed -Wno-reserved-id-macro -Wno-unused-macros -Wno-documentation-unknown-command -Wno-documentation -Wno-license-management -Wno-parentheses-equality".split()
for inc in target.findtext(".//Cads/VariousControls/IncludePath").split(";"):
    flags.extend(["-I", inc])
flags.extend("-Wall -Wextra -Werror -D__UVISION_VERSION=536 -DSTM32F10X_MD -DSTM32F103xB".split())
for elem in target.findall(".//Group/Files/File/FilePath"):
    path = Path(elem.text)
    obj = Path("../Objects") / (path.stem + ".o")
    if path.suffix == ".c":
        run("armclang", *flags, "-o", obj, "-MD", path)
    else:
        run("armasm", "--cpu", "Cortex-M3", "-g", "--pd", "__UVISION_VERSION SETA 536",
            "--pd", "STM32F10X_MD SETA 1", "--pd", "STM32F103xB SETA 1", "-o", obj, path)
# Compare the allocated ELF sections, not absolute paths in debug information.
def sections(path):
    data = path.read_bytes()
    start, = struct.unpack_from("<I", data, 32)
    stride, count, names = struct.unpack_from("<HHH", data, 46)
    headers = [struct.unpack_from("<10I", data, start + i*stride) for i in range(count)]
    offset = headers[names][4]
    result = []
    for name, kind, flags, _, pos, length, *_ in headers:
        if flags & 2:
            label = data[offset+name:].split(b"\0", 1)[0].decode()
            result.append((label, kind, flags, length, b"" if kind == 8 else data[pos:pos+length]))
    return result

objects = sorted(out.glob("*.o"))
if len(objects) != 14:
    raise ValueError("Expected 14 object files")
if all(p.read_bytes()[:6] == b"\x7fELF\x01\x01" for p in objects):
    different = [p.name for p in objects if sections(p) != sections(src / "Objects" / p.name)]
    print("Objects with different allocated sections:", different, flush=True)
else:
    print("Object format differs; skipping ELF section comparison.", flush=True)
result = subprocess.run([tools / "armlink.exe", "--via", out / lnp.name], cwd=mdk)
mapfile = Path("Listings/PIP_PowerMeter.map")
if (work / mapfile).exists():
    reference = (src / mapfile).read_bytes()
    actual = (work / mapfile).read_bytes()
    print("MAP lines:", len(actual.splitlines()), "bytes:", len(actual),
          "exact prefix:", bool(actual) and reference.startswith(actual),
          "complete match:", reference == actual)
    print("MAP SHA256:", hashlib.sha256(actual).hexdigest())
if result.returncode:
    raise SystemExit("Link incomplete. No rebuilt HEX to compare.")
run("fromelf", "--i32combined", "--output", out / "PIP_PowerMeter.hex", out / "PIP_PowerMeter.axf")

def decode(path):
    address = 0
    result = {}
    ended = False
    for line in path.read_text("ascii").splitlines():
        record = bytes.fromhex(line[1:])
        if ended or line[0] != ":" or sum(record) % 256 or len(record) != record[0]+5:
            raise ValueError(line)
        n, offset, kind = struct.unpack_from(">BHB", record)
        if kind == 0:
            for k, b in enumerate(record[4:-1], address+offset):
                if k in result:
                    raise ValueError("Duplicate address")
                result[k] = b
        elif kind == 4 and n == 2:
            address = int.from_bytes(record[4:-1], "big") << 16
        elif kind == 1 and n == 0:
            ended = True
        elif kind != 5:
            raise ValueError(line)
    if not ended or not result:
        raise ValueError("Incomplete image")
    return result

def report(folder):
    path = folder / "Objects/PIP_PowerMeter.hex"
    record = decode(path)
    listing = (folder / "Listings/PIP_PowerMeter.map").read_text(errors="replace")
    page = int(re.search(r"^\s*g_can_pages\s+(0x\w+)", listing, re.M)[1],16)
    print("HEX SHA256:", hashlib.sha256(path.read_bytes()).hexdigest())
    print("Bytes:",len(record),"last:",hex(max(record)))
    for addr, n in [(0x08000000,4),(0x08000090,4),(page,6)]:
        print(hex(addr), bytes(record[k] for k in range(addr,addr+n)).hex(" "))
    if max(record) >= 0x0800FC00:
        raise ValueError("Image overlaps settings page")
    return record

original, rebuilt = report(src), report(work)
common = original.keys() & rebuilt.keys()
diff = sorted(k for k in common if original[k] != rebuilt[k])
print("Original only:", len(original)-len(common), "rebuilt only:", len(rebuilt)-len(common),
      "same address different:",len(diff),"identical:",len(common)-len(diff))
if diff:
    print("First difference:",hex(diff[0]))
if original != rebuilt:
    raise SystemExit(2)
