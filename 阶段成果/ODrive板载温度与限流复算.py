"""从本目录运行python ODrive板载温度与限流复算.py。仅用标准库，输入是教学设定。
在完整本机归档中追加--verify可逐项比对原件。公开版可按相邻清单下载。
"""
import sys
from pathlib import Path
import json
from hashlib import sha256
from ctypes import c_float

if "--verify" in sys.argv:
    here = Path(__file__).resolve().parent
    records = json.loads((here / "ODrive板载温度与限流原件.json").read_text(encoding="utf8"))
    for item in records["文件"]:
        p = here.parent / item["路径"]
        if sha256(p.read_bytes()).hexdigest() != item["SHA256"]:
            raise ValueError(p)
    print("原件摘要核对通过", len(records["文件"]))


def f(x):
    return c_float(x).value


def temperature(code):
    # Board/v3/board.cpp + MotorControl/utils.hpp，按乘法和加法分别舍入。
    y = 0.
    for c in (363.93910201, -462.15369634, 307.55129571, -27.72569531):
        y = f(f(y * f(code / 4096)) + f(c))
    return y


def cap(t):
    return min(10., max(0., f(10 * f(f(120 - t) / 20))))


def replay(code, count=8000):
    # 预置两级滤波器为冷态稳态，忽略模拟暂态。每一拍读取一次相同的DMA槽值。
    k = f(f(2 * 3500 * (2 + 1) / 168000000) / f(.1))
    first = second = temperature(1016)
    raw = temperature(code)
    print("ADC", code, "raw", round(raw, 4))
    print("拍号 检查温度/℃ 允许上限/A Iq给定/A 更新后温度/℃")
    for tick in range(1, count + 1):
        t = second
        limit = cap(t)
        if t >= 125:
            print(tick, round(t, 4), "板载过温，停止推演")
            return tick
        first = f(first + f(k * f(raw - first)))
        second = f(second + f(k * f(first - second)))
        if tick in (1, 800, 2400, 3200, 4000, 8000):
            print(tick, *(round(v, 4) for v in (t, limit, min(8, limit), second)))


if __name__ == "__main__":
    assert [cap(t) for t in (99, 100, 110, 120, 125)] == [10, 10, 5, 0, 0]
    assert cap(temperature(1016)) == 10
    assert round(cap(temperature(3300)), 2) == 4.80
    for code in (3300, 3500, 3600):
        replay(code)
