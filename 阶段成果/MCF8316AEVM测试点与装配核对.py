"""核对TI SLLR119A中001装配的U1、测试点、J6与0Ω电阻。"""
import argparse
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

import xlrd


def read_pad_nets(archive):
    base = "Project Outputs/(001)ODB/odb/steps/pcb/"
    eda = archive.read(base + "eda/data").decode("latin1")
    names = [line.split()[1] for line in eda.splitlines() if line.startswith("NET ")]
    components = archive.read(base + "layers/comp_+_top/components").decode("latin1")
    pads = {}
    models = {}
    for line in components.splitlines():
        fields = line.split()
        if not fields:
            continue
        if fields[0] == "CMP":
            ref = fields[6]
            models[ref] = fields[7]
        elif fields[0] == "TOP":
            pads[ref, fields[-1]] = names[int(fields[6])]
    return models, pads


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="TI发布的SLLR119A.zip")
    args = parser.parse_args()
    print("ZIP SHA256", sha256(args.archive.read_bytes()).hexdigest())
    with ZipFile(args.archive) as archive:
        models, pads = read_pad_nets(archive)
        data = archive.read("Project Outputs/MD038C(001)_BOM.xls")
    sheet = xlrd.open_workbook(file_contents=data).sheet_by_index(0)
    print("ODB U1", models["U1"])
    for ref, pins in {"U1": ("36", "38"), "TP14": ("1",), "TP17": ("1",),
                      "R12": ("1", "2"), "J6": ("13", "14", "15", "16"),
                      "U4": ("1", "48")}.items():
        for pin in pins:
            print(f"{ref}.{pin}", pads[ref, pin])
    for row in range(8, sheet.nrows):
        refs = {ref.strip() for ref in str(sheet.cell_value(row, 0)).split(",")}
        for ref in sorted(refs & {"U1", "R12", "C9", "Y1", "R27", "R29"}):
            print(f"BOM row {row + 1}: {ref}", sheet.cell_value(row, 5),
                  "group quantity", sheet.cell_value(row, 1))


if __name__ == "__main__":
    main()
