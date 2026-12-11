"""从作者立创EDA工程复核IMCA两路电压采样，输入为.eprj文件路径。"""
import argparse
import base64
import gzip
import json
import sqlite3
from pathlib import Path


def records(db, title):
    encoded = db.execute("SELECT dataStr FROM documents WHERE title=?", (title,)).fetchone()[0]
    raw = gzip.decompress(base64.b64decode(encoded.removeprefix("base64")))
    return [json.loads(line) for line in raw.splitlines() if line.strip()]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    args = parser.parse_args()
    db = sqlite3.connect(args.project.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        sheet = records(db, "测量")
        board = records(db, "超电v2.3_1")
    finally:
        db.close()
    attrs = {}
    for r in sheet:
        if r[0] == "ATTR":
            attrs.setdefault(r[2], {})[r[3]] = r[4]
    values = {v["Designator"]: v["Value"] for v in attrs.values()
              if "Designator" in v and "Value" in v}
    refs = {r[3]: r[8] for r in board if r[0] == "ATTR" and r[7] == "Designator"}
    nets = {(refs[r[1]], r[2]): r[3] for r in board if r[0] == "PAD_NET"}

    for source, resistors, pins, series, channel, mcu in [
        ("24V", ("R59", "R60", "R55", "R56"), ("3", "2", "1"), "R57", "ADC3_IN1", "25"),
        ("CAP_FRONT", ("R52", "R53", "R47", "R49"), ("5", "6", "7"), "R50", "ADC4_IN4", "36"),
    ]:
        upper, lower, feedback, ground = resistors
        plus, minus, output = pins
        assert nets[upper, "1"] == source
        assert nets[lower, "1"] == nets[ground, "1"] == "GND"
        assert nets[upper, "2"] == nets[lower, "2"] == nets["U31", plus]
        assert nets[ground, "2"] == nets[feedback, "1"] == nets["U31", minus]
        assert nets[feedback, "2"] == nets["U31", output] == nets[series, "1"]
        assert nets[series, "2"] == nets["U1", mcu] == channel
        # These four resistances are all marked in kilohms on the sheet.
        nominal = [values[name].split()[0] for name in resistors]
        assert all(value.endswith("K") for value in nominal)
        ru, rl, rf, rg = (float(value[:-1]) for value in nominal)
        ratio = rl / (ru + rl) * (1 + rf / rg)
        print(source, resistors, nominal, "->", channel, "gain", round(ratio, 6))
        code = round(24 * ratio / 3.3 * 4096)
        for name, count, divisor in [("FMAC", 256, 65536), ("OPA", 128, 32767)]:
            raw = code * count >> 4
            volts = raw * 3.3 / divisor * 11 / 12 * 11
            print(f"{name}: model code={code}, DMA={raw}, reconstructed={volts:.4f} V")


if __name__ == "__main__":
    main()
