"""Rebuild the published NX-SODIMM_L0 project on Windows with Arm Compiler 6.15."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import xml.etree.ElementTree as ET


def digest(data):
    return hashlib.sha256(data).hexdigest()


def intel_hex(path):
    image = {}
    base = 0
    entry = None
    ended = False
    for number, line in enumerate(path.read_text("ascii").splitlines(), 1):
        if ended or not line.startswith(":"):
            raise ValueError(f"{path}:{number}: unexpected record")
        record = bytes.fromhex(line[1:])
        size = record[0]
        address = int.from_bytes(record[1:3], "big")
        kind = record[3]
        data = record[4:-1]
        if size != len(data) or sum(record) % 256:
            raise ValueError(f"{path}:{number}: length or checksum")
        if kind == 0:
            for index, value in enumerate(data, base + address):
                if index in image:
                    raise ValueError(f"overlapping byte at {index:#x}")
                image[index] = value
        elif kind == 4 and size == 2 and address == 0:
            base = int.from_bytes(data, "big") << 16
        elif kind == 5 and size == 4 and address == 0 and entry is None:
            entry = int.from_bytes(data, "big")
        elif kind == 1 and size == 0 and address == 0:
            ended = True
        else:
            raise ValueError(f"{path}:{number}: unexpected record type {kind}")
    if not ended or entry is None or not image:
        raise ValueError(f"{path}: incomplete image")
    return image, entry


def rebuild(project, compiler, work):
    if digest(project.read_bytes()) != "cfd6114e766fcbbff7a6d9a2f8b3d27ded0fc422c978fa54e27728649b6c01ec":
        raise ValueError("Expected the original NX-SODIMM_L0.uvprojx")
    env = os.environ.copy()
    env.setdefault("ARM_TOOL_VARIANT", "mdk_lite")
    version = subprocess.check_output([compiler / "armclang.exe", "--version"], env=env, text=True)
    if "ARM Compiler 6.15" not in version or "5dd79400" not in version:
        raise ValueError(version)
    print(version.strip())
    work.mkdir(parents=True, exist_ok=False)
    mdk = work / "MDK-ARM"
    out = mdk / "NX-SODIMM_L0"
    out.mkdir(parents=True)
    for name in ("Core", "Drivers"):
        shutil.copytree(project.parent.parent / name, work / name)
    shutil.copy2(project.parent / "startup_stm32l031xx.s", mdk)
    for name in ("NX-SODIMM_L0.sct", "NX-SODIMM_L0.lnp"):
        shutil.copy2(project.parent / out.name / name, out / name)

    def run(tool, *args):
        subprocess.run([compiler / (tool + ".exe"), *args], cwd=mdk, env=env, check=True)

    target = ET.parse(project).find(".//Target")
    c = target.find(".//Cads/VariousControls")
    flags = ["--target=arm-arm-none-eabi", "-mcpu=cortex-m0plus", "-mthumb", "-std=c99",
             "-g", "-O3", "-ffunction-sections", "-fshort-enums", "-fshort-wchar", "-D__MICROLIB=1"]
    flags.extend("-D" + item for item in c.findtext("Define").split(","))
    flags.extend("-I" + item.strip() for item in c.findtext("IncludePath").split(";"))
    for element in target.findall(".//Group/Files/File/FilePath"):
        source = Path(element.text)
        obj = Path(out.name) / (source.stem + ".o")
        if source.suffix == ".s":
            run("armasm", "--cpu", "Cortex-M0+", "--pd", "__MICROLIB SETA 1", "-g", "-o", obj, source)
        else:
            run("armclang", *flags, "-c", source, "-o", obj)
    run("armlink", "--via", Path(out.name) / "NX-SODIMM_L0.lnp")
    elf = out / "NX-SODIMM_L0.ELF"
    result = out / "rebuilt.hex"
    run("fromelf", "--i32combined", "--output=" + str(result), elf)
    run("fromelf", "--text", "-c", "--output=" + str(work / "disassembly.txt"), elf)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("project", "compiler_bin", "new_output_directory"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    project = args.project.resolve()
    result = rebuild(project, args.compiler_bin.resolve(), args.new_output_directory.resolve())
    original = project.parent / "NX-SODIMM_L0" / "NX-SODIMM_L0.hex"
    reference, entry = intel_hex(original)
    rebuilt, rebuilt_entry = intel_hex(result)
    missing = reference.keys() - rebuilt.keys()
    extra = rebuilt.keys() - reference.keys()
    changed = sorted(k for k in reference.keys() & rebuilt.keys() if reference[k] != rebuilt[k])
    for path, image, start in ((original, reference, entry), (result, rebuilt, rebuilt_entry)):
        print(path.name, len(image), hex(min(image)), hex(max(image)), "entry", hex(start))
        print("HEX SHA256", digest(path.read_bytes()))
        print("payload SHA256", digest(bytes(image[k] for k in sorted(image))))
    print("missing", len(missing), "extra", len(extra), "different", len(changed))
    if missing or extra or changed or entry != rebuilt_entry:
        raise SystemExit("Address or entry mismatch")
    print("HEX text identical:", original.read_bytes() == result.read_bytes())


if __name__ == "__main__":
    main()
